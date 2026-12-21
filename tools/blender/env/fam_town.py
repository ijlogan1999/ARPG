"""fam_town.py - New England 1920s building kit (kit: Harbor) + assembled building shells.

Wall modules: 4 m wide x 4 m tall (one storey = 4 m, LEVELS §6) x 0.3 m thick.
Pivot: bottom-centre of the OUTER face; outer face looks Blender -Y (Unity +Z), wall thickness
runs +Y (Unity -Z). Doors are 2.0 m clear x 2.6 m (NavMesh rule: doors 2 m clear).
Roof modules: 40 deg pitch, 4 m along the ridge x 4 m run (3.36 m rise), pivot at the eave
line on top of the wall's outer face.
"""
import math

from mathutils import Vector

from common import rot, T
from kit import piece

FAM = "Town"
H = 4.0          # storey height
TH = 0.3         # wall thickness
PITCH = 40.0
RISE4 = 4.0 * math.tan(math.radians(PITCH))


# --------------------------------------------------------------------------- wall core
def solid_with_openings(mb, x0, x1, z0, z1, y0, y1, openings, mid):
    """Boxes filling [x0,x1]x[z0,z1] except rectangular openings [(ox0, ox1, oz0, oz1)]."""
    xs = sorted({x0, x1} | {o[0] for o in openings} | {o[1] for o in openings})
    xs = [x for x in xs if x0 <= x <= x1]
    faces = set()
    for xa, xb in zip(xs, xs[1:]):
        if xb - xa < 1e-4:
            continue
        cuts = sorted((o[2], o[3]) for o in openings if o[0] <= xa + 1e-5 and o[1] >= xb - 1e-5)
        z = z0
        for (a, b) in cuts:
            if a > z + 1e-4:
                faces |= mb.boxmm((xa, y0, z), (xb, y1, a), mid)
            z = max(z, b)
        if z < z1 - 1e-4:
            faces |= mb.boxmm((xa, y0, z), (xb, y1, z1), mid)
    return faces


def window(mb, cx, z0, w, h, shutters=False, t=TH, muntins=True):
    tr = "trim_paint"
    fw = 0.1
    # exterior casing + sill + drip cap
    mb.boxmm((cx - w / 2 - fw, -0.04, z0 - 0.02), (cx - w / 2, 0.0, z0 + h + fw), tr)
    mb.boxmm((cx + w / 2, -0.04, z0 - 0.02), (cx + w / 2 + fw, 0.0, z0 + h + fw), tr)
    mb.boxmm((cx - w / 2 - fw - 0.05, -0.08, z0 + h + fw), (cx + w / 2 + fw + 0.05, 0.0, z0 + h + fw + 0.06), tr)
    mb.boxmm((cx - w / 2 - 0.08, -0.1, z0 - 0.06), (cx + w / 2 + 0.08, t * 0.5, z0), tr)
    # two sashes (6-over-6), glass set back in the reveal
    gy = t * 0.45
    mb.quad([(cx - w / 2, gy, z0), (cx + w / 2, gy, z0), (cx + w / 2, gy, z0 + h), (cx - w / 2, gy, z0 + h)], "glass_grimy")
    s = 0.05
    for (a, b) in ((z0, z0 + h / 2), (z0 + h / 2, z0 + h)):
        mb.boxmm((cx - w / 2, gy - 0.03, a), (cx + w / 2, gy + 0.01, a + s), tr)
        mb.boxmm((cx - w / 2, gy - 0.03, b - s), (cx + w / 2, gy + 0.01, b), tr)
        mb.boxmm((cx - w / 2, gy - 0.03, a), (cx - w / 2 + s, gy + 0.01, b), tr)
        mb.boxmm((cx + w / 2 - s, gy - 0.03, a), (cx + w / 2, gy + 0.01, b), tr)
        if muntins:
            for k in (1, 2):
                x = cx - w / 2 + w * k / 3
                mb.boxmm((x - 0.012, gy - 0.02, a), (x + 0.012, gy, b), tr)
            zm = (a + b) / 2
            mb.boxmm((cx - w / 2, gy - 0.02, zm - 0.012), (cx + w / 2, gy, zm + 0.012), tr)
    if shutters:
        for sgn in (-1, 1):
            xa = cx + sgn * (w / 2 + fw + 0.02)
            xb = xa + sgn * (w / 2 + 0.02)
            lo, hi = min(xa, xb), max(xa, xb)
            mb.boxmm((lo, -0.07, z0), (hi, -0.04, z0 + h), "clapboard_painted_green")
            for k in range(1, 4):
                z = z0 + h * k / 4
                mb.boxmm((lo + 0.03, -0.085, z - 0.02), (hi - 0.03, -0.07, z + 0.02), "clapboard_painted_green")


def door(mb, cx, w, h, z0=0.0, leaves=2, open_=False, t=TH, mat="wood_dark"):
    tr = "trim_paint"
    fw = 0.12
    mb.boxmm((cx - w / 2 - fw, -0.05, z0), (cx - w / 2, 0.0, z0 + h + fw), tr)
    mb.boxmm((cx + w / 2, -0.05, z0), (cx + w / 2 + fw, 0.0, z0 + h + fw), tr)
    mb.boxmm((cx - w / 2 - fw - 0.06, -0.1, z0 + h + fw), (cx + w / 2 + fw + 0.06, 0.0, z0 + h + fw + 0.12), tr)
    mb.boxmm((cx - w / 2, -0.06, z0), (cx + w / 2, t, z0 + 0.04), "wood_dock_wet")   # threshold
    if open_:
        return
    lw = w / leaves
    dy = t * 0.5
    for i in range(leaves):
        xa = cx - w / 2 + i * lw
        mb.boxmm((xa + 0.005, dy - 0.03, z0 + 0.04), (xa + lw - 0.005, dy + 0.03, z0 + h), mat)
        # raised panels: 2 lower, 1 glazed upper
        for (za, zb) in ((0.15, 0.95), (1.05, 1.6)):
            mb.boxmm((xa + 0.12, dy - 0.045, z0 + za), (xa + lw - 0.12, dy - 0.03, z0 + zb), mat)
        mb.quad([(xa + 0.15, dy - 0.031, z0 + 1.75), (xa + lw - 0.15, dy - 0.031, z0 + 1.75),
                 (xa + lw - 0.15, dy - 0.031, z0 + h - 0.15), (xa + 0.15, dy - 0.031, z0 + h - 0.15)], "glass_grimy")
        kx = xa + (lw - 0.12 if i == 0 else 0.12)
        mb.sphere((kx, dy - 0.07, z0 + 1.05), 0.035, "brass_tarnished", seg=8, rings=5)


def wall(mb, kind="plain", ext="clapboard_weathered", inner="plaster_stained", w=4.0, h=H, t=TH,
         shutters=True, base_trim=True):
    """One wall module in local space (outer face y=0 facing -Y)."""
    ops = []
    x0, x1 = -w / 2, w / 2
    if kind == "window":
        ops = [(-0.55, 0.55, 1.0, 2.6)]
    elif kind == "window2":
        ops = [(-1.4, -0.4, 1.0, 2.6), (0.4, 1.4, 1.0, 2.6)]
    elif kind in ("door", "doorway"):
        ops = [(-1.0, 1.0, 0.0, 2.6)]
    elif kind == "shop":
        ops = [(-1.85, 0.35, 0.6, 2.7), (0.55, 1.75, 0.0, 2.7)]
    elif kind == "loading":
        ops = [(-1.5, 1.5, 0.0, 3.0)]
    elif kind == "damaged":
        ops = [(-0.6, 1.0, 0.7, 2.6)]
    elif kind == "ratcrack":
        ops = [(0.6, 0.95, 0.0, 0.22)]
    body = solid_with_openings(mb, x0, x1, 0.0, h, 0.0, t, ops, ext)
    mb.assign_by_normal(body, mb.xf.to_3x3() @ Vector((0, 1, 0)), inner)
    # reveals of openings in trim
    if ext.startswith("clapboard") and base_trim:
        mb.boxmm((x0, -0.035, 0.0), (x1, 0.0, 0.22), "trim_paint")            # skirt board
        mb.boxmm((x0, -0.05, h - 0.25), (x1, 0.0, h), "trim_paint")           # frieze / storey band
    if kind == "window":
        window(mb, 0.0, 1.0, 1.1, 1.6, shutters=shutters and ext.startswith("clapboard"))
    elif kind == "window2":
        for cx in (-0.9, 0.9):
            window(mb, cx, 1.0, 1.0, 1.6, shutters=False)
    elif kind == "door":
        door(mb, 0.0, 2.0, 2.6)
    elif kind == "doorway":
        door(mb, 0.0, 2.0, 2.6, open_=True)
    elif kind == "shop":
        window(mb, -0.75, 0.6, 2.2, 2.1, muntins=False)
        door(mb, 1.15, 1.2, 2.7, leaves=1, mat="clapboard_painted_green")
        mb.boxmm((-1.95, -0.12, 0.0), (0.45, 0.0, 0.6), "clapboard_painted_green")   # stall riser
        mb.boxmm((-2.0, -0.2, 2.95), (2.0, 0.0, 3.55), "clapboard_painted_green")    # sign board
        mb.boxmm((-2.0, -0.24, 2.9), (2.0, 0.0, 2.95), "trim_paint")
        mb.boxmm((-2.0, -0.24, 3.55), (2.0, 0.0, 3.62), "trim_paint")
    elif kind == "loading":
        # rusted iron sliding door hung on an exterior rail, half open
        mb.boxmm((-2.0, -0.12, 3.05), (2.0, -0.04, 3.15), "iron_rusted")
        mb.boxmm((-0.3, -0.12, 0.02), (2.0, -0.07, 3.05), "iron_rusted")
        for i in range(9):
            x = -0.2 + i * 0.25
            mb.boxmm((x, -0.14, 0.02), (x + 0.06, -0.12, 3.05), "iron_rusted")
    elif kind == "damaged":
        r = mb.rng
        for i in range(10):
            z = 0.7 + 0.154 * (i + 0.5) * 1.2
            if z > 2.55:
                break
            for side in (-1, 1):
                L = 0.1 + r.random() * 0.45
                xe = -0.6 if side < 0 else 1.0
                xa, xb = (xe, xe + L) if side < 0 else (xe - L, xe)
                m = rot(0, r.uniform(-6, 6), r.uniform(-8, 8))
                mb.box(((xa + xb) / 2, 0.02 + r.random() * 0.04, z), (xb - xa, 0.03, 0.14), ext if r.random() < 0.6 else "wood_dock_wet", m=m)
        # splinters on the floor
        for i in range(5):
            mb.box((r.uniform(-0.8, 1.2), r.uniform(-0.6, -0.1), 0.02), (r.uniform(0.3, 0.9), 0.14, 0.03), ext,
                   m=rot(0, 0, r.uniform(0, 180)))


WALLS = [
    ("Clapboard", "clapboard_weathered", ["plain", "window", "window2", "door", "doorway", "shop", "damaged"]),
    ("ClapboardGreen", "clapboard_painted_green", ["plain", "window", "door", "shop"]),
    ("Brick", "brick_red", ["plain", "window2", "loading", "damaged"]),
    ("Plaster", "plaster_stained", ["plain", "doorway", "crawler", "ratcrack"]),
]
KIND_NAME = {"plain": "Plain", "window": "Window", "window2": "Window2", "door": "Door", "doorway": "Doorway",
             "shop": "Shopfront", "damaged": "Damaged", "loading": "LoadingDoor", "crawler": "CrawlerBreakable",
             "ratcrack": "RatCrack"}

for _mat_name, _ext, _kinds in WALLS:
    for _kind in _kinds:
        def _mk(mat_name=_mat_name, ext=_ext, kind=_kind):
            pid = f"EN_Harbor_Wall_{mat_name}_{KIND_NAME[kind]}"
            tags = []
            if kind in ("door", "doorway"):
                tags.append("door_2m_clear")
            if kind == "crawler":
                tags.append("spawner_crawler_anchor")
            if kind == "ratcrack":
                tags.append("spawner_rat_crack")

            @piece(pid, FAM, cls="module", snap=4, pivot="wall", tags=tags)
            def _(mb):
                inner = "plaster_stained"
                k = kind
                if kind == "crawler":
                    k = "plain"
                wall(mb, k, ext=ext, inner=inner, base_trim=ext.startswith("clapboard"))
                if kind == "crawler":
                    # breakable plaster section: cracked outline proud of the face, anchor socket
                    r = mb.rng
                    for i in range(14):
                        a = i / 14 * 2 * math.pi
                        x = 0.2 + math.cos(a) * 0.8
                        z = 1.6 + math.sin(a) * 1.1
                        mb.box((x, -0.01, z), (0.25 + r.random() * 0.15, 0.03, 0.05), "wood_dark",
                               m=rot(0, -math.degrees(a) + 90 + r.uniform(-20, 20), 0))
                    mb.socket("socket_crawler_anchor", (0.2, -0.05, 1.6))
                if kind == "ratcrack":
                    mb.socket("socket_rat_crack", (0.78, -0.05, 0.1))
        _mk()


@piece("EN_Harbor_Trim_CornerBoard_4m", FAM, cls="prop", snap=4, pivot="corner",
       note="L-shaped corner boards for the outer corner of two clapboard walls")
def _(mb):
    mb.boxmm((-0.16, -0.04, 0), (0.0, 0.0, H), "trim_paint")
    mb.boxmm((-0.04, 0.0, 0), (0.0, 0.16, H), "trim_paint")
    mb.boxmm((0.0, -0.04, 0), (0.04, 0.0, H), "trim_paint")


@piece("EN_Harbor_Foundation_Granite_4m", FAM, cls="module", snap=4, pivot="wall",
       note="0.6 m granite plinth; place walls on top at y = 0.6")
def _(mb):
    for i in range(4):
        mb.boxmm((-2 + i + 0.005, -0.05, -0.3), (-1 + i - 0.005, 0.35, 0.6), "stone_granite")


# --------------------------------------------------------------------------- floors, stairs
@piece("EN_Harbor_Floor_Wood_4x4", FAM, cls="tile", snap=4, pivot="tile")
def _(mb):
    mb.boxmm((-2, -2, -0.15), (2, 2, 0), "wood_floor")


@piece("EN_Harbor_Floor_Wood_Rotten_4x4", FAM, cls="tile", snap=4, pivot="tile",
       tags=["hole_1.6m"], note="rotten hole roughly 1.6 x 1.2 m off-centre")
def _(mb):
    ops = [(-0.6, 1.0, -0.8, 0.4)]
    # floor as strips around the hole (x by y)
    xs = [-2, -0.6, 1.0, 2]
    for xa, xb in zip(xs, xs[1:]):
        if xa == -0.6:
            mb.boxmm((xa, -2, -0.15), (xb, -0.8, 0), "wood_floor")
            mb.boxmm((xa, 0.4, -0.15), (xb, 2, 0), "wood_floor")
        else:
            mb.boxmm((xa, -2, -0.15), (xb, 2, 0), "wood_floor")
    r = mb.rng
    for i in range(7):
        y = -0.8 + 0.2 * i + 0.1
        L = 0.2 + r.random() * 0.6
        mb.box((-0.6 + L / 2, y, -0.04 - r.random() * 0.1), (L, 0.18, 0.04), "wood_floor",
               m=rot(r.uniform(-4, 4), r.uniform(5, 20), 0))
    # exposed joists
    for x in (-0.2, 0.6):
        mb.boxmm((x - 0.05, -2, -0.4), (x + 0.05, 2, -0.15), "wood_dock_wet")


@piece("EN_Harbor_Stair_Interior_4m", FAM, cls="module", snap=2, pivot="edge",
       note="2 m wide, 4 m run, 4 m rise; climbs toward Unity -Z (into the piece)")
def _(mb):
    n = 16
    for i in range(n):
        y0 = i * 0.25
        mb.boxmm((-0.95, y0, 0), (0.95, y0 + 0.28, (i + 1) * 0.25), "wood_floor")
    for sx in (-1.0, 0.95):
        mb.box((sx + 0.025, 2.0, 2.15), (0.05, 5.66, 0.3), "wood_dark", m=rot(45, 0, 0))
    # handrail + balusters on +x side
    for i in range(0, n, 2):
        y = i * 0.25 + 0.12
        mb.boxmm((0.9, y - 0.02, (i + 1) * 0.25), (0.94, y + 0.02, (i + 1) * 0.25 + 0.9), "wood_dark")
    mb.box((0.92, 2.0, 0.25 + 2.0 + 0.9 - 0.05), (0.07, 5.66, 0.06), "wood_dark", m=rot(45, 0, 0))


# --------------------------------------------------------------------------- roofs
def roof_slope(mb, length=4.0, run=4.0, over_eave=0.4, over_side=0.0, mid="roof_shingle", thick=0.15,
               corrugated=False):
    a = math.radians(PITCH)
    L = run / math.cos(a) + over_eave
    ny, nz = -math.sin(a), math.cos(a)
    c0 = Vector((0, -over_eave * math.cos(a), -over_eave * math.sin(a)))
    c1 = Vector((0, run, run * math.tan(a)))
    mid_pt = (c0 + c1) / 2 + Vector((0, ny, nz)) * (thick / 2)
    mb.box(mid_pt, (length + 2 * over_side, L, thick), mid, m=rot(PITCH, 0, 0))
    if corrugated:
        n = int(length / 0.15)
        for i in range(n):
            x = -length / 2 + (i + 0.5) * length / n
            p = mid_pt + Vector((0, ny, nz)) * (thick / 2 + 0.015)
            mb.box((x, p.y, p.z), (0.04, L, 0.03), mid, m=rot(PITCH, 0, 0))
    # fascia
    e = c0 + Vector((0, ny, nz)) * 0.0
    mb.box((0, e.y - 0.02, e.z - 0.05), (length + 2 * over_side, 0.04, 0.22), "trim_paint")


@piece("EN_Harbor_Roof_Shingle_Slope_4x4", FAM, cls="module", snap=4, pivot="edge",
       note="40 deg; pivot on the eave line; rises 3.36 m toward Unity -Z; 0.4 m eave overhang")
def _(mb):
    roof_slope(mb)


@piece("EN_Harbor_Roof_Corrugated_Slope_4x4", FAM, cls="module", snap=4, pivot="edge",
       note="rusted corrugated iron variant of the 40 deg slope")
def _(mb):
    roof_slope(mb, mid="iron_rusted", thick=0.06, corrugated=True)


@piece("EN_Harbor_Roof_Ridge_4m", FAM, cls="prop", snap=4, pivot="edge", note="ridge cap; pivot at the ridge line")
def _(mb):
    for s in (-1, 1):
        mb.box((0, s * 0.09, 0.08), (4.0, 0.24, 0.05), "roof_shingle", m=rot(-s * PITCH, 0, 0))


@piece("EN_Harbor_Roof_GableEnd_8m", FAM, cls="module", snap=4, pivot="wall",
       note="clapboard gable triangle for an 8 m deep building; sits on the end wall top")
def _(mb):
    gable(mb, 8.0)


def gable(mb, depth, ext="clapboard_weathered", window_=True):
    rise = depth / 2 * math.tan(math.radians(PITCH))
    f = mb.poly_prism([(-depth / 2, 0), (depth / 2, 0), (0, rise)], 0.0, TH, ext)
    mb.assign_by_normal(f, mb.xf.to_3x3() @ Vector((0, 1, 0)), "plaster_stained")
    L = math.hypot(depth / 2, rise) + 0.45
    for s in (-1, 1):
        mb.box((s * depth / 4 + s * 0.15, -0.05, rise / 2 + 0.05), (L, 0.05, 0.2), "trim_paint",
               m=rot(0, s * PITCH, 0))
    if window_ and rise > 2.0:
        window(mb, 0.0, rise * 0.3, 0.8, 1.0, muntins=False)


@piece("EN_Harbor_Roof_Dormer", FAM, cls="module", snap=2, pivot="edge",
       note="gabled dormer to sit on a 40 deg slope; front looks Unity +Z")
def _(mb):
    w, d, h = 1.6, 1.8, 1.5
    mb.boxmm((-w / 2, 0, 0), (w / 2, d, h), "clapboard_weathered")
    window(mb, 0, 0.35, 0.8, 0.9, muntins=True, t=0.1)
    rise = w / 2 * math.tan(math.radians(PITCH))
    for s in (-1, 1):
        L = math.hypot(w / 2, rise) + 0.15
        mb.box((s * w / 4, d / 2 - 0.1, h + rise / 2 + 0.05), (L, d + 0.3, 0.1), "roof_shingle", m=rot(0, s * PITCH, 0))
    mb.poly_prism([(-w / 2, h), (w / 2, h), (0, h + rise)], 0.0, 0.1, "clapboard_weathered")


@piece("EN_Harbor_Chimney_Brick", FAM, cls="prop", snap=2, pivot="bottom_centre")
def _(mb):
    mb.boxmm((-0.45, -0.35, 0), (0.45, 0.35, 3.0), "brick_red")
    mb.boxmm((-0.52, -0.42, 3.0), (0.52, 0.42, 3.12), "brick_red")
    for x in (-0.2, 0.2):
        mb.cyl((x, 0, 3.12), 0.1, 0.35, "iron_rusted", seg=8)


@piece("EN_Harbor_Porch_4m", FAM, cls="module", snap=4, pivot="wall",
       note="4 m porch bay against a wall: deck at 0.6 m, steps, posts, rail, shed roof to 3.4 m")
def _(mb):
    porch(mb, 4.0, 2.4)


def porch(mb, w, d, deck=0.6, steps=True):
    mb.boxmm((-w / 2, -d, deck - 0.12), (w / 2, 0, deck), "wood_dock_wet")
    for x in (-w / 2 + 0.1, w / 2 - 0.1):
        mb.boxmm((x - 0.08, -d + 0.02, 0), (x + 0.08, -d + 0.18, deck), "stone_granite")
        mb.cyl((x, -d + 0.1, deck), 0.08, 2.8, "trim_paint", seg=8)
    if steps:
        for i in range(3):
            z = deck - (i + 1) * 0.2
            mb.boxmm((-0.8, -d - (i + 1) * 0.3, z - 0.05), (0.8, -d - i * 0.3, z + 0.2 - 0.05), "wood_dock_wet")
    for x0, x1 in ((-w / 2 + 0.1, -0.85), (0.85, w / 2 - 0.1)):
        mb.boxmm((x0, -d + 0.07, deck + 0.85), (x1, -d + 0.13, deck + 0.9), "trim_paint")
        mb.boxmm((x0, -d + 0.07, deck + 0.1), (x1, -d + 0.13, deck + 0.14), "trim_paint")
        n = int((x1 - x0) / 0.15)
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            mb.boxmm((x - 0.02, -d + 0.08, deck + 0.14), (x + 0.02, -d + 0.12, deck + 0.85), "trim_paint")
    a = math.radians(14)
    L = (d + 0.4) / math.cos(a)
    zc = deck + 2.8 + (d + 0.4) / 2 * math.tan(a)
    mb.box((0, -(d + 0.4) / 2, zc + 0.05), (w, L, 0.08), "roof_shingle", m=rot(14, 0, 0))
    mb.boxmm((-w / 2, -d - 0.05, deck + 2.75), (w / 2, -d + 0.15, deck + 2.95), "trim_paint")


# --------------------------------------------------------------------------- assembled buildings
def building(mb, W, D, storeys, plan, ext="clapboard_weathered", roof="gable", chimney=True, plinth=0.4,
             porch_front=False, roof_mat="roof_shingle"):
    """Assemble a shell from wall modules. plan(side, storey, bay) -> wall kind.
    Sides: 'front' (-Y), 'back' (+Y), 'left' (-X), 'right' (+X). Pivot: footprint centre at ground."""
    # plinth
    mb.boxmm((-W / 2 - 0.05, -D / 2 - 0.05, -0.3), (W / 2 + 0.05, D / 2 + 0.05, plinth), "stone_granite")
    sides = [("front", W, (0, -D / 2), 0), ("back", W, (0, D / 2), 180), ("left", D, (-W / 2, 0), -90),
             ("right", D, (W / 2, 0), 90)]
    for s in range(storeys):
        z = plinth + s * H
        for name, length, (cx, cy), rz in sides:
            nb = int(round(length / 4))
            for b in range(nb):
                off = -length / 2 + 2 + 4 * b
                kind = plan(name, s, b, nb)
                with mb.at(T(cx, cy, z) @ rot(0, 0, rz) @ T(off, 0, 0)):
                    wall(mb, kind, ext=ext, shutters=(name in ("front", "back")))
        if s > 0:
            mb.boxmm((-W / 2 + TH, -D / 2 + TH, z - 0.15), (W / 2 - TH, D / 2 - TH, z), "wood_floor")
    # corner boards
    top = plinth + storeys * H
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * (W / 2 + 0.04), sx * (W / 2 - 0.16)))
            y0, y1 = sorted((sy * (D / 2 + 0.04), sy * (D / 2 - 0.16)))
            mb.boxmm((x0, y0, plinth), (x1, y1, top), "trim_paint")
    if roof == "gable":
        run = D / 2
        with mb.at(T(0, -D / 2, top)):
            roof_slope_run(mb, W, run, roof_mat)
        with mb.at(T(0, D / 2, top) @ rot(0, 0, 180)):
            roof_slope_run(mb, W, run, roof_mat)
        rise = run * math.tan(math.radians(PITCH))
        for rz, x in ((-90, -W / 2), (90, W / 2)):
            with mb.at(T(x, 0, top) @ rot(0, 0, rz)):
                gable(mb, D, ext=ext)
        for s in (-1, 1):
            mb.box((0, s * 0.09, top + rise + 0.08), (W + 0.6, 0.24, 0.05), roof_mat, m=rot(-s * PITCH, 0, 0))
        if chimney:
            mb.boxmm((W / 2 - 1.6, 0.6, top + rise - 1.0), (W / 2 - 0.8, 1.2, top + rise + 1.2), "brick_red")
            mb.boxmm((W / 2 - 1.66, 0.54, top + rise + 1.2), (W / 2 - 0.74, 1.26, top + rise + 1.3), "brick_red")
    elif roof == "flat":
        mb.boxmm((-W / 2 - 0.1, -D / 2 - 0.1, top), (W / 2 + 0.1, D / 2 + 0.1, top + 0.25), "iron_painted_black")
        mb.boxmm((-W / 2 - 0.2, -D / 2 - 0.2, top + 0.25), (W / 2 + 0.2, D / 2 + 0.2, top + 0.55), "trim_paint")
    if porch_front:
        with mb.at(T(0, -D / 2, plinth - 0.6 + 0.0)):
            porch(mb, W, 2.4, deck=0.6, steps=True)


def roof_slope_run(mb, W, run, mat):
    a = math.radians(PITCH)
    over = 0.45
    L = run / math.cos(a) + over
    ny, nz = -math.sin(a), math.cos(a)
    c0 = Vector((0, -over * math.cos(a), -over * math.sin(a)))
    c1 = Vector((0, run, run * math.tan(a)))
    m = (c0 + c1) / 2 + Vector((0, ny, nz)) * 0.075
    mb.box(m, (W + 0.6, L, 0.15), mat, m=rot(PITCH, 0, 0))
    mb.box((0, c0.y - 0.02, c0.z - 0.05), (W + 0.6, 0.04, 0.22), "trim_paint")


def _plan_house(side, s, b, nb):
    if side == "front" and s == 0:
        return "door" if b == nb // 2 else "window"
    if side == "back" and s == 0 and b == 0:
        return "door"
    return "window"


@piece("EN_Harbor_Building_House_1Storey", FAM, cls="building", snap=4,
       note="8 x 8 m gable cottage, front door (Unity +Z side), chimney")
def _(mb):
    building(mb, 8, 8, 1, lambda si, s, b, nb: "door" if (si == "front" and b == 0) else "window")


@piece("EN_Harbor_Building_House_2Storey", FAM, cls="building", snap=4,
       note="12 x 8 m Federal-style clapboard house, 2 storeys, centre door")
def _(mb):
    building(mb, 12, 8, 2, _plan_house)


@piece("EN_Harbor_Building_Shop_2Storey", FAM, cls="building", snap=4,
       note="8 x 8 m green shopfront with flat over the shop")
def _(mb):
    def plan(side, s, b, nb):
        if side == "front" and s == 0:
            return "shop"
        if side == "front":
            return "window2"
        return "window" if side != "back" or s else "door"
    building(mb, 8, 8, 2, plan, ext="clapboard_painted_green", chimney=True)


@piece("EN_Harbor_Building_Hotel_3Storey", FAM, cls="building", snap=4,
       note="12 x 12 m three-storey Victorian hotel shell with full-width porch (Lamplight Hotel stand-in)",
       tags=["haven_candidate"])
def _(mb):
    def plan(side, s, b, nb):
        if side == "front" and s == 0 and b == 1:
            return "door"
        if side == "front":
            return "window2" if s > 0 else "window"
        return "window"
    building(mb, 12, 12, 3, plan, porch_front=True)
    mb.socket("socket_haven_lamp", (0.0, -6.0 - 2.3, 0.4 + 2.6))


@piece("EN_Harbor_Building_Warehouse_Brick", FAM, cls="building", snap=4,
       note="16 x 8 m single-storey brick cannery shed, loading door, corrugated gable roof")
def _(mb):
    def plan(side, s, b, nb):
        if side == "front":
            return "loading" if b == 1 else "window2"
        return "plain" if side in ("left", "right") else "window2"
    building(mb, 16, 8, 1, plan, ext="brick_red", chimney=False, roof_mat="iron_rusted")


@piece("EN_Farm_Building_Barn", FAM, cls="building", snap=4,
       note="12 x 8 m weathered barn with loading doors, hayloft gable window")
def _(mb):
    def plan(side, s, b, nb):
        if side == "front" and b == 1:
            return "loading"
        return "plain"
    building(mb, 12, 8, 1, plan, ext="clapboard_weathered", chimney=False, plinth=0.2)
