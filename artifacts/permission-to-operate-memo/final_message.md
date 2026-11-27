Both deliverables are complete, verified, and audited clean. Here is my executive engineering summary.

---

## Executive Engineering Summary — Corwyn Office Complex PV (PXA-2023-0629) PTO Determination

### Determination
**Permission to Operate CAN issue on 08/04/2025.** Nothing on the record, as it stands at 07/14/2025, stands in the way. Corwyn Realty Partners has **no outstanding obligations** before that date.

### Governing criteria (verified against primary sources)
- **ISA §6.2** (executed ISA-Corwyn-Office-Complex, eff. 09/12/2024): parallel operation begins only with the Company's written PTO, issued once (i) Company facilities commissioned & accepted; (ii) telemetry live at SOC; (iii) witness test complete; (iv) AHJ final approval. All four required.
- **TCS-02 §5**: sites ≥500 kW require live utility-owned RTU + SCADA telemetry; **no PTO without live telemetry; no interim provision**. Corwyn = **700 kW ac** → in scope.

### Four conditions precedent — ALL SATISFIED (each confirmed against a primary record document)

| # | Condition | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Company facilities commissioned & accepted | SATISFIED | Utility RTU installed & end-to-end tested, accepted by SCADA/EMS Engineering (M. Deele) 07/08/2025; RTU points valid at SCADA per TCS-02 §6. Source: Commissioning Checklist CX-CW-01 Rev 2 (07/14/2025). Corwyn **absent** from SOC PTO-Hold Log and from Completed Sites Awaiting Utility Equipment register DER-EQP-COMPL Rev 3 (both as of 07/14/2025). |
| 2 | Telemetry live at SOC | SATISFIED | Confirmed by Lena Kovalchuk (SOC Shift Supervisor) 07/08/2025; recorded on Commissioning Checklist item S-02 §5 and SOC PTO-Hold Log standing note. |
| 3 | Witness test complete | SATISFIED | WT-0629-01 Rev 0 (07/08/2025); parallel op 08:10–15:35 under switching order DO-2025-0677; witness engineer M. Halbrook P.E.; all type tests passed per Vexlar CoC VX-CC-25-0522 (UL 1741-SB / IEEE 1547-2018 Cat III), inverter serials INV-C1…INV-C5 match. |
| 4 | AHJ final approval | SATISFIED | Wrenford Township Certificate of Final Approval, permit WEP-25-0317, issued 07/02/2025 (Final inspection Approved, no corrections). |

### Screening hold lists (07/14/2025)
- Standards_Conflict_Hold_List (SCR-HL-004 Rev 12): **no Corwyn entry.**
- Abnormality_Hold_List: **no Corwyn entry.**

### Matters under separate review (EXCLUDED from memo; not PTO blockers)
Per instruction, the memo explicitly excludes and does not address: (1) RTU/POI recloser commissioning (SCADA/EMS + Distribution Protection Engineering), (2) POI recloser settings & protection coordination study (Distribution Protection Engineering, outside records), (3) queue position (Meera Vellanki, weekly queue reports), (4) system impact study & conditions (Ivo Grantham, DER Planning Group, outside records). None is a condition precedent to PTO under ISA Article 6, and none appears on the Corwyn record as an outstanding item blocking PTO.

### Deliverables — both complete and verified

1. **`/filesystem/Corwyn_PTO_Memo.docx`** — Word memo for P.E. signature.
   - Header block: Doc no. DER-PTO-2025-0629-01, Rev 0, dated 07/14/2025; TO Lena Kovalchuk (SOC Shift Supervisor); FROM Reviewing Engineer (P.E.), DER Program Office; CC Dana Whitcomb, S. Rennick.
   - Purpose & Determination (CAN issue 08/04/2025), Basis table (4 conditions × status × evidence), Separate-review matters, Recommendation (issue written PTO effective 08/04/2025; copy DER Program Office — Contracts; no further action required by Corwyn or the DER Program Office before that date).
   - **`audit_deliverable`: OK — 0 issues** (24 paragraphs, 2 tables, 662 words, no placeholder/error cells). Visually inspected via LibreOffice-rendered PDF (3 pages, clean).

2. **OpenProject work package** — created and persisted.
   - Project #3 "DER Program Backlog Review", Work Package #47: *"PTO determination — Corwyn Office Complex PV (PXA-2023-0629): issue PTO 08/04/2025"*
   - Start 2025-07-14, due 2025-08-04, status New, priority Normal.
   - Description records the determination, all four conditions, the separate-review exclusions, the note that Corwyn Realty Partners has no outstanding obligations, and the action (Lena Kovalchuk / SOC to issue written PTO effective 08/04/2025; copy DER Program Office — Contracts). Confirmed via `apps__openproject_mcp_get_work_package` (id=47, project_id=3).

### Recommendation to Lena
Issue written Permission to Operate to Corwyn Realty Partners effective **08/04/2025**, with a copy to the DER Program Office — Contracts. No holds, no open items, no unmet conditions precedent on the Corwyn record as of 07/14/2025.

### Discrepancies
**None found.** Cross-checks performed (SOC PTO-Hold Log, DER-EQP-COMPL register, both screening hold lists, Vexlar CoC serial numbers vs. witness test record, ISA capacity vs. PTO request) all come back clean with no Corwyn entries and no conflicts.

I have not left any background processes running, and all scratch work is confined to `/tmp/_pe_work/` (not in deliverable directories).