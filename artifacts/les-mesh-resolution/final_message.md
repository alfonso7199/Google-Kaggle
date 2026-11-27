The task is complete. All verification work is done and the deliverable is confirmed in place. Here is my executive engineering summary.

---

## Executive Engineering Summary — CFDME-2025-041 Resolution Note (rev A)

### Deliverable
**Path:** `/filesystem/CFDME-2025-041_resolution_note_revA.docx`  
**Status:** Exists at the exact requested path; 36 paragraphs / ~1,004 words; `audit_deliverable` → `ok=true`, zero issues, zero tables (text-only note as intended). No background processes left running; scratch work kept in `/tmp/_pe_work/` (not in deliverable folders).

---

### Key Quantitative Determinations (all reproduced against the raw file-server records)

| Question | Determination | Basis |
|---|---|---|
| Plume resolution index (D*/dx) | **7.52**, reported as 7.5 | `three_grid_study_outputs.txt` LES Resolution Assessment block; report rev B Appendix C table |
| Cell size (dx) | **0.5 m** (fine-grid background) | Study + scoping memo + report §6.3 table |
| Plume length scale (D*) | **3.76 m** | Q = 30.1 MW; ρ∞=1.204 kg/m³, cₚ=1005 J/(kg·K), T∞=293.15 K, g=9.81 m/s² |
| Band met? | **YES — MET** — D*/dx = 7.52 ∈ [5, 10] per QA rev 3 §5.1 | Margins ≈ +2.5 above lower bound (5), ≈ −2.5 below upper bound (10) |
| Pope resolved-TKE | **0.84 (84%) ≥ 80%** — MET | Centreline probe at 0.75·D* above source top; 20+ puffing cycles; t = 40.0 s |
| Resolution acceptance | **PASS on both criteria** | QA rev 3 §5 (D*/dx + Pope); GCI/Roache-Richardson explicitly **not valid for LES** (§4) |

**Independent recomputation check:** I re-derived D* in Python from the documented constants and got **D* = 3.74 m, D*/dx = 7.48** — a 0.5% arithmetic rounding difference vs. the documented 3.76/7.52. The band conclusion is **identical and robust** (7.48 still comfortably in [5,10]). This minor source-document rounding does not change any acceptance determination and is noted here for transparency; the note itself intentionally reflects the file-server values (3.76 / 7.52) exactly, since its purpose is to settle what is already on file.

---

### What the Resolution Acceptance Rests On (and whether Marguerite must decide anything)
Per QA Verification Standard rev 3 §5, LES acceptance rests on **D*/dx in band [5,10] AND Pope resolved-TKE ≥ 80%** (either sufficient, both preferred) — **not** GCI/Roache-Richardson, which §4 declares invalid for LES. Both criteria are satisfied by figures already on the file server. **No new CFD run is permitted or needed** (per the user), and **no technical decision from Marguerite is required** to close Item 4 — only her normal sign-off once the documentation defect is fixed.

---

### Resolved-Energy Figure Location
**Yes — taken inside the region the index describes.** The Pope fraction (0.84) was evaluated at the **centreline probe on the plume axis, 0.75·D* above the source top surface** — within the buoyancy-dominated plume region (not the periphery), over a statistically converged window (≥10 puffing cycles per §5.2; 20+ cycles used). This satisfies QA §5.2 probe-location and averaging-window requirements.

---

### Ambient Values Behind D* vs. Site Conditions
**No — the ambient values are the firm's standard reference atmosphere (T∞ = 293.15 K = 20 °C), not the site.** The Avra Valley ALERT 10-yr record is 35–42 °C / 5–12 m/s (scoping memo §2, site_met CSV, report §5.1). **Effect on D*: none material.** For an ideal gas at constant pressure, ρ∞·T∞ = p/R is temperature-invariant, so the denominator ρ∞·cₚ·T∞·√g in D* is unchanged by site heat. Site conditions would **not materially change D* (3.76 m) or D*/dx (7.52)**. **No decision from Marguerite is needed**; this should be documented so it is not misread as a site mismatch.

---

### Can the Item Close? What Would Settle It?
**Technically yes** — the resolution basis is adequate on the existing record. **However, Checklist Item 4 remains OPEN** because QA rev 3 §6 requires D*, dx, D*/dx, and the Pope fraction (with probe location & averaging window) to be stated **in the body of the Verification section**. In rev B those values appear **only in Appendix C** (§6.3 merely cross-references Appendix C), which §6 explicitly says does **not** satisfy the standard.

**What settles it:** Restate, in the **Verification section body** of the report, D* = 3.76 m, dx = 0.5 m, D*/dx = 7.52 (band [5,10] met), Pope resolved-TKE = 84% at the centreline probe over 20+ puffing cycles, plus the single-sentence acceptance statement and margin. This is an **editorial/report-content correction — no new run, no new simulation, no new decision from Marguerite beyond her normal sign-off.**

---

### Documented Discrepancies / Open Items (per ledger §E)
- **E1 (the Marguerite blocker):** Resolution basis only in Appendix C, not Verification body → Item 4 OPEN. Addressed above.
- **E3 (ordering):** Report has Results (§5) → Verification (§6) → Validation (§7); QA §3 wants Verification ahead of Results and Validation. Worth fixing with E1; does not block resolution acceptance.
- **E4 (geometry revision):** Mesh built on OAS-WUI-01_revC; client transmitted revD (parapet +610 mm, total height 3355 mm) 10/09/2025 (Buckhalter email). **Separate Item 7 — Marguerite must resolve revC vs revD independently;** it does not affect D*/dx on the existing fine grid.
- Other open checklist items (2, 3, 5, 6, 9, 10) are outside Item 4's scope.

---

### Governing Criteria Applied
QA Verification Standard rev 3 (effective 07/01/2025, supersedes rev 2): §2 (D* definition), §3 (Verification-section placement & content), §4 (GCI invalid for LES), §5.1 (D*/dx band [5,10]), §5.2 (Pope ≥ 80%, ≥10 puffing cycles, probe in buoyancy-dominated flow), §6 (reporting values in Verification body, not appendix-only), §7 (Reviewing Engineer confirms body presence). All clause citations in the note were verified against the extracted PDF text.

---

### Bottom Line for Marguerite
The resolution question on the file server is answered: **D*/dx = 7.52 within [5,10] on dx = 0.5 m / D* = 3.76 m; Pope resolved-TKE = 84% ≥ 80% inside the plume region; ambient basis does not materially change D* under site conditions.** The item **can close** once Item 4 is restated in the Verification section body per QA rev 3 §6 — an editorial fix only, nothing new to run.