"""fam_museum.py - the Miskatonic Museum, whole and ruined (kit: Museum).

Every ruined piece has the size and pivot of its whole twin, so a zone can swap one for the other in place.
Wall modules follow fam_town: 4 x 4 x 0.3 m, outer face at y = 0 looking Blender -Y. The camera looks from the
south-west and above, so walls are seen from inside the rooms and no ceiling is ever built.
"""
import math

from mathutils import Vector

from common import T, fbm3, rot
from fam_town import solid_with_openings
from kit import piece

FAM = "Museum"
H, TH = 4.0, 0.3


# --------------------------------------------------------------------------- walls
def frame(mb, x, z, w, h, art, tilt=0.0, broken=False):
    """A gilt picture frame on the wall; a broken one hangs from a corner with its canvas torn."""
    with mb.at(T(x, -0.05, z) @ rot(0, tilt, 0)):
        f = 0.09
        for a, b in (((-w / 2 - f, -0.05, h / 2), (w / 2 + f, 0.03, h / 2 + f)), ((-w / 2 - f, -0.05, -h / 2 - f), (w / 2 + f, 0.03, -h / 2)),
                     ((-w / 2 - f, -0.05, -h / 2), (-w / 2, 0.03, h / 2)), ((w / 2, -0.05, -h / 2), (w / 2 + f, 0.03, h / 2))):
            mb.boxmm(a, b, "gilt")
        if not broken:
            mb.boxmm((-w / 2, -0.01, -h / 2), (w / 2, 0.02, h / 2), "canvas_dark")
            mb.boxmm((-w / 2, -0.016, h * 0.05), (w / 2, -0.01, h / 2), art)
        else:
            mb.quad([(-w / 2, 0.0, -h / 2), (w * 0.15, 0.0, -h / 2), (-w * 0.1, -0.02, h * 0.2), (-w / 2, 0.0, h / 2)], "canvas_dark")
            mb.quad([(w / 2, 0.0, h / 2), (w * 0.1, 0.0, h / 2), (w * 0.28, -0.12, -h * 0.15), (w / 2, 0.0, -h * 0.2)], art)


def sconce(mb, x, z, lit):
    mb.boxmm((x - 0.07, -0.05, z - 0.16), (x + 0.07, 0.0, z + 0.16), "brass_tarnished")
    mb.tube([(x, -0.04, z - 0.05), (x, -0.2, z - 0.1), (x, -0.26, z + 0.02)], 0.018, "brass_tarnished")
    if lit:
        mb.lathe([(0.03, 0.0), (0.09, 0.07), (0.075, 0.2), (0.05, 0.26)], "lamp_glow", seg=10, base=(x, -0.26, z + 0.03))
    else:
        mb.lathe([(0.03, 0.0), (0.09, 0.07), (0.085, 0.12)], "glass_grimy", seg=7, base=(x, -0.26, z + 0.03))


def ooze_runs(mb, n, top=3.6):
    """Black tongues running down the wall to the floor."""
    r = mb.rng
    for _ in range(n):
        x, z, w = r.uniform(-1.8, 1.8), r.uniform(top * 0.5, top), r.uniform(0.03, 0.10)
        pts = [(x + math.sin(k * 1.7 + x) * 0.05, -0.02 - (0.05 if k == 7 else 0), z * (1 - k / 7.0) + 0.02) for k in range(8)]
        mb.tube(pts, [w * (0.35 + 0.65 * k / 7) for k in range(7)] + [w * 2.2], "ooze_black", seg=6)
        mb.sphere((x + math.sin(7 * 1.7 + x) * 0.05, -0.1, 0.0), w * 4.5, "ooze_black", seg=10, rings=6, scale=(1, 1, 0.25))


def museum_wall(mb, kind, ruined):
    r = mb.rng
    paint, wood = ("museum_paint_ruined", "mahogany_rotten") if ruined else ("museum_paint", "mahogany")
    trim = "plaster_stained" if ruined else "plaster_white"
    ops = [(-0.75, 0.75, 1.35, 3.45)] if kind == "window" else []
    solid_with_openings(mb, -2, 2, 0.0, H, 0.0, TH, ops, paint)
    # wainscot: rails and raised panels
    gone = set(r.sample(range(5), 2)) if ruined else set()
    mb.boxmm((-2, -0.05, 0.0), (2, 0.0, 0.2), wood)
    for i in range(5):
        x0 = -2 + i * 0.8
        if i in gone:
            if r.random() < 0.7:  # the plank leans off the wall
                mb.box((x0 + 0.4, -0.22, 0.52), (0.5, 0.03, 1.05), wood, m=rot(r.uniform(12, 22), r.uniform(-14, 14), 0))
            continue
        mb.boxmm((x0 + 0.005, -0.03, 0.2), (x0 + 0.795, 0.0, 1.05), wood)
        mb.boxmm((x0 + 0.12, -0.05, 0.32), (x0 + 0.68, -0.03, 0.93), wood)
    if not ruined:
        mb.boxmm((-2, -0.08, 1.05), (2, 0.0, 1.13), wood)
        if kind != "window":
            mb.boxmm((-2, -0.05, 3.2), (2, 0.0, 3.25), "brass_tarnished")
        mb.boxmm((-2, -0.14, 3.82), (2, 0.0, 4.0), trim)
        mb.boxmm((-2, -0.08, 3.7), (2, 0.0, 3.82), trim)
    else:
        a = r.uniform(-0.6, 0.6)
        mb.boxmm((-2, -0.08, 1.05), (a, 0.0, 1.13), wood)
        mb.box((a + 0.9, -0.1, 0.86), (1.3, 0.07, 0.08), wood, m=rot(0, 16, 0))
        b = r.uniform(-0.5, 0.9)
        mb.boxmm((-2, -0.14, 3.82), (b, 0.0, 4.0), trim)
        mb.boxmm((-2, -0.08, 3.7), (b - 0.3, 0.0, 3.82), trim)
        for _ in range(7):  # strips of paint hanging off
            x, z, w, l = r.uniform(-1.8, 1.8), r.uniform(1.6, 3.6), r.uniform(0.08, 0.26), r.uniform(0.3, 0.9)
            secs = []
            for k in range(6):
                q = k / 5
                secs.append([(x - w / 2, -0.01 - 0.28 * q * q, z - l * q), (x + w / 2, -0.01 - 0.34 * q * q, z - l * q * 0.92)])
            mb.loft(secs, "museum_paint")
        ooze_runs(mb, 3 if kind == "plain" else 2)
    if kind == "painting":
        art = "canvas_dark" if ruined else "canvas_sky"
        frame(mb, -0.85, 2.3, 1.1, 0.8, art, tilt=17 if ruined else 0, broken=ruined)
        if ruined:
            frame(mb, 0.95, 0.62, 0.7, 0.95, art, tilt=-8, broken=True)
        else:
            frame(mb, 0.95, 2.3, 0.7, 0.95, "velvet_red")
    elif kind == "sconce":
        for x in (-1.0, 1.0):
            sconce(mb, x, 2.25, not ruined)
        if not ruined:
            mb.boxmm((-0.5, -0.03, 1.75), (0.5, 0.0, 2.75), "plaster_white")
            mb.boxmm((-0.42, -0.04, 1.83), (0.42, -0.03, 2.67), "paper_aged")
    elif kind == "window":
        mb.quad([(-0.75, 0.16, 1.35), (0.75, 0.16, 1.35), (0.75, 0.16, 3.45), (-0.75, 0.16, 3.45)], "ooze_black" if ruined else "canvas_sky")
        for x in (-0.79, 0.79):
            mb.boxmm((x - 0.08, -0.05, 1.3), (x + 0.08, 0.0, 3.55), trim)
        mb.boxmm((-0.95, -0.1, 1.25), (0.95, 0.1, 1.35), trim)
        mb.boxmm((-0.95, -0.08, 3.45), (0.95, 0.0, 3.6), trim)
        for x in (-0.25, 0.25):
            mb.boxmm((x - 0.02, 0.08, 1.35), (x + 0.02, 0.14, 3.45), trim)
        for z in (1.9, 2.4, 2.95):
            mb.boxmm((-0.75, 0.08, z - 0.02), (0.75, 0.14, z + 0.02), trim)
        if ruined:  # boarded from inside, badly
            for z, a in ((1.7, 6), (2.35, -9), (3.0, 4)):
                mb.box((0, -0.09, z), (2.1, 0.04, 0.2), "wood_dock_wet", m=rot(0, a, 0))
        else:       # curtains
            for s in (-1, 1):
                for k in range(4):
                    mb.cyl((s * (0.82 + k * 0.09), -0.11, 0.25), 0.055, 3.3, "velvet_red", seg=7)
            mb.cyl_between((-1.25, -0.12, 3.58), (1.25, -0.12, 3.58), 0.03, "brass_tarnished")


for _kind in ("plain", "painting", "sconce", "window"):
    for _ruined in (False, True):
        def _mk(kind=_kind, ruined=_ruined):
            @piece(f"EN_Museum_Wall_{kind.capitalize()}" + ("_Ruin" if ruined else ""), FAM, cls="module", snap=4, pivot="wall")
            def _(mb):
                museum_wall(mb, kind, ruined)
        _mk()


# --------------------------------------------------------------------------- floors
def floor(mb, mat, ruined, under):
    if not ruined:
        mb.grid(-2, -2, 4, 4, 1, 1, mat)
        return
    r = mb.rng
    mb.grid(-2, -2, 4, 4, 8, 8, mat, hfn=lambda x, y: 0.0 if max(abs(x), abs(y)) > 1.99 else 0.025 * fbm3((x, y, 3.0), 1.1, 3))
    for _ in range(9):  # lifted tiles and blocks
        x, y = r.uniform(-1.6, 1.6), r.uniform(-1.6, 1.6)
        mb.box((x, y, 0.05), (r.uniform(0.18, 0.45), r.uniform(0.12, 0.4), 0.03), under, m=rot(r.uniform(-14, 14), r.uniform(-14, 14), r.uniform(0, 90)))


for _name, _mat, _under in (("Marble", "museum_marble", "museum_marble_ruined"), ("Parquet", "museum_parquet", "mahogany_rotten")):
    for _ruined in (False, True):
        def _mk(name=_name, mat=_mat, under=_under, ruined=_ruined):
            @piece(f"EN_Museum_Floor_{name}" + ("_Ruin" if ruined else "") + "_4x4", FAM, cls="tile", snap=4, pivot="tile")
            def _(mb):
                floor(mb, mat + ("_ruined" if ruined else ""), ruined, under)
        _mk()


# --------------------------------------------------------------------------- display cases
def shards(mb, n, rx, ry, z=0.02):
    r = mb.rng
    for _ in range(n):
        x, y, s = r.uniform(-rx, rx), r.uniform(-ry, ry), r.uniform(0.05, 0.2)
        a = r.uniform(0, 6.28)
        mb.quad([(x, y, z), (x + math.cos(a) * s, y + math.sin(a) * s, z + r.uniform(0, 0.05)),
                 (x + math.cos(a + 1.1) * s * 0.8, y + math.sin(a + 1.1) * s * 0.8, z + r.uniform(0, 0.05)),
                 (x + math.cos(a + 1.9) * s * 0.3, y + math.sin(a + 1.9) * s * 0.3, z)], "glass_grimy")


def urn(mb, x, y, z, k=1.0, mat="brick_red"):
    mb.lathe([(0.07 * k, 0), (0.16 * k, 0.14 * k), (0.17 * k, 0.26 * k), (0.07 * k, 0.4 * k), (0.1 * k, 0.47 * k)], mat, seg=14, base=(x, y, z))


def skull(mb, x, y, z, k=1.0):
    mb.sphere((x, y, z + 0.12 * k), 0.11 * k, "bone", seg=12, rings=8, scale=(0.85, 1.1, 0.95))
    mb.box((x, y - 0.09 * k, z + 0.04 * k), (0.11 * k, 0.09 * k, 0.07 * k), "bone")
    for s in (-1, 1):
        mb.sphere((x + s * 0.04 * k, y - 0.1 * k, z + 0.12 * k), 0.026 * k, "canvas_dark", seg=7, rings=5)


def case(mb, kind, ruined):
    """A glazed case, 3.0 x 1.5 m and 2.1 m high."""
    r = mb.rng
    wood = "mahogany_rotten" if ruined else "mahogany"
    brass = "iron_rusted" if ruined else "brass_tarnished"
    w, d, b, h = 3.0, 1.5, 0.75, 2.1
    mb.boxmm((-w / 2, -d / 2, 0), (w / 2, d / 2, 0.1), wood)
    mb.boxmm((-w / 2 + 0.05, -d / 2 + 0.05, 0.1), (w / 2 - 0.05, d / 2 - 0.05, b - 0.05), wood)
    mb.boxmm((-w / 2, -d / 2, b - 0.05), (w / 2, d / 2, b), wood)
    for i in range(3):
        mb.boxmm((-1.35 + i * 0.93, -d / 2 + 0.02, 0.2), (-0.57 + i * 0.93, -d / 2 + 0.05, b - 0.15), wood)
    mb.boxmm((-w / 2 + 0.1, -d / 2 + 0.1, b), (w / 2 - 0.1, d / 2 - 0.1, b + 0.02), "velvet_red")
    with mb.at(rot(0, 5 if ruined else 0, 0)):
        for x in (-w / 2 + 0.03, 0, w / 2 - 0.03):
            for y in (-d / 2 + 0.03, d / 2 - 0.03):
                if ruined and x == 0:
                    continue
                mb.boxmm((x - 0.025, y - 0.025, b), (x + 0.025, y + 0.025, h), brass)
        for y in (-d / 2 + 0.03, d / 2 - 0.03):
            mb.boxmm((-w / 2, y - 0.03, h - 0.05), (w / 2, y + 0.03, h), brass)
        for x in (-w / 2 + 0.03, w / 2 - 0.03):
            mb.boxmm((x - 0.03, -d / 2, h - 0.05), (x + 0.03, d / 2, h), brass)
    y0, y1, x0, x1 = -d / 2 + 0.03, d / 2 - 0.03, -w / 2 + 0.03, w / 2 - 0.03
    if not ruined:
        for q in ([(x0, y0, b), (x1, y0, b), (x1, y0, h), (x0, y0, h)], [(x0, y1, b), (x1, y1, b), (x1, y1, h), (x0, y1, h)],
                  [(x0, y0, b), (x0, y1, b), (x0, y1, h), (x0, y0, h)], [(x1, y0, b), (x1, y1, b), (x1, y1, h), (x1, y0, h)],
                  [(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)]):
            mb.quad(q, "glass_grimy")
    else:
        mb.quad([(x0, y1, b), (x0 + 1.1, y1, b), (x0 + 0.5, y1, b + 0.9), (x0, y1, h - 0.1)], "glass_grimy")
        mb.quad([(x1, y0, b), (x1, y1, b), (x1, y1, b + 1.0), (x1, y0, b + 0.3)], "glass_grimy")
        shards(mb, 26, 2.0, 1.4)
        shards(mb, 10, 1.2, 0.5, b + 0.03)
        mb.ico((0.5, 0.0, b), 0.55, "ooze_black", subdiv=3, scale=(1.5, 0.9, 0.5), displace=0.35, seed=3, flatten_below=-0.05)
        for k in range(3):
            mb.tube([(0.1 + k * 0.5, -d / 2 + 0.1, b + 0.1), (0.1 + k * 0.5, -d / 2 - 0.04, b - 0.1), (0.12 + k * 0.5, -d / 2 - 0.05, 0.05)], [0.09, 0.06, 0.12], "ooze_black", seg=7)
    z = b + 0.02
    if kind == "urns":
        if not ruined:
            for i, m in enumerate(("brick_red", "burlap", "copper_verdigris", "brick_red", "gilt")):
                urn(mb, -1.15 + i * 0.57, 0.1 if i % 2 else -0.12, z, 1.5 - (i % 3) * 0.25, m)
        else:
            urn(mb, -1.1, 0.1, z, 1.3)
            with mb.at(T(-0.4, -0.2, z + 0.15) @ rot(80, 0, 30)):
                urn(mb, 0, 0, 0, 1.1, "burlap")
            for i in range(6):
                mb.box((r.uniform(-1.8, 1.4), r.uniform(-1.4, -0.9), 0.03), (0.16, 0.11, 0.03), "brick_red", m=rot(r.uniform(-30, 30), 0, r.uniform(0, 90)))
    elif kind == "bones":
        for i in range(2 if ruined else 4):
            skull(mb, -1.1 + i * 0.72, 0.0, z + (0 if ruined else 0.18), 1.5 - i * 0.12)
            if not ruined:
                mb.boxmm((-1.25 + i * 0.72, -0.18, z), (-0.95 + i * 0.72, 0.18, z + 0.18), "mahogany")
        if ruined:
            skull(mb, -1.7, -1.1, 0, 1.4)
            for i in range(5):
                a = r.uniform(0, 3.1)
                x, y = r.uniform(-1.6, 1.6), r.uniform(-1.4, -0.9)
                mb.cyl_between((x, y, 0.05), (x + math.cos(a) * 0.4, y + math.sin(a) * 0.4, 0.06), 0.025, "bone", seg=6)
    elif kind == "mummy":
        with mb.at(T(0, 0, z) @ rot(0, 0, 9 if ruined else 0)):
            pts = [(-1.15, 0.24), (-0.75, 0.42), (0.1, 0.36), (1.1, 0.24)]
            outline = [(x, -y) for x, y in pts] + [(x, y) for x, y in reversed(pts)]
            mb.poly_prism(outline, 0.0, 0.3, "wood_dark" if ruined else "gilt", plane="XY")
            if not ruined:
                mb.poly_prism([(x * 0.92, y * 0.82) for x, y in outline], 0.3, 0.42, "gilt", plane="XY")
                mb.sphere((-0.88, 0, 0.42), 0.2, "gilt", seg=12, rings=8, scale=(1.15, 0.9, 0.8))
                for i in range(6):
                    mb.boxmm((-0.5 + i * 0.25, -0.3 + i * 0.02, 0.42), (-0.42 + i * 0.25, 0.3 - i * 0.02, 0.44), "copper_verdigris" if i % 2 else "velvet_red")
            else:
                mb.poly_prism([(x * 0.85, y * 0.7) for x, y in outline], 0.3, 0.31, "ooze_black", plane="XY")


for _kind in ("urns", "bones", "mummy"):
    for _ruined in (False, True):
        def _mk(kind=_kind, ruined=_ruined):
            @piece(f"PR_Museum_Case_{kind.capitalize()}" + ("_Ruin" if ruined else ""), FAM, cls="large_prop")
            def _(mb):
                case(mb, kind, ruined)
        _mk()


# --------------------------------------------------------------------------- the great stair (2 x 2 cells)
def baluster(mb, x, y, z, h=0.75, mat="plaster_white"):
    mb.lathe([(0.05, 0), (0.05, 0.08), (0.025, 0.14), (0.055, h * 0.5), (0.025, h * 0.85), (0.05, h)], mat, seg=8, base=(x, y, z))


@piece("EN_Museum_GrandStair", FAM, cls="large_prop", snap=4)
def grand_stair(mb):
    n = 14
    for i in range(n):  # rises towards Blender +Y
        y0, z1 = -3.6 + i * 0.42, (i + 1) * 0.2
        mb.boxmm((-2.6, y0, 0), (2.6, y0 + 0.44, z1), "plaster_white")
        mb.boxmm((-1.3, y0 - 0.012, z1 - 0.2), (1.3, y0 + 0.43, z1 + 0.015), "velvet_red")
        mb.cyl_between((-1.3, y0 + 0.02, z1 + 0.02), (1.3, y0 + 0.02, z1 + 0.02), 0.012, "gilt", seg=5)
        for s in (-1, 1):
            baluster(mb, s * 2.45, y0 + 0.2, z1)
    top, back = n * 0.2, -3.6 + n * 0.42
    mb.boxmm((-3.6, back, 0), (3.6, 3.7, top), "plaster_white")
    mb.boxmm((-3.6, back, top), (3.6, 3.7, top + 0.03), "museum_marble")
    for s in (-1, 1):
        mb.cyl_between((s * 2.45, -3.5, 1.0), (s * 2.45, back, top + 0.82), 0.06, "mahogany")
        mb.boxmm((s * 2.45 - 0.22, -3.95, 0), (s * 2.45 + 0.22, -3.5, 1.15), "plaster_white")
        mb.sphere((s * 2.45, -3.72, 1.42), 0.24, "lamp_glow", seg=14, rings=10)
        mb.boxmm((s * 2.45 - 0.27, -4.0, 1.12), (s * 2.45 + 0.27, -3.45, 1.2), "mahogany")


@piece("EN_Museum_GrandStair_Ruin", FAM, cls="large_prop", snap=4)
def grand_stair_ruin(mb):
    r = mb.rng
    for i in range(4):  # the first steps stand
        y0, z1 = -3.6 + i * 0.42, (i + 1) * 0.2
        mb.boxmm((-2.6, y0, 0), (2.6 - i * 0.5, y0 + 0.44, z1), "museum_marble_ruined")
        baluster(mb, -2.45, y0 + 0.2, z1, mat="plaster_stained")
    mb.boxmm((-3.6, 2.6, 0), (-0.6, 3.7, 2.8), "museum_paint_ruined")
    mb.boxmm((1.4, 2.9, 0), (3.6, 3.7, 2.2), "museum_paint_ruined")
    for i in range(46):  # the rest lies in a heap
        a, d = r.uniform(0, 6.28), r.uniform(0, 2.6)
        x, y = math.cos(a) * d * 1.1, 0.6 + math.sin(a) * d
        z = max(0.1, (1.5 - d * 0.5) * r.uniform(0.3, 1))
        mat = r.choice(("museum_marble_ruined", "plaster_stained", "stone_granite", "plaster_white"))
        mb.box((x, y, z), (r.uniform(0.4, 1.5), r.uniform(0.3, 0.6), r.uniform(0.16, 0.3)), mat, m=rot(r.uniform(-35, 35), r.uniform(-35, 35), r.uniform(0, 180)))
    for i in range(7):  # beams
        mb.box((r.uniform(-2, 2), r.uniform(-0.5, 2), r.uniform(1.0, 1.9)), (0.18, r.uniform(2.2, 3.6), 0.2), "mahogany_rotten",
               m=rot(r.uniform(-35, 35), r.uniform(-10, 10), r.uniform(-60, 60)))
    mb.ico((0.6, 0.4, 0.2), 1.9, "ooze_black", subdiv=4, scale=(1.2, 1.0, 0.42), displace=0.4, seed=5, flatten_below=-0.05)
    mb.tube([(1.2, 3.0, 2.3), (1.1, 2.4, 2.0), (0.9, 1.6, 0.8), (0.8, 1.0, 0.3)], [0.12, 0.2, 0.26, 0.5], "ooze_black", seg=9)


def service_stair(mb, ruined):
    """The back stair, 1.9 m wide."""
    r = mb.rng
    wood = "mahogany_rotten" if ruined else "mahogany"
    for i in range(12):
        y0, z1 = -1.9 + i * 0.3, (i + 1) * 0.21
        if ruined and i in (3, 6, 7, 10):
            mb.box((r.uniform(-0.4, 0.4), y0 + 0.1, z1 - 0.12), (0.9, 0.24, 0.04), wood, m=rot(r.uniform(-20, 20), r.uniform(18, 34), 0))
            continue
        mb.box((0, y0 + 0.15, z1 - 0.025), (1.9, 0.34, 0.05), wood, m=rot(0, r.uniform(-5, 5) if ruined else 0, 0))
        mb.boxmm((-0.95, y0 + 0.27, z1 - 0.2), (0.95, y0 + 0.3, z1 - 0.03), wood)
    for s in (-0.97, 0.97):
        mb.cyl_between((s, -1.9, 0.1), (s, 1.7, 2.45), 0.07, wood, seg=6)
        if not ruined or s < 0:
            mb.cyl_between((s, -1.9, 1.05), (s, 1.7, 3.4), 0.04, "iron_rusted" if ruined else "brass_tarnished")
            for i in range(0, 12, 2):
                mb.cyl((s, -1.75 + i * 0.3, (i + 1) * 0.21), 0.02, 0.95, "iron_painted_black", seg=6)
    if ruined:
        mb.ico((0.5, -0.4, 0.2), 0.7, "ooze_black", subdiv=3, scale=(1, 1.4, 0.6), displace=0.35, seed=9, flatten_below=-0.05)


for _ruined in (False, True):
    def _mk(ruined=_ruined):
        @piece("EN_Museum_ServiceStair" + ("_Ruin" if ruined else ""), FAM, cls="large_prop")
        def _(mb):
            service_stair(mb, ruined)
    _mk()


# --------------------------------------------------------------------------- big exhibits
def whale(mb, ruined):
    """A right whale's skeleton, 13 m, on iron stands. The fallen one lies broken-backed on the floor."""
    r = mb.rng
    n = 26

    def spine(k):
        q = k / (n - 1)
        if ruined:
            return Vector((-4.0 + q * 10.0, math.sin(q * 5) * 0.5, 0.3 + 0.75 * abs(math.sin(q * 6)) * (1 - q)))
        return Vector((-4.0 + q * 10.0, math.sin(q * 5) * 0.12, 2.55 + 0.5 * math.sin(q * 3.1) - 0.9 * q * q))
    for k in range(n):
        p = spine(k)
        s = 0.26 * (1 - k / n * 0.75)
        mb.cyl_between(p - Vector((0.13, 0, 0)), p + Vector((0.13, 0, 0)), s, "bone", seg=9)
        mb.box(p + Vector((0, 0, s + 0.12)), (0.08, 0.06, 0.34 * (1 - k / n * 0.6)), "bone")
        mb.box(p, (0.09, s * 4.2, 0.06), "bone")
        if not 1 <= k <= 13:
            continue
        size = math.sin((k + 1) / 15 * math.pi) * 1.25 + 0.25
        for side in (-1, 1):
            if ruined and r.random() < 0.35:
                x, y = p.x + r.uniform(-1, 1), side * r.uniform(1.0, 2.2)
                mb.tube([(x, y, 0.06), (x + 0.4, y + side * 0.3, 0.2), (x + 0.9, y + side * 0.1, 0.06)], 0.045, "bone", seg=6)
                continue
            pts = [p + Vector((0.03 * j, side * size * math.sin(j / 6 * 2.5), -size * 0.65 * (1 - math.cos(j / 6 * 2.2)))) for j in range(7)]
            if ruined:  # the ribs of a carcass lying on its back stand up
                pts = [Vector((v.x, v.y, max(0.05, 2 * p.z - v.z))) for v in pts]
            mb.tube(pts, [0.06, 0.065, 0.06, 0.055, 0.05, 0.04, 0.025], "bone", seg=6)
    h = spine(0) + Vector((-0.3, 0, 0.05))
    with mb.at(T(*h) @ rot(0, -8 if ruined else 10, 14 if ruined else 0)):  # skull and jaws
        mb.ico((-0.5, 0, 0.1), 0.62, "bone", subdiv=3, scale=(1.1, 1.15, 0.75), displace=0.12, seed=2)
        mb.tube([(-0.6, 0, 0.35), (-1.7, 0, 0.55), (-2.8, 0, 0.1), (-3.3, 0, -0.35)], [0.36, 0.24, 0.13, 0.05], "bone", seg=8)
        for side in (-1, 1):
            mb.tube([(-0.5, side * 0.65, -0.3), (-1.6, side * 1.05, -0.62), (-2.7, side * 0.6, -0.72), (-3.35, side * 0.08, -0.62)], [0.13, 0.12, 0.1, 0.06], "bone", seg=7)
    if not ruined:
        for k in (3, 12, 21):
            p = spine(k)
            for s in (-1, 1):
                mb.cyl_between((p.x, s * 0.5, 0), (p.x, 0, p.z - 0.15), 0.035, "iron_painted_black", seg=7)
            mb.boxmm((p.x - 0.4, -0.7, 0), (p.x + 0.4, 0.7, 0.05), "iron_painted_black")
    else:
        mb.ico((1.6, 0.2, 0.1), 1.2, "ooze_black", subdiv=4, scale=(1.7, 1.0, 0.4), displace=0.4, seed=7, flatten_below=-0.05)


for _ruined in (False, True):
    def _mk(ruined=_ruined):
        @piece("PR_Museum_Whale" + ("_Ruin" if ruined else ""), FAM, cls="large_prop")
        def _(mb):
            whale(mb, ruined)
    _mk()


def statue(mb, ruined):
    """A seated granite king on a plinth."""
    st = "stone_granite"
    mb.boxmm((-0.75, -0.95, 0), (0.75, 0.95, 0.55), "museum_marble_ruined" if ruined else "museum_marble")
    mb.boxmm((-0.5, -0.1, 0.55), (0.5, 0.8, 1.35), st)
    mb.boxmm((-0.45, 0.55, 1.35), (0.45, 0.8, 2.35), st)
    for s in (-1, 1):
        mb.box((s * 0.21, -0.35, 1.28), (0.28, 0.95, 0.26), st)
        mb.box((s * 0.21, -0.72, 0.9), (0.25, 0.26, 0.72), st)
        mb.box((s * 0.21, -0.85, 0.6), (0.25, 0.5, 0.12), st)
        if not (ruined and s > 0):
            mb.box((s * 0.5, 0.15, 1.95), (0.19, 0.24, 0.72), st)
            mb.box((s * 0.42, -0.2, 1.48), (0.17, 0.66, 0.16), st)
    mb.poly_prism([(-0.33, 1.35), (0.33, 1.35), (0.55, 2.3), (-0.55, 2.3)], 0.0, 0.42, st, plane="XZ")

    def head():
        mb.ico((0, 0, 0.24), 0.2, st, subdiv=3, scale=(0.95, 1, 1.2))
        mb.poly_prism([(-0.36, -0.12), (0.36, -0.12), (0.24, 0.45), (-0.24, 0.45)], 0.02, 0.24, st, plane="XZ")
        mb.box((0, -0.21, -0.02), (0.08, 0.08, 0.26), st)
    if not ruined:
        with mb.at(T(0, 0.18, 2.35)):
            head()
    else:
        with mb.at(T(1.1, -0.8, 0.2) @ rot(70, 20, 40)):
            head()
        mb.ico((0, 0.2, 2.25), 0.4, "ooze_black", subdiv=3, scale=(1.2, 0.8, 0.5), displace=0.4, seed=4)
        mb.tube([(0.1, -0.05, 2.3), (0.12, -0.1, 1.7), (0.15, -0.5, 1.45), (0.2, -0.9, 1.3), (0.2, -0.95, 0.5)], [0.15, 0.09, 0.08, 0.07, 0.12], "ooze_black", seg=7)


for _ruined in (False, True):
    def _mk(ruined=_ruined):
        @piece("PR_Museum_Statue" + ("_Ruin" if ruined else ""), FAM, cls="large_prop")
        def _(mb):
            statue(mb, ruined)
    _mk()


# --------------------------------------------------------------------------- shelves, clock, small things
def bookcase(mb, ruined):
    """3.4 x 0.9 m, books on both sides."""
    r = mb.rng
    wood = "mahogany_rotten" if ruined else "mahogany"
    books = ("canvas_dark", "leather_worn", "burlap") if ruined else ("velvet_red", "leather_worn", "clapboard_painted_green", "canvas_dark", "burlap")
    for x in (-1.7, 0, 1.7):
        mb.boxmm((x - 0.04, -0.45, 0), (x + 0.04, 0.45, 2.2), wood)
    mb.boxmm((-1.7, -0.02, 0), (1.7, 0.02, 2.2), wood)
    for z in (0.08, 0.6, 1.12, 1.64, 2.18):
        if ruined and z == 1.12:
            mb.box((0.85, -0.1, 0.9), (1.6, 0.8, 0.04), wood, m=rot(0, 15, 0))
            mb.boxmm((-1.7, -0.45, z), (0, 0.45, z + 0.04), wood)
            continue
        mb.boxmm((-1.75, -0.47, z), (1.75, 0.47, z + 0.05), wood)
    for z in (0.13, 0.65, 1.17, 1.69):
        for side in (-1, 1):
            x = -1.62
            while x < 1.6:
                w = r.uniform(0.05, 0.16)
                if abs(x + w / 2) > 0.1 and r.random() > (0.45 if ruined else 0.06):
                    hh = r.uniform(0.28, 0.42)
                    mb.box((x + w / 2, side * 0.24, z + hh / 2), (w * 0.92, 0.28, hh), r.choice(books), m=rot(0, r.uniform(-14, 14) if ruined else 0, 0))
                x += w
    if ruined:
        for i in range(12):
            mb.box((r.uniform(-1.6, 1.6), r.choice((-1, 1)) * r.uniform(0.6, 1.1), 0.04), (0.2, 0.28, 0.06), r.choice(books + ("paper_aged",)), m=rot(0, 0, r.uniform(0, 180)))
        mb.ico((-0.9, 0, 2.2), 0.6, "ooze_black", subdiv=3, scale=(1.3, 0.8, 0.3), displace=0.4, seed=6)
        mb.tube([(-0.9, -0.4, 2.2), (-0.92, -0.52, 1.8), (-0.9, -0.5, 0.9), (-0.9, -0.6, 0.05)], [0.16, 0.1, 0.07, 0.16], "ooze_black", seg=7)


for _ruined in (False, True):
    def _mk(ruined=_ruined):
        @piece("PR_Museum_Bookcase" + ("_Ruin" if ruined else ""), FAM, cls="large_prop")
        def _(mb):
            bookcase(mb, ruined)
    _mk()


@piece("PR_Museum_Clock", FAM)
def clock(mb):
    mb.boxmm((-0.36, -0.24, 0), (0.36, 0.24, 0.6), "mahogany")
    mb.boxmm((-0.27, -0.19, 0.6), (0.27, 0.19, 1.9), "mahogany")
    mb.boxmm((-0.36, -0.24, 1.9), (0.36, 0.24, 2.55), "mahogany")
    mb.poly_prism([(-0.36, 2.55), (0.36, 2.55), (0, 2.85)], -0.2, 0.2, "mahogany", plane="XZ")
    mb.cyl((0, -0.24, 2.22), 0.25, 0.03, "paper_aged", seg=24, m=rot(90, 0, 0))
    mb.box((0, -0.28, 2.3), (0.02, 0.01, 0.16), "iron_painted_black")
    mb.box((0.05, -0.28, 2.22), (0.12, 0.01, 0.02), "iron_painted_black")
    mb.cyl((0, -0.2, 1.0), 0.1, 0.02, "gilt", seg=16, m=rot(90, 0, 0))
    mb.box((0, -0.2, 1.4), (0.015, 0.01, 0.8), "gilt")


@piece("PR_Museum_Rope", FAM)
def rope_barrier(mb):
    for x in (-1, 1):
        mb.lathe([(0.17, 0), (0.17, 0.03), (0.03, 0.06), (0.025, 0.9), (0.06, 0.95), (0.03, 1.02)], "gilt", seg=12, base=(x, 0, 0))
    mb.tube([(-1, 0, 0.9), (-0.5, 0, 0.66), (0, 0, 0.58), (0.5, 0, 0.66), (1, 0, 0.9)], 0.035, "velvet_red", seg=7)


@piece("PR_Museum_Bench", FAM)
def bench(mb):
    mb.boxmm((-1, -0.28, 0.4), (1, 0.28, 0.52), "velvet_red")
    mb.boxmm((-1, -0.28, 0.32), (1, 0.28, 0.4), "mahogany")
    for x in (-0.85, 0.85):
        for y in (-0.2, 0.2):
            mb.lathe([(0.03, 0), (0.05, 0.12), (0.03, 0.32)], "mahogany", seg=8, base=(x, y, 0))


@piece("PR_Museum_Globe", FAM)
def globe(mb):
    mb.lathe([(0.3, 0), (0.28, 0.05), (0.05, 0.12), (0.04, 0.6)], "mahogany", seg=14)
    mb.sphere((0, 0, 1.05), 0.42, "copper_verdigris", seg=20, rings=14)
    pts = [(math.cos(a * 0.35 - 1.6) * 0.47, 0, 1.05 + math.sin(a * 0.35 - 1.6) * 0.47) for a in range(10)]
    mb.tube(pts, 0.02, "gilt", seg=6)


@piece("PR_Museum_Rubble", FAM, cls="large_prop")
def rubble(mb):
    """What has come down with the ceiling: fills a cell."""
    r = mb.rng
    for i in range(34):
        a, d = r.uniform(0, 6.28), r.uniform(0, 1.9)
        z = max(0.08, (1.3 - d * 0.6) * r.uniform(0.2, 1))
        mb.box((math.cos(a) * d, math.sin(a) * d, z), (r.uniform(0.3, 1.0), r.uniform(0.25, 0.7), r.uniform(0.08, 0.3)),
               r.choice(("plaster_stained", "museum_paint_ruined", "brick_red", "mahogany_rotten")), m=rot(r.uniform(-40, 40), r.uniform(-40, 40), r.uniform(0, 180)))
    for i in range(4):
        mb.box((r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(0.8, 1.5)), (0.16, r.uniform(2.4, 3.4), 0.18), "mahogany_rotten",
               m=rot(r.uniform(-30, 30), 0, r.uniform(0, 180)))
    mb.ico((0.2, 0.1, 0.1), 1.0, "ooze_black", subdiv=3, scale=(1.4, 1.1, 0.5), displace=0.4, seed=8, flatten_below=-0.05)


@piece("PR_Museum_Debris", FAM)
def debris(mb):
    """Fallen plaster and curls of paint; nobody trips over it."""
    r = mb.rng
    for i in range(16):
        mb.box((r.gauss(0, 0.7), r.gauss(0, 0.7), 0.03), (r.uniform(0.08, 0.35), r.uniform(0.06, 0.25), r.uniform(0.02, 0.06)),
               r.choice(("plaster_stained", "museum_paint_ruined", "mahogany_rotten")), m=rot(r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(0, 180)))
    for i in range(6):
        with mb.at(T(r.gauss(0, 0.8), r.gauss(0, 0.8), 0.02) @ rot(0, 0, r.uniform(0, 360))):
            mb.loft([[(math.cos(k * 0.6) * 0.12, y, 0.02 + math.sin(k * 0.6) * 0.1) for y in (-0.15, 0.15)] for k in range(6)], "museum_paint")


@piece("PR_Museum_Chandelier_Ruin", FAM, cls="large_prop")
def chandelier_down(mb):
    with mb.at(T(0, 0, 0.45) @ rot(24, 10, 0)):
        for rad, z in ((1.15, 0.0), (0.6, 0.45)):
            pts = [(math.cos(a / 16 * 6.2832) * rad, math.sin(a / 16 * 6.2832) * rad, z) for a in range(17)]
            mb.tube(pts, 0.045, "gilt", seg=6)
            for a in range(0, 16, 2):
                p = pts[a]
                mb.tube([(0, 0, z + 0.3), (p[0] * 0.5, p[1] * 0.5, z + 0.05), p], 0.025, "gilt", seg=5)
                mb.lathe([(0.03, 0), (0.08, 0.06), (0.07, 0.16)], "glass_grimy", seg=7, base=p)
        mb.cyl((0, 0, -0.1), 0.09, 1.3, "gilt", seg=10)
    mb.tube([(0.2, 0.1, 1.2), (0.7, 0.5, 0.5), (1.3, 0.4, 0.05), (1.9, 0.9, 0.05)], 0.03, "iron_rusted", seg=5)
    shards(mb, 30, 1.8, 1.8)


# --------------------------------------------------------------------------- the ooze and the artifact
@piece("PR_Museum_Ooze", FAM, cls="large_prop", note="1 m radius; scale to the pool. Only a skin on the floor: feet go through it.")
def ooze(mb):
    r = mb.rng
    n = 40
    lobes = [(r.uniform(0.04, 0.10), k, r.uniform(0, 6.28)) for k in (2, 3, 5, 7)]

    def rim(a):
        return 0.86 + sum(m * math.sin(k * a + p) for m, k, p in lobes)
    secs = []
    for q, z in ((0.05, 0.055), (0.3, 0.055), (0.6, 0.05), (0.85, 0.035), (0.96, 0.018), (1.0, 0.0)):
        ring = []
        for i in range(n):
            a = i / n * 2 * math.pi
            ring.append((math.cos(a) * rim(a) * q, math.sin(a) * rim(a) * q, z + 0.012 * math.sin(i * 1.3 + q * 9) * (1 - q)))
        secs.append(ring)
    mb.loft(list(reversed(secs)), "ooze_black", close_sections=True)
    mb.quad(secs[0], "ooze_black")
    for _ in range(9):
        a, d = r.uniform(0, 6.28), r.uniform(0, 0.75)
        mb.sphere((math.cos(a) * d, math.sin(a) * d, 0.04), r.uniform(0.03, 0.1), "ooze_black", seg=10, rings=6, scale=(1, 1, 0.55))
    edge = [(math.cos(i / n * 6.28318) * rim(i / n * 6.28318) * 0.93, math.sin(i / n * 6.28318) * rim(i / n * 6.28318) * 0.93, 0.03) for i in range(n)]
    for i in range(0, n, 5):  # the edge burns: this one hurts
        mb.tube([edge[(i + k) % n] for k in range(5)], [0.006, 0.016, 0.02, 0.014, 0.005], "hue_emissive", seg=5)
    for _ in range(7):
        a, d = r.uniform(0, 6.28), r.uniform(0.1, 0.7)
        mb.sphere((math.cos(a) * d, math.sin(a) * d, 0.055), r.uniform(0.02, 0.045), "hue_emissive", seg=8, rings=5, scale=(1, 1, 0.5))
    for _ in range(5):  # fingers reaching out
        a = r.uniform(0, 6.28)
        d = rim(a)
        pts = [(math.cos(a + k * 0.05) * (d * 0.85 + k * 0.09), math.sin(a + k * 0.05) * (d * 0.85 + k * 0.09), 0.01) for k in range(4)]
        mb.tube(pts, [0.07, 0.05, 0.035, 0.012], "ooze_black", seg=6)


@piece("PR_Museum_Growth", FAM, cls="large_prop", note="Ooze that has climbed up and set.")
def growth(mb):
    r = mb.rng
    mb.ico((0, 0, 0.1), 0.6, "ooze_black", subdiv=3, scale=(1.2, 1.2, 0.45), displace=0.4, seed=11, flatten_below=-0.05)
    for i in range(7):
        a, l = i / 7 * 6.28 + r.uniform(-0.3, 0.3), r.uniform(0.7, 1.9)
        x, y = math.cos(a) * 0.35, math.sin(a) * 0.35
        pts = [(x * (1 + k * 0.35) + math.sin(k * 1.4 + i) * 0.08, y * (1 + k * 0.35) + math.cos(k * 1.7 + i) * 0.08, l * k / 5) for k in range(6)]
        mb.tube(pts, [0.15, 0.11, 0.08, 0.06, 0.045, 0.07], "ooze_black", seg=7)
        mb.sphere(pts[-1], 0.09, "ooze_black", seg=9, rings=6)


@piece("PR_Museum_Artifact", FAM, cls="large_prop", note="The stone from the sea, on its table under broken glass.")
def artifact(mb):
    mb.boxmm((-0.8, -0.6, 0), (0.8, 0.6, 0.08), "mahogany")
    mb.boxmm((-0.65, -0.45, 0.08), (0.65, 0.45, 0.85), "mahogany")
    mb.boxmm((-0.75, -0.55, 0.85), (0.75, 0.55, 0.92), "brass_tarnished")
    with mb.at(T(0, 0, 1.42) @ rot(14, 9, 0)):
        mb.ico((0, 0, 0), 0.36, "rock_wet", subdiv=3, scale=(0.85, 0.75, 1.35), displace=0.35, dscale=0.8, seed=21)
        for i in range(9):  # veins that are lit from inside
            pts = []
            for k in range(6):
                q = -1.0 + k * 0.4
                rad = 0.335 * math.sqrt(max(0.05, 1 - q * q * 0.75))
                b = i * 0.698 + math.sin(q * 3 + i) * 0.45
                pts.append((math.cos(b) * rad * 0.92, math.sin(b) * rad * 0.82, q * 0.44))
            mb.tube(pts, [0.012, 0.03, 0.022, 0.034, 0.02, 0.01], "hue_emissive", seg=5)
    for a, b, top in ((-0.68, -0.48, 1.2), (0.68, -0.48, 2.0), (0.68, 0.48, 1.2), (-0.68, 0.48, 2.0)):
        mb.boxmm((a - 0.02, b - 0.02, 0.92), (a + 0.02, b + 0.02, top), "brass_tarnished")
    mb.quad([(-0.68, 0.48, 0.92), (0.2, 0.48, 0.92), (-0.1, 0.48, 1.5), (-0.68, 0.48, 1.9)], "glass_grimy")
    shards(mb, 16, 1.1, 0.9)


# --------------------------------------------------------------------------- what fills the rooms
def pair(name, build, **kw):
    """Registers a piece whole and ruined."""
    for ruined in (False, True):
        def _mk(ruined=ruined):
            @piece(name + ("_Ruin" if ruined else ""), FAM, **kw)
            def _(mb):
                build(mb, ruined)
        _mk()


def vitrine(mb, ruined):
    """A low table case, 2.4 x 1.0 x 1.05 m: it stands between the camera and the room and must not hide anybody."""
    r = mb.rng
    wood = "mahogany_rotten" if ruined else "mahogany"
    tilt = rot(0, 7, 0) if ruined else rot(0, 0, 0)
    for x in (-1.1, 1.1):
        for y in (-0.4, 0.4):
            if ruined and x > 0 and y > 0:
                continue
            mb.lathe([(0.03, 0), (0.05, 0.1), (0.035, 0.3), (0.055, 0.74)], wood, seg=8, base=(x, y, 0))
    with mb.at(tilt):
        mb.boxmm((-1.2, -0.5, 0.72), (1.2, 0.5, 0.86), wood)
        mb.boxmm((-1.12, -0.42, 0.86), (1.12, 0.42, 0.875), "velvet_red")
        things = ("gilt", "copper_verdigris", "bone", "brick_red", "stone_granite")
        for i in range(12):
            if ruined and r.random() < 0.6:
                continue
            x, y = -0.95 + (i % 6) * 0.38, -0.2 + (i // 6) * 0.4
            m = things[(i * 3 + i // 6) % 5]
            k = i % 3
            if k == 0:
                mb.cyl((x, y, 0.875), 0.09, 0.03, m, seg=14)
            elif k == 1:
                mb.sphere((x, y, 0.93), 0.07, m, seg=10, rings=7, scale=(1.2, 0.8, 0.8))
            else:
                mb.box((x, y, 0.9), (0.2, 0.07, 0.04), m, m=rot(0, 0, 25))
        if not ruined:
            for a, b in (((-1.2, -0.5), (1.2, -0.5)), ((1.2, -0.5), (1.2, 0.5)), ((1.2, 0.5), (-1.2, 0.5)), ((-1.2, 0.5), (-1.2, -0.5))):
                mb.cyl_between((a[0], a[1], 1.05), (b[0], b[1], 1.05), 0.018, "brass_tarnished", seg=6)
                mb.cyl_between((a[0], a[1], 0.86), (a[0], a[1], 1.05), 0.018, "brass_tarnished", seg=6)
            mb.quad([(-1.2, -0.5, 1.05), (1.2, -0.5, 1.05), (1.2, 0.5, 1.05), (-1.2, 0.5, 1.05)], "glass_grimy")
        else:
            mb.ico((0.4, 0, 0.86), 0.36, "ooze_black", subdiv=3, scale=(1.5, 1, 0.4), displace=0.4, seed=12)
            mb.tube([(0.5, -0.4, 0.9), (0.52, -0.54, 0.7), (0.5, -0.55, 0.05)], [0.08, 0.05, 0.13], "ooze_black", seg=7)
    if ruined:
        shards(mb, 18, 1.4, 1.1)


pair("PR_Museum_Vitrine", vitrine, cls="large_prop")


def plant(mb, ruined):
    """A palm in a brass tub."""
    r = mb.rng
    mb.lathe([(0.26, 0), (0.34, 0.12), (0.36, 0.42), (0.4, 0.46), (0.4, 0.5), (0.3, 0.5), (0.28, 0.44)], "iron_rusted" if ruined else "brass_tarnished", seg=16)
    mb.cyl((0, 0, 0.38), 0.3, 0.05, "wood_dark", seg=14)
    leaf = "burlap" if ruined else "clapboard_painted_green"
    for i in range(6 if ruined else 13):
        a, l = i * 2.4 + r.uniform(-0.2, 0.2), r.uniform(0.8, 1.15)
        up, out = (0.35, 0.75) if ruined else (r.uniform(0.75, 1.15), r.uniform(0.35, 0.8))
        spine = []
        for k in range(7):
            q = k / 6
            z = 0.45 + up * l * (math.sin(q * 2.2) if not ruined else math.sin(q * 2.9))
            spine.append(Vector((math.cos(a) * out * q * l, math.sin(a) * out * q * l, max(0.06, z))))
        side = Vector((-math.sin(a), math.cos(a), 0))
        secs = [[p - side * w, p + Vector((0, 0, 0.02 + w * 0.25)), p + side * w] for p, w in zip(spine, (0.012, 0.03, 0.075, 0.1, 0.09, 0.05, 0.005))]
        mb.loft(secs, leaf)
        mb.loft([list(reversed(x)) for x in secs], leaf)


pair("PR_Museum_Plant", plant)


def bust(mb, ruined):
    """A benefactor in marble on a column, 2 m."""
    stone, col = ("plaster_stained", "museum_marble_ruined") if ruined else ("plaster_white", "stone_granite")
    mb.boxmm((-0.3, -0.3, 0), (0.3, 0.3, 0.12), col)
    mb.lathe([(0.25, 0.12), (0.2, 0.2), (0.18, 0.95), (0.24, 1.05)], col, seg=16)
    mb.boxmm((-0.27, -0.27, 1.05), (0.27, 0.27, 1.13), col)
    mb.boxmm((-0.16, -0.022 - 0.27, 1.06), (0.16, -0.27, 1.12), "gilt")

    def head():
        mb.lathe([(0.1, 0), (0.12, 0.06), (0.07, 0.12)], stone, seg=12)
        mb.poly_prism([(-0.24, 0.12), (0.24, 0.12), (0.27, 0.3), (0.1, 0.42), (-0.1, 0.42), (-0.27, 0.3)], -0.11, 0.11, stone, plane="XZ")
        mb.cyl((0, 0, 0.38), 0.075, 0.14, stone, seg=10)
        mb.sphere((0, -0.015, 0.62), 0.135, stone, seg=14, rings=10, scale=(0.86, 1.05, 1.2))
        mb.box((0, -0.16, 0.6), (0.035, 0.06, 0.07), stone)
        mb.sphere((0, -0.09, 0.51), 0.075, stone, seg=10, rings=7, scale=(1, 0.8, 1.1))  # beard
    if not ruined:
        with mb.at(T(0, 0, 1.13)):
            head()
    else:
        with mb.at(T(0.55, -0.45, 0.14) @ rot(80, 15, 30)):
            head()
        mb.ico((0, 0, 1.15), 0.24, "ooze_black", subdiv=3, scale=(1.2, 1.2, 0.5), displace=0.4, seed=14)
        for x, y in ((0.2, -0.1), (-0.12, -0.22), (0.05, 0.24)):
            mb.tube([(x, y, 1.16), (x * 1.5, y * 1.5, 1.0), (x * 1.3, y * 1.3, 0.5), (x * 1.6, y * 1.6, 0.03)], [0.07, 0.05, 0.035, 0.09], "ooze_black", seg=6)


pair("PR_Museum_Bust", bust)


def armour(mb, ruined):
    """A suit of plate on a stand, 2 m, leaning on its halberd."""
    st = "iron_rusted" if ruined else "brass_tarnished"
    dark = "iron_painted_black"
    mb.boxmm((-0.42, -0.36, 0), (0.42, 0.36, 0.14), "mahogany_rotten" if ruined else "mahogany")
    m = T(0.1, 0.1, 0) @ rot(0, 9, 0) if ruined else T(0, 0, 0)
    with mb.at(m):
        for s in (-1, 1):
            mb.box((s * 0.13, -0.05, 0.18), (0.12, 0.3, 0.09), st)
            mb.lathe([(0.055, 0.2), (0.075, 0.45), (0.055, 0.6), (0.09, 0.66), (0.06, 0.72), (0.095, 0.95), (0.1, 1.05)], st, seg=10, base=(s * 0.13, 0, 0))
            if ruined and s > 0:
                continue
            mb.sphere((s * 0.29, 0, 1.55), 0.12, st, seg=12, rings=8, scale=(1, 1, 0.85))
            mb.tube([(s * 0.32, 0, 1.5), (s * 0.38, -0.04, 1.25), (s * 0.36, -0.2, 1.05)], [0.07, 0.065, 0.055], st, seg=8)
            mb.sphere((s * 0.36, -0.23, 1.02), 0.065, dark, seg=8, rings=6)
        mb.lathe([(0.2, 0.92), (0.22, 1.02), (0.17, 1.15), (0.24, 1.38), (0.2, 1.58), (0.08, 1.64)], st, seg=16)
        mb.cyl((0, 0, 1.1), 0.18, 0.05, "leather_worn", seg=14)
        if not ruined:
            mb.sphere((0, 0, 1.79), 0.145, st, seg=14, rings=10, scale=(0.9, 1.05, 1.15))
            mb.box((0, -0.14, 1.8), (0.2, 0.05, 0.022), dark)
            mb.tube([(0, 0.02, 1.95), (0, 0.12, 2.05), (0, 0.26, 1.95)], [0.03, 0.05, 0.02], "velvet_red", seg=7)
        else:
            mb.ico((0, 0, 1.66), 0.2, "ooze_black", subdiv=3, scale=(1.2, 1, 0.7), displace=0.4, seed=15)
            mb.tube([(0.1, -0.1, 1.6), (0.16, -0.24, 1.3), (0.14, -0.22, 0.9), (0.2, -0.3, 0.2)], [0.09, 0.06, 0.05, 0.08], "ooze_black", seg=7)
    if ruined:
        mb.sphere((-0.6, -0.6, 0.14), 0.145, st, seg=12, rings=8, scale=(1.1, 0.9, 1))
        mb.cyl_between((0.5, -0.9, 0.05), (1.2, 0.9, 0.05), 0.022, "mahogany_rotten", seg=6)
    else:
        mb.cyl_between((-0.38, -0.24, 0.14), (-0.38, -0.24, 2.3), 0.022, "mahogany", seg=7)
        mb.poly_prism([(-0.4, 1.95), (-0.68, 1.85), (-0.72, 2.12), (-0.4, 2.06)], -0.25, -0.23, "iron_painted_black", plane="XZ")
        mb.lathe([(0.03, 2.28), (0.035, 2.34), (0.002, 2.62)], "iron_painted_black", seg=6, base=(-0.38, -0.24, 0))


pair("PR_Museum_Armour", armour)


def beast(mb, ruined):
    """The skeleton of something that walked on two legs, 4.4 m from snout to tail, on a plinth."""
    r = mb.rng
    mb.boxmm((-1.9, -0.75, 0), (1.9, 0.75, 0.28), "museum_marble_ruined" if ruined else "mahogany")
    if not ruined:
        mb.boxmm((-1.8, -0.65, 0.28), (1.8, 0.65, 0.3), "burlap")
    n = 24

    def spine(k):
        q = k / (n - 1)
        x = -1.75 + q * 4.1
        z = 1.75 + 0.55 * max(0.0, 1 - q * 4.5) - 0.35 * max(0.0, q - 0.5) + 0.06 * math.sin(q * 9)
        if ruined and q > 0.42:
            z = max(0.34, z - (q - 0.42) * 3.4)
        return Vector((x, 0, z))
    for k in range(n):
        p, s = spine(k), 0.075 * (1 - abs(k - 9) / 24)
        mb.sphere(p, s, "bone", seg=8, rings=6, scale=(1.3, 1, 1))
        mb.box(p + Vector((0, 0, s + 0.05)), (0.05, 0.025, 0.13 * (1 - k / n * 0.7)), "bone")
        if 4 <= k <= 11:
            size = 0.2 + 0.3 * math.sin((k - 3) / 9 * math.pi)
            for side in (-1, 1):
                if ruined and r.random() < 0.35:
                    continue
                mb.tube([p + Vector((0.02 * j, side * size * 0.75 * math.sin(j / 5 * 2.6), -size * 0.75 * (1 - math.cos(j / 5 * 2.3)))) for j in range(6)],
                        [0.026, 0.028, 0.026, 0.022, 0.018, 0.012], "bone", seg=6)
    hip = spine(12)
    for side in (-1, 1):
        if ruined and side > 0:
            mb.cyl_between((0.6, 1.0, 0.06), (1.4, 1.25, 0.07), 0.05, "bone", seg=7)
            continue
        y, dx = side * 0.24, side * 0.22
        mb.tube([hip + Vector((0, y * 0.5, 0)), (hip.x - 0.35 + dx, y, 1.15), (hip.x + 0.2 + dx, y, 0.62), (hip.x - 0.05 + dx, y, 0.34)], [0.08, 0.07, 0.05, 0.04], "bone", seg=8)
        for t in (-0.12, 0.0, 0.12):
            mb.tube([(hip.x - 0.05 + dx, y, 0.35), (hip.x - 0.25 + dx, y + t * 0.8, 0.35), (hip.x - 0.4 + dx, y + t * 1.3, 0.31)], [0.035, 0.028, 0.008], "bone", seg=6)
        c = spine(5)
        mb.tube([c + Vector((0, side * 0.2, -0.1)), c + Vector((-0.1, side * 0.26, -0.4)), c + Vector((-0.32, side * 0.2, -0.45))], [0.035, 0.028, 0.01], "bone", seg=6)
    h = spine(0)
    with mb.at(T(-1.6, -1.05, 0.14) @ rot(0, 0, 40) if ruined else T(h.x - 0.08, 0, h.z + 0.04) @ rot(0, -8, 0)):
        mb.sphere((0, 0, 0.05), 0.17, "bone", seg=12, rings=8, scale=(1.2, 0.8, 0.9))
        mb.poly_prism([(-0.72, -0.02), (-0.7, 0.09), (-0.3, 0.2), (0.05, 0.2), (0.05, -0.02)], -0.09, 0.09, "bone", plane="XZ")
        mb.poly_prism([(-0.68, -0.17), (-0.68, -0.11), (0.05, -0.04), (0.05, -0.14)], -0.07, 0.07, "bone", plane="XZ")
        for s in (-1, 1):
            mb.sphere((-0.1, s * 0.1, 0.12), 0.055, "canvas_dark", seg=8, rings=6)
            for i in range(7):
                mb.lathe([(0.012, 0.0), (0.0015, -0.06)], "plaster_white", seg=5, base=(-0.66 + i * 0.09, s * 0.075, -0.02))
    if not ruined:
        for k in (5, 13):
            mb.cyl_between((spine(k).x, 0, 0.28), spine(k), 0.022, "iron_painted_black", seg=6)
    else:
        mb.ico((0.7, 0, 0.3), 0.6, "ooze_black", subdiv=4, scale=(1.7, 1.1, 0.45), displace=0.4, seed=17)
        for i in range(9):
            a, x, y = r.uniform(0, 6.28), r.uniform(-1.6, 2.2), r.choice((-1, 1)) * r.uniform(0.95, 1.5)
            mb.cyl_between((x, y, 0.04), (x + math.cos(a) * 0.35, y + math.sin(a) * 0.35, 0.05), 0.02, "bone", seg=6)


pair("PR_Museum_Beast", beast, cls="large_prop")


def desk(mb, ruined):
    """A research desk, 2.2 x 1.0 m: lamp, microscope, papers, a retort on its stand."""
    r = mb.rng
    wood = "mahogany_rotten" if ruined else "mahogany"
    brass = "iron_rusted" if ruined else "brass_tarnished"
    for s in (-1, 1):
        mb.boxmm((s * 0.75 - 0.3, -0.42, 0), (s * 0.75 + 0.3, 0.42, 0.74), wood)
        for z in (0.12, 0.34, 0.56):
            off = 0.22 if ruined and s > 0 and z == 0.34 else 0
            mb.boxmm((s * 0.75 - 0.26, -0.45 - off, z), (s * 0.75 + 0.26, -0.42, z + 0.17), wood)
            mb.sphere((s * 0.75, -0.47 - off, z + 0.09), 0.02, brass, seg=7, rings=5)
    mb.boxmm((-1.12, -0.5, 0.74), (1.12, 0.5, 0.8), wood)
    mb.boxmm((-0.6, -0.36, 0.8), (0.35, 0.3, 0.806), "clapboard_painted_green")
    for i in range(9):
        on = not ruined or i < 3
        x, y, z = (r.uniform(-0.6, 0.6), r.uniform(-0.3, 0.3), 0.812 + i * 0.002) if on else (r.uniform(-1.5, 1.5), r.uniform(-1.3, -0.6), 0.012)
        mb.box((x, y, z), (0.21, 0.29, 0.003), "paper_aged", m=rot(0, 0, r.uniform(-50, 50)))
    for i in range(4):
        mb.box((-0.88, 0.22, 0.825 + i * 0.05), (0.3, 0.22, 0.045), ("velvet_red", "leather_worn", "canvas_dark", "burlap")[i], m=rot(0, 0, i * 11 - 14))
    with mb.at(T(0.85, 0.25, 0.8) @ rot(0, 70 if ruined else 0, 0)):  # lamp
        mb.lathe([(0.1, 0), (0.09, 0.03), (0.02, 0.05), (0.018, 0.36)], brass, seg=12)
        mb.lathe([(0.16, 0.34), (0.13, 0.42), (0.05, 0.47)], "glass_grimy" if ruined else "lamp_glow", seg=14)
    if not ruined:
        with mb.at(T(-0.2, 0.2, 0.8)):  # microscope
            mb.boxmm((-0.07, -0.09, 0), (0.07, 0.09, 0.025), "iron_painted_black")
            mb.tube([(0, 0.06, 0.02), (0, 0.1, 0.16), (0, 0.04, 0.27)], 0.017, "brass_tarnished", seg=7)
            mb.cyl_between((0, -0.03, 0.1), (0, 0.07, 0.36), 0.026, "brass_tarnished", seg=10)
    with mb.at(T(0.5, 0.28, 0.8)):  # retort stand
        mb.boxmm((-0.09, -0.06, 0), (0.09, 0.06, 0.015), "iron_painted_black")
        mb.cyl((0.06, 0, 0), 0.008, 0.42, "iron_painted_black", seg=6)
        if not ruined:
            mb.sphere((-0.03, 0, 0.2), 0.075, "copper_verdigris", seg=12, rings=8)
            mb.tube([(-0.03, 0, 0.26), (-0.05, 0, 0.36), (-0.2, 0, 0.28)], [0.025, 0.018, 0.01], "copper_verdigris", seg=7)
    if ruined:
        shards(mb, 12, 1.2, 1.0)
        mb.ico((-0.1, 0, 0.8), 0.4, "ooze_black", subdiv=3, scale=(1.6, 0.9, 0.35), displace=0.4, seed=19)
        for x in (-0.4, 0.1):
            mb.tube([(x, -0.35, 0.84), (x + 0.02, -0.55, 0.7), (x, -0.56, 0.04)], [0.09, 0.05, 0.14], "ooze_black", seg=7)


pair("PR_Museum_Desk", desk, cls="large_prop")


def telescope(mb, ruined):
    """A brass telescope on a tripod."""
    brass, wood = ("iron_rusted", "mahogany_rotten") if ruined else ("brass_tarnished", "mahogany")
    with mb.at(T(0, 0, 0.12) @ rot(78, 0, 20) if ruined else T(0, 0, 0)):
        for i in range(3):
            a = i * 2.094 + 0.5
            mb.cyl_between((math.cos(a) * 0.48, math.sin(a) * 0.48, 0), (math.cos(a) * 0.05, math.sin(a) * 0.05, 1.15), 0.024, wood, seg=6)
        mb.sphere((0, 0, 1.18), 0.07, brass, seg=10, rings=7)
        d = Vector((0.0, -0.8, 0.45))
        c = Vector((0, 0, 1.26))
        for a, b, rad in ((-0.62, -0.1, 0.045), (-0.1, 0.5, 0.06), (0.5, 0.95, 0.078)):
            mb.cyl_between(c + d * a, c + d * b, rad, brass, seg=14)


pair("PR_Museum_Telescope", telescope)


def blackboard(mb, ruined):
    """A board on wheels, 2.2 m wide, full of somebody's sums."""
    r = mb.rng
    wood = "mahogany_rotten" if ruined else "mahogany"
    with mb.at(rot(0, 11, 0) if ruined else rot(0, 0, 0)):
        for s in (-1, 1):
            mb.boxmm((s * 1.1 - 0.04, -0.04, 0.1), (s * 1.1 + 0.04, 0.04, 2.0), wood)
            mb.boxmm((s * 1.1 - 0.04, -0.35, 0.06), (s * 1.1 + 0.04, 0.35, 0.12), wood)
        mb.boxmm((-1.06, -0.03, 0.75), (1.06, 0.03, 1.95), "canvas_dark")
        mb.boxmm((-1.06, -0.1, 0.7), (1.06, 0.03, 0.75), wood)
        for i in range(8):  # chalk: rows of figures, and one drawing of the stone
            z = 1.82 - i * 0.12
            x = -0.98
            while x < (0.95 if i > 4 else 0.1):
                w = r.uniform(0.03, 0.14)
                if r.random() > 0.2:
                    mb.boxmm((x, -0.034, z), (x + w, -0.03, z + 0.022), "paper_aged")
                x += w + 0.03
        pts = [(0.55 + math.cos(a / 14 * 6.2832) * 0.22, -0.034, 1.58 + math.sin(a / 14 * 6.2832) * 0.3) for a in range(15)]
        mb.tube(pts, 0.008, "paper_aged", seg=4)
        for k in range(4):
            mb.tube([(0.42 + k * 0.08, -0.034, 1.36), (0.46 + k * 0.06, -0.034, 1.58), (0.4 + k * 0.1, -0.034, 1.8)], 0.006, "paper_aged", seg=4)
    if ruined:
        ooze_runs(mb, 4, 2.0)


pair("PR_Museum_Blackboard", blackboard, cls="large_prop")


@piece("PR_Museum_Rope_Ruin", FAM)
def rope_ruin(mb):
    with mb.at(T(-1, 0, 0) @ rot(6, 0, 0)):
        mb.lathe([(0.17, 0), (0.17, 0.03), (0.03, 0.06), (0.025, 0.9), (0.06, 0.95), (0.03, 1.02)], "iron_rusted", seg=12)
    with mb.at(T(0.7, 0.1, 0.12) @ rot(84, 0, 35)):
        mb.lathe([(0.17, 0), (0.17, 0.03), (0.03, 0.06), (0.025, 0.9), (0.06, 0.95), (0.03, 1.02)], "iron_rusted", seg=12)
    mb.tube([(-1, -0.05, 0.9), (-0.8, 0, 0.4), (-0.5, 0.06, 0.04), (0.0, -0.08, 0.03), (0.4, 0.1, 0.03), (0.9, 0.0, 0.04)], 0.035, "leather_worn", seg=7)


@piece("PR_Museum_Artifact_Quiet", FAM, cls="large_prop", note="The stone after it was touched: whole glass, a light no bigger than a candle's.")
def artifact_quiet(mb):
    mb.boxmm((-0.8, -0.6, 0), (0.8, 0.6, 0.08), "mahogany")
    mb.boxmm((-0.65, -0.45, 0.08), (0.65, 0.45, 0.85), "mahogany")
    mb.boxmm((-0.75, -0.55, 0.85), (0.75, 0.55, 0.92), "gilt")
    mb.boxmm((-0.3, -0.565, 0.55), (0.3, -0.45, 0.72), "gilt")
    with mb.at(T(0, 0, 1.42) @ rot(14, 9, 0)):
        mb.ico((0, 0, 0), 0.36, "rock_wet", subdiv=3, scale=(0.85, 0.75, 1.35), displace=0.35, dscale=0.8, seed=21)
        for i in range(4):
            pts = []
            for k in range(6):
                q = -1.0 + k * 0.4
                rad = 0.335 * math.sqrt(max(0.05, 1 - q * q * 0.75))
                b = i * 1.571 + math.sin(q * 3 + i) * 0.45
                pts.append((math.cos(b) * rad * 0.9, math.sin(b) * rad * 0.8, q * 0.44))
            mb.tube(pts, [0.006, 0.014, 0.01, 0.015, 0.01, 0.005], "hue_emissive", seg=5)
    for a in (-0.68, 0.68):
        for b in (-0.48, 0.48):
            mb.boxmm((a - 0.02, b - 0.02, 0.92), (a + 0.02, b + 0.02, 2.0), "gilt")
    for b in (-0.48, 0.48):
        mb.boxmm((-0.7, b - 0.02, 1.98), (0.7, b + 0.02, 2.02), "gilt")
    for a in (-0.68, 0.68):
        mb.boxmm((a - 0.02, -0.5, 1.98), (a + 0.02, 0.5, 2.02), "gilt")
    for b in (-0.48, 0.48):
        mb.quad([(-0.68, b, 0.92), (0.68, b, 0.92), (0.68, b, 1.98), (-0.68, b, 1.98)], "glass_grimy")
    for a in (-0.68, 0.68):
        mb.quad([(a, -0.48, 0.92), (a, 0.48, 0.92), (a, 0.48, 1.98), (a, -0.48, 1.98)], "glass_grimy")


def ooze_curtain(mb, seed):
    """Ooze that comes over the top of a 4 m wall, down its face and out over the floor. Same pivot as a wall."""
    r = mb.rng
    w = 1.5
    mb.ico((0, 0.0, 3.95), 0.5, "ooze_black", subdiv=4, scale=(3.0, 0.6, 0.45), displace=0.45, seed=seed)
    n = 11
    for i in range(n):
        x = -w + 2 * w * i / (n - 1) + r.uniform(-0.08, 0.08)
        low = 0.0 if r.random() < 0.6 else r.uniform(0.8, 2.6)
        t = r.uniform(0.08, 0.2)
        pts = [(x + math.sin(k * 1.1 + i) * 0.07, -0.06 - 0.05 * math.sin(k * 0.9 + i), 3.95 + (low - 3.95) * k / 8) for k in range(9)]
        mb.tube(pts, [t * 1.5, t * 1.25, t, t * 0.85, t * 0.8, t * 0.75, t * 0.75, t * 0.9, t * (1.6 if low == 0 else 1.15)], "ooze_black", seg=8)
        if low == 0:
            mb.sphere((pts[-1][0], -0.2, 0.0), t * 3.2, "ooze_black", seg=12, rings=6, scale=(1.1, 1.3, 0.22))
        else:
            mb.sphere(pts[-1], t * 1.3, "ooze_black", seg=9, rings=7, scale=(1, 1, 1.4))
    mb.ico((0, -0.5, 0.0), 0.8, "ooze_black", subdiv=4, scale=(1.9, 1.0, 0.13), displace=0.4, seed=seed + 1, flatten_below=-0.03)


@piece("PR_Museum_OozeCurtain_A", FAM, cls="large_prop", pivot="wall")
def ooze_curtain_a(mb):
    ooze_curtain(mb, 31)


@piece("PR_Museum_OozeCurtain_B", FAM, cls="large_prop", pivot="wall")
def ooze_curtain_b(mb):
    ooze_curtain(mb, 47)


@piece("PR_Museum_OozeFlow", FAM, cls="large_prop", note="A stain on the floor, dull and without a rim: it does no harm.")
def ooze_flow(mb):
    r = mb.rng
    for cx, cy, size in ((0, 0, 1.0), (0.95, 0.35, 0.45), (-0.7, 0.75, 0.36), (0.35, -1.0, 0.3), (-1.05, -0.35, 0.22)):
        n = 28
        lobes = [(r.uniform(0.05, 0.13), k, r.uniform(0, 6.28)) for k in (2, 3, 5)]
        secs = []
        for q, z in ((0.05, 0.022), (0.6, 0.02), (0.9, 0.012), (1.0, 0.0)):
            secs.append([(cx + math.cos(a) * size * q * (0.85 + sum(m * math.sin(k * a + f) for m, k, f in lobes)),
                          cy + math.sin(a) * size * q * (0.85 + sum(m * math.sin(k * a + f) for m, k, f in lobes)), z) for a in (j / n * 6.28318 for j in range(n))])
        mb.loft(list(reversed(secs)), "ooze_black", close_sections=True)
        mb.quad(secs[0], "ooze_black")
    for _ in range(8):  # spatter
        a, d = r.uniform(0, 6.28), r.uniform(1.0, 1.7)
        mb.sphere((math.cos(a) * d, math.sin(a) * d, 0), r.uniform(0.03, 0.08), "ooze_black", seg=8, rings=5, scale=(1, 1, 0.3))


def label_stand(mb, x, y, ruined, turn=0.0):
    """The sloping brass label in front of an exhibit, 0.75 m high."""
    brass = "iron_rusted" if ruined else "brass_tarnished"
    with mb.at(T(x, y, 0) @ rot(0, 9 if ruined else 0, turn)):
        mb.lathe([(0.13, 0), (0.12, 0.03), (0.03, 0.05), (0.022, 0.66)], "iron_painted_black", seg=10)
        with mb.at(T(0, 0, 0.7) @ rot(38, 0, 0)):
            mb.box((0, 0, 0), (0.46, 0.3, 0.025), brass)
            mb.box((0, 0, 0.014), (0.4, 0.24, 0.006), "paper_aged")
            for i in range(4):
                mb.box((-0.02 * (i % 2), 0.075 - i * 0.05, 0.018), (0.32 - 0.05 * (i % 3), 0.014, 0.003), "iron_painted_black")


def dais(mb, ruined):
    """A low round stand that can be walked up onto (0.16 m), with its label. The skeleton on it is the creature itself."""
    r = mb.rng
    mb.lathe([(1.62, 0), (1.62, 0.1), (1.56, 0.16), (0.0, 0.16)], "museum_marble_ruined" if ruined else "mahogany", seg=28)
    if not ruined:
        mb.lathe([(1.4, 0.16), (1.4, 0.168), (0.0, 0.168)], "burlap", seg=28)
        mb.lathe([(1.635, 0.03), (1.645, 0.05), (1.635, 0.07)], "gilt", seg=28)
    else:
        for _ in range(7):
            a, d = r.uniform(0, 6.28), r.uniform(1.65, 2.1)
            mb.box((math.cos(a) * d, math.sin(a) * d, 0.03), (r.uniform(0.08, 0.2), r.uniform(0.06, 0.14), 0.05), "museum_marble_ruined", m=rot(0, 0, r.uniform(0, 180)))
    label_stand(mb, 0.95, -1.75, ruined, 12)


pair("PR_Museum_Dais", dais)


def great_dais(mb, ruined):
    """The stand of the centrepiece, 8.4 x 3.6 m, long side along X. Its iron props stay when the skeleton does not."""
    r = mb.rng
    top = "museum_marble_ruined" if ruined else "mahogany"
    mb.boxmm((-4.2, -1.8, 0), (4.2, 1.8, 0.1), top)
    mb.boxmm((-4.05, -1.65, 0.1), (4.05, 1.65, 0.18), top)
    if not ruined:
        mb.boxmm((-3.9, -1.5, 0.18), (3.9, 1.5, 0.186), "burlap")
        for y in (-1.81, 1.81):
            mb.boxmm((-4.2, min(y, y * 0.995), 0.03), (4.2, max(y, y * 0.995), 0.07), "gilt")
    for x, h in ((-1.3, 1.16), (0.5, 1.2)):
        mb.lathe([(0.16, 0.18), (0.14, 0.22), (0.035, 0.25), (0.03, h)], "iron_painted_black" if not ruined else "iron_rusted", seg=10, base=(x, 0, 0))
    for x in (-1.1, 1.1):
        label_stand(mb, x, -2.15, ruined, 0)
    if ruined:
        for _ in range(16):
            x, y = r.uniform(-4.4, 4.4), r.choice((-1, 1)) * r.uniform(1.9, 2.4)
            mb.box((x, y, 0.04), (r.uniform(0.08, 0.25), r.uniform(0.06, 0.18), 0.07), "museum_marble_ruined", m=rot(0, 0, r.uniform(0, 180)))


pair("PR_Museum_GreatDais", great_dais, cls="large_prop")


@piece("PR_Museum_BoneDust", FAM, note="Lies under some exhibits. Whoever looks closely knows which.")
def bone_dust(mb):
    r = mb.rng
    for _ in range(5):
        a, d = r.uniform(0, 6.28), r.uniform(0.0, 0.55)
        mb.sphere((math.cos(a) * d, math.sin(a) * d, 0), r.uniform(0.12, 0.28), "bone", seg=10, rings=5, scale=(1, 1, 0.1))
    for _ in range(26):
        a, d = r.uniform(0, 6.28), r.uniform(0.1, 0.95)
        mb.box((math.cos(a) * d, math.sin(a) * d, 0.012), (r.uniform(0.015, 0.06), r.uniform(0.01, 0.03), 0.018), "bone", m=rot(0, 0, r.uniform(0, 180)))


@piece("EN_Museum_Gate", FAM, cls="large_prop", note="A folding iron gate, 8 m wide and 2.7 m high; it stands in a passage while the great skeleton lives.")
def gate(mb):
    iron = "iron_painted_black"
    for z in (0.12, 1.35, 2.62):
        mb.boxmm((-4.0, -0.04, z - 0.04), (4.0, 0.04, z + 0.04), iron)
    n = 32
    for i in range(n + 1):
        x = -4.0 + 8.0 * i / n
        mb.cyl_between((x, 0, 0), (x, 0, 2.72 if i % 2 else 2.84), 0.022, iron, seg=6)
        if i % 2 == 0:
            mb.lathe([(0.035, 2.84), (0.045, 2.88), (0.002, 3.04)], iron, seg=6, base=(x, 0, 0))
    for i in range(0, n, 2):
        x = -4.0 + 8.0 * i / n
        for z0, z1 in ((0.12, 1.35), (1.35, 2.62)):
            mb.cyl_between((x, 0.03, z0), (x + 0.5, 0.03, z1), 0.012, iron, seg=5)
            mb.cyl_between((x + 0.5, -0.03, z0), (x, -0.03, z1), 0.012, iron, seg=5)
    for x in (-4.0, 0.0, 4.0):
        mb.boxmm((x - 0.07, -0.07, 0), (x + 0.07, 0.07, 2.95), iron)
