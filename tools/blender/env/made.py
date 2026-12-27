"""made.py - small props built the way they were made: turned, cast, glazed, joined and bound. Called by fam_props, fam_props2 and fam_museum."""
import math
from common import fbm3, rot, T
from joinery import board, cask
TAU = 2 * math.pi


# ------------------------------------------------------------------ helpers
def flame(mb, p, s=1.0, seg=7):
    mb.lathe([(0, 0), (.0075 * s, .010 * s), (.0085 * s, .018 * s), (.005 * s, .034 * s), (0, .052 * s)], "lamp_glow", seg=seg, base=p)


def fluted(mb, prof, mid, n=10, deep=.09, base=(0, 0, 0)):
    """A cast shaft with n flutes, [(r, z), ...]."""
    x, y, z0 = base; g = n * 2
    mb.loft([[(x + math.cos(TAU * j / g) * r * (1 - deep * (j % 2)), y + math.sin(TAU * j / g) * r * (1 - deep * (j % 2)), z0 + z) for j in range(g)] for r, z in prof], mid, close_sections=True, cap=True)


def moulding(mb, hw, hd, prof, mid, c=(0, 0)):
    """A profile [(out, z), ...] carried round a rectangle; closed on itself, so it is a solid strip."""
    prof = list(prof) + [prof[0]]
    mb.loft([[(c[0] + sx * (hw + o), c[1] + sy * (hd + o), z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o, z in prof], mid, close_sections=True)


def fielded(mb, x0, x1, z0, z1, y, mid):
    """A raised and fielded panel in a frame; it looks towards -y, the frame's face is at y."""
    sec = lambda i, d: [(x0 + i, y + d, z0 + i), (x1 - i, y + d, z0 + i), (x1 - i, y + d, z1 - i), (x0 + i, y + d, z1 - i)]
    mb.loft([sec(0, 0), sec(.010, .006), sec(.016, .024), sec(.040, .024), sec(.075, .008), sec(.080, .006)], mid, close_sections=True); mb.quad(sec(.080, .006), mid)


def panelled(mb, w, z0, z1, n, y, mid, st=.075, lost=()):
    """Stiles, rails and n panels across a face w wide."""
    h = w / 2; mb.boxmm((-h, y, z0), (h, y + .035, z0 + st), mid); mb.boxmm((-h, y, z1 - st), (h, y + .035, z1), mid); p = (w - st) / n
    for i in range(n + 1): mb.boxmm((-h + i * p, y + .001, z0 + st), (-h + i * p + st, y + .035, z1 - st), mid)
    for i in range(n):
        if i not in lost: fielded(mb, -h + i * p + st, -h + (i + 1) * p, z0 + st, z1 - st, y + .004, mid)


# ------------------------------------------------------------------ salt
def salt_barrel(mb):
    cask(mb, open_top=True); r = mb.rng; n = 34; m = 13; tip = (.05, -.03)
    def top(x, y):
        d = math.hypot(x - tip[0], y - tip[1]); s = .885 - .36 * d - .10 * max(0, .10 - math.hypot(x + .10, y + .08)) / .10 * 1.0
        return s + .030 * fbm3((x, y, 0), 8., 2) + .007 * fbm3((x, y, 3), 26., 2)
    rows = []
    for k in range(m + 1):
        q = .004 + .258 * k / m; row = []
        for j in range(n):
            a = TAU * j / n; x, y = math.cos(a) * q, math.sin(a) * q; row.append((x, y, top(x, y)))
        rows.append(row)
    rows.append([(math.cos(TAU * j / n) * .264, math.sin(TAU * j / n) * .264, .70) for j in range(n)]); mb.loft(rows, "salt_crust", close_sections=True)
    mb.poly_prism([(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)], top(0, 0) - .02, top(0, 0) + .002, "salt_crust", plane="XY")
    for i in range(46):  # coarse lumps, each sunk a third into the heap
        a = r.uniform(0, TAU); q = .245 * math.sqrt(r.random()); x, y = math.cos(a) * q, math.sin(a) * q; s = r.choice((.005, .006, .007, .009, .012, .018))
        mb.box((x, y, top(x, y) + s * .15), (s * 1.5, s * 1.2, s), "salt_crust", m=rot(r.uniform(-35, 35), r.uniform(-35, 35), r.uniform(0, 90)))
    # the scoop somebody left standing in it
    with mb.at(T(-.10, -.07, .79) @ rot(-24, -32, 20)):
        mb.lathe([(.010, .10), (.012, .13), (.010, .20), (.013, .235), (.016, .25), (.010, .262)], "wood_floor", seg=9)
        g = 9; out = [[(math.cos(math.pi * j / g) * .046 * w, math.sin(math.pi * j / g) * .046 * w - .012, z) for j in range(g + 1)] for w, z in ((.92, -.05), (1, 0), (1, .07), (.55, .103), (.18, .11))]
        ins = [[(x * .84, y * .84 - .001, z) for x, y, z in s] for s in out]
        mb.loft([a + b[::-1] for a, b in zip(out, ins)], "wood_floor", close_sections=True, cap=True)


# ------------------------------------------------------------------ light
def hurricane(mb, base=(0, 0, 0), bail=0.0):
    """Tubular lantern: fount, burner, globe, two air tubes that carry the hood, wire guard. bail: degrees the handle has fallen over."""
    I = "iron_rusted"; x, y, z = base
    with mb.at(T(x, y, z)):
        mb.lathe([(0, 0), (.082, 0), (.090, .006), (.092, .016), (.090, .050), (.084, .060), (.062, .070), (.045, .078), (.045, .092), (.056, .096), (.056, .104), (.040, .108)], I, seg=18)
        mb.lathe([(.012, 0), (.014, .004), (.014, .012), (.0, .014)], "brass_tarnished", seg=9, base=(.050, -.045, .064))
        mb.lathe([(.040, .104), (.036, .122), (.016, .134), (.010, .136)], "brass_tarnished", seg=14, close_bottom=False)
        mb.lathe([(.040, .106), (.054, .126), (.065, .158), (.068, .185), (.062, .218), (.048, .250), (.040, .272)], "glass_grimy", seg=16, close_top=False, close_bottom=False)
        flame(mb, (0, 0, .134), 1.25)
        mb.lathe([(.040, .268), (.058, .272), (.060, .284), (.046, .294), (.040, .318), (.052, .324), (.052, .332), (.030, .350), (.0, .358)], I, seg=16)
        for s in (-1, 1):
            mb.tube([(s * .078, 0, .050), (s * .100, 0, .066), (s * .110, 0, .100), (s * .108, 0, .190), (s * .100, 0, .262), (s * .080, 0, .296), (s * .044, 0, .306)], [.012, .012, .010, .010, .010, .012, .013], I, seg=8)
            mb.lathe([(.012, 0), (.012, .006), (0, .008)], I, seg=8, base=(s * .118, 0, .232), m=rot(0, 90 * s, 0))
        for zz, R in ((.150, .070), (.215, .071)): mb.tube([(math.cos(TAU * k / 16) * R, math.sin(TAU * k / 16) * R, zz) for k in range(17)], .0022, I, seg=4)
        for a in (.6, 2.54, 3.74, 5.68): mb.tube([(math.cos(a) * q, math.sin(a) * q, zz) for q, zz in ((.052, .100), (.064, .128), (.0715, .160), (.0725, .200), (.056, .250), (.050, .274))], .0022, I, seg=4)
        with mb.at(T(0, 0, .232) @ rot(bail, 0, 0)):
            mb.tube([(.122 * math.cos(math.pi * k / 14), 0, .212 * math.sin(math.pi * k / 14)) for k in range(15)], .0032, I, seg=5); mb.tube([(-.030, 0, .2075), (-.015, 0, .212), (.015, 0, .212), (.030, 0, .2075)], [.007, .009, .009, .007], "wood_dark", seg=7)


def gas_lamp(mb):
    K = "iron_painted_black"
    mb.lathe([(.235, 0), (.235, .07), (.215, .09), (.200, .16), (.205, .18), (.185, .20)], K, seg=8, m=rot(0, 0, 22.5))
    with mb.at(rot(0, 0, 22.5)):
        for k in range(8):
            with mb.at(rot(0, 0, 45 * k + 22.5)): mb.loft([[(.150, -.045, .24), (.150, .045, .24), (.140, .040, .46), (.140, -.040, .46)], [(.163, -.030, .26), (.163, .030, .26), (.151, .026, .44), (.151, -.026, .44)]], K, close_sections=True, cap=True)
        mb.lathe([(.175, .20), (.168, .24), (.156, .46), (.168, .48), (.168, .51), (.130, .54), (.110, .60), (.112, .63)], K, seg=8)
    mb.lathe([(.090, .62), (.108, .64), (.112, .665), (.100, .69), (.082, .70)], K, seg=18)
    fluted(mb, [(.084, .69), (.080, 1.10), (.066, 2.36), (.064, 2.42)], K)
    for z, R in ((1.02, .100), (2.40, .086)): mb.lathe([(R * .8, z), (R, z + .012), (R * 1.04, z + .03), (R, z + .048), (R * .8, z + .06)], K, seg=18)
    mb.tube([(-.36, 0, 2.60), (-.05, 0, 2.60), (.05, 0, 2.60), (.36, 0, 2.60)], [.015, .020, .020, .015], K, seg=8)
    for s in (-1, 1): mb.sphere((s * .375, 0, 2.60), .030, K, seg=10, rings=7); mb.tube([(s * .055, 0, 2.47), (s * .12, 0, 2.49), (s * .17, 0, 2.53), (s * .19, 0, 2.588)], .009, K, seg=6)
    mb.lathe([(.062, 2.45), (.056, 2.80), (.060, 2.84), (.085, 2.86), (.085, 2.885), (.055, 2.90), (.060, 2.96), (.105, 3.02), (.115, 3.05), (.115, 3.065)], K, seg=16)
    zb, zt, wb, wt = 3.09, 3.52, .135, .215
    for k in range(4):
        with mb.at(rot(0, 0, 90 * k)):
            mb.quad([(-wb, -wb, zb), (wb, -wb, zb), (wt, -wt, zt), (-wt, -wt, zt)], "glass_grimy"); mb.cyl_between((wb, -wb, zb), (wt, -wt, zt), .011, K, seg=6)
            for w, z in ((wb, zb), (wt, zt)): mb.cyl_between((-w, -w, z), (w, -w, z), .011, K, seg=6)
            mb.tube([(.075, -.075, 3.04), (.12, -.12, 3.045), (.142, -.142, 3.07), (wb, -wb, zb)], .009, K, seg=6)
            mb.lathe([(.013, 0), (.016, .012), (.006, .024), (.010, .036), (0, .052)], K, seg=8, base=(wt + .012, -wt - .012, zt + .02))
    sq = lambda w, z: [(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)]
    mb.loft([sq(.225, zt), sq(.245, zt + .012), sq(.240, zt + .026), sq(.165, zt + .070), sq(.105, zt + .125), sq(.085, zt + .150)], K, close_sections=True, cap=True)
    mb.lathe([(.070, zt + .145), (.070, zt + .200), (.092, zt + .206), (.088, zt + .222), (.040, zt + .250), (.016, zt + .262), (.024, zt + .282), (.016, zt + .300), (0, zt + .325)], K, seg=14)
    mb.tube([(0, 0, 3.06), (0, 0, 3.17)], .008, "brass_tarnished", seg=6); mb.lathe([(.012, 3.17), (.024, 3.19), (.026, 3.25), (.014, 3.285), (0, 3.29)], "lamp_glow", seg=10)


def haven_post(mb):
    """The shaft is the harbour's; the lantern is a ship's stern light, brass gone brown, its hood painted against the salt."""
    K, B = "iron_painted_black", "brass_tarnished"; zb = 2.45
    mb.lathe([(.200, .30), (.205, .34), (.190, .37), (.165, .385), (.170, .41), (.150, .44), (.118, .50), (.108, .56), (.122, .58), (.122, .60), (.100, .62)], K, seg=20)
    fluted(mb, [(.098, .61), (.092, 1.0), (.078, 2.14), (.077, 2.18)], K, n=11)
    mb.lathe([(.076, 2.16), (.096, 2.18), (.100, 2.20), (.090, 2.22), (.072, 2.235), (.074, 2.30), (.100, 2.37), (.150, 2.41), (.165, 2.435), (.165, 2.455)], K, seg=20)
    for k in range(4): a = TAU * k / 4 + .785; mb.tube([(math.cos(a) * q, math.sin(a) * q, z) for q, z in ((.078, 2.22), (.125, 2.24), (.165, 2.30), (.180, 2.37), (.172, 2.43))], [.010, .011, .011, .010, .009], K, seg=6)
    mb.lathe([(.175, zb), (.212, zb + .008), (.216, zb + .030), (.204, zb + .040), (.204, zb + .070), (.214, zb + .078), (.210, zb + .090), (.120, zb + .092)], B, seg=24)
    R = lambda t: .200 + .040 * math.sin(math.pi * t * .55)
    mb.lathe([(R(t) - .010, zb + .088 + .50 * t) for t in (0, .25, .5, .75, 1)], "glass_grimy", seg=18, close_top=False, close_bottom=False)
    for k in range(6): a = TAU * k / 6 + .26; mb.tube([(math.cos(a) * (R(t) + .004), math.sin(a) * (R(t) + .004), zb + .080 + .52 * t) for t in (0, .25, .5, .75, 1)], .011, B, seg=6)
    for t in (.34, .68): mb.tube([(math.cos(TAU * k / 24) * (R(t) + .010), math.sin(TAU * k / 24) * (R(t) + .010), zb + .088 + .5 * t) for k in range(25)], .006, B, seg=5)
    mb.lathe([(.225, zb + .585), (.252, zb + .592), (.258, zb + .612), (.245, zb + .628)], B, seg=24)
    mb.lathe([(.250, zb + .620), (.292, zb + .626), (.296, zb + .640), (.225, zb + .690), (.150, zb + .735), (.105, zb + .790), (.092, zb + .815)], K, seg=24)
    for k in range(8): a = TAU * k / 8; mb.tube([(math.cos(a) * q, math.sin(a) * q, zb + z) for q, z in ((.292, .643), (.226, .692), (.151, .738), (.104, .792))], .006, K, seg=5)
    mb.lathe([(.088, zb + .805), (.088, zb + .860), (.118, zb + .866), (.114, zb + .884), (.050, zb + .915), (.020, zb + .925), (.020, zb + .945)], B, seg=18)
    mb.tube([(math.cos(TAU * k / 14) * .042, 0, zb + .985 + math.sin(TAU * k / 14) * .042) for k in range(15)], .009, B, seg=6)
    mb.lathe([(.060, zb + .092), (.064, zb + .150), (.030, zb + .175), (.030, zb + .200)], B, seg=14); mb.lathe([(.022, zb + .200), (.046, zb + .235), (.052, zb + .300), (.034, zb + .390), (0, zb + .440)], "lamp_glow", seg=12)


def votive_rack(mb):
    """Forged by the smith who made the boat irons: three trays on two bent legs, wax over everything, some burnt out."""
    K = "iron_painted_black"; r = mb.rng
    for s in (-1, 1):
        x = s * .60
        for d in (-1, 1): mb.tube([(x, d * .24, .012), (x, d * .20, .030), (x, d * .12, .16), (x, d * .035, .32), (x, 0, .42)], [.012, .013, .013, .012, .012], K, seg=6); mb.tube([(x, d * .24, .012), (x, d * .262, .020), (x, d * .268, .042), (x, d * .250, .054), (x, d * .236, .042)], [.012, .010, .009, .008, .008], K, seg=6)
        mb.tube([(x, 0, .40), (x, -.02, .62), (x, 0, .86), (x, .10, 1.10), (x, .125, 1.20)], [.013, .013, .013, .012, .011], K, seg=6)
        mb.tube([(x, .125, 1.19), (x + s * .015, .125, 1.25), (x + s * .055, .125, 1.28), (x + s * .085, .125, 1.25), (x + s * .070, .125, 1.215), (x + s * .045, .125, 1.225)], [.011, .010, .009, .008, .007, .007], K, seg=6)
        for z in (.42, .43): mb.lathe([(.020, 0), (.022, .006), (.022, .018), (.020, .024)], K, seg=8, base=(x, 0, z - .012))
    mb.tube([(-.60, 0, .36), (-.30, 0, .345), (0, 0, .34), (.30, 0, .345), (.60, 0, .36)], .010, K, seg=6)
    mb.tube([(-.60, .118, 1.17), (-.3, .118, 1.215), (0, .118, 1.23), (.3, .118, 1.215), (.60, .118, 1.17)], .009, K, seg=6); mb.tube([(0, .118, 1.22), (0, .118, 1.40)], .010, K, seg=6); mb.tube([(-.055, .118, 1.335), (.055, .118, 1.335)], .009, K, seg=6)
    for k in range(3):
        z = .70 + k * .20; y = -.12 + k * .12; w = .63; d = .058
        mb.loft([[(-w, y - d, z + .016), (-w, y - d, z - .016), (-w, y + d, z - .016), (-w, y + d, z + .016), (-w, y + d - .006, z + .016), (-w, y + d - .006, z - .006), (-w, y - d + .006, z - .006), (-w, y - d + .006, z + .016)],
                 [(w, y - d, z + .016), (w, y - d, z - .016), (w, y + d, z - .016), (w, y + d, z + .016), (w, y + d - .006, z + .016), (w, y + d - .006, z - .006), (w, y - d + .006, z - .006), (w, y - d + .006, z + .016)]], K, close_sections=True, cap=True)
        for s in (-1, 1): mb.tube([(s * .60, .0 if k < 2 else .10, z - .14), (s * .60, y * .6, z - .05), (s * .60, y, z - .016)], .008, K, seg=5)
        for i in range(8):
            x = -.525 + i * .15 + r.uniform(-.018, .018); yy = y + r.uniform(-.012, .012); R = r.choice((.016, .019, .023)); h = r.choice((.018, .035, .055, .080, .105, .130)); lit = h > .02 and r.random() > .2
            with mb.at(T(x, yy, z - .006) @ rot(r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(0, 360))):
                mb.lathe([(R * 1.9, 0), (R * 1.6, .004), (R * 1.08, .010), (R, .020 if h > .03 else .012), (R * .97, h), (R * .80, h + .003), (R * .55, h - .004), (0, h - .005)], "wax_candle", seg=10)
                for q in range(r.randrange(1, 4)):
                    if h > .03: a = r.uniform(0, TAU); L = r.uniform(.3, .85) * h; mb.tube([(math.cos(a) * R * .97, math.sin(a) * R * .97, h), (math.cos(a) * R * 1.04, math.sin(a) * R * 1.04, h - L * .5), (math.cos(a) * R * 1.03, math.sin(a) * R * 1.03, h - L)], [.003, .0035, .0055], "wax_candle", seg=5)
                mb.tube([(0, 0, h - .005), (.001, 0, h + .008)], .0014, "coal", seg=4)
                if lit: flame(mb, (0, 0, h + .003), r.uniform(.75, 1.0), seg=6)
        for i in range(7): a = r.uniform(-.55, .55); L = r.uniform(.02, .06); mb.tube([(a, y - d - .001, z + .014), (a, y - d - .004, z), (a + r.uniform(-.003, .003), y - d - .003, z - L)], [.005, .005, .003], "wax_candle", seg=5)


# ------------------------------------------------------------------ museum joinery
def book(mb, x, side, z, w, d, h, mid, lean=0.0, face=.44):
    """Spine rounded towards the reader, boards a little proud of the leaves."""
    s = side; y = lambda t: s * (face - t); a = w / 2
    sec = lambda zz: [(-a, y(d), zz), (-a, y(.010), zz), (-a * .62, y(.001), zz), (a * .62, y(.001), zz), (a, y(.010), zz), (a, y(d), zz)]
    with mb.at(T(x, 0, z) @ rot(0, lean, 0)):
        mb.loft([sec(0), sec(h)], mid, close_sections=True, cap=True)
        if w > .060:
            for q in (.16, .34, .66, .84): mb.loft([[(-a * 1.0, y(.0095), h * q - .003), (-a * .62, y(-.0025), h * q - .003), (a * .62, y(-.0025), h * q - .003), (a * 1.0, y(.0095), h * q - .003)], [(-a * 1.0, y(.0095), h * q + .003), (-a * .62, y(-.0025), h * q + .003), (a * .62, y(-.0025), h * q + .003), (a * 1.0, y(.0095), h * q + .003)]], mid)
        mb.box((0, y(d / 2 + .008), h + .0005), (w * .74, d * .86, .003), "burlap")


def bookcase(mb, ruined):
    """3.5 x 0.94 m, open on both sides: plinth, pilasters, moulded shelves, cornice."""
    r = mb.rng; W = "mahogany_rotten" if ruined else "mahogany"
    cloth = ("canvas_dark", "leather_worn", "burlap") if ruined else ("velvet_red", "leather_worn", "leather_worn", "clapboard_painted_green", "canvas_dark", "burlap")
    mb.boxmm((-1.70, -.42, 0), (1.70, .42, .10), W); moulding(mb, 1.70, .42, [(0, 0), (.050, 0), (.050, .075), (.036, .085), (.030, .100), (.014, .115), (0, .115)], W)
    mb.boxmm((-1.68, -.012, .1), (1.68, .012, 2.10), W)
    for x in (-1.66, 0, 1.66):
        mb.boxmm((x - .030, -.425, .10), (x + .030, .425, 2.10), W)
        for s in (-1, 1):  # reeded pilaster, its foot and cap
            mb.boxmm((x - .050, min(s * .425, s * .447), .10), (x + .050, max(s * .425, s * .447), .20), W); mb.boxmm((x - .050, min(s * .425, s * .447), 1.99), (x + .050, max(s * .425, s * .447), 2.10), W); mb.boxmm((x - .042, min(s * .420, s * .436), .20), (x + .042, max(s * .420, s * .436), 1.99), W)
            for q in (-.024, 0, .024): mb.tube([(x + q, s * .437, .215), (x + q, s * .437, 1.975)], .009, W, seg=6)
    if not ruined:
        moulding(mb, 1.69, .43, [(-.03, 2.09), (.012, 2.09), (.016, 2.115), (.030, 2.125), (.034, 2.150), (.062, 2.180), (.070, 2.186), (.070, 2.215), (.055, 2.225), (-.03, 2.225)], W); mb.boxmm((-1.67, -.41, 2.10), (1.67, .41, 2.20), W)
    else:
        for i in range(6):  # what is left of the top: boards, one of them gone
            if i != 4: mb.box((0, -.36 + i * .145, 2.12 + r.uniform(-.006, .006)), (3.42, .138, .035), W, m=rot(r.uniform(-1.5, 1.5), 0, r.uniform(-.4, .4)))
        moulding(mb, 1.69, .43, [(-.03, 2.09), (.012, 2.09), (.030, 2.125), (.034, 2.150), (-.03, 2.150)], W)
    lv = (.10, .60, 1.12, 1.62)
    for z in lv[1:]:
        for bay in (-1, 1):
            for s in (-1, 1):
                fell = ruined and z == 1.12 and bay == 1 and s == -1; m = T(bay * .83, s * .215, z) @ rot(0, 13 if fell else r.uniform(-.8, .8) if ruined else 0, 0)
                with mb.at(m if not fell else T(0, 0, -.16) @ m):
                    mb.box((0, 0, 0), (1.60, .405, .028), W); mb.loft([[(e, s * q, w) for q, w in ((.200, .017), (.212, .013), (.216, 0), (.212, -.013), (.200, -.017))] for e in (-.80, .80)], W, close_sections=True, cap=True)
    for z in lv:
        for bay in (-1, 1):
            for s in (-1, 1):
                if ruined and z == 1.12 and bay == 1 and s == -1: continue
                x = bay * .83 - .785; end = bay * .83 + .785; run = 0; Z = z + (.016 if z > .2 else 0); m = r.choice(cloth); hh = .3; dd = .24; ww = .05
                while x < end - .05:
                    if run <= 0: run = r.randrange(3, 9); m = r.choice(cloth); hh = r.uniform(.25, .41); dd = r.uniform(.19, .27); ww = r.uniform(.034, .075)  # sets stand together
                    run -= 1; w = ww * r.uniform(.85, 1.15); gone = r.random() < (.42 if ruined else .05)
                    if x + w > end: break
                    if gone and not ruined and x + .30 < end and r.random() < .6:  # three laid flat
                        zz = Z
                        for q in range(r.randrange(2, 5)): t = r.uniform(.03, .055); mb.box((x + .13 + r.uniform(-.01, .01), s * (.27 + r.uniform(-.02, .02)), zz + t / 2), (.24, .30, t), r.choice(cloth), m=rot(0, 0, r.uniform(-7, 7))); zz += t + .001
                        x += .28; run = 0; continue
                    if not gone: book(mb, x + w / 2, s, Z, w, dd, hh * r.uniform(.985, 1.01) if run else hh, m, lean=r.uniform(-11, 11) if ruined else (7 if run == 0 and r.random() < .25 else 0), face=.405 + r.uniform(-.018, .010))
                    x += w + (.012 if ruined else .0015)
                    if not ruined and run == 0 and r.random() < .3: x += .02
    if ruined:
        for i in range(14): h = r.uniform(.03, .06); mb.box((r.uniform(-1.6, 1.6), r.choice((-1, 1)) * r.uniform(.62, 1.05), h / 2 + .002), (.19, .27, h), r.choice(cloth + ("paper_aged",)), m=rot(0, r.uniform(-4, 4), r.uniform(0, 180)))
        mb.ico((-.9, 0, 2.14), .6, "ooze_black", subdiv=3, scale=(1.25, .72, .20), displace=.4, seed=6)
        mb.tube([(-.9, -.36, 2.14), (-.92, -.49, 1.9), (-.9, -.50, 1.2), (-.92, -.50, .6), (-.9, -.56, .04)], [.15, .09, .055, .06, .15], "ooze_black", seg=9)


def case_base(mb, w, d, b, W, ruined):
    """The cabinet under the glass: plinth, fielded panels all round, moulded top."""
    h, e = w / 2, d / 2; mb.boxmm((-h + .09, -e + .09, .02), (h - .09, e - .09, b - .04), W)
    moulding(mb, h - .055, e - .055, [(-.05, 0), (.055, 0), (.055, .085), (.045, .098), (.030, .104), (.022, .122), (0, .130), (-.05, .130)], W)
    for a, L, D, n in ((0, w, d, 4), (180, w, d, 4), (90, d, w, 2), (270, d, w, 2)):
        with mb.at(rot(0, 0, a)): panelled(mb, L - (.11 if n == 4 else .182), .125, b - .055, n, -D / 2 + .055, W, lost=(2,) if ruined and a == 0 else ())
    moulding(mb, h - .055, e - .055, [(-.06, b - .060), (.006, b - .060), (.014, b - .048), (.040, b - .034), (.055, b - .028), (.055, b - .008), (.047, b), (-.06, b)], W); mb.boxmm((-h + .06, -e + .06, b - .03), (h - .06, e - .06, b), W)
    if not ruined:
        for x in (-.72, .72): mb.lathe([(.014, 0), (.016, .003), (.010, .006), (0, .006)], "brass_tarnished", seg=10, base=(x, -e + .055, b - .095), m=rot(90, 0, 0))
        mb.box((0, -e + .052, b - .094), (.20, .006, .050), "brass_tarnished")


# ------------------------------------------------------------------ the car
def car(mb, wheel):
    """A touring car of the twenties, top up: 3.4 x 1.7 x 2.0 m, bonnet towards -y."""
    P, K, B, L = "car_paint_black", "iron_painted_black", "brass_tarnished", "leather_worn"; wb = 2.54; tr = .71; yf, yr = -wb / 2 - .35, wb / 2 - .35
    for y in (yf, yr):
        for s in (-1, 1): wheel(mb, (s * tr, y, .38))
        mb.cyl_between((-tr, y, .38), (tr, y, .38), .024, K, seg=8); mb.sphere((0, y, .38), .10 if y == yr else .04, K, seg=12, rings=8)
        mb.tube([(-.52, y, .43), (-.28, y, .53), (0, y, .57), (.28, y, .53), (.52, y, .43)], [.022, .026, .030, .026, .022], K, seg=6)  # the transverse spring
    for s in (-1, 1):
        mb.boxmm((min(s * .38, s * .45), yf - .16, .50), (max(s * .38, s * .45), yr + .45, .60), K)
        # wings: one crowned sheet from the nose over the wheel down to the running board
        def wing(pts):
            secs = []
            for i, (y, z) in enumerate(pts):
                a, c = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]; ty, tz = c[0] - a[0], c[1] - a[1]; q = math.hypot(ty, tz); ny, nz = -tz / q, ty / q
                if nz < -.05: ny, nz = -ny, -nz
                secs.append([(s * (tr + x), y + ny * u, z + nz * u) for x, u in ((-.115, -.030), (-.105, 0), (-.05, .022), (.02, .028), (.09, .020), (.135, 0), (.142, -.028))])
            mb.loft(secs if s < 0 else [q[::-1] for q in secs], P)
        arc = lambda y0, a0, a1, n: [(y0 - math.cos(math.radians(a0 + (a1 - a0) * i / n)) * .475, .38 + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * .475) for i in range(n + 1)]
        wing(arc(yf, 28, 128, 9) + [(yf + .44, .62), (yf + .56, .51), (yf + .66, .468)]); wing([(yr - .66, .468), (yr - .56, .52), (yr - .46, .64)] + arc(yr, 42, 172, 11))
        mb.boxmm((min(s * .60, s * .86), yf + .62, .435), (max(s * .60, s * .86), yr - .62, .460), K)
        for i in range(5): x = s * (.66 + i * .04); mb.boxmm((x - .006, yf + .66, .460), (x + .006, yr - .66, .464), "rubber")
        mb.loft([[(s * .44, y, .60), (s * .56, y, .53), (s * .605, y, .458)] for y in (yf + .42, yr - .42)], P)  # splash apron
    yrad = yf - .15
    def arch(w, z0, z1, y, n=9):  # radiator and bonnet share this outline
        c = z1 - .11; out = [(w, y, z0), (w, y, c - .1)]
        for i in range(n + 1): a = math.pi * i / n; out.append((math.copysign(abs(math.cos(a)) ** .62, math.cos(a)) * w, y, c + math.sin(a) ** .8 * (z1 - c)))
        return out + [(-w, y, c - .1), (-w, y, z0)]
    mb.loft([arch(.285, .60, 1.30, yrad - .040), arch(.298, .59, 1.315, yrad - .030), arch(.298, .59, 1.315, yrad + .045), arch(.280, .60, 1.30, yrad + .055)], K, close_sections=True, cap=True)
    ou, inn = arch(.280, .605, 1.295, yrad - .044), arch(.232, .66, 1.215, yrad - .044); mb.loft([ou, [(x, y - .012, z) for x, y, z in ou], [(x, y - .012, z) for x, y, z in inn], [(x, y + .004, z) for x, y, z in inn]], B, close_sections=True)
    mb.loft([[(x, yrad - .047, z) for x, _, z in inn], [(x, yrad - .042, z) for x, _, z in inn]], "coal", close_sections=True, cap=True)
    for i in range(13): x = -.205 + i * .0342; mb.boxmm((x - .0035, yrad - .054, .67), (x + .0035, yrad - .047, 1.195 - 1.1 * x * x), K)
    mb.lathe([(.030, 1.31), (.034, 1.325), (.034, 1.350), (.020, 1.362), (.012, 1.385), (0, 1.40)], B, seg=12, base=(0, yrad + .005, 0))
    mb.tube([(0, yrad - .06, .52), (0, yrad - .13, .50), (.05, yrad - .14, .50), (.05, yrad - .19, .50)], .010, K, seg=6)  # starting handle
    yc = yrad + .88; mb.loft([arch(.272, .62, 1.285, yrad + .05), arch(.286, .62, 1.300, yrad + .46), arch(.302, .62, 1.318, yc)], P, close_sections=True, cap=True)
    for y in (yrad + .058, yc - .01): mb.tube([(x * 1.012, y, .62 + (z - .62) * 1.006) for x, _, z in arch(.272 if y < yc - .1 else .302, .62, 1.285 if y < yc - .1 else 1.318, 0)], .006, P, seg=5)
    mb.tube([(0, yrad + .06, 1.288), (0, yc, 1.321)], .006, K, seg=5)
    for s in (-1, 1):
        for i in range(8): y = yrad + .20 + i * .062; mb.loft([[(s * .284, y, .78), (s * .284, y + .034, .78), (s * .292, y + .036, .985), (s * .292, y, .985)], [(s * .296, y + .004, .79), (s * .287, y + .034, .79), (s * .295, y + .036, .975), (s * .304, y + .004, .975)]], P, close_sections=True, cap=True)
        mb.box((s * .30, yrad + .46, .72), (.018, .05, .022), B)
    yw = yc + .34; grow = lambda t: [((x * (1 + 1.32 * t)), yc + (yw - yc) * t, .60 + (z - .60) * (1 + .015 * t)) for x, _, z in arch(.302, .60, 1.318, 0)]
    mb.loft([grow(t) for t in (0, .25, .55, .82, 1)], P, close_sections=True, cap=True)
    # the tub: outer skin, rolled rim, lining
    def tub(y, hw, top, z0=.60): t = .035; o = [(hw - .07, z0), (hw - .015, z0 + .10), (hw + .012, z0 + .32), (hw, top - .03), (hw - .004, top + .006), (hw - t, top + .006), (hw - t - .01, top - .03), (hw - t - .02, z0 + .12)]; return [(x, y, z) for x, z in o] + [(-x, y, z) for x, z in o[::-1]]
    mb.loft([tub(y, w, z) for y, w, z in ((yw - .01, .70, 1.27), (yw + .30, .715, 1.22), (yw + .85, .72, 1.23), (yw + 1.05, .72, 1.30), (yw + 1.35, .72, 1.24), (yr + .05, .72, 1.25), (yr + .30, .715, 1.34), (yr + .56, .69, 1.36), (yr + .70, .63, 1.35))], P, close_sections=True, cap=True)
    mb.loft([[(x * k, yr + .69 + q, z) for x in (-.625, -.30, .30, .625)] for k, q, z in ((.9, -.03, .62), (1, .02, .72), (1, .045, 1.0), (1, .015, 1.33), (1, -.02, 1.35))], P)
    for s in (-1, 1):
        for y0, y1 in ((yw + .36, yw + .82), (yw + 1.12, yr + .02)):
            X = lambda z: s * (.7225 + .012 * math.sin(max(0, min(1, (z - .7) / .5)) * math.pi)); mb.tube([(X(1.20), y0, 1.215), (X(.95), y0, .95), (X(.74), y0 + .02, .74), (X(.70), y0 + .06, .71), (X(.70), y1 - .06, .71), (X(.74), y1 - .02, .74), (X(.95), y1, .95), (X(1.20), y1, 1.215)], .005, P, seg=5)
            mb.tube([(s * .735, y0 + .05, 1.13), (s * .762, y0 + .055, 1.13), (s * .765, y0 + .13, 1.13)], .008, B, seg=6)
    def bench(y):
        n = 24; f = lambda i: .018 * abs(math.sin(math.pi * i / 3)) ** .6
        mb.loft([[(-.63 + 1.26 * i / n, y + a, z + (f(i) if u else 0)) for a, z, u in ((-.28, .92, 0), (-.29, 1.00, 0), (-.25, 1.04, 1), (.0, 1.05, 1), (.22, 1.02, 1), (.22, .92, 0))] for i in range(n + 1)], L, close_sections=True, cap=True)
        mb.loft([[(-.63 + 1.26 * i / n, y + a - (f(i) if u else 0), z) for a, z, u in ((.17, 1.02, 1), (.20, 1.20, 1), (.24, 1.42, 1), (.28, 1.455, 0), (.33, 1.42, 0), (.30, 1.02, 0))] for i in range(n + 1)], L, close_sections=True, cap=True)
    bench(yw + .72); bench(yr + .30); mb.boxmm((-.66, yw + .02, .62), (.66, yr + .62, .70), "rubber"); mb.boxmm((-.65, yw - .02, 1.10), (.65, yw + .02, 1.27), "wood_dark")
    mb.cyl_between((-.32, yw - .02, 1.05), (-.32, yw + .30, 1.36), .016, K, seg=8)
    with mb.at(T(-.32, yw + .31, 1.37) @ rot(-46, 0, 0)):
        mb.tube([(math.cos(TAU * k / 20) * .19, math.sin(TAU * k / 20) * .19, 0) for k in range(21)], .013, "wood_dark", seg=6); [mb.tube([(0, 0, -.02), (math.cos(a) * .185, math.sin(a) * .185, 0)], .009, K, seg=5) for a in (.5, 2.07, 3.64, 5.21)]
    # windscreen in two leaves
    for s in (-1, 1): mb.cyl_between((s * .60, yw - .02, 1.24), (s * .60, yw + .02, 1.90), .012, B, seg=6); mb.tube([(s * .60, yw - .01, 1.60), (s * .42, yc + .02, 1.27)], .007, B, seg=5)
    for z in (1.29, 1.585, 1.60, 1.885): yy = yw - .02 + .04 * (z - 1.24) / .66; mb.cyl_between((-.60, yy, z), (.60, yy, z), .008, B, seg=6)
    for a, b in ((1.29, 1.585), (1.60, 1.885)): ya, yb = (yw - .02 + .04 * (q - 1.24) / .66 for q in (a, b)); mb.quad([(-.595, ya, a), (.595, ya, a), (.595, yb, b), (-.595, yb, b)], "glass_grimy")
    # the top: oilcloth over four bows, sagging between them
    bows = (yw - .04, yw + .82, yr + .10, yr + .66); y1 = bows[-1]; secs = []
    def roof(y):
        i = max(k for k in range(3) if bows[k] <= y + 1e-6); t = (y - bows[i]) / (bows[i + 1] - bows[i]); z = 1.985 - .020 * math.sin(math.pi * t) + .012 * fbm3((y, 0, 0), 3., 2) - (.02 if y < bows[0] + .02 else 0)
        edge = 1.86 + .012 * math.sin(y * 9); return [(-.752, y, edge), (-.750, y, 1.925), (-.725, y, z - .012), (-.64, y, z + .012), (-.35, y, z + .034), (0, y, z + .042), (.35, y, z + .034), (.64, y, z + .012), (.725, y, z - .012), (.750, y, 1.925), (.752, y, edge)]
    n = 16; secs = [roof(bows[0] + (y1 - bows[0]) * i / n) for i in range(n + 1)]; mb.loft(secs, L)
    top = secs[-1]; low = [(x * .84, yr + .73, 1.33) for x, _, _ in top]; mb.loft([[(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + .035 * math.sin(math.pi * t), (a[2] + (b[2] - a[2]) * t) if 0 < i < 10 else a[2] + (b[2] - a[2]) * t) for i, (a, b) in enumerate(zip(top, low))] for t in (0, .2, .45, .75, 1)], L)
    mb.loft([[(x * .994, y - .003, z - .004) for x, y, z in secs[0]], [(x * .985, y + .01, z - .055 if 1 < i < 9 else z) for i, (x, y, z) in enumerate(secs[0])]], L)
    for i, y in enumerate(bows):
        for s in (-1, 1): mb.tube([(s * .735, (yw + .95 if i < 2 else yr + .32), 1.27), (s * .742, y * .5 + (yw + .95 if i < 2 else yr + .32) * .5, 1.60), (s * .738, y + (.03 if i == 0 else -.02 if i == 3 else 0), 1.90)], .012, "wood_dark", seg=6)
    for s in (-1, 1):  # head lamps, side lamps, straps to the frame
        x = s * .40; y = yrad - .03; mb.tube([(s * .36, y + .10, .60), (s * .40, y + .02, .74), (x, y, .92)], .014, K, seg=6)
        mb.lathe([(0, -.13), (.035, -.125), (.075, -.09), (.098, -.03), (.105, .02), (.105, .035)], K, seg=18, base=(x, y - .02, 1.02), m=rot(90, 0, 0)); mb.lathe([(.100, .030), (.113, .032), (.113, .048), (.098, .052)], B, seg=18, base=(x, y - .02, 1.02), m=rot(90, 0, 0), close_top=False, close_bottom=False); mb.lathe([(.099, .044), (.060, .056), (0, .062)], "glass_grimy", seg=18, base=(x, y - .02, 1.02), m=rot(90, 0, 0), close_bottom=False)
        mb.lathe([(.034, 0), (.040, .01), (.036, .075), (.044, .080), (.020, .105), (.012, .125), (0, .13)], K, seg=10, base=(s * .56, yc + .16, 1.23))
        mb.socket(f"socket_headlamp_{'l' if s < 0 else 'r'}", (s * .42, yrad - .2, 1.15))
    mb.box((0, yrad - .075, .64), (.30, .008, .11), "clapboard_painted_green", m=rot(4, 0, 0))
