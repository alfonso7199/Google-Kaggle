The disposition is complete. Here is the executive engineering summary.

---

## Executive Summary — CFDME-2025-041 Ocotillo Desert-Fire Disposition (Rev A)

**Deliverable:** `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx` — 7-page Word technical note on firm letterhead, audit-passed (zero structural issues, 9 tables, 3,139 words).

### 1. Disposition on Attempt 3 (JobID 41304)
**REJECTED** — fourth steady attempt prohibited. The run consumed **6 h 41 m wall clock** (424.3 user CPU-hours, 64 cores, borrego), reached 800 outer SIMPLE iterations, then entered a periodic residual plateau (Ux 3e-4–8e-4, p 2e-5–3e-5) with residual controls loosened twice without settlement. Probes at plume centreline show T and Uz oscillating at the same period.

### 2. Residual Plateau — Frequency/Period
| Quantity | Value | Units |
|---|---|---|
| Expected puffing frequency f = 1.5·D^(−1/2), D=3.0 m | **0.87** | Hz |
| Expected period T = 1/f | **1.15** | s |
| Run-observed period (autocorrelation) | **1.15** | s |
| Agreement | **≈ 0%** | (diff 0.41%) |
| Run amplitudes | ~40 K p-p on T; ~2.4 m/s p-p on Uz | K / m/s |

### 3. Steady Solution Determination
**No steady solution exists.** Modeling Standard rev4 §4 forbids steady HVAC/RANS substitution for fireFoam and prohibits a fourth steady attempt. Attempt 3 (steady k-Epsilon RAS/RANS) limit-cycle plateau is physical plume puffing being misread as convergence stalling — the correct path is transient LES.

### 4. Authorized Transient Time-Control Block
`endTime = 23.09 s; deltaT = 0.01 s; adjustTimeStep = yes; maxCo = 0.9; maxDeltaT = 0.01 s; writeControl = adjustableRunTime; writeInterval = 0.0462 s` (largest write interval / shortest end time allowing ≥25 samples/period over ≥20 puffing cycles). **Every entry differing from Mulshi's delivered block is listed with both values** (endTime 2000 iterations → 23.09 s; adjustTimeStep no → yes; writeControl timeStep → adjustableRunTime; writeInterval 100 iterations → 0.0462 s; etc.).

### 5. Mesh & Verification Coverage
Attempt 3 ran on the **fine mesh (0.5 m background, 11,214,862 cells, revC)**. Verification covers D*/dx = 7.5 (band 5–10, PASS) and Pope resolved-TKE 84% (≥80%, PASS). It does **not** cover GCI (invalid for LES), first-cell y+ verification, Courant-based time-step evidence, or geometry revD.

### 6. Carry-Forward & Inlet Settings
Mesh, inlet BC (`atmBoundaryLayerInletVelocity`, Uref=8.0 m/s, Zref=6.1 m, z0=0.03 m, flowDir 240°), solver stack (fireFoam/EDC/fvDOM), probe layout, and "no steady solution" conclusion carry forward; nothing from the steady field is usable downstream.

### 7. Cost
- **One authorized case:** cannot be projected on the firm's basis (attempt 3 produced no physical simulated time → no rate; basis unmet on every condition; figure worth **nothing** if quoted).
- **Full 6-case matrix:** cannot be projected; any quoted figure unsupported.
- Time step accuracy-driven (25 samples/1.15 s period), Courant margin 10% below stability limit (1.0).
- **Attempt 3 vs authorized case:** not meaningful on a wall-clock-per-simulated-second basis (steady SIMPLE produced no physical time).

### 8. Discrepancies
All 8 ledger discrepancies (§E) are reported explicitly with conflicting values and required actions, including validation failure against certified D=118 min (E=+13 min, |E|/D=11.0%>10%, |E|=13 min>u_val=9 min) and open peer-review items 2, 5, 6, 9 blocking client release.

### 9. Reviewer & Stamp Block
Reviewer Marguerite Falk PE #42798; stamp boundary: *"CFD thermal analysis only. Fire-resistance rating certified separately by others."*

All formatting standards met: SI units on every value, simulated time to 2 decimals, wall clock in h:m, frequencies/periods to 2 decimals, write interval to 4 decimals. Disposition dated **10/10/2025**.