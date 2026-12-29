"""fam_carpets.py - the museum's knotted carpets, one piece per size, whole and ruined on the same footprint (kit: Museum).

Pivot: the middle of the carpet on the floor. Sizes are multiples of 25 cm, the square of the border pattern (museum_surfaces.py), and the
corner of every carpet lies on a corner of the pattern. A carpet with an odd number of squares is drawn from its corner and moved."""
import math

from common import fbm3, noise3
from kit import piece

SIZES = ((2.5, 14), (2.5, 21), (7, 16), (9, 6), (34, 2.5), (16, 4), (8, 10), (7, 14), (52, 2.75), (18, 4), (14, 8), (9, 9),
         (5, 9), (8, 6), (7, 4), (7, 5), (11, 3), (8, 5))  # the last six: hotel, shop, farmhouse, church
BAND, UP = .5, .022


def axis(length, step):
    """Lines across one side: the border has its own, so its edge is straight."""
    n = max(1, round((length - 2 * BAND) / step)); return [0, .03, BAND / 2, BAND] + [BAND + (length - 2 * BAND) * i / n for i in range(1, n)] + [length - BAND, length - BAND / 2, length - .03, length]


def carpet(mb, w, d, ruined):
    ox, oy = -round(w * 2) / 4, -round(d * 2) / 4  # stays on the 25 cm net of the pattern
    seed = w * 7.3 + d * 3.1; end = "_ruined" if ruined else ""; xs, ys = axis(w, .5 if not ruined else .25), axis(d, .5 if not ruined else .25); bm = mb.bm; cache = {}

    def there(x, y):
        """Above 0 where wool is left: gnawed at the edges, holes, and the rest."""
        e = min(x, w - x, y, d - y); return .27 + .9 * fbm3((x, y, seed), .45, 4) + .25 * noise3((x, y, seed), 3.1) - .42 * math.exp(-(e / .16) ** 2)

    def high(x, y):
        e = min(x, w - x, y, d - y); z = UP * min(1, e / .03) + .003
        if not ruined: return z + .004 * max(0, fbm3((x, y, seed), .8, 2))
        fold = sum(h * math.exp(-(((x - w * a) * math.cos(t) + (y - d * b) * math.sin(t) + .10 * noise3((x, y, seed), .9)) / .085) ** 2) * math.exp(-((-(x - w * a) * math.sin(t) + (y - d * b) * math.cos(t)) / 1.1) ** 2) for a, b, t, h in folds)
        return z + .012 * max(0, fbm3((x, y, seed), 1.3, 3)) + fold

    r = mb.rng; folds = [(r.uniform(.1, .9), r.uniform(.1, .9), r.uniform(0, 3.1), r.uniform(.05, .11)) for _ in range(max(2, int(w * d / 9)))]

    def vert(x, y, low=False):
        k = (round(x, 4), round(y, 4), low)
        if k not in cache: cache[k] = bm.verts.new(mb.xf @ __import__("mathutils").Vector((ox + x, oy + y, .003 if low else high(x, y))))
        return cache[k]

    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, e = xs[i], xs[i + 1], ys[j], ys[j + 1]; mx, my = (a + b) / 2, (c + e) / 2; mat = ("carpet_border" if min(mx, w - mx, my, d - my) < BAND else "carpet_field") + end
            if not ruined: mb._finish(None, mat, {bm.faces.new([vert(a, c), vert(b, c), vert(b, e), vert(a, e)])}); continue
            for tri in (((a, c), (b, c), (b, e)), ((a, c), (b, e), (a, e))):  # what is gone is cut out along its true line
                v = [there(*p) for p in tri]; out = []
                for q in range(3):
                    p, n, vp, vn = tri[q], tri[(q + 1) % 3], v[q], v[(q + 1) % 3]
                    if vp > 0: out.append(vert(*p))
                    if (vp > 0) != (vn > 0): t = vp / (vp - vn); out.append(vert(p[0] + (n[0] - p[0]) * t, p[1] + (n[1] - p[1]) * t, True))
                out = [o for q, o in enumerate(out) if o is not out[q - 1]]
                if len(out) > 2: mb._finish(None, mat, {bm.faces.new(out)})
    if min(w, d) < 60:  # the warp threads left long at both short ends
        for s in (0, 1):
            across = w if d >= w else d; n = int(across / .06)
            for k in range(n):
                p = (k + .5 + r.uniform(-.2, .2)) * across / n
                if ruined and (r.random() < .45 or there(*((p, .02 if s == 0 else d - .02) if d >= w else (.02 if s == 0 else w - .02, p))) < 0): continue
                l, sw = r.uniform(.06, .10), r.uniform(-.025, .025); sg = -1 if s == 0 else 1; at = 0 if s == 0 else (d if d >= w else w)
                pts = [(p - .012, at, .012), (p + .012, at, .012), (p + sw + .016, at + sg * l, .005), (p + sw - .016, at + sg * l, .005)]; pts = pts if d >= w else [(q[1], q[0], q[2]) for q in pts]; pts = pts if (sg < 0) != (d >= w) else pts[::-1]
                f = mb.quad([(ox + q[0], oy + q[1], q[2]) for q in pts], "burlap")


for _w, _d in SIZES:
    for _r in (False, True):
        piece("EN_Museum_Carpet_%sx%s%s" % (str(_w).replace(".", "p"), str(_d).replace(".", "p"), "_Ruin" if _r else ""), "Museum", cls="large_prop")(lambda mb, w=_w, d=_d, r=_r: carpet(mb, w, d, r))
