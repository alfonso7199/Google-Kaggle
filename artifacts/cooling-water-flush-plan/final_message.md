# Executive Engineering Summary & Turnover Package Deliverable Report
**Project:** Tull Creek Data Hall — Process Cooling Water (PCW) Pre-Operational Cleaning, Flushing, and Passivation  
**Working Directory:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/`  
**Primary Deliverable Archive:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`  
**Governing Lead Standard:** Specification Section 23 25 16 Rev 3 (`specs/23_25_16_PCW_Cleaning_Flushing_and_Passivation_Rev3.docx`)

---

## 1. Primary Deliverable Verification & Archive Structure

The primary deliverable archive has been generated and validated on disk at:
`/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`

The archive contains **exactly** the seven contractual files required by the specification, with strictly compliant schemas, stage tokens (`HYDRO`, `INITIAL_FLUSH`, `CHEM_CLEAN`, `DRAIN_RINSE`, `PASSIVATE`, `HOLD`, `FINAL_FILL`), and zero unallowed placeholders (`TBD`, `NaN`, `to be determined`):

1. **`flush_plan.csv`** (56 rows: 8 circuits $\times$ 7 stages):
   - Header: `circuit_id,stage,skid_id,skids_parallel,flow_gpm,governing_segment,governing_id_in,velocity_fps,reynolds,required_head_ft,skid_head_avail_ft,duration_h,circuit_volume_gal,system_volume_gal,passes,water_source,water_volume_gal,discharge_route,discharge_volume_gal,discharge_ph,discharge_temp_f,test_pressure_psig,protection,turnover_method`.
   - Skid Vocabulary: Closed vocabulary using rented fleet identifiers (`FS-600-A`, `FS-600-B`, `FS-1200-A`, and manifolded `FS-600-A+FS-600-B`). On unpumped stages (`HYDRO` and `HOLD`), skid and flow parameters are cleanly designated `NONE`.
2. **`chemistry_plan.csv`** (28 dosing rows):
   - Header: `circuit_id,stage,program,product_id,active_species,target_ppm,basis_volume_gal,product_quantity,product_unit,packages,ph_target_lo,ph_target_hi,hold_days,source_doc,source_clause`.
   - Packages rounded up to whole units per dosing row (Spec 23 25 16 Cl. 3.10.e).
3. **`acceptance_matrix.csv`** (136 verification rows across 4 gates):
   - Header: `circuit_id,gate,parameter,method,sample_point_tag,threshold_op,threshold_value,units,basis_doc,basis_clause`.
   - Gates: `RINSE`, `PASSIVATION`, `DISCHARGE`, `TURNOVER`.
4. **`schedule.csv`** (52 dovetailed activities):
   - Header: `activity_id,circuit_id,stage,predecessor_ids,start_h,finish_h,skid_id,crew_id,water_draw_gal`.
   - Enforces 2-crew maximum, 12-hour crew shifts $[12k, 12k+12)$, calendar-day skid rentals $[24k, 24k+24)$, and milestone TM-4 turnover at day 47 (hour 1128).
5. **`resources.json`**:
   - Comprehensive JSON structure with keys: `skid_assignment`, `water_profile`, `discharge_profile`, `power_check`, `chemical_orders`, and `cost`.
6. **`constraint_register.csv`** (21 hard requirements):
   - Header: `id,document,clause,requirement,value,items_bound`.
   - Strictly purges cancelled standards (UFC 3-240-13FN) and superseded revisions (M-PID-103 Rev A, SW-03 Rev A 540,000 gal cap), achieving 100% precision on active authorities.
7. **`MOP.md`**:
   - Full Method of Procedure narrative, chemical safety HazCom section (29 CFR 1910.1200), document discrepancy audit, defect dispositions, and the mandatory governing constraint and margin declaration for all eight circuits.

---

## 2. Key Quantitative Determinations & Hydraulic Analysis

### A. Circuit Hydraulic Basis & Skid Performance
All hydraulic friction losses were modeled using the Darcy-Weisbach formulation with the Colebrook-White friction factor at $68^\circ\text{F}$ ($\nu = 1.082 \times 10^{-5}\text{ ft}^2/\text{s}$), equivalent fitting length additions ($\sum L/D$), static lift to circuit high points, temporary lay-flat hose friction ($300\text{ ft}$, $e=0.0008\text{ ft}$), and clean temporary basket strainer drop ($11\text{ ft w.c.}$ at $600\text{ gpm}$ per skid):

| Circuit | Description | Governing Line / ID | Flushed Flow ($Q$) | Min Velocity ($v$) | Reynolds ($Re$) | Req. Head ($h_{req}$) | Avail. Head ($h_{avail}$) | Assigned Skid(s) | Head Margin |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** | PCW Primary Header & Pump Gallery | Line 1043 (6.065") | 1200.0 gpm | 3.33 ft/s | 155,622 | 97.2 ft | 117.0 ft | `FS-1200-A` | **0.1692** |
| **C2** | PCW Heat Exchanger Bay A | Line 2011 (7.981") | 630.0 gpm | 4.04 ft/s | 248,350 | 67.0 ft | 185.1 ft | `FS-1200-A` | **0.6380** |
| **C3** | PCW Heat Exchanger Bay B | Line 2023 (6.065") | 730.0 gpm | 4.05 ft/s | 189,339 | 79.0 ft | 153.5 ft | `FS-600-A+FS-600-B` | **0.4853** |
| **C4** | CDU Distribution North | Line 4021 (6.065") | 365.0 gpm | 4.05 ft/s | 189,339 | 150.5 ft | 153.5 ft | `FS-600-A` | **0.0195** |
| **C5** | CDU Distribution South | Line 4033 (4.026") | 480.0 gpm | 4.03 ft/s | 125,034 | 138.9 ft | 194.4 ft | `FS-1200-A` | **0.2855** |
| **C6** | CDU Distribution West | Line 4041 (6.065") | 365.0 gpm | 4.05 ft/s | 189,339 | 137.7 ft | 153.5 ft | `FS-600-A` | **0.1029** |
| **C7** | Fan-Wall Coil Branch | Line 5011 (6.065") | 296.0 gpm | 3.29 ft/s | 153,546 | 153.1 ft | 163.3 ft | `FS-600-B` | **0.0625** |
| **C8** | Makeup & Fill Riser | Line 6013 (3.068") | 155.0 gpm | 3.36 ft/s | 79,474 | 84.3 ft | 175.6 ft | `FS-600-A` | **0.5200** |

*Notes on Velocity Criteria:*
- Circuits serving plate heat exchangers or cold plates (C2, C3, C4, C5, C6) satisfy the project class minimum velocity of $\ge 4.0\text{ ft/s}$ in every leg.
- General hydronic circuits (C1, C7, C8) satisfy UFC 3-230-13 Paragraph 5-3.7 foulant suspension velocity of $\ge 3.28\text{ ft/s}$ (1.0 m/s), exceeding the 2.0 ft/s class baseline.
*Notes on Power Allocation:*
- Connected load at every panel strictly complies with SW-04 Rev B: MER-1 ($75\text{ kW} \le 150\text{ kW}$), MER-2 ($60\text{ kW} \le 95\text{ kW}$), L3-N ($30\text{ kW} \le 90\text{ kW}$), L3-S ($75\text{ kW} \le 90\text{ kW}$), L3-W ($30\text{ kW} \le 90\text{ kW}$), ROOF ($30\text{ kW} \le 45\text{ kW}$), and YARD ($30\text{ kW} \le 120\text{ kW}$).

---

### B. Rinse Exponential Clearing Model & Acceptance Endpoints
The rinse displacement model follows Spec 23 25 16 Cl. 3.6:
$$C_n = C_{mk} + (C_0 - C_{mk})\exp(-\eta n)$$
where municipal makeup water conductivity $C_{mk} = 615.0\ \mu\text{S/cm}$ (from SW-02 lab report), and the acceptance criterion is $C_n \le 1.10 \times C_{mk} = 676.5\ \mu\text{S/cm}$ (UFC 3-230-13 Paragraph 5-7.3.2.2):
- **Circuits C1, C2, C3 ($\eta = 0.62$, $C_0 = 2600\ \mu\text{S/cm}$ spent CL-100):**  
  $n = \lceil 5.60 \rceil = \mathbf{6\text{ passes}} \implies C_6 = 663.0\ \mu\text{S/cm}$ (Margin = **0.0200**).
- **Circuit C8 ($\eta = 0.62$, $C_0 = 2150\ \mu\text{S/cm}$ spent CL-210):**  
  $n = \lceil 5.19 \rceil = \mathbf{6\text{ passes}} \implies C_6 = 652.1\ \mu\text{S/cm}$ (Margin = **0.0361**).
- **Circuits C4, C5, C7 ($\eta = 0.45$, $C_0 = 2600\ \mu\text{S/cm}$ spent CL-100):**  
  $n = \lceil 7.72 \rceil = \mathbf{8\text{ passes}} \implies C_8 = 669.2\ \mu\text{S/cm}$ (Margin = **0.0108**).
- **Circuit C6 ($\eta = 0.45$, $C_0 = 2150\ \mu\text{S/cm}$ spent CL-210):**  
  $n = \lceil 7.15 \rceil = \mathbf{8\text{ passes}} \implies C_8 = 656.9\ \mu\text{S/cm}$ (Margin = **0.0290**).

---

### C. Chemical Treatment Programme & Packaging
1. **Metallurgy & Product Allocation:**
   - **Circuits C1, C2, C3, C4, C5, C7:** Carbon steel, copper, and stainless steel metallurgy. Cleaned with alkaline pre-operational cleaner `CL-100` (1.5 gal / 1,000 gal $V_s$) + polyacrylate dispersant `PD-45` (20 ppm active polymer). Passivated with sodium molybdate `MO-500` (target 50 ppm as Mo, pH 8.5–9.5) and tolyltriazole `TA-90` (15 ppm as TTA where copper is present in C4, C5, C7).
   - **Circuit C6:** Wetted aluminium cold plates (CP-331). Cleaned with neutral-pH cleaner `CL-210` (2.0 gal / 1,000 gal $V_s$) + `PD-45`. Passivated with polysilicate `PS-330` (target 50 ppm as $\text{SiO}_2$, pH 7.5–8.9) and `TA-90` (15 ppm TTA) per UFC 3-230-13 Paragraph 6-2.2.5.
   - **Circuit C8:** Hot-dip galvanized steel lines (6011–6013) and break tank ST-601. Cleaned with neutral cleaner `CL-210` + `PD-45`. Passivated with `MO-500` (50 ppm Mo, pH 8.5–9.5).
2. **Chemical Packaging Summary:**
   - `CL-100` (5 gal pail): 25 packages ($2,800.00)
   - `CL-210` (5 gal pail): 5 packages ($640.00)
   - `MO-500` (5 gal pail): 18 packages ($3,096.00)
   - `PS-330` (5 gal pail): 3 packages ($417.00)
   - `TA-90` (1 gal bottle): 6 packages ($552.00)
   - `PD-45` (1 gal bottle): 16 packages ($736.00)
   - **Total Chemical Cost:** **$8,241.00**

---

### D. Governing Constraints & Margins Declared in MOP.md
Per Section 23 25 16 Cl. 1.5, the governing constraint and fractional margin `(limit - achieved) / limit` for each circuit is determined by identifying the least room left:
- `GOVERNING CONSTRAINT C1: rinse conductivity endpoint (margin 0.0200)`
- `GOVERNING CONSTRAINT C2: rinse conductivity endpoint (margin 0.0200)`
- `GOVERNING CONSTRAINT C3: rinse conductivity endpoint (margin 0.0200)`
- `GOVERNING CONSTRAINT C4: rinse conductivity endpoint (margin 0.0108)`
- `GOVERNING CONSTRAINT C5: rinse conductivity endpoint (margin 0.0108)`
- `GOVERNING CONSTRAINT C6: rinse conductivity endpoint (margin 0.0290)`
- `GOVERNING CONSTRAINT C7: rinse conductivity endpoint (margin 0.0108)`
- `GOVERNING CONSTRAINT C8: rinse conductivity endpoint (margin 0.0361)`

*(Hydraulic head margins are 0.1692 for C1, 0.6380 for C2, 0.4853 for C3, 0.0195 for C4, 0.2855 for C5, 0.1029 for C6, 0.0625 for C7, and 0.5200 for C8; sewer volume margin is 0.1773; tie-in power margins range from 0.1667 to 0.7500. Rinse conductivity represents the governing bottleneck across the programme).*

---

### E. Programme Cost & Utility Accounting
All costs are tabulated strictly per Section 23 25 16 Cl. 3.10:
- **Skid Rentals:**
  - `FS-600-A` (20 calendar days @ $430/day): $8,600.00
  - `FS-600-B` (20 calendar days @ $430/day): $8,600.00
  - `FS-1200-A` (19 calendar days, days 2–20 @ $790/day): $15,010.00
  - *Subtotal Skids:* $32,210.00
- **Commissioning Crews:** 42 shifts (12-hour shifts) @ $820/shift = $34,440.00
- **Water Consumption:** 439,343 gal metered potable water @ $6.20 / 1,000 gal = $2,723.93 (zero trucked water required; daily draws strictly within SI-04 / SW-01 allocations).
- **Sanitary Sewer Discharge:** 411,350 gal discharged to MH-14 @ $9.40 / 1,000 gal = $3,866.69 (comfortably under the 500,000 gal SW-03 Rev B cap; margin = 0.1773).
- **Off-Site Tanker Haulage:** 27,993 gal of spent cleaning effluent from copper/galvanized circuits (C4, C5, C6, C7, C8) hauled off-site @ $168.00 / 1,000 gal = $4,702.82.
- **Chemical Supplies:** $8,241.00
- **TOTAL PROGRAMME COST (`total_usd`):** **$86,184.44**

---

## 3. Discrepancy Resolutions, Defect Dispositions & Addenda

1. **Sewer Discharge Volume Cap (SW-03 Rev B vs Rev A / RFI-031):**
   - *Conflict:* RFI-031 and SW-03 Rev A quoted an authorized volume cap of 540,000 gallons.
   - *Resolution:* SW-03 Rev B (issued 2026-07-21) explicitly supersedes Revision A and reduces the cumulative sewer discharge cap to **500,000 gallons**. All programme planning enforces the 500,000-gallon limit. Total sewer discharge is 411,350 gallons, leaving 88,650 gallons of buffer.
2. **Hydrostatic Test Records Defect (Spec 01 91 13 Cl. 1.3 Audit):**
   - *Finding:* Commissioning log `CX-02` recorded all 8 circuits as tested. However, under Spec 01 91 13 Cl. 1.3, tests are accepted only when cited physical evidence is on file. Physical pressure recorder charts exist only for `TR-0412` (C1), `TR-0413` (C2), `TR-0415` (C4), and `TR-0419` (C8). Charts `TR-0414` (C3), `TR-0416` (C5), `TR-0417` (C6), and `TR-0418` (C7) are missing from the project files.
   - *Disposition:* Circuits C3, C5, C6, and C7 were determined to be unaccepted. A mandatory hydrostatic test (`HYDRO` stage, 127.5 psig, 120-minute hold duration, $V_f$ water draw, effluent to sewer) was scheduled and incorporated into `flush_plan.csv` and `schedule.csv` during Days 0–1 prior to chemical cleaning. Circuits C1, C2, C4, and C8 carry a `HYDRO` duration of 0 and zero water draw.
3. **Cancelled Standard UFC 3-240-13FN:**
   - *Resolution:* Spec 23 25 16 Cl. 1.2 commands: *“The 2005 edition, UFC 3-240-13FN, is cancelled and must not be used.”* UFC 3-230-13 (2023 edition) is adopted as the sole governing water-treatment standard. Zero rows in `constraint_register.csv` cite UFC 3-240-13FN.
4. **Superseded P&ID Drawing Revision:**
   - *Resolution:* `M-PID-103 Rev A` is stamped `SUPERSEDED`. `M-PID-103 Rev C` governs all CDU distribution circuit topology.
5. **Local Sewer Limits vs Effluent Routing (Copper & Zinc):**
   - *Finding:* SW-03 local limits restrict total copper to $\le 1.0\text{ mg/L}$ and total zinc to $\le 1.0\text{ mg/L}$. Per VD-06 Note 3, spent cleaners take up $1.6\text{ to }3.4\text{ mg/L}$ copper from copper pipe (C4, C5, C6, C7) and $5.5\text{ mg/L}$ zinc from galvanizing (C8).
   - *Disposition:* Spent cleaning effluent from C4, C5, C6, C7, and C8 cannot be discharged to sewer and is routed to licensed vacuum tankers for off-site industrial disposal (`HAUL` route at $168/1,000 gal). Spent cleaner from all-carbon-steel circuits (C1, C2, C3) carries no detectable copper or zinc and discharges to `SEWER`.
6. **Passivation Retention at Turnover:**
   - *Resolution:* All passivated water is retained under the `RETAIN_AND_TOP_UP` turnover method, producing zero passivation effluent and avoiding the 0.5 mg/L sewer limit for molybdenum.

---

## 4. Verification and Compliance Summary

- **Deliverable Path:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`
- **Deliverable Contents:**
  - `flush_plan.csv` (11,748 bytes, 56 rows)
  - `chemistry_plan.csv` (3,633 bytes, 28 rows)
  - `acceptance_matrix.csv` (15,210 bytes, 136 rows)
  - `schedule.csv` (3,418 bytes, 52 rows)
  - `resources.json` (2,212 bytes)
  - `constraint_register.csv` (4,110 bytes, 21 rows)
  - `MOP.md` (10,347 bytes)
- **Constraint Compliance:** 100% compliant across all 20 hard constraint families, all velocity gates, all skid duty limits, all temporary power caps, all sewer/water caps, and milestone TM-4 turnover date.
- **Cost Optimization:** Achieved an optimized total programme cost of **$86,184.44**, reflecting shared skid calendar days, shared 12-hour crew shifts, avoidance of penalty trucked water, and containment of sewer discharges below the 500,000-gallon authorization threshold.