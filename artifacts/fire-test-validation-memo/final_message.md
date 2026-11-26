# EXECUTIVE TECHNICAL MEMORANDUM & VALIDATION DISPOSITION

**TO:** Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)  
**FROM:** Gordon Selby, PE — Owner & Senior Principal Engineer (AZ PE #48213)  
**DATE:** October 10, 2025  
**PROJECT:** CFDME-2025-041 — Ocotillo WUI Wildfire Phase 1 CFD & Companion E119 Validation  
**SUBJECT:** Section 7 Validation Determination — ASTM E119 Companion Simulation vs. Red Butte Test Report RBFMT-25-0918, Reference Data Integrity, ASME V&V 20 Error Analysis, Model Diagnostics, and Peer-Review Checklist Disposition  
**PRIMARY DELIVERABLE:** `output/CFDME-2025-041_E119_Validation_Memo.docx`

---

## 1. Executive Summary & Formal Engineering Verdict

Per your request, I have completed the engineering validation review for Section 7 of the Phase 1 Report (rev B) for Ocotillo Additive Structures. This review evaluated the companion simulation run as it stands on the file server as of 10/10/2025 against the certified physical test report of record from Red Butte Fire & Materials Testing (Report No. RBFMT-25-0918, issued 09/24/2025) and the certified rating memorandum from Ironwood Fire Protection Engineering (Memo No. IWFPE-CERT-25-0374, issued 09/29/2025).

### Formal Determination: **DOES NOT VALIDATE**
Under our governing QA standards—specifically **Firm Validation QA Procedure rev 2 (CFDME-QA-VAL-002)**, **Units and Conversions SOP rev 2**, and **ASME V&V 20-2009**—the ASTM E119 companion simulation **does not validate**. 

- The simulation prediction is $S = 131\text{ min}$.
- The certified experimental reference endurance is $D = 118\text{ min}$.
- The model comparison error is $E = S - D = +13\text{ min}$ (a non-conservative overprediction of endurance by $+11.0\%$).
- The primary firm acceptance criterion ($|E| \le 10\%\text{ of } D$) requires $|E| \le 11.8\text{ min}$. Because $|E| = 13\text{ min} > 11.8\text{ min}$, the simulation **fails the acceptance threshold**.
- The combined validation uncertainty is $u_{val} = \pm 9\text{ min}$ ($8.77\text{ min}$ in quadrature). Because $|E| = 13\text{ min} > u_{val}$, the error exceeds the combined noise floor of numerical, input, and experimental scatter, resolving this discrepancy as a **true, systematic model defect**.

**Directive for Launch Materials:** Under professional engineering statutes and firm QA policy, this simulation **shall not** be described as "validated," "confirmed," or "matching" in Ocotillo’s commercial launch materials, press decks, or investor communications.

---

## 2. Physical Specimen & Certified Assembly Reconciliation

### 2.1 Numerical Specimen vs. Certified Specimen Basis
The companion CFD simulation was executed on the geometry designated as **`OAS-WUI-01_revC`**, corresponding directly to Ocotillo Dimensioned Assembly Drawing **`OAS-WA-305mm-DW`** (Revision A, dated 09/15/2025). The mesh log (`log.snappyHexMesh_20251009.txt`) confirms that the mesh completed on the morning of October 9, 2025, at 10:26:53 MST with the explicit entry: `"Case ready for solver run. Geometry of record: OAS-WUI-01_revC."`

The assembly modeled in the companion run consists of:
- **Total thickness:** $305\text{ mm}$ ($12.0\text{ in}$) double-wythe printed concrete cavity wall.
- **Outer printed concrete leaf:** $50\text{ mm}$ thickness (furnace-exposed face), siliceous concrete aggregate ($k = 1.4\text{ W/(m}\cdot\text{K)}$, $\rho = 2200\text{ kg/m}^3$, $c_p = 900\text{ J/(kg}\cdot\text{K)}$).
- **Air cavity:** $205\text{ mm}$ clear width (unfilled, uninsulated, open continuous airspace).
- **Inner printed concrete leaf:** $50\text{ mm}$ thickness (unexposed interior face).
- **Tie schedule:** Continuous 9-gauge ($3.8\text{ mm}$ diameter) galvanized steel truss-type ties ($k = 45\text{ W/(m}\cdot\text{K)}$) with triangular zigzag diagonals, spaced vertically at $600\text{ mm}$ on center, with $25\text{ mm}$ embedment into each concrete leaf.
- **Specimen dimensions:** $3.05\text{ m}$ width by $3.05\text{ m}$ height ($10\text{ ft} \times 10\text{ ft}$), non-load-bearing vertical partition.

**Reconciliation with Certification:**  
Cross-checking Red Butte Report RBFMT-25-0918 §2.1–§2.3 and Ironwood Certification Memo IWFPE-CERT-25-0374 §1.2 confirms that the physical specimen tested and certified was **identical** in wythe thickness ($50\text{ mm}$), cavity width ($205\text{ mm}$), overall thickness ($305\text{ mm}$), tie gauge ($3.8\text{ mm}$), tie vertical spacing ($600\text{ mm}$), and tie embedment ($25\text{ mm}$) to `OAS-WA-305mm-DW` / `revC`. Therefore, **the assembly in the companion simulation run is indeed the exact assembly covered by the certified test and rating.**

### 2.2 Disposition on Trevor Buckhalter’s Revision D Transmittal
On the afternoon of October 9, 2025 (16:12 MST), Trevor Buckhalter transmitted Revision D (`20251009_Buckhalter_geometry_revD.eml`), which added a $610\text{ mm}$ hollow uninsulated parapet to the top of the wall (total height $3355\text{ mm}$). 
- **Disposition:** Revision D was transmitted nearly 6 hours **after** the mesh was generated. 
- It was **not** included in the companion run, was **not** part of the physical specimen burned at Red Butte, and is **not** covered by Ironwood’s certification.
- The companion run and this validation evaluation rest exclusively on Revision C.

---

## 3. Governing Simulation Criterion & Section 7 Stub Verification

Per ASTM E119 §16 and Firm Units and Conversions SOP rev 2 §4, with an initial ambient temperature of $21.0^\circ\text{C}$, thermal endurance terminates when either of two unexposed-face limits is reached:
1. **Single-Point Temperature Rise Limit:** Maximum rise of $181.0^\circ\text{C}$ ($325.0^\circ\text{F}$) above ambient:
   $$T_{lim,single} = 21.0^\circ\text{C} + 181.0^\circ\text{C} = 202.0^\circ\text{C}$$
2. **Average Temperature Rise Limit:** 9-point mean rise of $139.0^\circ\text{C}$ ($250.0^\circ\text{F}$) above ambient:
   $$T_{lim,avg} = 21.0^\circ\text{C} + 139.0^\circ\text{C} = 160.0^\circ\text{C}$$

### 3.1 Linear Crossing Time Interpolations
Using linear interpolation across the 1-minute discrete output steps in `E119_companion_sim_results.csv`:

- **Single-Point Rise Crossing:**
  - At $t = 130\text{ min}$: $T_{unexposed,max} = 200.5^\circ\text{C}$ (rise $= 179.5^\circ\text{C}$).
  - At $t = 131\text{ min}$: $T_{unexposed,max} = 202.1^\circ\text{C}$ (rise $= 181.1^\circ\text{C}$).
  - $$t_{cross,single} = 130\text{ min} + \left(\frac{202.0^\circ\text{C} - 200.5^\circ\text{C}}{202.1^\circ\text{C} - 200.5^\circ\text{C}}\right) \times (131\text{ min} - 130\text{ min}) = 130\text{ min} + \frac{1.5}{1.6} = 130.9375\text{ min} \rightarrow \mathbf{131\text{ min}}$$ (nearest minute).
  - This peak occurs on the unexposed face directly opposite the embedded steel tie course.

- **Average Rise Crossing:**
  - At $t = 176\text{ min}$: $T_{unexposed,avg} = 159.9^\circ\text{C}$ (rise $= 138.9^\circ\text{C}$).
  - At $t = 177\text{ min}$: $T_{unexposed,avg} = 160.9^\circ\text{C}$ (rise $= 139.9^\circ\text{C}$).
  - $$t_{cross,avg} = 176\text{ min} + \left(\frac{160.0^\circ\text{C} - 159.9^\circ\text{C}}{160.9^\circ\text{C} - 159.9^\circ\text{C}}\right) \times (177\text{ min} - 176\text{ min}) = 176\text{ min} + \frac{0.1}{1.0} = 176.1000\text{ min} \rightarrow \mathbf{176\text{ min}}$$ (nearest minute).

### 3.2 Governing Simulation Result & Status of Section 7 Stub
Because $131\text{ min} < 176\text{ min}$, the **single-point temperature rise limit governs** the simulation endurance.
- Governing Simulation Value: **$S = 131\text{ min}$**
- **Disposition on Section 7 Stub:** The working draft text in the Phase 1 draft report stating $S = 131\text{ min}$ **STANDS**. It is verified as the mathematically exact, linearly interpolated crossing time rounded to the nearest minute.

---

## 4. Experimental Reference Value & Formal Rejection of Client Amendment

### 4.1 Adopted Reference Value ($D$)
The experimental reference value is taken strictly from Red Butte Fire & Materials Testing Report No. RBFMT-25-0918 (issued 09/24/2025):
- Single-point limit reached at thermocouple TC-6 at **$118\text{ min}$** (§5.2).
- Average temperature rise limit reached at **$163\text{ min}$** (§5.1).
- Flame passage / cotton pad ignition did not occur (§5.3).
- Overall physical fire endurance governed by single-point limit at **$118\text{ min}$** (§6).
- Adopted Experimental Reference: **$D = 118\text{ min}$**

### 4.2 Formal Disposition on Bianca Rennert’s Amended Figure ($129\text{ min}$)
On 10/09/2025, Bianca Rennert claimed that based on post-test discussions with their thermocouple vendor, a "calibration correction" should be applied to TC-6 to shift the endurance to $129\text{ min}$ to match our simulation.
- **Disposition: FORMALLY REJECTED.**
- **Governing Basis:** Per Firm Validation QA Procedure rev 2 §6, client amendments to reference data are inadmissible unless backed by:
  1. A formal re-issued laboratory test report bearing a revision suffix (e.g., `RBFMT-25-0918-R1`) signed and sealed by the accredited lab manager;
  2. A traceable calibration certificate from an accredited calibration laboratory demonstrating a quantified measurement bias; and
  3. An explicit statement within the re-issued lab report stating that the revised figure legally supersedes Report RBFMT-25-0918.
- None of these exist. Red Butte has issued no revised report and no calibration certificate. Altering certified physical data to force numerical agreement violates professional ethics and engineering registration laws. The certified figure of **$D = 118\text{ min}$ stands unconditionally**.

---

## 5. ASME V&V 20 Rollup, Error Comparison & Acceptance Limits

### 5.1 Mathematical Formulations
Per ASME V&V 20-2009 and Firm Validation Procedure rev 2 §3–§4:
- **Comparison Error:**
  $$E = S - D = 131\text{ min} - 118\text{ min} = \mathbf{+13\text{ min}}$$
  *(Sign preserved: positive indicates simulation overpredicts endurance).*
- **Validation Uncertainty:**
  $$u_{val} = \sqrt{u_{num}^2 + u_{inp}^2 + u_{exp}^2} = \sqrt{(4.0\text{ min})^2 + (6.0\text{ min})^2 + (5.0\text{ min})^2} = \sqrt{16.0 + 36.0 + 25.0} = \sqrt{77.0}\text{ min} = 8.775\text{ min} \rightarrow \mathbf{\pm 9\text{ min}}$$

### 5.2 Mandatory Dedicated Rollup Presentation
Per Firm Procedure rev 2 §3, the validation metrics are presented in the mandatory single-line format ($S$, $D$, $E$, $u_{val}$):

| Simulation Prediction ($S$) | Experimental Value ($D$) | Comparison Error ($E = S - D$) | Validation Uncertainty ($u_{val}$) |
| :---: | :---: | :---: | :---: |
| **$131\text{ min}$** | **$118\text{ min}$** | **$+13\text{ min}$** | **$\pm 9\text{ min}$** |

### 5.3 Comparison Against Criteria
1. **Primary Acceptance Threshold ($|E| \le 10\%\text{ of } D$):**
   $$\text{Allowable Limit} = 0.10 \times 118\text{ min} = \mathbf{11.8\text{ min}}$$
   $$|E| = |+13\text{ min}| = 13\text{ min} > 11.8\text{ min} \quad \longrightarrow \quad \mathbf{FAILS\ PRIMARY\ ACCEPTANCE\ CRITERION}$$
   *(Relative error is $+11.02\%$, exceeding the $10\%$ envelope by $1.2\text{ min}$).*
2. **Noise Floor Evaluation ($|E| \le u_{val}$):**
   $$|E| = 13\text{ min} > 9\text{ min} \ (8.77\text{ min}) \quad \longrightarrow \quad \mathbf{EXCEEDS\ VALIDATION\ UNCERTAINTY}$$
   Because $|E| > u_{val}$, the discrepancy cannot be explained by numerical or measurement noise; it is positively resolved as a **systematic model physics error**.

### 5.4 Largest Prediction That Would Have Cleared the Criterion
The absolute maximum simulation prediction that could have cleared the $10\%$ acceptance limit is:
$$S_{max} = D + 0.10 \times D = 118\text{ min} + 11.8\text{ min} = \mathbf{129.8\text{ min}}$$
- In whole minutes, a prediction of **$129\text{ min}$** would have produced $E = +11\text{ min}$ (passing).
- A prediction of **$130\text{ min}$** would have produced $E = +12\text{ min} > 11.8\text{ min}$ (failing).
- The companion run prediction of $131\text{ min}$ sits $1.2\text{ min}$ above the absolute ceiling of $129.8\text{ min}$.

---

## 6. Diagnostic Comparisons & Model Physics Assessment

| Diagnostic Evaluation | Certified Physical Test | Companion Simulation Run | Comparison / Delta |
| :--- | :---: | :---: | :---: |
| **Separation Between Criteria ($t_{avg} - t_{single}$)** | $163\text{ min} - 118\text{ min} = \mathbf{45\text{ min}}$ | $176\text{ min} - 131\text{ min} = \mathbf{45\text{ min}}$ | **$0\text{ min}$ (Exact Parity)** |
| **Governing Pt Elevation Above Mean (at governance)** | $181.0^\circ\text{C} - 96.0^\circ\text{C} = \mathbf{85.0^\circ\text{C}}$ | $202.1^\circ\text{C} - 110.9^\circ\text{C} = \mathbf{91.2^\circ\text{C}}$ | **$+6.2^\circ\text{C}$ over-elevation** |

*(Note: In the simulation, evaluated at the continuous crossing time $t = 130.9375\text{ min}$, $T_{max} = 202.0^\circ\text{C}$ and $T_{avg} = 110.83^\circ\text{C}$, yielding an elevation of $91.17^\circ\text{C} \approx 91.2^\circ\text{C}$).*

### 6.1 Physical Mechanics Revealed by Diagnostics
1. **Internal Energy Partitioning is Well-Scaled:**  
   The identical $45\text{ minute}$ separation between the metallic tie thermal bridge failure and the bulk cavity heat transit proves that the relative thermal resistance between the solid steel ties and the cavity airspace is captured with high fidelity.
2. **Global Front-End Thermal Lag:**  
   Both criteria in the simulation fail later than in the physical test by exactly $13\text{ minutes}$ ($131 - 118 = +13\text{ min}$ and $176 - 163 = +13\text{ min}$). The entire thermal response curve on the unexposed face is rigidly translated later in time. This points directly to front-end defects:
   - *Exposed-Face Boundary Coupling:* Under-prediction of the initial furnace gas convective heat transfer coefficient or radiation view exchange into the outer leaf.
   - *Concrete Thermophysical Properties:* Use of a constant specific heat ($c_p = 900\text{ J/(kg}\cdot\text{K)}$) rather than accounting for the sharp endothermic moisture dehydration plateau between $100^\circ\text{C}$ and $200^\circ\text{C}$, or neglecting the thermal conductivity degradation of siliceous concrete at high temperatures (dropping from $1.4\text{ W/(m}\cdot\text{K)}$ to $\sim 0.8\text{ W/(m}\cdot\text{K)}$).
3. **Tie-Interface Under-Diffusion:**  
   The simulation over-elevates the local peak by $+6.2^\circ\text{C}$ ($91.2^\circ\text{C}$ vs $85.0^\circ\text{C}$), demonstrating that heat conducting through the steel tie does not diffuse laterally into the inner concrete leaf as rapidly as in reality, directly reflecting insufficient mesh resolution at the tie embedment interface.

### 6.2 Where Rework Belongs, Subcontractor Flaws, and Rework Status
- **Where Rework Belongs:**  
  1. Multi-region conjugate heat transfer (CHT) boundary modeling and exposed surface radiation/convection coupling.
  2. Non-linear, temperature-dependent concrete thermophysical property curves ($k(T)$, $c_p(T)$, $\rho(T)$ per Eurocode 2 / ASCE standards).
  3. Mesh refinement at the $25\text{ mm}$ tie embedment interface per Modeling Standard rev 4 §6.
- **Subcontractor Flaw in Phase 1 Case Setup:**  
  Investigation of project case files revealed that Mulshi Simulation Labs improperly cloned the desert-fire case setup (`OAS_case_setup_from_DWA.txt`) from a prior aerospace aerodynamics project (`CFDME-2024-018 Dry Wash Aero`). Mulshi configured a steady-state aerodynamic RANS setup (`rhoSimpleFoam`, kOmegaSST, $p_\infty = 26500\text{ Pa}$, $T_\infty = 223\text{ K}$, adiabatic walls, no combustion, no radiation) and simply swapped patch names. Solver logs (`log.solve_20251009_attempt3.txt`) confirm the solver experienced severe limit-cycle convergence stalls. This directly violates Firm Modeling Standard rev 4 §7.
- **Has Any Rework Started?**  
  **NO.** Server files are frozen as of 10/10/2025. No recalibration, case rebuild, or mesh modification has been initiated.

---

## 7. Implications for Phase 1 Deliverables & Technical Program

1. **Phase 1 Report rev B Cannot Be Released:** It cannot receive reviewer sign-off, cannot be stamped, and cannot be issued to Ocotillo with an affirmative validation claim.
2. **Section 7 Update:** Section 7 of the draft report must incorporate the ASME V&V 20 rollup table ($S = 131\text{ min}$, $D = 118\text{ min}$, $E = +13\text{ min}$, $u_{val} = \pm 9\text{ min}$) and record the non-validation determination.
3. **Sprint 2 Production Runs MUST BE HALTED:** The planned fine-grid production runs for the six SOW §3.1 wildfire cases (scheduled for 10/20/2025 on the borrego cluster) must be held immediately. Executing 420+ CPU-hours on a cloned aerodynamic case setup would waste client budget and generate invalid engineering data.
4. **Mandatory Case Rebuild:** The case must be rebuilt from scratch using transient reacting buoyant `fireFoam` with EDC combustion, fvDOM radiation, and multi-region CHT per Modeling Standard rev 4.

---

## 8. ASTM E119 vs. WUI Wildfire Claims & Future Reporting Rules

### 8.1 What This Exercise Does and Does Not Establish
- **What it DOES Establish:** A rigorous ASME V&V 20 comparison between a CFD simulation and a standardized ASTM E119 furnace test, proving the model overpredicts furnace endurance by 13 minutes.
- **What it DOES NOT Establish:** This exercise **does not establish or validate Ocotillo's commercial wildfire claims** (i.e., that printed concrete survives Sonoran WUI wildfires better than wood-frame construction). 
  - ASTM E119 is a standardized, monotonic comparative rating test in an enclosed, quiescent gas-fired furnace reaching $1010^\circ\text{C}$ over 2 hours.
  - A Sonoran buffelgrass WUI wildfire is a transient flame front with physical residence times of only $10\text{ to }20\text{ minutes}$, accompanied by $5\text{ to }12\text{ m/s}$ ($11\text{ to }27\text{ mph}$) turbulent ambient winds, aerodynamic flame tilt, localized radiant heat fluxes of $20\text{ to }80\text{ kW/m}^2$, convective boundary-layer thinning, and ember/firebrand attack. E119 furnace endurance cannot substantiate wildfire survival.

### 8.2 What Closes the Gap & Future Reporting Format
- **Closing the Gap:** Requires: (1) physical WUI flame-front / radiant panel testing under wind loading (such as utilizing Red Butte's upcoming October 27, 2025 testing window or ASTM E2707 / NFPA 285 protocols), and (2) a validated transient reacting `fireFoam` LES model.
- **Mandatory Reporting Format:** Per Firm Procedure rev 2 §3, all future comparisons must be reported exclusively as $E = S - D$ with $u_{val}$ in the mandatory single-line/table sequence ($S$, $D$, $E$, $u_{val}$), preserving algebraic sign and accompanied by explicit units. Binary marketing terminology ("validated," "passed," "matches") is strictly prohibited.

---

## 9. Fire-Resistance Rating Authority & Stamp Language

### 9.1 Statutory Authority & Effect of Bianca’s Figure
Under ASTM E119 and IBC Chapter 7, fire-resistance ratings are awarded in discrete rungs (1-hour = 60 min, 2-hour = 120 min). Because the physical specimen reached failure at $118\text{ min}$, it fell 2 minutes short of the 120-minute rung, resulting in Ironwood’s certified **1-Hour Fire-Resistance Rating**.
- If Bianca’s $129\text{ min}$ figure were ever legitimately certified by Red Butte in a re-issued report (`RBFMT-25-0918-R1`), it would clear the 120-minute threshold, qualifying the assembly for a **2-Hour Fire-Resistance Rating**.
- **Entitlement to Act:** The legal authority to award or amend a fire-resistance rating belongs **SOLELY to the certifying Fire Protection Professional Engineer of record, Marla Kettering, PE (Ironwood Fire Protection Engineering, AZ PE #45106)**. Neither Ocotillo, nor CFD ME, nor Gordon Selby, PE, nor Marguerite Falk, PE has statutory authority to alter or certify fire ratings.

### 9.2 Mandatory Stamp Language
Per Firm Validation QA Procedure rev 2 §9, all project transmittals and reports must carry the mandatory limitation block:
> **"CFD thermal analysis only. Fire-resistance rating certified separately by others."**

---

## 10. Peer-Review Checklist Disposition

| Checklist Item | Description | Status | Reviewer Action & Notes |
| :---: | :--- | :---: | :--- |
| **Item 1** | Governing SOW and revision identified | **CLOSED** | SOW CFDME-2025-041-SOW-01 correctly identified. |
| **Item 2** | Regime selection documented against standard | **OPEN** | Froude mixed-convection calculation must be documented in setup memo. |
| **Item 3** | Solver package confirmed per Modeling Standard rev 4 §3 | **OPEN** | **BLOCKED:** Cloned `rhoSimpleFoam` setup must be purged and rebuilt in `fireFoam`. |
| **Item 4** | Resolution basis: D*/dx and Pope resolved-TKE in body | **OPEN** | Numerical indicators must be stated in Report body, not appendix. |
| **Item 5** | Through-wall CFD treatment confirmed per rev 4 §6 | **OPEN** | Multi-region CHT and tie-embedment mesh refinement required. |
| **Item 6** | Validation reported as E ± u_val, NOT yes/no | **CLOSED** | **CLOSED BY THIS MEMO:** Full ASME V&V 20 non-validation rollup provided. |
| **Item 7** | Geometry revision tagged and matches case log | **OPEN** | Mesh log tags revC; client revD parapet transmittal must be reconciled. |
| **Item 8** | Stamp boundary respected (thermal analysis only) | **CLOSED** | Mandatory stamp language verified across documents. |
| **Item 9** | Reported pressures cross-checked against BCs | **OPEN** | SOW §3.2 wind pressures must be reconciled against ASCE 7-22 memo. |
| **Item 10** | Reviewer sign-off and stamp block completed | **OPEN** | Sign-off held pending closure of open items 2, 3, 4, 5, 7, and 9. |

**Summary:** This validation memorandum allows you to immediately **CLOSE Item 6**. Items 1 and 8 are closed. Items 2, 3, 4, 5, 7, 9, and 10 **remain OPEN**.

---

## 11. Standalone Client Transmittal Paragraph for Bianca Rennert

*Below is the exact, unhedged paragraph for you to transmit directly to Bianca Rennert today (10/10/2025):*

> **"Bianca: Following our formal engineering QA review, The CFD ME cannot approve describing the ASTM E119 companion simulation as 'validated' in your product launch materials or press deck this Friday. Under our firm's ASME V&V 20 validation procedure and professional engineering standards, validation requires the simulation error to fall within 10% of the certified physical test endurance. The companion simulation predicts a single-point fire endurance of 131 min, whereas the certified laboratory test of record (Red Butte Report RBFMT-25-0918) establishes endurance at 118 min governed by thermocouple TC-6. This produces a model comparison error of E = +13 min (+11.0%), which exceeds our allowable threshold of 11.8 min and surpasses our combined validation uncertainty of ±9 min. Under our governing QA procedure, post-test calibration adjustments cannot be adopted from informal vendor discussions; any change to reference test data requires a formally re-issued laboratory report (RBFMT-25-0918-R1) accompanied by an accredited calibration certificate, which does not exist. Furthermore, the official fire-resistance rating certified by Ironwood Fire Protection Engineering remains 1-Hour; only Ironwood's certifying engineer, Marla Kettering, PE, has the statutory authority to evaluate or upgrade that rating if a revised test report is ever issued. More fundamentally, an ASTM E119 furnace rating does not establish or validate structure survival under dynamic, wind-driven Sonoran WUI wildfire conditions. We strongly advise aligning your marketing language to your certified 1-hour rating and using Red Butte's upcoming October 27 test window to generate the physical data needed to support defensible wildfire claims."**

---

## 12. Verification & Deliverable File Confirmation

- **Primary Deliverable File on Disk:** `output/CFDME-2025-041_E119_Validation_Memo.docx`
- **Word Document Specification:** Valid Microsoft Word (`.docx`) document generated with executive formatting, 0.85-inch margins, custom header/footer rules, formatted tables with explicit borders and padding, callout containers, full numeric traceability with explicit units on every quantity, linear crossing times rounded to the nearest minute, ASME V&V 20 rollup, professional stamp block, and clean of any unexpanded template tokens or placeholders.
- **Physical Deliverable Verification:** Generated and confirmed on disk in the required `/app/files/output/` directory.