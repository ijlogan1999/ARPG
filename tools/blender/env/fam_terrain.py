"""fam_terrain.py - ground tiles, water, cliffs, rocks, embankments (kit: Terrain).

Ground tiles: 4 x 4 m, pivot at the centre of the walkable top (z = 0). Edges are kept
exactly flat at z = 0 so any tiles abut without cracks; a 0.25 m skirt hides seams.
Cliff walls: 4 m face, outer face looks Blender -Y / Unity +Z, rock mass behind.
Every straight cliff end uses the same edge profile so modules (and corners) join.
"""
import math

import bmesh
from mathutils import Vector

from common import fbm3, rot
from kit import piece

FAM = "Terrain"


# --------------------------------------------------------------------------- ground tiles
def ground_tile(mb, mid, amp=0.02, scale=1.2, n=8, seed=0.0, skirt=0.25):
    def h(x, y):
        w = min(1.0, min(2.0 - abs(x), 2.0 - abs(y)) / 0.6)
        return fbm3((x, y, seed), scale, 3) * amp * w
    mb.grid(-2, -2, 4, 4, n, n, mid, h)
    mb.boxmm((-2, -2, -skirt), (2, 2, -0.02), mid)


for _pid, _mid, _amp in [
    ("Cobble", "cobble_wet", 0.015), ("Mud", "mud", 0.06), ("Grass", "grass_grey", 0.04),
    ("WetSand", "sand_wet", 0.035), ("Flagstone", "flagstone", 0.01), ("Ballast", "gravel_ballast", 0.03),
]:
    def _mk(mid=_mid, amp=_amp, name=_pid):
        @piece(f"EN_Terrain_Ground_{name}_4x4", FAM, cls="tile", snap=4, pivot="tile")
        def _(mb):
            ground_tile(mb, mid, amp, seed=len(name) * 3.7)
    _mk()


@piece("EN_Terrain_Curb_Granite_4m", FAM, cls="prop", snap=2, pivot="edge",
       note="granite kerb, top 0.15 m above street; front edge = street side")
def _(mb):
    for i in range(4):
        x0 = -2 + i
        mb.boxmm((x0 + 0.004, 0, -0.15), (x0 + 0.996, 0.3, 0.15), "stone_granite")


@piece("EN_Terrain_ShallowWater_4x4", FAM, cls="tile", snap=4, pivot="tile",
       tags=["water_volume_0.3m"], note="water surface at -0.05, bed at -0.35")
def _(mb):
    def bed(x, y):
        w = min(1.0, min(2.0 - abs(x), 2.0 - abs(y)) / 0.6)
        return fbm3((x, y, 4.0), 1.0, 3) * 0.05 * w
    mb.grid(-2, -2, 4, 4, 6, 6, "mud", bed, z=-0.35)
    mb.boxmm((-2, -2, -0.6), (2, 2, -0.37), "mud")
    mb.grid(-2, -2, 4, 4, 2, 2, "water_harbour", z=-0.05)


@piece("EN_Terrain_ShallowWater_Shore_4x4", FAM, cls="tile", snap=4, pivot="tile",
       tags=["water_volume_0.3m"], note="land at +Y (back, Unity -Z) shelving into water at the front")
def _(mb):
    def bed(x, y):
        t = (y + 2.0) / 4.0                         # 0 front .. 1 back
        base = -0.35 + 0.35 * min(1.0, max(0.0, (t - 0.15) / 0.6))
        w = min(1.0, (2.0 - abs(x)) / 0.6)
        return base + fbm3((x, y, 9.0), 1.0, 3) * 0.04 * w * (1.0 if t < 0.95 else 0.0)
    mb.grid(-2, -2, 4, 4, 6, 8, "sand_wet", bed)
    mb.grid(-2, -2, 4, 2.9, 2, 2, "water_harbour", z=-0.05)


@piece("EN_Terrain_DeepWater_Plane_16x16", FAM, cls="tile", snap=4, pivot="tile",
       note="open water surface; Unity: HDRP Water System or SG water on M_water_harbour")
def _(mb):
    mb.grid(-8, -8, 16, 16, 4, 4, "water_harbour")


# --------------------------------------------------------------------------- cliffs
def edge_profile(z):
    """Shared end-of-module displacement so every cliff piece joins its neighbours."""
    return 0.18 * math.sin(z * 1.3) + 0.1 * math.sin(z * 3.1 + 1.0) + 0.06 * math.sin(z * 7.0)


def sample_path(path, step):
    """path: list of segments ('line', p0, p1) | ('arc', centre, r, a0, a1) (deg). Returns [(p, t)]."""
    out = []
    for seg in path:
        if seg[0] == "line":
            p0, p1 = seg[1], seg[2]
            L = math.dist(p0, p1)
            n = max(1, round(L / step))
            t = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
            for i in range(n):
                f = i / n
                out.append(((p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f), t))
            last = (p1, t)
        else:
            c, r, a0, a1 = seg[1], seg[2], math.radians(seg[3]), math.radians(seg[4])
            L = abs(a1 - a0) * r
            n = max(2, round(L / step))
            sgn = 1 if a1 > a0 else -1
            for i in range(n):
                a = a0 + (a1 - a0) * i / n
                out.append(((c[0] + r * math.cos(a), c[1] + r * math.sin(a)),
                            (-math.sin(a) * sgn, math.cos(a) * sgn)))
            a = a1
            last = ((c[0] + r * math.cos(a), c[1] + r * math.sin(a)), (-math.sin(a) * sgn, math.cos(a) * sgn))
    out.append(last)
    return out


def rock_face(mb, path, height, depth, mid, amp=0.45, seed=0.0, step=0.28, zstep=0.3, ribs=0.0,
              overhang=0.0, base=-0.5):
    """Displaced rock face along `path`; rock mass on the LEFT of the walking direction."""
    samples = sample_path(path, step)
    total = len(samples) - 1
    nz = max(2, round((height - base) / zstep))
    cols = []
    for i, (p, t) in enumerate(samples):
        r = (t[1], -t[0])                              # right = outward normal
        w = min(1.0, min(i, total - i) / 3.0)          # 0 at the ends
        col = []
        for k in range(nz + 1):
            z = base + (height - base) * k / nz
            q = (p[0], p[1], z)
            d = fbm3(q, 0.45, 4, (seed, seed * 2, 0)) * amp * 2.0
            d += 0.12 * math.sin(z * 4.2 + fbm3(q, 0.8, 2, (seed + 3, 0, 0)) * 3.0)   # strata
            if ribs:
                d += ribs * max(0.0, math.sin(p[0] * 2.4 + p[1] * 2.4)) ** 3
            d += overhang * (z / height) ** 2
            d = d * w + edge_profile(z) * (1 - w)
            zz = z
            if k == nz:
                zz = height + fbm3(q, 0.9, 2, (seed + 7, 0, 0)) * 0.35 * w
            col.append((p[0] + r[0] * d, p[1] + r[1] * d, zz))
        cols.append(col)
    face, rows = mb.loft(cols, mid)
    # rock mass behind: top cap + back + end caps
    bm = mb.bm
    backs_top, backs_bot = [], []
    for (p, t) in samples:
        l = (-t[1], t[0])
        bx, by = p[0] + l[0] * depth, p[1] + l[1] * depth
        backs_top.append(bm.verts.new(mb.xf @ Vector((bx, by, height))))
        backs_bot.append(bm.verts.new(mb.xf @ Vector((bx, by, base))))
    faces = set()
    for i in range(total):
        faces.add(bm.faces.new((rows[i][-1], backs_top[i], backs_top[i + 1], rows[i + 1][-1])))
        faces.add(bm.faces.new((backs_top[i], backs_bot[i], backs_bot[i + 1], backs_top[i + 1])))
    faces.add(bm.faces.new([rows[0][k] for k in range(nz, -1, -1)] + [backs_bot[0], backs_top[0]]))
    faces.add(bm.faces.new([rows[-1][k] for k in range(nz + 1)] + [backs_top[-1], backs_bot[-1]]))
    for i in range(total):                 # bottom (below grade) closes the solid
        faces.add(bm.faces.new((rows[i][0], rows[i + 1][0], backs_bot[i + 1], backs_bot[i])))
    bmesh.ops.recalc_face_normals(bm, faces=list(face) + list(faces))
    mb._finish(None, mid, faces)


STRAIGHT = [("line", (-2.0, 0.0), (2.0, 0.0))]
HALF = [("line", (-1.0, 0.0), (1.0, 0.0))]
INNER = [("line", (-2.0, 0.0), (-1.0, 0.0)), ("arc", (-1.0, -1.0), 1.0, 90.0, 0.0), ("line", (0.0, -1.0), (0.0, -2.0))]
OUTER = [("line", (-2.0, 0.0), (-1.0, 0.0)), ("arc", (-1.0, 1.0), 1.0, -90.0, 0.0), ("line", (0.0, 1.0), (0.0, 2.0))]

CLIFFS = [
    ("Straight_4m", STRAIGHT, 1.5, "wall", 4),
    ("Straight_2m", HALF, 1.5, "wall", 2),
    ("CornerInner", INNER, 1.5, "corner", 2),
    ("CornerOuter", OUTER, 0.85, "corner", 2),
]

for _name, _path, _depth, _pv, _snap in CLIFFS:
    def _mk(name=_name, path=_path, depth=_depth, pv=_pv, snap=_snap):
        note = ("corner pieces run 2 m + 2 m from the pivot (grid vertex); join 4 m straights at their ends"
                if "Corner" in name else "")

        @piece(f"EN_Terrain_Cliff_{name}", FAM, cls="module", snap=snap, pivot=pv, tags=["rock_wet"], note=note)
        def _(mb):
            rock_face(mb, path, 6.0, depth, "rock_wet", seed=len(name))

        @piece(f"EN_Cistern_CaveWall_{name}", "Cave", cls="module", snap=snap, pivot=pv, note=note)
        def _(mb):
            rock_face(mb, path, 6.0, depth, "rock_wet", amp=0.6, seed=40 + len(name), overhang=0.5)
    _mk()


@piece("EN_Cistern_CaveWall_CoralRibbed_4m", "Cave", cls="module", snap=4, pivot="wall",
       note="cistern variant: vertical coral ribs")
def _(mb):
    rock_face(mb, STRAIGHT, 6.0, 1.5, "rock_wet", amp=0.4, seed=77, ribs=0.5, overhang=0.4)
    for i in range(4):
        x = -1.5 + i
        pts = [(x + 0.1 * math.sin(k), -0.55 - 0.2 * math.sin(k * 0.8 + i), 0.3 + k * 0.75) for k in range(8)]
        mb.tube(pts, [0.12 - k * 0.01 for k in range(8)], "bark", seg=6)


@piece("EN_Terrain_Cliff_Cap_4m", FAM, cls="module", snap=4, pivot="wall",
       note="low 2 m rock lip for cliff tops / ledges")
def _(mb):
    rock_face(mb, STRAIGHT, 2.0, 1.2, "rock_wet", amp=0.3, seed=12, base=-0.3, zstep=0.25)


@piece("EN_Rail_Embankment_Slope_4m", "Terrain", cls="tile", snap=4, pivot="tile",
       note="35 deg ballast slope rising from front (y=0) to back (+3 m)")
def _(mb):
    def h(x, y):
        t = (y + 2.0) / 4.0
        w = min(1.0, (2.0 - abs(x)) / 0.5) * min(1.0, t * 4, (1 - t) * 4)
        return 3.0 * t + fbm3((x, y, 2.0), 1.0, 3) * 0.12 * w
    mb.grid(-2, -2, 4, 4, 6, 8, "gravel_ballast", h)


@piece("EN_Terrain_Embankment_Grass_4m", "Terrain", cls="tile", snap=4, pivot="tile",
       note="35 deg grass slope rising from front to back (+3 m)")
def _(mb):
    def h(x, y):
        t = (y + 2.0) / 4.0
        w = min(1.0, (2.0 - abs(x)) / 0.5) * min(1.0, t * 4, (1 - t) * 4)
        return 3.0 * t + fbm3((x, y, 5.0), 1.0, 3) * 0.15 * w
    mb.grid(-2, -2, 4, 4, 6, 8, "grass_grey", h)


# --------------------------------------------------------------------------- rocks
def rock(mb, c, r, scale, seed, subdiv=3, mid="rock_wet", rz=0.0):
    mb.ico(c, r, mid, subdiv=subdiv, scale=scale, displace=0.35, dscale=1.6, seed=seed,
           flatten_below=-0.35, m=rot(0, 0, rz))


@piece("EN_Terrain_Rock_Small_2m", FAM, cls="prop", snap=2)
def _(mb):
    rock(mb, (0, 0, 0.3), 0.7, (1.2, 0.9, 0.7), 1.0)
    rock(mb, (0.75, 0.35, 0.1), 0.3, (1, 0.9, 0.8), 2.0, subdiv=2)
    rock(mb, (-0.6, -0.4, 0.05), 0.22, (1, 1, 0.7), 3.0, subdiv=2)


@piece("EN_Terrain_Rock_Medium_4m", FAM, cls="prop", snap=2)
def _(mb):
    rock(mb, (0, 0.2, 0.6), 1.3, (1.1, 0.9, 0.85), 4.0, subdiv=4, rz=20)
    rock(mb, (1.3, -0.6, 0.25), 0.7, (1.1, 0.9, 0.7), 5.0, rz=50)
    rock(mb, (-1.2, -0.7, 0.2), 0.55, (1.0, 1.1, 0.8), 6.0)
    rock(mb, (-0.4, -1.3, 0.05), 0.3, (1, 1, 0.6), 7.0, subdiv=2)


@piece("EN_Terrain_Rock_Large_8m", FAM, cls="large_prop", snap=4)
def _(mb):
    rock(mb, (0, 0.5, 1.4), 2.6, (1.2, 0.8, 1.0), 8.0, subdiv=4, rz=-15)
    rock(mb, (2.6, -0.8, 0.8), 1.5, (1.0, 0.9, 0.9), 9.0, subdiv=4, rz=30)
    rock(mb, (-2.7, -0.5, 0.5), 1.2, (1.1, 1.0, 0.8), 10.0, rz=70)
    rock(mb, (-1.0, -2.2, 0.2), 0.7, (1.2, 1.0, 0.6), 11.0)
    rock(mb, (1.2, -2.6, 0.1), 0.45, (1, 1, 0.7), 12.0, subdiv=2)


@piece("EN_Terrain_Rock_Sea_Barnacled_4m", FAM, cls="prop", snap=2, note="sea rocks with kelp band")
def _(mb):
    rock(mb, (0, 0, 0.5), 1.2, (1.2, 0.9, 0.8), 14.0, subdiv=4)
    rock(mb, (1.2, 0.8, 0.2), 0.6, (1, 1, 0.8), 15.0)
    for i in range(14):
        a = i * 2.4
        rr = 1.25 + 0.1 * math.sin(i)
        mb.ico((math.cos(a) * rr, math.sin(a) * rr * 0.9, 0.05 + 0.15 * ((i * 7) % 3)), 0.09, "net",
               subdiv=2, scale=(1, 1, 0.6))
