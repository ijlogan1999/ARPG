"""Things made the way they are made: boards that each carry one plank of the scan, staves, hewn and carved stone, laid rope.

Every function takes the MeshBuilder first and honours mb.xf. Faces that bring their own UVs are marked with own(); common.box_uv leaves them alone.
"""
import math
from mathutils import Matrix, Vector
from common import fbm3

# the planks of T_wood_dock_wet, as heights of the picture (500 = all of it, from the top)
PLANKS = [(30, 78), (82, 133), (137, 188), (193, 246), (250, 303), (307, 358), (362, 413), (421, 466)]


def strip(k): a, b = PLANKS[k % len(PLANKS)]; return 1 - b / 500, 1 - a / 500


def own(mb, face, uvs):
    bm = mb.bm; L = bm.loops.layers.uv.get("Own") or bm.loops.layers.uv.new("Own"); M = bm.faces.layers.int.get("own") or bm.faces.layers.int.new("own")
    face[M] = 1
    for l, q in zip(face.loops, uvs): l[L].uv = q


def layers(mb):
    """The two layers have to exist before faces are made: adding one later invalidates every face held in Python."""
    mb.bm.loops.layers.uv.get("Own") or mb.bm.loops.layers.uv.new("Own"); mb.bm.faces.layers.int.get("own") or mb.bm.faces.layers.int.new("own")


def skin(mb, rows, uvs, mid, closed=True, caps=True):
    """Quads between rows of points; uvs has one more column than rows when closed."""
    layers(mb); bm = mb.bm; V = [[bm.verts.new(mb.xf @ Vector(p)) for p in r] for r in rows]; n = len(rows[0]); fs = set()
    for i in range(len(V) - 1):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n; f = bm.faces.new((V[i][j], V[i][k], V[i + 1][k], V[i + 1][j])); own(mb, f, (uvs[i][j], uvs[i][j + 1], uvs[i + 1][j + 1], uvs[i + 1][j])); fs.add(f)
    if closed and caps:
        for r, q, rev in ((V[0], uvs[0], 1), (V[-1], uvs[-1], 0)):
            a = list(range(n)); a = a[::-1] if rev else a; f = bm.faces.new([r[j] for j in a]); c = q[0]; own(mb, f, [(c[0] + .03 * math.cos(6.283 * j / n), c[1] + .02 * math.sin(6.283 * j / n)) for j in a]); fs.add(f)
    mb._finish(None, mid, fs); return V


def board(mb, p0, p1, w, t, face=(0, 0, 1), mid="wood_dock_wet", worn=.12, bow=0.0, k=None):
    """A plank from p0 to p1, w wide, t thick, its broad side towards `face`."""
    r = mb.rng; p0, p1 = Vector(p0), Vector(p1); a = (p1 - p0); L = a.length; a.normalize(); n = Vector(face); n = (n - a * n.dot(a)).normalized(); s = n.cross(a)
    c = min(t, w) * worn * 2 if worn else 0; x, y = w / 2, t / 2
    sec = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)] if worn else [(-x, -y), (x, -y), (x, y), (-x, y)]
    lo, hi = strip(r.randrange(8) if k is None else k); u0 = r.random(); per = [0]
    for i in range(len(sec)): q, z = sec[i], sec[(i + 1) % len(sec)]; per.append(per[-1] + math.hypot(q[0] - z[0], q[1] - z[1]))
    fold = lambda d: 1 - abs((d / (per[-1] / 2)) % 2 - 1)  # there and back over the plank, so both broad sides show it whole
    ts = (0, .5, 1) if bow else (0, 1); rows = []; uvs = []
    for q in ts:
        e = p0 + a * (L * q) + n * (bow * math.sin(math.pi * q)); j = 0 if q in (0, 1) and not worn else (r.uniform(-1, 1) * .004 if q in (0, 1) else 0); rows.append([e + s * u + n * v + a * j for u, v in sec]); uvs.append([(u0 + L * q / 2, lo + (hi - lo) * (.06 + .88 * fold(d))) for d in per])
    skin(mb, rows, uvs, mid)


def frame(P):
    out = []; prev = None
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); ref = prev or (Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))); a = (ref - t * ref.dot(t)).normalized(); prev = a; out.append((a, t.cross(a), t))
    return out


def rope(mb, pts, r, mid="rope", seg=6, lay=7.0, caps=True):
    """Laid rope: the strands turn once every `lay` radii."""
    P = [Vector(p) for p in pts]; s = 0; rows = []; uvs = []
    for i, (p, (a, b, t)) in enumerate(zip(P, frame(P))):
        s += (p - P[i - 1]).length if i else 0; rows.append([p + (a * math.cos(6.2832 * k / seg) + b * math.sin(6.2832 * k / seg)) * r for k in range(seg)]); uvs.append([(k / seg, s / (r * lay)) for k in range(seg + 1)])
    skin(mb, rows, uvs, mid, caps=caps)


def cask(mb, h=.9, r0=.27, r1=.325, n=16, open_top=False, mid="wood_dock_wet"):
    r = mb.rng; lv = 5; R = lambda t: r0 + (r1 - r0) * math.sin(math.pi * t); top = []
    for i in range(n):
        lo, hi = strip(r.randrange(8)); u0 = r.random(); d = r.uniform(-.0035, .0035); e = r.uniform(-.004, .006); rows = []; uvs = []
        for k in range(lv + 1):
            t = k / lv; row = []; uv = []
            for j, (f, w) in enumerate(((.012, -.007), (.10, 0), (.5, .002), (.90, 0), (.988, -.007))): a = 6.2832 * (i + f) / n; q = R(t) + w + d; row.append((math.cos(a) * q, math.sin(a) * q, t * h + (e if k == lv else 0))); uv.append((u0 + t * h / 2, lo + (hi - lo) * (.05 + .9 * f)))
            rows.append(row); uvs.append(uv)
        for dz, q in ((0, R(1) - .026), (-.05, R(1) - .03), (-.22 if open_top else -.06, R(.8) - .03 if open_top else R(1) - .03)):  # over the chime and down inside
            rows.append([(math.cos(6.2832 * (i + f) / n) * q, math.sin(6.2832 * (i + f) / n) * q, h + e + dz) for f in (.0, .1, .5, .9, 1.0)]); uvs.append([(u0 + h / 2 + (.03 - dz) / 2, lo + (hi - lo) * (.05 + .9 * f)) for f in (.0, .1, .5, .9, 1.0)])
        skin(mb, rows, uvs, mid, closed=False)
    for t, w in ((.045, .036), (.235, .030), (.765, .030), (.955, .036)):  # hoops: flat iron, driven on a little crooked
        x, y = r.uniform(-.006, .006), r.uniform(-.006, .006); g = 16; q = lambda z: R(z / h) + .001
        prof = lambda b: [(q(b) - .004, b), (q(b) + .006, b + .002), (q(b + w) + .006, b + w - .002), (q(b + w) - .004, b + w)]
        secs = [[(math.cos(6.2832 * j / g) * p[0], math.sin(6.2832 * j / g) * p[0], p[1] + x * math.cos(6.2832 * j / g) + y * math.sin(6.2832 * j / g)) for j in range(g)] for p in prof(t * h - w / 2)]
        mb.loft(secs, "iron_rusted", close_sections=True); a = r.uniform(0, 6.28); [mb.sphere((math.cos(a + s) * (R(t) + .008), math.sin(a + s) * (R(t) + .008), t * h), .008, "iron_rusted", seg=5, rings=3) for s in (0, .10)]
    if not open_top: lid(mb, R(1) - .028, h - .035)
    lid(mb, R(0) - .02, .02)


def lid(mb, R, z, n=5, t=.02):
    """Boards sawn to a circle."""
    layers(mb); r = mb.rng; e = [-R + 2 * R * i / n for i in range(n + 1)]
    for i in range(n):
        a, b = e[i] + .002, e[i + 1] - .002; lo, hi = strip(r.randrange(8)); u0 = r.random(); dz = r.uniform(-.003, .003); g = 5; xs = [a + (b - a) * k / g for k in range(g + 1)]; Y = lambda x: math.sqrt(max(R * R - x * x, 1e-5))
        pts = [(x, Y(x)) for x in xs] + [(x, -Y(x)) for x in reversed(xs)]
        f = mb.bm.faces.new([mb.bm.verts.new(mb.xf @ Vector((x, y, z + dz))) for x, y in reversed(pts)]); own(mb, f, [(u0 + y / 2, lo + (hi - lo) * (.05 + .9 * (x - a) / (b - a))) for x, y in reversed(pts)]); mb._finish(None, "wood_dock_wet", {f})


def hewn(mb, lo, hi, z0, z1, mid, seed, shift=(0., 0.), turn=0., cell=.13, rough=.02, bevel=.05, chips=.10):
    """A squared block that weather has been at: worn edges, hollows, broken corners. lo, hi: half widths (x, y) below and above."""
    lo, hi = [Vector((*(q if isinstance(q, (tuple, list)) else (q, q)), 0)) for q in (lo, hi)]; bm = mb.bm; N = [max(2, round(2 * lo[i] / cell)) for i in (0, 1)] + [max(2, round((z1 - z0) / cell))]; P = {}

    def vert(*key):
        if key not in P:
            t = key[2] / N[2]; h = lo.lerp(hi, t); u, v = key[0] / N[0] * 2 - 1, key[1] / N[1] * 2 - 1; g = sorted([h.x - abs(u) * h.x, h.y - abs(v) * h.y, min(t, 1 - t) * (z1 - z0)])[1]; p = Vector((u * h.x, v * h.y, z0 + (z1 - z0) * t))
            m = min(h.x, h.y); c = Vector((max(-h.x + m, min(p.x, h.x - m)), max(-h.y + m, min(p.y, h.y - m)), min(max(p.z, z0 + m * .6), z1 - m * .6) if z1 - z0 > 1.2 * m else (z0 + z1) / 2)); d = (p - c).normalized()
            chip = max(0., fbm3(p, 1.9, 2, (seed * 3.1, seed, 0)) - .20) * max(0., 1 - g / .16) * chips * 4; p = p - d * (max(0., 1 - g / bevel) ** 2 * bevel * .45 + min(chip, chips)) + d * fbm3(p, 3.2, 3, (seed, 2., seed * 1.7)) * rough
            P[key] = bm.verts.new(mb.xf @ Vector((p.x * math.cos(turn) - p.y * math.sin(turn) + shift[0], p.x * math.sin(turn) + p.y * math.cos(turn) + shift[1], p.z)))
        return P[key]
    fs = set(); quad = lambda *q: fs.add(bm.faces.new([vert(*k) for k in q])); X, Y, Z = N
    for a in range(X):
        for b in range(Y): quad((a, b, Z), (a + 1, b, Z), (a + 1, b + 1, Z), (a, b + 1, Z)); quad((a, b + 1, 0), (a + 1, b + 1, 0), (a + 1, b, 0), (a, b, 0))
        for k in range(Z): quad((a, 0, k), (a + 1, 0, k), (a + 1, 0, k + 1), (a, 0, k + 1)); quad((a + 1, Y, k), (a, Y, k), (a, Y, k + 1), (a + 1, Y, k + 1))
    for b in range(Y):
        for k in range(Z): quad((0, b + 1, k), (0, b, k), (0, b, k + 1), (0, b + 1, k + 1)); quad((X, b, k), (X, b + 1, k), (X, b + 1, k + 1), (X, b, k + 1))
    mb._finish(None, mid, fs)


def slab(mb, outline, t, mid, seed, panel=0., step=.07, wear=.012):
    """An upright stone cut to an outline (x, z), front to -y; panel > 0 sinks a field that far inside the edge."""
    pts = []; n = len(outline)
    for i in range(n):
        a, b = Vector(outline[i]), Vector(outline[(i + 1) % n]); m = max(1, round((b - a).length / step)); pts += [a.lerp(b, k / m) for k in range(m)]
    n = len(pts); area = sum(pts[i].x * pts[(i + 1) % n].y - pts[(i + 1) % n].x * pts[i].y for i in range(n)); pts = pts if area > 0 else pts[::-1]; off = []
    for i in range(n):
        e, f = (pts[i] - pts[i - 1]).normalized(), (pts[(i + 1) % n] - pts[i]).normalized(); a, b = Vector((-e.y, e.x)), Vector((-f.y, f.x)); m = (a + b).normalized(); off.append(m / max(m.dot(a), .5))
    w = [wear * (1 + 1.6 * max(0, fbm3((p.x, p.y, seed), 3, 2))) for p in pts]; h = t / 2; ring = lambda d, y: [((q := pts[i] + off[i] * (d * w[i] / wear if d <= wear else d)).x, y + .35 * wear * fbm3((q.x, q.y, y + seed), 5, 2), q.y) for i in range(n)]
    rows = [ring(wear, h), ring(0, h - wear), ring(0, -h + wear), ring(wear, -h)] + ([ring(panel, -h), ring(panel + .010, -h + .012)] if panel else [])
    fs = mb.loft([r[::-1] for r in rows][::-1], mid, close_sections=True, cap=True)
    return fs


def tufts(mb, pts, L, mid="hay", w=.012):
    """Loose straws standing out of a surface: (point, outward direction)."""
    r = mb.rng
    for p, d in pts: p = Vector(p); d = (Vector(d) + Vector((r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.9, .3)))).normalized(); s = d.cross(Vector((r.random(), r.random(), r.random()))).normalized() * w; l = L * r.uniform(.5, 1.2); mb.quad([p - d * .03 - s, p - d * .03 + s, p + d * l + s * .3 - Vector((0, 0, l * .25)), p + d * l - s * .3 - Vector((0, 0, l * .25))], mid)
