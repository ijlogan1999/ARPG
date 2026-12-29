"""made2.py - the last of the simple props: the museum's two stairs, whole and fallen, the net pile, the rowboat, salted herring. Called by fam_props, fam_props2 and fam_museum."""
import math
from mathutils import Vector
from common import fbm3, rot, T
from joinery import board, hewn, rope, skin
from made import fielded, moulding
TAU = 2 * math.pi; ST = "stone_carved"


# ------------------------------------------------------------------ joinery and masonry of a stair
def turned(mb, p, h, mid, k=1.0, seg=9):
    """A vase baluster on a square foot; it reaches h above p."""
    x, y, z = p; a = .044 * k; mb.boxmm((x - a, y - a, z - .05), (x + a, y + a, z + .060), mid); mb.boxmm((x - a, y - a, z + h - .055), (x + a, y + a, z + h), mid)
    mb.lathe([(q * k, .055 + (h - .105) * t) for q, t in ((.030, 0), (.040, .03), (.040, .06), (.022, .10), (.030, .16), (.050, .28), (.053, .36), (.040, .52), (.024, .72), (.021, .84), (.036, .88), (.036, .91), (.026, .94), (.032, 1))], mid, seg=seg, base=(x, y, z), close_top=False, close_bottom=False)


def rail(mb, pts, mid, k=1.0, wob=0.0):
    """A moulded handrail along a path; its sides stay upright."""
    P = [Vector(p) for p in pts]; secs = []
    sec = [(-.028, -.030), (.028, -.030), (.032, -.012), (.046, -.004), (.050, .014), (.042, .034), (.022, .046), (-.022, .046), (-.042, .034), (-.050, .014), (-.046, -.004), (-.032, -.012)]
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); f = Vector((d.x, d.y, 0)).normalized(); s = Vector((-f.y, f.x, 0)); u = d.normalized().cross(s) * -1; u = u if u.z > 0 else -u; secs.append([p + s * (a * k) + u * (b * k) + Vector((0, 0, wob * fbm3(p, 1.3, 2))) for a, b in sec])
    mb.loft(secs, mid, close_sections=True, cap=True)


def tread(mb, x0, x1, y0, y1, z, t, mid, nose=.030, ends=None):
    """A step's flat with a rounded nose, front to -y; ends: how far each corner of a broken end is short."""
    pr = [(y1, z - t), (y0 + .004, z - t), (y0 - nose * .75, z - t * .90), (y0 - nose, z - t * .5), (y0 - nose * .75, z - t * .10), (y0, z), ((y0 + y1) / 2, z), (y1, z)]
    e = ends or [0] * len(pr); mb.loft([[(x0, y, q) for y, q in pr], [(x1 - e[i], y, q) for i, (y, q) in enumerate(pr)]], mid, close_sections=True, cap=True)


def newel(mb, x, y, z0, h, mid, cap=None, w=.22):
    """A square pier: plinth, a fielded panel to each side, moulded cap."""
    mb.boxmm((x - w + .03, y - w + .03, z0), (x + w - .03, y + w - .03, z0 + h - .05), mid)
    moulding(mb, w - .03, w - .03, [(-.03, z0), (.050, z0), (.050, z0 + .13), (.038, z0 + .15), (.018, z0 + .165), (.010, z0 + .19), (-.03, z0 + .19)], mid, c=(x, y))
    moulding(mb, w - .03, w - .03, [(-.05, z0 + h - .15), (.008, z0 + h - .15), (.014, z0 + h - .12), (.040, z0 + h - .085), (.062, z0 + h - .075), (.062, z0 + h - .025), (.050, z0 + h), (-.05, z0 + h)], cap or mid, c=(x, y)); mb.boxmm((x - w + .076, y - w + .076, z0 + h - .06), (x + w - .076, y + w - .076, z0 + h + .003), cap or mid)
    for a in range(4):
        with mb.at(T(x, y, 0) @ rot(0, 0, 90 * a)): fielded(mb, -w + .055, w - .055, z0 + .22, z0 + h - .18, -w + .012, mid); [mb.boxmm((min(s * (w - .03), s * (w - .058)), -w + .010, z0 + .18), (max(s * (w - .03), s * (w - .058)), -w + .032, z0 + h - .14), mid) for s in (-1, 1)]


def globe(mb, x, y, z, lit=True):
    """A gas globe in a brass gallery."""
    mb.lathe([(.10, 0), (.10, .012), (.070, .022), (.034, .045), (.030, .085), (.060, .105), (.095, .118), (.100, .150), (.088, .150), (.084, .125)], "brass_tarnished", seg=20, base=(x, y, z), close_top=False)
    if lit: mb.lathe([(.078, .13), (.150, .17), (.205, .25), (.222, .345), (.205, .44), (.150, .52), (.075, .562)], "lamp_glow", seg=24, base=(x, y, z)); mb.lathe([(.080, .555), (.084, .570), (.050, .585), (.030, .60), (.034, .625), (.012, .650), (0, .665)], "brass_tarnished", seg=16, base=(x, y, z))


def curb(mb, x0, x1, y0, y1, f, top, mid):
    """The closed string beside the steps: a wall under the slope f(y), moulded along its top."""
    sec = lambda y: [(x0, y, 0), (x1, y, 0), (x1, y, f(y) + top - .10), (x1 + .015, y, f(y) + top - .085), (x1 + .035, y, f(y) + top - .055), (x1 + .035, y, f(y) + top - .012), (x1 + .022, y, f(y) + top), (x0 - .022, y, f(y) + top), (x0 - .035, y, f(y) + top - .012), (x0 - .035, y, f(y) + top - .055), (x0 - .015, y, f(y) + top - .085), (x0, y, f(y) + top - .10)]
    n = max(2, round((y1 - y0) / .7)); mb.loft([sec(y0 + (y1 - y0) * i / n) for i in range(n + 1)], mid, close_sections=True, cap=True)


def runner(mb, path, hw, mid="velvet_red", edge="burlap", torn=0):
    """A carpet along (y, z) points: field and a woven border; torn: raggedness of the far end."""
    r = mb.rng; nx = 9 if torn else 3
    for x0, x1, m, up, n in ((-hw, hw, mid, 0, nx), (-hw + .035, -hw + .085, edge, .004, 1), (hw - .085, hw - .035, edge, .004, 1)):
        secs = []
        for i, (y, z) in enumerate(path):
            a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]; ty, tz = b[0] - a[0], b[1] - a[1]; q = math.hypot(ty, tz); k = up / q
            secs.append([(x0 + (x1 - x0) * j / n, y - tz * k + (torn * (r.random() - .8) if torn and i == len(path) - 1 else 0), z + ty * k) for j in range(n + 1)])
        mb.loft(secs, m)


def carpet_path(n, y0, run, rise, up=.012, nose=.030):
    p = [(y0 - nose - up, 0.006)]
    for i in range(n): y, z = y0 + i * run, (i + 1) * rise; p += [(y - .006 - up, z - .075), (y - nose - up, z - .040), (y - nose - up * .8, z - .006), (y - nose * .4, z + up)]; p.append((y + run - .02 - up, z + up)) if i < n - 1 else None
    return p


def grand_stair(mb):
    n, y0, run, rise = 14, -3.6, .42, .20; top, back = n * rise, y0 + n * run; f = lambda y: rise + (y - y0) * rise / run
    for i in range(n):
        y, z = y0 + i * run, (i + 1) * rise; mb.boxmm((-2.32, y, 0), (2.32, y + run + .01, z - .045), ST); tread(mb, -2.33, 2.33, y, y + run + .01, z, .048, ST)
    runner(mb, carpet_path(n, y0, run, rise) + [(back + .3, top + .014), (3.7, top + .014)], 1.3)
    for i in range(1, n):
        y, z = y0 + i * run - .026, i * rise + .024; mb.cyl_between((-1.36, y, z), (1.36, y, z), .010, "brass_tarnished", seg=7)
        for s in (-1, 1): mb.sphere((s * 1.375, y, z), .019, "brass_tarnished", seg=8, rings=6); mb.boxmm((min(s * 1.325, s * 1.345), y, z - .016), (max(s * 1.325, s * 1.345), y + .03, z + .016), "brass_tarnished")
    # the landing: a block with fielded sides under a cornice, a balustrade where it is open
    mb.boxmm((-3.54, back + .06, 0), (3.54, 3.7, top - .02), ST); mb.boxmm((-3.6, back + .005, top - .04), (3.6, 3.7, top + .001), "museum_marble")
    for s in (-1, 1):
        mb.boxmm((min(s * 2.60, s * 3.6), back, 0), (max(s * 2.60, s * 3.6), back + .10, .22), ST); mb.boxmm((min(s * 3.5, s * 3.6), back, 0), (max(s * 3.5, s * 3.6), 3.7, .22), ST)
        for z0, z1 in ((.30, 1.30), (1.40, 2.42)):
            fielded(mb, min(s * 2.74, s * 3.42), max(s * 2.74, s * 3.42), z0, z1, back + .035, ST)
            with mb.at(rot(0, 0, 90 * s)): fielded(mb, *sorted((s * (back + .16), s * 3.60)), z0, z1, -3.565, ST)
        c = [(0, 2.50), (.02, 2.52), (.05, 2.60), (.09, 2.65), (.11, 2.655), (.11, top), (-.08, top), (-.08, 2.50)]
        mb.loft([[(s * 2.60, back + .06 - o, z) for o, z in c], [(s * (3.54 + o), back + .06 - o, z) for o, z in c], [(s * (3.54 + o), 3.7, z) for o, z in c]], ST, close_sections=True, cap=True)
        X = s * 2.45; curb(mb, *sorted((s * 2.31, s * 2.59)), -3.50, back + .10, f, .10, ST)
        for i in range(27): y = -3.22 + i * (back - .16 + 3.22) / 26; turned(mb, (X, y, f(y) + .10), .70, ST, .92)
        # panels in the string's outer face, cut to the slope
        for a, b in ((-2.35, -1.05), (-.90, .50), (.65, 2.05)):
            q = lambda i, d: [(s * (2.59 + d), a + i, .30 + i), (s * (2.59 + d), b - i, .30 + i), (s * (2.59 + d), b - i, f(b - i) - .20 - i * 1.3), (s * (2.59 + d), a + i, f(a + i) - .20 - i * 1.3)]
            if f(a) > .62: mb.loft([q(0, -.004), q(0, .016), q(.022, .022), q(.045, .008), q(.060, -.004)], ST, close_sections=True)
        newel(mb, X, -3.72, 0, 1.16, ST); globe(mb, X, -3.72, 1.16); newel(mb, X, back + .20, top - .02, 1.05, ST); mb.lathe([(.10, 0), (.10, .02), (.05, .05), (.085, .10), (.105, .17), (.085, .24), (.03, .28), (0, .30)], ST, seg=16, base=(X, back + .20, top + 1.03))
        zr = .10 + .70 + .03; rail(mb, [(X, -3.54, f(-3.54) + zr), (X, -3.2, f(-3.2) + zr), (X, 0, f(0) + zr), (X, back - .1, f(back - .1) + zr + .01), (X, back + .02, top + .92)], "mahogany")
        mb.boxmm((min(X, s * 3.54), back + .13, top), (max(X, s * 3.54), back + .27, top + .07), ST); mb.boxmm((min(s * 3.40, s * 3.54), back + .13, top), (max(s * 3.40, s * 3.54), 3.7, top + .07), ST)
        for x, y in [(s * (2.80 + .19 * i), back + .20) for i in range(4)] + [(s * 3.47, back + .42 + .19 * i) for i in range(6)]: turned(mb, (x, y, top + .07), .78, ST, .92, seg=8)
        rail(mb, [(s * 2.64, back + .20, top + .88), (s * 3.44, back + .20, top + .88)], "mahogany"); rail(mb, [(s * 3.47, back + .17, top + .88), (s * 3.47, 3.68, top + .88)], "mahogany")


def plank(mb, L, w, t, mid, j0=0., j1=0., n=6):
    """A length of timber along x in the current frame, splintered at its ends."""
    r = mb.rng; ys = [w * (i / n - .5) for i in range(n + 1)]; ring = [(y, -t / 2) for y in ys] + [(y, t / 2) for y in ys[::-1]]; A = [r.uniform(0, j0) for _ in ys]; B = [r.uniform(0, j1) for _ in ys]; A, B = A + A[::-1], B + B[::-1]
    mb.loft([[(A[i], y, z) for i, (y, z) in enumerate(ring)], [(L * .5, y, z) for y, z in ring], [(L - B[i], y, z) for i, (y, z) in enumerate(ring)]], mid, close_sections=True, cap=True)


def masonry(mb, x0, x1, y0, y1, H, seed):
    """What is left standing of a wall: courses of squared stone, the upper ones broken away."""
    r = mb.rng; c = 0; z = 0
    while z < H - .05:
        h = min(r.uniform(.30, .42), H - z); x = x0 - (.25 if c % 2 else 0); t = z / H
        while x < x1 - .02:
            w = r.uniform(.55, .85); a, b = max(x, x0), min(x + w, x1); x += w
            if b - a < .12: continue
            if t > .35 and r.random() < (t - .30) * .85: continue
            f = y0 + r.uniform(0, .05) + max(0, t - .3) * r.uniform(0, .55); g = (b - a) / 2 - .006, (y1 - f) / 2
            hewn(mb, g, g, z, z + h - .008, ST if r.random() < .65 else "stone_worn", seed + c * 7 + round(a * 10), shift=((a + b) / 2, (f + y1) / 2), cell=.26, bevel=.035, rough=.012, chips=.10 + .10 * t)
        z += h; c += 1


def grand_stair_ruin(mb):
    r = mb.rng; y0, run, rise = -3.6, .42, .20; f = lambda y: rise + (y - y0) * rise / run
    for i in range(4):  # the first steps stand, each broken off further in
        y, z = y0 + i * run, (i + 1) * rise; e = [r.uniform(.0, .22) for _ in range(8)]; x1 = 2.45 - i * .55; mb.loft([[(-2.32, y, 0), (-2.32, y + run + .01, 0), (-2.32, y + run + .01, z - .045), (-2.32, y, z - .045)], [(x1 - r.uniform(0, .12), y, 0), (x1 - r.uniform(0, .1), y + run + .01, 0), (x1 - r.uniform(.1, .3), y + run + .01, z - .045), (x1 - r.uniform(.05, .2), y, z - .045)]], ST, close_sections=True, cap=True)
        tread(mb, -2.33, x1, y, y + run + .01, z, .048, ST, ends=e)
    curb(mb, -2.59, -2.31, -3.50, -1.95, f, .10, ST); newel(mb, -2.45, -3.72, 0, 1.16, ST); globe(mb, -2.45, -3.72, 1.16, lit=False); mb.lathe([(.078, .13), (.150, .17), (.198, .235)], "glass_broken", seg=14, base=(-2.45, -3.72, 1.16), close_top=False, close_bottom=False)
    for i in range(6):
        y = -3.22 + i * .22
        if i in (2,): turned(mb, (-2.45, y, f(y) + .02), .14, ST, .92)
        else: turned(mb, (-2.45, y, f(y) + .10), .70, ST, .92)
    rail(mb, [(-2.45, y, f(y) + .83) for y in (-3.54, -3.1, -2.6, -2.0, -1.86)], "mahogany_rotten")
    masonry(mb, -3.6, -.6, 2.6, 3.7, 2.8, 3); masonry(mb, 1.4, 3.6, 2.9, 3.7, 2.2, 41)
    # the rest lies in a heap: a bed of small rubble, and everything else bedded in it
    def H(x, y): d = math.hypot(x / 3.15, (y - .55) / 2.45); return max(0, 1 - d) ** .8 * 1.35 * (.75 + .55 * fbm3((x, y, 0), .9, 3, (4, 1, 2)) + .25) if d < 1 else 0
    g = 44; rows = []
    for k in range(19): t = k / 18; rows.append([(x := math.cos(TAU * i / g) * 3.15 * t * (1 + .06 * math.sin(3 * i)), y := .55 + math.sin(TAU * i / g) * 2.45 * t, H(x, y) + (.17 * fbm3((x, y, 1), 3.4, 3) if k < 17 else -.03)) for i in range(g)])
    mb.loft(rows[::-1], "stone_worn", close_sections=True)
    for i in range(64):
        a, d = r.uniform(0, TAU), r.random() ** .55 * .97; x, y = math.cos(a) * d * 2.9, .55 + math.sin(a) * d * 2.2; s = r.uniform(.10, .40) * (1.1 - .4 * d); h = s * r.uniform(.5, .9)
        if y < -1.75 and x < 1: continue
        with mb.at(T(x, y, H(x, y) - h * .18) @ rot(r.uniform(-26, 26), r.uniform(-26, 26), r.uniform(0, 180))): hewn(mb, (s, s * .62), (s * .96, s * .58), -h / 2, h / 2, r.choice((ST, ST, "stone_worn", "plaster_stained")), i, cell=.24, bevel=.05, chips=.22)
    for x, y, a, b, L in ((-1.5, .1, 18, 20, 1.7), (.7, -.9, -24, -48, 1.5), (1.9, 1.1, 14, 75, 1.4), (-.3, 1.3, -20, 8, 1.8), (-1.9, 1.5, 10, 120, 1.2), (.2, -.1, 8, -15, 1.3)):  # whole flats of the upper steps
        with mb.at(T(x, y, H(x, y) + .10) @ rot(a, a * .5, b)): tread(mb, -L / 2, L / 2, -.21, .21, .05, .10, ST, ends=[r.uniform(0, .25) for _ in range(8)])
    for x, y, a, b in ((-1.0, -.9, 80, 30), (1.5, -.5, 84, 100), (-2.2, .7, 78, 160), (2.4, .3, 88, 60), (.1, .7, 70, 10)):
        with mb.at(T(x, y, H(x, y) + .05) @ rot(0, 0, b) @ rot(a, 0, 0)): turned(mb, (0, 0, -.2), .62, ST, .92)
    for x, y, tilt, turn, L in ((-1.9, -.5, -24, 52, 3.0), (-.5, -1.1, -31, 74, 2.8), (.6, .2, -20, 118, 2.6), (1.7, -.6, -27, 98, 2.7), (-1.0, .6, -16, 20, 2.9)):  # beams: one end in the heap, the other in the air
        with mb.at(T(x, y, H(x, y) - .05) @ rot(0, 0, turn) @ rot(0, tilt, 0)): plank(mb, L, .19, .17, "mahogany_rotten", .1, .55)
    with mb.at(T(-.6, -.4, H(-.6, -.4) + .30) @ rot(0, 0, 24) @ rot(0, -9, 0)): rail(mb, [(-1.3, 0, 0), (-.4, 0, .02), (.5, 0, 0), (1.2, .03, .03)], "mahogany_rotten")
    for i in range(110):
        a, d = r.uniform(0, TAU), r.uniform(.25, 1.14); x, y = math.cos(a) * d * 3.0, .55 + math.sin(a) * d * 2.35; s = r.uniform(.03, .085)
        if not (y < -1.8 and x < 2.4): mb.ico((x, y, H(x, y) + s * .3), s, r.choice((ST, "plaster_stained", "stone_worn")), subdiv=1, scale=(1.2, .9, .7), displace=.5, seed=i)
    p = carpet_path(4, y0, run, rise); runner(mb, p + [(-1.98, .812), (-1.86, .74), (-1.72, .60), (-1.55, H(0, -1.45) + .10)], 1.0, torn=.45)
    mb.ico((1.25, -.2, .12), 1.55, "ooze_black", subdiv=4, scale=(1.15, .95, .36), displace=.45, seed=5, flatten_below=-.05)
    mb.tube([(1.75, 3.05, 2.0), (1.65, 2.75, 1.75), (1.45, 2.0, 1.0), (1.30, 1.2, .70), (1.2, .5, .5)], [.10, .15, .20, .26, .42], "ooze_black", seg=9)


def service_stair(mb, ruined):
    """The back stair, 1.9 m wide: treads let into two strings, turned balusters, a plain rail."""
    r = mb.rng; W = "mahogany_rotten" if ruined else "mahogany"; run, rise, y0 = .30, .21, -1.9; f = lambda y: rise + (y - y0) * rise / run; lost = (3, 6, 7, 10) if ruined else ()
    for i in range(12):
        y, z = y0 + i * run, (i + 1) * rise
        if i in lost:  # what still hangs in the strings
            for s in (-1, 1):
                with mb.at(T(s * .94, y + .14, z - .03) @ rot(0, 0, 0 if s < 0 else 180) @ rot(r.uniform(-4, 4), r.uniform(5, 20), 0)): plank(mb, r.uniform(.25, .75), .29, .036, W, 0, .22, n=9)
            continue
        with mb.at(T(0, y, z) @ rot(0, r.uniform(-1.6, 1.6) if ruined else 0, 0)): tread(mb, -.945, .945, 0, run + .02, 0, .036, W, nose=.028)
        mb.boxmm((-.94, y + .004, z - rise + .001), (.94, y + .024, z - .034), W)
        if not ruined: mb.boxmm((-.62, y - .004, z), (.62, y + .038, z + .004), "brass_tarnished")
    for s in (-1, 1):
        a, b = sorted((s * .935, s * .995)); yb = .55 if ruined and s > 0 else 1.74
        sec = lambda y, e=0: [(a, y, max(0, f(y) - .33)), (b, y, max(0, f(y) - .33)), (b, y + e, f(y) + .03), (b + .014, y + e, f(y) + .04), (b + .014, y + e, f(y) + .065), (a - .014, y + e, f(y) + .065), (a - .014, y + e, f(y) + .04), (a, y + e, f(y) + .03)]
        mb.loft([sec(-1.93), sec(-1.3), sec(-.6)] + ([sec(yb, .0)] if yb < 1 else [sec(.4), sec(yb)]), W, close_sections=True, cap=True)
        if yb < 1: mb.loft([sec(.98), sec(yb + .8), sec(1.74)], W, close_sections=True, cap=True)
        x = s * .965
        for y, z, h in ((-1.98, 0, 1.22), (1.76, 2.42, 1.10)):
            if ruined and s > 0 and z > 0: continue
            q = .052; mb.boxmm((x - q, y - q, z), (x + q, y + q, z + .36), W); mb.lathe([(.040, .355), (.050, .37), (.050, .39), (.032, .41), (.044, .50), (.046, .60), (.032, .76), (.048, .78), (.048, .80), (.036, .815)], W, seg=12, base=(x, y, z), close_top=False, close_bottom=False); mb.boxmm((x - q, y - q, z + .81), (x + q, y + q, z + h - .10), W); mb.lathe([(.058, h - .10), (.066, h - .085), (.066, h - .07), (.030, h - .05), (.046, h - .015), (.050, h + .02), (.034, h + .06), (0, h + .075)], W, seg=14, base=(x, y, z))
        for i in range(12):
            y = y0 + .15 + i * run
            if ruined and (s > 0 and i > 2 or i in (4, 5, 9)): continue
            turned(mb, (x, y, f(y) + .065), .78, W, .62, seg=8)
        P = [(x, y, f(y) + .865) for y in (-1.93, -1.4, -.7, 0, .7, 1.2, 1.72)]
        if ruined: P = P[:3] if s > 0 else [(px, y, z - .07 * math.sin((y + 1.93) / 3.65 * math.pi)) for px, y, z in P]
        rail(mb, P, W, .72)
    if ruined:
        with mb.at(T(.55, -1.55, .10) @ rot(4, 0, 128)): rail(mb, [(0, 0, 0), (.7, 0, .30), (1.4, .02, .55)], W, .72)
        mb.ico((.5, -.4, .10), .72, "ooze_black", subdiv=4, scale=(1, 1.4, .5), displace=.4, seed=9, flatten_below=-.05)


# ------------------------------------------------------------------ the harbour
def net_pile(mb):
    """A tarred net flaked down on the quay: the bunched net goes back and forth, layer on layer; the head rope with its corks lies over it."""
    r = mb.rng; done = []; R = .082
    def top(x, y, w=0.): return max([z + math.sqrt(q * q - d) * .80 for px, py, z, q in done if (d := (px - x) ** 2 + (py - y) ** 2) < q * q] or [0]) + w
    g = 44; rows = [[(math.cos(TAU * i / g) * t * .98 * (1 + .07 * math.sin(3 * i * TAU / g + 1) + .05 * math.sin(7 * i * TAU / g)), math.sin(TAU * i / g) * t * .70 * (1 + .09 * math.sin(4 * i * TAU / g)), .008 + (1 - t) * .10 + .010 * (1 + math.sin(i * 2.3 + t * 9))) for i in range(g)] for t in (1, .86, .70, .5)]
    skin(mb, rows, [[(1.1 * i / g * 2, k * .07) for i in range(g + 1)] for k in range(4)], "net_mesh", caps=False)  # the edge that slid off, one mesh deep
    for n, dy, hx, turn, k in ((6, .175, .80, 0, 1.0), (5, .155, .62, 14, 1.0), (4, .150, .46, -22, .95), (2, .16, .28, 30, .9)):
        path = []; c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for i in range(n):
            y = (i - (n - 1) / 2) * dy; h = hx * math.sqrt(max(.12, 1 - (y / (dy * n * .56)) ** 2)) * r.uniform(.93, 1.05); q = [-h + 2 * h * j / 10 for j in range(11)]
            path += [(x + .02 * math.sin(j * 2.1 + i), y + .030 * math.sin(j * 1.3 + i * 2) + .0) for j, x in enumerate(q if i % 2 == 0 else q[::-1])]
        path = [(x * c - y * s, x * s + y * c) for x, y in path]; P = []; base = [top(x, y) for x, y in path]
        for i, (x, y) in enumerate(path): b = sorted(base[max(i - 2, 0):i + 3]); P.append(Vector((x, y, b[len(b) // 2] * .92 + R * k * .62 + .010 * math.sin(i * 1.7))))
        S = [P[0]]
        for i in range(len(P) - 1):  # through the turns as a curve
            a, b, d, e = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for t in (1 / 3, 2 / 3, 1): S.append((b * 2 + (d - a) * t + (a * 2 - b * 5 + d * 4 - e) * t * t + (b * 3 - a - d * 3 + e) * t ** 3) * .5)
        rows, uvs, L = [], [], 0; m = 14
        for i, p in enumerate(S):
            d = (S[min(i + 1, len(S) - 1)] - S[max(i - 1, 0)]).normalized(); u = Vector((-d.y, d.x, 0)).normalized(); v = d.cross(u); v = v if v.z > 0 else -v; L += (p - S[i - 1]).length if i else 0; w = R * k * (1 + .13 * math.sin(i * .6) + .10 * fbm3(p, 6, 2)) * (.45 if i in (0, len(S) - 1) else 1)
            rows.append([p + (u * math.cos(a := TAU * j / m) * 1.12 + v * math.sin(a) * .82) * w * (1.0 + .20 * (j % 2) - .10 + .10 * math.sin(3 * a + i * .37)) for j in range(m)]); uvs.append([(.40 * j / m, L * .42) for j in range(m + 1)])
        skin(mb, rows, uvs, "net_tarred"); done += [(p.x, p.y, p.z, R * k * 1.1) for p in S]
    q = []
    for i in range(75): t = i / 74; a = .5 + t * 9.6; d = .20 + .74 * t + .05 * math.sin(i * .8); q.append((math.cos(a) * d * .98, math.sin(a) * d * .66))
    z = [top(x, y, .012) for x, y in q]; z = [max(z[i], .5 * z[i] + .25 * (z[max(i - 1, 0)] + z[min(i + 1, 74)])) for i in range(75)]; P = [Vector((x, y, w)) for (x, y), w in zip(q, z)]; rope(mb, P, .011, seg=5)
    for i in range(4, 73, 5):
        d = (P[i + 1] - P[i - 1]).normalized(); c = P[i] + Vector((0, 0, .014)); mb.tube([c + d * e for e in (-.044, -.038, -.022, 0, .022, .038, .044)], [.020, .031, .037, .039, .037, .031, .020], "cork", seg=10)


PAINT = [(.160, .327), (.336, .532), (.543, .737), (.749, .941)]  # the four whole boards of T_clapboard_painted_green, from the top


def rowboat(mb):
    """A clinker dory, 4 m: strakes that lap, frames, thwarts, floor boards, oars laid inside; bow towards +y."""
    r = mb.rng; D = "wood_dock_wet"; tm = .42; NS = 18
    B = lambda t: .50 + .30 * math.sin(math.pi / 2 * t / tm) if t < tm else .030 + .77 * (1 - ((t - tm) / (1 - tm)) ** 2.3)
    b = lambda t: .28 + .14 * math.sin(math.pi / 2 * t / tm) if t < tm else .018 + .402 * (1 - ((t - tm) / (1 - tm)) ** 1.7)
    zk = lambda t: .035 + .15 * max(0, (t - .55) / .45) ** 2 + .05 * max(0, (.25 - t) / .25) ** 2; zs = lambda t: .52 + .72 * (t - tm) ** 2
    def S(t, g, o=0.):
        x = b(t) + (B(t) - b(t)) * math.sin(g * math.pi / 2) ** .85; z = zk(t) + (zs(t) - zk(t)) * g ** 1.12; g2 = min(g + .05, 1.05); x2 = b(t) + (B(t) - b(t)) * math.sin(min(g2, 1) * math.pi / 2) ** .85; z2 = zk(t) + (zs(t) - zk(t)) * g2 ** 1.12
        n = Vector((z2 - z, 0, -(x2 - x))).normalized(); return Vector((x, -2 + 3.84 * t + .15 * g * t ** 6, z)) + n * o
    side = lambda p, s: Vector((p.x * s, p.y, p.z)); ts = [i / NS for i in range(NS + 1)]
    for s in (-1, 1):
        for k in range(5):
            g0, g1 = k / 5, min((k + 1) / 5 + .035, 1); lo, hi = PAINT[r.randrange(4)]; u0 = r.random(); V = lambda q: 1 - (hi - (hi - lo) * q); rows = []; uvs = []
            for t in ts: rows.append([side(p, s) for p in (S(t, g0, .027), S(t, g1, .012), S(t, g1, -.003), S(t, g0, .011))]); u = u0 + 3.84 * t / 2; uvs.append([(u, V(.04)), (u, V(.95)), (u, V(.98)), (u, V(.10)), (u, V(.04))])
            skin(mb, rows, uvs, "clapboard_painted_green")
        for o, w, h, z in ((.012, .030, .042, -.030), (-.004, -.030, .030, -.012)):  # rubbing strake outside, inwale inside
            mb.loft([[side(S(t, 1, o) + Vector((x, 0, q)), s) for x, q in ((0, z), (w, z), (w, z + h), (0, z + h))] for t in ts], D, close_sections=True, cap=True)
        p = side(S(.46, 1, .01), s); mb.boxmm((p.x - .03, p.y - .07, p.z + .010), (p.x + .03, p.y + .07, p.z + .035), D); mb.tube([(p.x, p.y - .040, p.z + .13), (p.x, p.y - .042, p.z + .085), (p.x, p.y - .022, p.z + .055), (p.x, p.y + .022, p.z + .055), (p.x, p.y + .042, p.z + .085), (p.x, p.y + .040, p.z + .13)], .009, "iron_rusted", seg=6); mb.cyl((p.x, p.y, p.z), .010, .055, "iron_rusted", seg=6)
    mb.loft([[(-b(t) - .012, -2 + 3.84 * t, zk(t) - .016), (b(t) + .012, -2 + 3.84 * t, zk(t) - .016), (b(t) + .012, -2 + 3.84 * t, zk(t) + .008), (-b(t) - .012, -2 + 3.84 * t, zk(t) + .008)] for t in ts], D, close_sections=True, cap=True)
    q = [S(1, g) for g in (0, .25, .5, .75, 1)]; q = [Vector((0, q[0].y - .16, zk(.96) - .03))] + q + [q[-1] + Vector((0, .012, .075))]; mb.loft([[(x, p.y + y, p.z) for x, y in ((-.034, -.06), (.034, -.06), (.030, .022), (.012, .045), (-.012, .045), (-.030, .022))] for p in q], D, close_sections=True, cap=True)  # stem
    gs = [i / 8 for i in range(9)]; o = [(S(0, g, .020).x, S(0, g).z) for g in gs]; o = [(o[0][0], o[0][1] - .015)] + o + [(.30, zs(0) + .045), (.09, zs(0) + .060), (.075, zs(0) - .005), (.03, zs(0) - .035)]; o = o + [(-x, z) for x, z in o[::-1]]; mb.loft([[(x, y, z) for x, z in o] for y in (-2.022, -1.978)], "clapboard_painted_green", close_sections=True, cap=True)  # transom with its sculling notch
    for t in (.10, .23, .36, .49, .62, .75, .87):  # sawn frames
        L = [S(t, g, -.012) for g in (1, .8, .6, .4, .2, .04)]; q = [side(p, -1) for p in L] + [L[-1] * .4 + side(L[-1], -1) * .6 + Vector((0, 0, .012))] + L[::-1]
        mb.loft([[p + Vector((0, y, 0)) + n * w for y, w in ((-.014, 0), (.014, 0), (.014, 1), (-.014, 1))] for p, n in [(p, (Vector((0, 0, .32)) + Vector((-p.x, 0, 0))).normalized() * .034) for p in q]], D, close_sections=True, cap=True)
    for i in range(4): x = -.225 + .15 * i; board(mb, (x, -1.55, .098), (x, .95 - .12 * abs(i - 1.5), .098), .138, .016)
    zt = .37
    for t, w in ((.085, .30), (.27, .22), (.53, .22), (.78, .20)):  # thwarts on their risers
        g = ((zt - zk(t)) / (zs(t) - zk(t))) ** (1 / 1.12); p = S(t, g); x = p.x - .012; board(mb, (-x, p.y, zt), (x, p.y, zt), w, .030, worn=.2)
        for s in (-1, 1): mb.loft([[(s * (x + .012), p.y + e, zt + .015), (s * (x - .12), p.y + e, zt + .016), (s * (x - .02), p.y + e, zt + .07), (s * (S(t, .92).x - .02), p.y + e, zs(t) - .05)] for e in (-.016, .016)], D, close_sections=True, cap=True)
    for s, y0, a in ((-1, -1.45, 2.5), (1, -1.32, -4)):  # oars
        with mb.at(T(s * .20, y0, zt + .042) @ rot(0, 0, a)): mb.tube([(0, 0, 0), (0, .02, 0), (0, .13, 0), (0, .16, 0), (0, .9, 0), (0, 1.75, 0)], [.012, .018, .018, .026, .025, .019], D, seg=8); mb.loft([[(x * w, y, z * h) for x, z in ((-1, 0), (-.3, 1), (.3, 1), (1, 0), (.3, -1), (-.3, -1))] for y, w, h in ((1.70, .018, .018), (1.85, .045, .014), (2.05, .070, .009), (2.35, .078, .006), (2.42, .066, .005))], "wood_floor", close_sections=True, cap=True); mb.lathe([(.027, .74), (.029, .745), (.029, .88), (.027, .885)], "leather_worn", seg=8, m=rot(-90, 0, 0), close_top=False, close_bottom=False)
    c = [(math.cos(k * .55) * (.15 - .0006 * k), 1.02 + math.sin(k * .55) * (.15 - .0006 * k) * .9, .150 + .0045 * k + .16 * 0) for k in range(46)]; rope(mb, c + [(.05, 1.25, .33), (.02, 1.55, .52), (0, 1.80, .70)], .012, seg=5)  # painter


def herring(mb, p, L, a, roll):
    """A herring lying on its side: dark back, pale flank, fins, eye."""
    r = mb.rng; m = 12
    with mb.at(T(*p) @ rot(0, 0, a) @ rot(roll, 0, 0)):
        rows = []; bend = r.uniform(-.05, .05)
        for t, w, h, up in ((0, .006, .010, .0), (.05, .035, .040, 0), (.13, .058, .066, 0), (.24, .070, .088, -.004), (.42, .072, .098, -.008), (.60, .054, .076, -.004), (.76, .030, .044, 0), (.86, .014, .024, 0), (.89, .011, .030, 0)):
            y0 = bend * math.sin(t * 3) + up; rows.append([(L * (t - .5), (y0 + math.cos(TAU * j / m) * h) * L, math.sin(TAU * j / m) * w * L) for j in range(m)])
        fs = mb.loft(rows, "fish_scale", close_sections=True, cap=True); V = fs[1]; back = {v for q in V for j, v in enumerate(q) if j in (10, 11, 0, 1, 2)}; k = mb.mi("iron_painted_black")
        for q in V:
            for v in q:
                for f in v.link_faces:
                    if all(u in back for u in f.verts): f.material_index = k
        y0 = bend * math.sin(2.7); fin = lambda pts: mb.loft([[(L * x, L * y, z) for x, y in pts] for z in (-.0009, .0009)], "iron_painted_black", close_sections=True, cap=True)
        fin([(.38, y0 + .010), (.47, y0 + .085), (.50, y0 + .080), (.435, y0), (.50, y0 - .080), (.47, y0 - .085), (.38, y0 - .010)]); fin([(-.06, .085), (.0, .135), (.05, .115), (.07, .078)]); fin([(.18, -.055), (.23, -.080), (.28, -.035)])
        for s in (-1, 1): mb.lathe([(.013 * L, -.004 * L), (.013 * L, .004 * L), (.006 * L, .007 * L), (0, .007 * L)], "coal", seg=7, base=(-.425 * L, .010 * L, s * .038 * L), m=rot(0 if s > 0 else 180, 0, 0))


def herring_box(mb):
    """What lies in the fish box: a bed of coarse salt, herring packed head to tail, salt thrown over."""
    r = mb.rng; h = lambda x, y: .125 + .030 * fbm3((x, y, 0), 5, 3) + .030 * max(0, abs(x) / .345 - .55)
    nx, ny = 22, 14; X = lambda i: -.348 + .696 * i / nx; Y = lambda j: -.232 + .464 * j / ny; mb.loft([[(X(i), Y(j), h(X(i), Y(j))) for i in range(nx + 1)] for j in range(ny + 1)], "salt_crust")
    for i in range(14): herring(mb, ((-.165 if i % 2 else .165) + r.uniform(-.012, .012), -.186 + .062 * (i // 2) + r.uniform(-.006, .006), .150 + r.uniform(0, .008)), r.uniform(.29, .325), (0 if (i // 2) % 2 else 180) + r.uniform(-6, 6), r.uniform(-14, 14))
    for i, (x, y, a) in enumerate(((-.10, -.10, 24), (.12, .02, 160), (-.06, .11, -14), (.17, .13, 200), (.08, -.15, 8))): herring(mb, (x, y, .194 + .004 * i), r.uniform(.28, .32), a, r.uniform(-16, 16))
    for i in range(70):
        x, y = r.uniform(-.33, .33), r.uniform(-.21, .21); s = r.uniform(.004, .010); mb.ico((x, y, h(x, y) + s * .3), s, "salt_crust", subdiv=1, displace=.5, seed=i)
