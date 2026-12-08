# PE-Vericore

A model-agnostic agent harness for **Physical-Engineering's Last Exam (PLE)**. Four phases (Recon → Execute → independent Verify → checkpointed Repair) share one model. Around them sit deterministic deliverable auditors, a runtime vision probe and a per-task USD budget controller.

- **Declared model:** `google-cloud/claude-opus-5-5` (`submission.yaml`). It was `google-cloud/gemini-3.8-flash` until commit `c5c3143`; see *Claude Opus 5.5* below.
- **Dev-set artifacts:** `artifacts/`, exported unmodified by `eval/run.py` from commit `91c0c7e` of this harness (`manifest.json` records it by its original id, `03d15fb`; only the commit author and message changed). They were generated with `nvidia/nemotron-3.5-super-vl-120b-a12b` on the free NVIDIA Build API (an open-weight model of our own, allowed for local runs). `model_api` was then switched to the declared model. `kit artifacts` reports 29 of 29 tasks usable.
- **Local dev score (Nemotron, no budget cap):** 0.231 mean over 29 tasks: 0.359 on the 14 rubric tasks, 0.111 on the 15 checks tasks. An earlier Flash run with `TASK_BUDGET_USD=2.0` scored 0.125.
- **Judge:** local dev scores used `gemini-3.8-flash-judge` (`JUDGE_MODEL`), not the official Claude Opus 5.5 judge.

The full analysis (ablations, failure analysis, cross-model results and score vs. cost) is in the Kaggle Writeup.

## How it works

| Phase | What it does | Budget share (cumulative stop) |
|---|---|---|
| 1. Recon (read-only) | Maps the workspace and MCP apps. Writes `/tmp/_pe_work/contract_ledger.md`: deliverables, hard constraints, objective, worked examples, cross-document discrepancies and unmet conditions. | 10% |
| 2. Execute | Builds deliverables with Python and writes `check_constraints.py` over the exported files. Runs `audit_deliverable` / `audit_citations`. | 60% |
| 3. Verify (fresh context) | Writes its own checker before reading the worker's, audits the files on disk, checks discrepancy coverage, returns `VERDICT: PASS/FAIL`. | starts if < 80%, stops at 90% |
| 4. Repair | Resumes the worker with the defect list after a file snapshot. Rolls back only if a deliverable goes from valid to invalid. | 100% |

**Runtime control** (`llm_client.py`):
- `probe_vision()` shows a 3-colour image and disables image tools on models that cannot see it.
- MCP tool-schema sanitising for Gemini; top-level schema fixes for Claude.
- Claude thinking blocks released after any history edit (see *Claude Opus 5.5*).
- Reasoning-effort clamping with fallback on 400/500.
- Cache-friendly context trimming (`TRIM_AT_TOKENS`, `TRIM_MIN_TURNS`) and image eviction with hysteresis.
- `TASK_BUDGET_USD`, priced per model by `MODEL_PRICES`.

**Tools** (`tools.py`, `auditor.py`, `checkpoint.py`):
- `bash`, `read_file`, `write_file`, `edit_file`.
- `search_corpus` (PDF/DOCX/XLSX/CSV/EML/MD/TXT).
- `view_image` / `render_pdf_pages` with `crop_box` zoom.
- `audit_deliverable` (ZIP/XLSX/DOCX/PDF/DXF/IFC/PY) and `audit_citations`.
- MCP app tools.
- Tar snapshot and restore around Repair.

## Configuration (`submission.yaml` → `env`)

| Variable | Value | Meaning |
|---|---|---|
| `HARNESS_MODE` | `full` | also `direct`, `no-recon`, `no-verify`, `no-vision` for ablations |
| `TASK_BUDGET_USD` | `0` | per-task spend cap (0 = off). The first dev run used `2.0`; see *Known limitation*. |
| `TRIM_AT_TOKENS` | `70000` | context size that triggers the cheap trim |
| `COMPACT_AT_TOKENS` | `145000` | LLM summary compaction threshold |
| `MAX_VERIFY_ROUNDS` | `2` | verify/repair rounds |
| `RECON_EFFORT` / `WORKER_EFFORT` / `VERIFY_EFFORT` | `high` | reasoning effort per phase |
| `MAX_IMAGES_IN_CONTEXT` / `IMAGE_MAX_DIM` | `3` / `1600` | image context limits |

## Claude Opus 5.5

Claude Opus 5.5 rejects some requests that other models accept, and the harness as exported would have ended a task on several of them. A local test reproduced them through the evaluation proxy's path (LiteLLM 1.90, `vertex_ai/claude-opus-5-5`) against a stand-in that applies Opus 5.5's request rules, without calling a paid model. The fixes, made after the artifacts were exported:
- **Signed thinking.** Opus 5.5 binds each thinking block to the exact history before it, so after image eviction, a context trim or compaction it rejects the request (HTTP 400). The harness now drops the thinking blocks of the turns after an edit, and retries without them if the API still rejects one.
- **Images over 5 MB** are re-encoded as JPEG and scaled down if needed; if the API still rejects one, images leave the context and the call is retried.
- **Tool schemas.** Claude needs MCP input schemas with a top-level `type: object` and no `anyOf`/`oneOf`/`allOf`. LiteLLM 1.90 enforces this by dropping such a schema's properties, so the harness now flattens these schemas itself and the tool keeps its arguments.
- **Safety-filter refusals** (`finish_reason: content_filter`) are dropped and the phase continues, instead of ending with the refusal as its answer.
- **Rate limits and overloads** are retried for up to about 20 minutes (was about 4), within each phase's time.

The test suite is in [`tests/claude_opus55/`](tests/claude_opus55/README.md). It has 12 scenarios, including 429/529 storms, dropped streams, refusals, forced trims and compactions, oversized images and invalid MCP schemas. The harness as exported fails 10 of them; this version passes all 12.

## Known limitation

At `TASK_BUDGET_USD=2.0`, 11 of 15 file-producing dev tasks were cut before writing any deliverable, because the cap is phase-based, not deliverable-aware. The cap is now off by default; turn limits and the 6-hour task timeout still bound each run. With the cap off, the Nemotron run wrote deliverables on all 29 tasks, but checks tasks took up to 2.5 hours each.

## Running locally

Use the official kit ([google-research/ple](https://github.com/google-research/ple)) with `MODEL_PROXY_URL` / `MODEL_PROXY_KEY`, and set `JUDGE_MODEL` for rubric tasks:

```bash
uv run python -m kit check ../pe-vericore
uv run python eval/run.py ../pe-vericore
uv run python -m kit artifacts ../pe-vericore
```

## License

Apache 2.0 (see [LICENSE](LICENSE)).
