## Executive Summary — Item 051 Verification Memo (Complete)

### Deliverable
**`/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx`** — written from **Rahul Nimkar, Geotechnical Reviewer** to **Adrian Vance, Project Engineer**, cc **Rachel Marlbeck**, dated **07/20/2026**, at the exact required path. Template sections preserved exactly (Header → 1. PURPOSE → 2. DOCUMENTS REVIEWED → 3. BASIS OF REVIEW → 4. FINDINGS → 5. CONCLUSION AND RECOMMENDATION → signature block).

### Determination / Disposition
**Item 051 = NOT VERIFIED — remains OPEN; not closable on the current record.** Do **not** release the 07/22/2026 Level-3 hold-point on Item 051; delay the pour rather than release non-conforming work (per Marlbeck directive). Long-term consolidation settlement of the normally consolidated 18-ft CL clay was never computed (CB-GEO-007 Sheet 4 blank), yet GIR §8.1/§9.1 require an explicit EOR consolidation computation reconciled to tolerances.

### Working Behind the Finding (all reproduced in Python, match ledger)
- **Consolidation:** Sc = Cc·H/(1+e0)·log₁₀[(σ'₀+q)/σ'₀], Cc=0.28, e0=0.92, H=18 ft, σ'₀=1,850 psf → at governing q=900 psf, **Sc ≈ 5.42 in** vs 1.0 in tolerance → **EXCEEDS**. Virgin-compression (Cc) branch governs; OCR≈1.03 (NC), recompression (Cr) not governing. Table 8-1 sensitivity reproduced (q=100→0.7 in … q=1200→6.8 in).
- **Time-rate:** cᵥ≈0.042 ft²/day, double drainage, H_dr=9 ft → **t₅₀≈380 days (~1.25 yr); t₉₀≈4.5 yr**. Monitoring elapsed only 196 days (12/12/2025→06/26/2026) — short of t₅₀; full service load (Level-3) not yet applied.
- **Monitoring:** MP-7 (FTG-C7, heaviest) = **−0.61 in cumulative** on 06/26/2026 (61% of tolerance); rate increased (−0.07 in/14d latest vs −0.03 early); **"rate not stabilized."** Max measured differential MP-7 vs MP-12 = **0.30 in** vs 0.5 in tol (to date only, non-predictive).

### Discrepancies Documented (E1–E8)
Including Sheet 4 consolidation uncomputed, Cover/Sheet 2 founding-stratum contradiction, CB-GEO-007 stale vs S-101 Rev.4, surcharge scope (footings-only vs footings+fill) unresolved, and rebar substitution risk (Item 052 lane, flagged to A. Vance/K. Tarbray).

### What Must Be Produced & By Whom (to close Item 051 before 07/22/2026)
1. **Completed, sealed EOR consolidation analysis** — Gregory Nash, PE / Calloway Braddock (re-seal required per GIR/CB-GEO-007) — complete Sheet 4 for each governing footing at mid-clay q; reconcile total/differential to 1.0/0.5 in; state time-rate to substantial completion; correct founding-stratum error; confirm loads vs S-101 Rev.4; confirm surcharge scope; re-seal.
2. **Continued settlement monitoring + correlation report** — Dennis Halloran, PLS / Rowan Bay (unchanged cadence per Minutes 26.7.1); correlate to revised computation; report at Progress Meeting No. 27 (07/16/2026).
3. **Thelbridge verification issuance** — Rahul Nimkar issues verification only after 1 & 2 are received and compliant.

### Validation
- `audit_deliverable`: **ok: true, no issues** (1,988 words, no placeholder/error cells).
- `check_constraints.py`: **23/23 hard constraints PASS** (header, date ≤07/20/2026, all sections, tolerances, consolidation exceedance, monitoring values, disposition, production responsibilities).
- Page 1 visually rendered — correct header block and sections confirmed.

No background processes running; deliverable folder spotless; scratch files confined to `/tmp/_pe_work/`.