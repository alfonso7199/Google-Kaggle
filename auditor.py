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
# Optional: directory searched for deliverable templates/schemas (the task workdir).
TEMPLATE_ROOT = sys.argv[2] if len(sys.argv) > 2 else ""
EXCEL_ERRS =("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")
PLACEHOLDER_RE = re.compile(r"\b(TODO|TBD|FIXME|XXX|PLACEHOLDER)\b|\[INSERT\b", re.I)


def scan_text_placeholders(text):
    hits = PLACEHOLDER_RE.findall(text or "")
    return len(hits), sorted(set(h.upper() for h in hits))[:6]


def audit_xlsx_bytes(data, label):
    rep = {"file": label, "type": "xlsx", "ok": True, "issues": [], "sheets": {}}
    try:
        import openpyxl
    except ImportError:
        rep["issues"].append("note: openpyxl not installed in container; skipped deep xlsx check")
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
        rep["issues"].append("note: python-docx not installed; skipped deep docx check")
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
            rep["issues"].append("note: no fitz/pdfplumber installed; verified %PDF- header only")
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
        rep["issues"].append("note: ezdxf not installed; skipped deep dxf check")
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


# ---------------------------------------------------------------------------
# STEP (ISO-10303-21) reader and IFC model checks in pure Python. Task
# containers do not always ship ifcopenshell, and a hand-written IFC that
# ifcopenshell would reject is exactly the file that needs checking.
# Geometry checks use axis-aligned bounding boxes: exact for the box- and
# cylinder-shaped extrusions MEP routing produces, conservative otherwise.
# ---------------------------------------------------------------------------
STEP_MAX_BYTES = 80 * 1024 * 1024
CLASH_TOL_M = 0.002        # interpenetration that counts as a hard clash
CONNECT_TOL_M = 0.010      # gap that still counts as a joint
CONTACT_TOL_M = 0.001      # equipment closer than this to structure touches it
GIANT_ELEMENT_M = 2000.0   # no building element is 2 km long: unit/scale error

# Attribute counts of common IFC4 / IFC4X3 entities (checked for IFC4* files).
IFC4_ARITY = {
    "IFCPROJECT": 9, "IFCSITE": 14, "IFCBUILDING": 12, "IFCBUILDINGSTOREY": 10,
    "IFCSPACE": 11, "IFCWALL": 9, "IFCWALLSTANDARDCASE": 9, "IFCSLAB": 9,
    "IFCBEAM": 9, "IFCCOLUMN": 9, "IFCMEMBER": 9, "IFCPLATE": 9, "IFCFOOTING": 9,
    "IFCROOF": 9, "IFCCOVERING": 9, "IFCRAILING": 9, "IFCSTAIR": 9, "IFCRAMP": 9,
    "IFCBUILDINGELEMENTPROXY": 9, "IFCFURNITURE": 9, "IFCOPENINGELEMENT": 9,
    "IFCCABLECARRIERSEGMENT": 9, "IFCPIPESEGMENT": 9, "IFCDUCTSEGMENT": 9,
    "IFCCABLESEGMENT": 9, "IFCCABLECARRIERFITTING": 9, "IFCPIPEFITTING": 9,
    "IFCDUCTFITTING": 9, "IFCCABLEFITTING": 9, "IFCUNITARYEQUIPMENT": 9,
    "IFCFLOWSEGMENT": 8, "IFCFLOWFITTING": 8, "IFCFLOWTERMINAL": 8,
    "IFCDOOR": 13, "IFCWINDOW": 13, "IFCPILE": 10, "IFCELEMENTASSEMBLY": 10,
    "IFCRELAGGREGATES": 6, "IFCRELCONTAINEDINSPATIALSTRUCTURE": 6,
    "IFCRELDEFINESBYPROPERTIES": 6, "IFCPROPERTYSET": 5,
    "IFCPROPERTYSINGLEVALUE": 4, "IFCLOCALPLACEMENT": 2,
    "IFCAXIS2PLACEMENT3D": 3, "IFCAXIS2PLACEMENT2D": 2, "IFCCARTESIANPOINT": 1,
    "IFCDIRECTION": 1, "IFCEXTRUDEDAREASOLID": 4, "IFCRECTANGLEPROFILEDEF": 5,
    "IFCCIRCLEPROFILEDEF": 4, "IFCARBITRARYCLOSEDPROFILEDEF": 3,
    "IFCSHAPEREPRESENTATION": 4, "IFCPRODUCTDEFINITIONSHAPE": 3, "IFCSIUNIT": 4,
    "IFCUNITASSIGNMENT": 1, "IFCGEOMETRICREPRESENTATIONCONTEXT": 6,
    "IFCPOLYLINE": 1,
}
# IfcElement subtypes whose 8th attribute is Tag and 9th is PredefinedType.
TAG_THEN_PREDEFINED = {
    k for k, v in IFC4_ARITY.items() if v == 9 and k not in (
        "IFCPROJECT", "IFCRELAGGREGATES")
} - {"IFCSPACE"}
NON_PHYSICAL = {
    "IFCSPACE", "IFCOPENINGELEMENT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY",
    "IFCANNOTATION", "IFCGRID", "IFCVIRTUALELEMENT", "IFCSPATIALZONE", "IFCZONE",
    "IFCELEMENTASSEMBLY", "IFCPROJECT", "IFCEXTERNALSPATIALELEMENT", "IFCFACILITY",
    "IFCFACILITYPART", "IFCPROXY",
}
FLOW_FAMILY = {
    "IFCCABLECARRIERSEGMENT": "cable carrier", "IFCCABLECARRIERFITTING": "cable carrier",
    "IFCPIPESEGMENT": "pipe", "IFCPIPEFITTING": "pipe", "IFCDUCTSEGMENT": "duct",
    "IFCDUCTFITTING": "duct", "IFCCABLESEGMENT": "cable", "IFCCABLEFITTING": "cable",
    "IFCFLOWSEGMENT": "flow", "IFCFLOWFITTING": "flow",
}
MEP_RE = re.compile(
    r"^IFC(FLOW|CABLE|PIPE|DUCT|AIRTERMINAL|FIRESUPPRESSION|VALVE|PUMP|FAN|DAMPER|"
    r"TANK|CHILLER|COOLINGTOWER|BOILER|TRANSFORMER|ELECTRIC|JUNCTIONBOX|LIGHTFIXTURE|"
    r"OUTLET|SANITARYTERMINAL|UNITARYEQUIPMENT|SPACEHEATER|COIL|COMPRESSOR|CONDENSER|"
    r"HEATEXCHANGER|HUMIDIFIER|SWITCHINGDEVICE|PROTECTIVEDEVICE|DISTRIBUTION|"
    r"ENERGYCONVERSION|EVAPORAT|MOTORCONNECTION)")
# Routed services modelled with generic classes (e.g. IfcBuildingElementProxy
# with ObjectType "Tray") are recognised by their ObjectType.
ROUTE_WORD_RE = re.compile(
    r"(tray|busway|bus ?duct|busbar|pipe|piping|\bchw|\bhhw|duct|conduit|cable ?(ladder|basket|run|route)|"
    r"raceway|trunking)", re.I)
# Architectural families that borrow service words ("Rod / Cable" railing
# infill, "Pipe Rail") are not routed services.
NON_ROUTE_RE = re.compile(r"(rail|stair|\brod\b|baluster|guard|fence|furniture|ceiling)", re.I)
SUPPORT_RE = re.compile(r"(support|hanger|bracket|anchor|sleeve|strut|clamp)", re.I)
# Equipment modelled as IfcBuildingElementProxy is recognised by its name or
# ObjectType: two pieces of equipment cannot share space, so overlaps between
# them count (the v6 data-hall model had CRAHs inside CRAHs and racks inside
# PDUs, all proxies, and the grader counted 120 clashes the gates missed).
EQUIP_WORD_RE = re.compile(
    r"(rack|cabinet|\bcrah|\bcrac\b|\bpdu|\bups\b|\brpp\b|chiller|generator|genset|"
    r"transformer|switchgear|switchboard|\bahu\b|air ?handl|\bfcu\b|pump|tank|battery|"
    r"boiler|cooling ?tower|condenser|equipment)", re.I)
# Short vertical connectors modelled as proxies ("DROP-T-B", ObjectType "Drop")
# are solids like any route: they may not run into containment, equipment or
# other services (the v6gates4 data hall had drops through the containment
# roof that no gate checked). They are not routes for connectivity.
DROP_RE = re.compile(r"\b(drops?|risers?|tap[ -]?offs?)\b", re.I)
# Chilled-water pipes carry insulation, and a clash check counts it: their
# boxes grow by this much across the run (not along it, where they connect).
CHW_RE = re.compile(r"(\bchw|chilled)", re.I)
INSULATION_M = 0.0254
# Equipment and furniture (racks, cabinets) may not touch or enter a column or
# beam. Walls are left out: wall-hung cabinets sit flush on them in real models.
FURNITURE = {"IFCFURNITURE", "IFCFURNISHINGELEMENT", "IFCSYSTEMFURNITUREELEMENT"}
STRUCTURE = {"IFCCOLUMN", "IFCCOLUMNSTANDARDCASE", "IFCBEAM", "IFCBEAMSTANDARDCASE", "IFCMEMBER",
             "IFCPILE", "IFCFOOTING"}
TINY_MODEL_M = 0.5         # a building model whose extents fit in 0.5 m has a unit error
SKIP_REPRESENTATIONS = {
    "axis", "footprint", "annotation", "plan", "profile", "clearance", "lighting",
    "reference", "surface",
}
IDENT = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

# Typed references. A hand-written STEP file whose attributes are shifted by
# one keeps the right count but points ObjectPlacement, Representation or
# RelatingStructure at the wrong kind of entity; IFC readers then reject the
# element ("cannot be cast"). Attribute positions below are the same in IFC2X3,
# IFC4 and IFC4X3.
PLACEMENTS = {"IFCLOCALPLACEMENT", "IFCGRIDPLACEMENT", "IFCLINEARPLACEMENT"}
PRODUCT_REPS = {"IFCPRODUCTDEFINITIONSHAPE", "IFCMATERIALDEFINITIONREPRESENTATION"}
AXIS2 = {"IFCAXIS2PLACEMENT3D", "IFCAXIS2PLACEMENT2D", "IFCAXIS2PLACEMENTLINEAR"}
POINTS = {"IFCCARTESIANPOINT", "IFCPOINTBYDISTANCEEXPRESSION", "IFCPOINTONCURVE", "IFCPOINTONSURFACE"}
SPATIAL = {
    "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY", "IFCSPACE", "IFCSPATIALZONE",
    "IFCEXTERNALSPATIALELEMENT", "IFCFACILITY", "IFCFACILITYPART", "IFCFACILITYPARTCOMMON",
    "IFCBRIDGE", "IFCBRIDGEPART", "IFCROAD", "IFCROADPART", "IFCRAILWAY", "IFCRAILWAYPART",
    "IFCMARINEFACILITY", "IFCMARINEPART", "IFCTUNNEL", "IFCTUNNELPART",
}
CONTEXTS = {"IFCGEOMETRICREPRESENTATIONCONTEXT", "IFCGEOMETRICREPRESENTATIONSUBCONTEXT",
            "IFCREPRESENTATIONCONTEXT"}
REPRESENTATIONS = {"IFCSHAPEREPRESENTATION", "IFCTOPOLOGYREPRESENTATION"}
PROPERTIES = {
    "IFCPROPERTYSINGLEVALUE", "IFCPROPERTYENUMERATEDVALUE", "IFCPROPERTYBOUNDEDVALUE",
    "IFCPROPERTYLISTVALUE", "IFCPROPERTYREFERENCEVALUE", "IFCPROPERTYTABLEVALUE",
    "IFCCOMPLEXPROPERTY",
}
# Entities that can never be an object in a relationship (geometry, placement,
# representation, property, unit, presentation, actor data).
NOT_OBJECT_RE = re.compile(
    r"^IFC(\w*PROFILEDEF|CARTESIAN|DIRECTION|VECTOR|AXIS[12]PLACEMENT|LOCALPLACEMENT|GRIDPLACEMENT|LINEARPLACEMENT|"
    r"SHAPEREPRESENTATION|TOPOLOGYREPRESENTATION|PRODUCTDEFINITIONSHAPE|EXTRUDEDAREASOLID|"
    r"REVOLVEDAREASOLID|POLYLINE|INDEXEDPOLYCURVE|POLYLOOP|FACE|CLOSEDSHELL|OPENSHELL|"
    r"FACETEDBREP|MAPPEDITEM|REPRESENTATIONMAP|PROPERTY(SINGLE|ENUMERATED|BOUNDED|LIST|REFERENCE|TABLE)|"
    r"COMPLEXPROPERTY|SIUNIT|CONVERSIONBASEDUNIT|DERIVEDUNIT|UNITASSIGNMENT|MEASUREWITHUNIT|"
    r"DIMENSIONALEXPONENTS|GEOMETRICREPRESENTATION|STYLEDITEM|SURFACESTYLE|COLOURRGB|PRESENTATION|"
    r"OWNERHISTORY|PERSON|ORGANIZATION|APPLICATION|BOOLEANCLIPPINGRESULT|BOOLEANRESULT|HALFSPACESOLID|"
    r"POLYGONALBOUNDEDHALFSPACE|PLANE|CIRCLE|ELLIPSE|TRIMMEDCURVE|COMPOSITECURVE|LINE|"
    r"TRIANGULATEDFACESET|POLYGONALFACESET|INDEXEDPOLYGONALFACE|CARTESIANPOINTLIST)")
# What can never be a representation item.
NOT_ITEM_RE = re.compile(
    r"^IFC(LOCALPLACEMENT|GRIDPLACEMENT|LINEARPLACEMENT|SHAPEREPRESENTATION|TOPOLOGYREPRESENTATION|"
    r"PRODUCTDEFINITIONSHAPE|PROPERTY|COMPLEXPROPERTY|SIUNIT|UNITASSIGNMENT|GEOMETRICREPRESENTATION|"
    r"OWNERHISTORY|REL[A-Z]|BUILDING|SITE$|PROJECT$)")


def _is_pset_def(name):
    return name in ("IFCPROPERTYSET", "IFCELEMENTQUANTITY") or name.endswith("PROPERTIES")


# (entity, attribute index, attribute name, accepts, required, is_list)
# accepts: a set of entity names, or a predicate on the target entity name.
_PRODUCT_SLOTS = (
    (5, "ObjectPlacement", PLACEMENTS, False, False),
    (6, "Representation", PRODUCT_REPS, False, False),
)
TYPED_SLOTS = {
    "IFCLOCALPLACEMENT": ((0, "PlacementRelTo", PLACEMENTS, False, False),
                          (1, "RelativePlacement", AXIS2, True, False)),
    "IFCAXIS2PLACEMENT3D": ((0, "Location", POINTS, True, False),
                            (1, "Axis", {"IFCDIRECTION"}, False, False),
                            (2, "RefDirection", {"IFCDIRECTION"}, False, False)),
    "IFCPRODUCTDEFINITIONSHAPE": ((2, "Representations", REPRESENTATIONS, True, True),),
    "IFCSHAPEREPRESENTATION": ((0, "ContextOfItems", CONTEXTS, True, False),
                               (3, "Items", lambda n: not NOT_ITEM_RE.match(n), True, True)),
    "IFCEXTRUDEDAREASOLID": ((0, "SweptArea", lambda n: "PROFILEDEF" in n, True, False),
                             (1, "Position", {"IFCAXIS2PLACEMENT3D"}, False, False),
                             (2, "ExtrudedDirection", {"IFCDIRECTION"}, True, False)),
    "IFCRELAGGREGATES": ((4, "RelatingObject", lambda n: not NOT_OBJECT_RE.match(n), True, False),
                         (5, "RelatedObjects", lambda n: not NOT_OBJECT_RE.match(n), True, True)),
    "IFCRELNESTS": ((4, "RelatingObject", lambda n: not NOT_OBJECT_RE.match(n), True, False),
                    (5, "RelatedObjects", lambda n: not NOT_OBJECT_RE.match(n), True, True)),
    "IFCRELCONTAINEDINSPATIALSTRUCTURE": (
        (4, "RelatedElements", lambda n: not NOT_OBJECT_RE.match(n), True, True),
        (5, "RelatingStructure", SPATIAL, True, False)),
    "IFCRELDEFINESBYPROPERTIES": (
        (4, "RelatedObjects", lambda n: not NOT_OBJECT_RE.match(n), True, True),
        (5, "RelatingPropertyDefinition", _is_pset_def, True, False)),
    "IFCPROPERTYSET": ((4, "HasProperties", PROPERTIES, True, True),),
    "IFCPROJECT": ((7, "RepresentationContexts", CONTEXTS, False, True),
                   (8, "UnitsInContext", {"IFCUNITASSIGNMENT"}, False, False)),
}
# IfcProduct subtypes (ObjectPlacement at 5, Representation at 6).
PRODUCT_NAMES = (SPATIAL | {
    k for k in IFC4_ARITY if not NOT_OBJECT_RE.match(k) and not k.startswith(("IFCREL", "IFCPROPERTY"))
    and k not in ("IFCPROJECT",)} | {
    "IFCFURNISHINGELEMENT", "IFCSYSTEMFURNITUREELEMENT", "IFCTRANSPORTELEMENT", "IFCCURTAINWALL",
    "IFCCHIMNEY", "IFCSHADINGDEVICE", "IFCBUILDINGELEMENTPART", "IFCDISCRETEACCESSORY", "IFCFASTENER",
    "IFCMECHANICALFASTENER", "IFCREINFORCINGBAR", "IFCREINFORCINGMESH", "IFCTENDON",
    "IFCGEOGRAPHICELEMENT", "IFCCIVILELEMENT", "IFCPROJECTIONELEMENT", "IFCVOIDINGFEATURE",
    "IFCSURFACEFEATURE", "IFCANNOTATION", "IFCGRID", "IFCVIRTUALELEMENT", "IFCDISTRIBUTIONPORT",
    "IFCWALLELEMENTEDCASE", "IFCSLABSTANDARDCASE", "IFCSLABELEMENTEDCASE", "IFCBEAMSTANDARDCASE",
    "IFCCOLUMNSTANDARDCASE", "IFCMEMBERSTANDARDCASE", "IFCPLATESTANDARDCASE", "IFCDOORSTANDARDCASE",
    "IFCWINDOWSTANDARDCASE", "IFCOPENINGSTANDARDCASE", "IFCEARTHWORKSFILL", "IFCEARTHWORKSCUT",
    "IFCPAVEMENT", "IFCCOURSE", "IFCKERB", "IFCSIGN", "IFCSIGNAL", "IFCRAIL", "IFCTRACKELEMENT",
    "IFCBEARING", "IFCDEEPFOUNDATION", "IFCCAISSONFOUNDATION", "IFCGEOTECHNICALSTRATUM",
    "IFCALIGNMENT", "IFCREFERENT", "IFCVEHICLE", "IFCMOBILETELECOMMUNICATIONSAPPLIANCE",
})
ROOTED_NAMES = PRODUCT_NAMES | set(TYPED_SLOTS) - {
    "IFCLOCALPLACEMENT", "IFCAXIS2PLACEMENT3D", "IFCPRODUCTDEFINITIONSHAPE",
    "IFCSHAPEREPRESENTATION", "IFCEXTRUDEDAREASOLID"}
# 22 base-64 digits encoding a 128-bit number, so the first digit is 0-3.
GUID_RE = re.compile(r"^[0-3][0-9A-Za-z_$]{21}$")


class StepSyntaxError(Exception):
    pass


_NUM_RE = re.compile(r"[+-]?(?:\d+\.?\d*(?:[Ee][+-]?\d+)?|\.\d+(?:[Ee][+-]?\d+)?)")
_ENUM_RE = re.compile(r"\.([A-Za-z_][A-Za-z0-9_]*)\.")
_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_REF_RE = re.compile(r"#(\d+)")
_ENT_RE = re.compile(r"#(\d+)\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(")


def _strip_step_comments(text):
    out, i, n, in_str, start = [], 0, len(text), False, 0
    while i < n:
        c = text[i]
        if in_str:
            if c == "'":
                if i + 1 < n and text[i + 1] == "'":
                    i += 2
                    continue
                in_str = False
        elif c == "'":
            in_str = True
        elif c == "/" and i + 1 < n and text[i + 1] == "*":
            out.append(text[start:i])
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            start = i
            continue
        i += 1
    out.append(text[start:])
    return "".join(out)


def _step_statements(text):
    stmts, i, n, in_str, start = [], 0, len(text), False, 0
    while i < n:
        c = text[i]
        if in_str:
            if c == "'":
                if i + 1 < n and text[i + 1] == "'":
                    i += 2
                    continue
                in_str = False
        elif c == "'":
            in_str = True
        elif c == ";":
            stmts.append(text[start:i].strip())
            start = i + 1
        i += 1
    return stmts, text[start:].strip(), in_str


def _parse_list(s, pos):
    vals, expect, n = [], True, len(s)
    while True:
        while pos < n and s[pos] in " \t\r\n":
            pos += 1
        if pos >= n:
            raise StepSyntaxError("unclosed parenthesis")
        c = s[pos]
        if c == ")":
            if expect and vals:
                raise StepSyntaxError("empty parameter before ')' (trailing comma)")
            return vals, pos + 1
        if not expect:
            if c == ",":
                expect = True
                pos += 1
                continue
            raise StepSyntaxError("unexpected %r after a parameter (missing comma?)" % s[pos:pos + 14])
        if c == ",":
            raise StepSyntaxError("empty parameter (two commas in a row)")
        val, pos = _parse_value(s, pos)
        vals.append(val)
        expect = False


def _parse_value(s, pos):
    c, n = s[pos], len(s)
    if c == "'":
        i, buf = pos + 1, []
        while i < n:
            if s[i] == "'":
                if i + 1 < n and s[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                return ("S", "".join(buf)), i + 1
            buf.append(s[i])
            i += 1
        raise StepSyntaxError("unterminated string")
    if c == "#":
        m = _REF_RE.match(s, pos)
        if not m:
            raise StepSyntaxError("bad reference %r" % s[pos:pos + 10])
        return ("R", int(m.group(1))), m.end()
    if c == "$":
        return None, pos + 1
    if c == "*":
        return ("*",), pos + 1
    if c == "(":
        vals, p = _parse_list(s, pos + 1)
        return ("L", vals), p
    if c == ".":
        m = _ENUM_RE.match(s, pos)
        if m:
            return ("E", m.group(1).upper()), m.end()
        m = _NUM_RE.match(s, pos)
        if m:
            return float(m.group(0)), m.end()
        raise StepSyntaxError("bad enumeration %r" % s[pos:pos + 14])
    if c in "+-0123456789":
        m = _NUM_RE.match(s, pos)
        if not m:
            raise StepSyntaxError("bad number %r" % s[pos:pos + 14])
        txt = m.group(0)
        try:
            return (float(txt) if any(ch in txt for ch in ".eE") else int(txt)), m.end()
        except ValueError:
            raise StepSyntaxError("bad number %r" % txt)
    if c == '"':
        j = s.find('"', pos + 1)
        if j < 0:
            raise StepSyntaxError("unterminated binary literal")
        return ("B", s[pos + 1:j]), j + 1
    if c.isalpha() or c == "_":
        m = _NAME_RE.match(s, pos)
        p = m.end()
        while p < n and s[p] in " \t\r\n":
            p += 1
        if p < n and s[p] == "(":
            vals, p2 = _parse_list(s, p + 1)
            return ("T", m.group(0).upper(), vals), p2
        raise StepSyntaxError("bare word %r outside a string" % m.group(0))
    if c == "\\":
        raise StepSyntaxError("backslash %r outside a string literal" % s[pos:pos + 4])
    raise StepSyntaxError("unexpected character %r" % s[pos:pos + 10])


def _ref(v):
    return v[1] if isinstance(v, tuple) and v and v[0] == "R" else None


def _lst(v):
    return v[1] if isinstance(v, tuple) and v and v[0] == "L" else []


def _str(v):
    return v[1] if isinstance(v, tuple) and v and v[0] == "S" else None


def _enum(v):
    return v[1] if isinstance(v, tuple) and v and v[0] == "E" else None


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, tuple) and v and v[0] == "T" and v[2]:
        return _num(v[2][0])
    return None


def _walk_refs(v, out):
    if isinstance(v, tuple) and v:
        if v[0] == "R":
            out.append(v[1])
        elif v[0] == "L":
            for x in v[1]:
                _walk_refs(x, out)
        elif v[0] == "T":
            for x in v[2]:
                _walk_refs(x, out)
    elif isinstance(v, list):
        for x in v:
            _walk_refs(x, out)


def step_read(text):
    """Parses a STEP file into {id: (TYPE, args or None)} plus syntax errors."""
    text = _strip_step_comments(text.lstrip("﻿"))
    stmts, tail, open_str = _step_statements(text)
    ents, errors, dups, keywords, schema = {}, [], [], [], []
    section, outside = None, 0
    for st in stmts:
        if not st:
            continue
        if st.startswith("#"):
            if section != "DATA":
                outside += 1
            m = _ENT_RE.match(st)
            if not m:
                errors.append("cannot read instance %r" % st[:60])
                continue
            eid, name = int(m.group(1)), m.group(2).upper()
            if eid in ents:
                dups.append(eid)
            try:
                vals, p = _parse_list(st, m.end())
                rest = st[p:].strip()
                if rest:
                    raise StepSyntaxError("text after the closing parenthesis: %r" % rest[:20])
            except StepSyntaxError as exc:
                errors.append("#%d=%s: %s" % (eid, name, exc))
                ents[eid] = (name, None)
                continue
            ents[eid] = (name, vals)
        else:
            word = st.split("(")[0].strip().upper()
            keywords.append(word)
            if word in ("HEADER", "DATA"):
                section = word
            elif word == "ENDSEC":
                section = None
            elif word == "FILE_SCHEMA":
                schema = [x.upper() for x in re.findall(r"'([^']+)'", st)]
    structure = []
    if not keywords or keywords[0] != "ISO-10303-21":
        structure.append("file does not start with 'ISO-10303-21;'")
    for kw in ("HEADER", "DATA", "ENDSEC"):
        if kw not in keywords:
            structure.append("missing '%s;'" % kw)
    if "END-ISO-10303-21" not in keywords:
        structure.append("missing 'END-ISO-10303-21;' terminator")
    if outside:
        structure.append("%d entity instance(s) outside a DATA section" % outside)
    if open_str:
        structure.append("unterminated string literal")
    if tail:
        structure.append("text after the last ';': %r" % tail[:30])
    return {"ents": ents, "errors": errors, "dups": dups, "structure": structure, "schema": schema}


def _vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vmul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(v):
    if v is None:
        return None
    n = math.sqrt(_dot(v, v))
    return (v[0] / n, v[1] / n, v[2] / n) if n > 1e-12 else None


def _apply(F, p):
    o, X, Y, Z = F
    return (o[0] + X[0] * p[0] + Y[0] * p[1] + Z[0] * p[2],
            o[1] + X[1] * p[0] + Y[1] * p[1] + Z[1] * p[2],
            o[2] + X[2] * p[0] + Y[2] * p[1] + Z[2] * p[2])


def _compose(F, G):
    o, X, Y, Z = G
    lin = lambda v: _vadd(_vadd(_vmul(F[1], v[0]), _vmul(F[2], v[1])), _vmul(F[3], v[2]))
    return (_apply(F, o), lin(X), lin(Y), lin(Z))


def _inverse(F):
    o, X, Y, Z = F  # orthonormal frames only
    no = (-_dot(X, o), -_dot(Y, o), -_dot(Z, o))
    return (no, (X[0], Y[0], Z[0]), (X[1], Y[1], Z[1]), (X[2], Y[2], Z[2]))


class StepModel:
    def __init__(self, ents):
        self.e = ents
        self._pl = {}

    def get(self, rid):
        return self.e.get(rid, (None, None)) if rid is not None else (None, None)

    def coords(self, rid):
        name, a = self.get(rid)
        if name in ("IFCCARTESIANPOINT", "IFCDIRECTION") and a:
            vals = [_num(x) for x in _lst(a[0])]
            if vals and all(x is not None for x in vals):
                return tuple((vals + [0.0, 0.0])[:3])
        return None

    def frame(self, rid):
        name, a = self.get(rid)
        if not a:
            return IDENT
        o = self.coords(_ref(a[0])) or (0.0, 0.0, 0.0)
        if name == "IFCAXIS2PLACEMENT3D" and len(a) >= 3:
            z = _unit(self.coords(_ref(a[1])) or (0.0, 0.0, 1.0)) or (0.0, 0.0, 1.0)
            x0 = self.coords(_ref(a[2])) or (1.0, 0.0, 0.0)
        elif name == "IFCAXIS2PLACEMENT2D":
            z = (0.0, 0.0, 1.0)
            x0 = self.coords(_ref(a[1])) if len(a) > 1 else None
            x0 = x0 or (1.0, 0.0, 0.0)
        else:
            return IDENT
        x = _unit(_vadd(x0, _vmul(z, -_dot(x0, z))))
        if x is None:
            x = _unit(_cross((0.0, 1.0, 0.0) if abs(z[1]) < 0.9 else (1.0, 0.0, 0.0), z))
        return (o, x, _cross(z, x), z)

    def placement(self, rid, depth=0):
        if rid is None or depth > 60:
            return IDENT
        if rid in self._pl:
            return self._pl[rid]
        name, a = self.get(rid)
        if name == "IFCLOCALPLACEMENT" and a and len(a) >= 2:
            base = self.placement(_ref(a[0]), depth + 1) if _ref(a[0]) else IDENT
            f = _compose(base, self.frame(_ref(a[1])))
        else:
            f = IDENT
        self._pl[rid] = f
        return f

    def cto(self, rid):
        name, a = self.get(rid)
        if not name or not name.startswith("IFCCARTESIANTRANSFORMATIONOPERATOR") or not a:
            return IDENT
        x = _unit(self.coords(_ref(a[0]))) or (1.0, 0.0, 0.0)
        o = self.coords(_ref(a[2])) or (0.0, 0.0, 0.0)
        k = _num(a[3]) if len(a) > 3 and _num(a[3]) else 1.0
        z = (0.0, 0.0, 1.0)
        if name.endswith("3D") and len(a) > 4:
            z = _unit(self.coords(_ref(a[4]))) or z
        y = _unit(self.coords(_ref(a[1]))) or _cross(z, x)
        return (o, _vmul(x, k), _vmul(y, k), _vmul(z, k))

    def curve_pts(self, rid, depth=0):
        name, a = self.get(rid)
        if not a or depth > 6:
            return []
        if name == "IFCPOLYLINE":
            return [c[:2] for c in (self.coords(_ref(x)) for x in _lst(a[0])) if c]
        if name == "IFCINDEXEDPOLYCURVE":
            pl = self.get(_ref(a[0]))
            if pl[0] in ("IFCCARTESIANPOINTLIST2D", "IFCCARTESIANPOINTLIST3D") and pl[1]:
                return [tuple((_num(v) or 0.0) for v in _lst(row))[:2] for row in _lst(pl[1][0])]
        if name == "IFCCOMPOSITECURVE":
            pts = []
            for seg in _lst(a[0]):
                sn, sa = self.get(_ref(seg))
                if sa and len(sa) >= 3:
                    pts += self.curve_pts(_ref(sa[2]), depth + 1)
            return pts
        return []

    def profile_pts(self, rid, depth=0):
        name, a = self.get(rid)
        if not a or depth > 6:
            return []
        pts, pos = [], _ref(a[2]) if len(a) > 2 else None
        if name in ("IFCRECTANGLEPROFILEDEF", "IFCRECTANGLEHOLLOWPROFILEDEF",
                    "IFCROUNDEDRECTANGLEPROFILEDEF", "IFCELLIPSEPROFILEDEF",
                    "IFCISHAPEPROFILEDEF", "IFCASYMMETRICISHAPEPROFILEDEF",
                    "IFCTSHAPEPROFILEDEF", "IFCLSHAPEPROFILEDEF", "IFCUSHAPEPROFILEDEF",
                    "IFCCSHAPEPROFILEDEF", "IFCZSHAPEPROFILEDEF") and len(a) >= 5:
            w, h = _num(a[3]), _num(a[4])
            if name == "IFCELLIPSEPROFILEDEF" and w and h:
                w, h = 2 * w, 2 * h
            if w and h:
                pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        elif name in ("IFCCIRCLEPROFILEDEF", "IFCCIRCLEHOLLOWPROFILEDEF") and len(a) >= 4:
            r = _num(a[3])
            if r:
                pts = [(-r, -r), (r, -r), (r, r), (-r, r)]
        elif name in ("IFCARBITRARYCLOSEDPROFILEDEF", "IFCARBITRARYPROFILEDEFWITHVOIDS"):
            pts, pos = self.curve_pts(_ref(a[2])), None
        elif name == "IFCDERIVEDPROFILEDEF":
            return self.profile_pts(_ref(a[2]), depth + 1)
        if pos and pts:
            F = self.frame(pos)
            pts = [_apply(F, (px, py, 0.0))[:2] for px, py in pts]
        return pts

    def gather_points(self, rid, limit=50000):
        seen, stack, pts = set(), [rid], []
        while stack and len(seen) < limit:
            r = stack.pop()
            if r in seen:
                continue
            seen.add(r)
            name, a = self.get(r)
            if not a:
                continue
            if name == "IFCCARTESIANPOINT":
                c = self.coords(r)
                if c:
                    pts.append(c)
                continue
            if name in ("IFCCARTESIANPOINTLIST3D",):
                pts += [tuple((_num(v) or 0.0) for v in _lst(row))[:3] for row in _lst(a[0])]
                continue
            refs = []
            _walk_refs(a, refs)
            stack.extend(refs)
        return pts

    def item_pts(self, rid, depth=0):
        name, a = self.get(rid)
        if not a or depth > 8:
            return []
        if name == "IFCEXTRUDEDAREASOLID" and len(a) >= 4:
            prof = self.profile_pts(_ref(a[0]))
            F = self.frame(_ref(a[1])) if _ref(a[1]) else IDENT
            d = _unit(self.coords(_ref(a[2]))) or (0.0, 0.0, 1.0)
            depth_v = _num(a[3]) or 0.0
            out = []
            for px, py in prof:
                out.append(_apply(F, (px, py, 0.0)))
                out.append(_apply(F, (px + d[0] * depth_v, py + d[1] * depth_v, d[2] * depth_v)))
            return out
        if name in ("IFCBOOLEANCLIPPINGRESULT", "IFCBOOLEANRESULT") and len(a) >= 2:
            return self.item_pts(_ref(a[1]), depth + 1)
        if name in ("IFCTRIANGULATEDFACESET", "IFCPOLYGONALFACESET"):
            pl = self.get(_ref(a[0]))
            if pl[0] == "IFCCARTESIANPOINTLIST3D" and pl[1]:
                return [tuple((_num(v) or 0.0) for v in _lst(row))[:3] for row in _lst(pl[1][0])]
            return []
        if name in ("IFCFACETEDBREP", "IFCADVANCEDBREP", "IFCFACEBASEDSURFACEMODEL",
                    "IFCSHELLBASEDSURFACEMODEL", "IFCFACETEDBREPWITHVOIDS"):
            return self.gather_points(rid)
        if name == "IFCBOUNDINGBOX" and len(a) >= 4:
            c = self.coords(_ref(a[0])) or (0.0, 0.0, 0.0)
            dx, dy, dz = (_num(a[1]) or 0.0), (_num(a[2]) or 0.0), (_num(a[3]) or 0.0)
            return [c, (c[0] + dx, c[1] + dy, c[2] + dz)]
        if name == "IFCMAPPEDITEM" and len(a) >= 2:
            src = self.get(_ref(a[0]))
            if src[0] == "IFCREPRESENTATIONMAP" and src[1] and len(src[1]) >= 2:
                origin = self.frame(_ref(src[1][0]))
                rep = self.get(_ref(src[1][1]))
                pts = []
                if rep[1] and len(rep[1]) >= 4:
                    for it in _lst(rep[1][3]):
                        pts += self.item_pts(_ref(it), depth + 1)
                T, inv = self.cto(_ref(a[1])), _inverse(origin)
                return [_apply(T, _apply(inv, p)) for p in pts]
        return []

    def product_box(self, eid):
        name, a = self.get(eid)
        if not a or len(a) < 7:
            return None
        pds = self.get(_ref(a[6]))
        if pds[0] != "IFCPRODUCTDEFINITIONSHAPE" or not pds[1] or len(pds[1]) < 3:
            return None
        pts = []
        for r in _lst(pds[1][2]):
            sr = self.get(_ref(r))
            if sr[0] != "IFCSHAPEREPRESENTATION" or not sr[1] or len(sr[1]) < 4:
                continue
            ident = (_str(sr[1][1]) or "").strip().lower()
            if ident in SKIP_REPRESENTATIONS:
                continue
            for it in _lst(sr[1][3]):
                pts += self.item_pts(_ref(it))
        if not pts:
            return None
        F = self.placement(_ref(a[5]))
        wp = [_apply(F, p) for p in pts]
        xs, ys, zs = [p[0] for p in wp], [p[1] for p in wp], [p[2] for p in wp]
        return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


def _length_scale(ents):
    """Metres per model length unit (from the unit assignment)."""
    assigned = set()
    for name, a in ents.values():
        if name == "IFCUNITASSIGNMENT" and a:
            assigned.update(_ref(u) for u in _lst(a[0]))
    scale = None
    for eid, (name, a) in ents.items():
        if not a or (assigned and eid not in assigned):
            continue
        if name == "IFCSIUNIT" and len(a) >= 4 and _enum(a[1]) == "LENGTHUNIT":
            scale = {"MILLI": 1e-3, "CENTI": 1e-2, "DECI": 0.1, "KILO": 1e3}.get(_enum(a[2]), 1.0)
        elif name == "IFCCONVERSIONBASEDUNIT" and len(a) >= 3 and _enum(a[1]) == "LENGTHUNIT":
            nm = (_str(a[2]) or "").lower()
            scale = 0.3048 if "foot" in nm or "feet" in nm else 0.0254 if "inch" in nm else scale
    return scale or 1.0


def _overlap(b1, b2, tol):
    return all(min(b1[i + 3], b2[i + 3]) - max(b1[i], b2[i]) > tol for i in range(3))


def _contains(outer, inner, tol):
    return all(outer[i] - tol <= inner[i] and inner[i + 3] <= outer[i + 3] + tol for i in range(3))


def _accepts(accept, name):
    return accept(name) if callable(accept) else name in accept


def _is_product(name):
    """IfcProduct subtype? Type objects, systems and styles share MEP prefixes but not the layout."""
    if name.endswith(("TYPE", "STYLE", "SYSTEM", "CIRCUIT", "PROPERTIES")):
        return False
    return name in PRODUCT_NAMES or bool(MEP_RE.match(name))


def ifc_reference_checks(ents):
    """Typed-reference, required-attribute and GlobalId checks. Returns (issues, warns)."""
    issues, warns = [], []
    wrong, unset, nonref, bad_guid, no_guid, typed_text = {}, {}, {}, [], [], {}

    def label(eid):
        a = ents[eid][1] or []
        nm = _str(a[2]) if len(a) > 2 else None
        return "#%d%s" % (eid, " %r" % nm if nm else "")

    for eid, (name, a) in ents.items():
        if a is None:
            continue
        if _is_rooted(name, a):
            text_slots = ((2, "Name"), (3, "Description"))
            if _is_product(name) or name == "IFCPROJECT":
                text_slots += ((4, "ObjectType"),)
            for idx, attr in text_slots:
                v = a[idx] if idx < len(a) else None
                if isinstance(v, tuple) and v and v[0] == "T":
                    typed_text.setdefault("%s.%s" % (name, attr), []).append(
                        "#%d = %s" % (eid, _short_value(v)))
        slots = TYPED_SLOTS.get(name, ())
        if _is_product(name) and len(a) >= 7:
            slots = slots + _PRODUCT_SLOTS
        for idx, attr, accept, required, is_list in slots:
            if idx >= len(a):
                continue
            v = a[idx]
            key = "%s.%s" % (name, attr)
            if v is None or v == ("*",):
                if required and v is None:
                    unset.setdefault(key, []).append(label(eid))
                continue
            values = _lst(v) if is_list else [v]
            if is_list and not (isinstance(v, tuple) and v and v[0] == "L"):
                values = [v]
            if name == "IFCRELDEFINESBYPROPERTIES" and attr == "RelatingPropertyDefinition" and \
                    isinstance(v, tuple) and len(v) > 2 and v[0] == "T" and \
                    v[1] == "IFCPROPERTYSETDEFINITIONSET":
                values = _lst(v[2][0]) if v[2] else []  # IFC4 IfcPropertySetDefinitionSet((#a,#b))
            for item in values:
                r = _ref(item)
                if r is None:
                    nonref.setdefault(key, []).append("%s holds %s" % (label(eid), _short_value(item)))
                    continue
                target = ents.get(r)
                if target is None:
                    continue  # reported as a dangling reference
                if not _accepts(accept, target[0]):
                    wrong.setdefault((key, target[0]), []).append(label(eid))
        if name in ROOTED_NAMES or (MEP_RE.match(name) and len(a) >= 7):
            if a and a[0] is None:
                no_guid.append("%s %s" % (name, label(eid)))
            else:
                g = _str(a[0]) if a else None
                if g is not None and not GUID_RE.match(g):
                    bad_guid.append("%s %r" % (name, g[:40]))
    if wrong:
        n = sum(len(v) for v in wrong.values())
        ex = ["%s -> %s (%s%s)" % (k, t, v[0], ", +%d more" % (len(v) - 1) if len(v) > 1 else "")
              for (k, t), v in sorted(wrong.items(), key=lambda kv: -len(kv[1]))[:5]]
        issues.append("%d reference(s) point to the wrong entity type, so IFC readers reject them (an attribute "
                      "is missing, extra or swapped earlier in the list): %s" % (n, "; ".join(ex)))
    if nonref:
        n = sum(len(v) for v in nonref.values())
        ex = ["%s: %s" % (k, v[0]) for k, v in list(nonref.items())[:4]]
        issues.append("%d attribute value(s) must be entity references (#N) but are plain values: %s"
                      % (n, "; ".join(ex)))
    if unset:
        n = sum(len(v) for v in unset.values())
        ex = ["%s ($ in %s%s)" % (k, v[0], ", +%d more" % (len(v) - 1) if len(v) > 1 else "")
              for k, v in list(unset.items())[:5]]
        issues.append("%d required attribute(s) are unset ($): %s" % (n, "; ".join(ex)))
    if typed_text:
        n = sum(len(v) for v in typed_text.values())
        ex = ["%s: %s" % (k, v[0]) for k, v in sorted(typed_text.items(), key=lambda kv: -len(kv[1]))[:4]]
        issues.append("%d text attribute(s) are written as typed values (%s): Name, Description and ObjectType "
                      "take a plain string such as 'BRM', not IFCLABEL('BRM'), and IFC readers return an object "
                      "instead of text" % (n, "; ".join(ex)))
    if no_guid:
        issues.append("%d rooted entit(ies) have no GlobalId ($), which is not optional: %s"
                      % (len(no_guid), no_guid[:3]))
    if bad_guid:
        warns.append("WARNING %d GlobalId(s) are not valid IFC GUIDs (22 base-64 characters, the first one 0-3; "
                     "strict schema validation rejects them; use ifcopenshell.guid.new() or compress a uuid4), "
                     "e.g. %s" % (len(bad_guid), bad_guid[:3]))
    return issues, warns


def _is_rooted(name, a):
    """IfcRoot subtypes: GlobalId, OwnerHistory, Name, Description come first."""
    if len(a) < 4 or not (a[0] is None or _str(a[0]) is not None):
        return False
    return (name in ROOTED_NAMES or _is_product(name) or name.startswith("IFCREL")
            or name in ("IFCPROPERTYSET", "IFCELEMENTQUANTITY")
            or (name.endswith("TYPE") and len(a) >= 6))


def _short_value(v):
    if isinstance(v, tuple) and v:
        if v[0] in ("S", "E"):
            return "%s %r" % ("string" if v[0] == "S" else "enum", v[1][:30])
        if v[0] == "T":
            inner = v[2][0] if len(v) > 2 and v[2] else None
            if isinstance(inner, tuple) and inner and inner[0] == "S":
                return "%s(%r)" % (v[1], inner[1][:30])
            return "typed value %s(...)" % v[1]
        if v[0] == "L":
            return "a list of %d value(s)" % len(v[1])
        return v[0]
    return "number %r" % (v,)


def ifc_model_checks(ents, schema, rep):
    """Semantic and geometric checks on a parsed STEP model. Appends to rep."""
    issues, warns = ifc_reference_checks(ents)
    ifc4 = any(s.startswith("IFC4") for s in schema)
    # 1. Arity and Tag/PredefinedType shifts.
    bad_arity, shifted = {}, []
    for eid, (name, a) in ents.items():
        if a is None:
            continue
        want = IFC4_ARITY.get(name)
        if ifc4 and want is not None and len(a) != want:
            bad_arity.setdefault(name, []).append((eid, len(a), want))
        if ifc4 and name in TAG_THEN_PREDEFINED and len(a) == 9:
            tag = (_str(a[7]) or "").strip().upper()
            if tag in ("USERDEFINED", "NOTDEFINED") and a[8] is None:
                shifted.append("#%d %s %r" % (eid, name, _str(a[2]) or ""))
    for name, lst in bad_arity.items():
        eid, got, want = lst[0]
        issues.append("%d %s instance(s) have the wrong number of attributes (e.g. #%d has %d, IFC4 defines %d)"
                      % (len(lst), name, eid, got, want))
    if shifted:
        issues.append("%d element(s) carry %r in Tag while PredefinedType is unset: the enum went into the wrong "
                      "positional attribute, e.g. %s" % (len(shifted), "USERDEFINED/NOTDEFINED", shifted[:3]))
    # 2. Storeys: one distinct elevation per storey within each building.
    parent = {}
    for name, a in ents.values():
        if name == "IFCRELAGGREGATES" and a and len(a) >= 6:
            for r in _lst(a[5]):
                parent[_ref(r)] = _ref(a[4])
    by_building = {}
    for eid, (name, a) in ents.items():
        if name == "IFCBUILDINGSTOREY" and a is not None:
            elev = _num(a[9]) if len(a) > 9 else None
            by_building.setdefault(parent.get(eid), []).append((eid, _str(a[2]) if len(a) > 2 else None, elev))
    for b, storeys in by_building.items():
        bname = (_str(ents[b][1][2]) if b in ents and ents[b][1] and len(ents[b][1]) > 2 else None) or (
            "#%s" % b if b else "(none)")
        if b is None:
            warns.append("WARNING %d storey(s) are not aggregated under any IfcBuilding" % len(storeys))
        groups = {}
        for eid, nm, el in storeys:
            groups.setdefault(None if el is None else round(el, 6), []).append(nm or "#%d" % eid)
        for k, names in groups.items():
            if len(names) > 1:
                issues.append("duplicate storey elevations in building %r: %s all at %s"
                              % (bname, names[:6], "no Elevation" if k is None else k))
    # 3. Geometry: boxes, extents, clashes, network continuity.
    scale = _length_scale(ents)
    m = StepModel(ents)
    boxes, unsupported = {}, 0
    for eid, (name, a) in ents.items():
        if not a or len(a) < 7 or name in ("IFCPROJECT",):
            continue
        if m.get(_ref(a[6]))[0] != "IFCPRODUCTDEFINITIONSHAPE":
            continue
        try:
            bx = m.product_box(eid)
        except Exception:
            bx = None
        if bx is None:
            unsupported += 1
            continue
        boxes[eid] = tuple(v * scale for v in bx)
    geo = {"length_unit_m": scale, "products_with_boxes": len(boxes), "products_without_boxes": unsupported}
    if boxes:
        lo = [min(b[i] for b in boxes.values()) for i in range(3)]
        hi = [max(b[i + 3] for b in boxes.values()) for i in range(3)]
        geo["extents_m"] = [round(hi[i] - lo[i], 3) for i in range(3)]
        giants = [(eid, max(b[i + 3] - b[i] for i in range(3))) for eid, b in boxes.items()
                  if max(b[i + 3] - b[i] for i in range(3)) > GIANT_ELEMENT_M]
        if giants:
            eid, size = max(giants, key=lambda t: t[1])
            issues.append("%d element(s) are longer than %d m (e.g. #%d %s is %.0f m): a unit or scale error "
                          "(mm vs m?)" % (len(giants), GIANT_ELEMENT_M, eid, ents[eid][0], size))
        if len(boxes) >= 10 and max(hi[i] - lo[i] for i in range(3)) < TINY_MODEL_M:
            issues.append("the whole model (%d products) fits in %.0f mm: a unit or scale error (coordinates "
                          "written in metres while the project length unit is %s?)"
                          % (len(boxes), 1000 * max(hi[i] - lo[i] for i in range(3)),
                             "millimetre" if abs(scale - 1e-3) < 1e-12 else "%g m" % scale))
    if unsupported and not boxes:
        warns.append("WARNING no product geometry could be measured (%d product(s) use unsupported "
                     "representations); clash and connectivity checks skipped" % unsupported)
    systems = {}
    for name, a in ents.values():
        if name == "IFCRELASSIGNSTOGROUP" and a and len(a) >= 7:
            g = ents.get(_ref(a[6]), (None, None))
            if g[0] and ("SYSTEM" in g[0] or "CIRCUIT" in g[0]) and g[1]:
                gname = _str(g[1][2]) or "#%d" % _ref(a[6])
                for r in _lst(a[4]):
                    systems[_ref(r)] = gname

    def object_type(eid):
        a = ents[eid][1]
        return ((_str(a[4]) if len(a) > 4 else None) or "").strip()

    def route_key(eid):
        """Service a routed element belongs to, or None if it is not a route."""
        name = ents[eid][0]
        if eid in systems:
            return "system " + systems[eid]
        if name in FLOW_FAMILY:
            return FLOW_FAMILY[name]
        ot = object_type(eid)
        nm = _str(ents[eid][1][2]) or ""
        if ot and ROUTE_WORD_RE.search(ot) and not SUPPORT_RE.search(ot) and not NON_ROUTE_RE.search(
                ot + " " + nm):
            return ot.lower()
        # Proxies named "Tray-001" or "CHWPipe-002" with no telling ObjectType:
        # the service is the first route word of the name ("tray", "chw").
        if name == "IFCBUILDINGELEMENTPROXY" and nm:
            mt = ROUTE_WORD_RE.search(nm)
            if mt and not SUPPORT_RE.search(nm) and not NON_ROUTE_RE.search(nm + " " + ot):
                return mt.group(0).lower().replace(" ", "")
        return None

    def is_drop(eid):
        a = ents[eid][1]
        txt = (_str(a[2]) or "") + " " + object_type(eid)
        return (ents[eid][0] == "IFCBUILDINGELEMENTPROXY" and not route_key(eid)
                and bool(DROP_RE.search(txt)) and not NON_ROUTE_RE.search(txt)
                and not SUPPORT_RE.search(txt))

    drops = set(eid for eid in boxes if is_drop(eid))

    def key(eid):
        if eid in drops:
            return "drop #%d" % eid
        return route_key(eid) or ents[eid][0]

    def is_support(eid):
        a = ents[eid][1]
        return bool(SUPPORT_RE.search(object_type(eid)) or SUPPORT_RE.search((_str(a[2]) or "") if len(a) > 2 else ""))

    # Supports may touch what they carry and are anchored into structure, but a
    # support that runs > 2 mm into a route or a piece of equipment is a clash
    # like any other (77 of the 120 grader clashes in the v6gates3 data hall
    # were busway supports drawn through their busway or a tray).
    supports = set(eid for eid in boxes if ents[eid][0] not in NON_PHYSICAL and is_support(eid))
    phys = [eid for eid in boxes if ents[eid][0] not in NON_PHYSICAL]
    mep = set(eid for eid in phys if eid not in supports and (
        MEP_RE.match(ents[eid][0]) or route_key(eid) or eid in drops))
    def proxy_equipment(eid):
        a = ents[eid][1]
        return ents[eid][0] == "IFCBUILDINGELEMENTPROXY" and not route_key(eid) and eid not in drops and bool(
            EQUIP_WORD_RE.search((_str(a[2]) or "") + " " + object_type(eid)))

    proxy_equip = set(eid for eid in phys if eid not in supports and proxy_equipment(eid))
    equip = set(eid for eid in phys if eid not in supports and eid not in drops and (
        ents[eid][0] in FURNITURE or (eid in mep and not route_key(eid)))) | proxy_equip

    def insulated(eid):
        if eid not in mep or eid in drops or not route_key(eid):
            return False
        a = ents[eid][1]
        return bool(CHW_RE.search(" ".join((_str(a[2]) or "", object_type(eid), route_key(eid),
                                            systems.get(eid) or ""))))

    # Boxes for the clash check: chilled-water pipes grow by their insulation
    # on the two axes across the run.
    cbox = {}
    n_insulated = 0
    for eid in phys:
        b = boxes[eid]
        if insulated(eid):
            n_insulated += 1
            run = max(range(3), key=lambda i: b[i + 3] - b[i])
            lo = [b[i] - (INSULATION_M if i != run else 0) for i in range(3)]
            hi = [b[i + 3] + (INSULATION_M if i != run else 0) for i in range(3)]
            b = tuple(lo + hi)
        cbox[eid] = b
    geo["insulated_pipes"] = n_insulated
    struct = set(eid for eid in phys if ents[eid][0] in STRUCTURE and eid not in supports)

    def checked_pair(x, y):
        if x in supports or y in supports:
            other = y if x in supports else x
            return other in mep or other in equip or other in supports
        if x in mep or y in mep:
            return True
        if x in equip and y in equip:
            return True
        return (x in equip and y in struct) or (y in equip and x in struct)
    clashes, examples = 0, []
    # Segments of one service that run into each other (both drawn to the
    # centreline at an elbow, a drop starting inside its main, a duplicate)
    # are solids overlapping solids; a clash check over every pair counts them.
    self_overlaps, self_examples = 0, []
    if (mep or equip) and len(phys) <= 60000:
        order = sorted(phys, key=lambda e: cbox[e][0])
        active = []
        for eid in order:
            b = cbox[eid]
            active = [o for o in active if cbox[o][3] >= b[0] - CONTACT_TOL_M]
            for o in active:
                if not checked_pair(eid, o):
                    continue
                both_equip = eid in equip and o in equip
                # Pairs that may overlap only, never merely touch, and are not
                # skipped for sharing a class or for one box enclosing the other.
                strict = both_equip or eid in supports or o in supports
                if key(eid) == key(o) and not strict:
                    # Segments of one service join each other: measured on the
                    # bare pipe, insulation is continuous across the joint.
                    rb, ro = boxes[eid], boxes[o]
                    if route_key(eid) and _overlap(rb, ro, CLASH_TOL_M):
                        self_overlaps += 1
                        if len(self_examples) < 4:
                            depth_mm = min(min(rb[i + 3], ro[i + 3]) - max(rb[i], ro[i]) for i in range(3)) * 1000
                            self_examples.append("#%d %r x #%d %r (%.0f mm)" % (
                                eid, _str(ents[eid][1][2]) or ents[eid][0], o,
                                _str(ents[o][1][2]) or ents[o][0], depth_mm))
                    continue
                bo = cbox[o]
                # Equipment against structure needs clearance: touching counts.
                # Equipment against equipment only may not overlap (racks in a
                # row touch side by side). Proxy equipment may rest on beams
                # (rooftop units on dunnage), so it too only may not overlap.
                touch = eid not in mep and o not in mep and not strict and not (
                    eid in proxy_equip or o in proxy_equip)
                if not _overlap(b, bo, -CONTACT_TOL_M if touch else CLASH_TOL_M):
                    continue
                if not strict and (_contains(b, bo, CLASH_TOL_M) or _contains(bo, b, CLASH_TOL_M)):
                    continue
                clashes += 1
                if len(examples) < 4:
                    depth_mm = min(min(b[i + 3], bo[i + 3]) - max(b[i], bo[i]) for i in range(3)) * 1000
                    examples.append("#%d %s %r x #%d %s %r (%.0f mm)" % (
                        eid, ents[eid][0], _str(ents[eid][1][2]) or "", o, ents[o][0],
                        _str(ents[o][1][2]) or "", depth_mm))
                if clashes >= 100000:
                    break
            active.append(eid)
    geo["hard_clashes"] = clashes
    if clashes:
        issues.append("%d hard clash(es): MEP elements or drops interpenetrate other elements by > %d mm "
                      "(chilled-water pipes measured with %.1f mm insulation around them), equipment overlaps "
                      "other equipment, or equipment touches or enters a column/beam (axis-aligned boxes; "
                      "confirm diagonal members on true geometry), e.g. %s"
                      % (clashes, int(CLASH_TOL_M * 1000), INSULATION_M * 1000, examples))
    geo["same_service_overlaps"] = self_overlaps
    if self_overlaps:
        issues.append("%d overlap(s) > %d mm between segments of the same service: they run into each other "
                      "instead of meeting end to end, and a clash check over every pair of solids counts each "
                      "one. End each segment at the face of the segment it joins and remove duplicates, e.g. %s"
                      % (self_overlaps, int(CLASH_TOL_M * 1000), self_examples))
    networks = {}
    groups = {}
    for eid in boxes:
        rk = route_key(eid)
        if rk:
            groups.setdefault(rk, []).append(eid)
    for gkey, members in groups.items():
        par = {e: e for e in members}

        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        order = sorted(members, key=lambda e: boxes[e][0])
        active = []
        for eid in order:
            b = boxes[eid]
            active = [o for o in active if boxes[o][3] >= b[0] - CONNECT_TOL_M]
            for o in active:
                if _overlap(b, boxes[o], -CONNECT_TOL_M):
                    ra, rb = find(eid), find(o)
                    if ra != rb:
                        par[ra] = rb
            active.append(eid)
        sizes = {}
        for e in members:
            r = find(e)
            sizes[r] = sizes.get(r, 0) + 1
        n, k, largest = len(members), len(sizes), max(sizes.values())
        networks[gkey] = {"elements": n, "networks": k, "largest": largest}
        if n >= 3 and k > 1 and largest <= max(1, n // 3):
            issues.append("%s route is fragmented: %d elements form %d separate networks (largest %d); "
                          "segments and fittings must join end to end" % (gkey, n, k, largest))
        elif k > 1:
            warns.append("WARNING %s: %d elements form %d separate networks (largest %d); each service "
                         "usually needs one connected network" % (gkey, n, k, largest))
    if networks:
        geo["networks"] = networks
    rep["model"] = geo
    return issues, warns


def step_audit(path, rep):
    """Runs the pure-Python STEP/IFC checks and records them in rep."""
    size = os.path.getsize(path)
    if size > STEP_MAX_BYTES:
        rep["issues"].append("note: IFC larger than %d MB; STEP-level checks skipped" % (STEP_MAX_BYTES // 2**20))
        return
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    parsed = step_read(text)
    ents = parsed["ents"]
    rep["step_entities"] = len(ents)
    rep["file_schema"] = parsed["schema"]
    hard = list(parsed["structure"])
    if parsed["errors"]:
        hard.append("%d STEP syntax error(s), e.g. %s" % (len(parsed["errors"]), parsed["errors"][:3]))
    if parsed["dups"]:
        hard.append("duplicate instance ids: %s" % sorted(set(parsed["dups"]))[:6])
    refs = []
    for name, a in ents.values():
        if a is not None:
            _walk_refs(a, refs)
    dangling = sorted(set(r for r in refs if r not in ents))
    if dangling:
        hard.append("%d reference(s) to undefined instances, e.g. %s" % (len(dangling), ["#%d" % r for r in dangling[:6]]))
    if not ents:
        hard.append("no entity instances found")
    try:
        more, warns = ifc_model_checks(ents, parsed["schema"], rep)
    except Exception as exc:
        more, warns = [], ["note: IFC model checks failed: %s" % exc]
    hard += more
    if hard:
        rep["ok"] = False
        rep["issues"].extend(hard)
    rep["issues"].extend(warns)


def audit_ifc_file(path, label):
    rep = {"file": label, "type": "ifc", "ok": True, "issues": []}
    try:
        step_audit(path, rep)
    except Exception as exc:
        rep["issues"].append("note: STEP checks crashed: %s" % exc)
    try:
        import ifcopenshell
    except ImportError:
        rep["issues"].append("note: ifcopenshell not installed; express-rule validation skipped")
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


# ---------------------------------------------------------------------------
# Template / schema conformance: a deliverable whose name matches a shipped
# template (`templates/foo.schema.json`, `foo_template.xlsx`, ...) must carry
# the template's exact column names. A register with renamed headers cannot be
# parsed by a grader at all, so this is a hard failure.
# ---------------------------------------------------------------------------
_TEMPLATES = None


def _norm_stem(name):
    base = os.path.basename(name).lower()
    for ext in (".schema.json", ".json", ".xlsx", ".xlsm", ".csv", ".dxf"):
        if base.endswith(ext):
            base = base[:-len(ext)]
            break
    base = re.sub(r"[._-]?schema$", "", base)
    base = re.sub(r"(^|[._-])templates?(?=$|[._-])", "", base)
    return re.sub(r"[^a-z0-9]+", "_", base).strip("_")


def find_templates():
    global _TEMPLATES
    if _TEMPLATES is not None:
        return _TEMPLATES
    _TEMPLATES = {}
    root = TEMPLATE_ROOT.rstrip("/")
    if not root or not os.path.isdir(root):
        return _TEMPLATES
    depth0 = root.count("/")
    for dp, dns, fns in os.walk(root):
        if dp.count("/") - depth0 >= 6:
            dns[:] = []
        dns[:] = [d for d in dns if not d.startswith(".") and d not in ("__pycache__", "node_modules")]
        for fn in fns:
            low = fn.lower()
            if not low.endswith((".json", ".xlsx", ".xlsm", ".csv")):
                continue
            if "template" not in low and not low.endswith(".schema.json"):
                continue
            full = os.path.join(dp, fn)
            try:
                if os.path.getsize(full) > 5_000_000:
                    continue
            except OSError:
                continue
            _TEMPLATES.setdefault(_norm_stem(fn), []).append(full)
    return _TEMPLATES


def _first_header(rows, min_cells=2):
    for row in rows:
        vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
        if len(vals) >= min_cells:
            return vals
    return None


def template_columns(path):
    """Expected header of a template: {"columns": [...], "sheet": name or None}."""
    low = path.lower()
    try:
        if low.endswith(".json"):
            with open(path, encoding="utf-8") as f:
                obj = json.load(f)
            cols = None
            if isinstance(obj, dict):
                c = obj.get("columns") or obj.get("fields") or obj.get("headers")
                if isinstance(c, list):
                    cols = [x if isinstance(x, str) else (x.get("name") or x.get("title") or x.get("column"))
                            for x in c if isinstance(x, (str, dict))]
                elif isinstance(obj.get("properties"), dict):
                    cols = list(obj["properties"].keys())
                elif isinstance(obj.get("items"), dict) and isinstance(obj["items"].get("properties"), dict):
                    cols = list(obj["items"]["properties"].keys())
            cols = [str(x).strip() for x in (cols or []) if x]
            return {"columns": cols, "sheet": None} if cols else None
        if low.endswith((".xlsx", ".xlsm")):
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            for ws in wb.worksheets:
                hdr = _first_header(ws.iter_rows(min_row=1, max_row=15, values_only=True))
                if hdr:
                    return {"columns": hdr, "sheet": ws.title}
            return None
        if low.endswith(".csv"):
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                hdr = _first_header(list(csv.reader(f))[:15])
            return {"columns": hdr, "sheet": None} if hdr else None
    except Exception:
        return None
    return None


def _deliverable_header(data, ext, want):
    """Header row of a deliverable: the row among the first 15 that best matches `want`."""
    rows, sheet = [], None
    if ext == ".csv":
        rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig", "replace"))))[:15]
    elif ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = None
        if want.get("sheet"):
            for cand in wb.worksheets:
                if cand.title.strip().lower() == want["sheet"].strip().lower():
                    ws = cand
                    break
        ws = ws or wb.worksheets[0]
        sheet = ws.title
        rows = list(ws.iter_rows(min_row=1, max_row=15, values_only=True))
    best, best_hits = None, -1
    targets = set(c.lower() for c in want["columns"])
    for row in rows:
        vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
        if len(vals) < 2:
            continue
        hits = sum(1 for v in vals if v.lower() in targets)
        if hits > best_hits:
            best, best_hits = vals, hits
    return best, sheet


def apply_template_check(rep, label, data, disk_path=None):
    ext = os.path.splitext(label)[1].lower()
    if ext not in (".csv", ".xlsx", ".xlsm"):
        return
    temps = find_templates().get(_norm_stem(label)) or []
    me = os.path.realpath(disk_path) if disk_path else None
    for tpath in temps:
        if me and os.path.realpath(tpath) == me:
            continue
        want = template_columns(tpath)
        if not want:
            continue
        try:
            got, sheet = _deliverable_header(data, ext, want)
        except Exception as exc:
            rep["issues"].append("note: template check skipped (%s)" % exc)
            return
        tname = os.path.basename(tpath)
        rep["template"] = tname
        if not got:
            rep["ok"] = False
            rep["issues"].append("no header row found; template %s requires columns %s" % (tname, want["columns"][:15]))
            return
        exp_low = {c.lower(): c for c in want["columns"]}
        got_low = {g.lower(): g for g in got}
        missing = [c for c in want["columns"] if c not in got]
        case_only = [c for c in missing if c.lower() in got_low]
        absent = [c for c in missing if c.lower() not in got_low]
        if absent:
            rep["ok"] = False
            rep["issues"].append("header does not follow template %s: missing column(s) %s; the file has %s. "
                                 "Use the template's exact column names" % (tname, absent[:12], got[:15]))
        if case_only:
            rep["ok"] = False
            rep["issues"].append("column name(s) differ from template %s only in case: %s; use the exact names"
                                 % (tname, [(got_low[c.lower()], c) for c in case_only][:8]))
        extra = [g for g in got if g.lower() not in exp_low]
        if extra:
            rep["issues"].append("WARNING columns not in template %s: %s" % (tname, extra[:10]))
        if not missing and [g for g in got if g in want["columns"]] != want["columns"]:
            rep["issues"].append("WARNING column order differs from template %s" % tname)
        if want.get("sheet") and sheet and sheet != want["sheet"]:
            rep["issues"].append("WARNING sheet is named %r but template %s uses %r" % (sheet, tname, want["sheet"]))
        return


def audit_single(data, label, disk_path=None):
    rep = _audit_single(data, label, disk_path)
    try:
        apply_template_check(rep, label, data, disk_path)
    except Exception as exc:
        rep.setdefault("issues", []).append("note: template check failed: %s" % exc)
    return rep


def _audit_single(data, label, disk_path=None):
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
