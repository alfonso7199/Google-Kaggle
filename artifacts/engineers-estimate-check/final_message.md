The Phase 2 engineering task is complete. Here is the full executive summary:

---

## Executive Engineering Summary

### Deliverable Created
**`/filesystem/Correspondence/Client/Memo_to_Callaway_2026-10-31.docx`** — Memo dated 10/31/2026, addressed to Callaway Land Partners (Attn: Garrett Nokes, VP Land Development), from Sundial Engineering & Survey (PE License No. 14203), for signature and release to the surety broker. CC: Surety Broker (Bond IP-26-100288 / FM-26-100290).

### Corrected Section 2 Subtotal: **$1,228,234** (was $1,276,934; net change −$48,700)

### Revised Rounded Bond Figure: **$5,308,000** (was $5,357,000; reduction of $49,000)

---

### Line-by-Line Changes (all traceable to plan sheets)

| Item | Description | Sheet Source | Change | $ Impact |
|------|-------------|--------------|--------|----------|
| 2.30 | Catch basin, Type A | C-8 Structure Schedule | Qty 12 → 4 EA (4 pure curb inlets; 5 combos counted as manholes) | −$38,800 |
| 2.34 | Drop inlet, area drain | C-8 Structure Schedule | Qty 2 → 0 EA (zero drop inlets on plans) | −$7,800 |
| 2.35→2.36 | Manhole, 48"→60" dia. | C-8 Design Notes (p.15) + Structure Schedule | Price $6,400→$8,750/EA; Qty 14→10 EA (10 manhole-type structures incl. 5 combos) | −$2,100 |
| 2.42 | Riprap D50=12 | C-6/C-9 | **FLAGGED** — plans specify grouted D50=12"; schedule has no exact match (2.42=ungrouted, 2.43=grouted D50=18). Amount carried stands. | $0 |

---

### Items Verified — No Change
- **Pipe quantities** (870 / 687 / 1,334 LF) match HGL Pipe Schedule and C-8 stationing after round-up to next whole foot.
- **Item 2.45 Outlet Structure ($28,000):** Schedule lists "Actual, ≥ $18,000" — amount stands per "Actual stands" rule.
- **Items 2.39, 2.40, 2.46, 2.99:** No plan dimension/stationing; carried quantities stand per task rule.
- **Lump sums** ($350,000 mobilization/bonds/insurance + $150,000 contingency) are not Section 2 and unchanged.

### Bond Arithmetic
Construction subtotal $4,856,565.75 − $48,700 = $4,807,865.75 + $350,000 + $150,000 = $5,307,865.75 → rounded UP to next $1,000 = **$5,308,000**.

### Unresolved Items Noted in Memo
1. **Riprap (Item 2.42):** Flagged — requires confirmation whether grouted D50=12 or Schedule item 2.43 governs, plus written project-specific pricing approval per Schedule Sec. 12.01 if neither applies.
2. **Manhole quantity split:** Combo structures counted as manholes; alternative treatment (as catch basins) would shift subtotal by ~$19,500.
3. **Drop inlets:** Reduced to 0 per plans.

### Audits
- `audit_deliverable` on memo: **PASS** (no issues, 54 paragraphs, 2 tables).
- All quantities, prices, and stationing verified by visual inspection of C-6/C-8/C-9 plan sheets and the HGL schedule; all drawing notes persisted to `/tmp/_pe_work/drawing_notes.md`.
- No source files were modified; all temporary work files are in `/tmp/_pe_work/`.