"""fam_furniture.py - what stood in the areas as plain boxes: tables, benches, shelves, counters, beds, hearths, bins, low walls and the few things there is only one of."""
import math
from mathutils import Vector
from common import fbm3, rot, T
from joinery import board, hewn, rope, skin
from kit import piece
import made
import made2
from made2 import tread, turned, rail, plank
FAM = "Props"; TAU = 2 * math.pi; D = "wood_dock_wet"; K = "wood_dark"; IR = "iron_painted_black"


# ------------------------------------------------------------------ what lies about
def cloth(mb, x0, x1, y0, y1, h, mid, nx=20, ny=12):
    """A cloth lying over h(x, y); its hem is not quite straight."""
    mb.loft([[(x := x0 + (x1 - x0) * i / nx + .006 * math.sin(j * 1.1), y := y0 + (y1 - y0) * j / ny + .006 * math.sin(i * .8), h(x, y)) for i in range(nx + 1)] for j in range(ny + 1)], mid)


def mug(mb, x, y, z, a=0., mid="iron_steel", s=1.):
    mb.lathe([(.036 * s, 0), (.038 * s, .004), (.038 * s, .088 * s), (.041 * s, .092 * s), (.035 * s, .092 * s), (.034 * s, .020), (0, .018)], mid, seg=12, base=(x, y, z)); c, q = math.cos(a), math.sin(a); mb.tube([(x + c * r * s, y + q * r * s, z + h * s) for r, h in ((.036, .075), (.062, .072), (.066, .045), (.054, .022), (.036, .020))], .005 * s, mid, seg=5)


def plate(mb, x, y, z, r=.11, mid="paper_aged"): mb.lathe([(r * .55, 0), (r * .62, .004), (r, .016), (r, .020), (r * .66, .010), (0, .008)], mid, seg=18, base=(x, y, z))


def bottle(mb, x, y, z, h=.27, mid="glass_grimy", r=.036):
    mb.lathe([(r * .9, 0), (r, .008), (r, h * .55), (r * .8, h * .66), (r * .38, h * .76), (r * .36, h * .95), (r * .46, h * .955), (r * .46, h), (0, h)], mid, seg=11, base=(x, y, z))
    if mid == "glass_grimy": mb.lathe([(r * .86, .010), (r * .86, h * .40), (0, h * .40)], "leather_worn", seg=9, base=(x, y, z)); mb.lathe([(r * .30, h * .97), (r * .30, h * 1.05), (0, h * 1.05)], "cork", seg=7, base=(x, y, z))


def jug(mb, x, y, z, s=1., a=0., mid="paper_aged"):
    mb.lathe([(q * s, h * s) for q, h in ((.055, 0), (.060, .006), (.085, .06), (.090, .11), (.068, .17), (.045, .205), (.048, .235), (.054, .245), (.042, .240), (.038, .20), (0, .19))], mid, seg=14, base=(x, y, z)); c, q = math.cos(a), math.sin(a); mb.tube([(x + c * r * s, y + q * r * s, z + h * s) for r, h in ((.044, .225), (.085, .235), (.115, .19), (.110, .14), (.084, .115))], .009 * s, mid, seg=6)


def tin(mb, x, y, z, r=.05, h=.12, mid="copper_verdigris"): mb.lathe([(r, 0), (r * 1.04, .004), (r, .009), (r, h - .009), (r * 1.04, h - .004), (r, h), (0, h - .003)], mid, seg=13, base=(x, y, z)); mb.lathe([(r * 1.012, h * .22), (r * 1.012, h * .80)], "paper_aged", seg=13, base=(x, y, z), close_top=False, close_bottom=False)


def jar(mb, x, y, z, r=.055, h=.2, fill="burlap"): mb.lathe([(r * .9, 0), (r, .012), (r, h * .74), (r * .72, h * .84), (r * .72, h * .90)], "glass_grimy", seg=12, base=(x, y, z)); mb.lathe([(r * .88, .006), (r * .88, h * .56), (0, h * .60)], fill, seg=10, base=(x, y, z)); mb.lathe([(r * .80, h * .88), (r * .82, h), (0, h * 1.02)], K, seg=10, base=(x, y, z))


def sack(mb, x, y, z, s=1.):
    r = mb.rng; g = 12; p = r.random() * 6; rows = []
    for t, q in ((0, .80), (.10, 1.0), (.35, 1.06), (.60, .92), (.76, .52), (.82, .30), (.90, .36), (1.0, .50)): rows.append([(x + math.cos(TAU * i / g) * .15 * s * q * (1 + .07 * math.sin(3 * TAU * i / g + p + t * 4)), y + math.sin(TAU * i / g) * .12 * s * q * (1 + .08 * math.sin(4 * TAU * i / g + p)), z + t * .36 * s + .012 * math.sin(i * 2 + p) * t) for i in range(g)])
    mb.loft(rows, "burlap", close_sections=True, cap=True); rope(mb, [(x + math.cos(TAU * i / 10) * .050 * s, y + math.sin(TAU * i / 10) * .042 * s, z + .296 * s) for i in range(11)], .007 * s, seg=4, caps=False)


def box(mb, x, y, z, w, d, h, a=0., mid=K):
    with mb.at(T(x, y, z) @ rot(0, 0, a)): mb.boxmm((-w / 2, -d / 2, 0), (w / 2, d / 2, h * .78), mid); mb.boxmm((-w / 2 - .005, -d / 2 - .005, h * .80), (w / 2 + .005, d / 2 + .005, h), mid)


def folded(mb, x, y, z, w, d, n, mids):
    r = mb.rng
    for i in range(n): h = r.uniform(.030, .042); mb.loft([[(x - w / 2, y + b, z + c) for b, c in q] for q in [[(-d / 2, .004), (-d / 2 - .010, h / 2), (-d / 2, h - .002), (d / 2, h - .002), (d / 2, .004)]]] + [[(x + w / 2 + r.uniform(-.02, .02), y + b, z + c) for b, c in [(-d / 2, .004), (-d / 2 - .010, h / 2), (-d / 2, h - .002), (d / 2, h - .002), (d / 2, .004)]]], mids[i % len(mids)], close_sections=True, cap=True); z += h


# ------------------------------------------------------------------ tables and seats
for _v in "AB":
    def _mk(v=_v):
        @piece(f"PR_Table_{v}", FAM, snap=2, tags=["cover"], note="trestle table 1.7 x 0.9 x 0.78 m, laid; the middle is free for a lantern")
        def _(mb):
            r = mb.rng; w = .9 / 5
            for i in range(5): j = r.uniform(-.012, .012); board(mb, (-.85 + j, -.45 + w * (i + .5), .762), (.85 + j, -.45 + w * (i + .5), .762), w - .004, .036)
            for x in (-.60, .60):
                board(mb, (x, -.40, .722), (x, .40, .722), .07, .045, (1, 0, 0)); board(mb, (x, -.36, .035), (x, .36, .035), .09, .07, (1, 0, 0))
                for s in (-1, 1): board(mb, (x, s * .30, .05), (x, s * .20, .70), .10, .045, (1, 0, 0))
                board(mb, (x, -.25, .34), (x, .25, .34), .08, .03, (1, 0, 0))
            board(mb, (-.68, 0, .34), (.68, 0, .34), .10, .035, (0, 1, 0)); [mb.boxmm((min(s * .635, s * .665), -.018, .26), (max(s * .635, s * .665), .018, .42), K) for s in (-1, 1)]
            z = .781
            if v == "A":
                plate(mb, -.48, -.22, z); mb.loft([[(-.53 + math.cos(TAU * i / 9) * q, -.23 + math.sin(TAU * i / 9) * q * .7, z + .012 + h) for i in range(9)] for q, h in ((.045, 0), (.055, .015), (.045, .035), (.015, .044))], "leather_worn", close_sections=True, cap=True); mug(mb, -.28, -.30, z, 2.4); plate(mb, .50, .20, z); mug(mb, .33, .31, z, .5); bottle(mb, .58, -.08, z); mb.tube([(.36, .12, z + .006), (.38, .22, z + .006), (.40, .30, z + .004)], [.008, .003, .003], "iron_steel", seg=5)
                cloth(mb, -.80, -.60, -.02, .30, lambda x, y: z + .008 + .010 * abs(math.sin(x * 40 + y * 9)) + .008 * abs(math.sin(y * 33)), "burlap", 8, 9)
            else:
                for i in range(3): mb.box((-.42 + i * .02, -.16 + i * .015, z + .004 + i * .006), (.30, .22, .005), "paper_aged", m=rot(0, 0, 12 - i * 9))
                bottle(mb, -.62, .24, z, .25, "leather_worn", .040); mug(mb, .42, -.24, z, 1.2, "copper_verdigris"); mug(mb, .60, .02, z, 3.6)
                for i in range(7): mb.box((.40 + r.uniform(-.16, .16), .22 + r.uniform(-.09, .09), z + .002 + i * .0012), (.058, .085, .0011), "paper_aged", m=rot(0, 0, r.uniform(0, 180)))
                jug(mb, -.18, .30, z, .9, 2.)
    _mk()


@piece("PR_Bench", FAM, snap=2, note="plank bench 1.5 x 0.35 x 0.45 m")
def _(mb):
    board(mb, (-.75, -.086, .430), (.75, -.086, .430), .168, .036); board(mb, (-.75, .086, .430), (.75, .086, .430), .168, .036)
    for x in (-.56, .56): board(mb, (x * 1.06, 0, 0), (x, 0, .412), .29, .034, (1, 0, 0)); board(mb, (x * .94, -.15, .39), (x * .94, .15, .39), .045, .03, (0, 0, 1))
    board(mb, (-.57, 0, .20), (.57, 0, .20), .075, .028, (0, 1, 0))


# ------------------------------------------------------------------ shop and store
def bay(mb, v):
    """An open bay of shelving, 1.25 x 0.45 x 1.7 m, looking towards -y, its shelves full."""
    r = mb.rng; W, dp, H = .625, .225, 1.70
    for s in (-1, 1): board(mb, (s * (W - .014), -.11, 0), (s * (W - .014), -.11, H - .03), .215, .027, (1, 0, 0)); board(mb, (s * (W - .014), .11, 0), (s * (W - .014), .11, H - .03), .215, .027, (1, 0, 0))
    for i in range(6): board(mb, (-W + .103 + .208 * i, dp - .012, .02), (-W + .103 + .208 * i, dp - .012, H - .03), .204, .014, (0, -1, 0), mid=K, worn=0)
    lv = (.07, .47, .87, 1.27); [board(mb, (-W + .028, y, z), (W - .028, y, z), .205, .024) for z in lv for y in (-.105, .102)]
    for y in (-.115, .115): board(mb, (-W - .02, y, H - .014), (W + .02, y, H - .014), .235, .028)
    board(mb, (-W + .028, -dp + .012, .028), (W - .028, -dp + .012, .028), .056, .02, (0, -1, 0))
    z = [q + .013 for q in lv]; mids = ("copper_verdigris", "iron_painted_black", "brass_tarnished", "clapboard_painted_green", "velvet_red")
    def row(z, kind, x0=-.53, x1=.53):
        x = x0
        while x < x1:
            q = r.random(); y = r.uniform(-.06, .02)
            if kind == "jars": w = r.uniform(.045, .062); jar(mb, x + w, y, z, w, r.uniform(.17, .29), r.choice(("burlap", "leather_worn", "salt_crust", "coal"))); x += 2 * w + r.uniform(.012, .05)
            elif kind == "tins":
                m = r.choice(mids); w = r.uniform(.045, .058); n = r.choice((1, 2, 2)); h = .115
                for k in range(n): tin(mb, x + w + r.uniform(-.004, .004), y, z + k * h, w, h, m)
                x += 2 * w + r.uniform(.006, .04)
            elif kind == "bottles": w = r.uniform(.030, .042); bottle(mb, x + w, y, z, r.uniform(.21, .30), r.choice(("glass_grimy", "leather_worn", "glass_grimy")), w); x += 2 * w + r.uniform(.006, .03)
            elif kind == "sacks": sack(mb, x + .15, 0, z, r.uniform(.84, .98)); x += .30
            elif kind == "boxes": w = r.uniform(.18, .30); h = r.uniform(.10, .17); box(mb, x + w / 2, 0, z, w, .27, h, r.uniform(-4, 4), r.choice((K, "paper_aged", "mahogany_rotten"))); (r.random() < .6) and box(mb, x + w / 2, .01, z + h, w * .8, .22, h * .7, r.uniform(-9, 9), r.choice(("paper_aged", K))); x += w + r.uniform(.015, .05)
            elif kind == "crocks": s = r.uniform(.85, 1.15); jug(mb, x + .09 * s, 0, z, s, r.uniform(0, 6), r.choice(("paper_aged", "burlap", "stone_carved"))); x += .20 * s + r.uniform(.01, .05)
            elif kind == "cloth": folded(mb, x + .14, 0, z, .26, .28, r.randrange(3, 7), r.sample(("burlap", "wool_coat", "velvet_red", "linen_cotton", "clapboard_painted_green"), 3)); x += .30
            elif kind == "rope":
                for k in range(3): rope(mb, [(x + .13 + math.cos(TAU * i / 14) * (.10 - k * .006), math.sin(TAU * i / 14) * (.10 - k * .006), z + .016 + k * .028) for i in range(15)], .014, seg=5, caps=False)
                x += .30
    for q, k in zip(z, {"A": ("sacks", "boxes", "tins", "jars"), "B": ("crocks", "rope", "cloth", "bottles"), "C": ("boxes", "crocks", "jars", "tins")}[v]): row(q, k, x1=.285 if k in ("sacks", "cloth", "rope", "boxes") else .41 if k == "crocks" else .47)


for _v in "ABC":
    def _mk(v=_v):
        @piece(f"PR_Shelf_{v}", FAM, snap=2, note="bay of shelving 1.25 x 0.45 x 1.7 m, full; bays stand side by side; front looks Unity +Z")
        def _(mb): bay(mb, v)
    _mk()

for _n in (3, 4, 5):
    def _mk(n=_n):
        @piece(f"PR_Counter_{n}m", FAM, snap=2, tags=["cover"], note=f"boarded counter {n} x 0.7 m, worn top 0.85 m deep, 1.02 m high")
        def _(mb):
            h = n / 2; k = round(n / .165); w = (n - .06) / k; mb.boxmm((-h + .04, -.31, .02), (h - .04, .31, .94), K)
            for s in (-1, 1):
                for i in range(k): board(mb, (-h + .03 + w * (i + .5), s * .325, .10), (-h + .03 + w * (i + .5), s * .325, .93), w - .003, .022, (0, s, 0), worn=.08)
                board(mb, (-h, s * .338, .055), (h, s * .338, .055), .11, .030, (0, s, 0)); board(mb, (-h, s * .338, .905), (h, s * .338, .905), .07, .030, (0, s, 0))
                for i in range(4): board(mb, (s * (h - .025), -.245 + .163 * i, .02), (s * (h - .025), -.245 + .163 * i, .93), .16, .022, (s, 0, 0), worn=.08)
            for y, w2 in ((-.285, .28), (0, .282), (.285, .28)): board(mb, (-h - .075, y, 1.0), (h + .075, y, 1.0), w2, .048, mid=D, worn=.18)
            mb.tube([(-h + .1, -.40, .20), (h - .1, -.40, .20)], .017, "brass_tarnished", seg=7); [mb.tube([(x, -.34, .20), (x, -.40, .20)], .010, "brass_tarnished", seg=6) for x in [-h + .3 + (n - .6) * i / 3 for i in range(4)]]
    _mk()


def desk(mb, n, W):
    made.case_base(mb, n, .74, .96, W, False); tread(mb, -n / 2 - .06, n / 2 + .06, -.41, .41, 1.03, .045, W, nose=.02); mb.boxmm((-n / 2 + .08, -.30, 1.030), (n / 2 - .08, .30, 1.034), "leather_worn")


for _n, _r in ((3, 0), (4, 0), (5, 0), (4, 1)):
    def _mk(n=_n, ru=_r):
        @piece(f"PR_Museum_Counter_{n}m" + ("_Ruin" if ru else ""), FAM, snap=2, tags=["cover"], note="panelled mahogany counter, leather let into the top")
        def _(mb):
            desk(mb, n, "mahogany_rotten" if ru else "mahogany"); h = n / 2; z = 1.034; r = mb.rng
            for i in range(5): mb.box((-h * .45 + r.uniform(-.2, .2), r.uniform(-.12, .12), z + .003 + i * .004), (.21, .30, .004), "paper_aged", m=rot(0, 0, r.uniform(-60, 60) if ru else r.uniform(-8, 8)))
            mb.boxmm((h * .30, -.12, z), (h * .30 + .30, .10, z + .055), "leather_worn")
            if not ru: mb.lathe([(.055, 0), (.055, .010), (.045, .016), (.040, .040), (.022, .056), (.007, .060), (.007, .074), (0, .076)], "brass_tarnished", seg=14, base=(h * .1, -.18, z)); mb.lathe([(.075, 0), (.080, .010), (.030, .022), (.012, .05), (.012, .30), (.018, .31)], "brass_tarnished", seg=14, base=(h * .72, .10, z)); mb.lathe([(.035, .30), (.150, .30), (.135, .37), (.060, .42), (.030, .425)], "clapboard_painted_green", seg=16, base=(h * .72, .10, z))
    _mk()


@piece("PR_Dresser", FAM, cls="large_prop", snap=2, note="kitchen dresser 3.0 x 0.6 x 1.9 m, plates and jugs; front looks Unity +Z")
def _(mb):
    r = mb.rng; W = K; mb.boxmm((-1.46, -.27, .07), (1.46, .28, .86), W); mb.boxmm((-1.44, -.22, 0), (1.44, .26, .08), W); tread(mb, -1.50, 1.50, -.285, .30, .905, .045, D, nose=.015)
    for i in range(4):
        x = -1.095 + .73 * i; mb.boxmm((x - .335, -.288, .66), (x + .335, -.268, .83), W); made.fielded(mb, x - .30, x + .30, .12, .62, -.283, W); mb.sphere((x, -.300, .745), .020, "brass_tarnished", seg=9, rings=6); mb.sphere((x + (.26 if i % 2 == 0 else -.26), -.300, .38), .016, "brass_tarnished", seg=9, rings=6)
    for s in (-1, 1): board(mb, (s * 1.455, .13, .90), (s * 1.455, .13, 1.86), .29, .032, (1, 0, 0))
    board(mb, (0, .13, .90), (0, .13, 1.86), .27, .026, (1, 0, 0))
    for i in range(18): board(mb, (-1.36 + .16 * i, .268, .90), (-1.36 + .16 * i, .268, 1.86), .157, .014, (0, -1, 0), mid=K, worn=0)
    for z in (1.22, 1.54): board(mb, (-1.45, .13, z), (1.45, .13, z), .27, .024); board(mb, (-1.45, .16, z + .035), (1.45, .16, z + .035), .016, .012)
    made.moulding(mb, 1.45, .14, [(-.03, 1.82), (.01, 1.82), (.02, 1.85), (.045, 1.875), (.05, 1.90), (-.03, 1.90)], W, c=(0, .15)); mb.boxmm((-1.44, .02, 1.86), (1.44, .28, 1.895), W)
    for z, R in ((1.234, .125), (1.554, .115)):
        x = -1.28
        while x < 1.35:
            if abs(x) > .12 and r.random() < .86:
                with mb.at(T(x, .205, z + R + .004) @ rot(74, 0, r.uniform(-3, 3))): plate(mb, 0, 0, 0, R, r.choice(("paper_aged", "paper_aged", "pewter")))
            x += 2 * R + .025
    for x, s in ((-1.18, 1.1), (-.92, .85), (.35, 1.2), (1.18, .95)): jug(mb, x, .10, .906, s, r.uniform(0, 6), r.choice(("paper_aged", "burlap", "stone_carved")))
    for x in (-.55, -.40, .72, .86): mug(mb, x, .02, .906, r.uniform(0, 6))
    for x in [-1.3 + .2 * i for i in range(14)]:
        if abs(x) > .1: mug(mb, x, .06, 1.108, 4.7, r.choice(("paper_aged", "copper_verdigris", "iron_steel")), .85); mb.tube([(x, .055, 1.21), (x, .02, 1.195), (x, .015, 1.175), (x, .035, 1.165)], .004, "brass_tarnished", seg=4)


# ------------------------------------------------------------------ bedroom
@piece("PR_Cradle", FAM, snap=2, note="boarded cradle on rockers, 1.0 x 0.65 x 0.6 m, a blanket folded back; nobody in it")
def _(mb):
    z0, L = .125, .42; half = lambda z: .155 + (z - z0) * .28; N = 12; top = lambda u: .40 + .045 * (1 - math.cos(math.pi * min(max((u - .55) / .45, 0), 1))) - .020 * math.sin(math.pi * u); t = .020; W = D; tex = lambda s: mb.loft(s, K, close_sections=True, cap=True)
    tex([[(x, -.16, z0 - .01), (x, .16, z0 - .01), (x, .16, z0 + .01), (x, -.16, z0 + .01)] for x in (-L - .015, L + .015)])
    for s in (1, -1):
        for a, b in ((0, .47), (.485, 1.)):
            q = []
            for k in range(N + 1): u = k / N; x = -L - .02 + (2 * L + .04) * u; h = top(u) - z0; za, zb = z0 + a * h, z0 + b * h; ya, yb = half(za), half(zb); q.append([(x, s * ya, za), (x, s * (ya + t), za), (x, s * (yb + t), zb - .004), (x, s * (yb + t * .5), zb), (x, s * yb, zb - .004)])
            tex(q)
        for x in (-.33, .33): tex([[(x - .02, s * (half(z) + t * .9), z), (x + .02, s * (half(z) + t * .9), z), (x + .02, s * (half(z) + t + .014), z), (x - .02, s * (half(z) + t + .014), z)] for z in (z0, .39)])
    for x, H, crown in ((L, .50, .085), (-L, .39, .030)):
        w = [k / 12 * 2 - 1 for k in range(13)]; edge = [(q * (half(H) + t), H + crown * (1 - abs(q) ** 1.6) + .016 * math.cos(q * math.pi * 3)) for q in w]; out = [(-half(z0) - t, z0 - .03), (half(z0) + t, z0 - .03)] + edge[::-1]; g = 1 if x > 0 else -1; tex([[(x + g * d + g * (z - z0) * .10, y, z) for y, z in out] for d in (0, t)])
    for sx in (1, -1):
        q = []
        for k in range(17): u = k / 16 * 2 - 1; z = .004 + .075 * u * u + .020 * max(abs(u) - .82, 0) / .18; h = .062 * (1 - .55 * abs(u) ** 3); q.append([(sx * .33 - .014, u * .34, z), (sx * .33 + .014, u * .34, z), (sx * .33 + .014, u * .34, z + h), (sx * .33 - .014, u * .34, z + h)])
        tex(q); mb.boxmm((sx * .33 - .02, -.15, .058), (sx * .33 + .02, .15, z0 - .004), K)
    lay = lambda x, y, k: .200 + .050 * k + .014 * math.sin(x * 19 + y * 6 + k) + .010 * math.sin(y * 31 - x * 9)
    for k, xa, xb, m in ((0, -L + .012, L - .012, "linen_cotton"), (1, -L + .03, .08, "wool_coat")): cloth(mb, xa, xb, -half(.19 + .05 * k) + .012, half(.19 + .05 * k) - .012, lambda x, y: lay(x, y, k), m, 18, 10)
    mb.loft([[(.10 + .035 * math.cos(a) * (1 + .3 * math.sin(j * 1.9)), -.17 + .34 * j / 10, .262 + .022 * math.sin(a) + .008 * math.sin(j * 1.3)) for a in [TAU * i / 8 for i in range(8)]] for j in range(11)], "wool_coat", close_sections=True, cap=True)
    mb.loft([[(.27 + .10 * math.cos(a) * q, .13 * math.sin(a) * q, .215 + h) for a in [TAU * i / 14 for i in range(14)]] for q, h in ((.9, -.01), (1, .012), (.92, .034), (.6, .046), (.2, .042))], "linen_cotton", close_sections=True, cap=True)


@piece("PR_Bed", FAM, cls="large_prop", snap=2, note="double bed 1.6 x 2.2 m, quilt thrown back; its head is at Unity -Z")
def _(mb):
    for y, h, n in ((1.06, 1.12, 7), (-1.06, .72, 7)):
        for s in (-1, 1): mb.boxmm((s * .78 - .04, y - .04, 0), (s * .78 + .04, y + .04, h - .16), K); mb.lathe([(.038, h - .16), (.052, h - .14), (.034, h - .11), (.050, h - .05), (.036, h - .01), (0, h)], K, seg=12, base=(s * .78, y, 0))
        rail(mb, [(-.76, y, h - .22), (0, y, h - .19), (.76, y, h - .22)], K, .8); mb.boxmm((-.76, y - .02, .28), (.76, y + .02, .38), K)
        for i in range(n): turned(mb, (-.57 + .19 * i, y, .38), h - .62, K, .55, seg=7)
    for s in (-1, 1): board(mb, (s * .76, -1.05, .31), (s * .76, 1.05, .31), .16, .035, (1, 0, 0))
    r = lambda x, y: .52 - .035 * math.exp(-((x + .32) ** 2 / .08 + (y - .1) ** 2 / .4)) + .010 * fbm3((x, y, 0), 4, 2)
    mb.loft([[(x * .73, y, z) for x, z in ((-1, .36), (-1.02, .44), (-.97, r(-.7, y)), (-.5, r(-.36, y)), (0, r(0, y)), (.5, r(.36, y)), (.97, r(.7, y)), (1.02, .44), (1, .36))] for y in [-1.02 + 2.04 * j / 12 for j in range(13)]], "linen_cotton", close_sections=True, cap=True)
    def q(x, y): e = max(0, abs(x) - .74); return (.555 + .012 * math.sin(x * 9 + y * 4) + .014 * fbm3((x, y, 3), 3, 3) if e <= 0 else .54 - e * 1.55 + .015 * math.sin(y * 16)) - .03 * math.exp(-((x + .32) ** 2 / .08 + (y - .1) ** 2 / .4))
    X = lambda x: x if abs(x) < .77 else math.copysign(.77 + (abs(x) - .77) * .22, x)
    mb.loft([[(X(x := -.98 + 1.96 * i / 28), y := -1.0 + 1.55 * j / 16 + .05 * x * (j / 16), q(x, y)) for i in range(29)] for j in range(17)], "velvet_red")
    mb.loft([[(X(-.80 + 1.60 * j / 16), .57 + .05 * (-.80 + 1.6 * j / 16) + .070 * math.cos(a) * (1 + .3 * math.sin(j * 1.7)), .600 + .040 * math.sin(a) + .012 * math.sin(j * 1.1)) for a in [TAU * i / 9 for i in range(9)]] for j in range(17)], "wool_coat", close_sections=True, cap=True)
    for x, a in ((-.37, 5), (.36, -9)):
        with mb.at(T(x, .82, .53) @ rot(0, 0, a)): mb.loft([[(.31 * k * math.copysign(abs(math.cos(b)) ** .55, math.cos(b)), .19 * k * math.copysign(abs(math.sin(b)) ** .55, math.sin(b)), h + .012 * math.sin(b * 5)) for b in [TAU * i / 20 for i in range(20)]] for k, h in ((.86, 0), (1, .045), (.90, .095), (.62, .118), (.25, .100))], "linen_cotton", close_sections=True, cap=True)


# ------------------------------------------------------------------ hearth
@piece("PR_Hearth", FAM, cls="large_prop", snap=2, tags=["light_fire"], note="brick hearth 2.4 x 0.7 x 1.6 m, a low fire on its dogs; front looks Unity +Z")
def _(mb):
    r = mb.rng; B = "brick_red"; mb.boxmm((-1.15, -.33, 0), (-.56, .35, 1.42), B); mb.boxmm((.56, -.33, 0), (1.15, .35, 1.42), B); mb.boxmm((-.57, -.31, .98), (.57, .35, 1.42), B); mb.boxmm((-.57, .20, 0), (.57, .35, .99), "coal")
    for s in (-1, 1): mb.boxmm((min(s * .54, s * .562), -.30, 0), (max(s * .54, s * .562), .21, .98), "coal")
    hewn(mb, (.74, .10), (.74, .10), .86, 1.06, "stone_granite", 3, shift=(0, -.29), cell=.12, bevel=.02, chips=.06); hewn(mb, (1.18, .42), (1.17, .41), -.02, .055, "stone_granite", 5, shift=(0, -.20), cell=.18, bevel=.02, chips=.05)
    tread(mb, -1.24, 1.24, -.43, .36, 1.50, .07, D, nose=.012); made.moulding(mb, 1.16, .34, [(-.02, 1.34), (.012, 1.34), (.020, 1.37), (.045, 1.41), (.05, 1.435), (-.02, 1.435)], K, c=(0, .01))
    mb.loft([[(math.cos(TAU * i / 18) * .42 * q, -.06 + math.sin(TAU * i / 18) * .20 * q, .055 + h + .008 * math.sin(i * 2.7 + q * 9)) for i in range(18)] for q, h in ((1, 0), (.75, .025), (.4, .045), (.08, .05))], "salt_crust", close_sections=True, cap=True)
    for x in (-.28, .28): mb.tube([(x, -.24, .06), (x, -.22, .16), (x, -.15, .17), (x, .12, .17)], .014, IR, seg=6); mb.tube([(x, -.22, .10), (x, -.225, .30), (x, -.225, .36)], [.014, .012, .012], IR, seg=6); mb.sphere((x, -.225, .385), .030, "brass_tarnished", seg=10, rings=7)
    for y, z, a, q in ((-.08, .225, 4, .055), (.07, .215, -6, .062), (0, .315, 9, .050)):
        with mb.at(T(0, y, z) @ rot(0, r.uniform(-4, 4), a)): mb.tube([(-.40, 0, 0), (-.2, .01, .008), (.05, -.006, 0), (.36, .004, .006)], [q, q * 1.05, q * .95, q * .9], "bark", seg=9)
    for i in range(26): mb.ico((r.uniform(-.27, .27), -.05 + r.uniform(-.11, .13), .115 + r.uniform(0, .05)), r.uniform(.014, .034), "ember" if i % 3 else "coal", subdiv=1, displace=.5, seed=i)
    for i in range(3): mb.lathe([(.020, 0), (.026, .02), (.012, .06), (0, .10)], "ember", seg=6, base=(-.14 + .13 * i, -.02 + .03 * (i % 2), .355))
    jug(mb, -.85, -.05, 1.50, 1.0, .5); jug(mb, .30, .02, 1.50, .75, 2.5, "copper_verdigris"); mb.lathe([(.055, 0), (.050, .012), (.012, .03), (.010, .12), (.026, .14), (.014, .145), (.013, .22), (0, .225)], "brass_tarnished", seg=11, base=(.85, -.08, 1.50)); mb.boxmm((-.16, -.02, 1.50), (.10, .12, 1.72), K); mb.lathe([(.075, 0), (.080, .006), (.070, .012), (0, .010)], "paper_aged", seg=18, base=(-.03, -.022, 1.62), m=rot(90, 0, 0))
    mb.tube([(.80, -.42, .055), (.86, -.36, .72)], .008, IR, seg=5); mb.tube([(.90, -.43, .055), (.92, -.36, .70)], .008, IR, seg=5); mb.box((.795, -.425, .09), (.10, .012, .12), IR)


# ------------------------------------------------------------------ harbour, cannery, farm
@piece("PR_SaltBin", FAM, cls="large_prop", snap=2, tags=["cover"], note="boarded salt bin 2.4 x 1.8 x 1.1 m, heaped, a shovel in it")
def _(mb):
    r = mb.rng; X, Y, H = 1.17, .87, 1.04
    for i in range(6):
        z = .09 + .176 * i
        for s in (-1, 1): board(mb, (-X, s * Y, z), (X, s * Y, z + r.uniform(-.004, .004)), .170, .034, (0, s, 0)); board(mb, (s * X, -Y, z), (s * X, Y, z + r.uniform(-.004, .004)), .170, .034, (s, 0, 0))
    for s in (-1, 1):
        for x in (-1.0, 0, 1.0): board(mb, (x, s * (Y + .030), 0), (x, s * (Y + .030), H + .05), .10, .034, (0, s, 0))
        for y in (-.70, .70): board(mb, (s * (X + .030), y, 0), (s * (X + .030), y, H + .05), .10, .034, (s, 0, 0))
    h = lambda x, y: .90 + .34 * max(0, 1 - ((x - .15) / 1.25) ** 2) * max(0, 1 - (y / 1.0) ** 2) + .05 * fbm3((x, y, 0), 2.6, 3) - .16 * math.exp(-((x + .62) ** 2 + (y + .35) ** 2) / .07)
    mb.loft([[(-X + 2 * X * i / 26, -Y + 2 * Y * j / 18, h(-X + 2 * X * i / 26, -Y + 2 * Y * j / 18)) for i in range(27)] for j in range(19)], "salt_crust")
    for i in range(40): x, y = r.uniform(-1.05, 1.05), r.uniform(-.75, .75); s = r.uniform(.014, .040); mb.ico((x, y, h(x, y) + s * .2), s, "salt_crust", subdiv=1, displace=.5, seed=i)
    with mb.at(T(-.60, -.32, h(-.6, -.32) - .16) @ rot(24, -16, 30)): mb.loft([[(x, .010 * abs(x) * 6, z) for x in (-.12, -.06, 0, .06, .12)] for z in (0, .18, .32)], "iron_rusted"); mb.tube([(0, 0, .26), (0, .01, .7), (0, 0, 1.15)], [.018, .016, .017], D, seg=7); mb.tube([(-.07, 0, 1.16), (.07, 0, 1.16)], .016, D, seg=7)


@piece("PR_CanneryLine_4m", FAM, cls="large_prop", snap=4, tags=["cover"], note="4 m of the cannery's belt, 1.4 m wide, belt at 1.05 m; lengths join end to end")
def _(mb):
    G = IR
    for x in (-1.5, .5):
        for s in (-1, 1): mb.tube([(x, s * .62, 0), (x, s * .62, .06)], .06, G, seg=8); mb.tube([(x, s * .62, .02), (x, s * .60, .45), (x, s * .60, .95)], [.034, .026, .030], G, seg=8); mb.tube([(x, s * .60, .52), (x + .20, s * .60, .72), (x + .46, s * .60, .92)], .016, G, seg=6)
        mb.tube([(x, -.60, .46), (x, .60, .46)], .022, G, seg=7)
    for s in (-1, 1):
        a, b = sorted((s * .60, s * .68)); mb.loft([[(x, a, .92), (x, b, .92), (x, b, .935), (x, (a + b) / 2 + .012, .945), (x, (a + b) / 2 + .012, 1.055), (x, b, 1.065), (x, b, 1.08), (x, a, 1.08), (x, a, 1.065), (x, (a + b) / 2 - .012, 1.055), (x, (a + b) / 2 - .012, .945), (x, a, .935)] for x in (-2, 2)], "iron_rusted", close_sections=True, cap=True)
        for i in range(8): x = -1.75 + .5 * i; mb.cyl_between((x, s * .66, 1.0), (x, s * .70, 1.0), .026, "brass_tarnished", seg=9)
    for i in range(8): x = -1.75 + .5 * i; mb.cyl_between((x, -.60, 1.0), (x, .60, 1.0), .034, G, seg=9); mb.cyl_between((x, -.60, .70), (x, .60, .70), .022, G, seg=7) if i % 2 else None
    sag = lambda x: .012 * math.cos(TAU * x / .5)
    mb.loft([[(x, y, z + sag(x)) for y, z in ((-.56, 1.030), (.56, 1.030), (.56, 1.042), (-.56, 1.042))] for x in [-2 + 4 * i / 32 for i in range(33)]], "leather_worn", close_sections=True, cap=True); mb.loft([[(x, y, .725 - .03 * math.sin(math.pi * (x + 2) / 2) ** 2) for y in (-.56, .56)] for x in [-2 + .25 * i for i in range(17)]], "leather_worn")
    for i in range(10): x = -1.8 + .4 * i; board(mb, (x, -.55, 1.052 + sag(x)), (x, .55, 1.052 + sag(x)), .045, .018)
    mb.tube([(-2, .74, .30), (-.6, .74, .30), (-.6, .74, .62), (.2, .74, .62), (.2, .74, .30), (2, .74, .30)], .030, "copper_verdigris", seg=8); mb.cyl_between((-.2, .74, .62), (-.2, .74, .74), .012, "brass_tarnished", seg=6); mb.lathe([(.055, .118), (.062, .124), (.055, .130)], "brass_tarnished", seg=12, base=(-.2, .74, .62), close_top=False, close_bottom=False)
    r = mb.rng
    for i in range(3): made2.herring(mb, (r.uniform(-1.6, 1.6), r.uniform(-.4, .4), 1.058), .29, r.uniform(0, 360), r.uniform(-10, 10))


@piece("PR_Stall_4m", FAM, snap=2, tags=["cover"], note="stall partition 4 m along Unity Z, 1.2 m high, its top board gnawed")
def _(mb):
    r = mb.rng
    for y in (-1.93, 0, 1.93): hewn(mb, (.075, .075), (.070, .070), 0, 1.24, K, round(y * 7) + 20, shift=(0, y), cell=.12, bevel=.015, rough=.008, chips=.03)
    for i in range(6):
        for y0, y1 in ((-1.98, -.02), (.02, 1.98)): board(mb, (.030 if i % 2 else .024, y0, .12 + .185 * i), (.028, y1, .12 + .185 * i + r.uniform(-.012, .012)), .176 if i < 5 else r.uniform(.12, .16), .030, (1, 0, 0), worn=.12 if i < 5 else .3)
    for i in range(5): y = -1.8 + .9 * i; mb.sphere((.048, y, .30), .009, "iron_rusted", seg=5, rings=4)
    rope(mb, [(-.08, 1.93, 1.02), (-.10, 1.85, .80), (-.13, 1.80, .55), (-.10, 1.83, .32), (-.06, 1.93, .22)], .012); mb.tube([(.07, 1.93, 1.0), (.13, 1.93, .96), (.15, 1.93, 1.02)], .008, "iron_rusted", seg=5)


@piece("PR_ExamTable", FAM, cls="large_prop", snap=2, tags=["cover"], note="stone dissecting table 2.4 x 1.1 x 0.95 m, a sheet half pulled away")
def _(mb):
    G = "stone_worn"; r = mb.rng
    for x in (-.78, .78): hewn(mb, (.20, .40), (.17, .36), -.02, .80, G, 11 + round(x), shift=(x, 0), cell=.16, bevel=.025, chips=.05)
    hewn(mb, (1.20, .54), (1.19, .53), .79, .915, G, 17, cell=.12, bevel=.018, rough=.006, chips=.04)
    mb.loft([[(x * (1.17 - i), y * (.51 - i), z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i, z in ((0, .90), (.004, .945), (.035, .950), (.055, .940), (.075, .905))], G, close_sections=True); mb.tube([(1.10, 0, .90), (1.24, 0, .885), (1.27, 0, .84)], .022, "iron_rusted", seg=8)
    lump = lambda x, y: .15 * math.exp(-(y / .22) ** 2) * (1 / (1 + math.exp((x - .52) * 14))) * (.65 + .35 * math.cos((x + .55) * 3.2)) + .045 * math.exp(-((x + .85) ** 2 / .012 + y * y / .012))
    def q(x, y): e = max(0, abs(y) - .55); return .957 + lump(x, y) + .010 * abs(math.sin(x * 13 + y * 5)) + .008 * fbm3((x, y, 0), 6, 2) if e <= 0 else .95 - e * 1.5 + .02 * math.sin(x * 14)
    Y = lambda y: y if abs(y) < .55 else math.copysign(.55 + (abs(y) - .55) * .15 , y)
    mb.loft([[(x := -1.12 + 1.75 * i / 34 + .05 * math.sin(y0 * 3), Y(y0) + (.012 * math.sin(x * 14) if abs(y0) > .55 else 0), q(x, y0)) for i in range(35)] for y0 in [-.78 + 1.56 * j / 26 for j in range(27)]], "linen_cotton")
    mb.boxmm((.76, -.34, .950), (1.04, -.02, .955), "iron_steel"); made.moulding(mb, .14, .16, [(0, .950), (.012, .972), (.008, .974), (-.004, .952)], "iron_steel", c=(.90, -.18))
    for i in range(5): y = -.30 + .055 * i; mb.tube([(.80, y, .962), (.90, y, .962), (.99, y + r.uniform(-.01, .01), .962)], [.006, .005, .0015], "iron_steel", seg=5)
    jar(mb, .92, .22, .945, .07, .24, "ooze_black"); mb.tube([(.72, -.2, .952), (.70, .1, .953)], .012, "ooze_black", seg=6)


@piece("PR_WellRing", FAM, cls="large_prop", snap=2, tags=["cover"], note="the orchard well: ring of worn stones 3.9 m across, 0.5 m high; what shines in it")
def _(mb):
    r = mb.rng; n = 16
    for c, (z0, z1, ro) in enumerate(((-.05, .24, 1.72), (.235, .50, 1.68))):
        for i in range(n):
            if c == 1 and i in (5,): continue
            a = TAU * (i + .5 * c) / n
            with mb.at(rot(0, 0, math.degrees(a)) @ T(ro + r.uniform(-.03, .03), 0, 0) @ rot(0, r.uniform(-2, 2), r.uniform(-3, 3))): hewn(mb, (.22, math.pi * ro / n - .012), (.20, math.pi * ro / n - .03), z0, z1 + r.uniform(-.02, .02), "stone_granite", i + 40 * c, cell=.13, bevel=.045, rough=.018, chips=.10)
    with mb.at(T(2.25, -.75, .06) @ rot(9, -6, 40)): hewn(mb, (.21, .30), (.19, .27), -.12, .14, "stone_granite", 99, cell=.13, bevel=.045, chips=.12)
    mb.lathe([(1.52, -.02), (1.50, .30), (1.47, .30), (1.44, .02)], "rock_wet", seg=32, close_top=False, close_bottom=False); mb.lathe([(1.46, .03), (.9, .035), (0, .03)], "hue_emissive", seg=36, close_bottom=False)


@piece("PR_Tent", FAM, cls="large_prop", snap=4, note="survey tent 4.6 x 5 x 2.4 m, canvas sagging between its poles, open towards Unity +Z")
def _(mb):
    r = mb.rng; H = 2.34; L = 2.5; n = 20; m = 9; sag = lambda y: .10 * math.sin(math.pi * (y + L) / (2 * L)) ** 2
    for s in (-1, 1):
        rows = []
        for j in range(n + 1):
            y = -L + 2 * L * j / n; row = []
            for i in range(m + 1): t = i / m; bow = .16 * math.sin(math.pi * t) * (.55 + .45 * abs(math.sin(math.pi * 2 * j / n))) ; row.append((s * (2.25 * t - bow * .45), y + .02 * math.sin(i * 2.2), (H - sag(y)) * (1 - t) - bow * .55 + .06 + (.02 * math.sin(j * 1.9) if i == m else 0)))
            rows.append(row)
        mb.loft(rows, "burlap")
        for y in (-2.45, -.85, .85, 2.45): x = s * 2.22; rope(mb, [(x, y, .12), (x + s * .25, y, .06), (x + s * .50, y * 1.02, .02)], .010, seg=5); mb.tube([(x + s * .44, y * 1.02, .16), (x + s * .54, y * 1.02, -.10)], [.022, .012], D, seg=6)
        rope(mb, [(0, s * 2.5, H + .03), (0, s * 3.0, H * .62), (.02, s * 3.75, .05)], .011, seg=5); mb.tube([(.02, s * 3.70, .18), (.02, s * 3.82, -.10)], [.024, .012], D, seg=6)
        mb.tube([(0, s * 2.42, 0), (0, s * 2.42, H + .12)], [.038, .030], D, seg=8)
        for q in (-1, 1): mb.loft([[(q * x0, -L + .02 + e, z) for x0, z, e in ((.10 + .9 * (1 - z0), z0 * H + .05, .10 * math.sin(k * 1.6)),)] + [(q * (2.2 * (1 - z0) + .01), -L + .02, z0 * H + .05)] for k, z0 in enumerate([i / 8 for i in range(9)])], "burlap") if s < 0 else None
    mb.tube([(0, -2.55, H + .02), (0, -1, H - .05), (0, 1, H - .05), (0, 2.55, H + .02)], .030, D, seg=8); mb.loft([[(-.9 + .6 * math.sin(j), -1.2 + 2.6 * j / 10, .10 + .03 * math.sin(j * 2)), (-1.55, -1.2 + 2.6 * j / 10, .11)] for j in range(11)], "wool_coat")
    with mb.at(T(.95, .9, 0)): box(mb, 0, 0, .02, .8, .5, .42, 12)


# ------------------------------------------------------------------ the few there is only one of
@piece("PR_GreatLens", FAM, cls="large_prop", snap=4, note="the lighthouse's lens on its brass turntable, 2.6 x 3.4 m; something burns in it that no oil feeds")
def _(mb):
    B = "brass_tarnished"; n = 8; S = lambda R, z, a0=math.pi / 8: [(math.cos(a0 + TAU * i / n) * R, math.sin(a0 + TAU * i / n) * R, z) for i in range(n)]
    mb.lathe([(1.30, 0), (1.30, .07), (1.22, .10), (1.12, .12), (1.06, .20), (.62, .30), (.50, .42), (.50, .55), (.60, .64), (.98, .70), (1.06, .73), (1.06, .80), (.96, .82), (0, .82)], IR, seg=40)
    for i in range(32): a = TAU * i / 32; mb.cyl((math.cos(a) * 1.21, math.sin(a) * 1.21, .10), .020, .025, B, seg=6)
    for i in range(12): a = TAU * i / 12; mb.cyl_between((math.cos(a) * .72, math.sin(a) * .72, .30), (math.cos(a) * .92, math.sin(a) * .92, .68), .024, B, seg=7)
    R = lambda z: .84 - .46 * max(0, (z - 2.25) / .95) ** 1.5 - .20 * max(0, (1.45 - z) / .60) ** 1.4  # beehive
    z = .90
    while z < 3.12:
        belt = 1.62 < z < 2.08; h = .115 if not belt else .46; q = R(z + h / 2)
        if belt:  # the bull's-eye belt: a round lens to every side, rings round it
            for i in range(n):
                with mb.at(rot(0, 0, 45 * i) @ T(q * math.cos(math.pi / 8) - .02, 0, z + .225) @ rot(0, 90, 0)): mb.lathe([(.085, .0), (.060, .040), (0, .055)], "glass_edge", seg=16, close_bottom=False); [mb.lathe([(a, 0), (a + .012, .034), (a + .038, .004), (a + .038, -.006), (a, -.006)], "glass_edge", seg=20, close_top=False, close_bottom=False) for a in (.092, .136, .180)]
        else: mb.loft([S(R(z) - .055, z), S(R(z) + .012, z + .012), S(R(z + h * .55) + .030, z + h * .45), S(R(z + h) - .045, z + h * .86), S(R(z) - .055, z)], "glass_edge", close_sections=True)
        z += h + .012
    for i in range(n): a = math.pi / 8 + TAU * i / n; mb.tube([(math.cos(a) * (R(q) + .025), math.sin(a) * (R(q) + .025), q) for q in [.84 + 2.34 * k / 12 for k in range(13)]], .020, B, seg=6)
    for q in (.86, 1.60, 2.10, 3.17): mb.loft([S(R(q) - .05, q - .018), S(R(q) + .05, q - .018), S(R(q) + .05, q + .018), S(R(q) - .05, q + .018), S(R(q) - .05, q - .018)], B, close_sections=True)
    mb.lathe([(.40, 3.17), (.34, 3.26), (.16, 3.33), (.07, 3.36), (.07, 3.43), (.10, 3.47), (.06, 3.53), (0, 3.55)], B, seg=20); mb.lathe([(.10, .82), (.10, 1.25), (.16, 1.30), (.16, 1.36), (.05, 1.40), (.05, 1.55)], B, seg=14); mb.ico((0, 0, 1.85), .19, "hue_emissive", subdiv=3, scale=(.8, .8, 1.5), displace=.25, seed=4)


@piece("PR_Phonograph", FAM, snap=2, note="phonograph on a small table, horn towards Unity +Z; 0.9 x 0.7 x 1.9 m")
def _(mb):
    M = "mahogany"; tread(mb, -.45, .45, -.33, .33, .75, .03, K, nose=.015); made.moulding(mb, .37, .27, [(-.02, .62), (0, .62), (0, .72), (-.02, .72)], K)
    for x in (-1, 1):
        for y in (-1, 1): mb.boxmm((x * .37 - .028, y * .27 - .028, .60), (x * .37 + .028, y * .27 + .028, .72), K); mb.lathe([(.020, 0), (.028, .02), (.018, .05), (.026, .20), (.030, .42), (.018, .56), (.028, .60)], K, seg=10, base=(x * .37, y * .27, 0))
    made.moulding(mb, .19, .19, [(-.02, .75), (.030, .75), (.030, .775), (.012, .79), (0, .80), (0, .92), (.010, .93), (.022, .945), (.022, .965), (-.02, .965)], M); mb.boxmm((-.18, -.18, .76), (.18, .18, .962), M)
    mb.lathe([(.155, .968), (.155, .980), (0, .980)], "velvet_red", seg=26); mb.lathe([(.148, .981), (.148, .984), (.050, .985), (.048, .986), (0, .986)], "coal", seg=30); mb.lathe([(.007, .98), (.006, 1.0), (0, 1.004)], "brass_tarnished", seg=7)
    mb.tube([(.205, .02, .86), (.27, .02, .86), (.27, .02, .80), (.31, .02, .80)], [.008, .008, .008, .014], "iron_steel", seg=6)
    P = [Vector(p) for p in ((0, .22, .90), (0, .27, .98), (0, .285, 1.10), (0, .26, 1.22), (0, .19, 1.31), (0, .08, 1.38), (0, -.06, 1.44), (0, -.20, 1.49), (0, -.32, 1.53), (0, -.38, 1.55))]; W = [.018, .020, .024, .030, .038, .052, .080, .135, .230, .330]; g = 32; secs = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, 9)] - P[max(i - 1, 0)]).normalized(); u = Vector((1, 0, 0)); v = d.cross(u); f = max(0, (i - 5) / 4); secs.append([p + (u * math.cos(a) + v * math.sin(a)) * W[i] * (1 + .055 * f * (abs(math.sin(4 * a)) * 2 - 1)) + d * (.035 * f * f * abs(math.sin(4 * a))) for a in [TAU * j / g for j in range(g)]])
    mb.loft(secs, "brass_tarnished", close_sections=True); mb.tube([(0, .20, .80), (0, .235, .86), (0, .245, .93)], .014, "iron_painted_black", seg=7)
    mb.tube([(0, .25, 1.03), (.05, .16, 1.035), (.075, .05, 1.022), (.080, -.03, 1.010)], [.012, .011, .010, .010], "brass_tarnished", seg=7); mb.cyl_between((.068, -.045, 1.005), (.092, -.045, 1.005), .024, "brass_tarnished", seg=12)


for _r in (0, 1):
    def _mk(ru=_r):
        @piece("PR_Museum_StairWell" + ("_Ruin" if ru else ""), FAM, cls="large_prop", snap=4, tags=["cover"], note="the way down on the upper floor, 2.7 x 3.9 m: balustrade on three sides, open towards Unity -Z")
        def _(mb):
            W = "mahogany_rotten" if ru else "mahogany"; r = mb.rng; mb.quad([(-1.24, -1.84, .025), (1.24, -1.84, .025), (1.24, 1.84, .025), (-1.24, 1.84, .025)], "coal")
            for i in range(3): mb.boxmm((-1.14, 1.80 - .30 * (i + 1) + .05 + .02 * i, .026), (1.14, 1.80 - .30 * i, .040 - .003 * i), W)
            for x, y in ((-1.30, 1.90), (1.30, 1.90), (-1.30, -1.90), (1.30, -1.90)): mb.boxmm((x - .055, y - .055, 0), (x + .055, y + .055, .90), W); mb.lathe([(.060, .90), (.068, .915), (.068, .93), (.035, .95), (.050, .985), (.050, 1.01), (.030, 1.04), (0, 1.05)], W, seg=12, base=(x, y, 0))
            for a, b in (((-1.30, 1.85), (-1.30, -1.85)), ((1.30, 1.85), (1.30, -1.85)), ((-1.25, -1.90), (1.25, -1.90))):
                A, C = Vector((*a, 0)), Vector((*b, 0)); n = round((C - A).length / .17); e = Vector((0, 0, 1)); s = (C - A).normalized().cross(e) * .035; mb.loft([[p - s + e * 0, p + s + e * 0, p + s + e * .07, p - s + e * .07] for p in (A, C)], W, close_sections=True, cap=True)
                for i in range(1, n):
                    if not (ru and r.random() < .28): p = A.lerp(C, i / n); turned(mb, (p.x, p.y, .07), .73, W, .60, seg=8)
                if not (ru and a[0] > 0 and b[0] > 0 and b[1] < 0): rail(mb, [A + e * .825, A.lerp(C, .5) + e * (.79 if ru else .825), C + e * .825], W, .78)
                else: rail(mb, [A + e * .825, A.lerp(C, .45) + e * .80], W, .78)
    _mk()


# ------------------------------------------------------------------ walls nobody finished pulling down
for _v in "AB":
    def _mk(v=_v):
        @piece(f"EN_Harbor_LowWall_Clapboard_{v}", FAM, cls="module", snap=4, note="4 m of a boarded wall, up to 3 m, broken off at the top: weatherboards on studs; boards to Unity +Z")
        def _(mb):
            r = mb.rng; P = "clapboard_painted_green"; prof = lambda x: 2.95 - (.9 if v == "B" else .35) * max(0, fbm3((x, 7 if v == "A" else 2, 0), .8, 2) + .15) * 1.6 - (1.1 * max(0, (x - .9) / 1.1) if v == "B" else 0)
            board(mb, (-2, 0, .06), (2, 0, .06), .16, .12, (0, 0, 1))
            for i in range(8): x = -1.96 + .56 * i; board(mb, (x, .02, .10), (x, .02, prof(x) + r.uniform(-.05, .22)), .10, .055, (1, 0, 0))
            z = .02; k = 0
            while z < 2.9:
                xs = [-2 + .25 * i for i in range(17)]; run = [x for x in xs if prof(x) > z + .10]
                if len(run) > 2:
                    a, b = run[0], run[-1]; lo, hi = made2.PAINT[r.randrange(4)]; u0 = r.random(); a2 = a if a <= -1.99 else a - r.uniform(0, .2); b2 = b if b >= 1.99 else b + r.uniform(-.1, .2); V = lambda q: 1 - (hi - (hi - lo) * q); sk = 0 if a <= -1.99 and b >= 1.99 else r.uniform(-.02, .02)
                    rows = [[(x, -.075, z + d), (x, -.045, z + .185 + d), (x, -.033, z + .185 + d), (x, -.058, z + d)] for x, d in ((a2, 0), (b2, sk))]; skin(mb, rows, [[(u0 + x / 2, V(q)) for q in (.03, .95, .98, .06, .03)] for x in (a2, b2)], P)
                z += .165; k += 1
            for i in range(4): x = -1.6 + 1.1 * i; h = min(prof(x), 2.2); board(mb, (x - .35, .062, .30 + .55 * i % 1.5), (x + .55, .062, .30 + .55 * i % 1.5), .15, .02, (0, 1, 0)) if h > 1.2 else None
            if v == "B":
                with mb.at(T(1.2, -.55, .06) @ rot(0, 0, 14)): plank(mb, 1.3, .15, .02, P, .1, .3)
    _mk()

    def _mk2(v=_v):
        @piece(f"EN_Harbor_LowWall_Brick_{v}", FAM, cls="module", snap=4, note="4 m of brick wall, 0.6 m thick, 3.6 m at its highest, toothed where it broke")
        def _(mb):
            r = mb.rng; n = 16; w = 4 / n; prof = [3.6 - .075 * round(((.5 if v == "A" else 1.3) * max(0, fbm3((i * .25, 3 if v == "A" else 9, 0), .7, 2) + .22) * 1.5 + (.05 if i % 2 else .20) * r.random()) / .075) for i in range(n)]; prof[0] = prof[-1] = 3.375
            for y0, y1, off in ((-.30, 0, 0), (0, .30, 1)):  # two skins of brick, not broken alike
                q = [p - (.075 * r.randrange(0, 5) if off else 0) for p in prof]; q[0] = prof[0]; q[-1] = prof[-1]; pts = [(-2, -.02)] + [p for i in range(n) for p in ((-2 + w * i, q[i]), (-2 + w * (i + 1), q[i]))] + [(2, -.02)]; pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
                mb.loft([[(x, y, z) for x, z in pts] for y in (y0, y1)], "brick_red", close_sections=True, cap=True)
            for x in (-1.2, 1.2): mb.boxmm((x - .22, -.38, 0), (x + .22, -.29, 2.6), "brick_red"); hewn(mb, (.25, .07), (.23, .055), 2.59, 2.68, "stone_granite", 5, shift=(x, -.335), cell=.12, bevel=.02)
            mb.boxmm((-2, -.335, 0), (2, -.29, .45), "brick_red"); mb.boxmm((-2, -.345, .45), (2, -.29, .52), "stone_granite")
            for i in range(9): x = r.uniform(-1.8, 1.8); k = min(n - 1, int((x + 2) / w)); mb.box((x, r.uniform(-.75, -.45), .036), (.22, .105, .07), "brick_red", m=rot(0, 0, r.uniform(0, 180)))
    _mk2()
