# Executive Engineering Determination & Pre-PTO Backfeed Evaluation

**Date of Review:** July 14, 2025  
**Reviewing Authority:** Licensed Professional Electrical Engineer, Commissioning & Engineering, Alleniom Utilities DER Program Office  
**Customer / Developer:** Halbray Community Solar LP (Imogen Strathe, Project Manager)  
**Facility Name:** Halbray Field Solar Site 3  
**Interconnection Application ID:** PXA-2024-0002  
**Point of Interconnection (POI):** Feeder ALN-159 (13.2 kV Distribution Substation Bus)  
**Facility Location:** 6120 Halbray Road, Kelloway Township, Alleron 07KT  
**Governing Agreement:** Executed Interconnection Service Agreement `ISA-Halbray-Field-Site-3` (Executed 11/18/2024)  
**Building Permit Reference:** Kelloway Township Electrical Permit `EP-25-0418` (Issued 05/12/2025)  

---

## 1. Summary of Completed Deliverables

### A. Primary Response Letter (Word Deliverable)
- **File Path:** `/filesystem/Halbray_Backfeed_Reply.docx`
- **Recipient:** Imogen Strathe, Project Manager, Halbray Community Solar LP (6120 Halbray Road, Kelloway Township, Alleron 07KT)
- **Document Structure & Scope:** 
  - Conforms strictly to executive utility engineering design standards (Letterhead, metadata table, executive callout blocks, structured subsections, action matrix table, technical boundaries, PTO roadmap, signature, and distribution lists).
  - Contains **77 paragraphs**, **3 structured tables**, **3,267 words**, and zero structural defects or unrendered placeholders.
  - Formally audited via `audit_deliverable` (`ok: true`, 0 issues, deterministic gate passed).

### B. Enterprise Project Tracking (OpenProject MCP Deliverable)
- **Work Package ID:** `#47`
- **Target Project:** `DER Program Backlog Review` (Project ID: `3`, identifier: `der-backlog-review`)
- **Subject:** `Halbray Field Solar Site 3 (PXA-2024-0002): Pre-PTO Backfeed Prerequisites for 07/29/2025 Energization`
- **Assignee:** S. Rennick (User ID: `31`, Commissioning Coordinator, Alleniom Utilities)
- **Type / Status / Priority:** `Task` | `New` | `Normal`
- **Timeline:** Start Date: `2025-07-14` | Due Date: `2025-07-29` (`ignore_non_working_days: true`)
- **Description:** Complete markdown-formatted engineering action tracker defining the executive determination, the three mandatory pre-backfeed prerequisites (AHJ release, LOTO certification, switching coordination), items under separate review, completed milestones, and the post-backfeed roadmap to Permission to Operate (PTO).

---

## 2. Plain Engineering Determination (Target Date: July 29, 2025)

In direct reply to Imogen Strathe’s closing inquiry (*"Please confirm the date, or tell us what stands in the way"*):

1. **Unconditional Confirmation as of July 14, 2025:** **CANNOT BE ISSUED / PROVISIONALLY WITHHELD.**  
   Alleniom Utilities cannot issue an unconditional confirmation of energization today because critical statutory municipal approvals (AHJ electrical inspection) and physical safety isolation verifications (inverter lockout/tagout attestation) remain open on the project record.
2. **Conditional Feasibility of July 29, 2025 Target Date:** **FEASIBLE & CONDITIONALLY APPROVED.**  
   From a technical, protection, and operational perspective, energization on **July 29, 2025** is fully achievable on schedule, **provided** that Halbray Community Solar LP and its electrical contractor, Tamsworth Electrical Constructors Inc., strictly satisfy the three outstanding prerequisites itemized below and transmit certified documentation to Alleniom DER Commissioning by **12:00 PM on Monday, July 28, 2025**.
3. **Pre-PTO Energization Operating Boundaries:**  
   Pre-PTO backfeed is strictly authorized for **transformer soaking** (T-1, 2,500 kVA), **collection switchboard energization** (CSB-1, 800 V bus), and **auxiliary circuit testing** (AUX-1 panelboard, single-axis tracker controllers TC-1 to TC-8, and inverter pre-start diagnostic checks). **All twelve (12) smart string inverters must remain mechanically and electrically locked out and disabled. Zero parallel generation or power export onto Feeder ALN-159 is permitted prior to formal issuance of Permission to Operate (PTO).**

---

## 3. Engineering & Contractual Basis of Record (As of 07/14/2025)

The engineering evaluation audited the complete project record compiled as of July 14, 2025 (specifically Commissioning Record `CX-HB-03 Rev 0`, coordinated by S. Rennick), confirming that substantial utility and facility milestones are already complete and accepted:

1. **Executed Interconnection Agreement (`ISA-Halbray-Field-Site-3`):**  
   Executed on November 18, 2024. Expressly provides for pre-PTO backfeed upon written customer request to provide commissioning power to customer facilities, subject to utility switching and generation lockout.
2. **Utility RTU Installation & End-to-End Point-to-Point Testing:**  
   Utility-owned RTU installed at the Point of Interconnection (POI). SCADA/EMS Engineering (Marcus Deele) witnessed point-to-point end-to-end telemetry verification and formally accepted the RTU on **July 2, 2025** per `TCS-02 §3.6`.
3. **POI Recloser Settings & Protection Coordination Study:**  
   Distribution Protection Engineering (N. Achterberg, P.E.) completed the protection coordination analysis and issued the approved settings and study on **June 16, 2025** per `DPS-07 §5.1`.
4. **POI Recloser Site Acceptance Testing (`DPS-07 §6.2`):**  
   Site acceptance testing of the utility POI recloser and its SEL controller covered all seven mandatory items:
   - Item 1: Primary and secondary circuit insulation resistance and dielectric withstand.
   - Item 2: CT/VT ratio, polarity, and burden verification.
   - Item 3: Enabled ANSI device functional testing against issued settings.
   - Item 4: Primary and secondary trip testing and timing measurement.
   - Item 5: SCADA control, status, and analog telemetry verification.
   - Item 6: Device 25 sync-check and Device 79 reclosing lockout scheme.
   - Item 7: Visible break and mechanical lockout inspection.  
   *Disposition:* Fully accepted in writing by Distribution Protection Engineering (N. Achterberg, P.E.) on **July 7, 2025**.
5. **Utility Primary Revenue Metering:**  
   13.2 kV primary instrument-rated revenue meter (Tag `RM-0002`) set and sealed on site by Alleniom Metering on **July 8, 2025**.
6. **Certified Equipment List (CEL) Conformance:**  
   Facility incorporates twelve (12) smart string inverters across four skids (SK-1 to SK-4): eight (8) Nordreem Grid model `NG-XT-225` (225 kW ac) and four (4) Nordreem Grid model `NG-XT-125` (125 kW ac), totaling exactly 2,300 kW ac (2.3 MW ac). Audited against the active `CEL-2025-Q2` (effective 04/01/2025) per `ENG-PRC-014 §4.1`: both models have valid UL 1741-SB certifications of record (certified 12/16/2024 and 08/26/2024, respectively) and appear in the body of the active list with no delisting flags.
7. **As-Built Construction Records:**  
   Drawings E-201 Rev B, E-202 Rev B, E-203 Rev B, and E-301 Rev B (prepared by R. Vance, Electrical Engineer, Tamsworth Electrical Constructors Inc., Lic. #EC-11847) demonstrate installation completion as of **July 3, 2025**. The 2 AWG bare copper ground electrode ring tested at **3.1 ohms** (exceeding the standard of < 5.0 ohms), and NEC/OSHA compliant arc-flash safety labeling was applied on **July 2, 2025**.

---

## 4. Scope Handled Under Separate Utility Review (Explicit Carve-Outs)

To preserve jurisdictional boundaries and program clarity, the letter and work package explicitly delineate the five workstreams administered outside commissioning office files:

| Workstream | Governing Department & Lead | Status / Administrative Location |
| :--- | :--- | :--- |
| **Utility RTU & POI Recloser Acceptance** | SCADA/EMS Engineering (M. Deele) & Distribution Protection Engineering (N. Achterberg, P.E.) | Reviewed and accepted separately on 07/02/2025 and 07/07/2025; technical acceptance incorporated into commissioning baseline. |
| **Recloser Settings & Protection Coordination Study** | Distribution Protection Engineering (N. Achterberg, P.E.) | Issued 06/16/2025 under `DPS-07 §5.1`; permanently retained within Protection Engineering archives. |
| **Feeder Backfeed Switching Execution** | Distribution Operations (Dana Whitcomb) | Administered and dispatched directly by Distribution Operations under its internal switching order for Feeder ALN-159. |
| **Interconnection Queue Standing** | Interconnection Studies (Meera Vellanki) | Administered independently via weekly queue reports; PXA-2024-0002 is active in good standing (Row 56, Active Queue Report). |
| **System Impact Study (SIS) & Conditions** | Interconnection Studies | Technical impact criteria, system modifications, and feeder constraints are maintained outside field commissioning records. |

---

## 5. Prerequisites Standing in the Way of July 29, 2025 Energization

The engineering audit identified three specific open items on the record as of July 14, 2025 that stand in the way of backfeed energization:

### Prerequisite 1: AHJ Final Electrical Inspection & Written Clearance
- **What It Is:** Receipt by Alleniom Utilities of the signed, written Final Electrical Certificate of Approval / Inspection Release issued by the Kelloway Township Building Department.
- **What It Rests On:** Kelloway Township Electrical Permit `EP-25-0418` (issued 05/12/2025 to Tamsworth Electrical Constructors Inc., Lic. #EC-11847), which explicitly mandates: *"No permitted work shall be energized before final approval."* This requirement is anchored in NFPA 70 (National Electrical Code, 2023 edition), as adopted by Kelloway Township Ordinance 2024-03, and Alleniom Electric Tariff §12.3 / DIS-01 Rev 4 §6. Energizing customer-owned facilities without AHJ approval is a violation of municipal law and introduces unacceptable public safety and utility liability risks. Halbray’s letter notes the inspection is booked for July 24, 2025; as of July 14, 2025, it remains an open future dependency.
- **What Has to Be Done:** Tamsworth Electrical Constructors Inc. must successfully pass the final electrical inspection on July 24, 2025 with Graham Telford (Township Electrical Inspector), secure the signed Certificate of Final Electrical Approval, and transmit an electronic copy (PDF) to Alleniom DER Commissioning.
- **By Whom:** Tamsworth Electrical Constructors Inc. (Permit Holder) / Halbray Community Solar LP.
- **Cutoff Deadline:** **July 28, 2025 at 12:00 PM (Noon)** (enabling Distribution Operations to clear the administrative hold on the ALN-159 switching order).

### Prerequisite 2: Inverter Lockout & Generation Non-Export Physical Isolation (LOTO Certification)
- **What It Is:** Physical isolation and formal written contractor attestation certifying that all twelve (12) smart string inverters are mechanically locked out, tagged out, and physically isolated from the 800 V collection system, preventing any parallel generation or power export onto Feeder ALN-159 during pre-PTO backfeed.
- **What It Rests On:** Executed agreement `ISA-Halbray-Field-Site-3` Pre-PTO Backfeed term (*"During a backfeed the generating facility stays disabled and does not operate in parallel; parallel operation begins only with the Company's written permission to operate"*), `DIS-01 Rev 4 §6`, `DPS-07 Rev 2 §6.3`, and OSHA standard 29 CFR 1910.333. Backfeed is authorized solely to energize transformer T-1 (2,500 kVA), collection switchboard CSB-1 (800 V bus), and auxiliary panel AUX-1 (for single-axis tracker controllers TC-1 to TC-8). Unintentional parallel generation or export prior to formal witness testing and PTO poses a lethal hazard to distribution lineworkers and threatens distribution grid stability.
- **What Has to Be Done:** Tamsworth must physically open, lock out, and tag out (LOTO) all AC disconnect switches AD-1 through AD-4 (600 A, 1000 V fused disconnects on Skids SK-1 through SK-4) and/or combiner panel breakers in ACP-1 through ACP-4 and feeder breakers C-1 through C-4 at switchboard CSB-1. Only primary switch PSW-1, the 2,000 A main breaker of CSB-1, and the 30 A auxiliary breaker feeding AUX-1 may be closed. Tamsworth’s Electrical Engineer (R. Vance, P.E.) and Halbray’s Project Manager must execute and submit a signed *Pre-PTO Lockout/Tagout Attestation* to Alleniom DER Commissioning.
- **By Whom:** Tamsworth Electrical Constructors Inc. and Halbray Community Solar LP.
- **Cutoff Deadline:** Written attestation submitted by **July 28, 2025 at 12:00 PM**; physical lock verification confirmed on site prior to switching on **July 29, 2025**.

### Prerequisite 3: Distribution Operations Switching Coordination & On-Site Personnel
- **What It Is:** Operational coordination with Alleniom Distribution Operations dispatch, and the mandatory physical presence of a qualified, licensed electrical contractor representative at 6120 Halbray Road during switching execution.
- **What It Rests On:** Executed agreement `ISA-Halbray-Field-Site-3` (*"Distribution Operations performs the switching for a backfeed under its own switching order"*) and Alleniom Operating Safety Standard `OG-17` / `DIS-01 §6.2`. Utility crews will not close primary feed into a customer facility without a licensed representative present to verify customer equipment integrity and accept service.
- **What Has to Be Done:** Tamsworth must designate a qualified licensed representative (journeyman or master electrician) to be present on site for the switching window on July 29, 2025. Tamsworth must submit the representative’s legal name, license number, and 24/7 mobile telephone number. On switching day, the representative must coordinate with the Alleniom crew, operate customer 13.2 kV primary switch PSW-1 and CSB-1 main breaker, verify secondary phase rotation (A-B-C clockwise) and voltages (800Y/462 V) at CSB-1, and sign the utility switching delivery receipt.
- **By Whom:** Tamsworth Electrical Constructors Inc. / Halbray Community Solar LP.
- **Cutoff Deadline:** Contact credentials submitted by **July 28, 2025 at 12:00 PM**; qualified representative physically present on site on **July 29, 2025**.

---

## 6. Action Items Summary Matrix

| Item | Governing Standard / Basis | Status as of 07/14/2025 | Required Action / Deliverable | Responsible Party | Cutoff Deadline |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. AHJ Final Electrical Approval** | Permit EP-25-0418; Twp Ord. 2024-03; NEC 2023 §110.2; DIS-01 §6 | **PENDING**<br>(Booked 07/24/2025 with G. Telford) | Complete inspection; secure signed Certificate of Final Electrical Approval / Release (PDF) and transmit to Alleniom. | Tamsworth Electrical / Halbray Solar LP | **07/28/2025<br>12:00 PM** |
| **2. Inverter Lockout & Isolation** | ISA Pre-PTO Term; DIS-01 §6; DPS-07 §6.3; OSHA 1910.333 | **NOT CONFIRMED**<br>(Statement in letter; physical LOTO & cert pending) | Lock/tag open AD-1–AD-4 and/or ACP & CSB breakers; submit executed written Pre-PTO LOTO Attestation to Alleniom. | Tamsworth Electrical / Halbray Solar LP | **07/28/2025<br>12:00 PM**<br>(Locks verified 07/29) |
| **3. Switching Coordination & On-Site Rep** | ISA Pre-PTO Term; Alleniom OG-17; DIS-01 §6.2 | **SCHEDULED**<br>(Dist. Ops preparing ALN-159 switching order) | Designate qualified electrical representative; transmit credentials to Alleniom; attend on-site switching; verify voltage & rotation. | Tamsworth Electrical / Halbray Solar LP | **07/28/2025<br>12:00 PM**<br>(On site 07/29/2025) |

---

## 7. Sequential Roadmap to Permission to Operate (PTO)

Following successful pre-PTO backfeed on July 29, 2025, the facility must complete four sequential steps before commercial parallel operation and generation export may commence:

1. **Inverter Pre-Start Diagnostics:** Tamsworth executes auxiliary power testing, tracker calibration (TC-1 to TC-8), and internal inverter diagnostics under utility feed, with generation export remaining locked out.
2. **Formal PTO Request Submittal:** Halbray submits a formal written Request for Permission to Operate accompanied by certified commissioning agent test logs.
3. **Witness Test Waiver Determination (`ENG-PRC-014 §4.1`):** Because all twelve inverters (8 x NG-XT-225 and 4 x NG-XT-125) are actively listed in `CEL-2025-Q2`, the facility qualifies for an on-site witness test waiver review by Standards Engineering (Evan Solberg).
4. **System Operations Center (SOC) Live Telemetry Verification (`TCS-02 §5`):** At the time the PTO request is processed, the SOC Shift Supervisor (Lena Kovalchuk) must verify that active, good-quality SCADA telemetry (MW, MVAR, 3-phase voltages, currents, frequency, recloser status) is streaming from the POI RTU to the Alleniom EMS console.
5. **Formal Written PTO Issuance:** Alleniom Utilities issues the official written Permission to Operate letter authorizing commercial parallel generation.

---

## 8. Distribution & Communication Block

- **Letter Author & Work Package Sign-Off:** Licensed Professional Electrical Engineer (License #PE-048921), Commissioning & Engineering, Alleniom Utilities DER Program Office.
- **Commissioning Coordinator / Package Assignee:** S. Rennick (`srennick@alleniom.com`), User ID `31`.
- **Distribution List (Internal & External CC):**
  - Dana Whitcomb, VP, Distribution Operations, Alleniom Utilities
  - Harriet Ngoyi, Director, Regulatory Affairs, Alleniom Utilities
  - Meera Vellanki, Manager, Interconnection Studies, Alleniom Utilities
  - Ivo Grantham, Manager, DER Planning Group, Alleniom Utilities
  - Marcus Deele, SCADA/EMS Engineering, Alleniom Utilities
  - N. Achterberg, P.E., Distribution Protection Engineering, Alleniom Utilities
  - Evan Solberg, Standards Engineer, Alleniom Utilities
  - Lena Kovalchuk, SOC Shift Supervisor, System Operations Center, Alleniom Utilities
  - Graham Telford, Electrical Inspector, Kelloway Township Building Department
  - R. Vance, Electrical Engineer, Tamsworth Electrical Constructors Inc. (Lic. #EC-11847)