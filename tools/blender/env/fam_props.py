"""fam_props.py - props (PR_*), the lighthouse lamp gallery and gameplay props.

Scale is real-world (1928 references, ART_DIRECTION §5). Pivot: bottom-centre on the ground
unless noted; front looks Unity +Z. Sockets (empties named socket_*) mark light, fire, spawn
and attach points for the Level Builder / VFX.
"""
import math

from mathutils import Vector

from common import fbm3, rot, T
from kit import piece

FAM = "Props"


def ring(mb, c, R, r, mid, seg=16, pseg=6, m=None):
    """Torus ring in the local XY plane (axis Z) - hoops, chain links, tyres."""
    prof = [(R + r * math.cos(2 * math.pi * k / pseg), r * math.sin(2 * math.pi * k / pseg)) for k in range(pseg)]
    prof.append(prof[0])
    mb.lathe(prof, mid, seg=seg, base=c, m=m, close_top=False, close_bottom=False)


# --------------------------------------------------------------------------- street
@piece("PR_GasLampPost", FAM, snap=2, tags=["light_gas_2000K"],
       note="3.7 m cast-iron gas lamp, square four-pane lantern, ladder bar; socket_light at the mantle")
def _(mb):
    mb.lathe([(0.22, 0.0), (0.22, 0.12), (0.17, 0.18), (0.17, 0.45), (0.12, 0.55), (0.1, 0.62)],
             "iron_painted_black", seg=8)
    mb.cyl((0, 0, 0.62), 0.085, 2.3, "iron_painted_black", seg=12, r2=0.06)
    for z in (1.0, 2.5):
        mb.cyl((0, 0, z), 0.09, 0.05, "iron_painted_black", seg=12)
    mb.boxmm((-0.38, -0.025, 2.55), (0.38, 0.025, 2.6), "iron_painted_black")         # ladder bar
    for x in (-0.38, 0.38):
        mb.sphere((x, 0, 2.575), 0.035, "iron_painted_black", seg=8, rings=5)
    mb.lathe([(0.06, 2.92), (0.1, 3.0), (0.14, 3.02), (0.14, 3.06)], "iron_painted_black", seg=8)
    # lantern: tapered square box, 4 panes
    zb, zt = 3.06, 3.5
    wb, wt = 0.15, 0.22
    for k in range(4):
        with mb.at(rot(0, 0, 90 * k)):
            mb.quad([(-wb, -wb, zb), (wb, -wb, zb), (wt, -wt, zt), (-wt, -wt, zt)], "glass_grimy")
            mb.cyl_between((wb, -wb, zb), (wt, -wt, zt), 0.012, "iron_painted_black", seg=4)
    mb.cyl((0, 0, zt), wt * 1.5, 0.18, "iron_painted_black", seg=4, r2=0.05, m=rot(0, 0, 45))
    mb.lathe([(0.04, zt + 0.18), (0.05, zt + 0.24), (0.0, zt + 0.32)], "iron_painted_black", seg=6)
    mb.sphere((0, 0, 3.22), 0.045, "lamp_glow", seg=8, rings=6)
    mb.socket("socket_light", (0, 0, 3.22))


@piece("PR_FireHydrant", FAM, snap=2, note="1920s cast-iron hydrant 0.8 m")
def _(mb):
    mb.lathe([(0.16, 0), (0.16, 0.05), (0.11, 0.08), (0.11, 0.55), (0.14, 0.58), (0.14, 0.62), (0.1, 0.7),
              (0.05, 0.78), (0.0, 0.8)], "iron_painted_black", seg=12)
    for a in (0, 180):
        mb.cyl((0, 0, 0.42), 0.045, 0.2, "brass_tarnished", seg=8, m=rot(0, 90, a))


@piece("PR_HitchingPost", FAM, snap=2, note="cast-iron horse-head hitching post 1.1 m")
def _(mb):
    mb.lathe([(0.08, 0), (0.08, 0.05), (0.05, 0.1), (0.045, 0.95), (0.06, 1.0), (0.06, 1.05)], "iron_painted_black", seg=8)
    mb.box((0.05, 0, 1.1), (0.22, 0.07, 0.1), "iron_painted_black", m=rot(0, -20, 0))
    ring(mb, (0.15, 0, 1.0), 0.05, 0.008, "iron_rusted", seg=8, pseg=4, m=rot(90, 0, 0))


# --------------------------------------------------------------------------- containers
def barrel_geo(mb, h=0.9, r_end=0.27, r_mid=0.32, base=(0, 0, 0), open_top=False):
    prof = []
    for i in range(9):
        t = i / 8
        r = r_end + (r_mid - r_end) * math.sin(math.pi * t)
        prof.append((r, t * h))
    if open_top:                       # stave thickness, then the inside down to the fill level
        prof += [(r_end - 0.025, h), (r_end - 0.03, h - 0.1)]
    mb.lathe(prof, "wood_dock_wet", seg=16, base=base)
    for t in (0.06, 0.3, 0.7, 0.94):
        r = r_end + (r_mid - r_end) * math.sin(math.pi * t)
        ring(mb, (base[0], base[1], base[2] + t * h), r, 0.012, "iron_rusted", seg=16, pseg=4)
    if not open_top:
        mb.cyl((base[0], base[1], base[2] + h - 0.03), r_end - 0.02, 0.02, "wood_dock_wet", seg=16)


@piece("PR_Barrel", FAM, snap=2, tags=["breakable"], note="oak barrel 0.65 dia x 0.9 m")
def _(mb):
    barrel_geo(mb)


@piece("PR_Barrel_Salt", FAM, snap=2, tags=["breakable", "quest_prop"], note="open salt barrel, heaped crust")
def _(mb):
    barrel_geo(mb, open_top=True)
    mb.cyl((0, 0, 0.0), 0.26, 0.82, "salt_crust", seg=16)
    mb.ico((0, 0, 0.82), 0.27, "salt_crust", subdiv=2, scale=(1, 1, 0.45), displace=0.25, seed=4, flatten_below=0.0)
    for i in range(5):
        a = i * 1.3
        mb.box((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.75), (0.05, 0.02, 0.22), "salt_crust", m=rot(0, 0, math.degrees(a) + 90))


@piece("PR_Drum_Kerosene", FAM, snap=2, tags=["explodable"], note="55-gal steel drum 0.58 x 0.88 m")
def _(mb):
    mb.cyl((0, 0, 0), 0.29, 0.88, "iron_rusted", seg=16)
    for z in (0.29, 0.59):
        mb.lathe([(0.3, z - 0.015), (0.3, z + 0.015)], "iron_rusted", seg=16, close_top=False, close_bottom=False)
    mb.cyl((0.15, 0.05, 0.88), 0.03, 0.015, "brass_tarnished", seg=8)


def crate_geo(mb, s=1.0, base=(0, 0, 0), m=None):
    with mb.at(T(*base) @ (m or rot())):
        b = 0.06 * s
        h = s
        mb.boxmm((-s / 2 + 0.01, -s / 2 + 0.01, 0.01), (s / 2 - 0.01, s / 2 - 0.01, h - 0.01), "wood_floor")
        for sx in (-1, 1):
            for sy in (-1, 1):
                mb.boxmm((sx * s / 2 - (b if sx > 0 else 0), sy * s / 2 - (b if sy > 0 else 0), 0),
                         (sx * s / 2 + (0 if sx > 0 else b), sy * s / 2 + (0 if sy > 0 else b), h), "wood_dock_wet")
        for z in (0.0, h - b):
            for sy in (-1, 1):
                mb.boxmm((-s / 2, sy * s / 2 - (b if sy > 0 else 0) - 0.005 * sy, z), (s / 2, sy * s / 2 + (0 if sy > 0 else b), z + b), "wood_dock_wet")
            for sx in (-1, 1):
                mb.boxmm((sx * s / 2 - (b if sx > 0 else 0), -s / 2, z), (sx * s / 2 + (0 if sx > 0 else b), s / 2, z + b), "wood_dock_wet")
        # diagonal braces on two faces
        for sy in (-1, 1):
            L = math.hypot(s - 2 * b, h - 2 * b)
            ang = math.degrees(math.atan2(h - 2 * b, s - 2 * b))
            mb.box((0, sy * (s / 2 + 0.005), h / 2), (L, 0.02, b * 0.9), "wood_dock_wet", m=rot(0, -ang * sy, 0))


@piece("PR_Crate_1m", FAM, snap=2, tags=["breakable", "cover"])
def _(mb):
    crate_geo(mb, 1.0)


@piece("PR_Crate_Small", FAM, snap=2, tags=["breakable"], note="0.6 m crate")
def _(mb):
    crate_geo(mb, 0.6)


@piece("PR_Crate_Stack", FAM, snap=2, tags=["cover"], note="three 1 m crates + one small, stacked")
def _(mb):
    crate_geo(mb, 1.0, (-0.52, 0, 0), rot(0, 0, 3))
    crate_geo(mb, 1.0, (0.52, 0.05, 0), rot(0, 0, -4))
    crate_geo(mb, 1.0, (0.0, 0.0, 1.0), rot(0, 0, 12))
    crate_geo(mb, 0.6, (0.4, -0.9, 0), rot(0, 0, 30))


@piece("PR_FishBox", FAM, snap=2, note="open fish box 0.8 x 0.5 x 0.25 m")
def _(mb):
    mb.boxmm((-0.4, -0.25, 0), (0.4, 0.25, 0.02), "wood_dock_wet")
    for sy in (-1, 1):
        mb.boxmm((-0.4, sy * 0.25 - (0.02 if sy > 0 else 0), 0), (0.4, sy * 0.25 + (0 if sy > 0 else 0.02), 0.25), "wood_dock_wet")
    for sx in (-1, 1):
        mb.boxmm((sx * 0.4 - (0.03 if sx > 0 else 0), -0.23, 0), (sx * 0.4 + (0 if sx > 0 else 0.03), 0.23, 0.25), "wood_dock_wet")
    mb.ico((0, 0, 0.12), 0.2, "salt_crust", subdiv=2, scale=(1.6, 1.0, 0.35), displace=0.2, seed=8)


@piece("PR_Chest_Strongbox", FAM, snap=2, tags=["chest", "interactable"], note="iron-bound strongbox 0.9 x 0.55 x 0.6 m; lid hinge socket")
def _(mb):
    mb.boxmm((-0.45, -0.27, 0), (0.45, 0.27, 0.4), "wood_dark")
    mb.cyl((-0.45, 0.0, 0.4), 0.27, 0.9, "wood_dark", seg=10, m=rot(0, 90, 0))
    mb.boxmm((-0.46, -0.28, 0.38), (0.46, 0.28, 0.4), "iron_painted_black")
    for x in (-0.35, 0.0, 0.35):
        mb.lathe([(0.275, -0.025), (0.275, 0.025)], "iron_painted_black", seg=10, base=(x, 0, 0.4),
                 m=rot(0, 90, 0), close_top=False, close_bottom=False)
        mb.boxmm((x - 0.025, -0.28, 0.0), (x + 0.025, -0.27, 0.4), "iron_painted_black")
    mb.boxmm((-0.07, -0.29, 0.28), (0.07, -0.27, 0.42), "brass_tarnished")
    mb.socket("socket_lid_hinge", (0, 0.27, 0.4))


# --------------------------------------------------------------------------- dock
@piece("PR_Bollard", FAM, snap=2, note="cast-iron mooring bollard 0.6 m")
def _(mb):
    mb.cyl((0, 0, 0), 0.3, 0.06, "iron_rusted", seg=12)
    mb.lathe([(0.17, 0.06), (0.15, 0.4), (0.17, 0.45), (0.24, 0.5), (0.24, 0.56), (0.0, 0.6)], "iron_rusted", seg=12)


@piece("PR_RopeCoil", FAM, snap=2, note="coiled hawser 0.8 m")
def _(mb):
    pts = []
    for i in range(80):
        a = i * 0.32
        r = 0.18 + 0.2 * (i / 80) if i < 50 else 0.38 - 0.003 * (i - 50)
        z = 0.03 + 0.06 * (i // 20)
        pts.append((math.cos(a) * r, math.sin(a) * r, z))
    mb.tube(pts, 0.03, "rope", seg=5)


@piece("PR_NetPile", FAM, snap=2, note="heap of fishing net with cork floats")
def _(mb):
    mb.ico((0, 0, 0.15), 0.6, "net", subdiv=3, scale=(1.4, 1.0, 0.45), displace=0.35, dscale=2.5, seed=3,
           flatten_below=-0.1)
    r = mb.rng
    for i in range(9):
        a = r.uniform(0, 6.28)
        d = r.uniform(0.3, 0.8)
        mb.sphere((math.cos(a) * d * 1.3, math.sin(a) * d * 0.9, 0.1 + 0.3 * (1 - d)), 0.06, "wood_floor", seg=6,
                  rings=4, scale=(1, 1, 0.7))


@piece("PR_LobsterPot", FAM, snap=2, note="wooden lath lobster trap 0.9 x 0.55 x 0.45 m with buoy")
def _(mb):
    L, W = 0.9, 0.55
    mb.boxmm((-W / 2, -L / 2, 0), (W / 2, L / 2, 0.03), "wood_dock_wet")
    for y in (-L / 2 + 0.02, 0.0, L / 2 - 0.02):
        pts = [(W / 2 * math.cos(math.pi * k / 8), y, 0.03 + 0.4 * math.sin(math.pi * k / 8)) for k in range(9)]
        mb.tube(pts, 0.012, "wood_dock_wet", seg=4)
    for k in range(9):
        a = math.pi * k / 8
        x = W / 2 * math.cos(a)
        z = 0.03 + 0.4 * math.sin(a)
        mb.box((x, 0, z), (0.035, L, 0.012), "wood_dock_wet", m=rot(0, -math.degrees(a) + 90, 0))
    for y in (-L / 2 + 0.01, L / 2 - 0.01):
        pts = [(W / 2 * math.cos(math.pi * k / 8), y, 0.03 + 0.4 * math.sin(math.pi * k / 8)) for k in range(9)]
        mb.quad(pts, "net")
    mb.tube([(0.2, L / 2, 0.3), (0.35, L / 2 + 0.2, 0.05), (0.5, L / 2 + 0.4, 0.02), (0.55, L / 2 + 0.6, 0.1)], 0.01,
            "rope", seg=4)
    mb.lathe([(0.0, 0.0), (0.07, 0.03), (0.09, 0.15), (0.07, 0.3), (0.02, 0.32), (0.02, 0.5), (0.0, 0.5)],
             "clapboard_painted_green", seg=8, base=(0.55, L / 2 + 0.7, 0.0), m=rot(80, 0, 0))


@piece("PR_Rowboat", FAM, cls="large_prop", snap=2, note="4 m lapstrake dory/rowboat with thwarts and oars; bow toward Unity -Z")
def _(mb):
    n = 17
    secs = []
    for i in range(n):
        t = i / (n - 1)                      # 0 stern .. 1 bow
        y = -2.0 + 4.0 * t
        w = 0.78 * math.sin(math.pi * min(1.0, 0.18 + t * 0.92)) ** 0.8 + 0.02
        if t < 0.08:
            w = max(w, 0.5)
        sheer = 0.55 + 0.18 * (t - 0.45) ** 2 * 4
        keel = 0.0 + 0.1 * max(0.0, t - 0.85) * 6
        pts = []
        for k in range(9):
            a = math.pi * k / 8
            x = -w * math.cos(a)
            z = keel + (sheer - keel) * (1 - math.sin(a) ** 1.4)
            pts.append((x, y, z))
        inner = [(p[0] * (1 - 0.06 / max(w, 0.1)), p[1], p[2] + 0.03) for p in pts]
        secs.append(pts + list(reversed(inner)))
    mb.loft(secs, "clapboard_painted_green", close_sections=True, cap=True)
    for f in list(mb.bm.faces)[-((n - 1) * 18 + 2):]:
        if f.normal.z > 0.3 and f.calc_center_median().z < 0.5:
            f.material_index = mb.mi("wood_dock_wet")
    for y in (-1.1, 0.0, 0.9):
        w = 0.7 if y < 0.5 else 0.55
        mb.boxmm((-w, y - 0.12, 0.38), (w, y + 0.12, 0.42), "wood_dock_wet")
    for s in (-1, 1):
        mb.cyl_between((s * 0.25, -1.6, 0.45), (s * 0.35, 1.2, 0.45), 0.025, "wood_floor", seg=6)
        mb.box((s * 0.35, 1.35, 0.45), (0.14, 0.5, 0.02), "wood_floor")
    mb.boxmm((-0.5, -2.02, 0.1), (0.5, -1.97, 0.62), "clapboard_painted_green")   # transom


# --------------------------------------------------------------------------- vehicles
def wheel(mb, c, r=0.38, w=0.09, spokes=12):
    with mb.at(T(*c) @ rot(0, 90, 0)):
        ring(mb, (0, 0, 0), r - 0.035, 0.04, "rubber", seg=20, pseg=6)
        mb.lathe([(r - 0.075, -w / 3), (r - 0.06, -w / 3), (r - 0.06, w / 3), (r - 0.075, w / 3)], "wood_dark", seg=20,
                 close_top=False, close_bottom=False)
        mb.cyl((0, 0, -0.06), 0.07, 0.12, "brass_tarnished", seg=10)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            mb.cyl_between((math.cos(a) * 0.06, math.sin(a) * 0.06, 0), (math.cos(a) * (r - 0.07), math.sin(a) * (r - 0.07), 0),
                           0.016, "wood_dark", seg=5, caps=False)


@piece("PR_ModelT", FAM, cls="large_prop", snap=2, tags=["cover"],
       note="1920s Ford Model T touring, top up; ~3.4 x 1.7 x 2.0 m; bonnet toward Unity +Z")
def _(mb):
    paint = "car_paint_black"
    wb = 2.54
    tr = 1.42 / 2
    yf, yr = -wb / 2 - 0.35, wb / 2 - 0.35     # front axle at -Y (Unity +Z)
    for y in (yf, yr):
        for s in (-1, 1):
            wheel(mb, (s * tr, y, 0.38))
        mb.cyl_between((-tr, y, 0.38), (tr, y, 0.38), 0.03, "iron_painted_black", seg=6)
    # frame + running boards
    for s in (-1, 1):
        mb.boxmm((s * 0.42 - 0.04, yf - 0.2, 0.48), (s * 0.42 + 0.04, yr + 0.45, 0.6), "iron_painted_black")
        xa, xb = sorted((s * 0.68, s * 0.93))
        mb.boxmm((xa, yf + 0.45, 0.42), (xb, yr - 0.45, 0.45), "iron_painted_black")
    # fenders: arcs over each wheel, joined to the running board
    for y in (yf, yr):
        for s in (-1, 1):
            secs = []
            for k in range(9):
                a = math.radians(-10 + 200 * k / 8) if y == yf else math.radians(-10 + 200 * k / 8)
                a0 = math.pi - a if y == yf else a
                yy = y + math.cos(a0) * 0.46
                zz = 0.38 + math.sin(a0) * 0.46
                secs.append([(s * (tr - 0.08), yy, zz), (s * (tr + 0.13), yy, zz), (s * (tr + 0.13), yy, zz + 0.012)][:2])
            mb.loft(secs if s > 0 else [r[::-1] for r in secs], paint)
    # radiator + bonnet + cowl
    yrad = yf - 0.15
    mb.boxmm((-0.29, yrad - 0.08, 0.6), (0.29, yrad + 0.04, 1.32), "brass_tarnished")
    mb.boxmm((-0.25, yrad - 0.09, 0.66), (0.25, yrad - 0.07, 1.26), "coal")
    mb.cyl((0, yrad - 0.02, 1.32), 0.035, 0.06, "brass_tarnished", seg=8)
    hood = []
    for k in range(2):
        yy = yrad + 0.04 + k * 0.82
        hood.append([(0.27, yy, 0.62), (0.27, yy, 1.15), (0.2, yy, 1.27), (0.0, yy, 1.3), (-0.2, yy, 1.27),
                     (-0.27, yy, 1.15), (-0.27, yy, 0.62)])
    mb.loft(hood, paint)
    ycowl = yrad + 0.86
    mb.loft([[(p[0] * 1.0, ycowl, p[2]) for p in hood[1]],
             [(p[0] * 1.7, ycowl + 0.35, p[2] + (0.05 if p[2] > 1.0 else 0)) for p in hood[1]]], paint)
    # windscreen
    yw = ycowl + 0.35
    for s in (-1, 1):
        mb.boxmm((s * 0.47 - 0.02, yw - 0.02, 1.25), (s * 0.47 + 0.02, yw + 0.02, 1.85), "brass_tarnished")
    mb.boxmm((-0.47, yw - 0.02, 1.83), (0.47, yw + 0.02, 1.87), "brass_tarnished")
    mb.quad([(-0.45, yw, 1.3), (0.45, yw, 1.3), (0.45, yw, 1.82), (-0.45, yw, 1.82)], "glass_grimy")
    # body tub (front + rear seats) as closed lofted shell
    body = []
    for k, (yy, top) in enumerate(((yw, 1.3), (yw + 1.0, 1.25), (yw + 1.05, 1.32), (yr + 0.55, 1.3), (yr + 0.75, 1.1))):
        hw = 0.72 if k < 4 else 0.6
        body.append([(hw, yy, 0.6), (hw, yy, top), (-hw, yy, top), (-hw, yy, 0.6)])
    mb.loft(body, paint, close_sections=True, cap=True)
    for yy in (yw + 0.55, yr + 0.15):
        mb.boxmm((-0.62, yy - 0.25, 1.0), (0.62, yy + 0.25, 1.15), "leather_worn")
        mb.boxmm((-0.62, yy + 0.22, 1.15), (0.62, yy + 0.32, 1.65), "leather_worn")
    # steering
    mb.cyl_between((-0.3, yw + 0.05, 1.05), (-0.3, yw + 0.35, 1.45), 0.02, "iron_painted_black", seg=6)
    ring(mb, (-0.3, yw + 0.36, 1.46), 0.19, 0.015, "wood_dark", seg=16, pseg=4, m=rot(-50, 0, 0))
    # folding top: 4 bows + canvas
    for yy in (yw + 0.05, yw + 0.9, yr + 0.2, yr + 0.65):
        for s in (-1, 1):
            mb.cyl_between((s * 0.7, yy, 1.25), (s * 0.68, yy, 2.0), 0.015, "wood_dark", seg=5)
    mb.boxmm((-0.74, yw, 1.98), (0.74, yr + 0.72, 2.03), "leather_worn")
    mb.loft([[(0.74, yr + 0.72, 2.0), (-0.74, yr + 0.72, 2.0)], [(0.62, yr + 0.85, 1.35), (-0.62, yr + 0.85, 1.35)]],
            "leather_worn")
    # lamps
    for s in (-1, 1):
        mb.cyl_between((s * 0.42, yrad - 0.05, 0.95), (s * 0.42, yrad - 0.05, 1.05), 0.015, "iron_painted_black", seg=5)
        mb.lathe([(0.0, 0.0), (0.1, 0.02), (0.11, 0.12), (0.09, 0.18), (0.0, 0.2)], "iron_painted_black", seg=10,
                 base=(s * 0.42, yrad - 0.05, 1.05), m=rot(90, 0, 0) @ T(0, -0.1, -0.1))
        mb.cyl((s * 0.42, yrad - 0.16, 1.15), 0.09, 0.01, "glass_grimy", seg=10, m=rot(90, 0, 0))
        mb.socket(f"socket_headlamp_{'l' if s < 0 else 'r'}", (s * 0.42, yrad - 0.2, 1.15))


# --------------------------------------------------------------------------- churchyard
@piece("PR_Gravestone_Rounded", FAM, snap=2, note="slate headstone 0.6 x 1.0 m, round top")
def _(mb):
    pts = [(-0.3, 0.0), (0.3, 0.0), (0.3, 0.75)] + [(0.3 * math.cos(math.pi * k / 8), 0.75 + 0.3 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(-0.3, 0.75)]
    with mb.at(rot(-4, 0, 3)):
        mb.poly_prism(pts, -0.04, 0.04, "stone_granite")
    mb.ico((0, -0.3, 0.0), 0.35, "grass_grey", subdiv=2, scale=(1.4, 1.0, 0.12), displace=0.2, seed=2)


@piece("PR_Gravestone_Cross", FAM, snap=2, note="granite Celtic-ish cross 1.4 m on a plinth")
def _(mb):
    mb.boxmm((-0.3, -0.2, 0), (0.3, 0.2, 0.25), "stone_granite")
    mb.boxmm((-0.08, -0.07, 0.25), (0.08, 0.07, 1.4), "stone_granite")
    mb.boxmm((-0.35, -0.07, 0.95), (0.35, 0.07, 1.1), "stone_granite")
    ring(mb, (0, 0, 1.03), 0.18, 0.03, "stone_granite", seg=12, pseg=4, m=rot(90, 0, 0))


@piece("PR_Gravestone_Obelisk", FAM, snap=2, note="family obelisk 2.4 m")
def _(mb):
    mb.boxmm((-0.45, -0.45, 0), (0.45, 0.45, 0.3), "stone_granite")
    mb.boxmm((-0.33, -0.33, 0.3), (0.33, 0.33, 0.8), "stone_granite")
    mb.cyl((0, 0, 0.8), 0.32, 1.4, "stone_granite", seg=4, r2=0.2, m=rot(0, 0, 45))
    mb.cyl((0, 0, 2.2), 0.2, 0.2, "stone_granite", seg=4, r2=0.0, m=rot(0, 0, 45))


@piece("PR_Gravestone_Leaning", FAM, snap=2, note="broken, leaning slab with a fallen top piece")
def _(mb):
    with mb.at(rot(14, 0, -6)):
        mb.poly_prism([(-0.32, 0.0), (0.32, 0.0), (0.32, 0.55), (0.1, 0.7), (-0.05, 0.6), (-0.32, 0.68)], -0.05, 0.05,
                      "stone_granite")
    with mb.at(T(0.35, -0.5, 0.05) @ rot(-80, 0, 30)):
        mb.poly_prism([(-0.25, 0.0), (0.2, 0.0), (0.25, 0.3), (-0.2, 0.25)], -0.05, 0.05, "stone_granite")


@piece("PR_Gravestone_Ledger", FAM, snap=2, note="table tomb 2.0 x 1.0 x 0.8 m")
def _(mb):
    mb.boxmm((-0.95, -0.45, 0), (0.95, 0.45, 0.65), "stone_granite")
    mb.boxmm((-1.05, -0.55, 0.65), (1.05, 0.55, 0.8), "stone_granite")
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.cyl((sx * 0.85, sy * 0.38, 0), 0.07, 0.65, "stone_granite", seg=8)


# --------------------------------------------------------------------------- farm
@piece("PR_Haystack", FAM, cls="prop", snap=4, note="domed rick 3.6 m dia x 2.8 m with stack pole")
def _(mb):
    secs = []
    n = 20
    for k in range(9):
        t = k / 8
        z = 2.7 * t
        rr = 1.8 * (1 - t ** 2.2) + 0.03
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            d = rr * (1 + 0.08 * fbm3((math.cos(a), math.sin(a), z), 1.5, 3, (2, 2, 2)))
            row.append((math.cos(a) * d, math.sin(a) * d, z))
        secs.append(row)
    mb.loft(secs, "hay", close_sections=True, cap=True)
    mb.cyl((0, 0, 2.4), 0.05, 1.0, "wood_dock_wet", seg=6)


@piece("PR_HayBale", FAM, snap=2, tags=["cover"], note="tied square bale 1.0 x 0.5 x 0.4 m")
def _(mb):
    mb.boxmm((-0.5, -0.25, 0), (0.5, 0.25, 0.4), "hay")
    for x in (-0.25, 0.25):
        mb.boxmm((x - 0.01, -0.255, -0.005), (x + 0.01, 0.255, 0.405), "rope")


@piece("PR_Scarecrow_Frame", FAM, snap=2, tags=["spawner_scarecrow"],
       note="post and crossbar with sack head, coat and hat; socket_spawn at the base")
def _(mb):
    mb.boxmm((-0.06, -0.06, 0), (0.06, 0.06, 2.4), "wood_dock_wet")
    mb.boxmm((-0.85, -0.05, 1.75), (0.85, 0.05, 1.85), "wood_dock_wet")
    mb.sphere((0, 0, 2.15), 0.17, "burlap", seg=10, rings=8, scale=(1, 0.9, 1.15))
    mb.lathe([(0.0, 0.0), (0.3, 0.0), (0.3, 0.02), (0.13, 0.03), (0.12, 0.18), (0.0, 0.19)], "wool_coat", seg=12,
             base=(0, 0, 2.28), m=rot(-6, 4, 0))
    mb.boxmm((-0.28, -0.12, 1.05), (0.28, 0.12, 1.85), "wool_coat")
    for s in (-1, 1):
        mb.box((s * 0.55, 0, 1.78), (0.55, 0.16, 0.14), "wool_coat", m=rot(0, s * 5, 0))
        mb.cyl((s * 0.85, 0, 1.6), 0.03, 0.2, "hay", seg=5)
    mb.cyl((0, 0, 0.85), 0.05, 0.25, "hay", seg=5)
    mb.socket("socket_spawn", (0, -0.6, 0))


def pumpkin(mb, c, r, seed=0.0):
    secs = []
    for k in range(9):
        t = k / 8
        a = math.pi * (t - 0.5)
        rr = r * math.cos(a) * 1.15 + 0.004
        z = r * 0.8 * (math.sin(a) + 1)
        row = []
        for i in range(16):
            b = 2 * math.pi * i / 16
            d = rr * (1 + 0.07 * math.cos(10 * b + seed))
            row.append((c[0] + math.cos(b) * d, c[1] + math.sin(b) * d, c[2] + z))
        secs.append(row)
    mb.loft(secs, "pumpkin", close_sections=True, cap=True)
    mb.cyl((c[0], c[1], c[2] + r * 1.55), r * 0.08, r * 0.35, "bark", seg=5, m=rot(10, 5, 0))


@piece("PR_Pumpkin", FAM, snap=2, note="single field pumpkin 0.45 m")
def _(mb):
    pumpkin(mb, (0, 0, 0), 0.24)


@piece("PR_Pumpkin_Patch", FAM, snap=2, note="cluster of 6 pumpkins with vines on a 2 m patch")
def _(mb):
    r = mb.rng
    pts = []
    for i in range(6):
        x, y = r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8)
        rr = r.uniform(0.14, 0.28)
        pumpkin(mb, (x, y, 0), rr, seed=i)
        pts.append((x, y, 0.03))
    mb.tube(pts, 0.015, "foliage_ash", seg=4)


def branch(mb, p, d, length, radius, depth, rng, out_leaves, out_tips, gnarl=0.35):
    pts = [p]
    radii = [radius]
    cur = Vector(p)
    dirv = Vector(d).normalized()
    segs = 4
    for i in range(segs):
        jitter = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.8))) * gnarl
        dirv = (dirv + jitter).normalized()
        cur = cur + dirv * (length / segs)
        pts.append(cur.copy())
        radii.append(radius * (1 - 0.65 * (i + 1) / segs))
    mb.tube(pts, radii, "bark", seg=6 if depth < 2 else 4, caps=False)
    if depth >= 3:
        out_tips.append((cur.copy(), dirv.copy()))
        return
    if depth >= 2:
        out_leaves.append(cur.copy())
    nkids = 3 if depth == 0 else 2
    for k in range(nkids):
        a = 2 * math.pi * (k / nkids) + rng.uniform(-0.5, 0.5)
        nd = (dirv + Vector((math.cos(a), math.sin(a), 0.2)) * 0.9).normalized()
        branch(mb, pts[-1 if depth else -2], nd, length * 0.62, radii[-1] * 1.25, depth + 1, rng, out_leaves, out_tips,
               gnarl)


def apple_tree(mb, seed, hue=False, leaves=True):
    import random
    rng = random.Random(seed)
    lv, tips = [], []
    lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1.0))
    # trunk
    branch(mb, (0, 0, -0.2), lean, 2.2, 0.22, 0, rng, lv, tips, gnarl=0.25)
    if leaves:
        for i, c in enumerate(lv):
            mb.ico((c.x, c.y, c.z + 0.1), 0.75, "foliage_ash", subdiv=2, scale=(1.2, 1.2, 0.8), displace=0.5, dscale=2.0,
                   seed=seed + i)
    for i, (c, d) in enumerate(tips[:: (2 if hue else 4)]):
        mat = "hue_emissive" if hue else "pumpkin"
        mb.sphere((c.x, c.y, c.z - 0.08), 0.045 if not hue else 0.06, mat, seg=6, rings=4)
    for r_ in range(5):
        a = rng.uniform(0, 6.28)
        mb.cyl_between((0, 0, 0.1), (math.cos(a) * 0.9, math.sin(a) * 0.9, -0.15), 0.1, "bark", seg=5, r2=0.03)
    if hue:
        for k in range(5):
            a = k * 1.25
            pts = [(math.cos(a) * 0.2, math.sin(a) * 0.2, 0.3 + j * 0.35) for j in range(6)]
            pts = [(p[0] + 0.12 * math.sin(j * 1.7 + k), p[1] + 0.12 * math.cos(j * 1.3 + k), p[2]) for j, p in enumerate(pts)]
            mb.tube(pts, [0.045 - 0.006 * j for j in range(6)], "hue_emissive", seg=4)


for _i, _s in enumerate((11, 23, 37)):
    def _mk(i=_i, s=_s):
        @piece(f"PR_AppleTree_{'ABC'[i]}", FAM, cls="large_prop", snap=4,
               note="gnarled orchard apple tree, ash-grey foliage, ~5 m; 4 m footprint")
        def _(mb):
            apple_tree(mb, s)
    _mk()


@piece("PR_AppleTree_HueOvergrown", FAM, cls="large_prop", snap=4, tags=["hue"],
       note="Colour-touched apple tree: bare, Hue veins up the trunk, glowing apples (SG_Hue slot)")
def _(mb):
    apple_tree(mb, 51, hue=True, leaves=False)


# --------------------------------------------------------------------------- fire & light
@piece("PR_Brazier", FAM, snap=2, tags=["light_fire_1700K"], note="iron tripod brazier 1.1 m; socket_fire at the coals")
def _(mb):
    for k in range(3):
        a = 2 * math.pi * k / 3
        mb.cyl_between((math.cos(a) * 0.45, math.sin(a) * 0.45, 0), (math.cos(a) * 0.2, math.sin(a) * 0.2, 0.8), 0.025,
                       "iron_rusted", seg=5)
    mb.lathe([(0.12, 0.78), (0.3, 0.84), (0.42, 0.98), (0.44, 1.05), (0.4, 1.05), (0.38, 1.0), (0.28, 0.9), (0.12, 0.85)],
             "iron_rusted", seg=14)
    mb.ico((0, 0, 0.92), 0.33, "coal", subdiv=2, scale=(1, 1, 0.3), displace=0.4, seed=6)
    r = mb.rng
    for i in range(6):
        mb.ico((r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2), 1.0), 0.05, "ember", subdiv=1, displace=0.3, seed=i)
    mb.socket("socket_fire", (0, 0, 1.05))


@piece("PR_HavenLamp_Post", FAM, snap=2, tags=["haven", "light_haven_2200K"],
       note="hero safe-haven lamp standard 3.2 m, big brass lantern; unlit/lit via material state; socket_light")
def _(mb):
    mb.boxmm((-0.4, -0.4, 0), (0.4, 0.4, 0.3), "stone_granite")
    mb.lathe([(0.2, 0.3), (0.2, 0.4), (0.12, 0.5), (0.09, 2.3), (0.13, 2.4), (0.13, 2.45)], "iron_painted_black", seg=12)
    zb = 2.45
    mb.lathe([(0.18, zb), (0.22, zb + 0.08)], "brass_tarnished", seg=12, close_top=False)
    for k in range(6):
        a = 2 * math.pi * k / 6
        mb.cyl_between((math.cos(a) * 0.2, math.sin(a) * 0.2, zb + 0.08), (math.cos(a) * 0.26, math.sin(a) * 0.26, zb + 0.6),
                       0.015, "brass_tarnished", seg=4)
    mb.lathe([(0.19, zb + 0.08), (0.25, zb + 0.6)], "glass_grimy", seg=6, close_top=False, close_bottom=False)
    mb.lathe([(0.27, zb + 0.6), (0.3, zb + 0.66), (0.12, zb + 0.85), (0.05, zb + 0.9), (0.0, zb + 0.95)], "brass_tarnished", seg=12)
    ring(mb, (0, 0, zb + 1.0), 0.06, 0.012, "brass_tarnished", seg=10, pseg=4, m=rot(90, 0, 0))
    mb.sphere((0, 0, zb + 0.32), 0.09, "lamp_glow", seg=10, rings=6)
    mb.socket("socket_light", (0, 0, zb + 0.32))


def hurricane_lantern(mb, base=(0, 0, 0)):
    x, y, z = base
    mb.lathe([(0.0, 0.0), (0.09, 0.0), (0.1, 0.06), (0.07, 0.1)], "iron_rusted", seg=10, base=base)
    mb.lathe([(0.04, 0.1), (0.07, 0.14), (0.075, 0.22), (0.05, 0.27), (0.04, 0.28)], "glass_grimy", seg=10, base=base,
             close_top=False, close_bottom=False)
    mb.lathe([(0.06, 0.28), (0.07, 0.31), (0.03, 0.36), (0.0, 0.37)], "iron_rusted", seg=10, base=base)
    for k in range(4):
        a = math.pi / 2 * k
        mb.cyl_between((x + math.cos(a) * 0.08, y + math.sin(a) * 0.08, z + 0.1),
                       (x + math.cos(a) * 0.08, y + math.sin(a) * 0.08, z + 0.29), 0.006, "iron_rusted", seg=4)
    pts = [(x + 0.1 * math.cos(math.pi * k / 8), y, z + 0.2 + 0.25 * math.sin(math.pi * k / 8)) for k in range(9)]
    mb.tube(pts, 0.005, "iron_rusted", seg=4)
    mb.sphere((x, y, z + 0.19), 0.025, "lamp_glow", seg=6, rings=4)


@piece("PR_HavenLamp_BarnLantern", FAM, snap=2, tags=["haven", "light_kerosene_1900K"],
       note="hurricane lantern on an iron hook bracket (barn haven); socket_light")
def _(mb):
    mb.boxmm((-0.05, 0.0, 1.6), (0.05, 0.04, 2.2), "wood_dock_wet")
    mb.cyl_between((0, 0.0, 2.1), (0, -0.4, 2.1), 0.012, "iron_rusted", seg=5)
    mb.cyl_between((0, -0.4, 2.1), (0, -0.4, 2.02), 0.008, "iron_rusted", seg=4)
    hurricane_lantern(mb, (0, -0.4, 1.6))
    mb.socket("socket_light", (0, -0.4, 1.79))


@piece("PR_Lantern_Kerosene", FAM, snap=2, tags=["light_kerosene_1900K"], note="0.37 m hurricane lantern, ground/hand prop")
def _(mb):
    hurricane_lantern(mb)
    mb.socket("socket_light", (0, 0, 0.19))


@piece("PR_VotiveRack_Haven", FAM, snap=2, tags=["haven", "light_candle_1850K"],
       note="iron votive rack, 3 tiers x 8 candles (St. Brendan haven); socket_light")
def _(mb):
    for x in (-0.6, 0.6):
        mb.boxmm((x - 0.02, -0.2, 0), (x + 0.02, 0.2, 0.03), "iron_painted_black")
        mb.boxmm((x - 0.015, -0.015, 0), (x + 0.015, 0.015, 1.25), "iron_painted_black")
    for k in range(3):
        z = 0.7 + k * 0.2
        y = -0.12 + k * 0.12
        mb.boxmm((-0.62, y - 0.05, z - 0.02), (0.62, y + 0.05, z), "iron_painted_black")
        for i in range(8):
            x = -0.52 + i * 0.148
            h = 0.06 + ((i * 7 + k * 3) % 5) * 0.02
            mb.cyl((x, y, z), 0.022, h, "wax_candle", seg=6)
            mb.sphere((x, y, z + h + 0.025), 0.012, "lamp_glow", seg=5, rings=3, scale=(1, 1, 1.8))
    mb.socket("socket_light", (0, 0, 1.1))


@piece("PR_WaypointObelisk", FAM, snap=2, tags=["waypoint", "interactable"],
       note="2 x 2 x 4 m granite obelisk with a brass star chart; star studs use lamp_glow for the active state")
def _(mb):
    mb.boxmm((-1.0, -1.0, 0), (1.0, 1.0, 0.25), "stone_granite")
    mb.boxmm((-0.75, -0.75, 0.25), (0.75, 0.75, 0.55), "stone_granite")
    mb.cyl((0, 0, 0.55), 0.55 * math.sqrt(2) * 0.95, 3.0, "stone_granite", seg=4, r2=0.3 * math.sqrt(2), m=rot(0, 0, 45))
    mb.cyl((0, 0, 3.55), 0.3 * math.sqrt(2), 0.45, "stone_granite", seg=4, r2=0.0, m=rot(0, 0, 45))
    with mb.at(T(0, -0.5, 2.1) @ rot(90 - 3.5, 0, 0)):
        mb.cyl((0, 0, 0), 0.36, 0.03, "brass_tarnished", seg=20)
        ring(mb, (0, 0, 0.03), 0.3, 0.012, "brass_tarnished", seg=20, pseg=4)
        ring(mb, (0, 0, 0.03), 0.18, 0.01, "brass_tarnished", seg=16, pseg=4)
        r = mb.rng
        for i in range(9):
            a = r.uniform(0, 6.28)
            d = r.uniform(0.05, 0.32)
            mb.sphere((math.cos(a) * d, math.sin(a) * d, 0.035), 0.018, "lamp_glow", seg=6, rings=4)
    mb.socket("socket_glow", (0, -0.6, 2.1))


@piece("PR_StarFragment", FAM, cls="large_prop", snap=4, tags=["hue", "boss_arena", "light_hue"],
       note="the Drowned Star fragment, ~6 m: Hue crystal shards, chains to anchors, Hue-glass roots; "
            "M_hue_emissive is the SG_Hue slot (EV 13)")
def _(mb):
    r = mb.rng
    mb.ico((0, 0, 0.2), 1.6, "rock_wet", subdiv=3, scale=(1.2, 1.1, 0.4), displace=0.4, seed=91, flatten_below=-0.2)
    shards = [((0, 0, 0.6), (0.05, 0.1, 1), 6.0, 0.55)]
    for k in range(7):
        a = 2 * math.pi * k / 7 + r.uniform(-0.3, 0.3)
        tilt = r.uniform(0.35, 0.8)
        shards.append(((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.5), (math.cos(a) * tilt, math.sin(a) * tilt, 1),
                       r.uniform(1.6, 3.6), r.uniform(0.18, 0.35)))
    for (p, d, L, rad) in shards:
        p = Vector(p)
        d = Vector(d).normalized()
        mid = p + d * (L * 0.35)
        mb.cyl_between(p, mid, rad * 0.8, "hue_emissive", seg=5, r2=rad)
        mb.cyl_between(mid, p + d * L, rad, "hue_emissive", seg=5, r2=0.0)
    # chains: links alternate orientation, sag from shard to ground anchor
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        p0 = Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, 3.2))
        p1 = Vector((math.cos(a) * 4.2, math.sin(a) * 4.2, 0.3))
        mb.boxmm((p1.x - 0.25, p1.y - 0.25, 0), (p1.x + 0.25, p1.y + 0.25, 0.35), "stone_granite")
        n = 14
        for i in range(n):
            t = (i + 0.5) / n
            q = p0.lerp(p1, t) + Vector((0, 0, -1.0 * math.sin(math.pi * t)))
            tang = (p1 - p0).normalized()
            yaw = math.degrees(math.atan2(tang.y, tang.x))
            pitch = math.degrees(math.atan2(tang.z, math.hypot(tang.x, tang.y)))
            m = rot(90 if i % 2 else 0, 0, 0)
            with mb.at(T(*q) @ rot(0, -pitch, yaw) @ m @ rot(0, 90, 0)):
                ring(mb, (0, 0, 0), 0.12, 0.03, "iron_rusted", seg=8, pseg=4, m=None)
    # Hue-glass roots
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.2
        pts = []
        for j in range(6):
            t = j / 5
            d = 0.8 + 3.2 * t
            pts.append((math.cos(a + 0.3 * t) * d, math.sin(a + 0.3 * t) * d, 0.5 * (1 - t) - 0.05 + 0.1 * math.sin(t * 9 + k)))
        mb.tube(pts, [0.16 * (1 - 0.85 * j / 5) for j in range(6)], "hue_emissive", seg=5)
    mb.socket("socket_hue_light", (0, 0, 3.0))


# --------------------------------------------------------------------------- lighthouse
@piece("EN_Lighthouse_LampGallery", "Lighthouse", cls="building", snap=4, tags=["light_lighthouse_2900K", "hue"],
       note="z02b top: 18 m gallery floor with rail, 4 iron pillars, 5 m glazed lamp room, copper dome, "
            "4 m Fresnel lens (glass rings + Hue core); sockets for the beam and lens")
def _(mb):
    R = 9.0
    mb.lathe([(R, -0.4), (R, 0.0), (0.0, 0.0)], "iron_painted_black", seg=32)
    mb.lathe([(0.0, -0.4), (R - 0.4, -0.4), (R - 1.2, -1.2), (4.0, -1.2)], "stone_granite", seg=32, close_top=False)
    # rail
    n = 36
    for i in range(n):
        a = 2 * math.pi * i / n
        mb.cyl((math.cos(a) * (R - 0.15), math.sin(a) * (R - 0.15), 0), 0.03, 1.1, "iron_painted_black", seg=5)
    for z, rr in ((1.1, 0.035), (0.55, 0.02)):
        ring(mb, (0, 0, z), R - 0.15, rr, "iron_painted_black", seg=36, pseg=4)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c = (math.cos(a) * 5.5, math.sin(a) * 5.5, 0)
        mb.lathe([(0.45, 0.0), (0.45, 0.2), (0.3, 0.3), (0.3, 5.6), (0.4, 5.75), (0.4, 5.9)], "iron_painted_black", seg=12,
                 base=c)
    # lamp room
    RL = 2.5
    sides = 10
    mb.lathe([(RL, 0.0), (RL, 1.0), (0.0, 1.0)], "iron_painted_black", seg=sides)
    for i in range(sides):
        a0 = 2 * math.pi * i / sides
        a1 = 2 * math.pi * (i + 1) / sides
        p0 = (math.cos(a0) * RL, math.sin(a0) * RL)
        p1 = (math.cos(a1) * RL, math.sin(a1) * RL)
        mb.quad([(p0[0], p0[1], 1.0), (p1[0], p1[1], 1.0), (p1[0], p1[1], 4.6), (p0[0], p0[1], 4.6)], "glass_grimy")
        mb.cyl((p0[0], p0[1], 1.0), 0.04, 3.6, "iron_painted_black", seg=5)
        for z in (2.2, 3.4):
            mb.cyl_between((p0[0], p0[1], z), (p1[0], p1[1], z), 0.025, "iron_painted_black", seg=4)
    mb.lathe([(RL + 0.35, 4.6), (RL + 0.35, 4.75), (RL, 5.0), (1.6, 5.9), (0.8, 6.4), (0.35, 6.6), (0.0, 6.62)],
             "copper_verdigris", seg=sides * 2)
    mb.sphere((0, 0, 6.85), 0.28, "copper_verdigris", seg=10, rings=6)
    mb.cyl((0, 0, 7.1), 0.02, 1.2, "iron_painted_black", seg=4)
    # Fresnel lens: stacked prism rings around a Hue core
    mb.cyl((0, 0, 1.0), 0.5, 0.6, "brass_tarnished", seg=12)
    for k in range(9):
        z = 1.6 + k * 0.42
        rr = 0.95 - abs(k - 4) * 0.06
        mb.lathe([(rr - 0.06, z), (rr, z + 0.1), (rr - 0.02, z + 0.38), (rr - 0.08, z + 0.4)], "glass_grimy", seg=16,
                 close_top=False, close_bottom=False)
        ring(mb, (0, 0, z), rr - 0.03, 0.02, "brass_tarnished", seg=16, pseg=4)
    mb.ico((0, 0, 3.4), 0.35, "hue_emissive", subdiv=2, scale=(1, 1, 1.3), displace=0.3, seed=7)
    mb.socket("socket_lens", (0, 0, 3.4))
    mb.socket("socket_beam", (0, 0, 3.4))
