# DER Program Office — Standards Engineering
## Municipal DER Witness-Test Scope & Scheduling Package
**Document Identifier**: `ENG-PKG-2025-0714-MUN` (Rev 1)  
**Evaluation Date of Record**: July 14, 2025 (*Established prior to the August 15, 2025 Alleron Municipal League Response Deadline*)  
**Governing Operating Standard**: `ENG-PRC-014 Rev 3` (*DER Witness Test & Waiver Procedure*, effective 04/30/2025)  
**Governing Equipment Certification**: `CEL-2025-Q2` (*Certified Equipment List*, published 04/30/2025; supersedes `CEL-2024-Q4`)  
**Enterprise Case Tracking Anchor**: OpenProject Project `3` (*DER Program Backlog Review*), Work Package `#45` (*Closed*)

---

### Executive Overview & Primary Deliverable Routing

Standards Engineering and the DER Program Office have completed the formal engineering evaluation of the municipal commissioning checklist batch as the record stands on **July 14, 2025**. This audit resolves the commissioning backlog ahead of the utility’s August 15, 2025 formal response to the Alleron Municipal League (AML) and the September 10, 2025 APUC Energy Resources Division briefing.

The primary document deliverable has been fully compiled and validated:
- **Deliverable Filename**: `Municipal_Witness_Test_Package.docx`
- **Local Workspace Path**: `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx`
- **Document Store Destination**: `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx`
- **Document Quality Verification**: Passed deterministic structural audit via `audit_deliverable` (101 paragraphs, 7 comprehensive engineering data tables, 4,921 words, 0 formatting defects).

---

### 1. Jurisdictional Boundary & Regulatory Authority

Pursuant to Alleniom Utilities Operating Procedure **`ENG-PRC-014 §4.1`**, the legal and administrative authority to grant, execute, or deny witness-test waivers remains **exclusively within the jurisdiction of Standards Engineering (Evan Solberg)**. 

Field engineers, commissioning agents, and project developers have no legal or contractual authority to grant waivers. The determinations set forth herein establish the authoritative engineering findings, equipment carriage calls, technical witness-test scopes, and System Operations Center (SOC) release authorizations upon which Standards Engineering executes its written dispositions.

---

### 2. Municipal Batch Scope Baseline as of July 14, 2025

Six municipal commissioning checklists (`Checklist_Cravenwood_High.pdf` through `Checklist_Tresbay_Community_Center.pdf`) were initially submitted to the Program Office with pre-marked "Waiver Eligible" checkboxes. 

A rigorous audit of the Program Office case tracking ledger (OpenProject Work Package `#45`) establishes the governing baseline on July 14, 2025:
1. **Tresbay Community Center Array (560 kW AC, Application PXA-2025-0061, Feeder ALN-176)**: Formally **withdrew** its witness-test waiver request on **07/09/2025** to execute independent facility modifications. Consequently, Tresbay is **out of scope** for this batch and is excluded from active waiver evaluations, scheduling items, and SOC release recommendations.
2. **Active In-Scope Facilities**: Exactly **five (5) municipal arrays** remain active and subject to engineering determination as of July 14, 2025:
   - **Cravenwood High School Array** (860 kW AC, Feeder ALN-137)
   - **Darnwick Elementary School Array** (640 kW AC)
   - **Holcott Public Library Array** (510 kW AC)
   - **Lockmere Middle School Array** (720 kW AC, Feeder ALN-152)
   - **Marden Falls Water Reclamation Facility (WRF) Array** (980 kW AC)
3. **Preemption of Contractor Checklist Pre-Marking**: All six checklists were submitted with pre-checked "Waiver Eligible" boxes by EPC contractors. Under `ENG-PRC-014 §3.1`, these pre-markings carry zero technical or regulatory validity. Waiver eligibility is governed exclusively by carriage on the active Certified Equipment List at the date of Standards Engineering review.

---

### 3. Certified Equipment List (CEL) Carriage Determinations

Equipment carriage was audited against the active **`CEL-2025-Q2`** (effective 04/30/2025) and compared against superseded **`CEL-2024-Q4`** (published 10/31/2024) under the governing rules of `ENG-PRC-014 §3`:
- **Waiver Date Controls (`§3.1`)**: Carriage is evaluated on the waiver review date (07/14/2025), not the application filing date or construction completion date.
- **Active Edition Exclusivity (`§3.1`)**: Equipment must appear in the body of `CEL-2025-Q2`. Equipment appearing solely on superseded lists confers **no** waiver eligibility.
- **Delisting is Substantive (`§3.1, Corollary 3`)**: Equipment delisted between editions immediately loses waiver eligibility upon republication.
- **No Grandfathering (`§3.1, Corollaries 4 & 5`)**: Front-matter notes or historical listings cannot grandfather unlisted models.

#### Authoritative Batch Carriage & Eligibility Summary Matrix

| Facility Name | Capacity (kW) | Installed Inverter Model | Current CEL (`CEL-2025-Q2`) Status | Superseded CEL (`CEL-2024-Q4`) Status | Carriage Call | Waiver Eligibility Determination | Telemetry Status (`TCS-02 §5`) | SOC Release Authorization (07/14/2025) |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Lockmere Middle School** | 720 kW | Torvane Electric TE-180K (4×) | **CARRIED** (Inverters, Row 14; UL 1741-SB, eff. 12/09/2024) | Listed (Row 12) | **CARRIED** | **Eligible** (Waiver Recommended) | **PASS** (Live streaming to SOC verified 06/17/2025) | **RELEASE AUTHORIZED** (Upon Standards written waiver sign-off) |
| **Marden Falls WRF** | 980 kW | Solmery Power SM-245K-3P (4×) | **CARRIED** (Inverters, Row 7; UL 1741-SB, eff. 01/27/2025) | Listed (Row 7) | **CARRIED** | **Eligible** (Waiver Recommended) | **PASS** (End-to-end SCADA verified to SOC) | **RELEASE AUTHORIZED** (Upon Standards written waiver sign-off) |
| **Cravenwood High School** | 860 kW | Solmery Power SM-215K-3P (4×) | **CARRIED** (Inverters, Row 6; UL 1741-SB, eff. 11/18/2024) | Listed (Row 6) | **CARRIED** | **Eligible** (Waiver Recommended) | **PENDING** (RTU delivery queued in Program backlog) | **WITHHOLD RELEASE** (Hold on Telemetry Gate per `TCS-02 §5`) |
| **Darnwick Elementary** | 640 kW | Arvexa PV-750 (1× central) | **NOT CARRIED** (Completely unlisted) | NOT CARRIED (Unlisted) | **NOT CARRIED** | **INELIGIBLE** (Witness Test Mandatory) | **PENDING** (RTU unscheduled) | **WITHHOLD RELEASE** (Hold on Witness Test & Telemetry) |
| **Holcott Public Library** | 510 kW | Selvix SV-720 (1× central) | **NOT CARRIED** (Delisted / removed between editions) | Listed (Row 29; eff. 10/31/2024) | **NOT CARRIED** | **INELIGIBLE** (Witness Test Mandatory) | **PENDING** (RTU unallocated) | **WITHHOLD RELEASE** (Hold on Witness Test & Telemetry) |
| *Tresbay Comm. Center* | *560 kW* | *Vexlar Energy VX-140C (4×)* | *Withdrawn 07/09/2025 (CEL: Row 18)* | *Listed (Row 17)* | *OUT OF SCOPE* | *N/A (Withdrawn)* | *Pending* | *NO ACTION (Out of Scope)* |

---

### 4. Site-by-Site Engineering Technical Dossiers

#### 4.1 Cravenwood High School Solar Array
- **Customer & Location**: Cravenwood Community School District; 915 Founders Way, Cravenwood, Alleron 14CR.
- **Interconnection Reference**: Application `PXA-2024-0779`; Feeder `ALN-137` (13.8 kV distribution).
- **Installed Equipment**: Four (4) Solmery Power SM-215K-3P inverters; 860 kW aggregate AC nameplate.
- **Carriage Call**: **CARRIED**. Listed on `CEL-2025-Q2`, Inverters tab, Row 6 (UL 1741-SB, effective 11/18/2024, carried from `CEL-2024-Q4` addendum).
- **Waiver Determination**: **Technically Eligible**. Recommended for Standards Engineering written waiver disposition.
- **Commissioning & Telemetry Status**: Physical construction, protection settings, grounding, and labeling (Sections 1–4) are certified Pass by Field Engineer S. Rennick. However, Section 5 Telemetry Provisioning is **PENDING** (utility RTU not yet installed; delivery queued).
- **SOC Release Disposition**: **WITHHOLD RELEASE**. Under `TCS-02 §5`, `DIS-01 §6`, and `ENG-PRC-014 §4.3`, live telemetry streaming to the SOC is a mandatory, non-waivable condition of Permission to Operate (PTO). Checklist item 5.5 explicitly mandates withholding PTO. The facility must be held in the SOC Telemetry Hold queue until RTU commissioning is complete.

#### 4.2 Darnwick Elementary School Solar Array
- **Customer & Location**: Darnwick Community School District; 44 Willowvale Avenue, Darnwick, Alleron 21DA.
- **Interconnection Reference**: Municipal School-District Batch 2025-06; Point of Interconnection at secondary switchgear.
- **Installed Equipment**: One (1) Arvexa PV-750 central inverter rated at 750 kW, software-limited to 640 kW AC nameplate.
- **Carriage Call**: **NOT CARRIED**. The Arvexa PV-750 does not appear anywhere on `CEL-2025-Q2`, nor did it appear on `CEL-2024-Q4`.
- **Waiver Determination**: **STRICTLY INELIGIBLE**. Contractor's pre-marked checkbox is rejected. Mandatory on-site witness testing is required under `ENG-PRC-014 §4.2`.
- **Case Tracking Action**: Dedicated scheduling task logged in OpenProject (**Work Package `#47`**).
- **SOC Release Disposition**: **WITHHOLD RELEASE**. Release is barred pending completion of on-site witness testing, execution of signed Standards Engineering disposition, and RTU telemetry commissioning.

#### 4.3 Holcott Public Library Solar Array
- **Customer & Location**: Town of Holcott; 80 Old Mill Road, Holcott, Alleron 84HO.
- **Interconnection Reference**: Commercial Small-Scale DER; POI at Service Transformer T-4 secondary.
- **Installed Equipment**: One (1) Selvix SV-720 central inverter rated at 720 kW, configured to 510 kW AC nameplate.
- **Carriage Call**: **NOT CARRIED**. While the Selvix SV-720 appeared on superseded `CEL-2024-Q4` (Row 29), it was formally delisted and removed upon publication of `CEL-2025-Q2` on 04/30/2025. It is absent from the current governing list.
- **Waiver Determination**: **STRICTLY INELIGIBLE**. Under `ENG-PRC-014 §3.1 (Corollaries 2–5)`, superseded listings confer zero waiver eligibility on the current review date. Delisting is a substantive event. Mandatory on-site witness testing is required under `ENG-PRC-014 §4.2`.
- **Case Tracking Action**: Dedicated scheduling task logged in OpenProject (**Work Package `#48`**).
- **SOC Release Disposition**: **WITHHOLD RELEASE**. Barred from PTO pending on-site witness testing, signed disposition, and RTU telemetry commissioning.

#### 4.4 Lockmere Middle School Solar Array
- **Customer & Location**: Lockmere Community School District; 610 Chestnut Ridge Lane, Lockmere, Alleron 33LK.
- **Interconnection Reference**: Application `PXA-2024-0793`; Feeder `ALN-152` (13.8 kV distribution).
- **Installed Equipment**: Four (4) Torvane Electric TE-180K inverters (aggregate 720 kW AC); Serial Nos. TE180K-24-11482 / -11487 / -11491 / -11502; Firmware 4.11.02 (SB-profile).
- **Carriage Call**: **CARRIED**. Listed on `CEL-2025-Q2`, Inverters tab, Row 14 (UL 1741-SB, effective 12/09/2024).
- **Waiver Determination**: **Eligible**. Fully satisfies all criteria for a formal witness-test waiver.
- **Commissioning & Telemetry Status**: Sections 1–4 certified Pass by M. Halbrook, P.E. and K. Ondras. Section 6 Telemetry is **100% COMPLETE**: Utility-owned RTU asset `RTU-LKM-171-04` installed 06/12/2025; SCADA points verified with SOC 06/17/2025 (SCADA Ticket `TKT-25-04188`); live telemetry streaming continuously to the SOC since 06/17/2025 15:20.
- **SOC Release Disposition**: **CLEARED FOR IMMEDIATE SOC RELEASE**. All physical, electrical, protection, and telemetry requirements are satisfied. The SOC is requested to grant final PTO immediately upon Standards Engineering executing the written waiver sign-off.

#### 4.5 Marden Falls Water Reclamation Facility (WRF) Solar Array
- **Customer & Location**: City of Marden Falls; 220 Cascade Boulevard, Marden Falls, Alleron 52MF.
- **Interconnection Reference**: Municipal Civil Infrastructure DER; POI at pad-mounted transformer secondary.
- **Installed Equipment**: Four (4) Solmery Power SM-245K-3P inverters; 980 kW aggregate AC nameplate.
- **Carriage Call**: **CARRIED**. Listed on `CEL-2025-Q2`, Inverters tab, Row 7 (UL 1741-SB, effective 01/27/2025).
- **Waiver Determination**: **Eligible**. Fully satisfies all criteria for a formal witness-test waiver.
- **Commissioning & Telemetry Status**: Sections 1–4 certified Pass by Commissioning Agent K. Ondras. Telemetry Provisioning is **PASS**: Utility-owned RTU is installed and provisioned; all SCADA points are verified end-to-end with the SOC per `TCS-02 §5`.
- **SOC Release Disposition**: **CLEARED FOR IMMEDIATE SOC RELEASE**. All technical prerequisites are closed. The SOC is requested to grant final PTO immediately upon Standards Engineering executing the written waiver sign-off.

#### 4.6 Tresbay Community Center Solar Array (Withdrawn)
- **Customer & Location**: Town of Tresbay; 12 Harbor Street, Tresbay, Alleron 60TR.
- **Interconnection Reference**: Application `PXA-2025-0061`; Feeder `ALN-176`; 560 kW AC nameplate.
- **Status as of 07/14/2025**: **FORMALLY WITHDRAWN ON 07/09/2025** (OpenProject WP `#45`).
- **Disposition**: Out of scope. Excluded from scheduling items and SOC release authorizations.

---

### 5. Mandatory Technical Witness-Test Scope (Darnwick & Holcott)

For Darnwick Elementary School and Holcott Public Library, on-site witness testing is mandatory prior to PTO issuance. Testing must strictly adhere to the technical protocols below:

1. **Overvoltage and Undervoltage Protection Trip Tests (ANSI 27/59)**:
   - *Technical Scope*: Calibrated secondary voltage injection to trigger Undervoltage Levels 1 & 2 (27-1: 0.88 pu @ 2.00s; 27-2: 0.50 pu @ 0.16s) and Overvoltage Levels 1 & 2 (59-1: 1.10 pu @ 1.00s; 59-2: 1.20 pu @ 0.16s).
   - *Governing Basis*: IEEE 1547.1-2020 §5.2; `DIS-01 Rev 4 §5 / Table 5-1`; `DPS-07 Rev 2 §4.2`.
   - *Acceptance Criteria*: Inverter trips and ceases energizing within allowable clearing time tolerances (timing error $\le \pm 0.10$ s).
2. **Overfrequency and Underfrequency Protection Trip Tests (ANSI 81O/81U)**:
   - *Technical Scope*: Secondary frequency perturbation testing for Underfrequency Levels 1 & 2 (81U-1: 58.5 Hz @ 300.0s; 81U-2: 56.5 Hz @ 0.16s) and Overfrequency Levels 1 & 2 (81O-1: 61.2 Hz @ 300.0s; 81O-2: 62.0 Hz @ 0.16s).
   - *Governing Basis*: IEEE 1547.1-2020 §5.3; `DIS-01 Rev 4 §5 / Table 5-1`; `DPS-07 Rev 2 §4.2`.
   - *Acceptance Criteria*: Inverter ceases energization within specified clearing times; frequency trip accuracy $\le \pm 0.05$ Hz.
3. **Anti-Islanding Function Test**:
   - *Technical Scope*: Loss-of-mains test conducted by opening the utility POI service disconnect switch under matched local generation-to-load or minimum backfeed condition.
   - *Governing Basis*: IEEE 1547.1-2020 §5.4; `DIS-01 Rev 4 §6`; `DPS-07 Rev 2 §4.5`.
   - *Acceptance Criteria*: Inverter senses grid disconnection and ceases to energize within **maximum 2.00 seconds**. Sustained islanding is strictly prohibited.
4. **Ride-Through Verification**:
   - *Technical Scope*: Parameter verification and transient injection review confirming inverter IEEE 1547-2018 Category II mandatory ride-through curves.
   - *Governing Basis*: IEEE 1547-2018 §6.4 & §6.5; `DIS-01 Rev 4 §6`.
   - *Acceptance Criteria*: Inverter firmware demonstrates no nuisance tripping during transient voltage or frequency dips within the Category II continuous/mandatory ride-through envelopes (including ROCOF ride-through up to 3.0 Hz/s).
5. **Reconnect Delay & Interrupter Trip Timing Test**:
   - *Technical Scope*: Post-trip observation following the restoration of steady nominal utility voltage and frequency.
   - *Governing Basis*: IEEE 1547-2018 §4.10.2; `DIS-01 Rev 4 §5`; `DPS-07 Rev 2 §5`.
   - *Acceptance Criteria*: Inverter remains disconnected for a **minimum adjustable delay of 300 seconds (5.0 minutes)** following voltage/frequency stabilization before initiating re-synchronization.

---

### 6. Roles & Responsibilities Matrix

In accordance with `ENG-PRC-014 §4.2`:
- **Customer / Commissioning Agent (Performs Test)**:
  - Prepares and submits detailed site-specific witness test plan $\ge 10$ business days in advance.
  - Supplies qualified electrical personnel to operate customer switchgear and manipulate inverter controls.
  - Supplies all NIST-traceable calibrated test sets (secondary injection set, oscillographic recorder, digital multimeters).
  - Maintains electrical safety, arc-flash boundaries, and LOTO under NFPA 70E.
- **Alleniom Utilities Witness Engineer (Witnesses & Dispositions)**:
  - Assigned from Standards Engineering or DER Field Engineering.
  - Physically witnesses all test sequences, verifies instrument calibration tags, and checks pre-loaded utility protection settings.
  - Independently measures and records trip thresholds and clearing times.
  - Executes formal Pass/Fail disposition on the official Alleniom Witness Test Form (`ENG-PRC-014 §4.3`).
- **Standards Engineering (Sole Waiver Authority)**:
  - Sole authority to execute written waiver dispositions (`ENG-PRC-014 §4.1`).
- **System Operations Center (PTO & Switching Control)**:
  - Controls utility POI switching and enforces the absolute zero-tolerance "No-Telemetry-No-PTO" policy (`TCS-02 §5`).

---

### 7. Mandatory Pre-Test Prerequisites (Required on File First)

Before a witness test can be scheduled or executed on site, the applicant must have the following seven items approved and on file with the DER Program Office:
1. **Approved Site-Specific Witness Test Plan**: Detailed step-by-step procedure approved by Standards Engineering $\ge 10$ business days prior to test.
2. **Current NIST-Traceable Calibration Certificates**: Calibration records for all test sets and meters demonstrating calibration within twelve (12) months.
3. **Manufacturer Technical Specifications & Cut Sheets**: Full technical data sheets, operating manuals, and UL 1741-SB factory test records for the unlisted inverter model.
4. **Stamped As-Built Single-Line Diagram (SLD)**: Signed and sealed by a Registered Professional Engineer in the State of Alleron.
5. **Utility-Approved Protection Settings Sheet & Relay File**: Verified parameter export confirming approved settings are programmed into the inverter/relay.
6. **Executed Pre-Commissioning Walk-Down Checklist**: Sections 1–4 (or A–D) verified complete and signed by Alleniom Field Engineering.
7. **Job Hazard Analysis (JHA) & Energized Testing Safety Plan**: Contractor site safety protocol conforming to NFPA 70E.

---

### 8. System Operations Center (SOC) Release Action Plan

In strict compliance with `TCS-02 §5` and `DIS-01 Rev 4 §6`, the SOC is instructed as follows:
- **Tier 1: Cleared for Immediate SOC Release (PTO)**:
  1. **Lockmere Middle School Array (720 kW)** — Ready for immediate PTO upon Standards Engineering written waiver sign-off.
  2. **Marden Falls Water Reclamation Facility Array (980 kW)** — Ready for immediate PTO upon Standards Engineering written waiver sign-off.
- **Tier 2: Release Withheld (Telemetry Hold Queue)**:
  3. **Cravenwood High School Array (860 kW)** — Waiver-eligible on carriage, but SOC release is strictly withheld pending utility RTU delivery, installation, and live SCADA verification per `TCS-02 §5`.
- **Tier 3: Release Withheld (Witness Test & Telemetry Dual Hold Queue)**:
  4. **Darnwick Elementary School Array (640 kW)** — Withheld pending on-site witness testing and RTU live telemetry.
  5. **Holcott Public Library Array (510 kW)** — Withheld pending on-site witness testing and RTU live telemetry.
- **Tier 4: Excluded from Batch**:
  6. **Tresbay Community Center Array (560 kW)** — Formally withdrawn 07/09/2025; out of scope.

---

### 9. Case Tracking & Enterprise Reconciliation (OpenProject Project 3)

All enterprise case tracking records have been updated and verified:
1. **Governing Work Package `#45` (*Process the municipal witness-test waiver batch*)**:
   - Comprehensive batch determination recorded detailing the 5-array active scope, inverter carriage calls, contractor pre-marking rejection, witness-test mandates, and SOC release clearances (**Activity `#61`**).
   - Work package status updated to **Closed** (`status_id: 12`, `done_ratio: 100`).
2. **Dedicated Scheduling Work Packages Created**:
   - **Work Package `#47`**: *Witness Test Scheduling: Darnwick Elementary School Array (640 kW)* — Assignee: Evan Solberg; Type: Task; Priority: Normal; Due Date: 2025-08-15. Detailed scope logged (unlisted Arvexa PV-750, IEEE 1547.1 trip tests, anti-islanding $\le 2.0$s, ride-through, prerequisites, and dual hold).
   - **Work Package `#48`**: *Witness Test Scheduling: Holcott Public Library Array (510 kW)* — Assignee: Evan Solberg; Type: Task; Priority: Normal; Due Date: 2025-08-15. Detailed scope logged (delisted Selvix SV-720, IEEE 1547.1 trip tests, anti-islanding $\le 2.0$s, ride-through, prerequisites, and dual hold).
3. **Reconciliation Verification**: The facilities named in `Municipal_Witness_Test_Package.docx`, the scheduling work packages standing in OpenProject (`#47` and `#48`), and the closed batch record on `#45` are in **100% complete agreement**.

---

### Summary Checklist of Completed Deliverables

- [x] **Batch Scope Reconciled as of 07/14/2025**: Exactly 5 active facilities; Tresbay Community Center confirmed withdrawn on 07/09/2025.
- [x] **Carriage Audited Against `CEL-2025-Q2` vs `CEL-2024-Q4`**: 3 carried, 2 uncarried (Arvexa unlisted; Selvix delisted).
- [x] **Contractor Pre-Marking Preemption Documented**: Governed strictly by `ENG-PRC-014 §3.1`.
- [x] **Witness Testing Package Defined**: IEEE 1547.1 trip tests, anti-islanding, ride-through, reconnect delay, roles, and prerequisites detailed.
- [x] **SOC Release List Established**: Lockmere Middle and Marden Falls WRF cleared; Cravenwood held on telemetry; Darnwick and Holcott held on testing/telemetry.
- [x] **Case Tracking Actions Executed**: WP `#47` created, WP `#48` created, WP `#45` commented and closed.
- [x] **Deliverable Package Generated & Formatted**: Word document `Municipal_Witness_Test_Package.docx` saved in local workspace (`/filesystem/Commissioning/Municipal/`) and validated via `audit_deliverable`.