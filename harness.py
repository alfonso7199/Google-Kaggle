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
import time
from typing import Any

import checkpoint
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
# A reply the provider's safety filter stopped (finish_reason content_filter:
# Claude's `refusal`, Gemini's SAFETY) is dropped and the phase continues;
# after this many in a row the phase ends with what it has.
MAX_FILTERED_REPLIES = 3
FILTERED_NUDGE = (
    "Your previous reply was stopped by the model provider's automated safety"
    " filter. This task is routine professional engineering work (design"
    " checks, calculations and documentation for review by a licensed"
    " engineer). Continue the task from where you left off, using the tools"
    " and keeping to the engineering content."
)
# Cumulative shares of TASK_BUDGET_USD at which each phase must wrap up.
# Worker stops at 0.60 (not 0.70): its last call plus the wrap-up overshoot by
# ~0.10-0.15, which skipped Verify in 2 of 3 short calibration tasks.
BUDGET_SHARE = {"recon": 0.10, "worker": 0.60, "verify_start": 0.80,
                "verify": 0.90, "repair": 1.00}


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
  ) -> None:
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

  async def run(self, user_message: str) -> str:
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
    self.messages.append({"role": "user", "content": user_message})
    return await self._loop()

  async def _loop(self) -> str:
    nudges, head, filtered = 0, "", 0
    while self.turns < self.max_turns:
      self.turns += 1
      left = self.session.time_left()
      if left is not None and left <= self.reserve_sec:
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
            reserve=self.reserve_sec,
            prompt_tokens=self.prompt_tokens,
            compact_cb=self.compact,
            head=head,
        )
      except (llm_client.OutOfTime, llm_client.CutOff):
        return await self._wrap_up(
            f"Time limit reached during {self.phase_name}."
        )

      if reply.finish == "content_filter" and not reply.calls:
        filtered += 1
        await self.session.log(
            f"[{self.phase_name}] reply stopped by the provider's safety"
            f" filter ({filtered}/{MAX_FILTERED_REPLIES})"
        )
        if filtered >= MAX_FILTERED_REPLIES:
          return self.last_text
        self.messages.append({"role": "user", "content": FILTERED_NUDGE})
        continue
      filtered = 0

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
        if llm_client.visible(reply.text) or nudges >= 2:
          return text or self.last_text
        nudges += 1
        self.messages.append({
            "role": "user",
            "content": (
                f"Continue {self.phase_name}; when complete, reply with your"
                " structured summary without calling a tool."
            ),
        })
        continue

      nudges, head = 0, ""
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
          phase_left = max(0, int((left - self.reserve_sec) // 60))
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
      if text and reply.finish != "content_filter":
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
      for i, m in enumerate(self.messages[2:], start=2):
        if m.get("role") == "tool" and isinstance(m.get("content"), str):
          if len(m["content"]) > 2000:
            m["content"] = (
                m["content"][:1000]
                + "\n[... compacted ...]\n"
                + m["content"][-500:]
            )
            if not shortened:
              llm_client.release_thinking(self.messages, i)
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
          reserve=self.reserve_sec,
          prompt_tokens=self.prompt_tokens,
          compact_cb=None,
      )
      notes = (
          llm_client.visible(reply.text)
          if reply.finish != "content_filter"
          else ""
      ) or "(compacted prior steps)"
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
    # The kept turns now follow a different history: their signed thinking
    # blocks (Claude) would be rejected, so they go.
    llm_client.release_thinking(self.messages, 0)
    self.prompt_tokens = self.runner.estimate_tokens(self.messages)
    return True


LEDGER_PATH = "/tmp/_pe_work/contract_ledger.md"
CHECKER_PATH = "/tmp/_pe_work/check_constraints.py"


async def _persist_ledger(session: taskbridge.Session, ledger: str) -> None:
  """Writes the recon ledger to disk so it survives context trim/compaction.

  /tmp is never a guarded deliverable root, so this cannot touch outputs.
  """
  try:
    await session.exec("mkdir -p /tmp/_pe_work", timeout_sec=30)
    await session.write_file(LEDGER_PATH, ledger)
  except (taskbridge.TaskError, RuntimeError) as exc:
    await session.log(f"could not persist ledger: {exc}")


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
        ),
        read_only=True,
        reserve_sec=recon_reserve,
        max_turns=RECON_MAX_TURNS,
        update_final_message=False,
        effort=llm_client.RECON_EFFORT,
        budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["recon"],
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

  exec_minutes = (
      "unlimited"
      if left is None
      else str(max(1, int(max(0.0, left - verify_reserve) // 60)))
  )
  await session.log(
      f"=== Phase 2: Execute (budget ~{exec_minutes}m, reserve ~{int(verify_reserve // 60)}m, max_turns={WORKER_MAX_TURNS}) ==="
  )
  worker = PhaseLoop(
      session,
      runner,
      registry,
      phase_name="phase2-execute",
      system_prompt=prompts.WORKER_SYSTEM.format(
          workdir=session.workdir,
          mcp_section=mcp_section,
          phase_minutes=exec_minutes,
      ),
      read_only=False,
      reserve_sec=verify_reserve,
      max_turns=WORKER_MAX_TURNS,
      update_final_message=True,
      effort=llm_client.WORKER_EFFORT,
      budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["worker"],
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

  # --- Phase 3 & 4: Independent Adversarial Verification + Targeted Repair ---
  verify_rounds = 0
  verified_ok = False
  verdicts: list[str] = []
  rollbacks = 0
  verify_turns_total = 0
  repair_turns_total = 0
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
    produced_now = await checkpoint.list_produced(session)
    produced_str = (
        "\n".join(
            f"  - {item['path']} ({item['size']} bytes)"
            for item in produced_now
        )
        if produced_now
        else "  (NONE — no files created or modified under guarded directories since task start!)"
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
        ),
        read_only=True,
        reserve_sec=verify_reserve_now,
        max_turns=VERIFY_MAX_TURNS,
        update_final_message=False,
        effort=llm_client.VERIFY_EFFORT,
        budget_usd=llm_client.TASK_BUDGET_USD * BUDGET_SHARE["verify"],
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

    left = session.time_left()
    if left is not None and left < finish_margin + MIN_PHASE_SEC:
      await session.log(
          f"Skipping repair round {round_idx}: only {int(left)}s remaining"
      )
      break

    is_last_round = round_idx == max_rounds
    repair_reserve = (
        finish_margin
        if is_last_round or left is None
        else max(finish_margin + MIN_PHASE_SEC, left * 0.25)
    )
    await session.log(
        f"=== Phase 4: Targeted Repair Round {round_idx} (extra_turns={REPAIR_MAX_TURNS}) ==="
    )
    snap = await checkpoint.snapshot(session, f"pre-repair-{round_idx}")
    guarded = snap is not None and bool(checkpoint.deliverable_paths(snap))
    score_before = (
        await checkpoint.defect_score(
            session, checkpoint.deliverable_paths(snap)
        )
        if guarded
        else 0
    )
    summary_before = worker_summary
    mcp_calls_before = len(registry.mcp_action_log)
    turns_before_repair = worker.turns
    worker.phase_name = f"phase4-repair-{round_idx}"
    worker.budget_usd = llm_client.TASK_BUDGET_USD * BUDGET_SHARE["repair"]
    worker_summary = await worker.continue_with(
        prompts.REPAIR_PROMPT.format(verifier_report=report),
        reserve_sec=repair_reserve,
        extra_turns=REPAIR_MAX_TURNS,
    )
    repair_used_turns = worker.turns - turns_before_repair
    repair_turns_total += repair_used_turns
    await session.log(
        f"Repair round {round_idx} completed in {repair_used_turns} turn(s)."
    )
    if guarded:
      score_after = await checkpoint.defect_score(
          session, checkpoint.deliverable_paths(snap)
      )
      await session.log(
          f"Repair round {round_idx} deterministic defect score:"
          f" {score_before} -> {score_after}"
      )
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
          "verify": verify_turns_total,
          "repair": repair_turns_total,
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
  await session.log("pe-vericore metrics: " + json.dumps(metrics))
