"""Local stand-in for Claude Opus 5.5 behind LiteLLM (no network, no cost).

Speaks the Anthropic Messages API (first-party `/v1/messages` and the Vertex AI
`:rawPredict` / `:streamRawPredict` routes, streaming and not), and rejects
every request the real model rejects, as documented for Claude Opus 5.5:

- thinking: only adaptive (or omitted); `enabled`/`budget_tokens` and
  `disabled` return 400. Sampling parameters (temperature/top_p/top_k) 400.
- forced tool_choice (`any` / `tool`) 400; `auto` and `none` are fine.
- effort (output_config.effort) must be low|medium|high|xhigh|max.
- no assistant prefill (the last message may not be an assistant turn).
- max_tokens 1..128000; at most 4 cache_control breakpoints.
- messages alternate correctly after merging; the first is a user turn; text
  blocks are non-empty; every tool_use is answered by a tool_result in the next
  user turn, tool_results first; tool_result ids exist in the previous turn.
- tool definitions: names ^[a-zA-Z0-9_-]{1,64}$, unique, input_schema an object
  schema without top-level anyOf/oneOf/allOf; history with tool blocks needs
  `tools`.
- images: base64 png/jpeg/gif/webp, at most 5 MB each, at most 100 per request,
  8000 px per side.
- preserved thinking (history-editing check, as on an enforced account): each
  thinking block's signature is bound to the exact prefix (system, tools, every
  earlier message) that produced it; replaying it after that prefix changed
  returns the documented 400.

It also plays a scripted engineering agent so the harness runs all phases, and
can inject faults (429, 529, mid-stream errors, refusals). GET /_stats reports
every request, violation and fault.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

SECRET = b"fake-opus-5-5"
MODEL = "claude-opus-5-5"
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
TOP_LEVEL = {
    "model", "messages", "system", "max_tokens", "stream", "tools",
    "tool_choice", "thinking", "output_config", "metadata", "stop_sequences",
    "anthropic_version", "container", "context_management", "service_tier",
    "inference_geo", "mcp_servers", "speed", "fallbacks", "diagnostics",
    "thread", "cache_control",
}
TOOL_NAME = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
MEDIA = {"image/png", "image/jpeg", "image/gif", "image/webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

# Paths the scripted agent works with (present in the mock evaluator's files).
PNG = "/app/input/A-101.png"
PDF = "/app/project/criteria.pdf"
REPORT = "/app/report.md"

LOCK = threading.Lock()
STATE: dict[str, Any] = {}


def reset(scenario: dict[str, Any] | None = None) -> None:
  with LOCK:
    STATE.clear()
    STATE.update({
        "scenario": scenario or {},
        "requests": 0,
        "violations": [],
        "faults": [],
        "status": {},
        "phases": {},
        "thinking_checked": 0,
        "thinking_sent": 0,
        "efforts": {},
        "thinking_cfg": {},
        "tool_choice": {},
        "max_images": 0,
        "max_tokens_seen": 0,
        "bodies": [],
        "progress": {},
    })


reset()


# --------------------------------------------------------------------------
# validation
# --------------------------------------------------------------------------
class Reject(Exception):

  def __init__(self, message: str, kind: str = "invalid_request_error",
               status: int = 400) -> None:
    super().__init__(message)
    self.message, self.kind, self.status = message, kind, status


def _blocks(content: Any) -> list[dict[str, Any]]:
  if isinstance(content, str):
    return [{"type": "text", "text": content}]
  return content if isinstance(content, list) else []


def canon(obj: Any) -> Any:
  """Drops cache_control and normalizes strings to text blocks."""
  if isinstance(obj, dict):
    out = {k: canon(v) for k, v in obj.items() if k != "cache_control"}
    if out.get("type") == "image":
      src = out.get("source") or {}
      out["source"] = {
          "type": src.get("type"),
          "media_type": src.get("media_type"),
          "sha": hashlib.sha256(str(src.get("data", "")).encode()).hexdigest(),
      }
    if out.get("type") == "tool_result" and "content" in out:
      out["content"] = canon(_blocks(out["content"]))
    return out
  if isinstance(obj, list):
    return [canon(v) for v in obj]
  return obj


def prefix_digest(body: dict[str, Any], upto: int) -> str:
  msgs = [
      {"role": m.get("role"), "content": canon(_blocks(m.get("content")))}
      for m in body.get("messages", [])[:upto]
  ]
  tools = [
      {k: canon(t.get(k)) for k in ("name", "description", "input_schema")}
      for t in body.get("tools") or []
  ]
  blob = json.dumps(
      {"system": canon(_blocks(body.get("system") or "")), "tools": tools,
       "messages": msgs, "model": MODEL},
      sort_keys=True, ensure_ascii=False,
  )
  return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def sign(digest: str) -> str:
  mac = hmac.new(SECRET, digest.encode(), hashlib.sha256).digest()
  return "Eq" + base64.b64encode(mac + digest.encode()[:16]).decode()


def validate(body: dict[str, Any], vertex: bool) -> None:
  extra = set(body) - TOP_LEVEL
  if extra:
    raise Reject(f"{sorted(extra)[0]}: Extra inputs are not permitted")
  if vertex:
    if body.get("anthropic_version") != "vertex-2023-10-16":
      raise Reject("anthropic_version: vertex-2023-10-16 is required on Vertex AI")
  elif body.get("model") != MODEL:
    raise Reject(f"model: {body.get('model')!r} not found", "not_found_error", 404)
  for p in ("temperature", "top_p", "top_k"):
    if p in body:
      raise Reject(f"{p}: is not supported on this model")
  mt = body.get("max_tokens")
  if not isinstance(mt, int) or not 1 <= mt <= 128000:
    raise Reject(f"max_tokens: must be 1..128000 (got {mt!r})")
  thinking = body.get("thinking")
  if thinking is not None:
    ttype = thinking.get("type") if isinstance(thinking, dict) else None
    if ttype != "adaptive":
      raise Reject(
          f"thinking.type: {ttype!r} is not supported on this model; omit"
          " `thinking` or use adaptive and set output_config.effort"
      )
    if "budget_tokens" in thinking:
      raise Reject("thinking.budget_tokens: is not supported on this model")
  oc = body.get("output_config")
  if oc is not None:
    eff = oc.get("effort") if isinstance(oc, dict) else None
    if eff is not None and eff not in EFFORTS:
      raise Reject(f"output_config.effort: {eff!r} is not a valid effort")
  tc = body.get("tool_choice")
  if isinstance(tc, dict) and tc.get("type") in ("any", "tool"):
    raise Reject(
        'tool_choice: type "tool" and "any" are not supported for this model.'
    )

  tools = body.get("tools") or []
  names = set()
  for i, t in enumerate(tools):
    name = t.get("name", "")
    if not TOOL_NAME.match(name or ""):
      raise Reject(f"tools.{i}.custom.name: String should match pattern"
                   " '^[a-zA-Z0-9_-]{1,64}$'")
    if name in names:
      raise Reject(f"tools: Tool names must be unique ({name})")
    names.add(name)
    schema = t.get("input_schema")
    if not isinstance(schema, dict) or schema.get("type") != "object":
      raise Reject(f"tools.{i}.custom.input_schema.type: Field required"
                   " (must be 'object')")
    for key in ("anyOf", "oneOf", "allOf"):
      if key in schema:
        raise Reject(f"tools.{i}.custom.input_schema: input_schema does not"
                     " support oneOf, allOf, or anyOf at the top level")

  marks = len(re.findall(r'"cache_control"', json.dumps(body)))
  if marks > 4:
    raise Reject(f"A maximum of 4 blocks with cache_control may be provided."
                 f" Found {marks}.")

  msgs = body.get("messages")
  if not isinstance(msgs, list) or not msgs:
    raise Reject("messages: at least one message is required")
  if msgs[0].get("role") != "user":
    raise Reject("messages.0.role: first message must use the 'user' role")
  if msgs[-1].get("role") == "assistant":
    raise Reject("This model does not support assistant message prefill. The"
                 " conversation must end with a user message.")
  images = 0
  prev_tool_ids: set[str] = set()
  prev_role = None
  has_tool_blocks = False
  for i, m in enumerate(msgs):
    role = m.get("role")
    if role not in ("user", "assistant"):
      raise Reject(f"messages.{i}.role: Input should be 'user' or 'assistant'")
    if role == prev_role:
      pass  # consecutive same-role turns are merged by the API
    content = m.get("content")
    if isinstance(content, str):
      if not content.strip():
        raise Reject(f"messages.{i}: all messages must have non-empty content"
                     " except for the optional final assistant message")
    elif not isinstance(content, list) or not content:
      raise Reject(f"messages.{i}: all messages must have non-empty content")
    blocks = _blocks(content)
    seen_non_result = False
    this_tool_ids: set[str] = set()
    answered: set[str] = set()
    for k, b in enumerate(blocks):
      btype = b.get("type")
      where = f"messages.{i}.content.{k}"
      if btype == "text":
        if not str(b.get("text", "")).strip():
          raise Reject(f"{where}: text content blocks must be non-empty")
        seen_non_result = True
      elif btype == "image":
        if role != "user":
          raise Reject(f"{where}: images are only allowed in user turns")
        src = b.get("source") or {}
        if src.get("type") != "base64" or src.get("media_type") not in MEDIA:
          raise Reject(f"{where}.source: unsupported image source/media type"
                       f" {src.get('media_type')!r}")
        data = src.get("data") or ""
        try:
          raw = base64.b64decode(data, validate=True)
        except Exception:  # pylint: disable=broad-exception-caught
          raise Reject(f"{where}.source.base64: invalid base64 data") from None
        if len(data) > MAX_IMAGE_BYTES:
          raise Reject(f"{where}.source.base64: image exceeds 5 MB maximum:"
                       f" {len(data)} bytes > {MAX_IMAGE_BYTES} bytes")
        w, h = _png_size(raw)
        if max(w, h) > 8000:
          raise Reject(f"{where}: image dimensions exceed max allowed size:"
                       " 8000 pixels")
        images += 1
        seen_non_result = True
      elif btype == "tool_use":
        has_tool_blocks = True
        if role != "assistant":
          raise Reject(f"{where}: tool_use blocks are only allowed in assistant"
                       " turns")
        if not isinstance(b.get("input"), dict):
          raise Reject(f"{where}.input: Input should be a valid dictionary")
        if b.get("name") not in names:
          raise Reject(f"{where}: tool_use names an undefined tool"
                       f" {b.get('name')!r}")
        this_tool_ids.add(b.get("id"))
      elif btype == "tool_result":
        has_tool_blocks = True
        if role != "user":
          raise Reject(f"{where}: tool_result blocks are only allowed in user"
                       " turns")
        if seen_non_result:
          raise Reject(f"{where}: tool_result blocks must come first in the"
                       " user turn, before any other content")
        tid = b.get("tool_use_id")
        if tid not in prev_tool_ids:
          raise Reject(f"{where}: unexpected `tool_use_id` found in"
                       f" `tool_result` blocks: {tid}. Each `tool_result` block"
                       " must have a corresponding `tool_use` block in the"
                       " previous message.")
        answered.add(tid)
        for c in _blocks(b.get("content", [])) if b.get("content") else []:
          if c.get("type") == "text" and not str(c.get("text", "")).strip():
            raise Reject(f"{where}.content: text content blocks must be"
                         " non-empty")
      elif btype in ("thinking", "redacted_thinking"):
        if role != "assistant":
          raise Reject(f"{where}: thinking blocks are only allowed in"
                       " assistant turns")
        STATE["thinking_sent"] += 1
        sig = b.get("signature") if btype == "thinking" else b.get("data")
        if not sig:
          raise Reject(f"{where}.signature: Field required")
        expected = sign(prefix_digest(body, i))
        STATE["thinking_checked"] += 1
        if sig != expected and not str(sig).endswith(expected):
          raise Reject(
              f"{where}: Invalid `signature` in `thinking` block. The block is"
              " bound to a different conversation. Remove the block, or set"
              " `thinking.block_binding.prefix_mismatch_behavior` to"
              ' "drop_block". That setting requires the'
              " `thinking-binding-controls-2026-08-01` beta header."
          )
      else:
        raise Reject(f"{where}.type: unsupported content block {btype!r}")
    if role == "user":
      missing = prev_tool_ids - answered
      if prev_tool_ids and missing:
        raise Reject(
            f"messages.{i}: `tool_use` ids were found without `tool_result`"
            f" blocks immediately after: {sorted(missing)[0]}. Each `tool_use`"
            " block must have a corresponding `tool_result` block in the next"
            " message."
        )
      prev_tool_ids = set()
    else:
      if prev_role == "assistant" and prev_tool_ids:
        raise Reject(f"messages.{i}: `tool_use` ids were found without"
                     " `tool_result` blocks immediately after")
      prev_tool_ids = this_tool_ids
    prev_role = role
  if has_tool_blocks and not tools:
    raise Reject("Requests which include `tool_use` or `tool_result` blocks"
                 " must define tools.")
  if images > 100:
    raise Reject(f"messages: too many images ({images} > 100)")
  STATE["max_images"] = max(STATE["max_images"], images)


def _png_size(raw: bytes) -> tuple[int, int]:
  if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 24:
    return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
  if raw[:2] == b"\xff\xd8":
    i = 2
    while i + 9 < len(raw):
      if raw[i] != 0xFF:
        break
      marker, size = raw[i + 1], int.from_bytes(raw[i + 2:i + 4], "big")
      if marker in (0xC0, 0xC1, 0xC2):
        return (int.from_bytes(raw[i + 7:i + 9], "big"),
                int.from_bytes(raw[i + 5:i + 7], "big"))
      i += 2 + size
  return 0, 0


# --------------------------------------------------------------------------
# scripted agent
# --------------------------------------------------------------------------
def _text_of(content: Any) -> str:
  return " ".join(
      str(b.get("text", "")) for b in _blocks(content) if b.get("type") == "text"
  )


def phase_of(body: dict[str, Any]) -> str:
  system = _text_of(body.get("system") or "")
  last_user = _text_of(body["messages"][-1].get("content"))
  if not body.get("tools"):
    return "probe"
  if "approaching the context threshold" in last_user:
    return "compact"
  if "Phase 1: Reconnaissance" in system:
    return "recon"
  if "Phase 3: Adversarial" in system:
    return "verify"
  if "Phase 2: Evidence-Backed" in system:
    history = " ".join(_text_of(m.get("content")) for m in body["messages"]
                       if m.get("role") == "user")
    return "repair" if "VERDICT: FAIL" in history else "worker"
  return "direct"


def tool_names(body: dict[str, Any]) -> list[str]:
  return [t["name"] for t in body.get("tools") or []]


def conv_key(phase: str, body: dict[str, Any]) -> str:
  """Identifies one conversation: phase + system prompt + first user turn."""
  first = _text_of(body["messages"][0].get("content"))[:4000]
  system = _text_of(body.get("system") or "")
  return phase + ":" + hashlib.sha256((system + "|" + first).encode()).hexdigest()[:16]


def plan(phase: str, body: dict[str, Any]) -> list[tuple[str, dict]]:
  """The scripted tool calls of each phase, in order."""
  names = tool_names(body)
  png = STATE["scenario"].get("png", PNG)
  mcp = next((n for n in names if "search" in n.lower()
              and n not in ("search_corpus",)), None)
  big = "python3 -c \"print('BIGOUT ' * 1500)\""
  if phase == "recon":
    steps = [
        ("bash", {"command": "ls -la /app"}),
        ("view_image", {"path": png}),
        ("render_pdf_pages", {"path": PDF, "pages": [1]}),
        ("bash", {"command": big}),
        ("read_file", {"path": REPORT}),
        ("view_image", {"path": png, "crop_box": [0, 0, 0.5, 0.5]}),
    ]
  elif phase == "worker":
    steps = [
        ("bash", {"command": big}),
        ("view_image", {"path": png}),
        ("view_image", {"path": png, "crop_box": [0.5, 0.5, 1, 1]}),
        ("bash", {"command": big}),
        ("render_pdf_pages", {"path": PDF, "pages": [1, 2]}),
        ("write_file", {"path": REPORT, "content": "# Report\nPASS_VALUE=41\n"
                        + "Detail line.\n" * 400}),
        ("bash", {"command": big}),
        ("view_image", {"path": png, "max_dim": 2400}),
        ("edit_file", {"path": REPORT, "old_text": "PASS_VALUE=41",
                       "new_text": "PASS_VALUE=42"}),
        ("bash", {"command": big}),
        ("audit_deliverable", {"path": REPORT}),
        ("bash", {"command": big}),
        ("view_image", {"path": png, "crop_box": [0.2, 0.2, 0.8, 0.8]}),
        ("bash", {"command": big}),
        ("read_file", {"path": REPORT, "start_line": 1, "end_line": 5}),
    ]
    if mcp:
      steps.insert(3, (mcp, {"query": "addendum"}))
  elif phase == "repair":
    steps = [
        ("read_file", {"path": REPORT, "start_line": 1, "end_line": 3}),
        ("view_image", {"path": png}),
        ("edit_file", {"path": REPORT, "old_text": "Detail line.",
                       "new_text": "Checked line.", "replace_all": True}),
        ("bash", {"command": big}),
    ]
  elif phase == "verify":
    steps = [
        ("read_file", {"path": REPORT, "start_line": 1, "end_line": 5}),
        ("audit_deliverable", {"path": REPORT}),
        ("view_image", {"path": png}),
    ]
  elif phase == "direct":
    task = _text_of(body["messages"][0].get("content"))
    results = " ".join(
        json.dumps(b.get("content")) for m in body["messages"]
        for b in _blocks(m.get("content")) if b.get("type") == "tool_result")
    if "hello.txt" in task:  # kit check smoke task
      steps = [("write_file", {"path": "/app/hello.txt", "content": "HELLO\n"})]
    elif "secret_word" in task:  # kit check MCP task
      word = re.search(r"MCP-[0-9A-F]{8}", results)
      tool = next((n for n in names if n.endswith("secret_word")), None)
      call = (tool, {}) if tool else (
          "mcp_call", {"tool": "apps__secret_word", "arguments": {}})
      steps = [call, ("write_file", {
          "path": "/app/mcp.txt",
          "content": (word.group(0) if word else "?") + "\n"})]
    elif "design memo" in task:  # kit check cancel task: keeps working
      steps = [("bash", {"command": f"echo step {i}; sleep 2"})
               for i in range(60)]
    else:
      steps = [
          ("bash", {"command": "ls -la"}),
          ("write_file", {"path": REPORT, "content": "smoke ok\n"}),
      ]
  else:
    steps = []
  return [(n, a) for n, a in steps if n in names]


def final_text(phase: str, body: dict[str, Any]) -> str:
  if phase == "verify":
    rounds = sum(1 for m in body["messages"] if m.get("role") == "user"
                 and "Worker's Proposed Final Summary" in _text_of(m.get("content")))
    fail_first = STATE["scenario"].get("verify_fail_first", True)
    history = json.dumps(body["messages"])[-4000:]
    if fail_first and "Checked line." not in history and not STATE.get("failed_once"):
      STATE["failed_once"] = True
      return ("VERDICT: FAIL\nDEFECTS:\n- [CRITICAL-GATE] /app/report.md detail"
              " lines are unchecked placeholders.")
    del rounds
    return "VERDICT: PASS\nCONFIRMED:\n- /app/report.md contains PASS_VALUE=42."
  if phase == "recon":
    return ("## Engineering Contract Ledger\nA. Deliverables: /app/report.md\n"
            "B. Hard constraints: PASS_VALUE must equal 42.\nF. Plan: compute,"
            " write, audit.")
  if phase == "compact":
    return ("Handoff: /app/report.md exists with PASS_VALUE=42; remaining:"
            " audit and finalize.")
  if phase == "probe":
    return "yellow purple green"
  if phase == "direct":
    return "done"
  return ("Summary: /app/report.md written with PASS_VALUE=42 and audited"
          " (audit_deliverable OK).")


def respond(body: dict[str, Any]) -> dict[str, Any]:
  """Builds the next assistant message (content blocks + stop reason)."""
  phase = phase_of(body)
  STATE["phases"][phase] = STATE["phases"].get(phase, 0) + 1
  tc = body.get("tool_choice") or {}
  digest = prefix_digest(body, len(body["messages"]))
  blocks: list[dict[str, Any]] = []
  n = STATE["requests"]
  if STATE["scenario"].get("redacted_every") and n % STATE["scenario"]["redacted_every"] == 0:
    blocks.append({"type": "redacted_thinking", "data": "R" + sign(digest)})
  else:
    blocks.append({"type": "thinking", "thinking": "", "signature": sign(digest)})
  if phase == "probe":
    blocks = [blocks[0], {"type": "text", "text": final_text(phase, body)}]
    return {"content": blocks, "stop_reason": "end_turn"}
  steps = plan(phase, body)
  key = conv_key(phase, body)
  done = STATE["progress"].get(key, 0)
  if tc.get("type") == "none" or phase == "compact" or done >= len(steps):
    blocks.append({"type": "text", "text": final_text(phase, body)})
    return {"content": blocks, "stop_reason": "end_turn"}
  name, args = steps[done]
  STATE["progress"][key] = done + 1
  if STATE["scenario"].get("preamble_text"):
    blocks.append({"type": "text", "text": f"Next: {name}."})
  blocks.append({"type": "tool_use", "id": f"toolu_{n:04d}_{done}",
                 "name": name, "input": args})
  if STATE["scenario"].get("parallel_calls") and name == "bash":
    blocks.append({"type": "tool_use", "id": f"toolu_{n:04d}_{done}b",
                   "name": "bash", "input": {"command": "echo parallel"}})
  return {"content": blocks, "stop_reason": "tool_use"}


def one_shot_reject(body: dict[str, Any]) -> tuple[str, str] | None:
  """Scenario `reject_once`: 400s the real API can send that the harness
  does not cause itself (each fires once)."""
  wanted = STATE["scenario"].get("reject_once") or []
  done = STATE.setdefault("rejected", [])
  text = json.dumps(body.get("messages", []))
  if "sig" in wanted and "sig" not in done and '"thinking"' in text       and '"signature"' in text:
    done.append("sig")
    return ("sig", "messages.3.content.0: Invalid `signature` in `thinking`"
            " block. The block is bound to a different conversation. Remove"
            " the block, or set `thinking.block_binding.prefix_mismatch_behavior`"
            ' to "drop_block".')
  if "image" in wanted and "image" not in done and '"type": "image"' in text       and body.get("tools"):
    done.append("image")
    return ("image", "messages.4.content.1.source.base64: image exceeds 5 MB"
            " maximum: 5400000 bytes > 5242880 bytes")
  if "context" in wanted and "context" not in done and STATE["requests"] >= 12:
    done.append("context")
    return ("context", "prompt is too long: 1050221 tokens > 1000000 maximum")
  return None


def pick_fault() -> str | None:
  sc = STATE["scenario"]
  for f in sc.get("faults", []):
    every, times = f.get("every", 0), f.get("times", 1)
    used = sum(1 for x in STATE["faults"] if x["kind"] == f["kind"])
    if every and STATE["requests"] % every == 0 and used < times:
      return f["kind"]
  return None


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
def usage_for(body: dict[str, Any]) -> dict[str, int]:
  """Rough token count: text chars / 4, 1600 per image (as the API bills)."""
  total, images = 0, 0

  def walk(x: Any) -> None:
    nonlocal total, images
    if isinstance(x, dict):
      if x.get("type") == "image":
        images += 1
        return
      for v in x.values():
        walk(v)
    elif isinstance(x, list):
      for v in x:
        walk(v)
    elif isinstance(x, str):
      total += len(x)

  walk({k: v for k, v in body.items() if k in ("system", "messages", "tools")})
  return {"input_tokens": total // 4 + 1600 * images, "output_tokens": 0,
          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}


class Handler(BaseHTTPRequestHandler):
  protocol_version = "HTTP/1.1"

  def log_message(self, *_a: Any) -> None:  # quiet
    pass

  def _json(self, status: int, obj: Any) -> None:
    data = json.dumps(obj).encode()
    self.send_response(status)
    self.send_header("Content-Type", "application/json")
    self.send_header("Content-Length", str(len(data)))
    self.end_headers()
    self.wfile.write(data)

  def do_GET(self) -> None:  # noqa: N802
    if self.path.startswith("/_stats"):
      with LOCK:
        out = {k: v for k, v in STATE.items() if k != "bodies"}
      self._json(200, out)
    elif self.path.startswith("/_last"):
      with LOCK:
        self._json(200, STATE["bodies"][-3:])
    else:
      self._json(404, {"error": "not found"})

  def do_POST(self) -> None:  # noqa: N802
    length = int(self.headers.get("Content-Length") or 0)
    raw = self.rfile.read(length)
    if self.path.startswith("/_scenario"):
      reset(json.loads(raw or b"{}"))
      self._json(200, {"ok": True})
      return
    vertex = ":rawPredict" in self.path or ":streamRawPredict" in self.path
    if not (vertex or self.path.rstrip("/").endswith("/v1/messages")):
      self._json(404, {"type": "error", "error": {"type": "not_found_error",
                                                  "message": self.path}})
      return
    try:
      body = json.loads(raw)
    except ValueError:
      self._json(400, {"type": "error", "error": {
          "type": "invalid_request_error", "message": "invalid JSON body"}})
      return
    stream = bool(body.get("stream")) or ":streamRawPredict" in self.path
    with LOCK:
      STATE["requests"] += 1
      n = STATE["requests"]
      STATE["bodies"] = (STATE["bodies"] + [body])[-5:]
      eff = (body.get("output_config") or {}).get("effort", "(default)")
      STATE["efforts"][eff] = STATE["efforts"].get(eff, 0) + 1
      th = json.dumps(body.get("thinking"), sort_keys=True)
      STATE["thinking_cfg"][th] = STATE["thinking_cfg"].get(th, 0) + 1
      tcs = json.dumps(body.get("tool_choice"), sort_keys=True)
      STATE["tool_choice"][tcs] = STATE["tool_choice"].get(tcs, 0) + 1
      STATE["max_tokens_seen"] = max(STATE["max_tokens_seen"],
                                     int(body.get("max_tokens") or 0))
      try:
        validate(body, vertex)
      except Reject as rej:
        STATE["violations"].append({"request": n, "status": rej.status,
                                    "message": rej.message,
                                    "phase": _safe_phase(body)})
        STATE["status"][str(rej.status)] = STATE["status"].get(str(rej.status), 0) + 1
        err = {"type": "error", "error": {"type": rej.kind,
                                          "message": rej.message}}
        self._json(rej.status, err)
        return
      STATE["tools_seen"] = {
          t.get("name"): sorted((t.get("input_schema") or {}).keys())
          for t in body.get("tools") or []
          if not str(t.get("name", "")).startswith(("bash", "read_", "search_c",
                                                    "audit_", "view_", "render_",
                                                    "write_", "edit_"))
      }
      once = one_shot_reject(body)
      if once:
        STATE["faults"].append({"request": n, "kind": "reject:" + once[0]})
        STATE["status"]["400"] = STATE["status"].get("400", 0) + 1
        self._json(400, {"type": "error", "error": {
            "type": "invalid_request_error", "message": once[1]}})
        return
      fault = pick_fault()
      if fault:
        STATE["faults"].append({"request": n, "kind": fault})
      progress = dict(STATE["progress"])
      msg = respond(body)
      if fault in ("midstream", "refusal", "max_tokens", "429", "529", "500",
                   "empty", "drop"):
        STATE["progress"] = progress  # a failed/replaced reply does not advance the script
    if fault in ("429", "529", "500"):
      status = int(fault)
      kind = {"429": "rate_limit_error", "529": "overloaded_error",
              "500": "api_error"}[fault]
      with LOCK:
        STATE["status"][fault] = STATE["status"].get(fault, 0) + 1
      self._json(status, {"type": "error", "error": {
          "type": kind, "message": "Simulated " + kind}})
      return
    if fault == "refusal":
      msg = {"content": [{"type": "text", "text": "I can't help with that."}],
             "stop_reason": "refusal"}
    if fault == "max_tokens":
      msg = {"content": [msg["content"][0]], "stop_reason": "max_tokens"}
    if fault == "empty":
      msg = {"content": [msg["content"][0]], "stop_reason": "end_turn"}
    with LOCK:
      STATE["status"]["200"] = STATE["status"].get("200", 0) + 1
    usage = usage_for(body)
    if not stream:
      out = {
          "id": f"msg_{n:05d}", "type": "message", "role": "assistant",
          "model": MODEL, "content": msg["content"],
          "stop_reason": msg["stop_reason"], "stop_sequence": None,
          "usage": {**usage, "output_tokens": 50},
      }
      if msg["stop_reason"] == "refusal":
        out["stop_details"] = {"type": "refusal", "category": "cyber",
                               "explanation": "simulated"}
      self._json(200, out)
      return
    self._sse(n, msg, usage, midstream=(fault == "midstream"),
              drop=(fault == "drop"))

  def _sse(self, n: int, msg: dict[str, Any], usage: dict[str, int],
           midstream: bool, drop: bool = False) -> None:
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Cache-Control", "no-cache")
    self.send_header("Connection", "close")
    self.end_headers()

    def ev(name: str, data: dict[str, Any]) -> None:
      self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
      self.wfile.flush()

    ev("message_start", {"type": "message_start", "message": {
        "id": f"msg_{n:05d}", "type": "message", "role": "assistant",
        "model": MODEL, "content": [], "stop_reason": None,
        "stop_sequence": None, "usage": {**usage, "output_tokens": 1}}})
    ev("ping", {"type": "ping"})
    for i, b in enumerate(msg["content"]):
      t = b["type"]
      if t == "thinking":
        ev("content_block_start", {"type": "content_block_start", "index": i,
                                   "content_block": {"type": "thinking",
                                                     "thinking": "",
                                                     "signature": ""}})
        ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                   "delta": {"type": "signature_delta",
                                             "signature": b["signature"]}})
      elif t == "redacted_thinking":
        ev("content_block_start", {"type": "content_block_start", "index": i,
                                   "content_block": b})
      elif t == "text":
        ev("content_block_start", {"type": "content_block_start", "index": i,
                                   "content_block": {"type": "text",
                                                     "text": ""}})
        text = b["text"]
        for j in range(0, len(text), 40):
          ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                     "delta": {"type": "text_delta",
                                               "text": text[j:j + 40]}})
      elif t == "tool_use":
        ev("content_block_start", {"type": "content_block_start", "index": i,
                                   "content_block": {"type": "tool_use",
                                                     "id": b["id"],
                                                     "name": b["name"],
                                                     "input": {}}})
        js = json.dumps(b["input"])
        for j in range(0, len(js), 60):
          ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                     "delta": {"type": "input_json_delta",
                                               "partial_json": js[j:j + 60]}})
      ev("content_block_stop", {"type": "content_block_stop", "index": i})
      if midstream and i == 0:
        ev("error", {"type": "error", "error": {"type": "overloaded_error",
                                                "message": "Overloaded"}})
        return
      if drop and i == 0:
        self.close_connection = True
        try:
          self.connection.shutdown(2)
        except OSError:
          pass
        return
    delta: dict[str, Any] = {"stop_reason": msg["stop_reason"],
                             "stop_sequence": None}
    if msg["stop_reason"] == "refusal":
      delta["stop_details"] = {"type": "refusal", "category": "cyber",
                               "explanation": "simulated"}
    ev("message_delta", {"type": "message_delta", "delta": delta,
                         "usage": {"output_tokens": 50}})
    ev("message_stop", {"type": "message_stop"})


def _safe_phase(body: dict[str, Any]) -> str:
  try:
    return phase_of(body)
  except Exception:  # pylint: disable=broad-exception-caught
    return "?"


def main() -> None:
  port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8799))
  server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
  print(f"fake opus 5.5 listening on {port}", flush=True)
  server.serve_forever()


if __name__ == "__main__":
  main()
