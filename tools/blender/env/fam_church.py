"""fam_church.py - St. Brendan-by-the-Sea kit (kit: Church): granite nave walls, arches, columns,
floors, pews, altar, pulpit, organ, bell tower + bell, and the undercroft (crypt vaults,
niche walls, pillars).

Granite walls: 4 m wide x 6 m tall x 0.8 m thick (LEVELS §6), pivot bottom-centre of the
outer face (outer = Unity +Z). Undercroft: corridor 4 m wide x 3.5 m to the vault crown.
"""
import math

from mathutils import Vector

from common import fbm3, rot, T
from kit import piece
from fam_terrain import ground_tile
from fam_town import solid_with_openings

FAM = "Church"
GH = 6.0
GT = 0.8


def pointed_arch_pts(x0, x1, zs, n=8, side="both"):
    """Equilateral pointed arch from springing (x0, zs) to (x1, zs). Returns curve points left->apex->right."""
    w = x1 - x0
    pts_l = []
    for i in range(n + 1):
        a = math.radians(180 - 60 * i / n)
        pts_l.append((x1 + w * math.cos(a), zs + w * math.sin(a)))
    pts_r = []
    for i in range(n + 1):
        a = math.radians(60 * i / n)
        pts_r.append((x0 + w * math.cos(a), zs + w * math.sin(a)))
    return pts_l, list(reversed(pts_r))      # left: springing->apex, right: apex->springing


def lancet_wall(mb, glass="glass_stained", w=4.0, h=GH, t=GT, ow=1.2, sill=1.5, zs=3.4):
    rise = ow * math.sin(math.radians(60))
    top = zs + rise + 0.05
    solid_with_openings(mb, -w / 2, w / 2, 0, h, 0, t, [(-ow / 2, ow / 2, sill, top)], "stone_granite")
    l, r = pointed_arch_pts(-ow / 2, ow / 2, zs)
    mb.poly_prism(l + [(0.0, top), (-ow / 2, top)], 0, t, "stone_granite")
    mb.poly_prism([(0.0, top)] + r + [(ow / 2, top)], 0, t, "stone_granite")
    curve = [(ow / 2, sill)] + list(reversed(r)) + list(reversed(l))[1:] + [(-ow / 2, sill)]
    gy = t * 0.5
    mb.quad([(p[0], gy, p[1]) for p in reversed(curve)], glass)
    # tracery: mullion + transom + hood moulding
    mb.boxmm((-0.04, gy - 0.05, sill), (0.04, gy + 0.05, zs + rise * 0.8), "stone_granite")
    mb.boxmm((-ow / 2, gy - 0.05, zs - 0.04), (ow / 2, gy + 0.05, zs + 0.04), "stone_granite")
    mb.boxmm((-ow / 2 - 0.15, -0.12, sill - 0.12), (ow / 2 + 0.15, 0.0, sill), "stone_granite")
    hood = [(p[0] * 1.15, p[1] + 0.12) for p in l] + [(p[0] * 1.15, p[1] + 0.12) for p in r[1:]]
    mb.tube([(p[0], -0.06, p[1]) for p in hood], 0.07, "stone_granite", seg=5)


@piece("EN_Church_Wall_Granite_Plain", FAM, cls="module", snap=4, pivot="wall")
def _(mb):
    granite_courses(mb)


def granite_courses(mb, w=4.0, h=GH, t=GT, damaged=False):
    """Ashlar wall built course by course (blocks read at isometric distance)."""
    r = mb.rng
    ch = 0.5
    n = int(h / ch)
    loss = [0.0] * 9
    if damaged:
        prof = [r.uniform(0.0, 0.4) for _ in range(9)]
        for i in range(9):
            loss[i] = 2.0 + 2.4 * math.sin(i / 8 * math.pi) * 0.9 + prof[i]
    for k in range(n):
        z0 = k * ch
        x = -w / 2 - (0.5 if k % 2 else 0.0)
        while x < w / 2 - 1e-4:
            L = 1.0 if damaged else 4.0
            xa, xb = max(x, -w / 2), min(x + L, w / 2)
            xc = (xa + xb) / 2
            col = min(8, max(0, int((xc + w / 2) / w * 8)))
            if damaged and z0 + ch > h - loss[col]:
                x += L
                continue
            if xb - xa > 0.05:
                m = None
                if damaged and z0 > 2.0:
                    m = rot(r.uniform(-2, 2), r.uniform(-2, 2), r.uniform(-1.5, 1.5))
                mb.box((xc, t / 2 + (r.uniform(-0.03, 0.03) if damaged else 0), z0 + ch / 2),
                       (xb - xa - (0.01 if damaged else 0), t, ch - (0.01 if damaged else 0)), "stone_granite", m=m)
            x += L
    if damaged:
        for i in range(9):
            mb.box((r.uniform(-2.2, 2.2), r.uniform(-1.4, -0.3), 0.2), (r.uniform(0.4, 0.9), r.uniform(0.3, 0.7), 0.4),
                   "stone_granite", m=rot(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 180)))


@piece("EN_Church_Wall_Granite_Damaged", FAM, cls="module", snap=4, pivot="wall",
       note="split / slumped top with rubble at the foot (outer side)")
def _(mb):
    granite_courses(mb, damaged=True)


@piece("EN_Church_Wall_Granite_Lancet", FAM, cls="module", snap=4, pivot="wall",
       note="lancet window 1.2 x ~3 m with stained glass (glass_stained) and tracery")
def _(mb):
    lancet_wall(mb)


@piece("EN_Church_Wall_Granite_LancetHue", FAM, cls="module", snap=4, pivot="wall", tags=["hue"],
       note="the replaced window: glass uses the Hue emissive slot (SG_Hue)")
def _(mb):
    lancet_wall(mb, glass="hue_emissive")


@piece("EN_Church_Wall_Granite_Buttress", FAM, cls="module", snap=4, pivot="wall",
       note="plain wall with a stepped buttress on the outer face")
def _(mb):
    granite_courses(mb)
    mb.boxmm((-0.45, -1.2, 0), (0.45, 0.0, 2.6), "stone_granite")
    mb.boxmm((-0.4, -0.8, 2.6), (0.4, 0.0, 4.6), "stone_granite")
    with mb.at(rot(0, 0, -90)):
        mb.poly_prism([(1.2, 2.6), (0.8, 2.6), (0.8, 2.9)], -0.45, 0.45, "stone_granite")
        mb.poly_prism([(0.8, 4.6), (0.0, 4.6), (0.0, 5.4)], -0.4, 0.4, "stone_granite")


@piece("EN_Church_Wall_Granite_Door", FAM, cls="module", snap=4, pivot="wall", tags=["door_2m_clear"],
       note="pointed-arch west door, 2.2 m clear, oak leaves")
def _(mb):
    ow, zs = 2.2, 2.4
    rise = ow * math.sin(math.radians(60))
    top = zs + rise + 0.05
    solid_with_openings(mb, -2, 2, 0, GH, 0, GT, [(-ow / 2, ow / 2, 0, top)], "stone_granite")
    l, r = pointed_arch_pts(-ow / 2, ow / 2, zs)
    mb.poly_prism(l + [(0.0, top), (-ow / 2, top)], 0, GT, "stone_granite")
    mb.poly_prism([(0.0, top)] + r + [(ow / 2, top)], 0, GT, "stone_granite")
    curve = [(ow / 2, 0)] + list(reversed(r)) + list(reversed(l))[1:] + [(-ow / 2, 0)]
    mb.poly_prism(list(reversed(curve)), GT * 0.55, GT * 0.65, "wood_dark")
    for i in range(1, 6):
        x = -ow / 2 + ow * i / 6
        mb.boxmm((x - 0.02, GT * 0.5, 0.1), (x + 0.02, GT * 0.55, zs), "wood_dark")
    for z in (0.6, 1.8):
        mb.boxmm((-ow / 2 + 0.05, GT * 0.5, z), (ow / 2 - 0.05, GT * 0.55, z + 0.08), "iron_painted_black")
    hood = [(p[0] * 1.1, p[1] + 0.15) for p in l] + [(p[0] * 1.1, p[1] + 0.15) for p in r[1:]]
    mb.tube([(p[0], -0.08, p[1]) for p in hood], 0.09, "stone_granite", seg=5)


@piece("EN_Church_Arch_Gothic_4m", FAM, cls="module", snap=4, pivot="wall",
       note="nave arcade bay: half-piers at both ends (tile to form 0.8 m piers), pointed arch, wall to 8.5 m")
def _(mb):
    t = GT
    mb.boxmm((-2.0, 0, 0), (-1.6, t, 4.5), "stone_granite")
    mb.boxmm((1.6, 0, 0), (2.0, t, 4.5), "stone_granite")
    for x0, x1 in ((-2.0, -1.5), (1.5, 2.0)):
        mb.boxmm((x0, -0.05, 4.3), (x1, t + 0.05, 4.5), "stone_granite")
        mb.boxmm((x0, -0.05, 0), (x1, t + 0.05, 0.35), "stone_granite")
    l, r = pointed_arch_pts(-1.6, 1.6, 4.5, n=10)
    top = 8.5
    mb.poly_prism(l + [(0.0, top), (-2.0, top), (-2.0, 4.5)], 0, t, "stone_granite")
    mb.poly_prism([(0.0, top)] + r + [(2.0, 4.5), (2.0, top)], 0, t, "stone_granite")
    # arch roll moulding on both faces
    for y in (-0.05, t + 0.05):
        mb.tube([(p[0], y, p[1]) for p in l + r[1:]], 0.08, "stone_granite", seg=5)


@piece("EN_Church_Column_8m", FAM, cls="prop", snap=2, pivot="bottom_centre", note="1 m dia x 8 m")
def _(mb):
    mb.boxmm((-0.65, -0.65, 0), (0.65, 0.65, 0.35), "stone_granite")
    mb.lathe([(0.6, 0.35), (0.62, 0.45), (0.55, 0.55), (0.5, 0.6), (0.5, 7.2), (0.56, 7.3), (0.6, 7.55), (0.7, 7.7)],
             "stone_granite", seg=16)
    mb.boxmm((-0.75, -0.75, 7.7), (0.75, 0.75, 8.0), "stone_granite")


@piece("EN_Church_Floor_Nave_4x4", FAM, cls="tile", snap=4, pivot="tile")
def _(mb):
    ground_tile(mb, "flagstone", 0.006, seed=21.0)


@piece("EN_Church_Floor_Nave_Slumped_4x4", FAM, cls="tile", snap=4, pivot="tile", tags=["water_volume_0.2m"],
       note="cracked, tilted slabs with standing water")
def _(mb):
    r = mb.rng
    for i in range(4):
        for j in range(4):
            x = -1.5 + i
            y = -1.5 + j
            sink = max(0.0, 0.25 - math.hypot(x - 0.3, y + 0.2) * 0.12)
            m = rot(r.uniform(-6, 6) * sink * 4, r.uniform(-6, 6) * sink * 4, r.uniform(-3, 3))
            mb.box((x, y, -0.1 - sink), (0.97, 0.97, 0.2), "flagstone", m=m)
    mb.grid(-2, -2, 4, 4, 2, 2, "water_harbour", z=-0.12)


# --------------------------------------------------------------------------- furniture
def pew_geo(mb, L=4.0, broken=False):
    mb.boxmm((-L / 2 + 0.06, -0.25, 0.42), (L / 2 - 0.06, 0.2, 0.47), "wood_dark")
    with mb.at(T(0, 0.2, 0.47) @ rot(-10, 0, 0)):
        mb.boxmm((-L / 2 + 0.06, 0.0, 0.0), (L / 2 - 0.06, 0.04, 0.5), "wood_dark")
    mb.boxmm((-L / 2 + 0.06, 0.18, 0.08), (L / 2 - 0.06, 0.22, 0.42), "wood_dark")
    end = [(-0.3, 0.0), (0.3, 0.0), (0.3, 0.95), (0.22, 1.02), (0.05, 1.0), (-0.05, 0.9), (-0.3, 0.5)]
    for x in (-L / 2, L / 2 - 0.06):
        with mb.at(T(x, 0, 0) @ rot(0, 0, 90)):
            mb.poly_prism([(p[0], p[1]) for p in end], -0.06, 0.0, "wood_dark")
    mb.boxmm((-L / 2 + 0.06, 0.25, 0.75), (L / 2 - 0.06, 0.38, 0.8), "wood_dark")  # book shelf


@piece("EN_Church_Pew_4m", FAM, cls="prop", snap=2, pivot="bottom_centre", tags=["cover"])
def _(mb):
    pew_geo(mb)


@piece("EN_Church_Pew_Broken_4m", FAM, cls="prop", snap=2, pivot="bottom_centre", tags=["cover"],
       note="split in two, one half tipped")
def _(mb):
    with mb.at(T(-1.0, 0, 0)):
        pew_geo(mb, 2.0)
    with mb.at(T(1.15, -0.2, 0.25) @ rot(-35, 12, 8)):
        pew_geo(mb, 1.8)


@piece("EN_Church_Pew_Overturned_4m", FAM, cls="prop", snap=2, pivot="bottom_centre", tags=["cover"])
def _(mb):
    with mb.at(T(0, 0.3, 0.3) @ rot(-88, 0, 0)):
        pew_geo(mb)


@piece("EN_Church_Altar", FAM, cls="prop", snap=2, pivot="bottom_centre",
       note="4 x 2 m footprint incl. step; candle sockets on the mensa")
def _(mb):
    mb.boxmm((-2.0, -1.0, 0), (2.0, 1.0, 0.2), "stone_granite")
    mb.boxmm((-1.6, -0.5, 0.2), (1.6, 0.5, 1.15), "stone_granite")
    mb.boxmm((-1.75, -0.62, 1.15), (1.75, 0.62, 1.27), "stone_granite")
    mb.boxmm((-1.3, -0.53, 0.3), (1.3, -0.5, 1.12), "linen_cotton")
    for x in (-1.2, -0.6, 0.6, 1.2):
        mb.lathe([(0.08, 0), (0.08, 0.03), (0.025, 0.06), (0.02, 0.35), (0.05, 0.38), (0.05, 0.4)], "brass_tarnished",
                 seg=8, base=(x, 0.2, 1.27))
        mb.cyl((x, 0.2, 1.67), 0.02, 0.15, "wax_candle", seg=6)
        mb.socket(f"socket_candle_{x:+.1f}".replace(".", "_"), (x, 0.2, 1.85))
    mb.boxmm((-0.03, 0.3, 1.27), (0.03, 0.36, 2.0), "brass_tarnished")
    mb.boxmm((-0.2, 0.3, 1.75), (0.2, 0.36, 1.81), "brass_tarnished")


@piece("EN_Church_Pulpit", FAM, cls="prop", snap=2, pivot="bottom_centre", note="2 x 2 m, octagonal tub on a stem, stair")
def _(mb):
    mb.lathe([(0.35, 0), (0.3, 0.2), (0.2, 0.3), (0.2, 1.1), (0.6, 1.3), (0.7, 1.4), (0.7, 2.4), (0.78, 2.5)],
             "wood_dark", seg=8, base=(0, 0.2, 0))
    for i in range(5):
        mb.boxmm((0.55, -0.9 + i * 0.22, 0), (0.95, -0.68 + i * 0.22, (i + 1) * 0.26), "wood_dark")
    mb.box((0, -0.35, 2.55), (0.6, 0.45, 0.04), "wood_dark", m=rot(20, 0, 0))
    mb.socket("socket_sermon_book", (0, -0.35, 2.6))


@piece("EN_Church_OrganPipes", FAM, cls="prop", snap=2, pivot="edge", note="4 m wide organ pipe front, 6 m tall")
def _(mb):
    mb.boxmm((-2.0, 0.0, 0), (2.0, 1.0, 2.0), "wood_dark")
    n = 15
    for i in range(n):
        x = -1.85 + i * 3.7 / (n - 1)
        h = 2.0 + 3.6 * (1 - abs(i - 7) / 7.5) ** 1.5
        mb.cyl((x, 0.2, 2.0), 0.1, h, "brass_tarnished", seg=8)
        mb.boxmm((x - 0.05, 0.08, 2.3), (x + 0.05, 0.1, 2.38), "coal")


# --------------------------------------------------------------------------- tower & bell
def bell_geo(mb, base=(0, 0, 0), scale=1.0):
    prof = [(0.0, 1.1), (0.18, 1.1), (0.28, 1.05), (0.3, 0.95), (0.33, 0.7), (0.42, 0.35), (0.55, 0.1), (0.6, 0.0),
            (0.56, 0.0), (0.5, 0.08), (0.38, 0.3), (0.29, 0.7), (0.25, 0.95), (0.0, 1.0)]
    mb.lathe([(r * scale, z * scale) for r, z in prof], "copper_verdigris", seg=16, base=base)
    bx, by, bz = base
    mb.cyl((bx, by, bz + 1.1 * scale), 0.08 * scale, 0.15 * scale, "iron_rusted", seg=8)
    mb.cyl_between((bx, by, bz + 1.0 * scale), (bx, by, bz + 0.15 * scale), 0.02 * scale, "iron_rusted", seg=6)
    mb.sphere((bx, by, bz + 0.12 * scale), 0.06 * scale, "iron_rusted", seg=8, rings=6)


@piece("PR_Church_Bell", FAM, cls="prop", snap=2, pivot="bottom_centre", note="1.2 m bronze bell with yoke, hang socket at top")
def _(mb):
    bell_geo(mb, (0, 0, 0.0))
    mb.boxmm((-0.75, -0.1, 1.25), (0.75, 0.1, 1.45), "wood_dark")
    mb.socket("socket_hang", (0, 0, 1.45))


@piece("EN_Church_BellTower", FAM, cls="building", snap=4, pivot="bottom_centre",
       note="squat 5 x 5 m granite tower, 14 m to the eaves + copper pyramid spire; west door; bell inside")
def _(mb):
    W = 5.0
    t = GT
    sides = [((0, -W / 2), 0), ((0, W / 2), 180), ((-W / 2, 0), -90), ((W / 2, 0), 90)]
    for (cx, cy), rz in sides:
        for z0, h, kind in ((0.0, 9.0, "door" if rz == 0 else "slit"), (9.0, 5.0, "belfry")):
            with mb.at(T(cx, cy, z0) @ rot(0, 0, rz)):
                if kind == "belfry":
                    ow, zs = 1.4, 9.0 + 2.6 - z0
                    rise = ow * math.sin(math.radians(60))
                    top = zs + rise + 0.05
                    solid_with_openings(mb, -W / 2, W / 2, 0, h, 0, t, [(-ow / 2, ow / 2, 0.9, top)], "stone_granite")
                    l, r = pointed_arch_pts(-ow / 2, ow / 2, zs)
                    mb.poly_prism(l + [(0.0, top), (-ow / 2, top)], 0, t, "stone_granite")
                    mb.poly_prism([(0.0, top)] + r + [(ow / 2, top)], 0, t, "stone_granite")
                    for k in range(5):
                        z = 1.0 + k * 0.35
                        mb.box((0, t * 0.5, z), (ow, 0.04, 0.25), "wood_dark", m=rot(35, 0, 0))   # louvres
                elif kind == "door":
                    solid_with_openings(mb, -W / 2, W / 2, 0, h, 0, t, [(-1.0, 1.0, 0, 3.0)], "stone_granite")
                    mb.boxmm((-1.0, t * 0.6, 0), (1.0, t * 0.7, 3.0), "wood_dark")
                else:
                    solid_with_openings(mb, -W / 2, W / 2, 0, h, 0, t, [(-0.15, 0.15, 5.0, 6.4)], "stone_granite")
    # string course + corner buttresses
    for z in (9.0, 14.0):
        mb.boxmm((-W / 2 - 0.12, -W / 2 - 0.12, z - 0.1), (W / 2 + 0.12, W / 2 + 0.12, z + 0.15), "stone_granite")
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.boxmm((sx * W / 2 - 0.5 if sx > 0 else -W / 2 - 0.3, sy * W / 2 - 0.5 if sy > 0 else -W / 2 - 0.3, 0),
                     (W / 2 + 0.3 if sx > 0 else -W / 2 + 0.5, W / 2 + 0.3 if sy > 0 else -W / 2 + 0.5, 6.0),
                     "stone_granite")
    # spire
    mb.cyl((0, 0, 14.15), (W / 2 + 0.3) * math.sqrt(2), 6.0, "copper_verdigris", seg=4, r2=0.05, m=rot(0, 0, 45))
    mb.cyl((0, 0, 20.1), 0.03, 1.2, "iron_painted_black", seg=6)
    mb.boxmm((-0.35, -0.03, 20.9), (0.35, 0.03, 20.96), "iron_painted_black")
    # bell frame + bell
    mb.boxmm((-W / 2 + t, -0.15, 12.6), (W / 2 - t, 0.15, 12.85), "wood_dark")
    bell_geo(mb, (0, 0, 11.4))
    mb.boxmm((-W / 2 + t, -W / 2 + t, 9.0), (W / 2 - t, W / 2 - t, 9.15), "wood_floor")
    mb.socket("socket_bell", (0, 0, 11.4))


# --------------------------------------------------------------------------- undercroft
@piece("EN_Church_Crypt_Corridor_4m", FAM, cls="module", snap=4, pivot="tile",
       note="4 m wide barrel-vaulted corridor segment, crown 3.5 m; pivot at floor centre; runs along Unity Z")
def _(mb):
    ground_tile(mb, "flagstone", 0.006, seed=31.0)
    for s in (-1, 1):
        x0, x1 = sorted((s * 2.0, s * 2.5))
        mb.boxmm((x0, -2, 0), (x1, 2, 1.5), "stone_granite")
    n = 12
    inner = [(2.0 * math.cos(math.pi * i / n), 1.5 + 2.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    outer = [(2.5 * math.cos(math.pi * i / n), 1.5 + 2.5 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    ring = inner + list(reversed(outer))
    mb.poly_prism(ring, -2.0, 2.0, "stone_granite")
    for y in (-1.9, 1.9):     # transverse ribs
        mb.tube([(p[0] * 0.97, y, p[1] - 0.03) for p in inner], 0.09, "stone_granite", seg=5)


@piece("EN_Church_Crypt_NicheWall_4m", FAM, cls="module", snap=4, pivot="wall",
       note="4 x 3.5 m loculi wall, 2 rows x 3 niches, some sealed; anchor socket for crawlers",
       tags=["spawner_crawler_anchor"])
def _(mb):
    t = 0.8
    ops = []
    for row in range(2):
        for col in range(3):
            x = -1.25 + col * 1.25
            z = 0.4 + row * 1.2
            ops.append((x - 0.45, x + 0.45, z, z + 0.8))
    solid_with_openings(mb, -2, 2, 0, 3.5, 0, t, ops, "stone_granite")
    r = mb.rng
    for (x0, x1, z0, z1) in ops:
        mb.boxmm((x0, t - 0.1, z0), (x1, t, z1), "stone_granite")               # niche back
        if r.random() < 0.4:
            mb.boxmm((x0 + 0.02, 0.02, z0 + 0.02), (x1 - 0.02, 0.08, z1 - 0.02), "plaster_stained")   # sealed slab
        else:
            mb.cyl(((x0 + x1) / 2, t * 0.5, z0), 0.12, 0.6, "linen_cotton", seg=6, m=rot(0, 90, 0) @ T(0, 0, -0.3))
    mb.socket("socket_crawler_anchor", (0, -0.05, 2.9))


@piece("EN_Church_Crypt_Pillar", FAM, cls="prop", snap=2, pivot="bottom_centre", note="squat 0.8 m pillar, 3.5 m")
def _(mb):
    mb.boxmm((-0.5, -0.5, 0), (0.5, 0.5, 0.3), "stone_granite")
    mb.cyl((0, 0, 0.3), 0.4, 2.7, "stone_granite", seg=8, m=rot(0, 0, 22.5))
    mb.cyl((0, 0, 3.0), 0.42, 0.3, "stone_granite", seg=8, r2=0.6, m=rot(0, 0, 22.5))
    mb.boxmm((-0.62, -0.62, 3.3), (0.62, 0.62, 3.5), "stone_granite")


@piece("EN_Church_Crypt_Stair_4m", FAM, cls="module", snap=4, pivot="edge",
       note="stone stair 4 m wide: 16 steps, 4 m run, descends 4 m toward Unity -Z (into the undercroft)")
def _(mb):
    for i in range(16):
        y0 = i * 0.25
        mb.boxmm((-2.0, y0, -(i + 1) * 0.25), (2.0, y0 + 0.27, -i * 0.25), "stone_granite")
    for s in (-1, 1):
        x0, x1 = sorted((s * 2.0, s * 2.4))
        mb.boxmm((x0, 0, -4.0), (x1, 4.0, 0.9), "stone_granite")
