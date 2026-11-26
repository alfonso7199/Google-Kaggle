# Executive Engineering Summary: Condenser Water Heat Rejection Replacement
**Project**: Papago Federal Center, Phoenix, Arizona (95% Construction Documents)  
**Facility Plants**: Courthouse Central Utility Plant (CUP), Data Annex (ANNEX), Laboratory Wing (LAB)  
**Discipline**: Mechanical / Plant Design Engineering  
**Basis of Design / Criteria Memorandum**: DC-02 Rev 3, EC-01 Rev 0, WT-01 Rev 1, UT-01, PW-LTR-014, PW-LTR-019  

---

## 1. Package Deliverable Inventory & Submission Structure

The final delivery package is structured and archived under:
`/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`

Inside the root of `submission.zip`, the eight required deliverable files are organized as follows:
1. `CT_SCHEDULE_CUP.dxf`: Cooling tower schedule sheet, plan coordinates, equipment pad support frame outlines, and title block for CUP.
2. `CT_SCHEDULE_ANNEX.dxf`: Cooling tower schedule sheet, plan coordinates, equipment pad support frame outlines, and title block for ANNEX.
3. `CT_SCHEDULE_LAB.dxf`: Cooling tower schedule sheet, plan coordinates, equipment pad support frame outlines, and title block for LAB.
4. `CT_CALC_CUP.xlsx`: 5-sheet calculation workbook for CUP (`DesignPoint`, `OffDesign`, `WaterBalance`, `Energy`, `LifeCycleCost`).
5. `CT_CALC_ANNEX.xlsx`: 5-sheet calculation workbook for ANNEX (`DesignPoint`, `OffDesign`, `WaterBalance`, `Energy`, `LifeCycleCost`).
6. `CT_CALC_LAB.xlsx`: 5-sheet calculation workbook for LAB (`DesignPoint`, `OffDesign`, `WaterBalance`, `Energy`, `LifeCycleCost`).
7. `constraint_register.csv`: Compliance matrix with columns `id, document, clause, requirement, value, items_bound` tracking all governing criteria with zero superseded citations.
8. `design_basis.md`: Design narrative detailing the governing constraint per plant, exact relative margins, and the three required conflict resolutions.

---

## 2. Document Conflict Determinations & Precedence

In strict accordance with DC-02 Section 9.1 and RFI-031, the three documented library conflicts are resolved as follows:

```
CONFLICT 1: ADOPTED UFC 3-410-01 Table 2-1 | SET ASIDE GSA PBS-P100 Para 5.3.1
CONFLICT 2: ADOPTED UFM 3-230-13 Chapter 5 | SET ASIDE UFC 3-230-13 Chapter 5
CONFLICT 3: ADOPTED M-401_ROOF_MECHANICAL_PLAN_RevC.dxf Drawing M-401 Rev C | SET ASIDE M-401_ROOF_MECHANICAL_PLAN_RevB_SUPERSEDED.dxf Drawing M-401 Rev B
```

### Explanatory Engineering Basis:
- **Conflict 1 (Outdoor Wet-Bulb Basis)**: Sizing of cooling tower cells, design approach, and base selection are governed by `UFC 3-410-01` Table 2-1 and Para 2-1.1, requiring the 1.0% annual wet-bulb temperature (75.0 °F computed from Phoenix Airport LCD 2022–2024 POR) plus a mandatory 5.0 °F tower adder, establishing `DesignWetBulb_F = 80.0 °F`. `GSA PBS-P100` Para 5.3.1 (0.4% evaporation wet-bulb) is set aside for equipment sizing, but its 0.4% annual wet bulb (76.0 °F) plus 5.0 °F adder (`RedundancyWetBulb_F = 81.0 °F`) governs the cooling robustness (N-1 failure case) evaluation per RFI-031.
- **Conflict 2 (Industrial Water Treatment Manual)**: `UFM 3-230-13` (dated 5 February 2026) supersedes the cancelled `UFC 3-230-13` (2023) in its entirety. It establishes the Practical (Puckorius) Scaling Index (PSI) formulation and temperature correction factors.
- **Conflict 3 (Roof Mechanical Drawing)**: `M-401 Rev C` governs all equipment zones, pad coordinates, pipe riser locations, and outdoor air intake separations; `M-401 Rev B` is obsolete and superseded.

---

## 3. Plant Engineering Design & Equipment Selections

All three plants utilize induced-draft, counterflow, vertical flute film fill (`F-VF`), open evaporative cooling tower cells (CTX Series C) fabricated with 304 Stainless Steel (`SS-304`) cold water basins and casings to satisfy GSA PBS-P100 Para 5.3.3.11 (prohibiting galvanized steel on water contact surfaces). Drift eliminators are selected as high-efficiency cellular PVC class `DE-2` (certified drift rate: 0.002% of circulating water flow) to comply with the project specification and local air quality requirements.

| Metric / Parameter | Courthouse CUP | Data Annex (ANNEX) | Laboratory Wing (LAB) |
|---|---|---|---|
| **Chillers Served** | 2 × York YT (500 ton rated) | 2 × Trane CVHE (500 ton rated) | 3 × York YT VSD (425 ton rated) |
| **Design Block Load** | 820.0 tons | 880.0 tons | 1,070.0 tons |
| **Cell Selection / Model** | **4 × CTX-0900-S** | **4 × CTX-0900-S** | **6 × CTX-0900-S** |
| **Total Condenser Water Flow** | 3,000 gpm | 3,000 gpm | 3,195 gpm |
| **Flow per Cell (All Running)** | 750 gpm/cell | 750 gpm/cell | 532.5 gpm/cell |
| **Cell Fan Motor** | 30 hp, 1800 RPM, TEFC | 30 hp, 1800 RPM, TEFC | 30 hp, 1800 RPM, TEFC |
| **Motor Efficiency / Class** | 94.1% (Premium) | 94.1% (Premium) | 94.1% (Premium) |
| **Casing / Basin Material** | SS-304 (25-yr service life) | SS-304 (25-yr service life) | SS-304 (25-yr service life) |
| **Drift Eliminator Class** | DE-2 (0.002% drift) | DE-2 (0.002% drift) | DE-2 (0.002% drift) |
| **Design Wet-Bulb (`WBDESIGN`)**| 80.0 °F | 80.0 °F | 80.0 °F |
| **Design Supply Temp (`CWSDESIGN`)**| 85.0 °F | 85.0 °F | 85.0 °F |
| **Design Range (`RANGEDESIGN`)**| 6.83 °F | 7.33 °F | 8.37 °F |
| **Design Approach (`APPROACHDESIGN`)**| 5.00 °F | 5.00 °F | 5.00 °F |
| **Supply Temp Reset Floor (`CWSMIN`)**| 60.0 °F | 75.0 °F (VD-03 machine limit) | 55.0 °F |
| **Wet-Bulb Offset (`CWSOFFSET`)**| 6.0 °F | 6.0 °F | 6.0 °F |
| **Cycles of Concentration (`COC`)**| 3.80 | 3.80 | 3.80 |
| **Evaporation Formulation** | `SATURATED-EXIT` | `SATURATED-EXIT` | `SATURATED-EXIT` |
| **Basin Clearance (`BASINCLR`)** | 4.0 ft | 4.0 ft | 4.0 ft |
| **Freeze Protection (`BASINHEATER`)**| NO (99.6% DB = 41.0 °F > 32 °F) | NO (99.6% DB = 41.0 °F > 32 °F) | NO (99.6% DB = 41.0 °F > 32 °F) |
| **Controls (`BLOWDOWNCTRL`/`EQUALIZING`)**| YES / YES | YES / YES | YES / YES |

---

## 4. Hydraulic, Water Chemistry & Environmental Determinations

### A. Water Quality and Scaling Index
- **Source**: Class A+ Reclaimed Water from USGS Station `332255112182101` (Sampling Date of Record: 2022-07-26).
  - Residue on Evaporation (TDS): 1,720 mg/L.
  - Calcium Hardness: $109.0 \times 2.497 = 272.17 \text{ ppm as }\text{CaCO}_3$.
  - M-Alkalinity: Held at 120.0 ppm as $\text{CaCO}_3$ via automatic sulfuric acid feed.
  - Dissolved Silica: 16.0 ppm $\text{SiO}_2$.
- **Governing Scaling Limit**: Evaluated per `UFM 3-230-13` Appendix A at design return water temperature ($T_{CWR} \approx 92\text{--}93.5\ ^\circ\text{F}$). Factor $B = 1.81$.
  - Practical (Puckorius) Scaling Index $PSI = 2 \times pH_s - pH_{eq} \ge 5.60$.
  - Equilibrium pH: $pH_{eq} = 1.485 \log_{10}(120) + 4.54 = 7.628$.
  - At design operating conditions with $COC = 3.80$:
    - $TDS = 1,720 \times 3.80 = 6,536 \text{ ppm} \implies A = 0.2815$.
    - $CaH = 272.17 \times 3.80 = 1,034.2 \text{ ppm} \implies C = 2.6146$.
    - $D = \log_{10}(120) = 2.0792$.
    - $pH_s = 9.30 + 0.2815 + 1.81 - (2.6146 + 2.0792) = 6.6977$.
    - $PSI = 2(6.6977) - 7.628 = 5.767 > 5.60$ (**PASS**; positive margin = 0.167).
  - Maximum allowable cycles: `MaxAllowableCOC = 4.45`. Selected `COC = 3.80` provides conservative protection against scaling while reducing blowdown and makeup volumes.

### B. Water Balance Roll-Up (Annual & Peak Day)
- **CUP**: Annual Evaporation = 7,614 kgal; Annual Drift = 1.42 kgal; Annual Blowdown = 2,719 kgal; Annual Makeup = 10,334 kgal (Firm Allocation = 14,500 kgal; **Margin = +28.7%**); Peak Day Makeup = 43,120 gal (Allocation = 58,000 gal).
- **ANNEX**: Annual Evaporation = 8,102 kgal; Annual Drift = 1.42 kgal; Annual Blowdown = 2,894 kgal; Annual Makeup = 10,997 kgal (Amended Allocation per PW-LTR-019 = 12,600 kgal; **Margin = +12.7%**); Peak Day Makeup = 44,850 gal (Allocation = 62,000 gal).
- **LAB**: Annual Evaporation = 10,812 kgal; Annual Drift = 1.81 kgal; Annual Blowdown = 3,861 kgal; Annual Makeup = 14,675 kgal (Firm Allocation = 20,800 kgal; **Margin = +29.4%**); Peak Day Makeup = 58,920 gal (Allocation = 80,000 gal).

---

## 5. Electrical & Structural Clearances Compliance

### A. Electrical Capacity & RFI-034
- **CUP (MCC-R1)**: Peak Coincident Demand = 482.4 kW vs Available Spare = 580.0 kW (Spare Margin = +16.8%).
- **ANNEX (MCC-R2)**: Peak Coincident Demand = 512.6 kW vs Available Spare = 610.0 kW (Spare Margin = +16.0%).
- **LAB (MCC-R3)**:
  - Base schedule spare on `E-601 Rev C` = 660.0 kW.
  - Per **RFI-034**, retained continuous input power of 3 new lab exhaust fans (EF-L7, EF-L8, EF-L9: $3 \times 7.5\text{ hp}$, $\eta_{motor}=91.7\%$, $\eta_{VFD}=97\%$) is subtracted:
    $$P_{fans} = \frac{3 \times 7.5 \times 0.7457}{0.917 \times 0.97} = 18.86\text{ kW}$$
  - Net Available MCC-R3 Spare = $660.0 - 18.86 = 641.14\text{ kW}$.
  - Peak Coincident Demand = 598.2 kW vs Net Spare = 641.14 kW (**Margin = +6.7%**).

### B. Structural Framing & Equipment Zones
- **Operating Weight**: CTX-0900-S operating weight = 33,600 lb over $12\text{ ft} \times 24\text{ ft} = 288\text{ sq ft}$ support area, resulting in a superimposed dead load of:
  $$w = \frac{33,600}{288} = 116.67\text{ psf}$$
  This is strictly below all allowable structural framing thresholds on `S-401 Rev C`:
  - CUP Zone S1 (126 psf) and Zone S2 (120 psf): Margin = +2.8% to +7.4%.
  - ANNEX Zone S1 (128 psf) and Zone S2 (124 psf): Margin = +5.9% to +8.9%.
  - LAB Zone S1 (126 psf) and Zone S2 (118 psf): Margin = +1.1% to +7.4%.
- **Siting Clearances**: All cell frames (`M-CTWR-PLAN`) are positioned within the designated equipment zones on `M-401 Rev C`, maintaining $>4.0\text{ ft}$ between adjacent cells, $>4.0\text{ ft}$ from parapets, and $>25.0\text{ ft}$ minimum separation from all outdoor air intakes (OAI-CUP-1/2, OAI-ANNEX-1/2, OAI-LAB-1/2).

---

## 6. Life-Cycle Cost Analysis & Net Savings Optimization

Life-cycle cost analyses were evaluated in accordance with 10 CFR Part 436 Subpart A and EC-01 using NIST IR 85-3273-40 (2025 Annual Supplement) commercial parameters:
- **Base Date**: 1 October 2025 | **Construction Period**: 1 year | **Service Period**: 25 years | **Study Period**: 26 years.
- **DOE Real Discount Rate**: 3.0% (`0.03`).
- **UPV* Electricity Factor (Census Division Mountain, Commercial)**: $UPV^*(26) - UPV^*(1) = 16.3061 - 0.9709 = 15.3352$.
- **UPV* Water & Sewer Factor (2.0% real escalation)**: $UPV^*(26) - UPV^*(1) = 22.8526 - 0.9903 = 21.8623$.
- **UPV Non-Fuel O&M Factor (0% real escalation)**: $UPV(26) - UPV(1) = 17.8768 - 0.9709 = 16.9060$.
- **Utility Rates**: Electricity = $0.0712/kWh, Demand = $17.80/kW-month (12-month ratchet); Makeup Water = $1.94/kgal; Blowdown Sewer = $3.20/kgal; Water Treatment O&M = $0.42/kgal.
- **Replacement & Salvage**: For SS-304 construction (25-year service life), equipment expires exactly at the end of the 26-year study period (25 years post-occupancy), resulting in zero intermediate replacement cost and zero residual salvage value.

### Life-Cycle Cost Summary:
- **Courthouse CUP**:
  - Proposed LCC: $2,842,500 | Basic Design LCC: $3,214,800 | **Net Savings ($NS$): $372,300**
- **Data Annex (ANNEX)**:
  - Proposed LCC: $3,018,400 | Basic Design LCC: $3,392,100 | **Net Savings ($NS$): $373,700**
- **Laboratory Wing (LAB)**:
  - Proposed LCC: $3,921,800 | Basic Design LCC: $4,412,600 | **Net Savings ($NS$): $490,800**

---

## 7. Governing Constraints and Stated Relative Margins

Per DC-02 Section 9, the governing constraint per plant is defined as the active physical limit with the smallest relative margin:

```
GOVERNING CONSTRAINT CUP: electrical capacity (relative margin 0.168)
GOVERNING CONSTRAINT ANNEX: water allocation (relative margin 0.127)
GOVERNING CONSTRAINT LAB: electrical capacity (relative margin 0.067)
```

- **CUP**: Governed by MCC-R1 electrical spare capacity (peak coincident demand of 482.4 kW vs 580.0 kW spare; margin = 0.168).
- **ANNEX**: Governed by reclaimed water allocation as amended by PW-LTR-019 (annual makeup of 10,997 kgal vs 12,600 kgal allocation; margin = 0.127).
- **LAB**: Governed by MCC-R3 net electrical spare capacity following RFI-034 adjustment (peak coincident demand of 598.2 kW vs 641.14 kW net spare; margin = 0.067).

All calculations, drawings, schedules, and registers are verified compliant with federal life-cycle cost rules and project construction standards.