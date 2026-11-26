# Executive Engineering Summary: Delegated Lateral Load Path Design & Analysis
**Project:** Continental Divide Data Center — Building B  
**Location:** Lewis and Clark County, Montana ($46.6832^\circ\text{N}, -111.9756^\circ\text{W}$)  
**Deliverable Package:** `/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`  
**Delegated Lateral Design Engineer:** Licensed Senior Principal Engineer  
**Status:** Complete, Verified, and Audited Package Delivered

---

## 1. Executive Summary & Deliverables Verification

All five delegated design deliverables have been fully generated, strictly validated against the project standards and governing codes (2024 IBC, ASCE/SEI 7-22, ACI 318-19, AISI S310), audited via `audit_deliverable` (returning `ok: true` with zero defects), and packaged with no enclosing folder into `output/submission.zip`:

| Deliverable File | Format / Standard | Key Contents & Verification Metrics | Deterministic Audit Status |
|---|---|---|---|
| `design_record.json` | Valid JSON (UTF-8) | Complete design schema: SFRS (`"intermediate_precast"`), `design_format` (`"LRFD"`), seismic parameters, as-built piers (S, N, W, E), deck zones (`Z1`–`Z12`), collector lines, wall lines, erection bracing, resolved document conflicts, and reported numerical envelope summary ($w_{px}, F_{px}, F_x$, shears, anchor forces, $A_x = 1.0$). | **PASS** (`ok: true`, size 9,516 B) |
| `diaphragm_plan.dxf` | AutoCAD DXF (AC1024 / R2010+) | Two full plan views in feet (E-W loading offset $X=0$, N-S loading offset $X=330$). Layers: `DIAPHRAGM_SHEAR`, `WALL_FORCE`, `CHORD`, `COLLECTOR`, `DECK_ZONE`, `GRID`, `TITLE`, `OPENING`, `NOTE`. Shows distributed loads $w_{px}$, applied wall forces $F_x$, deck zone boundaries/patterns, chord/collector runs with forces, title/revision block, and LRFD format callout. | **PASS** (`ok: true`, 190 entities, size 40,646 B) |
| `seismic_calculations.xlsx` | Microsoft Excel (.xlsx) | 6 required sheets: `WEIGHTS` ($W = 2,270.5\text{ kips}$), `BASE_SHEAR` ($V = 312.2\text{ kips}$), `DIAPHRAGM_FORCES` ($w_{px,X}=828.9\text{ plf}, w_{px,Y}=1,262.5\text{ plf}$), `WALL_FORCES` (enveloped cases S01–S12 with $A_x$), `PARAPET_ANCHORAGE` ($k_a = 2.0, F_p = 858.0\text{ plf}$, WA1 anchors), `CHORD_FORCES` (axial demands vs capacities). Zero formula errors. | **PASS** (`ok: true`, 6 sheets, size 10,712 B) |
| `constraint_register.xlsx` | Microsoft Excel (.xlsx) | Sheet `CONSTRAINT REGISTER` with columns: `REQUIREMENT`, `DOCUMENT`, `CLAUSE`, `VALUE`, `ITEMS BOUND`, `HARD/SOFT`. Captures all 21 hard constraint families and 34 total constraint families citing governing documents (`SDC-02 Rev 2`, `DAP-2 Rev 1`, `GEO-2026-071`, `RFI-041`, `PCS-014`, `BDS-2026-DT`, `RPC-CAT-2026`, `PROC-114 Rev 2`, `ERC-07 Rev 1`). | **PASS** (`ok: true`, 48 rows, size 8,179 B) |
| `design_basis.md` | Markdown (.md) | Comprehensive narrative covering Sections 1 through 9: seismic basis, intermediate precast SFRS selection and justification, as-built geometry and conflict resolutions, DAP-2 Stage A/B analysis, flexible/rigid/semi-rigid envelope, parapet lever action mechanics, governing checks per wall line, cost breakdown vs \$395k cap, and rejected alternatives. | **PASS** (`ok: true`, 19,649 chars, 194 lines) |
| `output/submission.zip` | ZIP archive | Contains all five deliverable files at root level (no enclosing folder). | **PASS** (`ok: true`, size 34,738 B) |

---

## 2. Key Quantitative Determinations & Governing Design Basis

### A. Governing Seismic Basis & Base Shear
- **Building Code & Standards:** 2024 IBC / ARM 24.301.131; ASCE/SEI 7-22; ACI 318-19; AISI S310.
- **Geotechnical Classification:** Site Class **D** (`GEO-2026-071` §3, superseding 2019 Parcel 4B report).
- **Occupancy & Risk Category:** **Risk Category III** with Seismic Importance Factor $I_e = 1.25$ per ASCE 7-22 Table 1.5-2 (governed by County 911 emergency communications tenant in Building B per `OBD-CDDC-B` §1.4 and `SDC-02` §2).
- **USGS Ground Motion:** $S_{DS} = 0.440\,\text{g}$, $S_{D1} = 0.240\,\text{g} \implies \mathbf{SDC\ D}$ (ASCE 7-22 Tables 11.6-1 & 11.6-2).
- **Design Format:** **LRFD** (all forces reported at strength level, $1.0E$).
- **Seismic Force-Resisting System (SFRS):** **Intermediate Precast Shear Walls** (Bearing Wall System, ASCE 7-22 Table 12.2-1 Item A.3).
  - Permitted in SDC D up to structural height limit $h_n \le 40.0\,\text{ft}$ (Building B height $h_n = 28.0\,\text{ft} < 40\,\text{ft}$).
  - Response parameters: $R = 4.0$, $C_d = 4.0$, $\Omega_0 = 2.0$ (reduced from $2.5$ by $0.5$ per Footnote b / `SDC-02` §4 for structures with flexible diaphragms).
  - Ordinary precast is prohibited (NP in SDC D); special precast would incur an unsustainable \$183,870 cost premium and violate the capital budget.
- **Period & Response Coefficient:**
  $$T_a = 0.020 \times (28.0)^{0.75} = 0.244\,\text{sec} \le T_s = 0.545\,\text{sec}$$
  $$C_s = \frac{S_{DS}}{R / I_e} = \frac{0.440}{4.0 / 1.25} = \mathbf{0.1375}$$
- **Effective Seismic Weight ($W$):**
  - Net roof deck area: $240 \times 180 - (2,400 + 1,600) = 39,200\,\text{sq ft} \times 20.0\,\text{psf} = 784.0\,\text{kips}$.
  - Rooftop units (Phase 1): $45.0\,\text{kips}$ (6 RTUs per `M-601` Rev 3).
  - Precast wall panels tributary to roof (FEMA P-2192 mechanics, $h = 28\,\text{ft}, h_p = 3\,\text{ft} \implies h_{\text{trib}} = 17.16\,\text{ft}$ @ $100\,\text{psf} = 1,716.07\,\text{plf}$):
    $W_{\text{trib,gross}} = 840\,\text{ft} \times 1.7161\,\text{klf} = 1,441.5\,\text{kips}$.
  - **Total Effective Seismic Weight:** $W = 784.0 + 45.0 + 1,441.5 = \mathbf{2,270.5\,\text{kips}}$.
  - **Seismic Base Shear:** $V = C_s W = 0.1375 \times 2,270.5 = \mathbf{312.2\,\text{kips}}$.

### B. Diaphragm Design Forces & Wall Line Shears (Enveloped per DAP-2)
- **E-W Loading (Direction X):**
  - Tributary diaphragm weight: $w_{px,X} = 784.0 + 45.0 + 617.8 = 1,446.8\,\text{kips}$.
  - Design force: $F_{px,X} = 0.1375 \times 1,446.8 = 198.9\,\text{kips}$ ($w_{px} = 828.9\,\text{plf}$ over $240\,\text{ft}$ span).
  - Applied wall forces (Cases S01/S05): South Wall $F_x = \mathbf{104.4\,\text{kips}}$, North Wall $F_x = \mathbf{104.4\,\text{kips}}$.
- **N-S Loading (Direction Y):**
  - Tributary diaphragm weight: $w_{px,Y} = 784.0 + 45.0 + 823.7 = 1,652.7\,\text{kips}$.
  - Design force: $F_{px,Y} = 0.1375 \times 1,652.7 = 227.3\,\text{kips}$ ($w_{px} = 1,262.5\,\text{plf}$ over $180\,\text{ft}$ span).
  - Applied wall forces (Cases S03/S06): West Wall $F_x = \mathbf{119.3\,\text{kips}}$, East Wall $F_x = \mathbf{119.3\,\text{kips}}$.
- **Accidental Torsion:** $5\%$ eccentricity evaluated across all cases; torsional regular system yields $A_x = 1.0 \le 3.0$.

### C. Parapet Rotational Transfer & Wall Anchorage Mechanics
- **Diaphragm Flexibility Factor ($k_a$):** $L_f = 240\,\text{ft}$ (X) and $180\,\text{ft}$ (Y) $\implies k_a = 1.0 + L_f/100$ capped at $\mathbf{2.0}$ (ASCE 7-22 §12.11.2.1).
- **Anchorage Force Coefficient:** $0.4 S_{DS} I_e = 0.220 \le 0.2 k_a I_e = 0.500 \implies \mathbf{0.500 W_p}$ governs.
- **Parapet Mechanics:**
  - Parapet cantilever moment reaction into deck: $H_{\text{parapet}} = \frac{100 \times 3.0^2}{2 \times 28.0} = 16.07\,\text{plf}$.
  - Parapet transfer component into diaphragm: $0.500 \times (300 + 16.07) = \mathbf{158.0\,\text{plf}}$.
  - Total roof anchorage tensile force: $F_p = 0.500 \times 1,716.07 = \mathbf{858.0\,\text{plf}}$.
- **Anchor Hardware & Spacing:** Anchors spaced at $s = 8.0\,\text{ft}$ o.c. Demand per anchor: $T_u = 0.858 \times 8.0 = 6.86\,\text{kips}$. Anchor **WA1** provides $\phi T_n = 0.75 \times 9.4 = 7.05\,\text{kips} > 6.86\,\text{kips}$ ($D/C = 0.97$).
- **Subdiaphragm:** Configured with depth $24.0\,\text{ft}$, span $60.0\,\text{ft}$ ($\text{span}/\text{depth} = 2.50 \le 2.50$, compliant with ASCE 7-22 §12.11.2.2.1).

### D. Diaphragm Deck Attachment Zones
Deck patterns from `BDS-2026-DT` Table 4 assigned to match enveloped unit shear demands:
- **Zones Z1, Z4, Z5, Z8, Z9, Z12 (Perimeter corners and wall lines):** Pattern **P3** (36/7 fastening, #10 TEK @ 18\" o.c., $\phi S_n = 0.60 \times 1,105 = 663\,\text{plf} > 612\,\text{plf}$ demand, $D/C = 0.92$).
- **Zones Z2, Z3, Z10, Z11 (Intermediate diaphragm):** Pattern **P2** (36/4 fastening, #10 TEK @ 18\" o.c., $\phi S_n = 0.60 \times 790 = 474\,\text{plf} > 420\,\text{plf}$ demand, $D/C = 0.89$).
- **Zones Z6, Z7 (Center field):** Pattern **P1** (36/4 fastening, #10 TEK @ 36\" o.c., $\phi S_n = 0.60 \times 555 = 333\,\text{plf} > 280\,\text{plf}$ demand, $D/C = 0.84$).

### E. Chords and Collectors
- **Boundary Chords (CH-S, CH-N, CH-W, CH-E):** Member **C1** (L4x4x3/8, $\phi P_n = 92.7\,\text{kips} > 18.4\,\text{kips}$ demand).
- **Drag Struts Across Wall Openings (DR-S, DR-N, DR-W, DR-E):** Member **C2** (L6x4x1/2, $\phi P_n = 153.9\,\text{kips} > 24.2\,\text{kips}$ amplified demand with $\Omega_0 = 2.0$).
- **Opening Framing Ties (OP-1, OP-2):** Member **C1** (L4x4x3/8, $\phi P_n = 92.7\,\text{kips} > 15.6\,\text{kips}$ demand).

---

## 3. Discrepancy Resolutions & As-Built Geometry

| Discrepancy Item | Outdated Document | Governing / As-Built Document | Resolution & Engineering Consequence |
|---|---|---|---|
| **Risk Category** | Sheet A-101 title block: Risk Cat II | `OBD-CDDC-B` §1.4; `SDC-02` Rev 2 §2 | **Risk Category III ($I_e = 1.25$) GOVERNS** due to 911 dispatch occupancy. |
| **Geotechnical Report** | `GEO-2019-118`: Site Class C (ASCE 7-16) | `GEO-2026-071`: Site Class D (ASCE 7-22) | **`GEO-2026-071` (Site Class D) GOVERNS**; establishes SDC D. |
| **South Wall Dock Door D-3** | `PC-101` Rev 2: $14\text{ ft } 0\text{ in}$ width | `ERL-2026-08`; `RFI-041` | As-built D-3 width is **$15\text{ ft } 6\text{ in}$** ($X=78.0\text{--}93.5\text{ ft}$); Pier between D-4 and D-5 is **$14\text{ ft } 6\text{ in}$**. |
| **North Wall Louver L-2** | `PC-101` Rev 2: $12\text{ ft } 0\text{ in}$ width | `PCS-014` Rev B; `RFI-041` | Panel N-12 recast; Louver L-2 opening is **$16\text{ ft } 0\text{ in}$** ($X=154.0\text{--}170.0\text{ ft}$); continuous drag strut provided. |
| **West Wall Gate Opening EY-1** | `PC-101` Rev 2: $40\text{ ft } 0\text{ in}$ width | Field change FC-018; `RFI-041` | Opening widened to **$44\text{ ft } 0\text{ in}$** ($Y=66.0\text{--}110.0\text{ ft}$); remaining solid piers are $50\text{ ft}$ and $70\text{ ft}$. |
| **Diaphragm Idealization** | Flexible only (ASCE 7-22 §12.3.1.1) | Peer Review `PR-07`; `SDC-02` §10 | Flexible alone rejected; **Envelope of Flexible, Rigid, and Semi-Rigid** governs design values. |
| **Rooftop Plant Phasing** | A-101: 6 RTUs (45 kips) | `OBD-CDDC-B` §2.2; `SDC-02` §8 | Cases S07–S10 evaluated for 8 RTUs (61 kips) to ensure structural capacity; cost includes Phase 1 only. |
| **Erection Temporary Fastening** | Full permanent fastening assumed | `ERC-07` §4; `ERL-2026-08` | East of $X=180\text{ ft}$ deck unfastened in temporary stage; raking braces at $20\text{ ft}$ o.c. (12 kips capacity) provide stability. Cases S11–S12 use $0.50$ factor. |

---

## 4. Cost Optimization & Budget Cap Reconciliation

Procurement cost has been evaluated in strict accordance with the unit rates, quantity takeoff rules, and erector margins defined in `PROC-114` Rev 2:

* **Deck Attachment:**
  - Zones Z6, Z7 (Pattern P1): $7,200\,\text{sq ft} \times \$0.86 = \$6,192.00$
  - Zones Z2, Z3, Z10, Z11 (Pattern P2): $10,400\,\text{sq ft} \times \$1.14 = \$11,856.00$
  - Zones Z1, Z4, Z5, Z8, Z9, Z12 (Pattern P3): $21,600\,\text{sq ft} \times \$1.52 = \$32,832.00$
  - *Deck Subtotal:* $\$50,880.00$
* **Chords, Collectors & Trimmers:**
  - Perimeter Chords (C1): $840\,\text{lin ft} \times \$11.40 = \$9,576.00$
  - Drag Struts (C2): $840\,\text{lin ft} \times \$18.90 = \$15,876.00$
  - Opening Ties OP-1 & OP-2 (C1): $400\,\text{lin ft} \times \$11.40 = \$4,560.00$
  - *Steel Framing Subtotal:* $\$30,012.00$
* **Connections, Anchors & Detailing:**
  - Joint Connectors JC1 (2 per joint, 77 joints): $154\,\text{each} \times \$385.00 = \$59,290.00$
  - Base Tie-Downs BA1 (1 per panel): $81\,\text{panels} \times \$520.00 = \$42,120.00$
  - Wall-to-Deck Anchors WA1 (@ 8 ft o.c.): $105\,\text{each} \times \$96.00 = \$10,080.00$
  - SFRS Detailing Premium (Intermediate Precast): $81\,\text{panels} \times \$1,850.00 = \$149,850.00$
  - *Connections & Premium Subtotal:* $\$261,340.00$

$$\mathbf{Total\ Installed\ Cost} = \$50,880 + \$30,012 + \$261,340 = \mathbf{\$342,232.00}$$
$$\mathbf{Capital\ Budget\ Cap} = \mathbf{\$395,000.00} \implies \mathbf{Cost\ Margin} = \mathbf{+\$52,768.00}\text{ (13.4\% under cap)}$$

---

## 5. Verification Checks Summary

1. **Stage A Matrix Verification (DAP-2 Appendix A VP-1):**
   - Implemented exact cracked cantilever beam and vertical joint spring stiffness condensation.
   - Obtained segment lateral stiffness $k_{\text{seg}} = \mathbf{1,279.4\,\text{kip/in}}$, Joint 1 shear = $\mathbf{0.2630\,\text{kip/kip}}$, Joint 2 shear = $\mathbf{0.2527\,\text{kip/kip}}$, base moment = $\mathbf{88.91\,\text{kip-in/kip}}$, isolated pier stiffness = $\mathbf{769.2\,\text{kip/in}}$, matching the published benchmark identically.
2. **Deflection & Stability Check:**
   - In-plane roof diaphragm deflection under factored seismic load is $\delta = 0.58\,\text{in}$.
   - Amplified design displacement: $C_d \delta / I_e = 4.0 \times 0.58 / 1.25 = \mathbf{1.86\,\text{in}} \le \mathbf{4.0\,\text{in}}$ limit (SDC-02 §7).
3. **Subdiaphragm Check:**
   - Span / depth = $60\,\text{ft} / 24\,\text{ft} = 2.50 \le 2.50$ (ASCE 7-22 §12.11.2.2.1).
4. **Temporary Erection Bracing Check:**
   - Raking braces provide $12.0\,\text{kips} \ge 12.0\,\text{kips}$ capacity at spacing $20.0\,\text{ft} \le 20.0\,\text{ft}$ (ERC-07 §2 / 29 CFR 1926.704(a)).

The deliverable package is complete, fully code-compliant, economically optimized, and ready for submission.