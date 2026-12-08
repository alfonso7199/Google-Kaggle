# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""Model-agnostic streaming LLM client for PLE-Bench (Claude, Gemini, OpenAI, open-weight).

Handles:
- Streaming Chat Completions + Responses API fallback (GPT-6)
- Claude explicit prompt caching (`cache_control: {"type": "ephemeral"}`)
- Claude signed `thinking_blocks` preservation and filtering
- Gemini `extra_content` thought-signature preservation
- Multimodal image injection with automatic LRU image eviction (Pareto cost control)
- Full HTTP 400 / in-stream error remediation and deadline-aware exponential retries
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import types
from typing import Any

import openai
import taskbridge

MODEL = os.environ.get("MODEL_NAME", "")
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
_DEFAULT_PHASE_EFFORT = "high"
_SUPPORTS_MAX = any(m in MODEL.lower() for m in MAX_EFFORT_MODELS)


def _clamp_effort(level: str) -> str:
  """Clamps `max`/`xhigh` to `high` for models that reject `max` (e.g. Gemini 3, gpt-oss)."""
  lv = (level or "").strip().lower()
  if lv in ("max", "xhigh") and not _SUPPORTS_MAX:
    return "high"
  return lv


# Per-phase effort (Pareto cost control). Explicit REASONING_EFFORT overrides all.
# Recon gets the deep budget (one-off, sets the contract); the long worker loop
# and the verifier run at `high` unless overridden.
RECON_EFFORT = _clamp_effort(
    os.environ.get("REASONING_EFFORT") or os.environ.get("RECON_EFFORT", EFFORT)
)
WORKER_EFFORT = _clamp_effort(
    os.environ.get("REASONING_EFFORT")
    or os.environ.get("WORKER_EFFORT", _DEFAULT_PHASE_EFFORT)
)
VERIFY_EFFORT = _clamp_effort(
    os.environ.get("REASONING_EFFORT")
    or os.environ.get("VERIFY_EFFORT", _DEFAULT_PHASE_EFFORT)
)
# LiteLLM sometimes wraps request-validation errors from the upstream provider
# as HTTP 500 (e.g. "litellm.APIConnectionError: Invalid reasoning effort: max").
# Such 500s get one pass through _remedy(); if nothing applies, they are still
# retried like any other 5xx.
PROXY_BAD_REQUEST = re.compile(
    r"BadRequestError|invalid[ _]?(argument|request|reasoning|value|parameter)"
    r"|reasoning[._ ]effort|not supported|unsupported|context[ _]?(window|length)"
    r"|maximum context|max_completion_tokens|image_url",
    re.I,
)
# When an endpoint rejects an effort value, try the next lower one.
EFFORT_FALLBACK = {"max": "high", "xhigh": "high", "high": "medium"}
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "145000"))
MAX_IMAGES_IN_CONTEXT = int(os.environ.get("MAX_IMAGES_IN_CONTEXT", "3"))
KEEP_RECENT_RESULTS = 12
# Cheap context trim (no LLM call) that runs long before LLM compaction.
# Every turn re-sends the whole history, so input tokens (not output) are
# ~90 % of the bill. Old bulky tool outputs and file contents the model already
# wrote to disk are elided; the most recent results stay verbatim. 0 disables.
TRIM_AT_TOKENS = int(os.environ.get("TRIM_AT_TOKENS", "70000"))
TRIM_KEEP_RECENT = int(os.environ.get("TRIM_KEEP_RECENT", "8"))
TRIM_MAX_CHARS = 1500
# Minimum turns between trims: each trim breaks the prompt cache once. (A
# token-estimate re-arm was tried first; Gemini thought signatures inflate
# estimate_tokens, which pushed the next trim to ~370k and disabled it.)
TRIM_MIN_TURNS = int(os.environ.get("TRIM_MIN_TURNS", "10"))
# Per-task spend ceiling in USD (0 = off). Phases wrap up when they reach their
# share of it. PRICE_PER_MTOK = "input,cached_input,output" USD per 1M tokens;
# without it the price comes from MODEL_PRICES (GCP bill / SKU table, Nov 2026;
# cache priced as full input where the SKU lists no cache rate), so one yaml
# works for every model. Unknown models fall back to the most expensive known
# rate (the cap then stops early rather than late).
TASK_BUDGET_USD = float(os.environ.get("TASK_BUDGET_USD", "0") or 0)
MODEL_PRICES = {
    "gemini-3.8-flash": (1.5, 0.15, 7.5),
    "gemini-4-hydrogen": (1.5, 0.075, 7.5),
    "gemini-4-neon": (3.0, 0.15, 15.0),
    "gemini-4-carbon": (4.0, 0.2, 20.0),
    "gemini-4-argon": (3.9, 0.2, 19.5),
    "gemma-4-26b": (0.15, 0.15, 0.6),
    "gpt-oss-120b": (0.09, 0.09, 0.36),
    "glm-5.2": (1.4, 1.4, 4.4),
    "claude-opus-5-5": (4.0, 0.2, 20.0),
}


def _price_per_mtok() -> tuple[float, ...]:
  env = os.environ.get("PRICE_PER_MTOK", "").strip()
  if env:
    return tuple(float(x) for x in env.split(","))
  name = MODEL.lower()
  for key, price in MODEL_PRICES.items():
    if key in name:
      return price
  return max(MODEL_PRICES.values(), key=lambda p: p[0] + p[2])


PRICE_PER_MTOK = _price_per_mtok()
TRIM_HEAD, TRIM_TAIL = 700, 300
MIN_OUTPUT = 1024
UNREAD_KEEP = 600
CONTEXT_MARGIN = 1024
# Rate limits (429) and overloads (529/503) on shared endpoints can last many
# minutes; the time-left check in complete() still stops waiting before a
# phase runs out of time.
RETRY_WAITS = (5, 15, 30, 60, 120, 180, 240, 300, 300)
# Claude (Opus 5.5 and later) binds each signed thinking block to the exact
# conversation before it; replaying one after an earlier turn was edited is
# rejected with HTTP 400 until the block is removed.
THINKING_REJECTED = re.compile(
    r"signature[^.]{0,80}thinking|thinking[^.]{0,80}signature"
    r"|bound to a different conversation|prefix_mismatch",
    re.I,
)
# Claude rejects images over 5 MB (or 8000 px); drop images and retry.
IMAGE_TOO_LARGE = re.compile(
    r"image exceeds|image dimensions exceed|image (is )?too large"
    r"|exceeds? (the )?(maximum|max)[^.]{0,40}image",
    re.I,
)

CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
IMAGE_UNSUPPORTED = re.compile(
    r"image_url|multimodal|vision|does not support images|unsupported.*image",
    re.I,
)
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}


VISION_PROBE = os.environ.get("VISION_PROBE", "1") == "1"


def probe_png(size: int = 96) -> str:
  """Valid PNG with 3 vertical stripes: yellow | purple | green (built without PIL).

  Avoids high-prior 2-colour pairs like red/blue that blind text-only models
  occasionally guess by chance when forced to output two words.
  """
  import base64, struct, zlib  # pylint: disable=import-outside-toplevel,multiple-imports
  third = size // 3
  rest = size - 2 * third
  row = (
      b"\x00"
      + b"\xff\xff\x00" * third   # yellow
      + b"\x80\x00\x80" * third   # purple
      + b"\x00\xcc\x00" * rest    # green
  )

  def chunk(tag: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

  png = (b"\x89PNG\r\n\x1a\n"
         + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
         + chunk(b"IDAT", zlib.compress(row * size)) + chunk(b"IEND", b""))
  return base64.b64encode(png).decode()


def make_client() -> openai.AsyncOpenAI:
  return openai.AsyncOpenAI(
      base_url=os.environ.get("MODEL_BASE_URL")
      or os.environ.get("OPENAI_BASE_URL"),
      api_key=os.environ.get("MODEL_API_KEY")
      or os.environ.get("OPENAI_API_KEY")
      or "none",
      max_retries=0,
      timeout=900,
  )


def visible(text: str) -> str:
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  def reject(constant: str) -> None:
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def merged(old: Any, new: Any, key: str = "") -> Any:
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def signed(block: Any) -> bool:
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def release_thinking(messages: list[dict[str, Any]], start: int = 0) -> int:
  """Drops signed thinking blocks from assistant turns at index >= `start`.

  Called whenever the harness edits an earlier turn (image eviction, context
  trim, compaction): Claude signs each thinking block for the exact history
  before it, so blocks after an edit are no longer valid and the API rejects
  the request (HTTP 400) until they are removed. Turns before `start` keep
  theirs. Gemini thought signatures (`extra_content`) are not touched.
  Returns the number of blocks removed.
  """
  removed = 0
  for m in messages[max(0, start):]:
    if m.get("role") != "assistant":
      continue
    blocks = m.get("thinking_blocks")
    if isinstance(blocks, list) and blocks:
      removed += len(blocks)
      m["thinking_blocks"] = []
    fields = m.get("provider_specific_fields")
    if isinstance(fields, dict) and fields.get("thinking_blocks"):
      removed += len(fields["thinking_blocks"])
      m["provider_specific_fields"] = {**fields, "thinking_blocks": []}
    if m.pop("reasoning_content", None):
      removed += 1
  return removed


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Adds Claude prompt-cache breakpoints on system prompt and newest message."""
  if not CACHE_MARK or not messages:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m = out[i]
    content = m.get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    elif isinstance(content, list) and content:
      blocks = list(content)
      last_block = blocks[-1]
      if isinstance(last_block, dict) and last_block.get("type") == "text":
        blocks[-1] = {**last_block, "cache_control": {"type": "ephemeral"}}
        out[i] = {**m, "content": blocks}
      else:
        out[i] = {**m, "cache_control": {"type": "ephemeral"}}
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def evict_old_images(
    messages: list[dict[str, Any]], max_images: int = MAX_IMAGES_IN_CONTEXT
) -> int:
  """Keeps at most `max_images` multimodal image blocks in context.

  Replaces older image_url parts with compact text placeholders so long
  multimodal trajectories remain Pareto cost-efficient. Every edit of an old
  message invalidates the provider's prompt cache from that point on, so when
  the limit is exceeded it evicts down to max_images - 1 (hysteresis): one
  cache break every two new images instead of one per image.
  """
  locations: list[tuple[int, int, str]] = []
  for mi, msg in enumerate(messages):
    content = msg.get("content")
    if isinstance(content, list):
      for bi, block in enumerate(content):
        if isinstance(block, dict) and block.get("type") == "image_url":
          label = str(block.get("_label") or "viewed image")
          locations.append((mi, bi, label))
  if len(locations) <= max_images:
    return 0
  keep = max_images - 1 if max_images >= 2 else max_images
  to_evict = locations[: len(locations) - keep]
  for mi, bi, label in to_evict:
    messages[mi]["content"][bi] = {
        "type": "text",
        "text": (
            f"[Image evicted from active context to save tokens: {label}. "
            "Call view_image or render_pdf_pages again if you need to re-examine it.]"
        ),
    }
  release_thinking(messages, to_evict[0][0])
  return len(to_evict)


def _elide(text: str, what: str) -> str:
  cut = len(text) - TRIM_HEAD - TRIM_TAIL
  return (
      text[:TRIM_HEAD]
      + f"\n[... {cut} chars of this old {what} elided to save context; re-run"
      " the command or read the file again if you need them ...]\n"
      + text[-TRIM_TAIL:]
  )


def trim_old_context(
    messages: list[dict[str, Any]], keep_recent: int = TRIM_KEEP_RECENT
) -> int:
  """Elides bulky old tool outputs and tool-call payloads in place.

  The last `keep_recent` tool results stay verbatim, as do system/user
  messages (instruction, ledger, compaction notes) and assistant prose. Older
  tool results over TRIM_MAX_CHARS keep their head and tail. Older tool-call
  arguments over TRIM_MAX_CHARS (typically write_file contents, already on
  disk) are replaced by a small valid JSON stub keeping short fields like the
  path. Returns the number of characters removed.
  """
  tool_idx = [i for i, m in enumerate(messages) if m.get("role") == "tool"]
  if len(tool_idx) <= keep_recent:
    return 0
  boundary = tool_idx[-keep_recent] if keep_recent > 0 else len(messages)
  saved = 0
  first: int | None = None
  for i in range(boundary):
    m = messages[i]
    if m.get("role") == "tool" and isinstance(m.get("content"), str):
      c = m["content"]
      if len(c) > TRIM_MAX_CHARS and "chars of this old" not in c:
        m["content"] = _elide(c, "tool output")
        saved += len(c) - len(m["content"])
        first = i if first is None else first
    elif m.get("role") == "assistant":
      for call in m.get("tool_calls") or []:
        fn = call.get("function") or {}
        args = fn.get("arguments")
        if not isinstance(args, str) or len(args) <= TRIM_MAX_CHARS:
          continue
        try:
          parsed = json.loads(args)
        except ValueError:
          parsed = None
        stub: dict[str, Any] = {}
        if isinstance(parsed, dict):
          stub = {k: v for k, v in parsed.items()
                  if isinstance(v, (int, float, bool))
                  or (isinstance(v, str) and len(v) <= 300)}
        stub["_elided"] = (
            f"{len(args)} chars of old tool-call arguments elided to save"
            " context (any written file is on disk; read it if needed)"
        )
        fn["arguments"] = json.dumps(stub)
        saved += len(args) - len(fn["arguments"])
        first = i if first is None else first
  if first is not None:
    release_thinking(messages, first)
  return saved


def sanitize_wire_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Strips internal metadata keys (e.g. `_label`) before sending over the wire."""
  cleaned: list[dict[str, Any]] = []
  for msg in messages:
    content = msg.get("content")
    if isinstance(content, list):
      blocks = []
      for b in content:
        if isinstance(b, dict) and any(k.startswith("_") for k in b):
          blocks.append({k: v for k, v in b.items() if not k.startswith("_")})
        else:
          blocks.append(b)
      cleaned.append({**msg, "content": blocks})
    else:
      cleaned.append(msg)
  return cleaned


def strip_all_images(messages: list[dict[str, Any]]) -> bool:
  """Fallback when a text-only endpoint rejects `image_url` blocks."""
  changed = False
  first: int | None = None
  for i, msg in enumerate(messages):
    content = msg.get("content")
    if isinstance(content, list):
      new_blocks = []
      for b in content:
        if isinstance(b, dict) and b.get("type") == "image_url":
          label = b.get("_label") or "image"
          new_blocks.append({
              "type": "text",
              "text": (
                  f"[Image omitted because this model endpoint is text-only: {label}. "
                  "Use Python OCR/PDF/DXF inspection in bash instead.]"
              ),
          })
          changed = True
          first = i if first is None else first
        else:
          new_blocks.append(b)
      msg["content"] = new_blocks
  if first is not None:
    release_thinking(messages, first)
  return changed


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        converted = []
        for b in content:
          if isinstance(b, dict) and b.get("type") == "image_url":
            url = (b.get("image_url") or {}).get("url", "")
            converted.append({"type": "input_image", "image_url": url})
          elif isinstance(b, dict) and b.get("type") == "text":
            converted.append({"type": "input_text", "text": b.get("text", "")})
        items.append({"role": m["role"], "content": converted})
      else:
        items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class Reply:
  """Accumulates a streamed model response and its tool calls."""

  def __init__(self) -> None:
    self.text = ""
    self.reasoning = ""
    self.calls: dict[int, dict[str, Any]] = {}
    self.usage: Any = None
    self.finish: str | None = None
    self.extra: dict[str, Any] = {}
    self._by_index: dict[Any, int] = {}
    self._by_id: dict[str, int] = {}
    self._last: int | None = None

  def add_call(self, part: Any) -> None:
    index = getattr(part, "index", None)
    call_id = getattr(part, "id", None) or ""
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if key is not None and call_id and self.calls[key]["id"] not in ("", call_id):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    msg: dict[str, Any] = {
        **self.extra,
        "role": "assistant",
        "content": self.text or None,
    }
    if self.calls:
      msg["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      msg["reasoning_content"] = self.reasoning
    return drop_thinking(msg, unless=signed)


class OutOfTime(Exception):
  pass


class CutOff(asyncio.TimeoutError):
  pass


class StreamBadRequest(openai.OpenAIError):
  pass


class StreamCut(openai.OpenAIError):
  pass


def stream_error(error: Any) -> openai.OpenAIError:
  def field(name: str) -> Any:
    return error.get(name) if isinstance(error, dict) else getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class LLMRunner:
  """Stateful streaming LLM caller shared across phases of one task session."""

  def __init__(self, session: taskbridge.Session) -> None:
    self.session = session
    self.client = make_client()
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
    self.context_window: int | None = None
    self.max_output = self.output_ceiling
    self.token_limit = "max_completion_tokens"
    self.effort: dict[str, Any] = {"reasoning_effort": EFFORT}
    self.effort_supported = True
    self.rejected_efforts: set[str | None] = set()
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.images_supported = True
    # Telemetry for Pareto budgeting
    self.total_input_tokens = 0
    self.total_output_tokens = 0
    self.total_cache_read_tokens = 0
    self.calls = 0

  def spent_usd(self) -> float:
    """Estimated spend so far, from provider-reported usage."""
    p_in, p_cache, p_out = (list(PRICE_PER_MTOK) + [0.0, 0.0, 0.0])[:3]
    uncached = max(0, self.total_input_tokens - self.total_cache_read_tokens)
    return (uncached * p_in + self.total_cache_read_tokens * p_cache
            + self.total_output_tokens * p_out) / 1e6

  def set_effort(self, level: str | None) -> None:
    """Selects the reasoning effort for the next calls (per harness phase).

    Levels the endpoint already rejected are downgraded via EFFORT_FALLBACK;
    if the endpoint rejects the parameter entirely it stays disabled.
    """
    if not self.effort_supported or not level:
      return
    while level in self.rejected_efforts:
      level = EFFORT_FALLBACK.get(level)
      if not level:
        self.effort = {}
        return
    self.effort = {"reasoning_effort": level}

  @property
  def effort_level(self) -> str:
    return str(self.effort.get("reasoning_effort") or "none")

  async def probe_vision(self) -> bool:
    """Checks once whether the model really sees images.

    Some endpoints accept `image_url` with 200 OK but the model is text-only
    (it answers "I can't see images"), which would waste turns on vision
    tools. The probe shows a red|blue PNG and passes only if both colours are
    named. Inconclusive outcomes (empty reply, network/5xx errors) keep vision
    enabled; the 400 image fallback in _remedy() still applies later.
    """
    if not VISION_PROBE:
      return True
    messages = [{"role": "user", "content": [
        {"type": "text", "text": (
            "Name the three vertical stripe colours in this image from left to"
            " right (three words only), or reply 'cannot see' if you cannot"
            " see an image.")},
        {"type": "image_url",
         "image_url": {"url": f"data:image/png;base64,{probe_png()}"}},
    ]}]
    try:
      resp = await asyncio.wait_for(
          self.client.chat.completions.create(
              model=MODEL, messages=messages, **{self.token_limit: 4096}
          ),
          timeout=120,
      )
    except openai.APIStatusError as exc:
      if exc.status_code == 400 and IMAGE_UNSUPPORTED.search(str(exc)):
        await self.session.log("vision probe: endpoint rejects images")
        return False
      await self.session.log(f"vision probe inconclusive: {str(exc)[:160]}")
      return True
    except Exception as exc:  # pylint: disable=broad-exception-caught
      await self.session.log(f"vision probe inconclusive: {str(exc)[:160]}")
      return True
    if not hasattr(resp, "choices"):  # proxy answered in an unexpected shape
      await self.session.log("vision probe inconclusive: unexpected response")
      return True
    u = getattr(resp, "usage", None)
    if u is not None:
      details = getattr(u, "prompt_tokens_details", None)
      prompt = getattr(u, "prompt_tokens", 0) or 0
      completion = getattr(u, "completion_tokens", 0) or 0
      cached = getattr(details, "cached_tokens", 0) or 0
      self.total_input_tokens += prompt
      self.total_output_tokens += completion
      self.total_cache_read_tokens += cached
      await self.session.usage(MODEL, prompt, completion, cached)
    text = ""
    if resp.choices:
      text = visible(resp.choices[0].message.content or "").lower()
    if not text.strip():
      await self.session.log("vision probe inconclusive: empty reply")
      return True
    sees = (
        "yellow" in text
        and ("purple" in text or "violet" in text or "magenta" in text)
        and "green" in text
    )
    await self.session.log(
        f"vision probe: {'model sees images' if sees else 'model is blind'}"
        f" (reply: {text.strip()[:60]!r})"
    )
    return sees

  def room(self, prompt_tokens: int) -> int | None:
    if not self.context_window:
      return None
    return self.context_window - prompt_tokens - CONTEXT_MARGIN

  def output_limit(self, prompt_tokens: int) -> int:
    r = self.room(prompt_tokens)
    if r is None:
      return self.output_ceiling
    return max(MIN_OUTPUT, min(self.output_ceiling, r))

  def compact_at(self) -> int:
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  @staticmethod
  def estimate_tokens(messages: list[dict[str, Any]]) -> int:
    total = 0
    for m in messages:
      content = m.get("content")
      if isinstance(content, list):
        for b in content:
          if isinstance(b, dict) and b.get("type") == "image_url":
            total += 1600  # conservative vision token estimate
          else:
            total += len(json.dumps(b)) // 4
      else:
        total += (
            len(json.dumps({k: v for k, v in m.items() if k != "output_items"}))
            // 4
        )
    return total

  async def record_usage(self, reply: Reply) -> int:
    self.calls += 1
    u = reply.usage
    if u is None:
      return 0
    prompt = getattr(u, "prompt_tokens", 0) or 0
    completion = getattr(u, "completion_tokens", 0) or 0
    details = getattr(u, "prompt_tokens_details", None)
    cached = getattr(details, "cached_tokens", 0) or 0
    self.total_input_tokens += prompt
    self.total_output_tokens += completion
    self.total_cache_read_tokens += cached
    await self.session.usage(MODEL, prompt, completion, cached)
    return prompt

  async def complete(
      self,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      *,
      tool_choice: str = "auto",
      reserve: float = 120.0,
      prompt_tokens: int = 0,
      compact_cb: Any = None,
      head: str | None = None,
  ) -> tuple[Reply, int]:
    """Streams one completion with retries, caching, and 400 remediation."""
    evict_old_images(messages)
    if not self.images_supported:
      strip_all_images(messages)

    waits = iter(RETRY_WAITS)
    cur_prompt = prompt_tokens
    while True:
      try:
        reply = await self._stream(
            messages, tools, tool_choice, reserve, cur_prompt, head
        )
        if reply.finish is None:
          raise StreamCut("stream ended without finish_reason")
        measured = await self.record_usage(reply)
        return reply, (measured or self.estimate_tokens(messages))
      except openai.APIStatusError as exc:
        if exc.status_code == 400 or (
            exc.status_code == 500 and PROXY_BAD_REQUEST.search(str(exc))
        ):
          fixed, cur_prompt = await self._remedy(
              str(exc), messages, cur_prompt, compact_cb
          )
          if fixed:
            continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure: Exception = exc
      except StreamBadRequest as exc:
        fixed, cur_prompt = await self._remedy(
            str(exc), messages, cur_prompt, compact_cb
        )
        if fixed:
          continue
        raise
      except (openai.APIError, StreamCut) as exc:
        failure = exc

      wait = next(waits, None)
      if wait is None:
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:260]}); no time to wait {wait}s"
        )
        raise OutOfTime(str(failure)[:260]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:260]}); retrying in {wait}s"
      )
      await asyncio.sleep(wait)

  async def _remedy(
      self,
      error: str,
      messages: list[dict[str, Any]],
      prompt_tokens: int,
      compact_cb: Any,
  ) -> tuple[bool, int]:
    if THINKING_REJECTED.search(error) and release_thinking(messages, 0):
      await self.session.log(
          "endpoint rejected replayed thinking blocks; retrying without them"
      )
      return True, prompt_tokens
    if IMAGE_TOO_LARGE.search(error) and evict_old_images(messages, 0):
      await self.session.log(
          "endpoint rejected an image as too large; images dropped from"
          " context (view them again with crop_box or a smaller max_dim)"
      )
      return True, prompt_tokens
    if IMAGE_UNSUPPORTED.search(error) and self.images_supported:
      self.images_supported = False
      if strip_all_images(messages):
        await self.session.log(
            "endpoint rejected multimodal image_url; falling back to text-only"
        )
        return True, prompt_tokens

    if CONTEXT_FULL.search(error):
      sent = self.max_output
      measured, prompt_tokens = self._learn_context(error, prompt_tokens)
      if (
          measured
          and (self.room(prompt_tokens) or 0) >= MIN_OUTPUT
          and self.output_limit(prompt_tokens) < sent
      ):
        return True, prompt_tokens
      if compact_cb is not None and await compact_cb(force=True):
        return True, self.estimate_tokens(messages)
      if not measured and self.output_limit(prompt_tokens) < sent:
        return True, prompt_tokens
      if self._cut_unread(messages):
        return True, self.estimate_tokens(messages)
      return False, prompt_tokens

    if not self.responses and RESPONSES_ONLY.search(error):
      self.responses = True
      return True, prompt_tokens
    if (
        self.token_limit == "max_completion_tokens"
        and "max_completion_tokens" in error
        and UNSUPPORTED.search(error)
    ):
      self.token_limit = "max_tokens"
      return True, prompt_tokens
    if self.effort and re.search(r"reasoning[._ ]effort", error, re.I):
      rejected = self.effort.get("reasoning_effort")
      self.rejected_efforts.add(rejected)
      fallback = EFFORT_FALLBACK.get(rejected)
      if fallback and fallback not in self.rejected_efforts:
        self.effort = {"reasoning_effort": fallback}
      else:
        self.effort = {}
        self.effort_supported = False
      return True, prompt_tokens
    if self._shrink_output(error):
      return True, prompt_tokens
    return False, prompt_tokens

  def _learn_context(self, error: str, current: int) -> tuple[bool, int]:
    w = WINDOW_RE.search(error)
    p = PROMPT_RE.search(error)
    if w:
      self.context_window = int(next(g for g in w.groups() if g))
    if p:
      current = int(next(g for g in p.groups() if g))
    return bool(p and self.context_window), current

  def _shrink_output(self, error: str) -> bool:
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  @staticmethod
  def _cut_unread(messages: list[dict[str, Any]]) -> bool:
    changed = False
    for m in reversed(messages):
      if m.get("role") == "assistant":
        break
      if m.get("role") == "tool" and isinstance(m.get("content"), str):
        if len(m["content"]) > UNREAD_KEEP:
          m["content"] = (
              m["content"][:UNREAD_KEEP] + "\n[... truncated for context limit]"
          )
          changed = True
    return changed

  async def _stream(
      self,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      prompt_tokens: int,
      head: str | None,
  ) -> Reply:
    left = self.session.time_left()
    self.max_output = self.output_limit(prompt_tokens)
    reply = Reply()
    wire_msgs = marked(sanitize_wire_messages(messages))

    async def read() -> None:
      if self.responses:
        await self._respond(reply, wire_msgs, tools, tool_choice)
        return
      kwargs: dict[str, Any] = {
          "model": MODEL,
          "messages": wire_msgs,
          "stream": True,
          "stream_options": {"include_usage": True},
          **self.effort,
          self.token_limit: self.max_output,
      }
      if tools and tool_choice != "none":
        kwargs["tools"] = tools
        kwargs["tool_choice"] = tool_choice
      elif tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "none"

      stream = await self.client.chat.completions.create(**kwargs)
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    timeout = None if left is None else max(5.0, left - reserve)
    try:
      await asyncio.wait_for(read(), timeout)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc

    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def _respond(
      self,
      reply: Reply,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
  ) -> None:
    rtools = [
        {"type": "function", **t["function"]}
        for t in tools
        if t.get("type") == "function"
    ]
    kwargs: dict[str, Any] = {
        "model": MODEL,
        "input": response_input(messages),
        "max_output_tokens": self.max_output,
        "stream": True,
    }
    if rtools:
      kwargs["tools"] = rtools
      kwargs["tool_choice"] = tool_choice
    if self.effort:
      kwargs["reasoning"] = {"effort": self.effort["reasoning_effort"]}
    stream = await self.client.responses.create(**kwargs)
    output_items: list[dict[str, Any]] = []
    async for event in stream:
      etype = getattr(event, "type", "")
      if etype == "response.output_text.delta":
        reply.text += getattr(event, "delta", "") or ""
      elif etype == "response.output_item.done":
        item = event.item.model_dump(exclude_none=True)
        output_items.append(item)
        if item.get("type") == "function_call":
          idx = len(reply.calls)
          reply.calls[idx] = {
              "id": item.get("call_id") or item.get("id") or f"call_{idx}",
              "name": item.get("name") or "",
              "arguments": item.get("arguments") or "{}",
              "extra": {},
              "function_extra": {},
          }
      elif etype == "response.completed":
        resp = event.response
        reply.usage = chat_usage(getattr(resp, "usage", None))
        status = getattr(resp, "status", "completed")
        reply.finish = "length" if status == "incomplete" else "stop"
      elif etype == "response.failed":
        err = getattr(getattr(event, "response", None), "error", None)
        raise stream_error(err or {"message": "response failed"})
    if output_items:
      reply.extra["output_items"] = output_items
