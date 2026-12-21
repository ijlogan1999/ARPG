"""fam_fence.py - fences and field walls (kits: Farm, Harbor, Church).

All 4 m runs: pivot at the bottom-centre of the run (Unity +Z = the side the front faces).
Runs carry ONE post at x = -2 m (Blender) so tiled runs never double posts; close a run with
the matching *_Post piece.
"""
import math

from common import rot, T
from kit import piece

FAM = "Fence"


def split_rail(mb, x0, x1, z, r, broken_at=None, drop=0.0):
    rr = mb.rng
    if broken_at is None:
        mb.cyl_between((x0, rr.uniform(-0.02, 0.02), z), (x1, rr.uniform(-0.02, 0.02), z - drop), 0.05, "wood_dock_wet",
                       seg=5)
    else:
        xm = x0 + (x1 - x0) * broken_at
        mb.cyl_between((x0, 0, z), (xm, 0.05, z - 0.15), 0.05, "wood_dock_wet", seg=5)
        mb.cyl_between((x1, 0, z), (xm + 0.1, -0.3, 0.05), 0.05, "wood_dock_wet", seg=5)


def rail_post(mb, x):
    mb.boxmm((x - 0.08, -0.08, -0.3), (x + 0.08, 0.08, 1.35), "wood_dock_wet")
    mb.box((x, 0, 1.38), (0.18, 0.18, 0.06), "wood_dock_wet", m=rot(0, 0, 45))


@piece("EN_Farm_Fence_Rail_4m", FAM, cls="prop", snap=4, pivot="edge", tags=["charge_stop"],
       note="weathered 3-rail fence, 1.2 m; collider tagged charge-stop for heifers")
def _(mb):
    rail_post(mb, -2.0)
    for z in (0.35, 0.75, 1.15):
        split_rail(mb, -2.05, 2.05, z, 0.05, drop=mb.rng.uniform(-0.03, 0.03))


@piece("EN_Farm_Fence_Rail_Broken_4m", FAM, cls="prop", snap=4, pivot="edge", tags=["charge_stop_partial"])
def _(mb):
    rail_post(mb, -2.0)
    split_rail(mb, -2.05, 2.05, 0.35, 0.05)
    split_rail(mb, -2.05, 2.05, 0.75, 0.05, broken_at=0.45)
    mb.cyl_between((-2.0, 0, 1.15), (1.4, -0.4, 0.04), 0.05, "wood_dock_wet", seg=5)


@piece("EN_Farm_Fence_Rail_Post", FAM, cls="prop", snap=2, pivot="bottom_centre")
def _(mb):
    rail_post(mb, 0.0)


@piece("EN_Harbor_Fence_Picket_4m", FAM, cls="prop", snap=4, pivot="edge", note="1.1 m painted picket fence")
def _(mb):
    mb.boxmm((-2.06, -0.06, 0), (-1.94, 0.06, 1.2), "trim_paint")
    mb.cyl((-2.0, 0, 1.2), 0.07, 0.08, "trim_paint", seg=8)
    for z in (0.25, 0.85):
        mb.boxmm((-2.0, 0.02, z), (2.0, 0.07, z + 0.08), "trim_paint")
    n = 26
    r = mb.rng
    for i in range(n):
        x = -1.9 + i * 3.8 / (n - 1)
        h = 1.0 + r.uniform(-0.02, 0.02)
        if r.random() < 0.06:
            continue
        pts = [(x - 0.04, 0.08), (x + 0.04, 0.08), (x + 0.04, h), (x, h + 0.07), (x - 0.04, h)]
        lean = rot(0, r.uniform(-2, 2), 0)
        with mb.at(T(x, 0, 0) @ lean @ T(-x, 0, 0)):
            mb.poly_prism(pts, -0.02, 0.0, "trim_paint")


@piece("EN_Church_Fence_Iron_4m", FAM, cls="prop", snap=4, pivot="edge",
       note="churchyard railing on a granite plinth, 1.6 m with spear tips")
def _(mb):
    mb.boxmm((-2.0, -0.15, 0), (2.0, 0.15, 0.3), "stone_granite")
    mb.boxmm((-2.1, -0.12, 0.3), (-1.9, 0.12, 1.7), "iron_painted_black")
    mb.lathe([(0.12, 0.0), (0.12, 0.05), (0.06, 0.12), (0.0, 0.3)], "iron_painted_black", seg=8, base=(-2.0, 0, 1.7))
    for z in (0.45, 1.45):
        mb.boxmm((-1.9, -0.02, z), (2.0, 0.02, z + 0.04), "iron_painted_black")
    n = 32
    for i in range(n):
        x = -1.85 + i * 3.8 / (n - 1)
        mb.cyl((x, 0, 0.3), 0.013, 1.35, "iron_painted_black", seg=6)
        mb.cyl((x, 0, 1.65), 0.03, 0.09, "iron_painted_black", seg=4, r2=0.0)


@piece("EN_Church_Fence_Iron_Post", FAM, cls="prop", snap=2, pivot="bottom_centre")
def _(mb):
    mb.boxmm((-0.25, -0.2, 0), (0.25, 0.2, 0.3), "stone_granite")
    mb.boxmm((-0.1, -0.12, 0.3), (0.1, 0.12, 1.7), "iron_painted_black")
    mb.lathe([(0.12, 0.0), (0.12, 0.05), (0.06, 0.12), (0.0, 0.3)], "iron_painted_black", seg=8, base=(0, 0, 1.7))


def drystone(mb, x0, x1, h=1.0, seed=0, gap=None):
    r = mb.rng
    course_h = 0.25
    y_half = 0.35
    z = 0.0
    k = 0
    while z < h - 0.05:
        taper = 1.0 - 0.3 * (z / h)
        x = x0 - r.uniform(0, 0.3) * (k % 2)
        while x < x1:
            L = r.uniform(0.35, 0.65)
            xa, xb = max(x, x0), min(x + L, x1)
            if gap and gap[0] < (xa + xb) / 2 < gap[1]:
                x += L
                continue
            if xb - xa > 0.12:
                hh = course_h * r.uniform(0.8, 1.1)
                mb.box(((xa + xb) / 2, r.uniform(-0.03, 0.03), z + hh / 2),
                       ((xb - xa) * 0.97, 2 * y_half * taper * r.uniform(0.9, 1.0), hh),
                       "stone_granite" if r.random() < 0.7 else "rock_wet",
                       m=rot(r.uniform(-4, 4), r.uniform(-4, 4), r.uniform(-4, 4)))
            x += L
        z += course_h
        k += 1
    # cap stones on edge
    x = x0
    while x < x1:
        L = r.uniform(0.14, 0.2)
        if not (gap and gap[0] < x + L / 2 < gap[1]):
            mb.box((min(x + L / 2, x1 - 0.08), 0, z + 0.08), (L * 0.92, 0.42, r.uniform(0.14, 0.2)), "stone_granite",
                   m=rot(0, r.uniform(-8, 8), 0))
        x += L


@piece("EN_Farm_Wall_Drystone_4m", FAM, cls="prop", snap=4, pivot="edge", note="1 m dry-stone field wall")
def _(mb):
    drystone(mb, -2.0, 2.0)


@piece("EN_Farm_Wall_Drystone_Gap_4m", FAM, cls="prop", snap=4, pivot="edge", note="2 m gap with tumbled stones")
def _(mb):
    drystone(mb, -2.0, 2.0, gap=(-1.0, 1.0))
    r = mb.rng
    for i in range(6):
        mb.box((r.uniform(-1.0, 1.0), r.uniform(-0.9, 0.6), 0.1), (r.uniform(0.3, 0.5), 0.3, 0.2), "stone_granite",
               m=rot(r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 180)))


@piece("EN_Farm_Wall_Drystone_Corner", FAM, cls="prop", snap=2, pivot="corner",
       note="2 m + 2 m L from the pivot vertex")
def _(mb):
    drystone(mb, -2.0, 0.35)
    with mb.at(rot(0, 0, 90)):
        drystone(mb, 0.35, 2.0)
