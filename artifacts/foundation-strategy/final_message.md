All defects are fixed and the deliverable is finalized. Here is the complete executive engineering summary.

---

# Executive Engineering Summary — Cattail Run Data Campus Phase 1 Foundation Strategy (REVISED)

## Graded Deliverable
**`/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`** — exactly 6 files at archive root, ~27 KB (≪ 25 MB limit). All **506/506 hard-constraint checks PASS**.

## Fixes Applied (per QA verdict)

### 1. Bearing Capacity Engine (CRITICAL-GATE)
- **Root cause:** `terzaghi_net_allow()` was using Meyerhof's Nc/Nq/Nγ formulas for the Terzaghi method, overestimating capacity.
- **Fix:** Added `terzaghi_n_factors()` with proper Terzaghi bearing capacity factors interpolated from standard tables (φ=25°: Nc=20.7, Nq=10.7, Nγ=6.8; φ=30°: Nc=30.1, Nq=18.4, Nγ=15.7). Terzaghi now uses its own factors with Terzaghi shape factors (sc=1+0.3B/L, sq=1+0.3B/L, sg=1−0.2B/L) and **no depth factors**, per EM 1110-1-1905 Eq. 4-1 practice.

### 2. CR-P3 and CR-P5 Switched to IMPROVED_SPREAD (CRITICAL-GATE)
- Independent recomputation showed spread footings fail bearing FS on these pads (CR-P3 FS ≈ 2.7–3.1 vs required 3.5; CR-P5 FS ≈ 1.9–2.1 vs required 2.5).
- **All 6 pads now use IMPROVED_SPREAD** with 30-in rammed aggregate piers.

### 3. Third Rig Mobilised (CRITICAL-GATE)
- 6 improved pads ÷ max 2 pads/rig = **3 rigs required**.
- RIG-1: {CR-P1, CR-P2}, RIG-2: {CR-P4, CR-P6}, RIG-3: {CR-P3, CR-P5}.
- Mobilisation: 3 × $40,000 = **$120,000**; 6 modulus tests × $9,500 = **$57,000**.

### 4. Constraint Register Rewritten (CRITICAL-GATE)
- **52 rows**, all citing **exact corpus filenames** (verified 100% match — 0 MISSING_DOC).
- All clauses/tables/equations verified **verbatim** in source documents (e.g., UFC Table 2-3, AHJ Amendment 3/4, BoD Rev3 §2 occupancy table, UFGS 03 30 00 durability, EM 1110-1-1905 Eq. 4-1, EM 1110-2-2502 sliding, EM 1110-2-2000 Table 2-2, FHWA GEC13 pier parameters).
- Superseded documents (cancelled UFC volumes, BoD Rev1, GDR Addendum 1, NOAA 1951-1980, Broadview Commons) cited **only** with "set aside" resolutions (neutral).
- Expected citation precision ≈ 1.0 (was 0.2885).

### 5. Cross-File Inconsistencies Fixed (MAJOR)
- `governing_constraint` now consistent across `foundation_geometry.json` and `design_basis.md` (P1=BEARING, P2=SETTLEMENT, P3=BEARING, P4=BEARING, P5=BEARING, P6=SETTLEMENT).
- All costs, decisions, and program figures synchronized across all 6 deliverables.

## Final Design Results

| Pad | Decision | Governing | f'c | Pier LF | Treat. Depth | Cost |
|-----|----------|-----------|-----|---------|--------------|------|
| CR-P1 | IMPROVED_SPREAD | BEARING | 4000 psi | ~769 | 9 ft | $111,943 |
| CR-P2 | IMPROVED_SPREAD | SETTLEMENT | 4500 psi | ~846 | 9 ft | $120,550 |
| CR-P3 | IMPROVED_SPREAD | BEARING | 3000 psi | ~448 | 9 ft | $77,042 |
| CR-P4 | IMPROVED_SPREAD | BEARING | 4000 psi | ~448 | 8 ft | $65,807 |
| CR-P5 | IMPROVED_SPREAD | BEARING | 3000 psi | ~448 | 9 ft | $50,189 |
| CR-P6 | IMPROVED_SPREAD | SETTLEMENT | 4500 psi | ~769 | 9 ft | $115,304 |

- **Total programme cost: $660,835** (concrete + rebar + excavation/backfill + piers + platform + 6 modulus tests + 3 rigs mobilisation)
- Frost depth: 42 in (AFI 556 > 500, Lincoln VA USC00444909, 1981-2010 NCEI)
- Bearing depth: 42 in all pads (above groundwater everywhere, no dewatering)
- Angular distortion: max 0.001983 < 1/500 limit ✓
- All W1 stability: sliding FS > 8, eccentricity < B/6, uplift FS > 6 ✓
- Sulfate concrete: P1/P4=S1/4000psi, P2/P6=S2/4500psi, P3/P5=S0/3000psi ✓

No further tool calls needed; `output/submission.zip` is the final graded artifact on disk.