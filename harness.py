# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""PE-Vericore v2: 4-Phase Multimodal Code-Gated Physical Engineering Harness.

Configurable via environment variables in `submission.yaml` for clean ablations:
- `HARNESS_MODE`: `full` (default) | `no-verify` | `no-recon` | `no-vision` | `direct`
- `MAX_VERIFY_ROUNDS`: max adversarial verify+repair cycles (default 2)
- `MAX_OUTPUT_TOKENS`, `COMPACT_AT_TOKENS`, `MAX_IMAGES_IN_CONTEXT`, `IMAGE_MAX_DIM`
- `REASONING_EFFORT`: global override for every phase
- `RECON_EFFORT` / `WORKER_EFFORT` / `VERIFY_EFFORT`: per-phase effort
  (defaults: recon = model default (`max` for Claude/GLM), worker/verify = `high`)
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Awaitable, Callable

import checkpoint
import gates
import llm_client
import prompts
import taskbridge
import tools

DIRECT_THRESHOLD_SEC = 900
RECON_SHARE = 0.08
VERIFY_RESERVE_SHARE = 0.22
FINISH_MARGIN_SEC = 180
MIN_PHASE_SEC = 150
MAX_VERIFY_ROUNDS = int(os.environ.get("MAX_VERIFY_ROUNDS", "2"))
HARNESS_MODE = os.environ.get("HARNESS_MODE", "full").strip().lower()
DIRECT_MAX_TURNS = int(os.environ.get("DIRECT_MAX_TURNS", "400"))
RECON_MAX_TURNS = int(os.environ.get("RECON_MAX_TURNS", "30"))
WORKER_MAX_TURNS = int(os.environ.get("WORKER_MAX_TURNS", "400"))
VERIFY_MAX_TURNS = int(os.environ.get("VERIFY_MAX_TURNS", "45"))
REPAIR_MAX_TURNS = int(os.environ.get("REPAIR_MAX_TURNS", "80"))
LOW_TURNS_WARN = 25
# v6: deterministic gates (gates.py) run before every verify round and after
# every repair; "off" restores v5 behaviour for ablations.
HARNESS_GATES = os.environ.get("HARNESS_GATES", "on").strip().lower() != "off"
# "resume": repair continues the worker's conversation (v5); "fresh": a new
# repair agent with only the files, ledger and defect lists; default
# ("resume-then-fresh"): resume in round 1, and from round 2 on start fresh
# only while the deterministic gates still report hard failures. When the
# gates are clean the remaining defects are judgement calls that no code can
# score, and a fresh agent that rebuilt the whole package from a new script
# lost content the worker had (8-task check: register hits 19 -> 9, DXF rows
# out of sync), so those rounds resume the worker as v5 did.
REPAIR_MODE = os.environ.get("REPAIR_MODE", "resume-then-fresh").strip().lower()
# A fresh repair agent has to re-read the files before it can change them.
# Given a few minutes at the end of a task, it rewrote a model half way and
# left a schema violation, so short windows resume the worker instead.
FRESH_MIN_SEC = 900
# Time a repair round leaves for the post-repair gate. run_gates() skips below
# gates.MIN_SECONDS_LEFT, and the last call of a phase can overrun its reserve
# by minutes; a last round that ran to the 180 s finish margin was never
# re-checked, so the rollback guard could not fire.
GATE_AFTER_REPAIR_SEC = gates.MIN_SECONDS_LEFT + 300
# v7: a dedicated requirement-register pass between execute and verify. In the
# 29-task Nemotron export the design tasks registered 18-29 % of the hard
# requirements the grader checks; the instructions say an unregistered
# requirement forfeits the families it governs, so p stayed near 0.1-0.3 even
# where the design satisfied most of them (roof deck: 19 of 28 families
# satisfied, 6 counted). "off" skips the pass for ablations.
HARNESS_REGISTER = (
    os.environ.get("HARNESS_REGISTER", "on").strip().lower() != "off"
)
REGISTER_MAX_SEC = 1500.0
REGISTER_SHARE = 0.10
_REGISTER_RE = re.compile(
    r"(?:constraint|requirements?|criteria|compliance)[ _-]*(?:register|matrix|log)\b"
    r"|\bregister\.(?:csv|xlsx|json)\b"
    r"|\bregister\b[^.\n]{0,200}\b(?:clause|document)",
    re.I,
)
REGISTER_NOT_NEEDED = "NO REGISTER REQUIRED"


def register_required(instruction: str) -> bool:
  """Whether the instruction asks for a requirement register of some kind.

  A cheap pre-filter on the instruction text; the register agent itself
  replies REGISTER_NOT_NEEDED when the match was a false positive (e.g. a
  "verification register" item number in a memo request).
  """
  return bool(_REGISTER_RE.search(instruction or ""))


def register_window(left: float | None) -> float:
  """Seconds carved out of Phase 2 for the register pass."""
  if left is None:
    return REGISTER_MAX_SEC
  return max(MIN_PHASE_SEC, min(REGISTER_MAX_SEC, left * REGISTER_SHARE))


def repair_is_fresh(
    round_idx: int,
    gate_hard: int,
    mode: str | None = None,
    window_sec: float | None = None,
) -> bool:
  """Whether repair round `round_idx` starts a fresh-context repair agent."""
  mode = REPAIR_MODE if mode is None else mode
  if mode == "fresh":
    return True
  if window_sec is not None and window_sec < FRESH_MIN_SEC:
    return False
  return mode == "resume-then-fresh" and round_idx > 1 and gate_hard > 0


def wait_credit_floor(reserve: float, window: float, finish_margin: float) -> float:
  """Lowest reserve for a short fixed-window phase credited with 429 waits.

  Recon (25 min) and verify (20 min) are short wall-clock windows: on the
  NVIDIA endpoint a single 429 storm (5 s ... 300 s backoff) slept 20 of the
  25 recon minutes, recon made half its usual tool calls and the run never
  opened the document the grade turned on. Waits are credited back up to one
  more window, never past the finish margin; the long execute and repair
  phases take no credit, so verification time is not eaten by execution.
  """
  return max(finish_margin, reserve - window)


def repair_floor(finish_margin: float, gated: bool) -> float:
  """Seconds a repair round must leave when it ends.

  With gates on, enough for the post-repair gate to run and, if the repair
  made things worse, for the rollback; otherwise the plain finish margin.
  """
  return max(finish_margin, GATE_AFTER_REPAIR_SEC) if gated else finish_margin
# Cumulative shares of TASK_BUDGET_USD at which each phase must wrap up.
# Worker stops at 0.60 (not 0.70): its last call plus the wrap-up overshoot by
# ~0.10-0.15, which skipped Verify in 2 of 3 short calibration tasks.
BUDGET_SHARE = {"recon": 0.10, "worker": 0.60, "register": 0.70,
                "verify_start": 0.80, "verify": 0.90, "repair": 1.00}
REGISTER_MAX_TURNS = int(os.environ.get("REGISTER_MAX_TURNS", "60"))
# Phases that ended early because the model endpoint failed past all retries.
MODEL_FAILED_PHASES: list[str] = []
# Replies without a tool call that only announced the next action, which the
# harness sent back to the model instead of ending the phase.
INTENT_NUDGES_MAX = 10  # per phase; consecutive ones are capped at 2
INTENT_NUDGES: list[str] = []
# Replies that spent the whole output limit on hidden reasoning and returned no
# text and no tool call. They used to count as empty replies: three in a row
# (about 12 minutes of 32k-token streams) ended Phase 2 with no deliverable in
# the v6 site-model and data-hall runs. Each one now gets its own nudge, up to
# RUNAWAY_NUDGES_MAX in a row, and steps the phase's reasoning effort down.
RUNAWAY_NUDGES_MAX = 4
RUNAWAYS: list[str] = []
EFFORT_STEP_DOWN = {"max": "high", "xhigh": "high", "high": "medium",
                    "medium": "low"}
RUNAWAY_TAIL_CHARS = 1200

# A reply with no tool call ends a phase. Some models end a reply by announcing
# their next action ("Let me run the checker:") and never call the tool, which
# ended Phase 2 after 9-20 turns with no deliverable in both v6 site-model runs.
_INTENT_RE = re.compile(
    r"^(?:(?:ok(?:ay)?|now|next|first|then|so|great|good)[,.!]?\s+)*"
    r"(?:let me(?!\s+know)|let's|let us|i'll|i will|i am going to|i'm going to"
    r"|i need to|i now need to|we need to|we'll|now i)\b",
    re.I,
)


def announces_next_step(text: str) -> bool:
  """True when the reply's last sentence announces an action it did not take."""
  lines = [
      line.strip().strip("*#>_`-").strip()
      for line in (text or "").strip().splitlines()
  ]
  lines = [line for line in lines if line]
  if not lines:
    return False
  sentences = [s for s in re.split(r"(?<=[.!?:])\s+", lines[-1]) if s]
  return bool(sentences) and bool(_INTENT_RE.match(sentences[-1]))


class PhaseLoop:
  """Runs one tool-calling conversation phase with compaction & image injection."""

  def __init__(
      self,
      session: taskbridge.Session,
      runner: llm_client.LLMRunner,
      registry: tools.ToolRegistry,
      *,
      phase_name: str,
      system_prompt: str,
      read_only: bool,
      reserve_sec: float,
      max_turns: int = 200,
      update_final_message: bool = False,
      effort: str | None = None,
      budget_usd: float = 0.0,
      finish_check: Callable[[], Awaitable[str | None]] | None = None,
      wait_credit_floor: float | None = None,
  ) -> None:
    # finish_check: called once, when the phase would first end on a reply
    # without a tool call; a returned message is sent back instead of ending.
    self.finish_check = finish_check
    # With a floor, time spent waiting out 429s does not count against this
    # phase: its reserve drops by the seconds waited, down to the floor.
    self.wait_credit_floor = wait_credit_floor
    self.wait_mark = getattr(runner, "retry_wait_sec", 0.0)
    self.finish_checked = False
    self.intent_nudges = 0
    self.runaways = 0  # consecutive output-limit replies with nothing visible
    self.session = session
    self.runner = runner
    self.registry = registry
    self.phase_name = phase_name
    self.read_only = read_only
    self.reserve_sec = reserve_sec
    self.max_turns = max_turns
    self.update_final_message = update_final_message
    self.effort = effort
    self.active_tools = registry.get_tools(read_only=read_only)
    self.messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt}
    ]
    self.prompt_tokens = 0
    self.last_text = ""
    self.turns = 0
    self.last_trim_turn = -10**9
    self.trim_events = 0
    self.budget_usd = budget_usd  # absolute task-spend ceiling for this phase
    self.model_failed = False  # phase ended early: endpoint failed past retries

  def reserve_now(self) -> float:
    """The phase's reserve, less the retry waits since it started (to the floor)."""
    if self.wait_credit_floor is None:
      return self.reserve_sec
    waited = max(0.0, getattr(self.runner, "retry_wait_sec", 0.0) - self.wait_mark)
    floor = min(self.wait_credit_floor, self.reserve_sec)
    return max(floor, self.reserve_sec - waited)

  async def run(self, user_message: str) -> str:
    self.wait_mark = getattr(self.runner, "retry_wait_sec", 0.0)
    self.messages.append({"role": "user", "content": user_message})
    return await self._loop()

  async def continue_with(
      self,
      user_message: str,
      *,
      reserve_sec: float | None = None,
      extra_turns: int | None = None,
  ) -> str:
    if reserve_sec is not None:
      self.reserve_sec = reserve_sec
    if extra_turns is not None:
      self.max_turns = self.turns + max(1, extra_turns)
    self.wait_mark = getattr(self.runner, "retry_wait_sec", 0.0)
    self.messages.append({"role": "user", "content": user_message})
    return await self._loop()

  async def _loop(self) -> str:
    nudges, head = 0, ""
    while self.turns < self.max_turns:
      self.turns += 1
      left = self.session.time_left()
      if left is not None and left <= self.reserve_now():
        return await self._wrap_up(
            f"Time budget for {self.phase_name} is reached."
        )

      if self.budget_usd and self.runner.spent_usd() >= self.budget_usd:
        return await self._wrap_up(
            f"The cost budget for {self.phase_name} is reached."
        )

      try:
        self.runner.set_effort(self.effort)
        reply, self.prompt_tokens = await self.runner.complete(
            self.messages,
            self.active_tools,
            tool_choice="auto",
            reserve=self.reserve_now,
            prompt_tokens=self.prompt_tokens,
            compact_cb=self.compact,
            head=head,
        )
      except (llm_client.OutOfTime, llm_client.CutOff):
        return await self._wrap_up(
            f"Time limit reached during {self.phase_name}."
        )
      except llm_client.MODEL_ERRORS as exc:
        # The endpoint kept failing after every retry (e.g. a long 429 storm).
        # End this phase with what is on disk instead of aborting the run, so
        # the deterministic gates, verification and repair still get a turn.
        await self.session.log(
            f"[{self.phase_name}] model endpoint still failing after retries"
            f" ({type(exc).__name__}: {str(exc)[:200]}); ending this phase"
        )
        self.model_failed = True
        MODEL_FAILED_PHASES.append(self.phase_name)
        return self.last_text or self.session.final_message

      arguments = [
          llm_client.parse_arguments(call) for call in reply.calls.values()
      ]
      if reply.text or reply.calls:
        self.messages.append(reply.message())
      text = llm_client.visible(head + reply.text)
      if text:
        self.last_text = text
        if self.update_final_message:
          self.session.final_message = text

      if not reply.calls:
        if llm_client.visible(reply.text) and reply.finish == "length":
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.runner.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        reply_text = llm_client.visible(reply.text)
        if (
            not reply_text
            and reply.finish == "length"
            and self.runaways < RUNAWAY_NUDGES_MAX
        ):
          self.messages.append(
              {"role": "user", "content": await self._runaway_nudge(reply)}
          )
          continue
        if not reply_text and nudges < 2:
          nudges += 1
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply had no text and no tool call. Continue"
                  f" {self.phase_name} with tool calls; when it is complete,"
                  " reply with your structured summary without calling a tool."
              ),
          })
          continue
        # The phase would end here: check once that it is really done.
        nudge = await self._finish_nudge(reply_text, allow_intent=nudges < 2)
        if nudge:
          nudges += 1
          self.messages.append({"role": "user", "content": nudge})
          continue
        if not reply_text:
          await self.session.log(
              f"[{self.phase_name}] ending after {nudges + 1} replies in a row"
              " with no text and no tool call"
          )
        return text or self.last_text

      nudges, head = 0, ""
      self.runaways = 0
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.registry.run_tool(
                call["name"], args, read_only=self.read_only
            )
            if isinstance(args, dict)
            else args
        )
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your reply hit the {self.runner.max_output}-token output"
              " limit; write large files in parts."
          )
        self.messages.append({
            "role": "tool",
            "tool_call_id": call["id"],
            "content": result,
        })

      left = self.session.time_left()
      turns_left = max(0, self.max_turns - self.turns)
      if self.messages and self.messages[-1].get("role") == "tool":
        status_parts = [
            f"turn {self.turns}/{self.max_turns} ({turns_left} left)"
        ]
        phase_left: int | None = None
        if left is not None:
          phase_left = max(0, int((left - self.reserve_now()) // 60))
          total_left = max(0, int(left // 60))
          status_parts.append(
              f"~{phase_left}m phase left | ~{total_left}m total left"
          )
        low_budget = False
        if self.budget_usd:
          used = self.runner.spent_usd() / self.budget_usd
          status_parts.append(f"cost budget {100 * used:.0f}% used")
          low_budget = used >= 0.8
        note = f"\n[{self.phase_name}: {' | '.join(status_parts)}]"
        if (
            not self.read_only
            and (
                turns_left <= LOW_TURNS_WARN
                or (phase_left is not None and phase_left <= 15)
                or low_budget
            )
        ):
          note += (
              "\n[WARNING: low phase budget — finish writing, recalculating,"
              " and auditing ALL required deliverable files at their exact"
              " required paths NOW!]"
          )
        self.messages[-1]["content"] += note

      pending = self.registry.pop_pending_images()
      if pending:
        content_blocks: list[dict[str, Any]] = [
            {
                "type": "text",
                "text": (
                    "Visual attachment(s) from your tool call(s) above —"
                    " inspect carefully, transcribe extracted values to"
                    " `/tmp/_pe_work/drawing_notes.md`, and use crop_box only"
                    " for fine callouts or schedules:"
                ),
            }
        ]
        content_blocks.extend(pending)
        self.messages.append({"role": "user", "content": content_blocks})
        llm_client.evict_old_images(self.messages)

      await self._maybe_trim()
      if self.prompt_tokens > self.runner.compact_at():
        await self.compact()

    return await self._wrap_up(f"Turn limit reached for {self.phase_name}.")

  async def _maybe_trim(self) -> None:
    """Cheap context trim before LLM compaction (see llm_client)."""
    # prompt_tokens is the provider-reported size of the last request.
    if (
        not llm_client.TRIM_AT_TOKENS
        or self.prompt_tokens <= llm_client.TRIM_AT_TOKENS
        or self.turns - self.last_trim_turn < llm_client.TRIM_MIN_TURNS
    ):
      return
    saved = llm_client.trim_old_context(self.messages)
    self.last_trim_turn = self.turns
    if saved:
      after = max(0, self.prompt_tokens - saved // 4)
      self.trim_events += 1
      self.runner.trim_events = getattr(self.runner, "trim_events", 0) + 1
      self.prompt_tokens = after
      await self.session.log(
          f"[{self.phase_name}] context trim: -{saved // 4} est. tokens,"
          f" now ~{after} (next trim no sooner than turn"
          f" {self.turns + llm_client.TRIM_MIN_TURNS})"
      )

  async def _runaway_nudge(self, reply: llm_client.Reply) -> str:
    """Handles a reply whose reasoning used the whole output limit."""
    self.runaways += 1
    RUNAWAYS.append(self.phase_name)
    lowered = EFFORT_STEP_DOWN.get((self.effort or "").lower())
    change = ""
    if lowered:
      change = (
          f"; reasoning effort {self.effort} -> {lowered} for the rest of"
          " this phase"
      )
      self.effort = lowered
    limit = getattr(self.runner, "max_output", 0)
    await self.session.log(
        f"[{self.phase_name}] reply used the whole {limit}-token output limit"
        f" on reasoning, with no text or tool call ({self.runaways} in a"
        f" row){change}"
    )
    tail = " ".join((reply.reasoning or "").split())[-RUNAWAY_TAIL_CHARS:]
    said = f' Your reasoning ended with: "...{tail}"' if tail else ""
    return (
        f"Your last reply used the whole {limit}-token output limit on hidden"
        " reasoning and contained no text and no tool call, so nothing"
        f" happened and that reasoning is lost.{said} Do not plan the whole"
        " task again. Take the next single concrete step now with a tool call:"
        " write the script or file you were planning (in parts if it is long),"
        " or run one check."
    )

  async def _finish_nudge(
      self, reply_text: str, allow_intent: bool = True
  ) -> str | None:
    """Returns a message to send back when a tool-less reply is not a real end."""
    if (
        allow_intent
        and announces_next_step(reply_text)
        and self.intent_nudges < INTENT_NUDGES_MAX
    ):
      self.intent_nudges += 1
      INTENT_NUDGES.append(self.phase_name)
      await self.session.log(
          f"[{self.phase_name}] reply announced a next step without calling a"
          " tool; asking the model to carry it out"
      )
      return (
          "You announced a next step but called no tool, so it did not happen."
          " Carry it out now with tool calls. Reply without a tool call only"
          f" when {self.phase_name} is complete, and then give your structured"
          " summary."
      )
    if self.finish_check is None or self.finish_checked:
      return None
    self.finish_checked = True
    try:
      nudge = await self.finish_check()
    except (taskbridge.TaskError, RuntimeError) as exc:
      await self.session.log(f"[{self.phase_name}] finish check failed: {exc}")
      return None
    if nudge:
      await self.session.log(
          f"[{self.phase_name}] finish check: {nudge[:160]}"
      )
    return nudge

  async def _wrap_up(self, reason: str) -> str:
    self.messages.append({
        "role": "user",
        "content": (
            f"{reason} Stop calling tools immediately and reply with your"
            " complete structured summary right now."
        ),
    })
    left = self.session.time_left()
    wrap_reserve = (
        0.0
        if left is None
        else max(0.0, left - max(10.0, taskbridge.time_share(left, 45)))
    )
    try:
      self.runner.set_effort(self.effort)
      reply, _ = await self.runner.complete(
          self.messages,
          self.active_tools,
          tool_choice="none",
          reserve=wrap_reserve,
          prompt_tokens=self.prompt_tokens,
          compact_cb=self.compact,
          head="",
      )
      text = llm_client.visible(reply.text)
      if text:
        self.last_text = text
        if self.update_final_message:
          self.session.final_message = text
        return text
    except (llm_client.CutOff, llm_client.OutOfTime, Exception):  # pylint: disable=broad-exception-caught
      pass
    return self.last_text or self.session.final_message

  async def compact(self, *, force: bool = False) -> bool:
    """Compacts earlier turns into a structured engineering handoff summary."""
    tool_indices = [
        i for i, m in enumerate(self.messages) if m.get("role") == "tool"
    ]
    keep = 4 if force else llm_client.KEEP_RECENT_RESULTS
    if len(tool_indices) <= keep:
      shortened = False
      for m in self.messages[2:]:
        if m.get("role") == "tool" and isinstance(m.get("content"), str):
          if len(m["content"]) > 2000:
            m["content"] = (
                m["content"][:1000]
                + "\n[... compacted ...]\n"
                + m["content"][-500:]
            )
            shortened = True
      return shortened

    cut_tool = tool_indices[-keep]
    cut = cut_tool
    while cut > 2 and self.messages[cut - 1].get("role") != "assistant":
      cut -= 1
    if cut > 2 and self.messages[cut - 1].get("role") == "assistant":
      cut -= 1
    if cut <= 2:
      return False

    await self.session.log(
        f"[{self.phase_name}] compacting {cut - 2} earlier messages"
    )
    summary_msgs = self.messages[:cut] + [
        {"role": "user", "content": prompts.COMPACT_SUMMARY_PROMPT}
    ]
    llm_client.evict_old_images(summary_msgs, max_images=0)
    try:
      self.runner.set_effort(self.effort)
      reply, _ = await self.runner.complete(
          summary_msgs,
          self.active_tools,
          tool_choice="none",
          reserve=self.reserve_now(),
          prompt_tokens=self.prompt_tokens,
          compact_cb=None,
      )
      notes = llm_client.visible(reply.text) or "(compacted prior steps)"
    except Exception:  # pylint: disable=broad-exception-caught
      notes = "(earlier tool turns compacted due to context window)"

    self.messages = [
        self.messages[0],
        self.messages[1],
        {
            "role": "user",
            "content": (
                "### Compacted Engineering Handoff Notes (Earlier Steps)\n"
                + notes
            ),
        },
        *self.messages[cut:],
    ]
    self.prompt_tokens = self.runner.estimate_tokens(self.messages)
    return True


LEDGER_PATH = "/tmp/_pe_work/contract_ledger.md"
CHECKER_PATH = "/tmp/_pe_work/check_constraints.py"
REGISTER_BUILDER = "/tmp/_pe_work/build_register.py"


async def _persist_ledger(session: taskbridge.Session, ledger: str) -> None:
  """Writes the recon ledger to disk so it survives context trim/compaction.

  /tmp is never a guarded deliverable root, so this cannot touch outputs.
  """
  try:
    await session.exec("mkdir -p /tmp/_pe_work", timeout_sec=30)
    await session.write_file(LEDGER_PATH, ledger)
  except (taskbridge.TaskError, RuntimeError) as exc:
    await session.log(f"could not persist ledger: {exc}")


async def _gate_check(
    session: taskbridge.Session, produced: list[dict[str, Any]], when: str
) -> dict[str, Any]:
  """Runs the deterministic gates (or a disabled placeholder) and logs them."""
  if not HARNESS_GATES:
    return {"hard": [], "warn": [], "notes": ["gates disabled"], "files": 0,
            "skipped": True}
  gate = await gates.run_gates(session, produced)
  digest = " | ".join(gate.get("hard") or [])[:800]
  await session.log(
      f"Gate check {when}: {gates.score(gate)} hard finding(s) in"
      f" {gate.get('files', 0)} file(s)" + (f": {digest}" if digest else "")
  )
  return gate


def _produced_text(produced: list[dict[str, Any]]) -> str:
  if not produced:
    return "  (NONE — no files created or modified under guarded directories since task start!)"
  return "\n".join(f"  - {item['path']} ({item['size']} bytes)" for item in produced)


async def _register_pass(
    session: taskbridge.Session,
    runner: llm_client.LLMRunner,
    registry: tools.ToolRegistry,
    *,
    mcp_section: str,
    ledger: str,
    worker_summary: str,
    window: float,
    min_reserve: float,
    finish_margin: float,
) -> tuple[str, dict[str, Any] | None, dict[str, Any]]:
  """Phase 2R: a fresh agent completes and checks the requirement register.

  Returns (summary, gate result to reuse before verify round 1, metrics). The
  deliverables are snapshotted first and restored when the deterministic
  gates find more hard failures afterwards (e.g. a rebuilt archive that lost
  a member), so the pass can add rows but cannot break the package.
  """
  info: dict[str, Any] = {"ran": False}
  left = session.time_left()
  reserve = min_reserve if left is None else max(min_reserve, left - window)
  if left is not None and left - reserve < MIN_PHASE_SEC:
    await session.log(f"Skipping register pass: only {int(left)}s remaining")
    info["skipped"] = "time"
    return "", None, info
  produced = await checkpoint.list_produced(session)
  if not produced:
    info["skipped"] = "no deliverables"
    return "", None, info
  gate_before = await _gate_check(session, produced, "before register pass")
  snap = await checkpoint.snapshot(session, "pre-register")
  left = session.time_left()
  phase_sec = window if left is None else max(0.0, left - reserve)
  await session.log(
      f"=== Phase 2R: Requirement Register (budget ~{int(phase_sec // 60)}m) ==="
  )
  agent = PhaseLoop(
      session,
      runner,
      registry,
      phase_name="phase2r-register",
      system_prompt=prompts.REGISTER_SYSTEM.format(
          workdir=session.workdir,
          mcp_section=mcp_section,
          phase_minutes=max(1, int(phase_sec // 60)),
      ),
      read_only=False,
      reserve_sec=reserve,
      max_turns=REGISTER_MAX_TURNS,
      update_final_message=False,
      effort=llm_client.WORKER_EFFORT,
      budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["register"],
      wait_credit_floor=wait_credit_floor(reserve, phase_sec, finish_margin),
  )
  summary = await agent.run(
      prompts.REGISTER_PROMPT.format(
          instruction=session.instruction,
          ledger=ledger or "(no ledger was produced)",
          produced=_produced_text(produced),
          worker_summary=(worker_summary or "(none)")[:6000],
      )
  )
  info.update(ran=True, turns=agent.turns)
  if REGISTER_NOT_NEEDED in (summary or "").upper()[:300]:
    info["not_needed"] = True
    await session.log("Register pass: no register is asked for; nothing changed.")
    return "", gate_before, info
  gate_after = await _gate_check(
      session, await checkpoint.list_produced(session), "after register pass"
  )
  judged = not gate_before.get("skipped") and not gate_after.get("skipped")
  if judged and gates.score(gate_after) > gates.score(gate_before):
    if snap is not None and await checkpoint.restore(session, snap):
      info["rolled_back"] = True
      try:  # repairs re-run build_register.py if it exists; retire it
        await session.exec(
            f"mv -f {REGISTER_BUILDER} {REGISTER_BUILDER}.rejected 2>/dev/null; true",
            timeout_sec=30,
        )
      except (taskbridge.TaskError, RuntimeError):
        pass
      await session.log(
          f"Register pass raised hard gate findings {gates.score(gate_before)}"
          f" -> {gates.score(gate_after)}; restored the deliverables."
      )
      return "", gate_before, info
    await session.log("Register pass worsened the gates and could not be undone.")
  return summary or "", gate_after, info


async def _reapply_register(
    session: taskbridge.Session,
    gate: dict[str, Any] | None,
    when: str,
    tag: str,
) -> tuple[dict[str, Any] | None, str]:
  """Re-runs the Phase 2R register builder after a repair round.

  Repairs regenerate deliverables with the worker's own build scripts, and
  those scripts write the worker's first, shorter register over the one the
  register pass completed (v7a: 37 -> 15, 49 -> 31 and 62 -> 40 rows), even
  when the repair prompt asks to re-run the builder. The builder replaces only
  the register, so the harness re-runs it itself. The deliverables are
  snapshotted first and restored when the builder fails or the deterministic
  gates get worse.

  Returns (gate result for the next round, outcome): outcome is "absent",
  "no snapshot", "failed", "worse" or "applied".
  """
  try:
    res = await session.exec(f"test -f {REGISTER_BUILDER}", timeout_sec=30)
  except (taskbridge.TaskError, RuntimeError):
    return gate, "absent"
  if res.get("exit_code") != 0:
    return gate, "absent"
  snap = await checkpoint.snapshot(session, f"pre-register-{tag}")
  if snap is None:  # cannot undo a bad rebuild, so leave the package alone
    await session.log(f"Register re-apply {when} skipped: no snapshot.")
    return gate, "no snapshot"
  try:
    res = await session.exec(f"python3 {REGISTER_BUILDER}", timeout_sec=300)
    ok = res.get("exit_code") == 0 and not res.get("timed_out")
    detail = (res.get("output") or "").strip()[-200:]
  except (taskbridge.TaskError, RuntimeError) as exc:
    ok, detail = False, str(exc)[:200]
  if not ok:
    restored = await checkpoint.restore(session, snap)
    await session.log(
        f"Register re-apply {when} failed ({detail});"
        + (" restored the deliverables." if restored else " restore failed.")
    )
    return gate, "failed"
  if gate is None or gate.get("skipped"):
    await session.log(f"Register re-applied {when}: {detail}")
    return gate, "applied"
  gate_new = await _gate_check(
      session, await checkpoint.list_produced(session),
      f"after register re-apply ({when})",
  )
  if not gate_new.get("skipped") and gates.score(gate_new) > gates.score(gate):
    if await checkpoint.restore(session, snap):
      await session.log(
          f"Register re-apply {when} raised hard gate findings"
          f" {gates.score(gate)} -> {gates.score(gate_new)}; restored."
      )
      return gate, "worse"
  await session.log(f"Register re-applied {when}: {detail}")
  return gate_new, "applied"


def _verdict(report: str) -> str:
  """Returns "pass", "fail" or "none" (no explicit verdict line found).

  The last VERDICT line wins (the verifier may restate it at the end). A
  missing verdict (verifier ran out of time / turns) is inconclusive and must
  not trigger a repair that could damage deliverables.
  """
  verdict = "none"
  for line in (report or "").splitlines():
    stripped = line.strip().strip("*#` ").upper()
    if stripped.startswith("VERDICT:"):
      body = stripped[len("VERDICT:"):]
      if "FAIL" in body:
        verdict = "fail"
      elif "PASS" in body:
        verdict = "pass"
  return verdict


async def solve(session: taskbridge.Session) -> str:
  """Main PE-Vericore task entrypoint called by taskbridge.run(solve)."""
  t0 = time.monotonic()
  mode = os.environ.get("HARNESS_MODE", HARNESS_MODE).strip().lower()
  enable_vision = mode != "no-vision"
  run_recon = mode not in ("no-recon", "direct")
  run_verify = mode not in ("no-verify", "direct")

  runner = llm_client.LLMRunner(session)
  await checkpoint.mark_start(session)
  if enable_vision and not await runner.probe_vision():
    enable_vision = False
    runner.images_supported = False
  registry = tools.ToolRegistry(session, enable_vision=enable_vision)
  mcp_section = await registry.connect_mcp()
  if not enable_vision:
    mcp_section = prompts.NO_VISION_NOTE + mcp_section

  total_left = session.time_left()
  await session.log(
      f"pe-vericore v2 starting | mode={mode} model={llm_client.MODEL} "
      f"effort(recon/worker/verify)={llm_client.RECON_EFFORT}/{llm_client.WORKER_EFFORT}/{llm_client.VERIFY_EFFORT} timeout={total_left}s mcp_tools={len(registry.mcp)}"
  )

  # Fast direct path for short timed tasks (e.g., smoke/MCP checks) or direct mode
  if mode == "direct" or (
      total_left is not None and total_left < DIRECT_THRESHOLD_SEC
  ):
    finish_margin = (
        FINISH_MARGIN_SEC
        if total_left is None
        else min(FINISH_MARGIN_SEC, max(total_left, 0.0) / 4.0)
    )
    direct = PhaseLoop(
        session,
        runner,
        registry,
        phase_name="direct",
        system_prompt=prompts.DIRECT_SYSTEM.format(
            workdir=session.workdir,
            mcp_section=mcp_section,
            minutes="unlimited"
            if total_left is None
            else str(max(1, int(total_left // 60))),
        ),
        read_only=False,
        reserve_sec=finish_margin,
        max_turns=DIRECT_MAX_TURNS,
        update_final_message=True,
        effort=llm_client.WORKER_EFFORT,
        budget_usd=llm_client.TASK_BUDGET_USD,
    )
    ans = await direct.run(session.instruction)
    await _log_metrics(
        session,
        runner,
        registry,
        mode,
        t0,
        verify_rounds=0,
        passed=True,
        phase_turns={"direct": direct.turns},
    )
    return ans

  budget = total_left if total_left is not None else 21600.0
  finish_margin = min(FINISH_MARGIN_SEC, budget * 0.05)
  # v7h: the register/edit-source rules only for instructions that ask for a
  # requirement register; memo requests get the v5 prompts.
  design = register_required(session.instruction)
  design_fields = prompts.design_rules(design)
  await session.log(f"Design rules: {'on' if design else 'off'}")

  # --- Phase 1: Reconnaissance & Contract Extraction ---
  ledger = ""
  recon_turns = 0
  if run_recon:
    recon_budget = max(MIN_PHASE_SEC, min(1500.0, budget * RECON_SHARE))
    recon_reserve = max(finish_margin, budget - recon_budget)
    await session.log(
        f"=== Phase 1: Recon (budget ~{int(recon_budget // 60)}m) ==="
    )
    recon = PhaseLoop(
        session,
        runner,
        registry,
        phase_name="phase1-recon",
        system_prompt=prompts.RECON_SYSTEM.format(
            workdir=session.workdir,
            mcp_section=mcp_section,
            phase_minutes=max(1, int(recon_budget // 60)),
            **design_fields,
        ),
        read_only=True,
        reserve_sec=recon_reserve,
        max_turns=RECON_MAX_TURNS,
        update_final_message=False,
        effort=llm_client.RECON_EFFORT,
        budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["recon"],
        wait_credit_floor=wait_credit_floor(recon_reserve, recon_budget, finish_margin),
    )
    ledger = await recon.run(
        "Inspect the workspace and any MCP apps, then produce the Engineering"
        " Contract Ledger for this task:\n\n"
        + session.instruction
    )
    recon_turns = recon.turns
    if ledger:
      await _persist_ledger(session, ledger)

  # --- Phase 2: Evidence-Backed Execution & Optimization ---
  left = session.time_left()
  if run_verify:
    verify_reserve = (
        finish_margin
        if left is None
        else max(
            finish_margin + MIN_PHASE_SEC,
            min(4200.0, left * VERIFY_RESERVE_SHARE),
        )
    )
  else:
    verify_reserve = finish_margin
  run_register = HARNESS_REGISTER and register_required(session.instruction)
  reg_window = register_window(left) if run_register else 0.0
  worker_reserve = verify_reserve + reg_window

  exec_minutes = (
      "unlimited"
      if left is None
      else str(max(1, int(max(0.0, left - worker_reserve) // 60)))
  )
  await session.log(
      f"=== Phase 2: Execute (budget ~{exec_minutes}m, reserve ~{int(worker_reserve // 60)}m"
      f"{f' incl. register pass ~{int(reg_window // 60)}m' if run_register else ''},"
      f" max_turns={WORKER_MAX_TURNS}) ==="
  )

  def no_deliverable_check(
      reserve: float,
  ) -> Callable[[], Awaitable[str | None]]:
    """Keeps a writing phase going once if it ends with nothing to be graded."""

    async def check() -> str | None:
      left_now = session.time_left()
      if left_now is not None and left_now - reserve < MIN_PHASE_SEC:
        return None
      if await checkpoint.query_produced(session) != []:
        return None  # files were produced, or the listing failed
      return (
          "No file has been created or changed in the task's deliverable"
          " locations yet, so nothing would be graded. The work is not"
          " complete: write the deliverables the task asks for now, check"
          " them, and only then reply with your structured summary."
      )

    return check

  worker = PhaseLoop(
      session,
      runner,
      registry,
      phase_name="phase2-execute",
      system_prompt=prompts.WORKER_SYSTEM.format(
          workdir=session.workdir,
          mcp_section=mcp_section,
          phase_minutes=exec_minutes,
          **design_fields,
      ),
      read_only=False,
      reserve_sec=worker_reserve,
      max_turns=WORKER_MAX_TURNS,
      update_final_message=True,
      effort=llm_client.WORKER_EFFORT,
      budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["worker"],
      finish_check=no_deliverable_check(worker_reserve),
  )
  if ledger:
    worker_prompt = (
        "### Original Task Instruction (Verbatim)\n"
        f"{session.instruction}\n\n"
        "### Phase 1 Engineering Contract Ledger\n"
        "(Use this as your starting map, and correct anything if the raw files"
        " show otherwise.)\n"
        f"{ledger}\n\n"
        "Execute the engineering task thoroughly using Python calculations,"
        " visual inspection of drawings/PDFs, hard-constraint checks, and"
        " optimization. Audit every deliverable before replying."
    )
  else:
    worker_prompt = session.instruction

  worker_summary = await worker.run(worker_prompt)
  worker_phase2_turns = worker.turns
  if worker_summary:
    session.final_message = worker_summary

  # --- Phase 2R: Requirement register pass (v7) ---
  gate: dict[str, Any] | None = None
  register_info: dict[str, Any] = {"required": run_register}
  register_live = False  # a kept register pass is re-applied after repairs
  if run_register:
    reg_summary, gate, info = await _register_pass(
        session,
        runner,
        registry,
        mcp_section=mcp_section,
        ledger=ledger,
        worker_summary=worker_summary,
        window=reg_window,
        min_reserve=verify_reserve,
        finish_margin=finish_margin,
    )
    register_info.update(info)
    if reg_summary:
      register_live = True
      worker_summary = (
          (worker_summary or "")
          + "\n\n## Requirement register pass\n"
          + reg_summary
      ).strip()
      session.final_message = worker_summary

  # --- Phase 3 & 4: Deterministic Gates + Independent Verification + Repair ---
  verify_rounds = 0
  verified_ok = False
  verdicts: list[str] = []
  rollbacks = 0
  verify_turns_total = 0
  repair_turns_total = 0
  gate_history: list[int] = []
  gate_overrides = 0
  fresh_repairs = 0
  max_rounds = MAX_VERIFY_ROUNDS if run_verify else 0
  for round_idx in range(1, max_rounds + 1):
    left = session.time_left()
    if left is not None and left < finish_margin + 2 * MIN_PHASE_SEC:
      await session.log(
          f"Skipping verify round {round_idx}: only {int(left)}s remaining"
      )
      break

    if llm_client.TASK_BUDGET_USD and runner.spent_usd() >= (
        llm_client.TASK_BUDGET_USD * BUDGET_SHARE["verify_start"]
    ):
      await session.log(
          f"Skipping verify round {round_idx}: cost budget"
          f" ${runner.spent_usd():.2f}/${llm_client.TASK_BUDGET_USD:.2f} used"
      )
      break
    verify_rounds = round_idx
    produced_now = await checkpoint.list_produced(session)
    produced_str = (
        "\n".join(
            f"  - {item['path']} ({item['size']} bytes)"
            for item in produced_now
        )
        if produced_now
        else "  (NONE — no files created or modified under guarded directories since task start!)"
    )
    if gate is None:
      gate = await _gate_check(session, produced_now, f"before verify round {round_idx}")
      gate_history.append(gates.score(gate))
    gate_text = gates.report(gate) if HARNESS_GATES else ""
    left = session.time_left()
    verify_window = (
        900.0
        if left is None
        else max(MIN_PHASE_SEC, min(1200.0, (left - finish_margin) * 0.40))
    )
    verify_reserve_now = (
        finish_margin
        if left is None
        else max(finish_margin, left - verify_window)
    )
    await session.log(
        f"=== Phase 3: Adversarial Verify Round {round_idx} (budget ~{int(verify_window // 60)}m) ==="
    )
    verifier = PhaseLoop(
        session,
        runner,
        registry,
        phase_name=f"phase3-verify-{round_idx}",
        system_prompt=prompts.VERIFIER_SYSTEM.format(
            workdir=session.workdir,
            mcp_section=mcp_section,
            phase_minutes=max(1, int(verify_window // 60)),
            **design_fields,
        ),
        read_only=True,
        reserve_sec=verify_reserve_now,
        max_turns=VERIFY_MAX_TURNS,
        update_final_message=False,
        effort=llm_client.VERIFY_EFFORT,
        budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["verify"],
        wait_credit_floor=wait_credit_floor(
            verify_reserve_now, verify_window, finish_margin
        ),
    )
    verify_prompt = (
        "### Original Task Instruction (Verbatim)\n"
        f"{session.instruction}\n\n"
        + (
            f"### Phase 1 Engineering Contract Ledger\n{ledger}\n\n"
            if ledger
            else ""
        )
        + "### Harness-Observed Files Created/Modified on Disk Since Task Start\n"
        f"{produced_str}\n\n"
        f"{gate_text}\n\n"
        "### Harness-Observed Tool Activity\n"
        f"{registry.audit_summary()}\n\n"
        "### Worker's Proposed Final Summary\n"
        f"{worker_summary}\n\n"
        "Audit every applicable Hard Gate now using audit_deliverable,"
        " audit_citations, Python recomputation, and visual/MCP inspection,"
        " then return VERDICT: PASS or VERDICT: FAIL."
    )
    report = await verifier.run(verify_prompt)
    verify_turns_total += verifier.turns
    report_digest = " | ".join(
        l.strip() for l in (report or "").splitlines() if l.strip()
    )[:1200]
    await session.log(
        f"Verify round {round_idx} result (turns={verifier.turns}):"
        f" {report_digest or '(empty)'}"
    )

    verdict = _verdict(report)
    if gates.score(gate) and verdict != "fail":
      # A model's PASS cannot outvote a failure measured by code.
      gate_overrides += 1
      await session.log(
          f"Verify round {round_idx}: verifier said {verdict.upper()}, but"
          f" {gates.score(gate)} deterministic gate failure(s) remain;"
          " repairing anyway."
      )
      verdict = "fail"
    verdicts.append(verdict)
    if verdict == "pass":
      verified_ok = True
      await session.log(f"Adversarial verification PASSED on round {round_idx}!")
      break
    if verdict == "none":
      await session.log(
          f"Verify round {round_idx} returned no explicit VERDICT;"
          " keeping current deliverables (no repair)."
      )
      break

    use_gates = HARNESS_GATES and gate is not None and not gate.get("skipped")
    floor = repair_floor(finish_margin, use_gates)
    left = session.time_left()
    if left is not None and left < floor + MIN_PHASE_SEC:
      await session.log(
          f"Skipping repair round {round_idx}: only {int(left)}s remaining"
      )
      break

    is_last_round = round_idx == max_rounds
    repair_reserve = (
        floor
        if is_last_round or left is None
        else max(floor + MIN_PHASE_SEC, left * 0.25)
    )
    gate_hard = gates.score(gate)
    fresh = repair_is_fresh(
        round_idx, gate_hard,
        window_sec=None if left is None else left - repair_reserve,
    )
    await session.log(
        f"=== Phase 4: Targeted Repair Round {round_idx}"
        f" ({'fresh context' if fresh else 'resumed worker'},"
        f" gate hard={gate_hard}, max_turns={REPAIR_MAX_TURNS}) ==="
    )
    snap = await checkpoint.snapshot(session, f"pre-repair-{round_idx}")
    guarded = snap is not None and bool(checkpoint.deliverable_paths(snap))
    if use_gates:
      score_before = 10 * gates.score(gate)
    elif guarded:
      score_before = await checkpoint.defect_score(
          session, checkpoint.deliverable_paths(snap)
      )
    else:
      score_before = 0
    summary_before = worker_summary
    mcp_calls_before = len(registry.mcp_action_log)
    repair_request = prompts.REPAIR_PROMPT.format(
        gate_report=gate_text, verifier_report=report or "(no report)"
    )
    if fresh:
      fresh_repairs += 1
      left = session.time_left()
      repairer = PhaseLoop(
          session,
          runner,
          registry,
          phase_name=f"phase4-repair-{round_idx}-fresh",
          system_prompt=prompts.REPAIR_FRESH_SYSTEM.format(
              workdir=session.workdir,
              mcp_section=mcp_section,
              phase_minutes="unlimited"
              if left is None
              else str(max(1, int(max(0.0, left - repair_reserve) // 60))),
          ),
          read_only=False,
          reserve_sec=repair_reserve,
          max_turns=REPAIR_MAX_TURNS,
          update_final_message=False,
          effort=llm_client.WORKER_EFFORT,
          budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["repair"],
          finish_check=no_deliverable_check(repair_reserve),
      )
      fresh_summary = await repairer.run(
          prompts.REPAIR_FRESH_PROMPT.format(
              instruction=session.instruction,
              ledger=ledger or "(no ledger was produced)",
              produced=produced_str,
              repair_request=repair_request,
              worker_summary=(worker_summary or "(none)")[:6000],
          )
      )
      repair_used_turns = repairer.turns
      if fresh_summary:
        worker_summary = (
            (worker_summary or "")
            + "\n\n## Corrections made after independent verification\n"
            + fresh_summary
        ).strip()
    else:
      turns_before_repair = worker.turns
      worker.phase_name = f"phase4-repair-{round_idx}"
      worker.budget_usd = llm_client.TASK_BUDGET_USD * BUDGET_SHARE["repair"]
      worker.finish_check = no_deliverable_check(repair_reserve)
      worker.finish_checked = False
      worker.intent_nudges = 0
      worker.runaways = 0
      worker.effort = llm_client.WORKER_EFFORT
      worker_summary = await worker.continue_with(
          repair_request,
          reserve_sec=repair_reserve,
          extra_turns=REPAIR_MAX_TURNS,
      )
      repair_used_turns = worker.turns - turns_before_repair
    repair_turns_total += repair_used_turns
    await session.log(
        f"Repair round {round_idx} completed in {repair_used_turns} turn(s)."
    )
    gate_after: dict[str, Any] | None = None
    if use_gates:
      gate_after = await _gate_check(
          session, await checkpoint.list_produced(session),
          f"after repair round {round_idx}",
      )
      gate_history.append(gates.score(gate_after))
      score_after = (
          score_before if gate_after.get("skipped")
          else 10 * gates.score(gate_after)
      )
    elif guarded:
      score_after = await checkpoint.defect_score(
          session, checkpoint.deliverable_paths(snap)
      )
    else:
      score_after = score_before
    await session.log(
        f"Repair round {round_idx} deterministic defect score:"
        f" {score_before} -> {score_after}"
    )
    if guarded:
      repair_used_mcp = len(registry.mcp_action_log) > mcp_calls_before
      if score_after > score_before and repair_used_mcp:
        # App actions cannot be undone; restoring files under a live app
        # would leave its state inconsistent, so keep the repaired state.
        await session.log(
            f"Repair round {round_idx} worsened the defect score but also"
            " acted on MCP apps; not rolling back."
        )
      elif score_after > score_before and await checkpoint.restore(
          session, snap
      ):
        rollbacks += 1
        worker_summary = summary_before
        session.final_message = summary_before
        await session.log(
            f"Repair round {round_idx} made deliverables worse; rolled back"
            " and stopping repairs."
        )
        break
    if register_live:
      gate_after, outcome = await _reapply_register(
          session, gate_after, f"after repair round {round_idx}", f"r{round_idx}"
      )
      register_info.setdefault("reapplied", []).append(outcome)
    # The next round verifies the repaired files against fresh gate results.
    gate = gate_after if use_gates else None
    if worker_summary:
      session.final_message = worker_summary

  await _log_metrics(
      session,
      runner,
      registry,
      mode,
      t0,
      verify_rounds=verify_rounds,
      passed=verified_ok,
      verdicts=verdicts,
      rollbacks=rollbacks,
      phase_turns={
          "recon": recon_turns,
          "worker": worker_phase2_turns,
          "register": register_info.get("turns", 0),
          "verify": verify_turns_total,
          "repair": repair_turns_total,
      },
      extra={
          "gates": HARNESS_GATES,
          "gate_hard": gate_history,
          "gate_overrides": gate_overrides,
          "repair_mode": REPAIR_MODE,
          "fresh_repairs": fresh_repairs,
          "model_failed_phases": list(MODEL_FAILED_PHASES),
          "intent_nudges": list(INTENT_NUDGES),
          "runaway_replies": list(RUNAWAYS),
          "retry_wait_sec": round(getattr(runner, "retry_wait_sec", 0.0)),
          "register": register_info,
      },
  )
  return (
      session.final_message
      or worker_summary
      or "Completed engineering deliverables."
  )


async def _log_metrics(
    session: taskbridge.Session,
    runner: llm_client.LLMRunner,
    registry: tools.ToolRegistry,
    mode: str,
    t0: float,
    *,
    verify_rounds: int,
    passed: bool,
    verdicts: list[str] | None = None,
    rollbacks: int = 0,
    phase_turns: dict[str, int] | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
  metrics = {
      "mode": mode,
      "model": llm_client.MODEL,
      "elapsed_sec": round(time.monotonic() - t0, 1),
      "llm_calls": runner.calls,
      "input_tokens": runner.total_input_tokens,
      "cache_read_tokens": runner.total_cache_read_tokens,
      "output_tokens": runner.total_output_tokens,
      "verify_rounds": verify_rounds,
      "verify_passed": passed,
      "verdicts": verdicts or [],
      "repair_rollbacks": rollbacks,
      "context_trims": getattr(runner, "trim_events", 0),
      "trim_at_tokens": llm_client.TRIM_AT_TOKENS,
      "est_cost_usd": round(runner.spent_usd(), 3),
      "task_budget_usd": llm_client.TASK_BUDGET_USD,
      "phase_turns": phase_turns or {},
      "effort": {
          "recon": llm_client.RECON_EFFORT,
          "worker": llm_client.WORKER_EFFORT,
          "verify": llm_client.VERIFY_EFFORT,
          "active": runner.effort_level,
      },
      "tool_counts": dict(registry.tool_counts),
      "modified_files": len(registry.modified_files),
      "mcp_calls": len(registry.mcp_action_log),
  }
  metrics.update(extra or {})
  await session.log("pe-vericore metrics: " + json.dumps(metrics))
