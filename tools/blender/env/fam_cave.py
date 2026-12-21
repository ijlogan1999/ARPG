"""fam_cave.py - undercroft caves and the Star-Cistern (kit: Cistern): floors, flooded floor, ledge,
pillars, rough stair, cistern water, the arena dais, smugglers' tunnel props.
Cave wall modules live in fam_terrain.py (shared rock-face generator)."""
import math

from common import fbm3, rot, T
from kit import piece
from fam_terrain import ground_tile

FAM = "Cave"


@piece("EN_Cistern_CaveFloor_4x4", FAM, cls="tile", snap=4, pivot="tile")
def _(mb):
    ground_tile(mb, "rock_wet", 0.1, scale=0.9, n=10, seed=51.0)


@piece("EN_Cistern_CaveFloor_Flooded_4x4", FAM, cls="tile", snap=4, pivot="tile", tags=["water_volume_0.3m"],
       note="rock bed at -0.35 with cistern water surface at -0.05")
def _(mb):
    def bed(x, y):
        w = min(1.0, min(2.0 - abs(x), 2.0 - abs(y)) / 0.6)
        return fbm3((x, y, 52.0), 0.9, 3) * 0.12 * w
    mb.grid(-2, -2, 4, 4, 8, 8, "rock_wet", bed, z=-0.35)
    mb.boxmm((-2, -2, -0.7), (2, 2, -0.4), "rock_wet")
    mb.grid(-2, -2, 4, 4, 2, 2, "water_cistern", z=-0.05)


@piece("EN_Cistern_CaveFloor_LedgeEdge_4x4", FAM, cls="tile", snap=4, pivot="tile",
       note="walkable rock at z = 0 for the back 2.5 m, 1 m drop at the front (Unity +Z) edge")
def _(mb):
    def h(x, y):
        w = min(1.0, (2.0 - abs(x)) / 0.6)
        lip = -0.5
        t = min(1.0, max(0.0, (lip - y) / 0.5))
        base = -1.0 * (t * t * (3 - 2 * t))
        return base + fbm3((x, y, 53.0), 1.0, 3) * 0.08 * w
    mb.grid(-2, -2, 4, 4, 8, 12, "rock_wet", h)


@piece("EN_Cistern_Pillar_Rock_10m", FAM, cls="prop", snap=2, pivot="bottom_centre",
       note="arena stone pillar 2 m dia x 10 m, rough and slightly twisted")
def _(mb):
    secs = []
    n = 16
    for k in range(21):
        z = k * 0.5
        rr = 1.0 + 0.25 * math.exp(-z * 0.8) + 0.2 * math.exp(-(10 - z) * 0.8)
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n + z * 0.05
            d = rr * (1 + 0.18 * fbm3((math.cos(a) * 2, math.sin(a) * 2, z * 0.6), 0.8, 3, (5, 5, 5)))
            row.append((math.cos(a) * d, math.sin(a) * d, z))
        secs.append(row)
    mb.loft(secs, "rock_wet", close_sections=True, cap=True)


@piece("EN_Cistern_Stalagmite_Cluster", FAM, cls="prop", snap=2, pivot="bottom_centre")
def _(mb):
    r = mb.rng
    for i in range(5):
        x, y = r.uniform(-0.9, 0.9), r.uniform(-0.9, 0.9)
        h = r.uniform(0.6, 2.6)
        mb.cyl((x, y, 0), r.uniform(0.15, 0.35), h, "rock_wet", seg=7, r2=0.02)


@piece("EN_Cistern_Stair_Rough_4m", FAM, cls="module", snap=4, pivot="edge",
       note="rock-cut stair 4 m wide, 4 m run, 2 m rise, climbing toward Unity -Z")
def _(mb):
    r = mb.rng
    for i in range(8):
        y0 = i * 0.5
        z1 = (i + 1) * 0.25
        mb.box((r.uniform(-0.05, 0.05), y0 + 0.27, z1 / 2), (3.9 - r.uniform(0, 0.3), 0.56, z1), "stone_granite",
               m=rot(r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5), r.uniform(-2, 2)))
    for s in (-1, 1):
        mb.ico((s * 2.3, 2.0, 0.8), 1.2, "rock_wet", subdiv=3, scale=(0.5, 1.8, 1.0), displace=0.3, seed=60 + s)


@piece("EN_Cistern_Water_8x8", FAM, cls="tile", snap=4, pivot="tile", tags=["water_surface", "hue_tint"],
       note="cistern water plane; Hue tint/reflection driven by the water shader; 4-level controller moves it")
def _(mb):
    mb.grid(-4, -4, 8, 8, 4, 4, "water_cistern")


@piece("EN_Cistern_Arena_Dais", FAM, cls="large_prop", snap=4, pivot="bottom_centre", tags=["boss_arena"],
       note="pulpit-stone dais 10 m dia x 1.2 m with 4 stairs on the cardinal axes; centre socket for the fragment")
def _(mb):
    prof = [(5.0, 0.0), (5.0, 0.9), (4.85, 1.05), (4.7, 1.2), (0.0, 1.2)]
    mb.lathe(prof, "stone_granite", seg=32)
    for a in (0, 90, 180, 270):
        with mb.at(rot(0, 0, a)):
            for i in range(4):
                z = 1.2 - (i + 1) * 0.3
                mb.boxmm((-1.0, -5.0 - (i + 1) * 0.35, 0.0), (1.0, -5.0 - i * 0.35 + 0.3, z + 0.3), "stone_granite")
    r = mb.rng
    for i in range(16):
        a = i / 16 * 2 * math.pi + 0.1
        mb.box((math.cos(a) * 4.95, math.sin(a) * 4.95, 0.45), (0.15, 1.6, 0.06), "stone_granite",
               m=rot(0, 0, math.degrees(a)))
    mb.socket("socket_star_fragment", (0, 0, 1.2))
    for a in (45, 135, 225, 315):
        mb.socket(f"socket_brazier_{a}", (math.cos(math.radians(a)) * 4.2, math.sin(math.radians(a)) * 4.2, 1.2))


@piece("EN_Cistern_SmugglersTunnel_Frame_4m", FAM, cls="prop", snap=4, pivot="edge",
       note="timber prop set for a 4 m wide x 3 m tunnel, lantern socket")
def _(mb):
    for x in (-1.85, 1.85):
        mb.boxmm((x - 0.12, -0.12, 0), (x + 0.12, 0.12, 2.9), "wood_dock_wet")
    mb.boxmm((-2.1, -0.15, 2.9), (2.1, 0.15, 3.15), "wood_dock_wet")
    for s in (-1, 1):
        mb.cyl_between((s * 1.85, 0, 2.2), (s * 1.2, 0, 2.9), 0.07, "wood_dock_wet", seg=6)
    for i in range(6):
        x = -1.9 + i * 0.76
        mb.boxmm((x, -1.8, 3.15), (x + 0.6, 1.8, 3.22), "wood_dock_wet")
    mb.cyl((1.85, -0.14, 2.3), 0.01, 0.1, "iron_rusted", seg=4)
    mb.socket("socket_lantern", (1.85, -0.25, 2.2))


@piece("EN_Cistern_DrownedPew_Arc", FAM, cls="prop", snap=4, pivot="bottom_centre", tags=["cover"],
       note="arc of half-sunk pews (radius 8 m, 40 deg) ringing the dais")
def _(mb):
    from fam_church import pew_geo
    r = mb.rng
    for i in range(3):
        a = math.radians(-20 + i * 20)
        with mb.at(T(math.sin(a) * 8.0, -math.cos(a) * 8.0 + 8.0, -0.25 - r.uniform(0, 0.15)) @ rot(r.uniform(-6, 6), r.uniform(-5, 5), math.degrees(a))):
            pew_geo(mb, 3.2)
