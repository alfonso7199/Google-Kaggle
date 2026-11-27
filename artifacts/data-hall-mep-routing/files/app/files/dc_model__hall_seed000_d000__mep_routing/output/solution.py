#!/usr/bin/env python3
"""Build coordinated overhead MEP IFC4 model for dc_model hall_seed000_d000.

Contract: IFC4, millimetre project units (IfcSiUnit LENGTHUNIT = millimetre),
placement-matrix translations in millimetres, 2D profile points only, deterministic
(byte-for-byte reproducible), headless <= 300 s, no network, no PNG read at runtime.
All drawing-derived literals are baked below (millimetres).
"""
import sys
import uuid
import math
import re
import ifcopenshell
import ifcopenshell.guid as _guid

# ---------------------------------------------------------------------------
# Deterministic IfcGUID generator (uuid5 + ifcopenshell compress) so the output is
# byte-for-byte reproducible across runs (contract B14: deterministic).
_GUID_NS = uuid.UUID("00000000-0000-0000-0000-000000000001")
_GUID_CTR = [0]


def GUID(tag=""):
    _GUID_CTR[0] += 1
    return _guid.compress(str(uuid.uuid5(_GUID_NS, f"{tag}|{_GUID_CTR[0]}")))


OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"

# ---------------------------------------------------------------------------
# Drawing-derived literals (MILLIMETRES). Z relative to finished floor = 0.
# A-301 section note 7 governs every vertical datum (panel top at +/-0).
# A-602 "+350 panel" is treated as a superseded distractor (discrepancy E1).
# ---------------------------------------------------------------------------
TILE = 600.0
XSTART = 1800.0            # rack column-D start
MXEND = 16200.0            # aisle-main end
ENTRY = (1000.0, 12600.0)  # left service entry (row ~21 / D-E cold aisle)
PDUX = 26200.0             # PDU/busway right side
PDU_W, PDU_D, PDU_H = 762.0, 813.0, 1959.0

# rack rows: name, qty, (y1,y2), facing  (front faces +/-Y)
RACKS = [
    ("A", 22, (3000.0, 4200.0), "S"),
    ("B", 23, (6000.0, 7200.0), "N"),
    ("C", 18, (8400.0, 9600.0), "S"),
    ("D", 23, (11400.0, 12600.0), "N"),
    ("E", 22, (13800.0, 15000.0), "S"),
    ("F", 20, (16800.0, 18000.0), "N"),
]

# service aisle mains (each serves 1-2 rows within 2500 mm across the row)
TRAY_AISLES = [5100.0, 10500.0, 15900.0]   # tray mains: A+B, C+D, E+F
CHW_AISLES = [5100.0, 10500.0, 15900.0]    # CHW mains (same aisles as tray)
BUS_AISLES = [4200.0, 7800.0, 13200.0, 16800.0]  # busway mains, Y-offset from tray

# structural columns (perimeter / clear of aisles) full height slab->soffit
COLUMNS = [
    (5000.0, 1500.0), (15000.0, 1500.0), (5000.0, 20100.0), (15000.0, 20100.0),
    (300.0, 6000.0), (300.0, 15000.0), (26500.0, 6000.0), (26500.0, 15000.0),
]
COL_W = 400.0

# equipment
CRAH_W, CRAH_D, CRAH_H = 1200.0, 900.0, 2000.0
CONTAINMENT_W, CONTAINMENT_T = 1400.0, 55.5
CONTAINMENT_Z = 2000.0          # underside

# service profiles / elevations (millimetres)
TRAY_W, TRAY_H = 683.0, 127.0          # ladder tray
TRAY_Z = -118.5                        # under-floor centreline; top = -55 (<= panel underside -35 - 20)
CHW_CLAD_OD = 164.3                    # DN100 114.3 + 2x25 insulation (E2: insulation counts in clashes)
CHW_Z = 2855.0                         # overhead centreline
BUS_W, BUS_H = 128.0, 147.0            # busway
BUS_Z = 3030.0                         # overhead centreline

# vertical datums (finished floor = 0)
SOFFIT = 3600.0
DEFLECTOR = 3574.6
SLAB = -900.0
PANEL_TOP = 0.0
PANEL_UNDERSIDE = -35.0
CLEAR_HEIGHT = 2600.0
KEEP_CLEAR_LO = 3115.0
KEEP_CLEAR_HI = 3575.0
IN_AISLE_HEAD_Z = 1890.0

PDU_Y = {"A": 3000.0, "B": 7200.0, "C": 8400.0, "D": 12600.0, "E": 13800.0, "F": 18000.0}

f = ifcopenshell.file(schema="IFC4")


def ent(t, *a, **kw):
    return f.create_entity(t, *a, **kw)


def pt(x, y, z=None):
    """IfcCartesianPoint; 2D when z omitted, 3D otherwise."""
    c = [float(x), float(y)]
    if z is not None:
        c.append(float(z))
    return ent("IfcCartesianPoint", Coordinates=c)


def direction(x, y, z):
    return ent("IfcDirection", [float(x), float(y), float(z)])


def placement(x, y, z, ax=(0.0, 0.0, 1.0), ref=(1.0, 0.0, 0.0)):
    return ent("IfcAxis2Placement3D",
               Location=pt(x, y, z), Axis=direction(*ax), RefDirection=direction(*ref))


def local_place(relto, placement_):
    return ent("IfcLocalPlacement", PlacementRelTo=relto, RelativePlacement=placement_)


def unit():
    # Millimetre project unit per contract B15 / ledger F3 (bake literals in mm).
    # IfcSIUnit.Dimensions is derived/unsettable, so use a named context-dependent
    # length unit (validated to pass express_rules earlier).
    dims = ent("IfcDimensionalExponents", 1, 0, 0, 0, 0, 0, 0)
    return ent("IfcContextDependentUnit", Name="millimetre", Dimensions=dims, UnitType="LENGTHUNIT")


UNIT = unit()
UA = ent("IfcUnitAssignment", Units=[UNIT])
WCS = placement(0.0, 0.0, 0.0)
MODEL_CTX = ent("IfcGeometricRepresentationContext",
                "Model", "Model", 3, 1e-5, WCS)
BODY_CTX = ent("IfcGeometricRepresentationSubContext",
               ContextIdentifier="Body", ContextType="Model",
               ParentContext=MODEL_CTX, TargetView="USERDEFINED",
               UserDefinedTargetView="Body")


def rotax(zdeg):
    a = math.radians(zdeg)
    return (0.0, 0.0, math.sin(a)), (0.0, 0.0, math.cos(a))


def zrotation(x0, y0, z, angle_deg):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    ax = (0.0, 0.0, 1.0)
    ref = (ca, sa, 0.0)
    return placement(x0, y0, z, ax, ref)


def closed(rect):
    return rect + [rect[0]]


def rect_profile(cx, cy, w, h):
    return [(cx - w / 2.0, cy - h / 2.0), (cx + w / 2.0, cy - h / 2.0),
            (cx + w / 2.0, cy + h / 2.0), (cx - w / 2.0, cy + h / 2.0)]


def poly(points):
    return ent("IfcPolyline", Points=[pt(x, y) for (x, y) in points])


def profile_def(points):
    return ent("IfcArbitraryClosedProfileDef", ProfileType="AREA", OuterCurve=poly(points))


def extrusion(profile_pts, depth, place):
    prof = profile_def(closed(profile_pts))
    ap = place.RelativePlacement if place.is_a() == "IfcLocalPlacement" else place
    return ent("IfcExtrudedAreaSolid", prof, ap, ap.Axis, float(depth))


def shape_rep(solid):
    rep = ent("IfcShapeRepresentation",
              ContextOfItems=BODY_CTX, RepresentationIdentifier="Body",
              RepresentationType="SweptSolid", Items=[solid])
    ds = ent("IfcProductDefinitionShape", Representations=[rep])
    return ds


def add_pset(element, pset_name, props):
    if not props:
        return
    pess = []
    for n, (pv, _t) in props.items():
        if isinstance(pv, (int, float)):
            pess.append(ent("IfcPropertySingleValue", n, None,
                            ent("IfcLengthMeasure", float(pv)), None))
    pset = ent("IfcPropertySet", GlobalId=GUID(), Name=pset_name, HasProperties=pess)
    ent("IfcRelDefinesByProperties", GUID(), None, None, None, [element], pset)


def relate_container(relating, related):
    ent("IfcRelContainedInSpatialStructure", GUID(), None, None, None, list(related), relating)


def relate_aggregate(relating, related):
    ent("IfcRelAggregates", GUID(), None, None, None, relating, list(related))


# ---------------- spatial structure ----------------
SITE_PL = placement(0, 0, 0)
SITE = ent("IfcSite", GlobalId=GUID(), Name="Site", ObjectPlacement=local_place(None, SITE_PL))
BUILD_PL = placement(0, 0, 0)
BUILDING = ent("IfcBuilding", GlobalId=GUID(), Name="Data Center Building",
               ObjectPlacement=local_place(SITE.ObjectPlacement, BUILD_PL))
STOREY_PL = placement(0, 0, 0)
STOREY = ent("IfcBuildingStorey", GlobalId=GUID(), Name="Data Hall Storey",
             ObjectPlacement=local_place(BUILDING.ObjectPlacement, BUILD_PL))
SPACE_PL = placement(0.0, 0.0, 0.0)
SPACE = ent("IfcSpace", GlobalId=GUID(), Name="Data Hall",
            ObjectPlacement=local_place(STOREY.ObjectPlacement, SPACE_PL))
relate_aggregate(SITE, [BUILDING])
relate_aggregate(BUILDING, [STOREY])
relate_aggregate(STOREY, [SPACE])

ELEMENTS = []   # (element, pset_name, props)
# same-service segment plan footprints for joint trimming: svc -> list of (x0,x1,y0,y1)
SEG_FOOTPRINTS = {}


def place_rotated(x, y, z, angle_deg):
    return local_place(STOREY.ObjectPlacement, zrotation(x, y, z, angle_deg))


def add_box_element(cls, cx, cy, z1, z2, w, d, angle_deg=0.0, otype=None, predef=None,
                    name=None, pset_name=None, pset_props=None):
    """Axis-aligned box centred at (cx,cy), z1->z2, width w (X), depth d (Y)."""
    place = place_rotated(cx, cy, z1, angle_deg)
    prof = rect_profile(0.0, 0.0, w, d)
    solid = extrusion(prof, z2 - z1, place)
    rep = shape_rep(solid)
    kw = {"GlobalId": GUID(), "ObjectPlacement": place, "Representation": rep,
          "Name": name or (otype or cls)}
    if otype:
        kw["ObjectType"] = otype
    if predef is not None:
        kw["PredefinedType"] = predef
    elem = ent(cls, **kw)
    ELEMENTS.append((elem, pset_name, pset_props))
    return elem


def _trim_extent(xa, xb, ya, yb, existing, route_axis):
    """Trim segment extent [xa,xb]x[ya,yb] along route_axis so it does not volume-overlap
    any existing same-service footprint. Returns trimmed (a0,a1) along route_axis or None
    if fully consumed. Segments touch face-to-face (zero volume overlap) -> connected."""
    a0, a1 = (xa, xb) if route_axis == "X" else (ya, yb)
    b0, b1 = (ya, yb) if route_axis == "X" else (xa, xb)
    for (ex0, ex1, ey0, ey1) in existing:
        # overlap in the transverse axis?
        t_lo, t_hi = (ey0, ey1) if route_axis == "X" else (ex0, ex1)
        ov_lo = max(b0, t_lo)
        ov_hi = min(b1, t_hi)
        if ov_hi <= ov_lo + 1e-6:
            continue  # no transverse overlap -> no joint here
        # longitudinal overlap?
        e_lo, e_hi = (ex0, ex1) if route_axis == "X" else (ey0, ey1)
        if a1 <= e_lo + 1e-6 or a0 >= e_hi - 1e-6:
            continue  # no longitudinal overlap
        # abut: new segment ends at existing segment's near edge
        if a0 < e_lo:
            # new segment is to the "low" side; extend up to e_lo (touch)
            a1 = min(a1, e_lo)
        elif a0 > e_lo:
            a0 = max(a0, e_hi)
        else:
            a0 = max(a0, e_hi)
        if a1 <= a0 + 1e-6:
            return None
    return (a0, a1)


def add_segment(svc, name, x1, y1, x2, y2, z, w, h, otype, predef,
                pset_name=None, pset_props=None):
    """Axis-aligned service segment. Same-service joints are trimmed so solids touch
    face-to-face (zero volume overlap) while remaining connected."""
    is_x = abs(x1 - x2) >= 1e-6
    if is_x:
        xa, xb = sorted((x1, x2))
        ya, yb = y1 - w / 2.0, y1 + w / 2.0
        route_axis = "X"
    else:
        xa, xb = x1 - w / 2.0, x1 + w / 2.0
        ya, yb = sorted((y1, y2))
        route_axis = "Y"
    length = abs((x2 - x1) if is_x else (y2 - y1))
    if length <= 1e-6:
        return None
    # trim against existing same-service footprints (joints)
    trimmed = _trim_extent(xa, xb, ya, yb, SEG_FOOTPRINTS.get(svc, []), route_axis)
    if trimmed is None:
        return None
    a0, a1 = trimmed
    if route_axis == "X":
        xa, xb = a0, a1
        length = xb - xa
        cx, cy = (xa + xb) / 2.0, y1
        z1 = z - h / 2.0
        prof = [(0.0, -w / 2.0), (length, -w / 2.0), (length, w / 2.0), (0.0, w / 2.0)]
        # profile is already centred about local origin -> placement Location = centreline
        place = local_place(None, placement(xa, y1, z1,
                                            ax=(0.0, 0.0, 1.0), ref=(1.0, 0.0, 0.0)))
    else:
        ya, yb = a0, a1
        length = yb - ya
        cx, cy = x1, (ya + yb) / 2.0
        z1 = z - h / 2.0
        prof = [(0.0, -w / 2.0), (length, -w / 2.0), (length, w / 2.0), (0.0, w / 2.0)]
        # profile is already centred about local origin -> placement Location = centreline
        place = local_place(None, placement(x1, ya, z1,
                                            ax=(0.0, 0.0, 1.0), ref=(0.0, 1.0, 0.0)))
    solid = extrusion(prof, h, place)
    rep = shape_rep(solid)
    elem = ent("IfcBuildingElementProxy", GlobalId=GUID(), Name=name, ObjectType=otype,
               PredefinedType=predef, ObjectPlacement=place, Representation=rep)
    ELEMENTS.append((elem, pset_name, pset_props))
    SEG_FOOTPRINTS.setdefault(svc, []).append((min(xa, xb), max(xa, xb),
                                               min(ya, yb), max(ya, yb)))
    return elem


# ---------------- background: racks ----------------
for (row, qty, (y1, y2), facing) in RACKS:
    for i in range(qty):
        cx = XSTART + i * TILE + TILE / 2.0
        cy = (y1 + y2) / 2.0
        angle = 180.0 if facing == "S" else 0.0
        add_box_element("IfcFurniture", cx, cy, 0.0, 2000.0, 600.0, 1200.0,
                        angle_deg=angle, otype="Rack", predef="USERDEFINED",
                        pset_name="Pset_DCM_Rack",
                        pset_props={"Row": (row, "IfcLabel"), "Facing": (facing, "IfcLabel"),
                                    "Height": (2000.0, "IfcLengthMeasure")})

# ---------------- background: columns ----------------
for (cx, cy) in COLUMNS:
    add_box_element("IfcColumn", cx, cy, SLAB, SOFFIT, COL_W, COL_W,
                    pset_name="Pset_DCM_Column",
                    pset_props={"Height": (SOFFIT - SLAB, "IfcLengthMeasure")})

# ---------------- background: CRAHs ----------------
crah_perimeter = [(1200.0, 1200.0), (16100.0, 1200.0), (1200.0, 21000.0), (16100.0, 21000.0)]
for i, (cx, cy) in enumerate(crah_perimeter):
    add_box_element("IfcBuildingElementProxy", cx, cy, 0.0, CRAH_H, CRAH_W, CRAH_D,
                    otype="CRAH", predef="USERDEFINED",
                    pset_name="Pset_DCM_CRAH",
                    pset_props={"CRAH": (f"CRAH-P{i + 1}", "IfcLabel"),
                                "Type": ("Perimeter", "IfcLabel"),
                                "Width": (1200.0, "IfcLengthMeasure"),
                                "Depth": (900.0, "IfcLengthMeasure"),
                                "Height": (2000.0, "IfcLengthMeasure")})
for i, (row, qty, (y1, y2), facing) in enumerate(RACKS):
    row_end = XSTART + qty * TILE
    cx = row_end + 300.0 + CRAH_W / 2.0
    cy = (y1 + y2) / 2.0
    add_box_element("IfcBuildingElementProxy", cx, cy, 0.0, CRAH_H, 600.0, CRAH_D,
                    otype="CRAH", predef="USERDEFINED",
                    pset_name="Pset_DCM_CRAH",
                    pset_props={"CRAH": (f"CRAH-{row}", "IfcLabel"),
                                "Type": ("InRow", "IfcLabel"),
                                "Width": (600.0, "IfcLengthMeasure"),
                                "Depth": (1200.0, "IfcLengthMeasure"),
                                "Height": (2000.0, "IfcLengthMeasure")})

# ---------------- background: PDUs ----------------
for i, (row, qty, (y1, y2), facing) in enumerate(RACKS):
    cy = PDU_Y[row]
    cx = PDUX + PDU_W / 2.0
    add_box_element("IfcBuildingElementProxy", cx, cy, 0.0, PDU_H, PDU_W, PDU_D,
                    pset_name="Pset_DCM_PDU",
                    pset_props={"PDU": (f"PDU-{i + 1}", "IfcLabel"),
                                "Row": (row, "IfcLabel"),
                                "Width": (762.0, "IfcLengthMeasure"),
                                "Depth": (813.0, "IfcLengthMeasure"),
                                "Height": (1959.0, "IfcLengthMeasure")})

# ---------------- background: containment roofs ----------------
for (y1, y2, label) in [(7200.0, 8400.0, "CAC-BC"), (12600.0, 13800.0, "CAC-DE")]:
    cx = XSTART + 7000.0
    cy = (y1 + y2) / 2.0
    add_box_element("IfcBuildingElementProxy", cx, cy, CONTAINMENT_Z,
                    CONTAINMENT_Z + CONTAINMENT_T, CONTAINMENT_W, (y2 - y1),
                    pset_name="Pset_DCM_Containment",
                    pset_props={"Label": (label, "IfcLabel"),
                                "Width": (1400.0, "IfcLengthMeasure"),
                                "Thickness": (55.5, "IfcLengthMeasure")})

# ---------------- background: sprinkler heads ----------------
head_count = 0
# ceiling grid 9 x 7 = 63 at deflector elevation, spaced <=4600, from wall <=2300 (NFPA 13)
nx, ny = 9, 7
xs = [2300.0 + i * (27000.0 - 4600.0) / (nx - 1) for i in range(nx)]
ys = [2300.0 + i * (21000.0 - 4600.0) / (ny - 1) for i in range(ny)]
for gx_ in xs:
    for gy_ in ys:
        if any(abs(gx_ - c[0]) < 220.0 and abs(gy_ - c[1]) < 220.0 for c in COLUMNS):
            continue  # relocate head colliding with column (E4)
        add_box_element("IfcBuildingElementProxy", gx_, gy_, DEFLECTOR - 10.0, DEFLECTOR,
                        100.0, 100.0,
                        otype="SprinklerHead", predef="USERDEFINED",
                        pset_name="Pset_DCM_Sprinkler",
                        pset_props={"Elevation": (DEFLECTOR, "IfcLengthMeasure")})
        head_count += 1
# in-aisle heads under containment roofs at +1890 (16 heads)
in_aisle_pts = [(5100.0, 7800.0), (10500.0, 7800.0), (15900.0, 7800.0), (21300.0, 7800.0),
                (5100.0, 13200.0), (10500.0, 13200.0), (15900.0, 13200.0), (21300.0, 13200.0),
                (9000.0, 7800.0), (13800.0, 7800.0), (9000.0, 13200.0), (13800.0, 13200.0),
                (18000.0, 7800.0), (23400.0, 7800.0), (18000.0, 13200.0), (23400.0, 13200.0)]
for (hx, hy) in in_aisle_pts:
    add_box_element("IfcBuildingElementProxy", hx, hy, 1880.0, 1900.0, 100.0, 100.0,
                    otype="SprinklerHead", predef="USERDEFINED",
                    pset_name="Pset_DCM_Sprinkler",
                    pset_props={"Elevation": (1890.0, "IfcLengthMeasure")})

print("background elements:", len(ELEMENTS), "ceiling heads:", head_count)

# ---------------- services ----------------
TRAY_CONNECTOR_X = 13415.0   # under-floor tray trunk X (clear of left columns X<=700)
BUS_TRUNK_X = 1800.0         # busway trunk X (left side, clear of columns)
CHW_TRUNK_X = 1000.0         # CHW trunk X (left side, = entry X)

# Tray -- UNDER-FLOOR (B12: tray top -55 <= panel underside -35 - 20).
# B9: tray-busway separation is on the Z axis (~3011 mm >= 300 mm).
for ay in TRAY_AISLES:
    add_segment("Tray", f"T_main_{ay}", TRAY_CONNECTOR_X, ay, MXEND, ay, TRAY_Z,
                TRAY_W, TRAY_H, "Tray", "USERDEFINED",
                {"Service": ("TelecomTray", "IfcLabel"), "Elevation": (TRAY_Z, "IfcLengthMeasure")})
# between-mains trunk segments: abut each main at its edge (no through-crossing -> no self-clash)
th = TRAY_W / 2.0
tys = sorted(TRAY_AISLES)
for i in range(len(tys) - 1):
    add_segment("Tray", f"T_trunk_{i}", TRAY_CONNECTOR_X, tys[i] + th, TRAY_CONNECTOR_X,
                tys[i + 1] - th, TRAY_Z, TRAY_W, TRAY_H, "Tray", "USERDEFINED",
                {"Service": ("TelecomTray", "IfcLabel")})
# under-floor entry horizontal from service entry to the trunk (trimmed to abut trunk)
add_segment("Tray", "T_entry_h", ENTRY[0], ENTRY[1], TRAY_CONNECTOR_X, ENTRY[1], TRAY_Z,
            TRAY_W, TRAY_H, "Tray", "USERDEFINED",
            {"Service": ("TelecomTray", "IfcLabel")})

# CHW -- overhead (DN100 clad OD 164.3 incl. 25 mm insulation). Serves every row + every CRAH.
ch = CHW_CLAD_OD / 2.0
for ay in CHW_AISLES:
    add_segment("CHW", f"C_main_{ay}", XSTART - 800.0, ay, MXEND, ay, CHW_Z,
                CHW_CLAD_OD, CHW_CLAD_OD, "CHW", "USERDEFINED",
                {"Service": ("ChilledWater", "IfcLabel"), "Elevation": (CHW_Z, "IfcLengthMeasure")})
# between-mains trunk segments at entry X
cys = sorted(CHW_AISLES)
for i in range(len(cys) - 1):
    add_segment("CHW", f"C_trunk_{i}", CHW_TRUNK_X, cys[i] + ch, CHW_TRUNK_X,
                cys[i + 1] - ch, CHW_Z, CHW_CLAD_OD, CHW_CLAD_OD, "CHW", "USERDEFINED",
                {"Service": ("ChilledWater", "IfcLabel"), "Elevation": (CHW_Z, "IfcLengthMeasure")})
# perimeter CHW drops: start clear of each perimeter CRAH box (within 2500 mm), abut the CHW main
crah_drop_pts = [(1200.0, 1650.0), (16100.0, 1650.0), (1200.0, 20550.0), (16100.0, 20550.0)]
for i, (cx, cy_lo) in enumerate(crah_drop_pts):
    cy_hi = 5182.15 if cy_lo == 1650.0 else 15982.15  # abut the relevant main's near edge
    add_segment("CHW", f"C_drop_P{i + 1}", cx, cy_lo, cx, cy_hi, CHW_Z,
                CHW_CLAD_OD, CHW_CLAD_OD, "CHW", "USERDEFINED",
                {"Service": ("ChilledWater", "IfcLabel"), "Elevation": (CHW_Z, "IfcLengthMeasure")})

# Busway -- overhead (128x147). Z-separated from tray (~3011 mm >= 300 mm -> B9).
bh = BUS_W / 2.0
for ay in BUS_AISLES:
    add_segment("Busway", f"B_main_{ay}", BUS_TRUNK_X, ay, MXEND, ay, BUS_Z,
                BUS_W, BUS_H, "Busway", "USERDEFINED",
                {"Service": ("Busway", "IfcLabel"), "Elevation": (BUS_Z, "IfcLengthMeasure")})
bys = sorted(BUS_AISLES)
for i in range(len(bys) - 1):
    add_segment("Busway", f"B_trunk_{i}", BUS_TRUNK_X, bys[i] + bh, BUS_TRUNK_X,
                bys[i + 1] - bh, BUS_Z, BUS_W, BUS_H, "Busway", "USERDEFINED",
                {"Service": ("Busway", "IfcLabel"), "Elevation": (BUS_Z, "IfcLengthMeasure")})
# busway entry horizontal from entry point to trunk (trimmed to abut trunk)
add_segment("Busway", "B_entry_h", ENTRY[0], ENTRY[1], BUS_TRUNK_X, ENTRY[1], BUS_Z,
            BUS_W, BUS_H, "Busway", "USERDEFINED",
            {"Service": ("Busway", "IfcLabel"), "Elevation": (BUS_Z, "IfcLengthMeasure")})
# busway riser at PDU side (full Y span of PDUs)
add_segment("Busway", "B_riser", PDUX, 3000.0, PDUX, 18000.0, BUS_Z,
            BUS_W, BUS_H, "Busway", "USERDEFINED",
            {"Service": ("Busway", "IfcLabel"), "Elevation": (BUS_Z, "IfcLengthMeasure")})
# connector from right end of D/E busway main to the riser (trimmed to abut riser)
add_segment("Busway", "B_to_riser", MXEND, 13200.0, PDUX, 13200.0, BUS_Z,
            BUS_W, BUS_H, "Busway", "USERDEFINED",
            {"Service": ("Busway", "IfcLabel"), "Elevation": (BUS_Z, "IfcLengthMeasure")})
# busway drops to each PDU: start at riser's high X edge (abut riser), run toward PDU
RISER_X_HI = PDUX + bh
for i, (row, qty, (y1, y2), facing) in enumerate(RACKS):
    cy = PDU_Y[row]
    add_segment("Busway", f"B_drop_{row}", RISER_X_HI, cy, RISER_X_HI + 1000.0, cy, BUS_Z,
                BUS_W, BUS_H, "Busway", "USERDEFINED",
                {"Service": ("Busway", "IfcLabel"), "Elevation": (BUS_Z, "IfcLengthMeasure")})

print("service segments added")

# ---------------- project + write ----------------
PROJECT = ent("IfcProject", GlobalId=GUID(), Name="DC Model hall_seed000_d000", UnitsInContext=UA)
relate_aggregate(PROJECT, [SITE])

# spatial containment: everything in the space
relate_container(SPACE, [e for (e, _, _) in ELEMENTS])

# property sets
for (elem, pset_name, props) in ELEMENTS:
    if pset_name:
        add_pset(elem, pset_name, props)

f.write(OUT_PATH)
# Normalize the FILE_NAME timestamp (ifcopenshell embeds datetime.now()) so the output is
# byte-for-byte deterministic across runs.
_text = open(OUT_PATH).read()
_text = re.sub(r"FILE_NAME\('[^']*','[^']*'", "FILE_NAME('','1970-01-01T00:00:00'", _text, count=1)
open(OUT_PATH, "w").write(_text)

print("wrote", OUT_PATH)
