"""fam_rail.py - Gallows Cut railway kit (kit: Rail): standard-gauge track (1.435 m) on ballast,
7.5 deg curve, buffer stop, wooden clerestory passenger carriage (stalled train), telegraph pole.

Track pieces run along Unity Z; pivot at the centre of the segment on top of the ballast
(z = 0). Rail head top is at +0.30 m; vehicles use the same pivot level (wheels on the rails),
so a carriage dropped on a track pivot sits correctly.
"""
import math

from mathutils import Vector

from common import rot, T
from kit import piece
from fam_town import solid_with_openings

FAM = "Rail"
GAUGE = 1.435
RAIL_X = GAUGE / 2 + 0.036
RAIL_PROFILE = [(-0.065, 0.0), (0.065, 0.0), (0.065, 0.015), (0.008, 0.03), (0.008, 0.11), (0.035, 0.12),
                (0.035, 0.15), (-0.035, 0.15), (-0.035, 0.12), (-0.008, 0.11), (-0.008, 0.03), (-0.065, 0.015)]
BALLAST = [(-1.9, -0.3), (1.9, -0.3), (1.5, 0.0), (-1.5, 0.0)]


def path_frames(kind, L=4.0, angle=7.5, n=6):
    """[(pos, tangent, right)] along the track centre line (starts at y = -L/2)."""
    out = []
    if kind == "straight":
        for i in range(n + 1):
            y = -L / 2 + L * i / n
            out.append((Vector((0, y, 0)), Vector((0, 1, 0)), Vector((1, 0, 0))))
    else:
        R = L / math.radians(angle)
        for i in range(n + 1):
            a = math.radians(angle) * i / n
            p = Vector((R - R * math.cos(a), -L / 2 + R * math.sin(a), 0))
            t = Vector((math.sin(a), math.cos(a), 0))
            out.append((p, t, Vector((t.y, -t.x, 0))))
    return out


def sweep(mb, frames, profile, mid, xoff=0.0, z0=0.0):
    secs = []
    for p, t, r in frames:
        secs.append([p + r * (xoff + q[0]) + Vector((0, 0, z0 + q[1])) for q in profile])
    mb.loft(secs, mid, close_sections=True, cap=True)


def track(mb, kind="straight"):
    fr = path_frames(kind)
    sweep(mb, fr, BALLAST, "gravel_ballast")
    for s in (-1, 1):
        sweep(mb, fr, RAIL_PROFILE, "iron_rusted", xoff=s * RAIL_X, z0=0.15)
    L = 4.0
    n = 7
    full = path_frames(kind, n=56)
    for i in range(n):
        p, t, r = full[int((i + 0.5) / n * 56)]
        ang = math.degrees(math.atan2(t.x, t.y))
        mb.box((p.x, p.y, 0.06), (2.6, 0.24, 0.17), "wood_dock_wet", m=rot(0, 0, -ang))
        for s in (-1, 1):
            q = p + r * (s * RAIL_X)
            mb.box((q.x, q.y, 0.155), (0.34, 0.2, 0.02), "iron_rusted", m=rot(0, 0, -ang))


@piece("EN_Rail_Track_Straight_4m", FAM, cls="tile", snap=4, pivot="tile", note="1.435 m gauge; rail head top +0.30")
def _(mb):
    track(mb)


@piece("EN_Rail_Track_Curve_7p5deg_4m", FAM, cls="tile", snap=4, pivot="tile",
       note="4 m of track turning 7.5 deg (R = 30.6 m) toward Unity -X; start tangent along Unity -Z")
def _(mb):
    track(mb, "curve")


@piece("EN_Rail_Track_BufferStop", FAM, cls="tile", snap=4, pivot="tile", note="4 m track ending in a timber buffer stop at the Unity -Z end")
def _(mb):
    track(mb)
    y = 1.8
    mb.boxmm((-1.4, y - 0.15, 0.3), (1.4, y + 0.15, 1.3), "wood_dark")
    for s in (-1, 1):
        mb.cyl_between((s * 0.9, y + 0.2, 0.15), (s * 0.9, y - 1.6, 1.0), 0.09, "wood_dock_wet", seg=6)
        mb.cyl((s * 0.85, y - 0.15, 1.0), 0.17, 0.35, "iron_rusted", seg=12, m=rot(90, 0, 0))
        mb.cyl((s * 0.85, y - 0.5, 1.0), 0.22, 0.05, "iron_rusted", seg=12, m=rot(90, 0, 0))
    mb.ico((0, y + 1.0, 0.1), 0.7, "gravel_ballast", subdiv=2, scale=(1.6, 1.0, 0.5), displace=0.2, seed=3)


def wheelset(mb, y, z=0.3):
    for s in (-1, 1):
        x = s * RAIL_X
        mb.cyl((x - s * 0.06, y, z + 0.45), 0.45, 0.12, "iron_rusted", seg=16, m=rot(0, 90, 0) @ T(0, 0, -0.06))
        mb.cyl((x - s * 0.02, y, z + 0.45), 0.48, 0.03, "iron_rusted", seg=16, m=rot(0, 90, 0) @ T(0, 0, -0.015))
    mb.cyl_between((-RAIL_X, y, z + 0.45), (RAIL_X, y, z + 0.45), 0.07, "iron_rusted", seg=8)


def bogie(mb, yc, z=0.3):
    for dy in (-1.0, 1.0):
        wheelset(mb, yc + dy, z)
    for s in (-1, 1):
        mb.boxmm((s * 0.95 - 0.08, yc - 1.5, z + 0.35), (s * 0.95 + 0.08, yc + 1.5, z + 0.6), "iron_painted_black")
        mb.cyl((s * 0.95, yc - 0.3, z + 0.6), 0.1, 0.35, "iron_painted_black", seg=8)
        mb.cyl((s * 0.95, yc + 0.3, z + 0.6), 0.1, 0.35, "iron_painted_black", seg=8)
    mb.boxmm((-1.1, yc - 0.3, z + 0.6), (1.1, yc + 0.3, z + 0.85), "iron_painted_black")


@piece("EN_Rail_PassengerCarriage", FAM, cls="large_prop", snap=4, pivot="tile",
       tags=["walkthrough_interior"],
       note="20 x 3 x 4.3 m wooden clerestory coach; end doors 1.2 m (narrower than the 2 m NavMesh door rule - "
            "treat as a 1-wide passage); interior benches; sits on a track pivot")
def _(mb):
    Lb = 18.0
    W = 2.9
    fz = 1.35          # floor level
    wz = 3.55          # eaves
    body = "clapboard_painted_green"
    # underframe + bogies
    mb.boxmm((-1.3, -Lb / 2 - 1.0, fz - 0.35), (1.3, Lb / 2 + 1.0, fz), "iron_painted_black")
    for yc in (-6.3, 6.3):
        bogie(mb, yc)
    for s in (-1, 1):
        mb.cyl_between((s * 0.9, -5.0, fz - 0.4), (s * 0.9, 0, fz - 0.9), 0.02, "iron_painted_black", seg=5)
        mb.cyl_between((s * 0.9, 0, fz - 0.9), (s * 0.9, 5.0, fz - 0.4), 0.02, "iron_painted_black", seg=5)
    mb.boxmm((-0.8, -1.2, fz - 0.9), (0.8, 1.2, fz - 0.35), "wood_dark")          # battery box
    # side walls with 12 windows
    ops = []
    for i in range(12):
        y = -Lb / 2 + 1.0 + i * (Lb - 2.0) / 11
        ops.append((y - 0.32, y + 0.32, fz + 0.95, fz + 1.85))
    for s in (-1, 1):
        with mb.at(T(s * W / 2, 0, fz) @ rot(0, 0, 90 * s)):
            f = solid_with_openings(mb, -Lb / 2, Lb / 2, 0, wz - fz, 0, 0.08,
                                    [(o[0], o[1], o[2] - fz, o[3] - fz) for o in ops], body)
            mb.assign_by_normal(f, mb.xf.to_3x3() @ Vector((0, 1, 0)), "wood_dark")
            for o in ops:
                mb.quad([(o[0], 0.04, o[2] - fz), (o[1], 0.04, o[2] - fz), (o[1], 0.04, o[3] - fz),
                         (o[0], 0.04, o[3] - fz)], "glass_grimy")
            mb.boxmm((-Lb / 2, -0.03, 0.9), (Lb / 2, 0.0, 0.95), "trim_paint")
            mb.boxmm((-Lb / 2, -0.03, 1.9), (Lb / 2, 0.0, 1.95), "trim_paint")
    # end walls with 1.2 m doors
    for s in (-1, 1):
        with mb.at(T(0, s * Lb / 2, fz) @ rot(0, 0, 0 if s < 0 else 180)):
            f = solid_with_openings(mb, -W / 2, W / 2, 0, wz - fz + 0.35, 0, 0.08, [(-0.6, 0.6, 0, 2.05)], body)
            mb.assign_by_normal(f, mb.xf.to_3x3() @ Vector((0, 1, 0)), "wood_dark")
        # open platform, rails, steps
        y0, y1 = sorted((s * Lb / 2, s * (Lb / 2 + 1.0)))
        mb.boxmm((-1.3, y0, fz - 0.05), (1.3, y1, fz), "wood_dock_wet")
        ye = s * (Lb / 2 + 0.95)
        for x in (-1.25, -0.6, 0.6, 1.25):
            mb.cyl((x, ye, fz), 0.025, 1.0, "iron_painted_black", seg=6)
        for x0, x1 in ((-1.25, -0.6), (0.6, 1.25)):
            mb.cyl_between((x0, ye, fz + 1.0), (x1, ye, fz + 1.0), 0.025, "iron_painted_black", seg=6)
        for k in range(3):
            yy0, yy1 = (y1 - 0.45, y1 - 0.05) if s > 0 else (y0 + 0.05, y0 + 0.45)
            for sx in (-1, 1):
                xa, xb = sorted((sx * 1.0, sx * 1.35))
                mb.boxmm((xa, yy0, fz - 0.3 - k * 0.32), (xb, yy1, fz - 0.27 - k * 0.32), "iron_painted_black")
    # floor + roof (arched main roof, raised clerestory)
    mb.boxmm((-W / 2, -Lb / 2, fz), (W / 2, Lb / 2, fz + 0.05), "wood_floor")
    n = 6
    def arc(w, h, z0, k):
        return [(w / 2 * math.cos(math.pi * i / k), z0 + h * math.sin(math.pi * i / k)) for i in range(k + 1)]
    lower = [(W / 2 + 0.1, wz), (W / 2 - 0.1, wz + 0.22), (0.75, wz + 0.32)]
    for s in (-1, 1):
        secs = [[(s * p[0], y, p[1]) for p in lower] for y in (-Lb / 2 - 0.9, Lb / 2 + 0.9)]
        mb.loft(secs[::-1] if s > 0 else secs, "iron_painted_black")
        # clerestory side with small windows
        mb.boxmm((s * 0.75 - 0.03, -Lb / 2 + 0.5, wz + 0.32), (s * 0.75 + 0.03, Lb / 2 - 0.5, wz + 0.68), body)
        for i in range(10):
            y = -Lb / 2 + 1.2 + i * (Lb - 2.4) / 9
            mb.boxmm((s * 0.79 - 0.01, y - 0.25, wz + 0.4), (s * 0.79 + 0.01, y + 0.25, wz + 0.6), "glass_grimy")
    top = arc(1.7, 0.18, wz + 0.68, n)
    secs = [[(p[0], y, p[1]) for p in top] for y in (Lb / 2 - 0.3, -Lb / 2 + 0.3)]
    mb.loft(secs, "iron_painted_black")
    # interior: 11 rows of facing benches each side, aisle 0.7 m
    for i in range(11):
        y = -Lb / 2 + 1.3 + i * (Lb - 2.6) / 10
        for s in (-1, 1):
            xa, xb = sorted((s * 0.38, s * (W / 2 - 0.08)))
            mb.boxmm((xa, y - 0.25, fz + 0.4), (xb, y + 0.25, fz + 0.5), "leather_worn")
            mb.boxmm((xa, y + 0.25, fz + 0.05), (xb, y + 0.33, fz + 1.15), "leather_worn")
        for s in (-1, 1):
            xa, xb = sorted((s * 0.4, s * (W / 2 - 0.1)))
            if i % 3 == 0:       # luggage racks
                mb.boxmm((xa, y - 0.3, fz + 1.9), (xb, y + 0.3, fz + 1.93), "brass_tarnished")
    for y in (-6.0, 0.0, 6.0):
        mb.socket(f"socket_light_interior_{int(y):+d}".replace("+", "p").replace("-", "m"), (0, y, wz + 0.5))
    mb.socket("socket_door_front", (0, -Lb / 2 - 0.5, fz))
    mb.socket("socket_door_back", (0, Lb / 2 + 0.5, fz))


@piece("EN_Rail_TelegraphPole", FAM, cls="prop", snap=2, pivot="bottom_centre",
       note="8 m pole, two crossarms with glass insulators; wire sockets on the insulators")
def _(mb):
    mb.cyl((0, 0, 0), 0.14, 8.0, "wood_dock_wet", seg=8, r2=0.11)
    for k, z in enumerate((7.4, 6.8)):
        mb.boxmm((-0.9, -0.06, z - 0.06), (0.9, 0.06, z + 0.06), "wood_dock_wet")
        for x in (-0.8, -0.4, 0.4, 0.8):
            mb.cyl((x, 0, z + 0.06), 0.012, 0.1, "wood_dock_wet", seg=4)
            mb.lathe([(0.045, 0.0), (0.05, 0.03), (0.035, 0.09), (0.0, 0.12)], "glass_grimy", seg=8,
                     base=(x, 0, z + 0.14))
            mb.socket(f"socket_wire_{k}_{int((x + 1) * 10)}", (x, 0, z + 0.25))
    for s in (-1, 1):
        mb.cyl_between((s * 0.6, 0, 7.35), (0, 0, 6.7), 0.02, "iron_rusted", seg=4)
