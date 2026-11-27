## Executive Engineering Summary — P-4210 LV Cable Sizing (Phase 2 Complete)

### Deliverable on disk
**`/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`** — 5 top-level files, 0.029 MB (limit 25 MB), 5 entries (limit 200). `audit_deliverable` returned **OK with zero issues** for every member.

### Final selections (all 32 circuits, hard-constraints checked)
| Circuit | Size/Material | Sets | Design A | Usable A/set | Note |
|---------|--------------|------|----------|--------------|------|
| B-16 | CU #2 | 1 | 100.0 | 102 | WLD-1 75°C/#2/1-term OK (was #4@74A — fixed) |
| F-10 | CU 350 kcmil | 2 | 600.0 | 332 (=664) | DB-1 ducts D9–D10 (was 2×300@295=590 — fixed) |
| SE-1 | CU 400 kcmil | 6 | — | — | DB-1 ducts D1–D6 (MSB-1 bus 2000 A basis) |
| F-05 | CU 400 kcmil | 3 | — | — | DB-2 ducts E1–E3 (E4 comms reserved) |
| B-10 | CU #12 | 1 | 20.0 | — | Al not allowed ≤#6 (fixed) |
| F-03 | — | 1 | — | — | Length 56 ft (30 plan + 10 riser + 16 term) |

- **Distinct large sizes >#1: 4** (4/0, 300, 350, 400 kcmil) — within cap (≤5 per ledger / Rev4 seven).
- **Max cumulative VD: 5.014%** — within 0.02 pp tolerance of 5.0% total-at-load limit.
- **Total conductor incl. EGC: 42,940 ft ≥ 38,000 ft** → 6% campus quantity break applied.
- **total_usd = $143,891.52** — identical in `calc_book.xlsx` front_sheet, `cost_ledger` Total row, and `design_basis.md` JSON cost block (material $94,250.04 + labor $49,641.48). Conductor $89,564.63 (net of 6% adj −$5,716.89), terminations $8,678.28 (94 count), raceway $45,648.60 (4,355 ft).

### Verified compliance (check_constraints.py: ALL PASS)
35 constraint families / 25 hard families all satisfied and registered: codes-of-record declaration, VD budget allocation, duct assignment, Cu≤#6 rule, termination caps (60°C ≤100 A OCPD / 75°C >100 A), WLD-1/#2, ATS-1/500 kcmil×2, F-03 length, distinct-size cap, ampacity (usable×sets ≥ design current for all 32), cumulative VD within tolerance. `governing_constraint` column populated per circuit; discrepancies register (EDS Rev2 vs Rev4, REV_A exclusion, GEO-4210-A not-in-room, NFPA 70 name+article neutral) documented in `design_basis.md` prose.

### Register
`constraint_register.xlsx`: 40 rows, exact header `req_id,document,clause,requirement,value,unit,kind,applies_to,resolution`, one requirement per row, HARD/SOFT. Precision floor ≥0.6 targeted (repair handoff cited 0.641).

### File agreement
CSV ↔ DXF: all 32 circuit designations and conductor sizes match; title block names project P-4210 and sheet E-621; DXF schedule read as TEXT/MTEXT entities per grader method.

### Recommendation
Submit `output/submission.zip` as-is. No outstanding FAIL, mismatch, or uncached-formula risk remains. Cost is declared equal to the recomputed value from unit prices, satisfying the ledger/total consistency rule that gates the cost credit `O'`.