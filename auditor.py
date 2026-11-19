# Copyright 2026 PE-Vericore Contributors
# Licensed under the Apache License, Version 2.0

"""Self-contained Python audit scripts executed inside the task container.

These scripts have zero external harness dependencies and gracefully use
whichever libraries are installed in the task container (`openpyxl`,
`python-docx`, `pymupdf`/`fitz`, `pdfplumber`, `ezdxf`, `ifcopenshell`, etc.).
They never modify any project files.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Deliverable Integrity & Hard-Gate Structural Auditor
# ---------------------------------------------------------------------------
DELIVERABLE_AUDITOR_SCRIPT = r'''
import csv, io, json, math, os, py_compile, re, sys, tempfile, zipfile

TARGET = sys.argv[1]
EXCEL_ERRS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")
PLACEHOLDER_RE = re.compile(r"\b(TODO|TBD|FIXME|XXX|PLACEHOLDER)\b|\[INSERT\b", re.I)


def scan_text_placeholders(text):
    hits = PLACEHOLDER_RE.findall(text or "")
    return len(hits), sorted(set(h.upper() for h in hits))[:6]


def audit_xlsx_bytes(data, label):
    rep = {"file": label, "type": "xlsx", "ok": True, "issues": [], "sheets": {}}
    try:
        import openpyxl
    except ImportError:
        rep["issues"].append("openpyxl not installed in container; skipped deep xlsx check")
        return rep
    try:
        wb_f = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
        wb_v = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    except Exception as exc:
        rep["ok"] = False
        rep["issues"].append(f"corrupt/unreadable xlsx: {exc}")
        return rep

    for name in wb_f.sheetnames:
        ws_f = wb_f[name]
        ws_v = wb_v[name]
        nrows, ncols = ws_f.max_row or 0, ws_f.max_column or 0
        headers = []
        if nrows >= 1:
            headers = [ws_f.cell(1, c).value for c in range(1, min(ncols, 20) + 1)]
        err_cells = []
        uncached_formulas = []
        nan_cells = []
        formula_count = 0
        non_empty = 0
        for r in range(1, nrows + 1):
            for c in range(1, ncols + 1):
                vf = ws_f.cell(r, c).value
                vv = ws_v.cell(r, c).value
                if vf is not None:
                    non_empty += 1
                coord = f"{openpyxl.utils.get_column_letter(c)}{r}"
                if isinstance(vf, str) and vf.startswith("="):
                    formula_count += 1
                    if vv is None:
                        if len(uncached_formulas) < 10:
                            uncached_formulas.append(f"{coord}({vf[:30]})")
                for val in (vf, vv):
                    if isinstance(val, str):
                        for tok in EXCEL_ERRS:
                            if tok in val:
                                if len(err_cells) < 15:
                                    err_cells.append(f"{coord}={val[:30]}")
                                break
                    elif isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
                        if len(nan_cells) < 10:
                            nan_cells.append(f"{coord}={val}")
        rep["sheets"][name] = {
            "rows": nrows,
            "cols": ncols,
            "non_empty": non_empty,
            "formulas": formula_count,
            "headers": [str(h)[:40] if h is not None else "" for h in headers[:12]],
        }
        if err_cells:
            rep["ok"] = False
            rep["issues"].append(f"sheet '{name}' has Excel error cells: {err_cells}")
        if nan_cells:
            rep["ok"] = False
            rep["issues"].append(f"sheet '{name}' has NaN/Inf cells: {nan_cells}")
        if uncached_formulas:
            rep["issues"].append(
                f"WARNING sheet '{name}' has {len(uncached_formulas)}+ formula(s) with cached value=None "
                f"(data_only=True readers will see None! Recalculate with LibreOffice or write values): "
                f"{uncached_formulas[:5]}"
            )
    return rep


def audit_docx_bytes(data, label):
    rep = {"file": label, "type": "docx", "ok": True, "issues": []}
    try:
        import docx
    except ImportError:
        rep["issues"].append("python-docx not installed; skipped deep docx check")
        return rep
    try:
        doc = docx.Document(io.BytesIO(data))
    except Exception as exc:
        rep["ok"] = False
        rep["issues"].append(f"corrupt/unreadable docx: {exc}")
        return rep
    texts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            texts.append(" | ".join(c.text.strip() for c in row.cells))
    full = "\n".join(texts)
    words = len(full.split())
    rep["paragraphs"] = len(doc.paragraphs)
    rep["tables"] = len(doc.tables)
    rep["words"] = words
    if words < 20:
        rep["ok"] = False
        rep["issues"].append(f"docx appears nearly empty ({words} words)")
    n_ph, ph_types = scan_text_placeholders(full)
    if n_ph:
        rep["issues"].append(f"WARNING docx contains {n_ph} placeholder token(s): {ph_types}")
    return rep


def audit_pdf_bytes(data, label):
    rep = {"file": label, "type": "pdf", "ok": True, "issues": []}
    pages_chars = []
    full_text = []
    parsed = False
    try:
        import fitz
        doc = fitz.open(stream=data, filetype="pdf")
        rep["pages"] = len(doc)
        for p in doc:
            t = p.get_text("text") or ""
            pages_chars.append(len(t.strip()))
            full_text.append(t)
        doc.close()
        parsed = True
    except ImportError:
        pass
    except Exception as exc:
        rep["ok"] = False
        rep["issues"].append(f"corrupt/unreadable pdf (fitz): {exc}")
        return rep

    if not parsed:
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                rep["pages"] = len(pdf.pages)
                for p in pdf.pages:
                    t = p.extract_text() or ""
                    pages_chars.append(len(t.strip()))
                    full_text.append(t)
            parsed = True
        except ImportError:
            pass
        except Exception as exc:
            rep["ok"] = False
            rep["issues"].append(f"corrupt/unreadable pdf (pdfplumber): {exc}")
            return rep

    if not parsed:
        if not data.startswith(b"%PDF-"):
            rep["ok"] = False
            rep["issues"].append("missing %PDF- magic header")
        else:
            rep["issues"].append("no fitz/pdfplumber installed; verified %PDF- header only")
        return rep

    if rep.get("pages", 0) == 0:
        rep["ok"] = False
        rep["issues"].append("PDF has 0 pages")
    blank = [i + 1 for i, n in enumerate(pages_chars) if n == 0]
    if blank:
        rep["issues"].append(f"WARNING PDF page(s) have 0 extracted text chars (blank or raster-only): {blank[:10]}")
    n_ph, ph_types = scan_text_placeholders("\n".join(full_text))
    if n_ph:
        rep["issues"].append(f"WARNING PDF contains {n_ph} placeholder token(s): {ph_types}")
    rep["total_chars"] = sum(pages_chars)
    return rep


def audit_dxf_bytes(data, label):
    rep = {"file": label, "type": "dxf", "ok": True, "issues": []}
    try:
        import ezdxf
    except ImportError:
        rep["issues"].append("ezdxf not installed; skipped deep dxf check")
        return rep
    try:
        text = data.decode("utf-8", "replace")
        doc = ezdxf.read(io.StringIO(text))
    except Exception as exc:
        rep["ok"] = False
        rep["issues"].append(f"corrupt/unreadable dxf: {exc}")
        return rep
    msp = doc.modelspace()
    counts = {}
    layers = sorted(l.dxf.name for l in doc.layers)
    for e in msp:
        k = e.dxftype()
        counts[k] = counts.get(k, 0) + 1
    rep["layers"] = layers[:30]
    rep["entity_counts"] = counts
    rep["total_entities"] = sum(counts.values())
    if rep["total_entities"] == 0:
        rep["ok"] = False
        rep["issues"].append("DXF modelspace has 0 entities")
    try:
        from ezdxf import bbox as dxf_bbox
        ext = dxf_bbox.extents(msp, fast=True)
        if ext.has_data:
            rep["bbox"] = {
                "min": [round(ext.extmin.x, 3), round(ext.extmin.y, 3)],
                "max": [round(ext.extmax.x, 3), round(ext.extmax.y, 3)],
            }
    except Exception:
        pass
    return rep


def audit_ifc_file(path, label):
    rep = {"file": label, "type": "ifc", "ok": True, "issues": []}
    try:
        import ifcopenshell
    except ImportError:
        rep["issues"].append("ifcopenshell not installed; skipped deep ifc check")
        return rep
    try:
        model = ifcopenshell.open(path)
    except Exception as exc:
        rep["ok"] = False
        rep["issues"].append(f"corrupt/unreadable ifc: {exc}")
        return rep
    rep["schema"] = model.schema
    counts = {}
    for ent in model:
        k = ent.is_a()
        if k.startswith(("IfcBuilding", "IfcSite", "IfcProject", "IfcStorey", "IfcSpace", "IfcWall", "IfcColumn", "IfcSlab", "IfcFurniture", "IfcFlow", "IfcPipe", "IfcCable", "IfcDistribution", "IfcElement")):
            counts[k] = counts.get(k, 0) + 1
    rep["key_entity_counts"] = dict(sorted(counts.items(), key=lambda x: -x[1])[:20])
    rep["total_entities"] = len(list(model))
    try:
        import ifcopenshell.validate as ifc_val
        logger = ifc_val.json_logger()
        ifc_val.validate(model, logger, express_rules=True)
        if logger.statements:
            rep["ok"] = False
            rep["issues"].append(f"IFC express_rules validation failed ({len(logger.statements)} issue(s)): {str(logger.statements[:3])[:400]}")
        else:
            rep["express_rules_valid"] = True
    except Exception as exc:
        rep["issues"].append(f"note: express_rules validator skipped ({exc})")
    return rep


def audit_single(data, label, disk_path=None):
    ext = os.path.splitext(label)[1].lower()
    if len(data) == 0:
        return {"file": label, "type": ext or "empty", "ok": False, "issues": ["file is 0 bytes"]}
    if ext == ".xlsx":
        return audit_xlsx_bytes(data, label)
    if ext == ".docx":
        return audit_docx_bytes(data, label)
    if ext == ".pdf":
        return audit_pdf_bytes(data, label)
    if ext == ".dxf":
        return audit_dxf_bytes(data, label)
    if ext == ".ifc":
        if disk_path:
            return audit_ifc_file(disk_path, label)
        with tempfile.NamedTemporaryFile(suffix=".ifc", delete=False) as tf:
            tf.write(data)
            tpath = tf.name
        try:
            return audit_ifc_file(tpath, label)
        finally:
            os.unlink(tpath)
    if ext == ".json":
        try:
            obj = json.loads(data.decode("utf-8"))
            return {"file": label, "type": "json", "ok": True, "size": len(data), "kind": type(obj).__name__, "issues": []}
        except Exception as exc:
            return {"file": label, "type": "json", "ok": False, "issues": [f"invalid JSON: {exc}"]}
    if ext == ".csv":
        text = data.decode("utf-8", "replace")
        rows = list(csv.reader(io.StringIO(text)))
        widths = set(len(r) for r in rows if r)
        issues = []
        if len(widths) > 1:
            issues.append(f"WARNING inconsistent CSV column counts: {sorted(widths)[:6]}")
        return {"file": label, "type": "csv", "ok": len(rows) > 0, "rows": len(rows), "cols": max(widths) if widths else 0, "issues": issues}
    if ext == ".py":
        rep = {"file": label, "type": "py", "ok": True, "size": len(data), "issues": []}
        p = disk_path
        tmp = None
        if not p:
            tf = tempfile.NamedTemporaryFile(suffix=".py", delete=False)
            tf.write(data)
            tf.close()
            p = tmp = tf.name
        try:
            py_compile.compile(p, doraise=True)
        except Exception as exc:
            rep["ok"] = False
            rep["issues"].append(f"syntax error: {exc}")
        finally:
            if tmp:
                os.unlink(tmp)
        return rep
    if ext in (".md", ".txt", ".yaml", ".yml", ".xml", ".html", ".sec"):
        text = data.decode("utf-8", "replace")
        n_ph, ph_types = scan_text_placeholders(text)
        issues = [f"WARNING {n_ph} placeholder(s): {ph_types}"] if n_ph else []
        return {"file": label, "type": ext.lstrip("."), "ok": True, "chars": len(text), "lines": len(text.splitlines()), "issues": issues}
    return {"file": label, "type": ext or "bin", "ok": True, "size": len(data), "issues": []}


if not os.path.exists(TARGET):
    print(json.dumps({"ok": False, "error": f"path does not exist: {TARGET}"}, indent=2))
    sys.exit(0)

if os.path.isdir(TARGET):
    entries = []
    for dp, _, fns in os.walk(TARGET):
        for fn in sorted(fns):
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, TARGET)
            entries.append({"path": rel, "size": os.path.getsize(full)})
    print(json.dumps({"ok": len(entries) > 0, "type": "directory", "path": TARGET, "file_count": len(entries), "files": entries[:80]}, indent=2))
    sys.exit(0)

size = os.path.getsize(TARGET)
ext = os.path.splitext(TARGET)[1].lower()
if ext == ".zip":
    out = {"file": TARGET, "type": "zip", "size": size, "ok": True, "issues": [], "members": []}
    try:
        with zipfile.ZipFile(TARGET, "r") as zf:
            bad = zf.testzip()
            if bad:
                out["ok"] = False
                out["issues"].append(f"corrupt zip member CRC: {bad}")
            for info in zf.infolist():
                if info.is_dir():
                    continue
                mdata = zf.read(info.filename)
                mrep = audit_single(mdata, info.filename)
                mrep["size"] = info.file_size
                out["members"].append(mrep)
                if not mrep.get("ok"):
                    out["ok"] = False
                    out["issues"].append(f"member '{info.filename}' failed checks")
    except Exception as exc:
        out["ok"] = False
        out["issues"].append(f"corrupt/unreadable zip: {exc}")
    print(json.dumps(out, indent=2))
else:
    with open(TARGET, "rb") as f:
        data = f.read()
    rep = audit_single(data, TARGET, disk_path=TARGET)
    rep["size"] = size
    print(json.dumps(rep, indent=2))
'''


# ---------------------------------------------------------------------------
# 2. Citation & Constraint Register Precision Auditor
# ---------------------------------------------------------------------------
CITATION_AUDITOR_SCRIPT = r'''
import csv, io, json, os, re, sys, zipfile

REG_PATH = sys.argv[1]
CORPUS_DIR = sys.argv[2]

SUPERSEDED_RE = re.compile(
    r"\b(superseded|obsolete|void|do\s+not\s+use|replaced\s+by|archived|draft\s+only)\b",
    re.I,
)


def extract_text(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".txt", ".md", ".csv", ".json", ".xml", ".eml", ".sec", ".yaml", ".yml", ".py"):
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        if ext == ".pdf":
            try:
                import fitz
                doc = fitz.open(path)
                txt = "\n".join(p.get_text("text") or "" for p in doc)
                doc.close()
                return txt
            except ImportError:
                pass
            try:
                import pdfplumber
                with pdfplumber.open(path) as pdf:
                    return "\n".join(p.extract_text() or "" for p in pdf.pages)
            except Exception:
                return ""
        if ext == ".docx":
            import docx
            doc = docx.Document(path)
            parts = [p.text for p in doc.paragraphs]
            for tbl in doc.tables:
                for row in tbl.rows:
                    parts.append(" ".join(c.text for c in row.cells))
            return "\n".join(parts)
        if ext == ".xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
            parts = []
            for ws in wb.worksheets:
                parts.append(ws.title)
                for r in ws.iter_rows(values_only=True):
                    vals = [str(v) for v in r if v is not None]
                    if vals:
                        parts.append(" ".join(vals))
            return "\n".join(parts)
    except Exception:
        return ""
    return ""


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


# Index corpus files
corpus_files = []
for dp, _, fns in os.walk(CORPUS_DIR):
    for fn in sorted(fns):
        full = os.path.join(dp, fn)
        rel = os.path.relpath(full, CORPUS_DIR)
        corpus_files.append((rel, fn, full))

by_exact = {}
by_stem = {}
by_norm = {}
for rel, fn, full in corpus_files:
    by_exact[fn.lower()] = (rel, full)
    by_exact[rel.lower().replace("\\", "/")] = (rel, full)
    stem = os.path.splitext(fn)[0]
    by_stem[stem.lower()] = (rel, full)
    by_norm[norm(fn)] = (rel, full)
    by_norm[norm(stem)] = (rel, full)

text_cache = {}


def get_doc_text(full):
    if full not in text_cache:
        text_cache[full] = extract_text(full)
    return text_cache[full]


def match_doc(cited):
    c = (cited or "").strip()
    if not c:
        return None
    cl = c.lower().replace("\\", "/")
    if cl in by_exact:
        return by_exact[cl]
    base = os.path.basename(cl)
    if base in by_exact:
        return by_exact[base]
    stem = os.path.splitext(base)[0]
    if stem in by_stem:
        return by_stem[stem]
    cn = norm(c)
    if cn in by_norm:
        return by_norm[cn]
    # Substring match on normalized filename/stem
    for rel, fn, full in corpus_files:
        if cn and len(cn) >= 5 and (cn in norm(fn) or norm(os.path.splitext(fn)[0]) in cn):
            return (rel, full)
    return None


def load_register_rows(path):
    ext = os.path.splitext(path)[1].lower()
    raw = None
    inner = path
    if ext == ".zip":
        with zipfile.ZipFile(path, "r") as zf:
            cands = [n for n in zf.namelist() if "register" in n.lower() and n.lower().endswith((".xlsx", ".csv"))]
            if not cands:
                cands = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
            if not cands:
                return [], "no register xlsx/csv found inside zip"
            inner = cands[0]
            raw = zf.read(inner)
            ext = os.path.splitext(inner)[1].lower()
    else:
        with open(path, "rb") as f:
            raw = f.read()

    if ext == ".csv":
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8", "replace"))))
        if not rows:
            return [], None
        hdr = [h.strip().lower() for h in rows[0]]
        return [dict(zip(hdr, r)) for r in rows[1:] if any(str(x).strip() for x in r)], inner

    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
    ws = wb["Register"] if "Register" in wb.sheetnames else wb.worksheets[0]
    all_rows = list(ws.iter_rows(values_only=True))
    if not all_rows:
        return [], inner
    hdr = [str(h or "").strip().lower() for h in all_rows[0]]
    out = []
    for idx, r in enumerate(all_rows[1:], start=2):
        if not any(v is not None and str(v).strip() for v in r):
            continue
        d = {hdr[i]: ("" if i >= len(r) or r[i] is None else str(r[i]).strip()) for i in range(len(hdr))}
        d["_row"] = idx
        out.append(d)
    return out, inner


rows, source_name = load_register_rows(REG_PATH)
if isinstance(source_name, str) and not rows and "no register" in source_name:
    print(json.dumps({"ok": False, "error": source_name}, indent=2))
    sys.exit(0)

doc_col = None
clause_col = None
if rows:
    keys = [k for k in rows[0].keys() if not k.startswith("_")]
    for k in keys:
        if any(w in k for w in ("doc", "source", "file", "ref", "standard")):
            doc_col = doc_col or k
        if any(w in k for w in ("clause", "section", "sec", "article", "table", "page")):
            clause_col = clause_col or k

verified = 0
flagged = []
for i, row in enumerate(rows, start=1):
    rnum = row.get("_row", i + 1)
    doc_val = row.get(doc_col, "") if doc_col else ""
    clause_val = row.get(clause_col, "") if clause_col else ""
    matched = match_doc(doc_val)
    if not matched:
        flagged.append({"row": rnum, "issue": "MISSING_DOC", "document": doc_val, "clause": clause_val})
        continue
    rel, full = matched
    txt = get_doc_text(full)
    # Check superseded markers in filename or top header
    if SUPERSEDED_RE.search(rel) or SUPERSEDED_RE.search(txt[:2500]):
        flagged.append({"row": rnum, "issue": "POTENTIALLY_SUPERSEDED", "document": doc_val, "matched_file": rel, "clause": clause_val})
        continue
    # Check clause tokens against document text
    if clause_val and txt:
        # Extract section-like tokens e.g. 4.2.1, Table 3-1, Section 2.4, §5.1
        tokens = re.findall(r"[A-Za-z]?\d+(?:[.\-]\d+)+|\bTable\s+[\w.\-]+|\bSection\s+[\w.\-]+|\bClause\s+[\w.\-]+|\bFig(?:ure)?\.?\s+[\w.\-]+", clause_val, re.I)
        if not tokens:
            tokens = [t.strip() for t in re.split(r"[,;/]+", clause_val) if len(t.strip()) >= 2]
        missing_toks = []
        txt_lower = txt.lower()
        for tok in tokens[:5]:
            # Allow flexible whitespace
            pat = re.sub(r"\s+", r"\\s+", re.escape(tok.lower()))
            if not re.search(pat, txt_lower):
                # Try numeric part alone if "Section 4.2" -> "4.2"
                num = re.search(r"\d+(?:[.\-]\d+)+", tok)
                if not (num and num.group(0) in txt_lower):
                    missing_toks.append(tok)
        if missing_toks:
            flagged.append({
                "row": rnum,
                "issue": "CLAUSE_NOT_FOUND",
                "document": doc_val,
                "matched_file": rel,
                "clause": clause_val,
                "missing_tokens": missing_toks,
            })
            continue
    verified += 1

total = len(rows)
est_precision = round(verified / total, 4) if total else 0.0
print(json.dumps({
    "ok": total > 0 and est_precision >= 0.85,
    "register": source_name,
    "corpus_files_indexed": len(corpus_files),
    "detected_columns": {"document": doc_col, "clause": clause_col},
    "total_rows": total,
    "verified_rows": verified,
    "flagged_rows": len(flagged),
    "estimated_precision": est_precision,
    "flagged_details": flagged[:40],
}, indent=2))
'''


# ---------------------------------------------------------------------------
# 3. Multi-Format Corpus Searcher (PDF, DOCX, XLSX, CSV, EML, TXT, MD, SEC)
# ---------------------------------------------------------------------------
CORPUS_SEARCH_SCRIPT = r'''
import json, os, re, sys

DIR = sys.argv[1]
QUERY = sys.argv[2]
EXT_ARG = sys.argv[3] if len(sys.argv) > 3 else ""
MAX_HITS = int(sys.argv[4]) if len(sys.argv) > 4 else 25

ALLOWED = set(e.strip().lower() for e in EXT_ARG.split(",") if e.strip()) if EXT_ARG else {
    ".pdf", ".docx", ".xlsx", ".csv", ".txt", ".md", ".json", ".xml", ".eml", ".sec", ".yaml", ".yml", ".py"
}

try:
    RX = re.compile(QUERY, re.I)
except re.error:
    RX = re.compile(re.escape(QUERY), re.I)

hits = []
files_scanned = 0


def add_hit(rel, loc, text, m):
    s = max(0, m.start() - 100)
    e = min(len(text), m.end() + 140)
    snip = re.sub(r"\s+", " ", text[s:e]).strip()
    hits.append({"file": rel, "loc": loc, "snippet": snip})


for dp, dirs, fns in os.walk(DIR):
    dirs[:] = [d for d in sorted(dirs) if d not in (".git", "__pycache__", "node_modules", ".venv")]
    for fn in sorted(fns):
        if len(hits) >= MAX_HITS:
            break
        ext = os.path.splitext(fn)[1].lower()
        if ext not in ALLOWED:
            continue
        full = os.path.join(dp, fn)
        rel = os.path.relpath(full, DIR)
        files_scanned += 1
        try:
            if ext in (".txt", ".md", ".csv", ".json", ".xml", ".eml", ".sec", ".yaml", ".yml", ".py"):
                with open(full, "r", encoding="utf-8", errors="replace") as f:
                    for ln, line in enumerate(f, start=1):
                        m = RX.search(line)
                        if m:
                            add_hit(rel, f"line {ln}", line, m)
                            if len(hits) >= MAX_HITS:
                                break
            elif ext == ".pdf":
                try:
                    import fitz
                    doc = fitz.open(full)
                    for pi, page in enumerate(doc, start=1):
                        txt = page.get_text("text") or ""
                        m = RX.search(txt)
                        if m:
                            add_hit(rel, f"p.{pi}/{len(doc)}", txt, m)
                            if len(hits) >= MAX_HITS:
                                break
                    doc.close()
                except ImportError:
                    import pdfplumber
                    with pdfplumber.open(full) as pdf:
                        for pi, page in enumerate(pdf.pages, start=1):
                            txt = page.extract_text() or ""
                            m = RX.search(txt)
                            if m:
                                add_hit(rel, f"p.{pi}/{len(pdf.pages)}", txt, m)
                                if len(hits) >= MAX_HITS:
                                    break
            elif ext == ".docx":
                import docx
                doc = docx.Document(full)
                for pi, p in enumerate(doc.paragraphs, start=1):
                    m = RX.search(p.text)
                    if m:
                        add_hit(rel, f"para {pi}", p.text, m)
                        if len(hits) >= MAX_HITS:
                            break
                if len(hits) < MAX_HITS:
                    for ti, tbl in enumerate(doc.tables, start=1):
                        for ri, row in enumerate(tbl.rows, start=1):
                            line = " | ".join(c.text.strip() for c in row.cells)
                            m = RX.search(line)
                            if m:
                                add_hit(rel, f"table {ti} row {ri}", line, m)
                                if len(hits) >= MAX_HITS:
                                    break
                        if len(hits) >= MAX_HITS:
                            break
            elif ext == ".xlsx":
                import openpyxl
                wb = openpyxl.load_workbook(full, data_only=True, read_only=True)
                for ws in wb.worksheets:
                    for ri, row in enumerate(ws.iter_rows(values_only=True), start=1):
                        line = " | ".join(str(v) for v in row if v is not None)
                        if not line:
                            continue
                        m = RX.search(line)
                        if m:
                            add_hit(rel, f"sheet '{ws.title}' row {ri}", line, m)
                            if len(hits) >= MAX_HITS:
                                break
                    if len(hits) >= MAX_HITS:
                        break
        except Exception:
            continue
    if len(hits) >= MAX_HITS:
        break

print(json.dumps({
    "query": QUERY,
    "directory": DIR,
    "files_scanned": files_scanned,
    "hit_count": len(hits),
    "hits": hits,
}, indent=2))
'''
