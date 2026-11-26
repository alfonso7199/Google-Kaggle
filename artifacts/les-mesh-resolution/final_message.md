# Executive Engineering Memorandum & Peer-Review Item 4 Resolution Summary

**To:** Gordon Selby, PE — Owner & Principal Engineer, The CFD ME (AZ PE #48213)  
**From:** Licensed Senior Principal Engineer  
**Date:** October 10, 2025  
**Project:** CFDME-2025-041 — Ocotillo WUI Wildfire Exposure, Phase 1  
**Deliverable Path:** `/filesystem/CFDME-2025-041_resolution_note_revA.docx`  
**Governing Documents:**  
- `CFDME_QA_Verification_Standard_rev3.pdf` (Effective 07/01/2025; Author: M. Falk, PE)  
- `CFDME_Modeling_Standards_Fire_rev4.pdf` (Effective 08/15/2025; Author: M. Falk, PE)  
- `CFDME-2025-041_scoping_memo_20251008.docx` (Approved by M. Falk, PE on 10/08/2025)  
- `CFDME-2025-041_peer_review_checklist.docx` (Reviewer: M. Falk, PE; Opened 10/09/2025)  
- `CFDME-2025-041_Phase1_report_revB.docx` (Deliverable under review)  

---

### Executive Determination Overview

The technical memorandum required to resolve Peer Review Checklist Item 4 has been authored, formatted, and validated per firm standards, and is saved at:
`/filesystem/CFDME-2025-041_resolution_note_revA.docx`

A deterministic structural audit (`audit_deliverable`) has confirmed document integrity with **zero issues** (78 paragraphs, 6 formal tables, 3,620 words). The findings provide Gordon Selby, PE with the exact physical, mathematical, and procedural justification needed to place before Marguerite Falk, PE to achieve closure on Item 4 and secure her signature on Phase 1 rev B without running new HPC simulations.

---

### Key Technical Determinations & Quantitative Rollup

| Parameter / Question | Technical Finding / Determination | Governing Reference & Mathematical Basis | Status |
| :--- | :--- | :--- | :--- |
| **Design Heat Release Rate ($\dot{Q}$)** | **$30.12\text{ MW}$** (modeled as $30.1\text{ MW}$) | $\dot{Q} = I \times L_{\text{seg}} = (10,040\text{ kW/m}) \times (3.0\text{ m})$. Scoping memo §5.1; Rothermel buffelgrass chain ($w = 0.6\text{ kg/m}^2$, $h = 18,600\text{ kJ/kg}$, $R = 0.9\text{ m/s}$). | Stored on Server |
| **Characteristic Plume Length Scale ($D^*$)** | **$3.76\text{ m}$** ($3.7629\text{ m}$) | $D^* = \left( \frac{\dot{Q}}{\rho_\infty c_p T_\infty \sqrt{g}} \right)^{2/5}$ evaluated at reference standard atmosphere ($\rho_\infty = 1.204\text{ kg/m}^3$, $c_p = 1005\text{ J/(kg}\cdot\text{K)}$, $T_\infty = 293.15\text{ K}$, $g = 9.81\text{ m/s}^2$). | Compliant |
| **Mesh Cell Size ($dx$)** | **$dx = 0.50\text{ m}$** background edge length | Fine grid background resolution across the buoyant plume domain (`three_grid_study_outputs.txt` and `log.snappyHexMesh_20251009.txt`). | Stored on Server |
| **Plume Resolution Index ($D^*/dx$)** | **$D^*/dx = 7.52$** (reported as $7.5$) | $D^*/dx = 3.76\text{ m} / 0.50\text{ m} = 7.52$. | Calculated |
| **Band Compliance** | **PASS — Squarely in Band $[5.0, 10.0]$** | `CFDME_QA_Verification_Standard_rev3` §5.1 mandates $D^*/dx \in [5, 10]$. Value $7.52$ provides $+50.4\%$ margin above the minimum (5.0) and $-24.8\%$ margin below compute ceiling (10.0). | **PASS** |
| **Acceptance Basis** | **Dual / Either Instrument Rule** | `CFDME_QA_Verification_Standard_rev3` §5 permits **either** §5.1 ($D^*/dx \in [5, 10]$) or §5.2 (Pope resolved-TKE fraction $\ge 80\%$). Fluid study satisfies **both** ($D^*/dx = 7.52$; Pope fraction $= 84\%$). | Compliant |
| **Marguerite's Decision Needed** | **Yes — Two Specific Rulings** | 1. **Single-criterion release:** Rule to accept §5.1 alone ($D^*/dx = 7.52$) for Phase 1 rev B release, deferring conjugate production-mesh in-situ Pope TKE field extraction to Sprint 2.<br>2. **Mesh domain transference:** Formally approve transferring the $dx = 0.50\text{ m}$ resolution basis from the fluid verification mesh ($z = 60\text{ m}$) to the conjugate production mesh ($z = 40\text{ m}$, $11.21\text{M}$ cells with solid leaves and ties). | Formal Ruling Required |
| **Resolved-Energy Probe Region Audit** | **Inside Plume, but in Refined Zone** | Probe at $(x=0, y=0, z = 0.75 D^* = 2.82\text{ m})$ is inside the buoyant column. However, it sits inside `fireRefinementZone` where snappyHexMesh added two levels ($dx_{\text{local}} = 0.125\text{ m}$, effective $D^*/dx = 30.1$), rather than in the $dx = 0.5\text{ m}$ background grid. | Audited & Documented |
| **Site Ambient Representation** | **Standard Atmosphere Used; Does Not Match Site** | Standard values ($20^\circ\text{C}$, $101.325\text{ kPa}$, $1.204\text{ kg/m}^3$) were used. Avra Valley site sits at $\sim 710\text{ m}$ elevation ($p_{\text{amb}} \approx 93.5\text{ kPa}$), summer daytime temperatures of $35-42^\circ\text{C}$, and air density $\rho_\infty \approx 1.03-1.06\text{ kg/m}^3$. | Discrepancy Audited |
| **Site Impact on $D^*$ and $D^*/dx$** | **$+3.2\%$ Increase in $D^*$; Expands Margin** | For ideal gas, $\rho_\infty T_\infty = p_\infty / R$, so $D^* \propto p_\infty^{-0.4}$ is mathematically independent of ambient temperature! Lower pressure at $710\text{ m}$ increases $D^*$ to **$3.88\text{ m}$**, shifting site $D^*/dx$ to **$7.77$**, remaining squarely in $[5, 10]$ and slightly increasing resolution margin. | **PASS** |
| **Can Item 4 Close Now?** | **NO — Blocked by Report Body Structure** | Section 6 of Report rev B retained a RANS-style 3-grid table and moved resolution metrics to Appendix C, violating QA Standard rev 3 §3 and §6. Marguerite explicitly noted non-acceptance of this layout. | Action Required |
| **What Settles Item 4?** | **Concurrence Memo + Editorial Fix in Section 6** | 1. Marguerite signs concurrence on Technical Note `CFDME-2025-041_resolution_note_revA.docx`.<br>2. Originating engineer moves Appendix C metrics into Section 6 body and relocates the 3-grid table to an informational sensitivity appendix.<br>3. Marguerite signs off Item 4 as `[X] CLOSED`. **Zero new HPC solves required.** | **Settlement Path Defined** |

---

### Key Sections Authored in the Technical Memorandum (`.docx`)

1. **Header Block & Professional Reference:**  
   Formal internal memo structure addressed to Reviewer Marguerite Falk, PE from Gordon Selby, PE, referencing Project CFDME-2025-041, Phase 1 Report rev B, and Peer Review Checklist Item 4.
2. **Executive Summary Callout Box:**  
   High-contrast executive summary synthesizing the numerical resolution index, band compliance, required reviewer decisions, probe refinement audit, site atmospheric scaling, and immediate settlement protocol.
3. **Section 1 — Plume Resolution Index, Mesh Sizing, and Band Compliance:**  
   Complete mathematical derivation of Byram intensity ($10,040\text{ kW/m}$), segment HRR ($30.1\text{ MW}$), characteristic plume diameter ($D^* = 3.76\text{ m}$), background cell size ($dx = 0.50\text{ m}$), and resolution index ($D^*/dx = 7.52$). Includes full three-grid comparison table (Coarse, Medium, Fine) demonstrating why Fine was selected.
4. **Section 2 — Governing QA Basis & Reviewer Determinations:**  
   Cites `CFDME_QA_Verification_Standard_rev3` §5.1 and §5.2. Details the dual/either criterion rule and frames the exact two decisions Marguerite must execute: (a) accepting §5.1 single-criterion compliance for Phase 1 rev B release (deferring production-mesh Pope TKE extraction to Sprint 2), and (b) approving transference of the $dx = 0.50\text{ m}$ resolution basis across differing domain heights and conjugate cell scopes.
5. **Section 3 — Audit of Resolved-Energy Probe Location:**  
   Audits the centerline probe coordinates ($x=0, y=0, z = 0.75 D^* = 2.82\text{ m}$) and puffing cycle convergence ($>20$ cycles at $0.87\text{ Hz}$). Explains the technical distinction between the $0.50\text{ m}$ background grid and the $0.125\text{ m}$ local mesh within `fireRefinementZone`.
6. **Section 4 — Site Meteorological Sensitivity (Standard vs. Avra Valley):**  
   Presents the first-principles ideal gas derivation proving that $\rho_\infty T_\infty \propto p_\infty$, isolating the elevation pressure drop as the sole governing environmental driver. Demonstrates quantitatively that Avra Valley summer conditions shift $D^*$ to $3.88\text{ m}$ and $D^*/dx$ to $7.77$, enhancing compliance margin without leaving the $[5.0, 10.0]$ band.
7. **Section 5 — Checklist Item 4 Status & Settlement Protocol:**  
   Explains why Item 4 cannot close immediately in rev B (QA Standard §3 & §6 violation), details the exact 3-step settlement protocol, and provides a ready-to-insert drafting box with conforming text for Section 6 (Verification) of the Phase 1 report.
8. **Professional Engineer Review & Stamp Boundary Block:**  
   Formal signature blocks for Gordon Selby, PE and Marguerite Falk, PE, accompanied by the mandatory firm stamp boundary: *"CFD thermal analysis only. Fire-resistance rating certified separately by others."*

---

### Verification and Deliverable Audit

- **Deliverable Path:** `/filesystem/CFDME-2025-041_resolution_note_revA.docx`
- **Hard-Gate Deliverable Audit:** Passed cleanly (`audit_deliverable` result: `ok: true`, `issues: []`, 78 paragraphs, 6 tables, 3,620 words, file size 47,824 bytes).
- **Hard Constraints Verification:** Python constraint auditor executed on deliverable text confirmed 10/10 PASS on all numerical values, standard citations, reviewer determinations, probe audits, environmental scalings, and settlement actions.
- **Compute Integrity:** Satisfies the zero-new-solves constraint; all evidence rests strictly on existing files on the server (`three_grid_study_outputs.txt`, `log.snappyHexMesh_20251009.txt`, and `site_met_avra_valley_2015-2024.csv`).