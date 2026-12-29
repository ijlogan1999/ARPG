"""fam_dock.py - waterfront kit (kit: Harbor / Saltworks): pier decks, stairs, seawall, causeway,
net rack, derrick crane.

Pier decks: top of planks at z = 0, pivot at the deck centre; pilings 0.4 m dia every 2 m
(at +-1 m in both axes, so tiled decks keep 2 m spacing), driven 4.5 m down.
Seawall: pivot at the bottom-centre of the sea face (Unity +Z = seaward), top at +3 m.
"""
import math

from common import fbm3, rot, T
from kit import piece

FAM = "Dock"


def piling(mb, x, y, top=-0.05, bottom=-4.5, lean=(0, 0)):
    p0 = (x, y, bottom)
    p1 = (x + lean[0], y + lean[1], top)
    mb.cyl_between(p0, p1, 0.2, "wood_dock_wet", seg=10)
    mb.cyl((x + lean[0] * 0.75, y + lean[1] * 0.75, -1.7), 0.215, 0.9, "net", seg=10)   # kelp / barnacle band


def deck(mb, w, d, broken=False, piles=True):
    n = int(round(d / 0.2))
    r = mb.rng
    holes = set()
    if broken:
        holes = {i for i in range(n) if r.random() < 0.3}
    for i in range(n):
        y0 = -d / 2 + i * 0.2 + 0.005
        y1 = y0 + 0.19
        if i in holes:
            # broken stub: a short plank end hanging down
            if r.random() < 0.6:
                L = 0.4 + r.random() * 0.8
                side = -1 if r.random() < 0.5 else 1
                x = side * (w / 2 - L / 2)
                mb.box((x, (y0 + y1) / 2, -0.08), (L, 0.19, 0.05), "wood_dock_wet",
                       m=rot(0, side * r.uniform(8, 25), r.uniform(-3, 3)))
            continue
        tilt = rot(r.uniform(-0.6, 0.6), 0, r.uniform(-0.4, 0.4)) if broken else None
        mb.box((r.uniform(-0.02, 0.02), (y0 + y1) / 2, -0.025), (w - 0.02, 0.19, 0.05), "wood_dock_wet", m=tilt)
    for x in (-w / 2 + 0.4, 0.0, w / 2 - 0.4):
        mb.boxmm((x - 0.08, -d / 2, -0.3), (x + 0.08, d / 2, -0.05), "wood_dock_wet")
    if piles:
        for x in (-1.0, 1.0):
            for y in ([-0.5] if d < 3 else [-1.0, 1.0]):
                lean = (r.uniform(-0.15, 0.15), r.uniform(-0.15, 0.15)) if broken else (0, 0)
                piling(mb, x, y, lean=lean)
                mb.boxmm((x - 0.25, y - 0.12, -0.42), (x + 0.25, y + 0.12, -0.3), "wood_dock_wet")


@piece("EN_Harbor_Pier_Deck_4x4", FAM, cls="tile", snap=4, pivot="tile", tags=["walkable"])
def _(mb):
    deck(mb, 4, 4)


@piece("EN_Harbor_Pier_Deck_4x2", FAM, cls="tile", snap=2, pivot="tile", tags=["walkable"])
def _(mb):
    deck(mb, 4, 2)


@piece("EN_Harbor_Pier_Deck_Broken_4x4", FAM, cls="tile", snap=4, pivot="tile", tags=["walkable_partial"],
       note="missing planks; NavMesh should treat gaps as holes")
def _(mb):
    deck(mb, 4, 4, broken=True)


@piece("EN_Harbor_Pier_Rail_4m", FAM, cls="prop", snap=4, pivot="edge")
def _(mb):
    for x in (-1.95, 0.0):
        mb.boxmm((x - 0.06, -0.06, 0), (x + 0.06, 0.06, 1.05), "wood_dock_wet")
    mb.boxmm((-2.0, -0.04, 0.95), (2.0, 0.04, 1.05), "wood_dock_wet")
    mb.boxmm((-2.0, -0.03, 0.5), (2.0, 0.03, 0.58), "wood_dock_wet")


@piece("EN_Harbor_Pier_Stairs_4m", FAM, cls="module", snap=4, pivot="edge",
       note="4 m wide, 4 m run, 4 m rise; bottom at the pivot, climbs toward Unity -Z to deck level +4")
def _(mb):
    n = 16
    for i in range(n):
        y = i * 0.25
        mb.boxmm((-1.9, y, (i + 1) * 0.25 - 0.05), (1.9, y + 0.3, (i + 1) * 0.25), "wood_dock_wet")
    for x in (-1.95, 0.0, 1.95):
        mb.box((x, 2.0, 2.0), (0.1, 5.66, 0.3), "wood_dock_wet", m=rot(45, 0, 0))
    for x in (-1.95, 1.95):
        for y in (0.2, 2.0, 3.8):
            mb.boxmm((x - 0.06, y - 0.06, y - 1.0), (x + 0.06, y + 0.06, y + 1.2), "wood_dock_wet")
        mb.box((x, 2.0, 2.0 + 1.1), (0.08, 5.66, 0.08), "wood_dock_wet", m=rot(45, 0, 0))
    for x in (-1.0, 1.0):
        piling(mb, x, 1.0, top=0.9, bottom=-3.0)
        piling(mb, x, 3.0, top=2.9, bottom=-3.0)


def ashlar_course(mb, x0, x1, z0, z1, y0, y1, offset, mid="stone_granite", block=1.0):
    x = x0 - offset
    while x < x1 - 1e-4:
        xa = max(x, x0)
        xb = min(x + block, x1)
        if xb - xa > 0.05:
            mb.boxmm((xa + 0.01, y0, z0 + 0.01), (xb - 0.01, y1, z1 - 0.01), mid)
        x += block


def seawall(mb, w=4.0):
    for k in range(3):
        ashlar_course(mb, -w / 2, w / 2, k * 0.9, (k + 1) * 0.9, 0.04 * (2 - k), 1.0, 0.5 * (k % 2))
    ashlar_course(mb, -w / 2, w / 2, 2.7, 3.0, -0.1, 1.0, 0.25, block=1.33)
    mb.boxmm((-w / 2, -0.02, 0.0), (w / 2, 0.12, 0.9), "net")      # weed band
    mb.boxmm((-w / 2, 1.0, 0.0), (w / 2, 1.2, 2.98), "stone_granite")


@piece("EN_Harbor_Seawall_Straight_4m", FAM, cls="module", snap=4, pivot="wall",
       note="granite seawall 4 x 1 x 3 m; quay top at +3 m; sea face looks Unity +Z")
def _(mb):
    seawall(mb)


@piece("EN_Harbor_Seawall_CornerOuter", FAM, cls="module", snap=4, pivot="corner",
       note="convex corner at the pivot vertex: one 2 m face looks Unity +Z (runs toward +X), the other looks Unity -X (runs toward -Z); quay mass in the +X/-Z quadrant")
def _(mb):
    with mb.at(T(-1.0, 0, 0)):
        seawall(mb, 2.0)
    with mb.at(T(0, 1.0, 0) @ rot(0, 0, 90)):
        seawall(mb, 2.0)


@piece("EN_Harbor_Seawall_Steps_4m", FAM, cls="module", snap=4, pivot="wall",
       note="seawall with 1 m wide steps descending along the face from +3 (x = +2) to 0 (x = -2)")
def _(mb):
    seawall(mb)
    for i in range(12):
        x0 = -2 + i * 0.333
        mb.boxmm((x0, -1.0, 0), (x0 + 0.333, 0.0, (i + 1) * 0.25), "stone_granite")


@piece("EN_Harbor_Slipway_4x8", FAM, cls="module", snap=4, pivot="edge",
       note="stone ramp 4 m wide, 8 m long, from quay top (+3, back) to the water (0, front)")
def _(mb):
    def h(x, y):
        return 3.0 * (y / 8.0) + fbm3((x, y, 1), 2.0, 2) * 0.01
    mb.grid(-2, 0, 4, 8, 4, 8, "flagstone", h)
    pts = [(0.0, -0.4), (8.0, -0.4), (8.0, 3.2), (0.0, 0.1)]
    for xa in (-2.3, 2.0):
        with mb.at(T(xa, 0, 0) @ rot(0, 0, 90)):
            mb.poly_prism(pts, -0.3, 0.0, "stone_granite")


@piece("EN_Saltworks_Causeway_4x4", FAM, cls="tile", snap=4, pivot="tile", tags=["walkable", "tidal_edge"],
       note="raised wet-stone causeway; 3 m wide walkable top at z = 0, flanks drop 1 m")
def _(mb):
    def top(x, y):
        return fbm3((x, y, 3), 1.5, 2) * 0.03 * min(1.0, (2 - abs(y)) / 0.4)
    mb.grid(-1.5, -2, 3, 4, 6, 8, "flagstone", top)
    for s in (-1, 1):
        def flank(x, y, s=s):
            t = (abs(x) - 1.5) / 0.9
            w = min(1.0, (2 - abs(y)) / 0.4) * math.sin(min(1.0, t) * math.pi)
            return -1.2 * t + fbm3((x, y, 7), 1.2, 3) * 0.25 * w
        x0 = 1.5 if s > 0 else -2.4
        mb.grid(x0, -2, 0.9, 4, 3, 8, "rock_wet", flank)
    for i in range(10):
        r = mb.rng
        s = -1 if i % 2 else 1
        mb.ico((s * r.uniform(1.6, 2.2), r.uniform(-1.8, 1.8), -0.7), r.uniform(0.15, 0.3), "net", subdiv=2,
               scale=(1.4, 1.0, 0.5), displace=0.3, seed=i)


@piece("EN_Harbor_NetRack_4m", FAM, cls="prop", snap=4, pivot="edge", note="drying rack with sagging nets")
def _(mb):
    for x in (-1.9, 0.0, 1.9):
        mb.cyl((x, 0, 0), 0.07, 2.4, "wood_dock_wet", seg=8)
    mb.cyl_between((-2.0, 0, 2.3), (2.0, 0, 2.3), 0.05, "wood_dock_wet", seg=8)
    mb.cyl_between((-2.0, 0, 1.4), (2.0, 0, 1.4), 0.04, "wood_dock_wet", seg=8)
    secs = []
    for j in range(9):
        z = 2.3 - j * 0.24
        row = []
        for i in range(17):
            x = -1.85 + 3.7 * i / 16
            sag = 0.12 * math.sin(math.pi * i / 16) * (j / 8)
            y = 0.06 + 0.08 * fbm3((x, z, 0), 2.0, 2) + sag
            row.append((x, y, z - 0.25 * math.sin(math.pi * i / 16) * (j / 8) ** 0.5))
        secs.append(row)
    mb.loft(secs, "net_mesh")      # single layer; to_object() doubles open net/glass surfaces


@piece("EN_Saltworks_DerrickCrane", FAM, cls="large_prop", snap=4, pivot="bottom_centre",
       note="4 x 4 x 10 m wooden cargo derrick; boom swings over Unity +Z; hook socket")
def _(mb):
    mb.boxmm((-1.8, -1.8, 0), (1.8, 1.8, 0.4), "wood_dock_wet")
    mb.cyl((0, 0, 0.4), 0.22, 9.6, "wood_dock_wet", seg=10)
    for a in (45, 135, 225, 315):
        x = math.cos(math.radians(a)) * 1.7
        y = math.sin(math.radians(a)) * 1.7
        mb.cyl_between((x, y, 0.4), (0, 0, 6.5), 0.1, "wood_dock_wet", seg=8)
    mb.cyl_between((0, -0.3, 1.2), (0, -5.5, 8.0), 0.15, "wood_dock_wet", seg=8, r2=0.1)
    mb.cyl_between((0, 0, 10.0), (0, -5.5, 8.0), 0.02, "rope", seg=5)
    mb.cyl_between((0, -5.5, 8.0), (0, -5.5, 4.5), 0.015, "rope", seg=5)
    mb.lathe([(0.0, 0.0), (0.05, 0.05), (0.06, 0.3), (0.0, 0.35)], "iron_rusted", seg=8, base=(0, -5.5, 4.2))
    mb.cyl((0.35, 0.0, 1.0), 0.3, 0.5, "iron_rusted", seg=12, m=rot(0, 90, 0))     # winch drum
    mb.socket("socket_hook", (0, -5.5, 4.2))
