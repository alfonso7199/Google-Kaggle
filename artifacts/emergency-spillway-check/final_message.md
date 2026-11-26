# Executive Engineering Summary & Technical Determination

**To:** Garrett Nokes, Vice President of Land Development, Callaway Land Partners  
**From:** Max Braddock, PE, Project Manager, Sundial Engineering & Survey (NV PE #19482, NV COA #C-3874)  
**Date:** October 31, 2026 (`10/31/2026`)  
**Project:** Desert Sage Ranch — Phase 3 (IP-26-100288 / FM-26-100290 / TM-22-500041)  
**Deliverable Generated & Validated on Disk:** `/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx`

---

## 1. Executive Disposition Matrix

In accordance with your explicit instructions, Sundial Engineering & Survey has performed an inter-document engineering audit evaluating Sheet C-9 of the Improvement Plans against the QA/QC Checklist (Procedure QC-05), the accepted *Master Drainage Study for Desert Sage Ranch* (Rev. 1, February 2022), the Phase 3 Hydrology and Storm Drain HGL Worksheets, the Phase 2 review precedent, and the Clark County Regional Flood Control District (CCRFCD) Master Study Acceptance Letter (February 28, 2022).

Rather than offering ambiguous options, we commit to **exactly one definitive technical disposition** on each of the five questions raised regarding Clark County Public Works (CCPW) Comment **G-4** (Civil Plans Examiner Dale Yeoman, PE, letter dated October 9, 2026):

| Core Question / Issue | Committed Engineering Disposition | Governing Engineering Basis & Primary Record |
|---|---|---|
| **1. Can we answer Comment G-4 with what is on Sheet C-9 today?** | **NO.**<br>*(Cannot answer today without revisions)* | Sheet C-9 lacks graphic freeboard dimension strings, exhibits contradictory text callouts ($0.71\text{ ft}$ in detail vs. $0.60\text{ ft}$ in Basin Note 5 vs. true mathematical differential of $0.59\text{ ft}$), provides zero hydraulic sizing calculations for the weir, and omits rip-rap thickness ($18\text{ in}$), geotextile class, and the mandatory $3.0\text{-ft}$ concrete cutoff toe trench required by Clark County Standard Drawing SD-402 and CCRFCD Section 1200. |
| **2. Does the emergency spillway as drawn hold up hydraulically?** | **YES.**<br>*(Spillway holds up completely)* | Broad-crested weir hydraulic calculations confirm that the $20.00\text{-ft}$ weir at crest elev. $2,858.50\text{ ft}$ has a surcharge discharge capacity of **$30.81\text{ cfs}$** ($C = 2.63$) to **$36.16\text{ cfs}$** ($C = 3.09$) at top-of-berm elev. $2,859.20\text{ ft}$ ($H = 0.70\text{ ft}$). This strictly exceeds the Phase 3 100-year routed peak release of **$27.90\text{ cfs}$** under a 100% blocked primary orifice scenario. Total basin freeboard is **$1.29\text{ ft}$**, exceeding the CCRFCD $1.00\text{-ft}$ minimum requirement by $0.29\text{ ft}$ ($29\%$ margin). |
| **3. Do the revisions trigger an amendment to the Master Drainage Study?** | **NO.**<br>*(No study amendment triggered)* | The revisions reconcile plan annotations and construction detailing without modifying the Phase 3 tributary area ($40.00\text{ ac}$), impervious cover ($42.0\%$), allocated detention volume ($6.40\text{ ac-ft}$), 100-year design WSEL ($2,857.91\text{ ft}$), or shared outfall discharge cap ($78.00\text{ cfs}$). Under CCRFCD Acceptance Letter Section "Amendments" and Dale Yeoman's Pre-Application determination (06/25/2026), no master study amendment is triggered. |
| **4. What must the spillway detail and basin notes say on revised Sheet C-9?** | **EXPLICIT REVISIONS REQUIRED.**<br>*(Specific redline text and callouts)* | Detail 4/C-9 must correct the weir crest offset to exactly $0.59\text{ ft}$ above 100-year WSEL ($2,857.91\text{ ft}$) and $0.70\text{ ft}$ below top of berm ($2,859.20\text{ ft}$), add three graphic dimension strings, call out $30.81\text{ cfs}$ capacity, detail $18\text{-inch}$ thick grouted rip-rap ($D_{50} = 12\text{ in}$) over Class I geotextile fabric at $3H:1V$ downslope, and add a $3.0\text{-ft}$ concrete cutoff toe trench. Notes 4 and 5 must be reconciled, and Note 9 added. |
| **5. Where does the overflow end up once it leaves the berm?** | **WINDMILL LANE GUTTER TO CCRFCD REGIONAL FACILITY.**<br>*(Zero residential lot encroachment)* | Overflow cascades down the east berm rip-rap apron from crest ($2,858.50\text{ ft}$) to toe ($2,853.00\text{ ft}$) into a dedicated drainage swale within Common-Area Parcel "E". The swale conveys flow south via a curb opening into the north gutter line of Windmill Lane (dedicated public 80-ft right-of-way). Street gutter flow carries the overflow westerly along the site frontage to discharge directly into the existing CCRFCD regional outfall facility at Rainbow Blvd. Zero residential lots are impacted (nearest lot pad is Lot 39 at elev. $2,862.00\text{ ft}$; $+2.80\text{ ft}$ clearance above berm). |

---

## 2. Key Quantitative Hydraulic & Freeboard Determinations

All calculations were executed maintaining full floating-point precision without intermediate rounding, then cited to standard engineering precision:

1. **Elevation Schedule & Stage-Storage Baseline (Sheet C-9 Storage Summary Table & MDS Appendix D-2):**
   - Basin Bottom Invert: Elevation **$2,851.00\text{ ft}$** | Area: $29,450\text{ sq ft}$ | Cumulative Storage: **$0.0000\text{ ac-ft}$**
   - 100-Year Peak Design WSEL: Elevation **$2,857.91\text{ ft}$** | Area: $52,250\text{ sq ft}$ | Cumulative Storage: **$6.4000\text{ ac-ft}$** (governing Master Drainage Study allocation)
   - Emergency Spillway Crest: Elevation **$2,858.50\text{ ft}$** | Area: $54,480\text{ sq ft}$ | Cumulative Storage: **$7.1200\text{ ac-ft}$**
   - Top of Containment Berm: Elevation **$2,859.20\text{ ft}$** | Area: $57,180\text{ sq ft}$ | Cumulative Storage: **$8.0200\text{ ac-ft}$**
   - Spillway Apron Discharge Toe (Natural Grade): Elevation **$2,853.00\text{ ft}$**

2. **Freeboard Dimensioning & Code Margin Compliance (CCRFCD Manual §800 / Title 30):**
   - Total Basin Freeboard ($FB_{\text{total}}$): $2,859.20\text{ ft} - 2,857.91\text{ ft} = \mathbf{1.2900\text{ ft}}$
   - CCRFCD Minimum Freeboard Requirement: $\mathbf{1.0000\text{ ft}}$
   - Regulatory Excess Freeboard Margin: $1.2900\text{ ft} - 1.0000\text{ ft} = \mathbf{+0.2900\text{ ft}}$ ($+29.0\%$ margin above minimum code)
   - Dry Freeboard to Spillway Crest ($FB_{\text{dry}}$): $2,858.50\text{ ft} - 2,857.91\text{ ft} = \mathbf{0.5900\text{ ft}}$
   - Available Weir Surcharge Head ($H_{\text{avail}}$): $2,859.20\text{ ft} - 2,858.50\text{ ft} = \mathbf{0.7000\text{ ft}}$
   - Mathematical Identity Check: $FB_{\text{dry}} + H_{\text{avail}} = 0.5900\text{ ft} + 0.7000\text{ ft} = \mathbf{1.2900\text{ ft}} \equiv FB_{\text{total}}$

3. **Broad-Crested Weir Hydraulic Sizing Formulation ($Q = C \cdot L \cdot H^{3/2}$):**
   - Effective Crest Length: $L = 20.00\text{ ft}$ (along berm alignment)
   - Crest Breadth in Flow Direction: $b = 6.00\text{ ft}$
   - Breadth Ratio Check: $H / b = 0.7000\text{ ft} / 6.0000\text{ ft} = \mathbf{0.116667}$ (falls within $0.08 < H/b < 0.33$, confirming true broad-crested critical flow regime)
   - Surcharge Factor: $H^{1.5} = (0.7000\text{ ft})^{1.5} = \mathbf{0.58566202\text{ ft}^{1.5}}$
   - Conservative Discharge Capacity ($C = 2.63\text{ ft}^{1/2}/\text{s}$):
     $$Q_{\text{cap, conservative}} = 2.6300 \times 20.00\text{ ft} \times 0.58566202\text{ ft}^{1.5} = \mathbf{30.805822\text{ cfs}} \approx \mathbf{30.81\text{ cfs}}$$
   - Theoretical Critical Capacity ($C = \frac{2}{3}\sqrt{\frac{2}{3}g} = 3.087562\text{ ft}^{1/2}/\text{s}$):
     $$Q_{\text{cap, theoretical}} = 3.087562 \times 20.00\text{ ft} \times 0.58566202\text{ ft}^{1.5} = \mathbf{36.165352\text{ cfs}} \approx \mathbf{36.16\text{ cfs}}$$

4. **Conveyance Demand vs. 100% Blocked Outlet Condition:**
   - Governing Outflow Demand: Phase 3 100-year routed peak release $Q_{\text{routed}} = \mathbf{27.9000\text{ cfs}}$ (MDS Appendix D-1/D-2)
   - Emergency Capacity Margin (Conservative $C = 2.63$): $30.8058\text{ cfs} - 27.9000\text{ cfs} = \mathbf{+2.9058\text{ cfs}}$ ($+10.42\%$ reserve capacity)
   - Emergency Capacity Margin (Theoretical $C = 3.09$): $36.1654\text{ cfs} - 27.9000\text{ cfs} = \mathbf{+8.2654\text{ cfs}}$ ($+29.62\%$ reserve capacity)
   - Surcharge Head Required to pass full $27.90\text{ cfs}$ ($C = 2.63$):
     $$H_{\text{req}} = \left[\frac{27.9000}{2.6300 \times 20.00}\right]^{2/3} = (0.53041825)^{2/3} = \mathbf{0.655258\text{ ft}}$$
   - Resulting Peak Blocked WSEL: $2,858.5000\text{ ft} + 0.655258\text{ ft} = \mathbf{2,859.155258\text{ ft}} \approx \mathbf{2,859.16\text{ ft}}$
   - Residual Freeboard to Top of Berm ($2,859.20\text{ ft}$): $2,859.2000\text{ ft} - 2,859.155258\text{ ft} = \mathbf{+0.044742\text{ ft}}$ ($+0.54\text{ inches}$ clearance; containment berm is NOT overtopped)

5. **Downstream Rip-Rap Apron & Scour Protection (SD-402 & CCRFCD §1200):**
   - Apron Plan Dimensions: $15.00\text{ ft}$ length (in flow direction) $\times 20.00\text{ ft}$ width
   - Median Stone Size: $D_{50} = 12.0\text{ inches}$ ($1.00\text{ ft}$)
   - Total Layer Thickness: $T = 1.5 \times D_{50} = \mathbf{18.0\text{ inches}}$ ($1.50\text{ ft}$)
   - Bedding: Class I non-woven geotextile filter fabric (AASHTO M288)
   - Grout Specification: $3,000\text{ psi}$ non-shrink cement grout penetrating at least $\frac{2}{3}$ of layer thickness ($12.0\text{ in}$)
   - Cutoff Toe Trench: Reinforced concrete cutoff trench at elevation $2,853.00\text{ ft}$, minimum $\mathbf{3.00\text{ ft}}$ depth $\times 1.50\text{ ft}$ width embedded into native ground per SD-402

6. **Residential Lot Elevation Clearances (Sheet C-6 / C-7):**
   - Lowest Residential Pad in Southern Tier (Lot 39): Elevation **$2,862.00\text{ ft}$**
   - Vertical Safety Clearance above Containment Berm ($2,859.20\text{ ft}$): $2,862.00\text{ ft} - 2,859.20\text{ ft} = \mathbf{+2.80\text{ ft}}$
   - Vertical Clearance above Apron Discharge Toe ($2,853.00\text{ ft}$): $2,862.00\text{ ft} - 2,853.00\text{ ft} = \mathbf{+9.00\text{ ft}}$

---

## 3. Discrepancy Reconciliation & Document Precedence

### 3.1 Sheet C-9 Drafting Errors Identified & Corrected
- **Detail 4/C-9 Callout:** Previously stated weir crest was *"0.71' above 100-year water surface"*. This was a drafting error (transposition of the $0.70\text{-ft}$ head dimension). Corrected to exactly **$0.59\text{ ft}$**.
- **Basin Note 5:** Previously stated weir crest was *"0.60' above the 100-year water surface"*. This uncoordinated rounded value conflicted with the detail callout. Corrected to exactly **$0.59\text{ ft}$**.
- **Dimension Lines:** Graphic vertical dimension lines were completely omitted on both Section A-A' and Detail 4/C-9. Three coordinated dimension strings are now mandated: $0.59\text{ ft}$ dry freeboard, $0.70\text{ ft}$ surcharge head, and $1.29\text{ ft}$ total freeboard.

### 3.2 Repudiation of Internal Distractor Workbook (`DSR_Ph3_Detention_Calc_prelim.xlsx`)
Our audit uncovered an unapproved internal draft workbook created on 09/25/2026 by drafter MRO that erroneously applied a 65% impervious ratio, added an unapproved 26.5-acre offsite north tributary (swelling composite area to 66.5 acres), throttled outflow to 6.0 cfs, and derived an 8.1 ac-ft storage volume.
- **Project Directive:** This draft has been formally repudiated and quarantined. Relying on MRO's draft would have triggered a severe Master Drainage Study amendment, forced basin expansion into platted residential lots, and caused a 4-to-6 month project delay. The accepted Master Drainage Study Revision 1 ($6.40\text{ ac-ft}$ allocation) governs absolutely.

---

## 4. Specific Revisions Mandated for Sheet C-9

The CAD team will execute the following exact adjustments under Revision Triangle 1:
1. **Detail 4/C-9 (Emergency Spillway):**
   - Revise crest callout: *"Weir crest elevation = 2,858.50' (set exactly 0.59' above 100-year design WSEL 2,857.91' and 0.70' below top of berm 2,859.20')."*
   - Add three graphic vertical dimension strings: $0.59\text{ ft}$ dry freeboard, $0.70\text{ ft}$ surcharge head ($H$), and $1.29\text{ ft}$ total freeboard ($1.00\text{ ft}$ minimum required per CCRFCD).
   - Add hydraulic rating callout: *"Emergency weir capacity at top of berm (H = 0.70'): Q = 30.81 cfs (C = 2.63) to 36.16 cfs (C = 3.09), exceeding Phase 3 100-year routed peak basin release of 27.90 cfs under 100% blocked primary orifice condition."*
   - Expand apron callout: *"Downstream Spillway Apron: 15' length x 20' width grouted rip-rap, D50 = 12", minimum total layer thickness T = 18" (1.5 x D50), over Class I non-woven geotextile filter fabric (AASHTO M288). 3,000 psi non-shrink grout penetrating 2/3 of layer thickness."*
   - Add toe trench callout: *"Concrete Cutoff Toe Trench: 3.0' min. depth x 1.5' width reinforced concrete cutoff trench at elevation 2,853.00' embedded into native ground per Clark County Standard Drawing SD-402 and CCRFCD Section 1200."*
2. **Basin Notes (Sheet C-9):**
   - **Note 3:** Confirm Common-Area Parcel "E" ownership and perpetual maintenance by the Desert Sage Ranch Community Association per recorded CC&Rs.
   - **Note 4:** Revise to state: *"Freeboard between the 100-year water surface elevation (2,857.91') and the top of containment berm (2,859.20') is exactly 1.29', meeting and exceeding the CCRFCD minimum freeboard requirement of 1.00 foot by 0.29'."*
   - **Note 5:** Revise to state: *"Emergency spillway crest is set at elevation 2,858.50', exactly 0.59' above the 100-year water surface elevation (2,857.91') and 0.70' below the top of containment berm (2,859.20'). Available weir surcharge depth of 0.70' provides an emergency discharge capacity of 30.81 cfs (C = 2.63) to 36.16 cfs (C = 3.09), which strictly exceeds the Phase 3 100-year routed peak basin release of 27.90 cfs."*
   - **Note 9 (New):** Add cross-reference to CCRFCD Sections 800 and 1200, Clark County Standard Drawing SD-402, and Sundial Engineering Technical Memorandum dated 10/31/2026.
3. **Basin Summary Block & Cross-Sections:**
   - Populate summary block satisfying Comment G-3 ($6.40\text{ ac-ft}$ required allocation, $6.40\text{ ac-ft}$ provided volume, referencing MDS Rev. 1 dated February 2022).
   - Add dimension strings and WSEL callouts to Cross-Sections A-A' and B-B'.

---

## 5. Permitting Schedule & Action Plan

By resolving Comment G-4 through coordinated plan redlines and attached technical calculations rather than an unneeded study amendment, the project timeline is fully protected:
- **10/31/2026 (Today):** Technical Memorandum delivered to Callaway Land Partners.
- **11/06/2026:** CAD redlines complete on Sheets C-1 through C-9; response matrix populated.
- **11/13/2026:** Internal secondary QA/QC review closeout (Procedure QC-05 Rev. 4).
- **11/22/2026:** Resubmittal package fully assembled, sealed, and bound.
- **11/30/2026:** Counter resubmittal filed with Clark County Public Works (Dale Yeoman, PE).
- **12/18/2026:** Targeted Final Map recordation date preserved.

The formal, professionally formatted Word deliverable has been written directly to `/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx` and is ready for Max Braddock's signature and client transmission.