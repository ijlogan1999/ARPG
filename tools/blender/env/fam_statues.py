"""fam_statues.py - what a mason, an armourer and an organ builder made: busts and a seated king carved from finished people
(sculpt.py -> figures.npz), a suit of plate, the pulpit, the organ front and the altar. Same ids, sizes and sockets as before."""
import math, os
import bmesh
import numpy as np
from mathutils import Vector
from common import fbm3, rot, S, T
from joinery import board, hewn, layers, own, skin
from kit import piece
TAU = 6.283185; FIG = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures.npz"))


def pair(name, build, fam="Museum", **kw):
    for ruined in (False, True):
        def _mk(ruined=ruined):
            @piece(name + ("_Ruin" if ruined else ""), fam, **kw)
            def _(mb): build(mb, ruined)
        _mk()


def figure(mb, name, mid, keep=None):
    V, F = FIG[name + "|V"], FIG[name + "|F"]; F = F if keep is None else F[keep(V)[F].all(1)]; bm = mb.bm; P = {int(i): bm.verts.new(mb.xf @ Vector(V[i].tolist())) for i in np.unique(F)}; fs = set()
    for t in F:
        try: fs.add(bm.faces.new([P[int(i)] for i in t]))
        except ValueError: pass
    if keep is not None: fs |= set(bmesh.ops.holes_fill(bm, edges=list({e for f in fs for e in f.edges if e.is_boundary}), sides=0)["faces"])
    mb._finish(None, mid, fs)


def turned(mb, prof, mid, sides=8, base=(0, 0, 0), a0=None):
    """A moulded post with flat sides."""
    a0 = math.pi / sides if a0 is None else a0; k = 1 / math.cos(math.pi / sides); mb.loft([[(base[0] + r * k * math.cos(a0 + TAU * i / sides), base[1] + r * k * math.sin(a0 + TAU * i / sides), base[2] + z) for i in range(sides)] for r, z in prof], mid, close_sections=True, cap=True)


def square(mb, prof, mid, c=(0, 0)): mb.loft([[(c[0] + x * a, c[1] + y * b, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in prof], mid, close_sections=True, cap=True)


def ooze(mb, c, r, runs, seed):
    """It lies over the thing like a wet cloth: a lumpy crown with a sagging rim, and runs that start wide inside it."""
    n, rows = 28, []
    wob = lambda a, k: 1 + .16 * math.sin(3 * a + seed) + .10 * math.sin(5 * a + seed * 2.3 + k) + .06 * math.sin(9 * a - seed)
    for q, w, z in ((0, .14, .355), (1, .34, .34), (2, .62, .26), (3, .90, .10), (4, 1.06, -.12), (5, 1.10, -.32), (6, 1.02, -.46), (7, .86, -.44), (8, .5, -.30)):
        rows.append([(c[0] + r * w * wob(TAU * i / n, q * .2) * math.cos(TAU * i / n), c[1] + r * w * wob(TAU * i / n, q * .2) * math.sin(TAU * i / n), c[2] + r * (z + (.05 * math.sin(4 * TAU * i / n + q) - .30 * max(0, math.sin(4 * TAU * i / n + seed)) * (q in (5, 6, 7))))) for i in range(n)])
    mb.loft(rows[::-1], "ooze_black", close_sections=True, cap=True)
    for P, w in runs: mb.tube(P, [w[0] * 1.5] + list(w[1:]), "ooze_black", seg=12)


# ------------------------------------------------------------------ stone
def bust(mb, ruined):
    """A benefactor of 1880 in marble, the shoulders cut away as busts are, on a column of worn stone."""
    st, col = ("plaster_stained", "stone_carved") if ruined else ("plaster_white", "stone_carved")
    square(mb, [(.30, .30, 0), (.30, .30, .09), (.285, .285, .11), (.25, .25, .12)], col); turned(mb, [(.235, .12), (.245, .145), (.235, .17), (.200, .19), (.195, .21), (.208, .23), (.185, .26), (.172, .60), (.165, .94), (.185, .955), (.185, .975), (.205, 1.0), (.240, 1.04)], col, 20); square(mb, [(.25, .25, 1.04), (.27, .27, 1.055), (.27, .27, 1.12), (.262, .262, 1.13)], col)
    mb.boxmm((-.15, -.278, 1.062), (.15, -.268, 1.112), "brass_tarnished")
    def head():
        turned(mb, [(.105, 0), (.108, .02), (.085, .035), (.062, .06), (.058, .09), (.085, .12), (.095, .14)], st, 18)
        with mb.at(T(0, .015, -1.235 + .02) ): figure(mb, "bust", st)
    if not ruined:
        with mb.at(T(0, 0, 1.13)): head()
        return
    with mb.at(T(.62, -.42, .135) @ rot(82, 18, 34) @ T(0, 0, -.30)): figure_low(mb, st)
    ooze(mb, (0, 0, 1.15), .24, [([(x, y, 1.16), (x * 1.5, y * 1.5, 1.0), (x * 1.3, y * 1.3, .5), (x * 1.6, y * 1.6, .03)], [.07, .05, .035, .09]) for x, y in ((.2, -.1), (-.12, -.22), (.05, .24))], 14)


def figure_low(mb, st):
    with mb.at(T(0, .015, -1.235)): figure(mb, "bust", st)


pair("PR_Museum_Bust", bust)


def statue(mb, ruined):
    """A drowned king on his throne, in granite. Nobody at the museum could say from where."""
    st = "stone_carved"; pl = "stone_carved" if ruined else "stone_carved"
    square(mb, [(.75, .95, 0), (.75, .95, .12), (.70, .90, .16), (.68, .88, .40), (.72, .92, .45), (.72, .92, .55)], pl)
    with mb.at(T(0, .42, .55)):
        hewn(mb, (.50, .40), (.48, .38), 0, .74, st, 3, rough=.012); 
        with mb.at(T(0, .34, 0)): hewn(mb, (.54, .13), (.40, .10), .02, 1.72, st, 5, rough=.012)
        for s in (-1, 1): hewn(mb, (.095, .42), (.085, .40), .70, 1.02, st, 7 + s, shift=(s * .50, -.05), rough=.008)
    for s in (-1, 1): turned(mb, [(.050, 1.60), (.070, 1.66), (.085, 1.74), (.070, 1.83), (.030, 1.88)], st, 10, (s * .34, .76, .60))
    k = 1.55; cut = (lambda V: V[:, 2] < 1.475) if ruined else None
    with mb.at(T(0, .20, .55 - .7055 * k + .02) @ S(k)): figure(mb, "king", st, cut)
    H = Vector((0, .20 - .02 * k, .55 + (1.70 - .7055) * k))
    if not ruined:  # a plain crown, its points worn down
        n = 22; R = .118 * k; rows = []
        for a, z in ((1.0, -.060), (1.06, -.056), (1.08, 0), (1.10, .040), (1.0, .040), (.96, -.02)): rows.append([(H.x + math.cos(TAU * i / n) * R * a * .88, H.y + math.sin(TAU * i / n) * R * a * 1.08, H.z + z * k + (.035 * (i % 2) * (z > .03))) for i in range(n)])
        mb.loft(rows, st, close_sections=True, cap=False); return
    with mb.at(T(1.05, -.80, .16) @ rot(78, 20, 40) @ T(0, 0, -.16) @ S(k) @ T(0, 0, -1.475)): figure(mb, "king", st, lambda V: V[:, 2] > 1.475)
    ooze(mb, (0, .20, 1.66), .30, [([(.10, .02, 1.75), (.14, -.18, 1.45), (.18, -.42, 1.20), (.22, -.62, 1.05), (.22, -.70, .5)], [.12, .09, .08, .07, .12])], 4)


pair("PR_Museum_Statue", statue, cls="large_prop")


# ------------------------------------------------------------------ plate
def shell(mb, secs, mid, a=(-180, 180), n=18, ridge=0.):
    """Lame of plate round an axis: secs = (centre, half width x, half depth y). ridge: a keel down the front."""
    closed = a[1] - a[0] >= 359; m = n if closed else n + 1; rows = []
    for c, w, d in secs:
        row = []
        for i in range(m): t = math.radians(a[0] + (a[1] - a[0]) * i / n); f = math.sin(t), -math.cos(t); row.append((c[0] + w * f[0], c[1] + d * f[1] - ridge * d * math.exp(-(t / .22) ** 2), c[2]))
        rows.append(row)
    mb.loft(rows, mid, close_sections=closed, cap=closed)


def limb(mb, P, prof, mid, seg=12):
    """Plate that follows a limb: prof = (way along it 0..1, radius)."""
    P = [Vector(p) for p in P]; L = [0]; [L.append(L[-1] + (P[i] - P[i - 1]).length) for i in range(1, len(P))]
    def at(t):
        t *= L[-1]
        for i in range(1, len(P)):
            if t <= L[i] + 1e-9: return P[i - 1].lerp(P[i], (t - L[i - 1]) / (L[i] - L[i - 1]))
        return P[-1]
    mb.tube([at(t) for t, _ in prof], [r for _, r in prof], mid, seg=seg)


def armour(mb, ruined):
    """Plate of about 1500 on a stand: roped edges, a keeled breast, a close helm with its visor down. Nobody has been in it for a long time."""
    st, dk = ("iron_rusted", "iron_rusted") if ruined else ("iron_steel", "iron_painted_black"); wood = "mahogany_rotten" if ruined else "mahogany"; br = "brass_tarnished"
    square(mb, [(.42, .36, 0), (.42, .36, .05), (.39, .33, .07), (.39, .33, .12), (.41, .35, .14)], wood); m = T(.1, .1, 0) @ rot(0, 9, 0) if ruined else T(0, 0, 0)
    with mb.at(m):
        mb.cyl((0, .02, .1), .035, 1.5, wood, seg=8)
        for s in (-1, 1):
            x = s * .115; limb(mb, [(x, .01, .20), (x * 1.06, .015, .56), (x, .0, .60), (x * .92, .0, 1.02)], [(0, .050), (.02, .056), (.10, .048), (.28, .066), (.40, .060), (.435, .056), (.44, .070), (.455, .072), (.47, .068), (.50, .074), (.53, .068), (.545, .072), (.56, .060), (.75, .084), (.96, .092), (1, .088)], st, 14)
            mb.ico((x * 1.04, -.050, .585), .052, st, subdiv=2, scale=(1, .62, 1.05)); mb.ico((x + s * .072, .0, .585), .040, st, subdiv=2, scale=(.35, 1.1, 1))  # knee and its wing
            rows = []  # the foot: lames down to a blunt toe
            for y, w, h in ((.075, .036, .060), (.03, .046, .085), (-.03, .048, .072), (-.09, .054, .052), (-.15, .056, .040), (-.19, .042, .030), (-.205, .020, .020)): rows.append([(x + s * .10 * max(0, -y) + w * math.cos(q), y, .145 + max(0, h * math.sin(q)) if math.sin(q) >= 0 else .142) for q in [TAU * i / 12 for i in range(12)]])
            mb.loft(rows, st, close_sections=True, cap=True)
            for k in range(3): z = .965 - k * .040; shell(mb, [((x * 1.22, -.012, z + .045), .092 - .004 * k, .118 - .004 * k), ((x * 1.24, -.014, z - .004), .100 - .006 * k, .126 - .005 * k)], st, (-72, 72), 8)  # tassets
            if ruined and s > 0: continue
            A = [(s * .235, .0, 1.455), (s * .292, .015, 1.20), (s * .285, -.10, 1.00)]
            limb(mb, A, [(0, .058), (.30, .056), (.46, .050), (.50, .060), (.545, .064), (.59, .060), (.63, .050), (.70, .058), (.93, .042), (.97, .052), (1, .055)], st, 12); mb.ico((s * .305, .045, 1.20), .044, st, subdiv=2, scale=(.8, .8, 1))
            for k in range(4):  # pauldron: four lames over the shoulder
                R = .108 - .006 * k; c = Vector((s * (.205 + .022 * k), .0, 1.500 - .036 * k)); rows = []
                for q in (0, .5, 1): rr = R * (.55 + .45 * q) if k == 0 else R * (.94 + .08 * q); zz = c.z + (.050 * (1 - q) if k == 0 else .020) - .038 * q; rows.append([(c.x + s * rr * math.cos(g) * .92, c.y + rr * math.sin(g) * 1.12, zz - .012 * abs(math.sin(g))) for g in [math.radians(-105 + 210 * i / 12) for i in range(13)]])
                mb.loft(rows, st)
            h = Vector((s * .282, -.125, .955)); mb.ico(h, .046, st, subdiv=2, scale=(.70, 1.0, 1.0))  # closed gauntlet
            for k in range(4): mb.tube([h + Vector((s * .008, -.020 + .020 * k - .012, .012)), h + Vector((-s * .020, -.024 + .020 * k - .014, -.036)), h + Vector((-s * .042, -.018 + .020 * k - .012, -.022))], [.0125, .0120, .0095], dk, seg=6)
        shell(mb, [((0, .0, 1.045), .158, .118), ((0, 0, 1.075), .150, .110), ((0, -.004, 1.12), .162, .122), ((0, -.012, 1.24), .192, .148), ((0, -.012, 1.36), .200, .150), ((0, .0, 1.46), .176, .122), ((0, .006, 1.52), .120, .094), ((0, .006, 1.545), .088, .082)], st, n=26, ridge=.13)
        for k in range(3): z = 1.045 - .036 * k; shell(mb, [((0, 0, z + .006), .160 + .010 * k, .120 + .009 * k), ((0, 0, z - .036), .176 + .010 * k, .134 + .009 * k)], st, n=24)  # the skirt of lames
        shell(mb, [((0, 0, 1.058), .160, .119), ((0, 0, 1.086), .156, .116)], "leather_worn", n=24); mb.boxmm((-.022, -.140, 1.056), (.022, -.124, 1.088), br)
        for s in (-1, 1): mb.tube([(s * .10, -.108, 1.505), (s * .135, -.125, 1.43), (s * .185, -.085, 1.36)], [.006] * 3, br, seg=5)
        if not ruined: helm(mb, (0, .0, 1.545), st, dk, br)
        else: ooze(mb, (0, 0, 1.60), .17, [([(.10, -.10, 1.56), (.16, -.24, 1.3), (.14, -.22, .9), (.20, -.30, .2)], [.09, .06, .05, .08])], 15)
    if ruined:
        with mb.at(T(-.60, -.60, .10) @ rot(74, 10, -30) @ T(0, 0, -.12)): helm(mb, (0, 0, 0), st, dk, "iron_rusted")
        halberd(mb, T(.62, -1.15, .035) @ rot(0, 0, 78) @ rot(0, 90, 0), wood, st)
    else: halberd(mb, T(-.375, -.215, .14), wood, st)


def helm(mb, o, st, dk, br):
    ox, oy, z0 = o; shell(mb, [((ox, oy, z0 - .012), .098, .100), ((ox, oy, z0 + .02), .078, .084), ((ox, oy - .004, z0 + .055), .080, .094), ((ox, oy, z0 + .11), .092, .108), ((ox, oy + .004, z0 + .17), .098, .114), ((ox, oy + .006, z0 + .225), .088, .104), ((ox, oy + .008, z0 + .262), .058, .074), ((ox, oy + .008, z0 + .278), .020, .034)], st, n=24)
    rows = []  # visor drawn out to a blunt snout
    for z, w, d in ((.035, .070, .090), (.065, .088, .125), (.095, .096, .158), (.125, .099, .136), (.146, .101, .122)): rows.append([(ox + w * math.sin(q), oy - (.004 + d * math.cos(q) ** 1.0), z0 + z - .010 * math.cos(q)) for q in [math.radians(-84 + 14 * i) for i in range(13)]])
    mb.loft(rows, st); rows = []
    for z, w, d in ((.160, .103, .121), (.200, .100, .118), (.214, .094, .110)): rows.append([(ox + w * math.sin(q), oy - (.0 + d * math.cos(q)), z0 + z) for q in [math.radians(-84 + 14 * i) for i in range(13)]])
    mb.loft(rows, st); rows = []
    for z in (.144, .162): rows.append([(ox + .0995 * math.sin(q), oy - (.0 + .1165 * math.cos(q)), z0 + z) for q in [math.radians(-80 + 16 * i) for i in range(11)]])
    mb.loft(rows, "coal")  # the slit
    for s in (-1, 1): mb.cyl_between((ox + s * .094, oy, z0 + .165), (ox + s * .112, oy, z0 + .165), .013, br, seg=10)
    for s in (-1, 1):
        for k in range(4): mb.boxmm((ox + s * (.026 + .012 * k) - .003, oy - .150 + .010 * k, z0 + .072), (ox + s * (.026 + .012 * k) + .003, oy - .142 + .012 * k, z0 + .090), "coal")
    P = [(ox, oy - .108 + .02 * 0, z0 + .205), (ox, oy - .078, z0 + .255), (ox, oy + .0, z0 + .290), (ox, oy + .075, z0 + .262), (ox, oy + .112, z0 + .19)]; mb.tube(P, [.004, .009, .012, .009, .004], st, seg=6)  # the comb


def halberd(mb, m, wood, st):
    with mb.at(m):
        turned(mb, [(.016, 0), (.017, .04), (.0165, 1.0), (.016, 2.02)], wood, 8); turned(mb, [(.022, 1.70), (.022, 2.06), (.018, 2.08)], st, 8)
        for y0, y1, P in ((-.006, .006, [(-.018, 1.86), (-.12, 1.82), (-.215, 1.74), (-.235, 1.88), (-.215, 2.02), (-.12, 1.97), (-.018, 1.985)]), (-.005, .005, [(.018, 1.965), (.10, 1.945), (.165, 1.885), (.105, 1.90), (.018, 1.89)])): mb.poly_prism(P[::1], y0, y1, st, plane="XZ")
        mb.loft([[(w, 0, z), (0, -t, z), (-w, 0, z), (0, t, z)] for w, t, z in ((.014, .010, 2.06), (.024, .009, 2.12), (.018, .007, 2.30), (.001, .001, 2.48))], st, close_sections=True, cap=True)


pair("PR_Museum_Armour", armour)


# ------------------------------------------------------------------ church
def moulding(mb, pts, prof, mid):
    """prof (out, up) swept along a closed outline seen from above."""
    n = len(pts); O = []
    for i in range(n): a, b, c = (Vector(pts[(i + k) % n]) for k in (-1, 0, 1)); e, f = (b - a).normalized(), (c - b).normalized(); p, q = Vector((e.y, -e.x)), Vector((f.y, -f.x)); m = (p + q).normalized(); O.append(m / m.dot(p))
    mb.loft([[(pts[i][0] + O[i].x * o, pts[i][1] + O[i].y * o, z) for i in range(n)] for o, z in prof], mid, close_sections=True, cap=True)


@piece("EN_Church_Pulpit", "Church", cls="prop", snap=2, pivot="bottom_centre", note="2 x 2 m, octagonal tub on a stem, stair")
def _(mb):
    w = "wood_dark"; c = (-.12, .22, 0); turned(mb, [(.40, 0), (.40, .07), (.36, .10), (.34, .16), (.22, .22), (.185, .27), (.165, .32), (.150, .70), (.165, 1.02), (.20, 1.06), (.20, 1.10), (.17, 1.13)], w, 8, c)
    turned(mb, [(.17, 1.12), (.24, 1.17), (.40, 1.25), (.58, 1.33), (.66, 1.36), (.68, 1.40), (.66, 1.44)], w, 8, c); R = .64; k = 1 / math.cos(math.pi / 8); A = [math.pi / 8 + TAU * i / 8 for i in range(8)]; at = lambda a, r, z: Vector((c[0] + r * k * math.cos(a), c[1] + r * k * math.sin(a), z))
    turned(mb, [(R - .06, 1.42), (R - .05, 1.47)], w, 8, c)
    for i in range(8):
        a, b = A[i], A[(i + 1) % 8]; mid_ = a + math.pi / 8; n = Vector((math.cos(mid_), math.sin(mid_), 0))
        if i == 7: continue  # the way in, from the stair
        p, q = at(a, R, 0), at(b, R, 0); e = (q - p).normalized(); L = (q - p).length; up = Vector((0, 0, 1))
        board(mb, at(a, R - .02, 1.44), at(a, R - .02, 2.36), .075, .055, n, w)  # corner post
        board(mb, p + up * 1.505, q + up * 1.505, .13, .036, n, w); board(mb, p + up * 2.30, q + up * 2.30, .12, .036, n, w)
        m = p + e * L / 2 - n * .022; board(mb, m + up * 1.50, m + up * 2.32, L - .05, .014, n, w)
        for z0, z1 in ((1.58, 2.23),):  # a pointed arch laid on the panel
            hw = L / 2 - .075; P = [p + e * (L / 2 + x) + up * z - n * .002 for x, z in [(-hw, z0), (-hw, z1 - .26)] + [(-hw * max(math.cos(t), 0) ** .8, z1 - .26 + .24 * math.sin(t)) for t in (.35, .7, 1.05, 1.4, 1.571)]]; Q = [p + e * (L / 2 + hw * max(math.cos(t), 0) ** .8) + up * (z1 - .26 + .24 * math.sin(t)) - n * .002 for t in (1.4, 1.05, .7, .35)] + [p + e * (L / 2 + hw) + up * z - n * .002 for z in (z1 - .26, z0)]; mb.tube(P + Q, .0125, w, seg=6)
    for i in range(7): a, b = A[i], A[i + 1]; n = Vector((math.cos(a + math.pi / 8), math.sin(a + math.pi / 8), 0)); board(mb, at(a, R + .02, 2.385), at(b, R + .02, 2.385), .15, .040, (0, 0, 1), w); board(mb, at(a, R + .035, 2.345), at(b, R + .035, 2.345), .05, .035, n, w)
    with mb.at(T(c[0], c[1] - R + .04, 2.52) @ rot(24, 0, 0)): board(mb, (-.30, 0, 0), (.30, 0, 0), .40, .028, (0, 0, 1), w); board(mb, (-.30, -.20, .022), (.30, -.20, .022), .020, .034, (0, 0, 1), w)
    mb.tube([(c[0], c[1] - R + .10, 2.36), (c[0], c[1] - R + .06, 2.50)], [.030, .024], w, seg=8)
    for i in range(6): z = (i + 1) * .235; board(mb, (.44, -.96 + i * .205, z - .02), (.98, -.96 + i * .205, z - .02), .27, .036, (0, 0, 1), w); board(mb, (.47, -.86 + i * .205 - .205, z - .13), (.95, -.86 + i * .205 - .205, z - .13), .20, .018, (0, -1, 0), w)
    for x in (.455, .965): board(mb, (x, -1.06, .06), (x, .24, 1.42), .26, .034, (1, 0, 0), w)
    for y, z in ((-1.0, 0), (.22, 1.38)): turned(mb, [(.042, z), (.042, z + .86), (.052, z + .88), (.052, z + .91), (.030, z + .94), (.036, z + .98), (.012, z + 1.02)], w, 8, (.965, y, 0))
    board(mb, (.965, -1.0, .86), (.965, .22, 2.18), .062, .046, (1, 0, 0), w)
    for i in range(5): y = -.80 + i * .204; z = .06 + (y + 1.06) * 1.046; turned(mb, [(.013, z), (.018, z + .25), (.011, z + .45), (.014, z + .90)], w, 6, (.965, y, 0))
    mb.socket("socket_sermon_book", (c[0], c[1] - R + .04, 2.56))


@piece("EN_Church_OrganPipes", "Church", cls="prop", snap=2, pivot="edge", note="4 m wide organ pipe front, 6 m tall")
def _(mb):
    w = "wood_dark"; mt = "pewter"; mb.boxmm((-1.95, .16, 0), (1.95, 1.0, 2.0), w)
    mb.boxmm((-1.90, .45, 2.0), (1.90, .98, 3.55), w)  # the wind chest behind the pipes
    X = [-1.95, -1.17, -.39, .39, 1.17, 1.95]
    for x in X: board(mb, (x, .12, .12), (x, .12, 1.88), .11, .07, (0, -1, 0), w)
    for z, h in ((.10, .20), (1.90, .14), (.98, .09)): board(mb, (-2.0, .115, z), (2.0, .115, z), h, .06, (0, -1, 0), w)
    for a, b in zip(X[:-1], X[1:]):
        for z0, z1 in ((.24, .90), (1.06, 1.80)): m = (a + b) / 2; hw = (b - a) / 2 - .10; board(mb, (m, .140, z0 + .02), (m, .140, z1 - .02), 2 * hw, .030, (0, -1, 0), w)
    for y0, y1, z0, z1 in ((.0, .9, 2.0, 2.05), (.03, .9, 2.05, 2.10)): mb.boxmm((-2.0, y0, z0), (2.0, y1, z1), w)
    def pipe(x, y, R, h, z=2.12):  # foot, mouth with its lips, body, open top
        f = .34 + R * .8; mb.lathe([(R * .28, z), (R, z + f), (R * 1.01, z + f + .01), (R, z + f + .02), (R, z + h), (R * 1.03, z + h + .004), (R * .92, z + h + .004), (R * .88, z + h - .10)], mt, seg=12, base=(x, y, 0), close_top=False)
        a = R * .72; mb.boxmm((x - a, y - R - .004, z + f), (x + a, y - R * .80, z + f + a * .62), "coal"); mb.poly_prism([(x - a, z + f + a * .60), (x + a, z + f + a * .60), (x, z + f + a * 3.4)], y - R - .006, y - R * .85, mt, plane="XZ"); mb.poly_prism([(x - a, z + f + .004), (x, z + f - a * 2.4), (x + a, z + f + .004)], y - R - .006, y - R * .80, mt, plane="XZ")
    def tower(cx, n, R, hs):
        for i in range(n): t = (i - (n - 1) / 2); pipe(cx + t * 2.06 * R, .30 - .20 * math.cos(t / max(n - 1, 1) * math.pi) + .02, R, hs[abs(int(t)) if n % 2 else int(abs(t) - .5)])
    tower(0, 5, .098, (3.40, 3.12, 2.86)); tower(-1.66, 3, .088, (2.75, 2.50)); tower(1.66, 3, .088, (2.75, 2.50))
    for s in (-1, 1):
        for i in range(6): pipe(s * (.64 + i * .124), .24, .056, 1.95 - .13 * i if i < 4 else 1.56 + .13 * (i - 3))
        for x in (.545, 1.365): board(mb, (s * x, .22, 2.10), (s * x, .22, 4.55 if x > 1 else 5.25), .075, .10, (0, -1, 0), w)
        board(mb, (s * 1.94, .24, 2.10), (s * 1.94, .24, 4.70), .085, .16, (0, -1, 0), w)
    def cap(cx, hw, z):  # the crown over a tower: a moulded cornice and three points
        for q, (o, h0, h1) in enumerate(((.0, 0, .10), (.03, .10, .15), (.06, .15, .20))): mb.boxmm((cx - hw - o, .08 - o, z + h0), (cx + hw + o, .60, z + h1), w)
        for t, h in ((-1, .24), (0, .42), (1, .24)): turned(mb, [(.040, z + .20), (.046, z + .24), (.026, z + .27), (.034, z + .20 + h * .5), (.004, z + .20 + h)], w, 6, (cx + t * hw * .86, .14, 0))
    cap(0, .545, 5.30); cap(-1.655, .29, 4.72); cap(1.655, .29, 4.72)
    for s in (-1, 1): P = [(s * (.58 + .76 * t), .20, 4.72 - .85 * math.sin(t * math.pi * .5) + .25 * t * t) for t in [i / 10 for i in range(11)]]; mb.tube(P, [.045 - .015 * i / 10 for i in range(11)], w, seg=8)


@piece("EN_Church_Altar", "Church", cls="prop", snap=2, pivot="bottom_centre", note="4 x 2 m footprint incl. step; candle sockets on the mensa")
def _(mb):
    st = "stone_carved"; r = mb.rng; mb.boxmm((-1.96, -.96, 0), (1.96, .96, .185), st)  # behind the joints
    for i, (a, b) in enumerate(((-2.0, -.72), (-.71, .66), (.67, 2.0))): hewn(mb, ((b - a) / 2, 1.0), ((b - a) / 2, 1.0), 0, .2, st, 11 + i, shift=((a + b) / 2, 0), cell=.24, rough=.008, bevel=.03, chips=.05)
    hewn(mb, (1.52, .44), (1.52, .44), .2, .36, st, 21, cell=.24, rough=.006, bevel=.03, chips=.04); hewn(mb, (1.42, .36), (1.42, .36), .34, 1.12, st, 22, cell=.24, rough=.006, bevel=.03, chips=.03); hewn(mb, (1.75, .62), (1.75, .62), 1.10, 1.27, st, 23, cell=.20, rough=.006, bevel=.03, chips=.06)
    for x in (-1.36, -.70, .70, 1.36): turned(mb, [(.085, .36), (.085, .41), (.055, .45), (.050, .98), (.075, 1.03), (.09, 1.10)], st, 10, (x, -.42, 0))
    n = 56; rows = []  # the cloth: over the edge in shallow folds
    for y, z, f in ((.40, 1.278, 0), (-.40, 1.278, 0), (-.615, 1.279, 0), (-.640, 1.262, .2), (-.646, 1.15, .6), (-.648, .98, 1), (-.650, .80, 1.2)): rows.append([(-1.06 + 2.12 * i / n, y - f * (.012 + .012 * math.sin(i * .83) + .007 * math.sin(i * 1.9 + 1)), z - (f > 1.1) * .012 * math.sin(i * .41)) for i in range(n + 1)])
    mb.loft(rows, "linen_cotton")
    for x in (-1.2, -.6, .6, 1.2): mb.lathe([(.085, 0), (.088, .012), (.060, .030), (.030, .045), (.018, .070), (.026, .10), (.016, .13), (.014, .24), (.024, .28), (.014, .31), (.030, .345), (.055, .365), (.055, .38), (.018, .385)], "brass_tarnished", seg=12, base=(x, .2, 1.27)); mb.lathe([(.021, 0), (.021, .10), (.024, .125), (.017, .15), (.004, .153)], "wax_candle", seg=8, base=(x, .2, 1.64)); mb.socket(f"socket_candle_{x:+.1f}".replace(".", "_"), (x, .2, 1.85))
    turned(mb, [(.10, 1.27), (.10, 1.29), (.06, 1.32), (.026, 1.36), (.034, 1.39), (.018, 1.43)], "brass_tarnished", 8, (0, .33, 0))
    mb.tube([(0, .33, 1.42), (0, .33, 2.02)], [.017, .014], "brass_tarnished", seg=8); mb.tube([(-.21, .33, 1.79), (.21, .33, 1.79)], [.014, .014], "brass_tarnished", seg=8)
    for p in ((0, .33, 2.03), (-.22, .33, 1.79), (.22, .33, 1.79)): mb.ico(p, .026, "brass_tarnished", subdiv=2)


# ------------------------------------------------------------------ what fills the rooms
def picture(mb, x, z, w, h, side, tilt=0., broken=False):
    """A gilt frame with a hollow and a raised edge. side: 0 the coast, 1 the benefactor."""
    layers(mb); U = lambda u, v: ((side + .03 + .94 * u) / 2, .03 + .94 * v)
    with mb.at(T(x, -.04, z) @ rot(0, tilt, 0)):
        rows = [[(sx * (w / 2 + o), y, sz * (h / 2 + o)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for o, y in ((.105, .035), (.110, -.030), (.095, -.050), (.075, -.046), (.055, -.016), (.030, -.020), (.018, -.036), (.004, -.030), (-.004, .0))]; mb.loft(rows, "mahogany_rotten" if broken else "gilt", close_sections=True, cap=False)
        def canvas(P): P = P if P[0][0] < P[1][0] or len(P) != 4 else P; skin_quad(mb, [(a, b, c) for a, b, c in P], [U(a / w + .5, c / h + .5) for a, b, c in P])
        if not broken: canvas([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)])
        else: canvas([(-w / 2, 0, -h / 2), (w * .15, 0, -h / 2), (-w * .1, -.02, h * .2), (-w / 2, 0, h / 2)]); canvas([(w / 2, 0, -h * .2), (w / 2, 0, h / 2), (w * .1, 0, h / 2), (w * .28, -.12, -h * .15)])


def skin_quad(mb, P, uv):
    bm = mb.bm; f = bm.faces.new([bm.verts.new(mb.xf @ Vector(p)) for p in P]); own(mb, f, uv); mb._finish(None, "paintings", {f})


def curtain(mb, s, z0=.12, z1=3.56):
    """Velvet drawn aside and caught by a cord; it hangs in deep folds."""
    n = 26; rows = []
    for k in range(13):
        t = k / 12; z = z1 + (z0 - z1) * t; tie = math.exp(-((t - .60) / .13) ** 2); w = .44 * (1 - .52 * tie); a = .046 * (1 - .45 * tie); rows.append([(s * (.80 + .10 * tie + w * i / n), -.105 - a * math.sin(i / n * 5.5 * TAU + .6 * math.sin(t * 5)) - .012 * math.sin(i * 2.1), z) for i in range(n + 1)])
    mb.loft(rows if s > 0 else [r[::-1] for r in rows], "velvet_red"); mb.tube([(s * .88, -.05, 1.52), (s * .98, -.175, 1.47), (s * 1.10, -.05, 1.53)], [.014] * 3, "gilt", seg=6)


@piece("PR_Museum_Clock", "Museum")
def _(mb):
    w = "mahogany"
    square(mb, [(.36, .24, 0), (.36, .24, .10), (.345, .225, .13), (.33, .21, .14), (.33, .21, .58), (.345, .225, .60), (.36, .24, .63), (.33, .21, .66), (.25, .17, .70), (.25, .17, 1.84), (.29, .20, 1.88), (.34, .225, 1.92), (.34, .225, 2.50), (.36, .24, 2.53), (.385, .26, 2.58), (.385, .26, 2.60)], w)
    n = 14; P = [(-.36, 2.60)] + [(.36 * math.cos(math.pi - math.pi * i / n) * (1 - .55 * math.sin(math.pi * i / n) ** 6), 2.62 + .20 * math.sin(math.pi * i / n) ** 1.5) for i in range(1, n)] + [(.36, 2.60)]; mb.poly_prism(P[::-1], -.22, .18, w, plane="XZ")
    for x in (-.30, 0, .30): turned(mb, [(.026, 2.60), (.026, 2.64 + .19 * (x == 0)), (.036, 2.67 + .19 * (x == 0)), (.022, 2.71 + .19 * (x == 0)), (.003, 2.78 + .19 * (x == 0))], "brass_tarnished", 8, (x, -.10, 0))
    for s in (-1, 1): turned(mb, [(.028, 1.93), (.028, 1.97), (.018, 1.99), (.021, 2.2), (.017, 2.43), (.028, 2.46), (.028, 2.50)], w, 10, (s * .325, -.232, 0))
    m = T(0, -.226, 2.21) @ rot(90, 0, 0); mb.lathe([(.262, -.004), (.270, .010), (.262, .022), (.246, .024), (.238, .010)], "brass_tarnished", seg=36, m=m, close_top=False); mb.cyl((0, 0, 0), .242, .008, "paper_aged", seg=36, m=m)
    for i in range(12): a = TAU * i / 12; mb.box((.200 * math.sin(a), -.2365, 2.21 + .200 * math.cos(a)), (.010 if i % 3 else .016, .003, .042 if i % 3 else .056), "coal", m=rot(0, math.degrees(a), 0))
    for a, l, w_ in ((math.radians(312), .125, .013), (math.radians(47), .185, .009)): d = Vector((math.sin(a), 0, math.cos(a))); q = Vector((math.cos(a), 0, -math.sin(a))); o = Vector((0, -.241, 2.21)); mb.loft([[o - d * .03 - q * w_ * .4, o - d * .03 + q * w_ * .4], [o + d * l * .7 - q * w_, o + d * l * .7 + q * w_], [o + d * l - q * .001, o + d * l + q * .001]], "coal")
    mb.boxmm((-.185, -.171, .80), (.185, -.166, 1.76), "coal")  # the case behind the pendulum
    for a, b in (((-.215, -.186, .76), (-.175, -.166, 1.80)), ((.175, -.186, .76), (.215, -.166, 1.80)), ((-.215, -.186, 1.76), (.215, -.166, 1.80)), ((-.215, -.186, .76), (.215, -.166, .80))): mb.boxmm(a, b, w)
    mb.boxmm((-.006, -.180, 1.0), (.006, -.174, 1.76), "brass_tarnished"); mb.lathe([(.002, 0), (.060, .004), (.082, .010), (.060, .016), (.002, .020)], "brass_tarnished", seg=24, m=T(0, -.170, .98) @ rot(90, 0, 0))
    for s in (-1, 1): mb.cyl((s * .10, -.178, 1.18 + .16 * s), .026, .20, "brass_tarnished", seg=12)
    mb.poly_prism([(-.24, .16), (.24, .16), (.24, .54), (-.24, .54)], -.222, -.208, w, plane="XZ")


@piece("PR_Museum_Globe", "Museum")
def _(mb):
    w, br = "mahogany", "brass_tarnished"
    for i in range(3):
        a = TAU * i / 3 + .5; d = Vector((math.cos(a), math.sin(a), 0)); mb.tube([d * .05 + Vector((0, 0, .30)), d * .16 + Vector((0, 0, .27)), d * .26 + Vector((0, 0, .12)), d * .33 + Vector((0, 0, .03)), d * .38 + Vector((0, 0, .035))], [.040, .034, .026, .024, .030], w, seg=8)
        q = d * .30; turned(mb, [(.020, .16), (.026, .24), (.016, .30), (.030, .52), (.018, .70), (.026, .98), (.030, 1.0)], w, 8, (d.x * .455, d.y * .455, 0)); mb.tube([q + Vector((0, 0, .08)), Vector((d.x * .42, d.y * .42, .13)), Vector((d.x * .455, d.y * .455, .18))], [.022, .020, .020], w, seg=8)
    turned(mb, [(.05, .22), (.065, .30), (.04, .36), (.028, .44), (.05, .50), (.030, .56)], w, 12)
    mb.lathe([(.435, .985), (.520, .985), (.530, 1.0), (.520, 1.018), (.435, 1.018), (.435, .985)], w, seg=36, close_top=False, close_bottom=False)  # the horizon ring
    with mb.at(T(0, 0, 1.02) @ rot(0, 23, 0)):
        n, m = 32, 18; R = .405; at = lambda i, j: Vector((math.cos(TAU * i / n) * math.sin(math.pi * j / m), math.sin(TAU * i / n) * math.sin(math.pi * j / m), -math.cos(math.pi * j / m))) * R
        skin(mb, [[at(i, max(j, .02) if j < m else m - .02) for i in range(n)] for j in range(m + 1)], [[(i / n, j / m) for i in range(n + 1)] for j in range(m + 1)], "globe")
        mb.tube([(0, .428 * math.sin(t), .428 * math.cos(t)) for t in [math.pi * i / 24 for i in range(25)]], .010, br, seg=6)
        for z in (-.43, .43): mb.ico((0, 0, z), .020, br, subdiv=2)


def telescope(mb, ruined):
    """A refractor of the eighties: three draws, a finder, a wooden tripod with brass feet."""
    br, w = ("iron_rusted", "mahogany_rotten") if ruined else ("brass_tarnished", "mahogany")
    with mb.at(T(0, 0, .12) @ rot(78, 0, 20) if ruined else T(0, 0, 0)):
        for i in range(3):
            a = i * TAU / 3 + .5; d = Vector((math.cos(a), math.sin(a), 0)); q = Vector((-d.y, d.x, 0)); top = Vector((0, 0, 1.12)); ft = d * .50
            for s in (-1, 1): board(mb, top + d * .05 + q * s * .040, ft * .62 + Vector((0, 0, .44)) + q * s * .024, .034, .020, q, w)
            board(mb, ft * .50 + Vector((0, 0, .58)), ft * .97 + Vector((0, 0, .06)), .036, .024, q, w); mb.tube([ft * .95 + Vector((0, 0, .09)), ft], [.022, .006], br, seg=8); mb.ico(ft * .60 + Vector((0, 0, .47)), .030, br, subdiv=2, scale=(1, 1, .8)); mb.cyl_between(ft * .55 + Vector((0, 0, .50)), Vector((0, 0, .50)), .006, br, seg=6)
        turned(mb, [(.075, 1.08), (.080, 1.12), (.050, 1.15), (.030, 1.18), (.034, 1.24)], br, 16); d = Vector((0, -.871, .490)); c = Vector((0, 0, 1.32)); up = Vector((0, .49, .871))
        L = [(-.66, .012), (-.655, .030), (-.63, .034), (-.61, .026), (-.60, .030), (-.42, .030), (-.415, .038), (-.40, .041), (-.385, .038), (-.20, .038), (-.195, .048), (-.17, .052), (-.15, .048), (.60, .052), (.605, .062), (.63, .066), (.65, .062), (.84, .064), (.85, .072), (.87, .072), (.875, .062)]
        mb.tube([c + d * t for t, _ in L], [r for _, r in L], br, seg=18); mb.cyl_between(c + d * .868, c + d * .8765, .058, "coal", seg=18)
        mb.tube([c + up * .085 + d * t for t in (-.30, -.29, -.05, .06, .07)], [.012, .016, .013, .018, .018], br, seg=10); [mb.cyl_between(c + d * t, c + d * t + up * .085, .006, br, seg=6) for t in (-.24, .0)]; mb.cyl_between(c - d * .30 + Vector((.03, 0, 0)), c - d * .30 + Vector((.075, 0, 0)), .016, br, seg=10)
        for s in (-1, 1): mb.tube([(s * .03, 0, 1.20), (s * .066, 0, 1.25), (s * .066, 0, 1.33)], [.010, .011, .015], br, seg=8)


pair("PR_Museum_Telescope", telescope)


def plant(mb, ruined):
    """A parlour palm in a brass tub: arched ribs, each with its row of narrow leaves."""
    r = mb.rng; tub = "iron_rusted" if ruined else "brass_tarnished"; leaf = "leaf_dead" if ruined else "leaf_dark"
    mb.lathe([(.24, 0), (.27, .02), (.26, .05), (.31, .14), (.345, .28), (.34, .38), (.36, .42), (.39, .45), (.395, .475), (.38, .49), (.33, .485), (.32, .44)], tub, seg=28, close_top=False)
    for s in (-1, 1): mb.tube([(s * .345, -.05, .33), (s * .41, -.045, .33), (s * .42, 0, .30), (s * .41, .045, .33), (s * .345, .05, .33)], .010, tub, seg=6)
    mb.ico((0, 0, .425), .325, "mud", subdiv=3, scale=(1, 1, .10), displace=.25, seed=3)
    for i in range(3): a = i * 2.1; mb.tube([(.05 * math.cos(a), .05 * math.sin(a), .42), (.07 * math.cos(a), .07 * math.sin(a), .62 + .10 * i), (.075 * math.cos(a), .075 * math.sin(a), .72 + .12 * i)], [.026, .021, .015], "bark", seg=7)
    for i in range(9 if ruined else 15):
        a = i * 2.4 + r.uniform(-.2, .2); L = r.uniform(.75, 1.10); up = r.uniform(.05, .35) if ruined else r.uniform(.45, 1.15); d = Vector((math.cos(a), math.sin(a), 0)); q = Vector((-d.y, d.x, 0)); o = d * .07 + Vector((0, 0, .66 + .10 * (i % 3)))
        P = [o + d * (L * t * (.55 + .30 * (1 - up))) + Vector((0, 0, L * (up * t * 1.10 - (1.25 if ruined else .85) * t ** 2.4))) for t in [k / 11 for k in range(12)]]; P = [Vector((p.x, p.y, max(p.z, .07))) for p in P]; mb.tube(P, [.008 - .006 * k / 11 for k in range(12)], leaf, seg=4)
        for k in range(2, 12):
            for h in (0, .5):
                if k == 11 and h: continue
                p = P[k].lerp(P[min(k + 1, 11)], h); t = (k + h) / 11; f = (P[min(k + 1, 11)] - P[k - 1]).normalized(); l = .27 * L * math.sin(math.pi * min(.98, .16 + .74 * t)) ** .8
                for s in (-1, 1):
                    if ruined and r.random() < .35: continue
                    e = (q * s * .80 + f * .60).normalized(); n = f.cross(e).normalized() * s; g = Vector((0, 0, -1)); w = .012; A, B, C = p, p + e * l * .55 + g * l * .10, p + e * l + g * l * (.42 if not ruined else .75); C.z, B.z = max(C.z, .02), max(B.z, .03); mb.loft([[A - f * .003, A + f * .003], [B - f * w, B + f * w], [C - f * .001, C + f * .001]], leaf)


pair("PR_Museum_Plant", plant)
