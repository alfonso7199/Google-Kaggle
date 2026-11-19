# PE-Vericore — Multi-Phase Multimodal Code-Gated Agent Harness for PLE

An autonomous, model-agnostic agent harness for **Physical-Engineering's Last Exam (PLE)** built around five generalizable engineering principles:

1. **Multimodal Visual Drawing & PDF Inspection (`view_image`, `render_pdf_pages`)**: Native drawing-sheet and PDF page rendering inside the serve container (`Pillow` + `pypdfium2`) with normalized `crop_box` zooming for CAD callouts, schedules, title blocks, and redlines, paired with automatic **LRU image eviction** (`MAX_IMAGES_IN_CONTEXT`) to keep long trajectories Pareto cost-efficient.
2. **Deterministic Hard-Gate Auditors (`audit_deliverable`, `audit_citations`, `search_corpus`)**:
   - `audit_deliverable`: checks `.zip` CRC and recursively audits inner `.xlsx` (flagging `#REF!`/`#DIV/0!`/`#VALUE!`/`#NAME?`/`NaN` **and** uncached formulas whose `data_only=True` value is `None`), `.docx`/`.pdf` readability and placeholders, `.dxf` layers/extents, `.ifc` schema + `express_rules=True`, and `.py` syntax.
   - `audit_citations`: verifies every row of a constraint register against the raw project corpus, flagging missing files, potentially superseded revisions, and unverified clauses to protect the precision threshold.
   - `search_corpus`: fast multi-format regex/keyword search across `.pdf`, `.docx`, `.xlsx`, `.csv`, `.eml`, `.sec`, `.md`, and `.txt`.
3. **Categorized MCP Enterprise App Explorer**: Groups large task MCP catalogs (up to ~500 KB) by application prefix and logs all MCP calls for downstream verification.
4. **4-Phase Engineering State Machine (`Recon -> Execute -> Independent Adversarial Verify -> Targeted Repair`)**:
   - Configurable via `HARNESS_MODE` (`full` | `no-verify` | `no-recon` | `no-vision` | `direct`) for controlled ablations and efficiency/scaling curves.
5. **Cross-Model Reliability & Cost Discipline**: Streaming completions, Claude prompt caching + signed `thinking_blocks`, Gemini `extra_content` thought signatures, Responses API fallback, automatic `HTTP 400` / context-overflow remediation, structured JSON metrics logging, and clean deadline `cancel` handling.

## License

Apache 2.0 (see [LICENSE](LICENSE)).
