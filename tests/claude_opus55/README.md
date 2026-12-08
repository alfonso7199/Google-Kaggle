# Claude Opus 5.5 stage-2 tests

End-to-end tests of the harness against **Claude Opus 5.5 as the evaluation proxy serves it**, run locally with no network access and no paid model calls.

The chain under test is:
1. The harness, driven through the taskbridge WebSocket protocol by a mock evaluator in `run_scenario.py`.
2. LiteLLM 1.90.0 with the kit's proxy settings, on the `vertex_ai/claude-opus-5-5` route.
3. `fake_opus55.py`, a stand-in model on the Anthropic Messages API.

`fake_opus55.py` rejects (HTTP 400) every request the real model rejects:
- Thinking: only adaptive thinking is accepted. Sampling parameters are rejected.
- `tool_choice`: forced `any` and `tool` are rejected.
- Effort: only valid effort values are accepted.
- No assistant prefill.
- Limits: at most 4 cache breakpoints, and the `max_tokens` limit.
- Content: empty text blocks are rejected, and every `tool_use` must have a matching `tool_result`.
- Tool definitions: valid tool names, and object input schemas without top-level `anyOf`/`oneOf`/`allOf`.
- Images: 5 MB at most, at most 8000 px per side, and at most 100 per request.
- Thinking signatures: each signature is bound to the exact history that produced the block, as with Opus 5.5's history-editing check.

It also plays a scripted engineer through all four phases, and can inject:
- 429, 529 and 500 errors;
- broken or dropped streams;
- empty replies and replies cut at `max_tokens`;
- refusals;
- one-off 400s for a signature, an oversized image and a full context window.

| Scenario | What it exercises |
|---|---|
| `baseline` | Full run with the `submission.yaml` settings: Recon → Execute → Verify FAIL → Repair → Verify PASS |
| `edits` | Many image evictions, context trims and compactions |
| `faults` | 429/529/500, a mid-stream error, redacted thinking, parallel tool calls |
| `refusal` | Safety-filter refusals and replies cut at `max_tokens` |
| `nasty_mcp` | MCP tools with dotted or over-long names, top-level `anyOf`/`allOf`/`oneOf`, no `type`, `$ref` |
| `big_image` | A photo-like PNG over 5 MB after resizing |
| `direct` | Short timeout (direct mode) with 120 MCP tools (catalog explorer) |
| `anthropic_route` | `baseline` through LiteLLM's first-party Anthropic route |
| `storm` | A 429 storm longer than LiteLLM's own retries |
| `empty_drop` | Empty replies and connections dropped mid-stream |
| `rejections` | One-off signature, oversized-image and full-context 400s |
| `cancel` | Evaluator `cancel` frame |

## Setup and run

```bash
uv venv --python 3.11 $WORKDIR/proxy-venv && VIRTUAL_ENV=$WORKDIR/proxy-venv uv pip install 'litellm[proxy,google]==1.90.0'
uv venv --python 3.12 $WORKDIR/harness-venv && VIRTUAL_ENV=$WORKDIR/harness-venv uv pip install -r requirements.txt
PLE_KIT=../ple PLE_DEV_TASKS=../dev_tasks/tasks WORKDIR=/tmp/claude-opus55 \
  tests/claude_opus55/run_all.sh /tmp/claude-opus55/results.txt
```

Each scenario prints one `RESULT {...}` line and passes only if:
- the task ends with a `done` frame;
- the stand-in model saw no invalid request;
- the deliverable was written;
- the scenario's own checks hold (for example, trims and compactions happened, or every injected fault fired).
