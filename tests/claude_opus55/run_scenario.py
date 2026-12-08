"""Runs PE-Vericore end to end against Claude Opus 5.5 as served in Stage 2.

Path under test (all local, no network, no cost):
  harness (taskbridge WebSocket protocol, mock evaluator below)
    -> OpenAI Chat Completions -> LiteLLM 1.90.0 proxy (kit settings,
       vertex_ai/claude-opus-5-5 route) -> fake_opus55.py (Anthropic Messages
       API with Claude Opus 5.5's validation rules and a scripted agent).

Usage: run_scenario.py <scenario> [--model claude-opus-5-5]
Prints one line `RESULT {json}` and exits 0 when every check passes.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import io
import json
import os
import pathlib
import sys
import time
import urllib.request
from typing import Any

# tests/claude_opus55/ inside the harness repository
HARNESS_DIR = pathlib.Path(
    os.environ.get("HARNESS_DIR", pathlib.Path(__file__).resolve().parents[2]))
# the PLE dev set (Hugging Face google/physical-engineerings-last-exam), tasks/
DEV_TASKS = pathlib.Path(os.environ.get(
    "PLE_DEV_TASKS", HARNESS_DIR.parent / "dev_tasks" / "tasks"))
FAKE = os.environ.get("FAKE_URL", "http://127.0.0.1:8799")
PROXY = os.environ.get("PROXY_URL", "http://127.0.0.1:4011")

NICE_MCP = [{
    "name": "inbox_search", "description": "Search the project inbox.",
    "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}},
                    "required": ["query"]},
}]
NASTY_MCP = NICE_MCP + [
    {"name": "search.docs", "description": "Search documents (dotted name).",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}}},
    {"name": "lookup", "description": "Top-level anyOf.",
     "inputSchema": {"anyOf": [
         {"type": "object", "properties": {"id": {"type": "string"}}},
         {"type": "object", "properties": {"name": {"type": "string"}}}]}},
    {"name": "no_type", "description": "Schema without type.",
     "inputSchema": {"properties": {"x": {"type": "integer"}}}},
    {"name": "refs", "description": "$ref/$defs and const.",
     "inputSchema": {"$schema": "http://json-schema.org/draft-07/schema#",
                     "type": "object",
                     "$defs": {"Unit": {"type": "string", "enum": ["kN", "kip"]}},
                     "properties": {"unit": {"$ref": "#/$defs/Unit"},
                                    "v": {"const": 3}}}},
    {"name": "x" * 90, "description": "Name longer than 64 characters.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "merge", "description": "Top-level allOf.",
     "inputSchema": {"allOf": [
         {"type": "object", "properties": {"a": {"type": "string"}}},
         {"properties": {"b": {"type": "number"}}}]}},
    {"name": "nullable_type", "description": "type list with null.",
     "inputSchema": {"type": ["object", "null"], "properties": {}}},
    {"name": "oneof_top", "description": "Top-level oneOf.",
     "inputSchema": {"type": "object", "oneOf": [
         {"required": ["a"]}, {"required": ["b"]}],
         "properties": {"a": {"type": "string"}, "b": {"type": "string"}}}},
    {"name": "no_schema", "description": "No inputSchema at all."},
]
MANY_MCP = [{"name": f"app{i % 6}_tool_{i}", "description": f"Tool {i}",
             "inputSchema": {"type": "object", "properties": {}}}
            for i in range(120)]

SCENARIOS: dict[str, dict[str, Any]] = {
    # Defaults as submitted: 3 images in context, trim at 70k, compact at 145k.
    "baseline": {"fake": {"verify_fail_first": True}},
    # Every history edit the harness makes, many times over.
    "edits": {"env": {"TRIM_AT_TOKENS": "3000", "TRIM_MIN_TURNS": "2",
                      "COMPACT_AT_TOKENS": "14000", "MAX_IMAGES_IN_CONTEXT": "2"},
              "fake": {"verify_fail_first": True}},
    # Rate limits, overloads, server errors and broken streams.
    "faults": {"fake": {"verify_fail_first": True, "redacted_every": 4,
                        "parallel_calls": True, "preamble_text": True,
                        "faults": [{"kind": "429", "every": 5, "times": 6},
                                   {"kind": "529", "every": 7, "times": 4},
                                   {"kind": "midstream", "every": 9, "times": 2},
                                   {"kind": "500", "every": 11, "times": 2}]}},
    # Refusals and responses cut at max_tokens.
    "refusal": {"fake": {"verify_fail_first": False,
                         "faults": [{"kind": "refusal", "every": 6, "times": 2},
                                    {"kind": "max_tokens", "every": 8, "times": 2}]}},
    # MCP tools whose names/schemas Claude's API rejects as they come.
    "nasty_mcp": {"mcp": "nasty", "fake": {"verify_fail_first": False}},
    # A photo-like drawing: PNG over Claude's 5 MB image limit after resizing.
    "big_image": {"png": "/app/input/noise.png",
                  "fake": {"verify_fail_first": False,
                           "png": "/app/input/noise.png"}},
    # Short timeout -> direct mode, 120 MCP tools -> catalog explorer.
    "direct": {"timeout": 600, "mcp": "many", "fake": {}},
    # Same as baseline through LiteLLM's first-party Anthropic route.
    "anthropic_route": {"model": "claude-anthropic",
                        "fake": {"verify_fail_first": True}},
    # A rate-limit storm longer than LiteLLM's own 3 retries.
    "storm": {"fake": {"verify_fail_first": False,
                       "faults": [{"kind": "429", "every": 1, "times": 14}]}},
    # Empty replies (thinking only) and connections dropped mid-stream.
    "empty_drop": {"fake": {"verify_fail_first": False,
                            "faults": [{"kind": "empty", "every": 5, "times": 3},
                                       {"kind": "drop", "every": 7, "times": 3}]}},
    # 400s the harness does not cause itself: a signature rejection, an image
    # rejected as too large, a full context window. Each must be recovered.
    "rejections": {"fake": {"verify_fail_first": True,
                            "reject_once": ["sig", "image", "context"]}},
    # Hard cancel from the evaluator.
    "cancel": {"cancel_after": 1.0, "fake": {"faults": [{"kind": "429", "every": 3, "times": 1}]}},
}


def _post(url: str, obj: Any) -> Any:
  req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                               headers={"Content-Type": "application/json"})
  with urllib.request.urlopen(req, timeout=10) as r:
    return json.loads(r.read())


def _get(url: str) -> Any:
  with urllib.request.urlopen(url, timeout=10) as r:
    return json.loads(r.read())


def noise_png(w: int = 3000, h: int = 2400) -> bytes:
  from PIL import Image  # pylint: disable=import-outside-toplevel
  img = Image.frombytes("RGB", (w, h), os.urandom(w * h * 3))
  buf = io.BytesIO()
  img.save(buf, format="PNG")
  return buf.getvalue()


async def mock_evaluator(ws_url: str, task: dict[str, Any],
                         vfs: dict[str, bytes], mcp_tools: list[dict[str, Any]],
                         cancel_after: float | None,
                         log: list[dict[str, Any]]) -> dict[str, Any]:
  import websockets  # pylint: disable=import-outside-toplevel
  async with websockets.connect(ws_url, max_size=64 << 20) as ws:
    await ws.send(json.dumps(task))
    canceller = None
    if cancel_after is not None:
      async def _cancel() -> None:
        await asyncio.sleep(cancel_after)
        await ws.send(json.dumps({"type": "cancel", "reason": "timeout"}))
      canceller = asyncio.create_task(_cancel())
    try:
      async for raw in ws:
        msg = json.loads(raw)
        log.append(msg if msg.get("type") in ("log", "usage", "done", "error")
                   else {"type": msg.get("type")})
        mtype = msg.get("type")
        if mtype in ("done", "error"):
          return msg
        if mtype in ("log", "usage"):
          continue
        rid = msg["id"]
        if mtype == "read_file":
          data = vfs.get(msg["path"])
          if data is None:
            await ws.send(json.dumps({"type": "result", "id": rid, "ok": False,
                                      "error": f"not found: {msg['path']}"}))
          else:
            await ws.send(json.dumps({
                "type": "result", "id": rid, "ok": True,
                "content_b64": base64.b64encode(data).decode(),
                "size": len(data), "truncated": False}))
        elif mtype == "write_file":
          data = base64.b64decode(msg["content_b64"])
          p = msg["path"]
          vfs[p] = (vfs.get(p, b"") + data) if msg.get("append") else data
          await ws.send(json.dumps({"type": "result", "id": rid, "ok": True,
                                    "size": len(vfs[p])}))
        elif mtype == "exec":
          cmd = msg.get("command") or msg.get("cmd") or ""
          out = ("BIGOUT " * 1500) if "BIGOUT" in str(cmd) else "ok\n"
          await ws.send(json.dumps({"type": "result", "id": rid, "ok": True,
                                    "exit_code": 0, "output": out,
                                    "truncated": False, "timed_out": False}))
        elif mtype == "http":
          body = json.loads(base64.b64decode(msg.get("body_b64") or "").decode()
                            or "{}")
          method, rpc = body.get("method", ""), body.get("id")
          if method == "initialize":
            resp = {"jsonrpc": "2.0", "id": rpc, "result": {
                "protocolVersion": "2025-03-26", "capabilities": {}}}
          elif method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": rpc, "result": {"tools": mcp_tools}}
          elif method == "tools/call":
            resp = {"jsonrpc": "2.0", "id": rpc, "result": {"content": [
                {"type": "text", "text": "Inbox has 1 urgent addendum."}]}}
          else:
            resp = {"jsonrpc": "2.0", "id": rpc, "result": {}}
          await ws.send(json.dumps({
              "type": "result", "id": rid, "ok": True, "status": 200,
              "headers": {"Content-Type": "application/json",
                          "Mcp-Session-Id": "sess1"},
              "body_b64": base64.b64encode(json.dumps(resp).encode()).decode(),
              "truncated": False}))
        else:
          await ws.send(json.dumps({"type": "result", "id": rid, "ok": False,
                                    "error": f"unsupported {mtype}"}))
    finally:
      if canceller:
        canceller.cancel()
  raise RuntimeError("WebSocket closed without done/error")


async def run(name: str, model_override: str | None) -> dict[str, Any]:
  sc = SCENARIOS[name]
  model = model_override or sc.get("model", "claude-opus-5-5")
  _post(f"{FAKE}/_scenario", sc.get("fake", {}))

  # The entry's own env block, as the evaluator sets it (submission.yaml).
  in_env = False
  for line in (HARNESS_DIR / "submission.yaml").read_text().splitlines():
    if line.startswith("env:"):
      in_env = True
      continue
    if in_env:
      if not line.startswith("  ") or ":" not in line:
        in_env = False
        continue
      key, _, value = line.strip().partition(":")
      os.environ[key.strip()] = value.strip().strip('"').strip("'")
  os.environ.update({
      "MODEL_NAME": model,
      "MODEL_API": f"google-cloud/{model}",
      "MODEL_BASE_URL": f"{PROXY}/v1",
      "OPENAI_BASE_URL": f"{PROXY}/v1",
      "MODEL_API_KEY": "sk-local-test",
      "OPENAI_API_KEY": "sk-local-test",
      "VISION_PROBE": "1",
  })
  os.environ.update(sc.get("env", {}))
  sys.path.insert(0, str(HARNESS_DIR))
  import harness  # pylint: disable=import-outside-toplevel
  import llm_client  # pylint: disable=import-outside-toplevel
  import taskbridge  # pylint: disable=import-outside-toplevel
  import websockets  # pylint: disable=import-outside-toplevel
  if os.environ.get("FAST_RETRY", "1") == "1":
    llm_client.RETRY_WAITS = tuple(min(w, 1) for w in llm_client.RETRY_WAITS)

  png = next((DEV_TASKS / "data-hall-mep-routing").rglob("*.png"))
  pdf = next((DEV_TASKS / "wind-diaphragm-shear").rglob("*.pdf"))
  vfs = {"/app/input/A-101.png": png.read_bytes(),
         "/app/project/criteria.pdf": pdf.read_bytes()}
  if sc.get("png") == "/app/input/noise.png":
    vfs["/app/input/noise.png"] = noise_png()
  mcp_tools = {"nasty": NASTY_MCP, "many": MANY_MCP}.get(sc.get("mcp"), NICE_MCP)

  server = await websockets.serve(lambda ws: taskbridge._session(ws, harness.solve),  # pylint: disable=protected-access
                                  "127.0.0.1", 0, max_size=64 << 20,
                                  ping_interval=None)
  port = server.sockets[0].getsockname()[1]
  log: list[dict[str, Any]] = []
  t0 = time.monotonic()
  try:
    done = await asyncio.wait_for(mock_evaluator(
        f"ws://127.0.0.1:{port}",
        {"type": "task", "protocol": 1, "session": f"s_{name}",
         "instruction": "Produce /app/report.md with PASS_VALUE=42.",
         "workdir": "/app",
         "limits": {"agent_timeout_sec": sc.get("timeout", 21600),
                    "exec_timeout_sec": 600},
         "mcp_servers": [{"name": "apps", "url": "http://127.0.0.1:8000/mcp/",
                          "transport": "streamable-http"}]},
        vfs, mcp_tools, sc.get("cancel_after"), log), timeout=1500)
  finally:
    server.close()
    await server.wait_closed()
  elapsed = time.monotonic() - t0
  stats = _get(f"{FAKE}/_stats")
  logs = [m.get("text", "") for m in log if m.get("type") == "log"]
  metrics = {}
  for line in logs:
    if "pe-vericore metrics:" in line:
      metrics = json.loads(line.split("pe-vericore metrics: ", 1)[1])
  failed_calls = [l for l in logs if "model call failed" in l]
  report = vfs.get("/app/report.md", b"").decode("utf-8", "replace")
  checks = {
      "done_frame": done.get("type") == "done",
      "no_claude_400s": not stats["violations"],
  }
  if name != "cancel":
    checks["report_written"] = "PASS_VALUE" in report or "smoke ok" in report
    checks["metrics_logged"] = bool(metrics)
  if name in ("baseline", "edits", "faults", "anthropic_route", "nasty_mcp",
              "big_image", "refusal", "storm", "empty_drop", "rejections"):
    checks["thinking_replayed_and_checked"] = stats["thinking_checked"] > 0
    checks["all_phases"] = all(stats["phases"].get(p) for p in
                               ("recon", "worker", "verify"))
  if sc.get("fake", {}).get("verify_fail_first") and name != "faults":
    checks["repair_ran"] = bool(stats["phases"].get("repair"))
  if name == "edits":
    checks["trims_happened"] = metrics.get("context_trims", 0) > 0
    checks["compaction_happened"] = any("compacting" in l for l in logs)
  if name == "faults":
    checks["faults_injected"] = len(stats["faults"]) >= 6
  if name == "storm":
    checks["storm_absorbed"] = len(stats["faults"]) >= 14
  if name == "empty_drop":
    checks["faults_injected"] = len(stats["faults"]) >= 5
  if name == "rejections":
    checks["all_rejections_fired"] = len(
        [f for f in stats["faults"] if f["kind"].startswith("reject:")]) == 3
  if name == "big_image":
    checks["image_sent"] = stats["max_images"] > 0
  if name == "cancel":
    checks["cancel_fast"] = elapsed < 30
  ok = all(checks.values())
  out = {
      "scenario": name, "model": model, "ok": ok, "checks": checks,
      "elapsed_s": round(elapsed, 1), "fake_requests": stats["requests"],
      "violations": stats["violations"][:6], "status": stats["status"],
      "faults": len(stats["faults"]), "phases": stats["phases"],
      "thinking_checked": stats["thinking_checked"],
      "efforts": stats["efforts"], "thinking_cfg": stats["thinking_cfg"],
      "tool_choice": stats["tool_choice"], "tools_seen": stats.get("tools_seen"), "max_images": stats["max_images"],
      "max_tokens": stats["max_tokens_seen"],
      "failed_calls": [l[:300] for l in failed_calls[-4:]],
      "done": {k: (str(v)[:300]) for k, v in done.items()},
      "metrics": {k: metrics.get(k) for k in (
          "llm_calls", "verify_rounds", "verify_passed", "context_trims",
          "phase_turns", "effort")},
  }
  log_dir = pathlib.Path(os.environ.get("LOG_DIR", "/tmp/claude_stage2_logs"))
  log_dir.mkdir(parents=True, exist_ok=True)
  (log_dir / f"{name}.log").write_text("\n".join(logs), encoding="utf-8")
  return out


def main() -> None:
  ap = argparse.ArgumentParser()
  ap.add_argument("scenario", choices=sorted(SCENARIOS))
  ap.add_argument("--model")
  a = ap.parse_args()
  out = asyncio.run(run(a.scenario, a.model))
  print("RESULT " + json.dumps(out), flush=True)
  sys.exit(0 if out["ok"] else 1)


if __name__ == "__main__":
  main()
