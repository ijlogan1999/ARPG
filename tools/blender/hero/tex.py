"""Paints the seven sheets: fine relief, colour, shine, metal.

python tex.py [Coat Kit ...] [q=4]   -> hero/work/tex/<sheet>_{C,N,M,E}.png   (q=4: a quarter of the size, for a quick look)

C colour, N normal (OpenGL, relief already in it), M metal / shade / detail / smoothness, E where the Hue shines (red) and where light goes through (green).
Every mark has a reason: where a hand, a strap, a hem or the rain has been. The reasons are written beside the code that paints them.
"""
import sys, os, time, zlib
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gauss
import tailor as T
import paint
import gear
from paint import hx, ss, bump, cells, lay, dim, un, Sheet
OUT = os.path.join(T.WORK, "tex")
TAR, OLIVE, LINEN, TOBACCO, SLATE, STRAP, CALF, BRASS, VERDI, IRON, PAPER, OAK = "#1d1f22", "#484233", "#978e7c", "#4a382a", "#3b3e3e", "#433226", "#3b2019", "#8a7440", "#4f6b5c", "#4b443a", "#b9ad92", "#7c6040"
DYED = "#21201f"  # black dye over olive leans to olive. A breath of blue in it, and the moon makes a navy coat of it
BOARD = "#39241e"  # the covers: the same calf a hundred years older. In the light of the lamp anything redder is rust
SEWN, HAND = "#2c2c2a", "#6d6950"  # the thread of the factory was dyed with the cloth; the pale one is hers, and it is only where her own hand has sewn


# ------------------------------------------------------------------------------------------------ small tools
def wave(t, step, seed=0):
    """A smooth random line along t between -1 and 1, one knot every step metres."""
    r = np.random.default_rng(seed + 7).uniform(-1, 1, 4096).astype(np.float32); q = np.asarray(t) / step; k = np.floor(q).astype(int); f = q - k; f = f * f * (3 - 2 * f); return r[k % 4096] * (1 - f) + r[(k + 1) % 4096] * f


def tick(t, pitch, w):
    """1 at every multiple of pitch, w wide."""
    return bump((np.asarray(t) / pitch % 1 - .5) * pitch, w)


def axes(p):
    """(along, across) of a strap, whichever way it lies on the sheet, both from its middle."""
    r, c = np.nonzero(p.m); x, y = p.x - p.x[r, c].mean(), p.y - p.y[r, c].mean(); return (x, y) if np.ptp(c) > np.ptp(r) else (y, x)


def level(v, m, a, b):
    """v spread so that the share a of the piece lies at 0 and the share b at 1."""
    q = v[m][::7]; lo, hi = np.quantile(q, [a, b]) if len(q) else (0, 1); return np.clip((v - lo) / max(hi - lo, 1e-9), 0, 1)


def seams(p, kinds=(1,), sides=None, where=None, groove=.0007, w=.0013, allow=.012, lift=.00035, pucker=.0004, top=(), pitch=.0032, high=.00035, wide=.0008, seed=0):
    """A sewn seam: groove, the pressed-open allowance under the cloth, small puckers, rows of stitches at the distances top. Returns distance, length, thread."""
    d, t, _ = p.edge(*kinds, sides=sides, where=where); a = np.abs(d); s = p.seed + seed
    p.h += -groove * bump(a, w) + lift * ss(allow + .0015, allow - .0015, a) + pucker * np.exp(-a / .009) * ss(0, .003, a) * (.75 * wave(t, .0085, s) + .6 * wave(t, .021, s + 1)); return d, t, rows(p, d, t, top, pitch, high, wide, seed)


def rows(p, d, t, top, pitch=.0032, high=.00035, wide=.0008, seed=0, sink=.00022, long=.76):
    """Rows of stitches at the distances top from an edge. The thread pulls the cloth down a little."""
    th = np.zeros(p.m.shape, np.float32)
    for i, o in enumerate(top): r, m = p.stitch(d, t, o, pitch=pitch, long=pitch * long, wide=wide, high=high, seed=seed + 11 * i); p.h += r - sink * bump(d - o, .0016) * (1 - .5 * tick(t, pitch, pitch * .3)); th = np.maximum(th, m)
    return th


OUTSEAM = {}


def outseam(p, pocket=True):
    """The long seam down the outside of a trouser leg, pressed open, and in front of it the slanted mouth of the pocket. The leg is cut in one piece, so both are found by where the leg is widest. Returns thread, dark of the pocket."""
    m = p.m; g = 1 if p.P[m][:, 0].mean() > 0 else -1; Q = p.P[m][::97]; x, y, z = g * Q[:, 0], Q[:, 1], Q[:, 2]; Z, Y, X = [], [], []
    for a in np.arange(z.min() + .01, z.max() - .01, .015):
        k = np.nonzero(np.abs(z - a) < .012)[0]
        if len(k) > 60: j = k[x[k] > np.quantile(x[k], .90)]; Z.append(a); Y.append(y[j].mean()); X.append((x[k].min() + x[k].max()) / 2)
    Z = np.array(Z); f_ = np.polynomial.Polynomial.fit(Z, Y, 5); OUTSEAM[g] = (f_, Z.min()); z = p.P[..., 2]; d = np.where(m & (g * p.P[..., 0] > np.interp(z, Z, X)), p.P[..., 1] - f_(z), 9.).astype(np.float32); a = np.abs(d); s = p.seed + 77
    p.h += -.0007 * bump(a, .0013) + .00035 * ss(.0155, .0125, a) + .0003 * np.exp(-a / .009) * ss(0, .003, a) * (.75 * wave(z, .0085, s) + .6 * wave(z, .021, s + 1)); th = np.zeros(m.shape, np.float32); pk = th
    if pocket:
        l = d + .0035 + .040 * np.clip((z - 1.018) / .155, 0, 1); on = ss(1.018, 1.021, z) * ss(1.180, 1.174, z) * (d < 1); pk = bump(l, .0012) * on; p.h += (-.0010 * bump(l, .0012) + .0006 * ss(.0, -.0025, l) * ss(-.0110, -.0085, l)) * on; r, th = p.stitch(np.where(d < 1, -l, 9.), z, .0065, pitch=.0032, long=.0024, wide=.0008, high=.0003); p.h += r * on; th = th * on
        for zb, lb in ((1.021, .0), (1.168, .0)): b = ss(.0052, .0042, np.abs(l - lb + .003)) * ss(.0014, .0009, np.abs(z - zb)) * (d < 1); p.h += .0004 * b; th = np.maximum(th, b)
    return th, pk


def hem(p, sides=None, where=None, allow=.032, lift=.0005, fell=.011, top=(), pitch=.0032, seed=0):
    """A turned hem: the allowance presses through, and the hand stitches that hold it pull small dents."""
    d, t, _ = p.edge(0, sides=sides, where=where); p.h += lift * ss(allow + .002, allow - .002, d) + .0003 * wave(t, .034, p.seed + seed) * np.exp(-np.abs(d) / .02)
    if fell: p.h -= .0004 * bump(d - allow + .003, .0018) * tick(t + .002 * wave(t, .05, p.seed), fell, .0022)
    return d, t, rows(p, d, t, top, pitch, seed=seed)


def raw(p, sides=None, where=None, reach=.0035, seed=0):
    """A cut edge that frays: how much loose thread there is at each point."""
    d, t, _ = p.edge(0, sides=sides, where=where); k = reach * np.maximum(1 + .75 * wave(t, .0045, p.seed + seed) + .4 * wave(t, .0016, p.seed + seed + 1), .12); m = ss(k, k * .25, d); p.h += m * (.00035 * wave(t, .0011, p.seed + seed + 2) - .0003); return d, t, m


def comps(S, name):
    """Middle, size and normal of every loose bit of a small part (eyelets, holes, rivets)."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    V, F = S.Z[name + "|DV"], S.Z[name + "|DF"]; n = len(V); l = cc(coo_matrix((np.ones(len(F) * 2), (F[:, :2].ravel(), F[:, 1:].ravel())), (n, n)), False)[1]; o = []
    for q in np.unique(l): P = V[l == q]; c = P.mean(0); u, s, vt = np.linalg.svd(P - c, full_matrices=False); o.append((c, np.linalg.norm(P - c, axis=1).max(), vt[2]))
    return o


def near_corner(S, p, board):
    """1 at the corners of a cover and along its broken edge, 0 three centimetres away. There the leather is scuffed to the suede, and nowhere else."""
    P = cloud(board); c = P.mean(0); w = np.linalg.svd(P - c, full_matrices=False)[2][:2]; q = (P - c) @ w.T; q = q / np.abs(q).max(0); pts = [P[(q @ s_).argmax()] for s_ in ((1, 1), (1, -1), (-1, 1), (-1, -1))]; br = [b.P[b.m][::60] for b in S.pieces(board) if b.name.endswith(":break")]
    return ss(.032, .008, away(p, np.concatenate([np.array(pts)] + br)) + .004 * p.n(.020, 663))


def middles(part, look="a"):
    """Middle and size of every loose bit of a part of the finished figure, for marks around buttons and the like."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    D = np.load(os.path.join(paint.G, "parts_%s.npz" % look))
    if part + "|LV" not in D: return []
    V, F, W = D[part + "|LV"], D[part + "|LF"], D[part + "|LW"]; n = W.max() + 1; f = W[F]; l = cc(coo_matrix((np.ones(len(f) * 2), (f[:, :2].ravel(), f[:, 1:].ravel())), (n, n)), False)[1][W]; return [(V[l == q].mean(0), np.linalg.norm(V[l == q] - V[l == q].mean(0), axis=1).max()) for q in np.unique(l)]


def along(S, k, n=8):
    """Points close together along a line that exists only in the texture."""
    V, F = S.Z[k + "|DV"], S.Z[k + "|DF"]; E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); a, b = V[E[:, 0]], V[E[:, 1]]; return np.concatenate([a + (b - a) * t for t in np.linspace(0, 1, n)])


def away(p, pts):
    """Distance of every point of the piece to a cloud of points."""
    d = np.full(p.m.shape, 9., np.float32); d[p.m] = cKDTree(pts).query(p.P[p.m], distance_upper_bound=.2, workers=2)[0]; return np.minimum(d, 9.)


def cloud(part, look="a", n=1):
    D = np.load(os.path.join(paint.G, "parts_%s.npz" % look)); return D[part + "|HV"][::n] if part + "|HV" in D else np.full((1, 3), 99.)


def splash(p, size, seed, share):
    """Drops: share is how much of the cloth they cover."""
    n = p.n(size * 24, seed, "spot") + .5 * p.n(size * 60, seed + 1, "spot"); return ss(2.2 - 1.6 * share, 2.6 - 1.6 * share, n)


def yarn(p, seed, wide=.0024, long=.045, lo=.8, hi=2.1):
    """Thick places in the yarn, lengthwise and crosswise: at arm's length they are what tells linen from leather. Returns both and the fine unevenness between them."""
    m = p.m; o = [np.zeros(m.shape, np.float32) for _ in range(3)]; c = np.full(int(m.sum()), p.seed * .37, np.float32)
    for k, (a, b) in enumerate(((p.x, p.y), (p.y, p.x))): Q = np.stack([a[m] / wide, b[m] / long, c + 5 * k], -1).astype(np.float32); o[k][m] = ss(lo, hi, paint.noise(Q, 24., seed + k, "spot")); o[2][m] += .7 * paint.noise(Q * np.float32([1.9, .5, 1]), 24., seed + 7 + k, "spot")
    return o


def crumple(p, size, seed, w, warp=.11):
    """Creases that stayed: nearly straight ridges that meet in corners, the way stiff cloth breaks. 1 on the ridge."""
    a, b = (warp * size * p.n(size * 5, seed + i, "calm") for i in (0, 1)); d1, d2, _ = cells(p.x + a + 7, p.y + b + 7, size, seed); return np.exp(-((d2 - d1) * size / w) ** 1.3)


def folds(p, n=0.0):
    """Where the cloth itself stands out and rubs (ridge), and where it falls in and keeps dust and dye (valley). Wear follows the folds, not a cloud."""
    return level(p.cv + 4 * n, p.m, .72, .985), 1 - level(p.cv + 4 * n, p.m, .015, .26)


# ------------------------------------------------------------------------------------------------ cloth
def strokes(p, seed, wide, long):
    """Short hairs lying side by side, all along the cloth."""
    m = p.m; o = np.zeros(m.shape, np.float32); Q = np.stack([p.x[m] / wide, p.y[m] / long, np.full(int(m.sum()), p.seed * .37, np.float32)], -1).astype(np.float32); o[m] = .8 * paint.noise(Q, 24., seed, "spot") + .5 * paint.noise(Q * np.float32([1.8, .55, 1]), 24., seed + 7, "spot"); return o


def wool(p, S, tone=None, inside=False, wet=True, fade=1.0, threads=(), rawm=None, olive=None, rub=None, nap=1.0, dye=0.0, fold=None):
    """Greatcoat wool, dyed black over olive in a bathtub. The dye did not reach into seams, folds and under flaps, and it bleaches on the shoulders first.
    The hem drinks water: dark and shiny below, a salt line where it dried, mud where her heels throw it.
    dye: how much of the edges in olive shows the old olive, 0 a few patches, 1 more than half. fold: places where the cloth lay folded in the bath."""
    P, z = p.P, p.P[..., 2]; n1, n2, n3 = p.n(.55, 41), p.n(.13, 42), p.n(.03, 43, "rough"); hair = np.clip(strokes(p, 45, .0019, .0085) + .55 * p.n(.016, 57, "rough"), -2, 2) * nap; flat = 1 if rub is None else 1 - .9 * np.clip(rub, 0, 1); p.h += .00003 * nap * p.n(.05, 44, "rough") + .00006 * n2 + .000040 * hair * flat  # milled cloth: no thread to be seen, only short hairs that mostly lie downwards
    if inside: c = dim(np.broadcast_to(hx("#403d31"), p.m.shape + (3,)), 1 + .045 * n1 + .03 * n2 + .05 * n3); c = lay(c, hx("#2b2925"), .22 * ss(.4, 1.6, n1 + .5 * n2)); ri, va = folds(p, n3); c = lay(c, hx("#555141"), .22 * ri); c = lay(c, hx("#28271f"), .35 * va); R = .93 + .02 * n3
    else:
        c = dim(np.broadcast_to(hx(tone or DYED), p.m.shape + (3,)), 1 + .03 * n1 + .03 * n3 + .085 * hair * flat); ri, va = folds(p, .5 * n3); c = lay(c, hx("#3b3937"), .20 * ri); c = lay(c, hx("#1a1919"), .45 * va); sg_ = np.sign(P[..., 0]); outer = ss(.10, .75, p.N[..., 0] * sg_ * .886 + p.N[..., 2] * .457) * ss(.185, .235, np.abs(P[..., 0])) * ss(1.02, 1.32, z); f = fade * np.maximum(ss(.10, .75, p.N[..., 2]) * ss(1.32, 1.48, z), .72 * outer) * np.clip(.85 + .20 * n1, 0, 1); c = lay(c, hx("#474541"), .60 * f); R = .95 + .02 * n3  # sun and rain take the dye from the shoulders and the outer side of the sleeves first
        o = np.zeros(p.m.shape, np.float32)
        w1, w2 = p.n(.17, 48, "calm"), p.n(.050, 46, "calm"); reach = .0040 + .0090 * np.clip(.5 + .5 * w2, 0, 1); here = ss(.55, 1.55, w1 + .25 * w2 + 1.1 * dye)
        for d in (olive if olive is not None else [p.edge(1)[0], p.edge(0)[0]]): a = np.abs(d); o = np.maximum(o, np.exp(-(a / reach) ** 1.6) * here)
        if fold is not None: o = np.maximum(o, fold * np.clip(.60 + .35 * w2, 0, 1))
        c = lay(c, hx(OLIVE), .44 * o); deep = ss(.50, .18, p.ao) * np.clip(.5 + .3 * n1, 0, 1); c = lay(c, hx("#37332b"), .28 * deep)  # never a line along an edge: patches a finger wide and soft, a shade browner than the black, where the cloth lay folded in the bath
    if rawm is not None: bare = ss(.0, 1.2, p.n(.12, 50, "calm")); c = lay(c, hx("#3b3a38"), .50 * rawm); c = lay(c, hx("#625a47"), .62 * rawm * bare); R = R + .04 * rawm  # cut before the bath in some places, after it in others
    if rub is not None:  # nap worn down to the weave shines a little and is paler; round about the loose hairs have balled into pills
        c = lay(c, hx("#363431"), .42 * rub); R = R - .10 * rub; p.h -= .00012 * rub; pill = ss(1.75, 2.5, p.n(.060, 58, "spot")) * ss(.03, .30, rub) * ss(.95, .55, rub) * np.clip(.6 + .5 * n2, 0, 1); p.h += .00026 * pill; c = lay(c, hx("#3a3a38"), .45 * pill); R = R + .10 * pill
    D = np.ones(p.m.shape, np.float32)
    if wet:
        dh = np.abs(p.edge(0, sides=(2,))[0]); q0 = np.where(dh < 1, .5 * (z - .40) + .5 * (dh - .095), z - .40) - .014 * p.n(1.10, 41, up=.1) - .003 * p.n(.40, 42, up=.1); w = ss(0, .30, -q0); soak = ss(.74, .20, z + .045 * n1 + .012 * n2); c = dim(c, 1 - .05 * ss(1.14, 1.02, z) - .20 * soak); R = R - .20 * w * np.clip(.8 + .3 * n2, 0, 1); D = D - .55 * w; c = lay(c, hx("#7d796a"), .095 * np.exp(-np.maximum(-q0, 0) / .050) * ss(.016, -.012, q0) * np.clip(.85 + .22 * p.n(.50, 47, "calm"), 0, 1))  # one broad soft edge all the way round: it follows the hem, and climbs where the cloth drags
        back = ss(-.25, .7, p.N[..., 1]); mud = ss(.35, .10, z + .05 * n1) * np.clip(.35 + .30 * n2 + .20 * n3 + .25 * back, 0, 1); dr = splash(p, .006, 48, .38 * np.exp(-np.maximum(z - .12, 0) / .10)) * ss(.30, .14, z); mud = np.maximum(mud * .75, dr * .7); c = lay(c, hx("#383128"), .60 * mud); R = R + .18 * mud * (1 - .5 * w); p.h += .00006 * dr
    for th, col in threads: c = lay(c, hx(col), .9 * th); R = R - .10 * th
    return c, np.clip(R, .30, 1), D * (1 if rub is None else 1 - .35 * np.clip(rub, 0, 1))


def pocketmark(p, c0, c1, z0, z1):
    return None


def linen(p, S, grime=(), seed=0, top=(), base=LINEN, creases=1.0, topcol="#7a7261"):
    """Linen washed for twenty years. Yellow where it touches her, grey where the world does, sharp little creases that never leave."""
    n1, n2, n3 = p.n(.35, 61 + seed), p.n(.09, 62 + seed), p.n(.022, 63 + seed, "rough"); r1, r2 = (1 - np.minimum(np.sqrt(p.n(z_, k_ + seed, "calm") ** 2 + .045) - .21, 1) for z_, k_ in ((.30, 64), (.19, 65))); up_, cross_, fine = yarn(p, 66 + seed, wide=.0011, long=.012); cr = creases * np.maximum(crumple(p, .058, 67 + seed, .0085) * ss(-.15, .75, n1), .6 * crumple(p, .034, 68 + seed, .0060) * ss(.05, .9, -n1 + .5 * n2)); p.h += creases * (.00050 * r1 ** 2 * ss(-.3, 1.0, n1) + .00028 * r2 ** 2 * ss(-.1, 1.1, -n1)) + .00070 * cr + .00003 * (up_ + cross_) + .000020 * fine; hol = np.clip(1 - 1.6 * np.abs(cr - .28), 0, 1) * ss(.02, .12, cr)
    c = dim(np.broadcast_to(hx(base), p.m.shape + (3,)), 1 + .032 * up_ - .030 * cross_ + .025 * fine + .02 * n3); ri, va = folds(p); c = lay(c, hx("#bdb4a0"), .18 * ri + .10 * ss(.55, 1.0, cr)); c = lay(c, hx("#7b7361"), .32 * va + .18 * hol); c = lay(c, hx("#7c7463"), .40 * ss(.75, .35, p.ao))
    for m, col, k in grime: c = lay(c, hx(col), k * np.clip(m * (1 + .35 * n2 + .2 * n3), 0, 1))
    for th in top: c = lay(c, hx(topcol), .55 * th)
    return c, np.clip(.82 + .03 * n3, .5, 1), np.ones(p.m.shape, np.float32)


def pressed(p, z0):
    """The crease that the iron left in front and behind: a quarter of the leg's width from the seam, straight along the thread. Two winters later it is a soft low ridge, best to be seen at the knee, and one leg was always ironed with less care. Returns the distance from it and its strength."""
    m = p.m & (np.abs(p.P[..., 2] - z0) < .02)
    if m.sum() < 50: return None
    lo, hi = p.x[m].min(), p.x[m].max(); q = (hi - lo) / 4; z = p.P[..., 2]; left = p.P[..., 0][p.m].mean() > 0; o = .0060 if left else -.0040; w = .0016 * p.n(.40, 77, "calm"); return np.minimum(np.abs(p.x - lo - q - o + w), np.abs(p.x - hi + q - o + w)), (.95 if left else .60) * np.exp(-((z - (.52 if left else .46)) / (.30 if left else .24)) ** 2) * (1 - .55 * np.exp(-((z - .565) / .055) ** 2)) * np.clip(.80 + .30 * p.n(.16, 79, "calm"), 0, 1)


def twill(p, S, col=SLATE, wet=.0, seed=0, threads=(), rub=None, shine=0.0, flat=None, press=None):
    """Trouser cloth. Shiny where she sits and kneels, dusty at the turn-ups."""
    z = p.P[..., 2]; n1, n2, n3 = p.n(.45, 71 + seed), p.n(.10, 72 + seed), p.n(.026, 73 + seed, "rough"); u_ = (p.x * .891 + p.y * .454) / .0032 % 1; ri_ = np.maximum(bump(u_ - .30, .155), .92 * bump(u_ - .70, .155)); lv = np.clip(.75 + .30 * p.n(.030, 74 + seed) + .20 * n3, .2, 1.3); p.h += .00005 * n2 + .00002 * n3 + .00023 * ri_ * lv * (1 - (.7 * np.exp(-(np.abs(flat) / .006) ** 2) if flat is not None else 0)); c = dim(np.broadcast_to(hx(col), p.m.shape + (3,)), 1 + .32 * (ri_ - .55) * lv + .04 * n3); ri, va = folds(p); bent = np.clip(np.exp(-((z - .535) / .075) ** 2) + .9 * np.exp(-((z - .95) / .085) ** 2) + .25, 0, 1); cr = crumple(p, .046, 81 + seed, .0075) * bent * ss(-.5, .5, n2); p.h += .00080 * cr; c = lay(c, hx("#4c5050"), .16 * ri + .16 * ss(.5, 1.0, cr)); c = lay(c, hx("#232424"), .30 * va + .22 * np.clip(1 - 1.6 * np.abs(cr - .28), 0, 1) * ss(.02, .12, cr)); R = .92 + .02 * n3  # creases sit where she bends, behind the knee and in the hip. Cavalry twill, cords in pairs, steep; dyed in the yarn: it does not fade on its folds like denim
    knee = np.exp(-((z - .56) / .07) ** 2) * ss(.2, .8, -p.N[..., 1]); seat = np.exp(-((z - .93) / .08) ** 2) * ss(.2, .8, p.N[..., 1]); sd_ = 1 if p.P[..., 0][p.m].mean() > 0 else -1; lap = np.exp(-((z - .77) / .11) ** 2) * ss(.25, .85, -p.N[..., 1]); inner = np.exp(-((z - .85) / .09) ** 2) * ss(.25, .85, -sd_ * p.N[..., 0]); s = np.clip(seat + .50 * lap + .65 * inner, 0, 1) * np.clip(.8 + .3 * n2, 0, 1); c = lay(c, hx("#2a2e30"), .30 * s); R = R - .32 * s; p.h -= .00014 * ri_ * s  # sat smooth on the seat and where the thighs rub: it shines, it is not paler
    kn_ = knee * np.clip(.78 + .35 * n2 + .22 * n3, 0, 1); c = lay(c, hx("#5b5f5e"), .36 * kn_); R = R - .07 * kn_; p.h -= .00006 * ri_ * kn_  # the knees have knelt on the floor of a stack room: the nap is off and the dye with it
    if press is not None: p.h += .00046 * press[1] * bump(press[0], .0036); c = lay(c, hx("#54585a"), .36 * press[1] * bump(press[0], .0056))
    if rub is not None: R = R - .15 * rub
    if wet: w = ss(wet + .08 + .04 * n1, wet - .10, z); c = dim(c, 1 - .2 * w); R = R - .25 * w; m = np.maximum(ss(wet, wet - .12, z + .03 * n1) * np.clip(.4 + .4 * n2, 0, 1), splash(p, .005, 78 + seed, .35) * ss(wet + .15, wet - .02, z)); c = lay(c, hx("#5a4e3c"), .6 * m); R = R + .1 * m
    c = lay(c, hx("#24221f"), .35 * ss(.7, .3, p.ao))
    for th, k in threads: c = lay(c, hx(k), .8 * th)
    return c, np.clip(R, .3, 1), np.ones(p.m.shape, np.float32)


def herring(x, y, w=.0120, pitch=.048 / 12):
    """Herringbone: columns w wide, ribs slanting left and right in turn. (light or dark thread, relief)"""
    k = np.floor(x / w); f = x / w - k; s = np.where(k % 2 == 0, f, 1 - f); q = (y / pitch + s * 3.0 + (k % 2) * .5) % 1; rib = .5 - .5 * np.cos(2 * np.pi * q); col = ss(0, .10, f) * ss(1, .90, f); return rib * (.35 + .65 * col), col


def tweed(p, S, threads=(), rub=None, seed=0, dirt=None, fade=None):
    """Harris tweed from 1911: brown and near-black yarn, with odd nubs of rust, moss and blue that a cheap cloth does not have."""
    n1, n2, n3 = p.n(.40, 81 + seed), p.n(.10, 82 + seed), p.n(.018, 83 + seed, "rough"); rib, col = herring(p.x, p.y); far = p.mpp > .0015; k = .26 if far else .50; lv = np.clip(.85 + .35 * p.n(.040, 84 + seed) + .15 * n3, .35, 1.2)
    c = np.broadcast_to(hx("#5a4937"), p.m.shape + (3,)) * (1 - k * rib * lv)[..., None] + hx("#2a2521") * (k * rib * lv)[..., None]; c = dim(c, 1 + .015 * n1 + .06 * n3); ri, va = folds(p, .5 * n3); c = lay(c, hx("#74654e"), .16 * ri); c = lay(c, hx("#2a241b"), .24 * va)
    nub = p.n(.062, 87 + seed, "spot"); who = 1.2 * p.n(.013, 88 + seed)
    for col_, lo, hi in (("#8a4a24", .45, 9), ("#66703a", -.45, .45), ("#4f5c68", -9, -.45)): c = lay(c, hx(col_), .80 * ss(1.75, 2.2, nub) * ((who > lo) & (who <= hi)))
    c = lay(c, hx("#a39678"), .70 * ss(2.0, 2.5, p.n(.055, 89 + seed, "spot"))); p.h += .00020 * (rib - .5) * (0 if far else 1) + .00010 * n2 + .00018 * ss(2.2, 2.8, nub); R = .93 + .02 * n3
    up = ss(.35, .9, p.N[..., 2]); c = lay(c, hx("#665847"), .22 * up)
    if fade is not None: c = dim(lay(c, hx("#85795f"), .17 * fade), 1 + .06 * fade)  # two owners' summers
    if rub is not None: c = lay(c, hx("#675845"), .35 * rub); R = R - .18 * rub; p.h -= .00012 * rub
    c = lay(c, hx("#231d17"), .45 * ss(.72, .30, p.ao))
    if dirt is not None: c = lay(c, hx("#3a3026"), .5 * dirt)
    for th, q in threads: c = lay(c, hx(q), .9 * th)
    return c, np.clip(R, .4, 1), np.ones(p.m.shape, np.float32) * (1 if rub is None else 1 - .6 * np.clip(rub, 0, 1))


def knit(p, S, col, rib=.0032, seed=0, deep=1.0):
    """Knitted: little V's in columns."""
    a, b = axes(p); k = np.floor(b / rib); f = b / rib - k; v = (a / (.0026 * rib / .0032) + 1.1 * np.abs(f - .5) * 2) % 1; h = np.sqrt(np.clip(1 - (np.abs(f - .5) / .5) ** 2, 0, 1)) * (.55 + .45 * np.sin(2 * np.pi * v)); n1, n2 = p.n(.2, 91 + seed), p.n(.03, 92 + seed, "rough"); p.h += .00045 * deep * h + .0002 * n1
    c = dim(np.broadcast_to(hx(col), p.m.shape + (3,)), (.88 - .16 * deep) + (.04 + .34 * deep) * h + .04 * n1 + .06 * n2); c = lay(c, hx("#151618"), .4 * ss(.7, .3, p.ao)); return c, .93 + .02 * n2, .4 * np.ones(p.m.shape, np.float32)


# ------------------------------------------------------------------------------------------------ leather, metal, thread, paper, wood
STRAPS = dict(crack=.35, rough=.70, grain=.40, wear=1.0, thread="#4a3c2a", cloud=.33)  # flat: no crumple, or a strap in grazing light turns to foil
BELT = dict(crack=.30, rough=.60, grain=.30, wear=.8, thread="#4a3c2a", cloud=.30, rim=1.0)  # harness leather, waxed for the army and greased by every hand since: smooth, with polished edges
DRY = dict(crack=.90, rough=.86, grain=.75, wear=1.2, thread="#7a6a4c", cloud=.35)  # the satchel's straps: cheap calf that never saw any grease
def hide(p, col, worn="#7d5c3e", dark="#1d130d", rough=.48, crack=1.0, crackdir=None, seed=0, edge=True, crease=.0032, wear=1.0, stitches=None, grain=1.0, thread="#8a7a58", cloud=1.0, rim=0.0):
    """Leather: a creased line beside the cut edge, burnished dark on the edge itself, cracked where it bends, pale where it rubs."""
    n1, n2, n3 = p.n(.22, 101 + seed), p.n(.05, 102 + seed), p.n(.014, 103 + seed, "rough"); d1, d2, _ = cells(p.x + .0015 * n2, p.y + .0015 * p.n(.05, 104 + seed), .0019, seed); p.h += grain * (.00006 * ss(0, .5, d2 - d1) + .00008 * n2)
    c = dim(np.broadcast_to(hx(col), p.m.shape + (3,)), 1 + cloud * (.10 * n1 + .08 * n2) + .05 * n3 - .06 * grain * ss(.25, 0, d2 - d1)); R = rough + .04 * cloud * n1 + .04 * n3
    if np.any(crack):
        a, b = axes(p) if crackdir is None else crackdir; m = p.m; P = np.stack([a * 7.0, b * 1.1, p.P[..., 2] * .3 + p.seed * .01], -1); q = np.zeros(p.m.shape, np.float32); q[m] = 1 - np.minimum(np.abs(paint.noise(P[m], .22, 105 + seed)), 1); q2 = q ** 14 * ss(.1, 1.3, n1 + .5 * n2) * crack; p.h -= .00035 * q2; c = lay(c, hx(dark), .75 * q2); R = R + .15 * q2
    if edge:
        d, t, _ = p.edge(0);
        if crease: p.h -= .00035 * bump(d - crease, .0006); c = lay(c, hx(dark), .45 * bump(d - crease, .0007))
        e = ss(.0014, .0002, d); c = lay(c, hx(dark), .55 * e); R = R - .10 * e
        if rim: q = bump(d - .0021, .0011) * np.clip(.55 + .55 * p.n(.030, 108 + seed), 0, 1) * rim; c = lay(c, hx("#8f6d49"), .50 * q); R = R - .22 * q  # beside the dark cut edge ten thousand touches have polished it pale
        if stitches: th = rows(p, d, t, stitches, pitch=.0036, wide=.0008, high=.0003); c = lay(c, hx(thread), .85 * th); R = R + .2 * th
    w = wear * level(p.cv + 18 * n3 + 10 * n2, p.m, .88, .995) * np.clip(.7 + .5 * n2, 0, 1); c = lay(c, hx(worn), .6 * w); R = R + .10 * w; c = lay(c, hx(dark), .5 * ss(.72, .30, p.ao)); scr = 1 - np.minimum(np.abs(p.n(.35, 107 + seed, "rough")), 1); c = lay(c, hx(worn), .25 * wear * scr ** 22); return c, np.clip(R, .22, 1), (.6 if grain > .5 else .16) * np.ones(p.m.shape, np.float32)


def brass(p, seed=0, rough=.36, green=1.0, bright=None):
    """Brass: brown, bright only where a thumb goes, green in the creases."""
    n1, n2, n3 = p.n(.06, 121 + seed), p.n(.018, 122 + seed), p.n(.006, 123 + seed, "rough"); w = level(p.cv + 60 * n2, p.m, .55, .97); lo = np.maximum(ss(.84, .46, p.ao), .8 * level(-p.cv + 40 * n2, p.m, .74, .98)) * np.clip(.72 + .5 * n2, 0, 1) * green
    c = dim(np.broadcast_to(hx("#796743"), p.m.shape + (3,)), 1 + .10 * n1 + .10 * n2); c = lay(c, hx("#54432b"), .72 * ss(-.7, 1.1, n1 + n2)); c = lay(c, hx("#8c7548"), .30 * w * np.clip(.35 + .9 * n1, 0, 1)); R = rough + .10 * n2 + .05 * n3 - .04 * w; M = np.ones(p.m.shape, np.float32)
    if bright is not None: c = lay(c, hx("#c9ad68"), .7 * bright); R = R - .10 * bright
    c = lay(c, hx(VERDI), .84 * lo); M = M - .85 * lo; R = R + .35 * lo; p.h += .00006 * n2 + .00005 * lo * n3; return c, np.clip(R, .18, .95), M


def iron(p, seed=0, rust=.35, base="#57504a", lo=.60, hi=.98, shine=.5):
    """Iron, oiled by somebody who cares; it rusts only where it is wet every day."""
    n1, n2, n3 = p.n(.10, 131 + seed), p.n(.02, 132 + seed), p.n(.006, 133 + seed, "rough"); c = dim(np.broadcast_to(hx(base), p.m.shape + (3,)), 1 + .10 * n1 + .10 * n2); w = level(p.cv + 50 * n2, p.m, lo, hi); c = lay(c, hx("#8a8278"), shine * w); r = np.clip(ss(.4, 1.6, n1 + n2 * .8 + rust) + .5 * ss(.7, .35, p.ao), 0, 1) * rust * 2; r = np.clip(r, 0, 1); c = lay(c, hx("#5c3520"), .65 * r); p.h += .00010 * n3 * (.4 + r); return c, np.clip(.46 + .08 * n2 + .30 * r - .08 * w, .25, .95), 1 - .8 * r


def cord(p, col, ply=.0022, seed=0, dirty=.35, waxed=True):
    """Twisted thread: slanting strands."""
    a, b = axes(p); q = np.sin(2 * np.pi * (a / ply + b / (ply * .9))); n2 = p.n(.03, 141 + seed); p.h += .00018 * q; c = dim(np.broadcast_to(hx(col), p.m.shape + (3,)), .86 + .16 * q + .08 * n2); c = lay(c, hx("#3a3122"), dirty * np.clip(ss(-.6, 1.4, n2) + ss(.8, .4, p.ao), 0, 1)); return c, np.full(p.m.shape, .62 if waxed else .85, np.float32), None


def disc(p):
    """Middle and size of the front of a button on the sheet."""
    n = p.N[p.m].mean(0); n = n / np.linalg.norm(n); f = p.m & (p.N @ n > .90); f = f if f.sum() > 30 else p.m; r, c = np.nonzero(p.m); x0, x1, y0, y1 = (g(q) for q in (p.x[r, c], p.y[r, c]) for g in (np.min, np.max)); return (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2


def button(p, col, holes=4, seed=0, r0=.0085, rough=.34, streak=True):
    """Horn or bone: a dished face, four holes, thread in them."""
    x0, y0, s = disc(p); x, y = p.x - x0, p.y - y0; q = np.hypot(x, y); s = s * .62; n2 = p.n(.02, 151 + seed); p.h += .0006 * ss(.55 * s, .75 * s, q) * ss(1.02 * s, .9 * s, q); c = dim(np.broadcast_to(hx(col), p.m.shape + (3,)), 1 + .14 * n2 + (.12 * np.sin(x * 2600 + 3 * n2) if streak else 0)); th = np.zeros(p.m.shape, np.float32)
    for i in range(holes): a = np.pi / 4 + i * np.pi / 2; u, v = np.cos(a) * .24 * s, np.sin(a) * .24 * s; m = ss(.12 * s, .08 * s, np.hypot(x - u, y - v)); p.h -= .0008 * m; c = lay(c, hx("#0f0c0a"), .9 * m)
    for sg in (-1, 1): m = ss(.055 * s, .035 * s, np.abs(x - y * sg) / 1.414 if holes == 4 and sg > 0 else np.full_like(x, 9.)) * (q < .34 * s); th = np.maximum(th, m); p.h += .0004 * m
    c = lay(c, hx("#7d7052"), .9 * th); return c, np.clip(rough + .06 * n2 + .4 * th, .2, 1)


def scuffs(p, seed, wide=.00042, long=.011, lo=1.5, hi=2.3):
    """Fine short scratches in two or three directions, as a book gets them on shelves and tables: thin and pale, never blotches."""
    m = p.m; o = np.zeros(m.shape, np.float32); a, b = axes(p)
    for k, w in enumerate((18, 71, 128)): s_, c_ = np.sin(np.radians(w)), np.cos(np.radians(w)); Q = np.stack([(a[m] * c_ + b[m] * s_) / wide, (b[m] * c_ - a[m] * s_) / long, np.full(int(m.sum()), p.seed * .37 + 9 * k)], -1).astype(np.float32); o[m] = np.maximum(o[m], ss(lo, hi, paint.noise(Q, 24., seed + k, "spot")))
    return o * np.clip(.55 + .6 * p.n(.045, seed + 5), .1, 1)


def paper(p, col=PAPER, seed=0, edge=.004, stain=1.0):
    """Paper that got damp: brown at the edges, foxed."""
    n1, n2, n3 = p.n(.12, 161 + seed), p.n(.03, 162 + seed), p.n(.008, 163 + seed, "rough"); d = p.edge(0)[0]; e = np.exp(-np.maximum(d, 0) / edge) * np.clip(.7 + .4 * n2, 0, 1); c = dim(np.broadcast_to(hx(col), p.m.shape + (3,)), 1 + .04 * n1 + .04 * n2 + .03 * n3); c = lay(c, hx("#7b6341"), .55 * e); c = lay(c, hx("#8a6a3e"), .45 * stain * ss(1.7, 2.6, p.n(.09, 164 + seed, "spot"))); t = bump(n1 - .6, .10); c = lay(c, hx("#80683f"), .40 * stain * t); c = lay(c, hx("#4a3a26"), .5 * ss(.6, .2, p.ao)); p.h += .00010 * n2; return c, np.clip(.88 + .03 * n3, 0, 1)


def wood(p, along, across, seed=0, fresh=.5):
    """Oak split along its grain: pale splinters where it broke, brown where it is old."""
    m = p.m; Q = np.stack([along * 1.3, across * 16.0, p.P[..., 1] * 8.0], -1); g = np.zeros(m.shape, np.float32); g[m] = paint.noise(Q[m], .5, 171 + seed, "rough"); g2 = np.zeros(m.shape, np.float32); g2[m] = paint.noise(Q[m] * [1, 2.6, 2.6], .5, 172 + seed, "rough"); n1 = p.n(.07, 173 + seed); p.h += .00045 * g + .00022 * g2; c = dim(np.broadcast_to(hx(OAK), m.shape + (3,)), 1 + .13 * g + .09 * g2); c = lay(c, hx("#3c2a1b"), .7 * ss(.2, 1.4, -g + .4 * n1 - fresh)); c = lay(c, hx("#a88a5e"), .5 * ss(.5, 1.6, g + fresh - .4)); c = lay(c, hx("#2a1d13"), .6 * ss(.65, .25, p.ao)); return c, np.clip(.84 + .04 * g, 0, 1)


# ------------------------------------------------------------------------------------------------ the sheets
def strapline(p, name, look, reach):
    """Where a strap lies: 1 under it, fading beside it."""
    d = away(p, cloud(name, look, 5)); return ss(reach, .004, d)


def coat_sheet(S):
    but = middles("buttons"); cross = cloud("cross", n=4); chain = cloud("swag", n=6); wrap = cloud("wrap", n=9)
    for p in S.pieces("coat"):
        inside = p.name.endswith(":in"); part = p.name.split(".")[1].split(":")[0]
        if inside:
            d, t, th = hem(p, allow=.034, lift=.0007, fell=.012); c, R, D = wool(p, S, inside=True); fold = ss(.036, .033, d); c = dim(c, 1 - .10 * fold); f = tick(t, .012, .0016) * bump(d - .031, .0022); c = lay(c, hx("#5d5647"), .6 * f); p.h += .0003 * f; p.put(c, R, 0, D); continue
        ths = []; P = p.P; d1, t1, th1 = seams(p, allow=.014, pucker=.00055); rm = None; olive = [d1, p.edge(0)[0]]
        if part in ("LeftFront", "LeftBack"):
            # the left hem is the old one, and there is type from the university press sewn into it so that it hangs straight in the wind
            d, t, th = hem(p, sides=(2,), allow=.036, top=(.0355,), pitch=.0045); box, foot_, tack = type_(p, t, d, ss(-.02, .02, p.n(.17, 13) + .28)); p.h += .00088 * box - .00030 * foot_ + .00022 * tack; ths += [(th, SEWN), (tack, HAND)]
            if part == "LeftFront": d, t, th = hem(p, sides=(3,), allow=.060, fell=0, lift=.0003, top=(.0085,)); ths.append((th, SEWN))
        if part == "RightFront":  # cut level at the hip with bookbinder's shears, in short bites
            d, t, rm = raw(p, sides=(2,)); d, t, th = hem(p, sides=(3,), allow=.060, fell=0, lift=.0003, top=(.0085,)); ths.append((th, SEWN))
        if part == "RightBack": d, t, rm = raw(p, sides=(2,), reach=.006); d, t, r2 = raw(p, sides=(1,), where=lambda P, Q: P[:, 2] < .93, reach=.0045, seed=3); rm = np.maximum(rm, r2)
        if part == "RightSleeve": d, t, rm = raw(p, sides=(2,), reach=.0065)
        if part in ("LeftBack", "RightBack"): d, t, th = hem(p, sides=(3,), allow=.016, fell=0, lift=.0004, where=lambda P, Q: P[:, 2] > 1.2); ths.append((th, SEWN))
        rub = np.zeros(p.m.shape, np.float32); dc = away(p, cross); rub = np.maximum(rub, ss(.012, .001, dc) * .9)  # the nap is pressed flat under the cross strap
        if part in ("LeftFront", "LeftBack"): db = away(p, wrap); rub = np.maximum(rub, ss(.052, .034, db) * ss(.012, .028, db) * .7 * np.clip(.5 + .6 * p.n(.05, 5), 0, 1))  # a ring round the place where the book beats against the thigh
        if part == "LeftSleeve":
            n = p.n(.05, 6); el = np.exp(-(np.linalg.norm((P - np.array([.318, .064, 1.240])) * [1, 1, .72], axis=-1) / .062) ** 2); rub = np.maximum(rub, 1.15 * el * np.clip(.8 + .3 * n, 0, 1))
        z_ = P[..., 2]; wd = np.clip(.75 + .40 * p.n(.07, 14), 0, 1)
        if part != "LeftSleeve" and part != "RightSleeve": rub = np.maximum(rub, .85 * ss(.016, .0, np.maximum(1.133 - z_, z_ - 1.210)) * wd)  # the belt has lain there for ten years
        if part in ("LeftBack", "RightBack"): rub = np.maximum(rub, .95 * np.exp(-((z_ - .945) / .085) ** 2 - ((np.abs(P[..., 0]) - .055) / .070) ** 2) * ss(.1, .6, p.N[..., 1]) * wd)  # the seat of a coat that is never taken off
        rub = np.clip(rub, 0, 1); da = p.edge(1, where=lambda P, Q: (np.abs(P[:, 0]) > .125) & (P[:, 2] > 1.30))[0]; fo = .85 * ss(.013, .003, np.abs(da) + .002 * p.n(.03, 52, "calm")) * ss(-.4, 1.0, p.n(.15, 51, "calm"))  # round the armhole
        if part in ("LeftFront", "RightFront"): fo = np.maximum(fo, .9 * ss(.013, .004, away(p, cloud("flap" + part[:-5], n=5)) + .002 * p.n(.02, 53, "calm")) * ss(-.9, .7, p.n(.07, 54, "calm")))  # under the flaps of the pockets
        if part in ("LeftBack", "RightBack") and "pleatlow|DV" in S.Z: fo = np.maximum(fo, .8 * ss(.011, .002, away(p, along(S, "pleathigh")) + .002 * p.n(.03, 55, "calm")) * ss(.98, 1.05, z_) * ss(1.16, 1.12, z_))  # and at the top of the pleats
        c, R, D = wool(p, S, threads=ths, rawm=rm, olive=olive, rub=rub, fold=fo)
        if part in ("LeftFront", "LeftBack"): lie = ss(.062, .002, db + .016 * p.n(.09, 71, "calm")); c = dim(c, 1 - .17 * lie); R = np.minimum(R + .03 * lie, 1)  # and under the book, where no light ever comes and the wool is always damp, it stays black
        if part == "LeftSleeve": c, R, D = patch(p, c, R, D, (.2335, .003, 1.424))
        if part in ("LeftFront",):  # rust from the reading room chain
            dr = away(p, chain); st = ss(.006, .0005, dr) * np.clip(.5 + .6 * p.n(.04, 9), 0, 1); c = lay(c, hx("#5a3a24"), .55 * st)
            for (b, r) in but:  # worked buttonholes for the buttons near the edge
                q = P - b; dist = np.linalg.norm(q, axis=-1); de = p.edge(0, sides=(3,))[0]; near = dist < .06
                if not near[p.m].any() or de[p.m & (dist < .02)].size == 0 or de[p.m & (dist < .02)].min() > .05: continue
                x = np.where(near, q[..., 0], 9.); z = q[..., 2]; hole = (np.abs(x - .004) < .017); lip = bump(np.abs(z) - .0014, .0009) * hole; p.h += .0005 * lip - .0008 * bump(z, .0007) * hole; c = lay(c, hx("#3e392f"), .8 * lip); c = lay(c, hx("#0c0c0d"), .8 * bump(z, .0007) * hole)
        if part in ("LeftBack", "RightBack") and "pleatlow|DV" in S.Z:  # the pleats sewn down under the belt: one sheet of wool really lies on the other, with a pressed lip and a dark line under it
            lo_, hi_ = away(p, along(S, "pleatlow")), away(p, along(S, "pleathigh")); p.h += .0002 * bump(hi_ - .0012, .0012) - .0003 * bump(lo_, .0010); c = lay(c, hx("#121213"), .75 * bump(lo_, .0012)); c = lay(c, hx("#43423c"), .45 * bump(hi_, .0012))
        for (b, r) in but:  # the cloth sinks under each button
            dist = np.linalg.norm(P - b, axis=-1); p.h -= .0010 * np.exp(-(dist / .016) ** 2); c = dim(c, 1 - .35 * ss(.0155, .0115, dist))
        p.put(c, R, 0, D)
    for p in S.pieces("lapelLeft", "lapelRight"): d, t, th = hem(p, allow=.045, fell=0, lift=.0003, top=(.0085,)); dn = p.edge(0, sides=(3,))[0]; c, R, D = wool(p, S, wet=False, threads=[(th, SEWN)], olive=[np.where(np.abs(dn) < np.abs(d) + .002, d, 9.)], dye=.45); p.put(c, R, 0, D)  # olive only along the fold next to the shirt, where the dye never came
    for p in S.pieces("turnback", "gusset", "cuff"):
        d, t, th = hem(p, allow=.030, fell=.012, lift=.0006); q_ = p.stitch(d, t, .0272, pitch=.0098, long=.0064, wide=.0011, high=.00040, slant=.55, wob=1.1, seed=7) if p.name == "turnback" else None
        if q_ is not None: on = p.rnd(np.floor(t / .0098), 31) > .13; p.h += on * (q_[0] - .00055 * bump(d - .0272, .0030) * (.5 + .5 * q_[1]))  # long slanting stitches by hand; each pulls the cloth in, one here and there has torn
        c, R, D = wool(p, S, inside=True, wet=p.name == "turnback"); f = q_[1] * on if q_ is not None else tick(t, .012, .0016) * bump(d - .027, .0020); c = lay(c, hx("#706853" if q_ is not None else "#867c62"), (.8 if q_ is not None else .7) * f)
        if p.name == "cuff":  # the cuff is where the olive cloth meets the day: greasy at the fold, an ink stain from the desk
            low, _ph = turnfold(p); g = ss(.014, .001, low) * np.clip(.6 + .5 * p.n(.05, 5), 0, 1); c = lay(c, hx("#26241c"), .5 * g); R = R - .12 * g; q = np.linalg.norm(p.P - np.array([.405, -.085, 1.075]), axis=-1) + .004 * p.n(.04, 6); ink = ss(.017, .013, q); c = lay(c, hx("#15161f"), .75 * ink)
        if p.name == "gusset": c = lay(c, hx("#292622"), .45 * ss(.85, .5, p.ao))
        p.put(c, R, 0, D)
    for p in S.pieces("bands"):  # cut from the folio's own spine: two blind lines and a trace of gold across, holes where the thread bites
        if p.name.endswith(":cap"): c, R, D = hide(p, "#5a3524", crack=0, edge=False); p.put(c, R, 0, D); continue
        a, b = axes(p); g = p.n(.03, 7); L = np.ptp(a[p.m]); u = np.abs(a); fl = sum(bump(u - o, .0006) for o in (.012, .0145, .030)); p.h -= .0004 * fl; c, R, D = hide(p, "#3a251c", worn="#69462f", edge=False, seed=int(p.k), rough=.66); gold = fl * ss(.4, 1.2, g); c = lay(c, hx("#8a7040"), .55 * gold); hol = tick(b, .0052, .0007) * bump(u - (L / 2 - .010), .0010); p.h -= .0006 * hol; c = lay(c, hx("#0d0908"), .8 * hol); p.put(c, np.clip(R, .55, 1), .5 * gold, D)
    for p in S.pieces("lacing", "whip"): c, R, _ = cord(p, "#a89a78", dirty=.45); p.put(c, R, 0, 0)
    for p in S.pieces("bthreads"): c, R, _ = cord(p, "#39352c"); p.put(c, R, 0, 0)
    for p in S.pieces("buttons", "flapbLeft", "epbLeft", "epbRight"): p.put(*eagle(p))
    for p in S.pieces("flapbRight"): c, R = button(p, "#3a2a1c"); p.put(c, R, 0, 0)  # one is not from the army
    for p in S.pieces("flapLeft", "flapRight", "epauletteLeft", "epauletteRight"):
        d, t, th = hem(p, allow=.011, fell=0, lift=.0004, top=(.0060,)); up = p.name.startswith("epau"); rub = ss(.012, .001, away(p, cross)) if up else None; c, R, D = wool(p, S, wet=False, threads=[(th, SEWN)], olive=[d], rub=rub, dye=0 if up else .25); p.put(c, R, 0, D)
    for p in S.pieces("stand", "welt"):  # what is left of the old collar: olive where it was folded under in the dye bath
        d, t, rm = raw(p, reach=.0012) if p.name.startswith("stand") else (*p.edge(0)[:2], np.zeros(p.m.shape, np.float32))  # the strip under the covers is turned in and sewn down, nothing frays there
        if p.name == "stand": p.h -= .0007 * bump(d - .0042, .0034) * np.clip(.55 + .6 * wave(t, .0075, 5), 0, 1)  # every stitch pulls the edge down to the back
        if True:
            c, R, D = wool(p, S, wet=False, rawm=rm, olive=[d], dye=.35); a, b = axes(p); m = p.m; hw = .5 * np.ptp(b[m]); s1, s2 = (np.zeros(m.shape, np.float32) for _ in range(2))
            for q_, w_, k_ in ((s1, .017, 8), (s2, .007, 9)): q_[m] = paint.noise(np.stack([a[m] * .10, b[m] + .0045 * wave(a[m], .060, 3), np.full(int(m.sum()), p.seed * .013, np.float32)], -1).astype(np.float32), w_, k_)
            low = np.abs(p.edge(0, sides=(0,) if p.name.startswith("stand") else (2,))[0]); far = ss(.004, .030, low); st = .40 * np.clip(ss(.55, 1.9, s1 + .30 * s2), 0, 1) * far * np.clip(.55 + .6 * wave(a, .085, 12), 0, 1); st = np.maximum(st, .60 * bump(b - .22 * hw - .003 * wave(a, .07, 13), .0036) * np.clip(.45 + .7 * wave(a, .055, 14), 0, 1)); c = lay(c, hx(OLIVE), .80 * st); c = lay(c, hx("#19191a"), .55 * (1 - far)); p.put(c, R, 0, D)  # the olive lies in long streaks along the lines where the collar was folded; toward the seam the dye stood and the cloth is black


def patch(p, c, R, D, at, hw=.0250, hh=.0290):
    """Where the badge of the division was cut off, the wool had a hole. What lies on it is serge from a porter's old jacket: navy, with a weave of its own, the edges turned in once, sewn on by somebody who usually sews books."""
    e = np.where(p.m & (p.N[..., 0] > .3), np.linalg.norm((p.P - np.asarray(at))[..., 1:], axis=-1), 9.)
    if e.min() > .01: print("no place for the patch, %.3f" % e.min()); return c, R, D
    i = np.unravel_index(e.argmin(), e.shape); e = np.where(p.m, np.linalg.norm(p.P - p.P[i], axis=-1), 9.); g = e < .030; x, y = p.x - p.x[i], p.y - p.y[i]; up = np.linalg.lstsq(np.column_stack([x[g], y[g], np.ones(g.sum())]), p.P[..., 2][g], rcond=None)[0][:2]; up = up / np.linalg.norm(up); an = np.radians(-7); up = np.array([up[0] * np.cos(an) - up[1] * np.sin(an), up[0] * np.sin(an) + up[1] * np.cos(an)]); u, v = x * up[1] - y * up[0], x * up[0] + y * up[1]; near = e < .060
    r = .0045; a_, b_ = np.abs(u) - hw - .0011 * np.sin(v * 95 + 1), np.abs(v) - hh - .0010 * np.sin(u * 110 + 2); s = np.where(near, np.hypot(np.maximum(a_ + r, 0), np.maximum(b_ + r, 0)) + np.minimum(np.maximum(a_, b_) + r, 0) - r, 9.); on = ss(.0003, -.0003, s); rib = .5 - .5 * np.cos(2 * np.pi * (u * .80 + v * .60) / .0021)
    q = dim(np.broadcast_to(hx("#2b2e30"), p.m.shape + (3,)), 1 + .11 * (rib - .5) + .05 * p.n(.03, 71, "rough") + .05 * p.n(.02, 72)); q = lay(q, hx("#43474a"), .30 * bump(s + .0011, .0008)); q = lay(q, hx("#1b1d1f"), .36 * bump(s + .0056, .0009)); c = lay(c, hx("#0e0e0d"), .60 * bump(s - .0005, .0008)); c = c * (1 - on[..., None]) + q * on[..., None]; p.h += on * (.0009 * ss(.0, -.0014, s) + .00008 * rib) - .0004 * bump(s - .0009, .0010); th, pit = (np.zeros(p.m.shape, np.float32) for _ in range(2))
    for su, sv, deg, l in ((-.0165, hh, 68, .0033), (-.0030, hh, 112, .0027), (.0135, hh, 74, .0036), (hw, .0170, 12, .0030), (hw, -.0015, -24, .0036), (hw, -.0205, 16, .0026), (.0105, -hh, 100, .0034), (-.0090, -hh, 62, .0029), (-hw, -.0140, -18, .0035), (-hw, .0105, 22, .0028)):  # ten stitches, no two alike
        ca, sa = np.cos(np.radians(deg)), np.sin(np.radians(deg)); du, dv = u - su, v - sv; k, w = np.abs(du * ca + dv * sa), np.abs(dv * ca - du * sa); d = np.where(near, np.hypot(np.maximum(k - l * .78, 0), w), 9.); th = np.maximum(th, ss(.00072, .00034, d)); pit = np.maximum(pit, np.where(near, bump(np.hypot(k - l * .78 - .0005, w), .0007), 0))
    p.h += .0006 * th - .0006 * pit; c = lay(c, hx("#0e0e0d"), .70 * pit); c = lay(c, hx("#6c6556"), .82 * th); return c, R + (.82 - R) * on, D * (1 - .7 * on)


WEARS = dict(buttons=.30, flapbLeft=.95, epbLeft=.15, epbRight=.70, cuffbuttons=.55, jbutton1=.85)  # how much of the bird is left
_BIRD = []


def bird(n=768):
    """The eagle of the army button as relief, 0..1, up is up: raised wings with their feathers, head, shield, tail, arrows and branch in the claws."""
    if _BIRD: return _BIRD[0]
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    H = np.zeros((n, n), np.float32); px = lambda q: tuple((float(v) + 1) * n / 2 for v in q)
    def add(base, amp, edge, *shapes):
        """Every shape lies on what is there already and has round shoulders, so that a dark line parts it from its neighbour."""
        for k, *a in shapes:
            I = Image.new("L", (n, n)); D = ImageDraw.Draw(I)
            if k == "o": x, y, rx, ry = a; D.ellipse([*px((x - rx, y - ry)), *px((x + rx, y + ry))], fill=255)
            elif k == "p": D.polygon([px(q) for q in a[0]], fill=255)
            else:  # a stroke with round ends that grows thinner: from, to, width there and there
                (x0, y0), (x1, y1), w0, w1 = a
                for f in np.linspace(0, 1, 60): x, y, w = x0 + f * (x1 - x0), y0 + f * (y1 - y0), w0 + f * (w1 - w0); D.ellipse([*px((x - w / 2, y - w / 2)), *px((x + w / 2, y + w / 2))], fill=255)
            m = np.asarray(I) > 0; d = distance_transform_edt(m) * 2 / n; h = base + amp * (1 - np.exp(-d / edge)); H[m] = h[m]
    for g in (1, -1):
        for i in range(7): f = i / 6; a = np.radians(-88 + 100 * f ** 1.15); x, y = .15 + .43 * f, .13 + .40 * f; l = .50 - .20 * f + .10 * np.sin(np.pi * f); add(.10, .40, .022, ("s", (g * x, y), (g * (x + l * np.cos(a)), y + l * np.sin(a)), .125, .070))
        for i in range(5): f = i / 4; a = np.radians(-80 + 80 * f); x, y = .16 + .38 * f, .18 + .38 * f; add(.24, .40, .020, ("s", (g * x, y), (g * (x + .18 * np.cos(a)), y + .18 * np.sin(a)), .105, .075))
        add(.34, .46, .030, ("s", (g * .10, .16), (g * .40, .50), .16, .12), ("s", (g * .40, .50), (g * .60, .58), .12, .06))
    for i in range(5): a = np.radians(-90 + 17 * (i - 2)); add(.12, .42, .022, ("s", (0, -.34), (.40 * np.cos(a), -.34 + .40 * np.sin(a)), .09, .085))
    add(.10, .45, .018, ("s", (.14, -.30), (.62, -.46), .045, .040), ("s", (.14, -.34), (.60, -.54), .040, .035), ("s", (-.14, -.32), (-.60, -.48), .035, .030), *[("s", (-.24 - .09 * i, -.355 - .032 * i), (-.27 - .09 * i, -.355 - .032 * i + (.10 if i % 2 else -.10)), .055, .02) for i in range(4)])
    for g in (1, -1): add(.25, .45, .025, ("s", (g * .08, -.22), (g * .17, -.33), .10, .07))
    add(.40, .58, .050, ("o", 0, -.05, .175, .345)); add(.44, .56, .040, ("o", -.02, .30, .10, .17), ("o", -.05, .45, .115, .105)); add(.40, .50, .020, ("p", [(-.12, .50), (-.28, .43), (-.13, .39)]))
    add(.72, .28, .018, ("p", [(-.115, .13), (.115, .13), (.115, -.10), (0, -.25), (-.115, -.10)]))
    yy, xx = np.mgrid[:n, :n]; X, Y = (xx + .5) / n * 2 - 1, (yy + .5) / n * 2 - 1; sh = (np.abs(X) < .10) & (Y < .05) & (Y > -.17 + np.abs(X)); H[sh] -= .22 * (np.sin(X[sh] * 2 * np.pi / .055) > .2); eye = np.hypot(X + .075, Y - .465) < .022; H[eye] -= .4
    _BIRD.append(gaussian_filter(np.clip(H, 0, 1), 1.6).astype(np.float32)); return _BIRD[0]


def eagle(p):
    """A brass coat button of 1918: a rim and an eagle, rubbed by twenty years of a thumb, green where no thumb gets. Every button turns on its thread as it likes (zones.py)."""
    x0, y0, s = disc(p); s = s * .60; x, y = (p.x - x0) / s, (p.y - y0) / s; q = np.hypot(x, y); H = bird(); n = len(H); from scipy.ndimage import map_coordinates; nm_ = p.name.split(".")[0].split(":")[0]; wear = WEARS.get(nm_, .5) if nm_ != "buttons" or np.linalg.norm(p.P[p.m].mean(0) - np.array([.022, -.165, 1.255])) > .03 else .95; r = np.random.default_rng(int(p.k)); a = r.uniform(0, 6.28); n2, n3 = p.n(.012, 3), p.n(.004, 4, "rough")
    e = map_coordinates(H, [((y / .80 + 1) * n / 2 - .5).ravel(), ((x / .80 + 1) * n / 2 - .5).ravel()], order=1, mode="constant").reshape(x.shape) * (q < .82); gone = np.clip(wear * (.75 + .55 * (x * np.cos(a) + y * np.sin(a))) + .10 * n2, 0, 1); top = 1 - .72 * gone; flat = np.minimum(e, top * (.85 + .15 * e)); ring = np.maximum(bump(q - .90, .020), .0); f = ss(.97, .92, q)
    p.h += .00062 * flat + .00016 * ring + .0007 * bump(q - .985, .045); near = np.clip(gaussian(flat, p.m, .10 * s / p.mpp) * 1.5, 0, 1); hi = ss(.38, .80, flat + .25 * gone) * f; c, R, M = brass(p, seed=int(p.k), rough=.38, bright=np.clip((.12 + .88 * gone) * hi + .30 * gone * bump(q - .985, .04), 0, 1))
    low = (1 - ss(.05, .34, flat)) * f; c = lay(c, hx("#3e3120"), np.clip((.40 + .45 * near) * low, 0, 1)); gr = np.clip(low * (.20 + .95 * near) * np.clip(.75 + .45 * n2, 0, 1) + .75 * ss(.045, .010, np.abs(q - .945)) * np.clip(.6 + .6 * n2, 0, 1), 0, 1) * (1 - .55 * gone); c = lay(c, hx("#54735f"), .86 * gr); return c, np.clip(R + .22 * low + .25 * gr, .2, .95), M * (1 - .85 * gr), 0


def gaussian(v, m, w):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(np.where(m, v, 0).astype(np.float32), w / 1.0 if w > .5 else .5)


def outline(S, name):
    """The edge a sole shows from above: a tree over dense points of it and how far along the edge each one lies."""
    I = [k for k, q in enumerate(S.Z["isl"]) if str(q).split(":")[0].split(".")[0] == name]; V, H = S.Z["HV"].astype(float), S.Z["HI"]; key = lambda k: np.unique(np.round(V[H == k] / 2e-5).astype(np.int64), axis=0); K = [key(k) for k in I]; K = [k for k in K if len(k)]
    A = np.concatenate(K); u, c = np.unique(A, axis=0, return_counts=True); P = u[c > 1] * 2e-5
    if len(P) < 12: return None
    m = P.mean(0); a = np.arctan2(P[:, 0] - m[0], P[:, 1] - m[1]); top = np.array([P[j, 2] >= np.median(P[np.abs(np.angle(np.exp(1j * (a - q)))) < .12][:, 2]) - .0005 for j, q in enumerate(a)]); P, a = P[top], a[top]; P = P[np.argsort(a)]; P = np.concatenate([P, P[:1]]); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))); t = np.arange(0, l[-1], .0006); from scipy.spatial import cKDTree
    return cKDTree(np.stack([np.interp(t, l, P[:, k]) for k in range(3)], 1)), t


def sole(p, S=None, name=None, mudz=.03):
    """Stacked leather, resoled twice: layers at the side, nails below, waxed thread along the welt."""
    N, z = p.N, p.P[..., 2]; side = ss(.78, .45, np.abs(N[..., 2])); n2, n3 = p.n(.03, 201), p.n(.008, 202, "rough"); lv = np.array([0, .0049, .0118, .0167, .0245, .0287, .0362, .0405, .0480, .0530, .0600, .0700]); zz = z + .00008 * n2; k_ = np.clip(np.searchsorted(lv, zz, "right") - 1, 0, len(lv) - 2); gap = np.minimum(np.abs(zz - lv[k_]), np.abs(lv[k_ + 1] - zz)); up_ = np.array([.3, 0, .5, .1, 1., .1, .4, 0, .3, .1, 0])[k_]  # whole layers, each of its own height, one standing out a little
    p.h += side * (.00013 * up_ - .00015 * bump(gap, .0004)) + (.0002 - .00016 * side) * n3; c = dim(np.broadcast_to(hx("#2b211a"), p.m.shape + (3,)), 1 + .10 * n2 + (.10 - .05 * side) * n3 + .30 * side * (up_ - .3)); c = lay(c, hx("#120c08"), .55 * side * bump(gap, .0004)); under = ss(-.6, -.85, N[..., 2]); c = lay(c, hx("#4a3d2f"), .6 * under * np.clip(.7 + .3 * n2, 0, 1)); d1, d2, _ = cells(p.P[..., 0] + 3, p.P[..., 1] + 3, .016, 4, .25); nail = ss(.17, .13, d1) * under; p.h += .0004 * nail; c = lay(c, hx("#6e675d"), .8 * nail); mud = np.clip(ss(.022, .004, z + .006 * n2) + .4 * under * ss(-.3, .9, n2), 0, 1); c = lay(c, hx("#51463a"), .55 * mud); up = ss(.6, .9, N[..., 2]); o = outline(S, name) if S is not None else None
    if o is not None and up.max() > 0: d, i = np.full(p.m.shape, 9., np.float32), np.zeros(p.m.shape, int); m = p.m & (up > 0); d[m], i[m] = o[0].query(p.P[m]); th = rows(p, d, o[1][np.minimum(i, len(o[1]) - 1)], (.0026,), pitch=.0042, wide=.0011, high=.0005, sink=.0004) * up; c = lay(c, hx("#8a7a58"), .75 * th)
    return c, np.clip(.70 + .05 * n3 + .1 * mud - .2 * nail, .3, 1), .8 * nail, .3 * np.ones(p.m.shape, np.float32)


def boot(p, S, name, tall, col="#32271e"):
    """Her own, resoled twice. Creased over the ankle and the ball, scuffed at the toe, a salt line where the street was deeper than she thought."""
    P, z = p.P, p.P[..., 2]; side = "Left" if name.startswith("Left") else "Right"; cx = .111 if side == "Left" else -.111; own = not tall and name.endswith("Boot"); n1, n2 = p.n(.16, 211), p.n(.035, 212); th = np.zeros(p.m.shape, np.float32); foot = p.name.endswith("foot")
    d, t, _ = p.edge(0); s = rows(p, d, t, (.0030, .0062) if tall else (.0025,), pitch=.0026, wide=.0007, high=.00028); th = np.maximum(th, s); yb = P[..., 1]
    seam = np.where((p.N[..., 1] > .2) & (z > .075), np.abs(P[..., 0] - cx * (1.0 if tall else .97)), 9.); p.h += -.0005 * bump(seam, .0008) + .0005 * ss(.0105, .0092, seam); th = np.maximum(th, bump(seam - .0075, .0006) * (np.sin(2 * np.pi * z / .0026) > -.3)); p.h += .0002 * bump(seam - .0075, .0007)
    heel = P[..., 1] - (.050 if tall else .045) - .35 * (z - .06); hg = np.zeros(p.m.shape, np.float32)
    if foot or not tall: zt = .115 if foot or tall else .30; hs = (z < zt) * (z > .030); th = np.maximum(th, .9 * (bump(heel - .0021, .0005) + bump(heel - .0046, .0005)) * hs * (np.sin(2 * np.pi * z / .0026) > -.2)); p.h += (.0005 * ss(-.0007, .0007, heel) - .0003 * bump(heel + .0008, .0008)) * hs; hg = bump(heel + .0004, .0008) * hs  # the counter of the heel is a piece of its own, sewn on with two rows
    q_ = 1 if side == "Left" else -1; ax_ = np.array([q_ * .178, -.984]); fo, la = (P[..., 0] - q_ * .111) * ax_[0] + (yb - .052) * ax_[1], (P[..., 0] - q_ * .111) * -ax_[1] * q_ + (yb - .052) * ax_[0] * q_  # along the foot from the ankle, and across it
    if tall:  # the cap over the toes is a piece of its own, sewn on with two rows
        dc = np.where(p.m, fo - .1500 + 3.2 * la ** 2, 9.); on = ss(.020, .030, z); p.h += .00065 * ss(-.0007, .0007, dc) * on; p.h -= .00030 * bump(dc + .0012, .0009) * on; h0 = p.h.copy(); s = rows(p, np.where(p.m, dc, 9.), la, (.0022, .0048), pitch=.0027, wide=.0008, high=.00032); p.h = h0 + (p.h - h0) * on; th = np.maximum(th, s * on)
    c, R, D = hide(p, col, worn="#4f3b2a" if own else "#80694f", dark="#120d0a", rough=.56 if own else .46, crack=.6 if tall else 0 if own else .2, edge=False, seed=3 if side == "Left" else 5, wear=.35 if own else 1.0, grain=1.2 if tall else .45 if own else .75)
    dry = np.zeros(p.m.shape, np.float32); m = p.m
    for a_, b_, w_, k_ in ((z, la + .3 * yb, np.exp(-((z - .150) / .036) ** 2), 1), (fo, la, np.exp(-((fo - .118) / .020) ** 2) * ss(.030, .055, z), 2)): r_ = np.zeros(p.m.shape, np.float32); r_[m] = 1 - np.minimum(np.abs(paint.noise(np.stack([a_[m] * 8.0, b_[m] * 1.4, np.full(m.sum(), k_ * 1.7)], -1), .16, 230 + k_ + (q_ > 0) * 5)), 1); dry = np.maximum(dry, r_ ** 11 * w_ * np.clip(.7 + .6 * n2, 0, 1.3))
    p.h -= .00050 * np.clip(dry, 0, 1); c = lay(c, hx("#0f0b08"), .62 * np.clip(dry, 0, 1)); c = lay(c, hx("#6d5840"), .22 * np.clip(bump(dry - .30, .16), 0, 1)); R = R + .16 * np.clip(dry, 0, 1)  # dry leather breaks across the folds of ankle and ball
    toe = ss(-.095, -.150, P[..., 1]) * ss(.13, .06, z); sc = toe * ss(.1, 1.2, n2 + .5 * n1); c = lay(c, hx("#5e452f" if own else "#7c5f45"), .50 * sc); R = R + .22 * sc
    if own: hb = np.clip(ss(.105, .140, yb) * ss(.115, .060, z) + .7 * np.exp(-((fo - .118) / .026) ** 2) * ss(.028, .050, z), 0, 1) * np.clip(.55 + .6 * n2, 0, 1); c = lay(c, hx("#573f2b"), .42 * hb); R = R + .10 * hb  # brown only where the polish wears off: toe, heel and the bend
    top = .098 + .012 * n1 + .004 * n2; salt = bump(z - top, .0030) * np.clip(.6 + .5 * n2, 0, 1); c = lay(c, hx("#8f8774"), .40 * salt); R = R + .2 * salt; mud = ss(.060, .035, z + .010 * n2) * np.clip(.6 + .4 * n1, 0, 1); c = lay(c, hx("#4c4132"), .55 * mud); R = R + .25 * mud; dr = splash(p, .004, 217, .30) * ss(.22, .08, z) * (0 if own else 1); c = lay(c, hx("#574b3a"), .6 * dr); R = R + .2 * dr
    if tall: sh = ss(.150, .235, z); c = dim(c, 1 - .30 * sh); R = R + .15 * sh * (1 - .8 * np.clip(dry, 0, 1))  # nobody polishes the shaft of a boot
    c = lay(c, hx("#0d0a08"), .70 * hg); c = lay(c, hx("#454037" if own else "#6f6149"), .75 * th); R = R + .15 * th; M = np.zeros(p.m.shape, np.float32)
    for f in ("Facing-1", "Facing1"):
        k = side + f
        if k + "|DV" in S.Z:
            V, F = S.Z[k + "|DV"], S.Z[k + "|DF"]; g = np.random.default_rng(1); q = V[F]; w = g.dirichlet((1, 1, 1), (len(F), 160)); pts = np.einsum("nkc,ncd->nkd", w, q).reshape(-1, 3); df = away(p, pts); m = ss(.0028, .0016, df); rim = bump(df - .0022, .0006); p.h += .0007 * m; c = lay(c, hx("#23160f"), .75 * m); c = lay(c, hx("#0e0907"), .6 * rim); R = R - .05 * m
    for nm in (side + "Eyelets", side + "OxEyelets"):
        if nm + "|DV" in S.Z:
            for (e, r, nn) in comps(S, nm):
                q = np.linalg.norm(P - e, axis=-1); ring = bump(q - r * .72, r * .22); hole = ss(r * .52, r * .38, q); p.h += .0007 * ring - .0010 * hole; bm = ss(r * 1.05, r * .92, q) * (1 - hole); c = lay(c, hx("#8a7440" if tall else "#4b3520"), .95 * bm); c = lay(c, hx("#070505"), .95 * hole); R = np.where(bm > .5, .42, R); M = np.maximum(M, bm * (1 if tall else .2))
    return c, np.clip(R, .25, 1), M, D


def strap(p, S, name, col=STRAP, st=(.0040,), **k):
    c, R, D = hide(p, col, stitches=st, **{**STRAPS, **k}); M = np.zeros(p.m.shape, np.float32); return c, R, M, D


def kit_sheet(S):
    for p in S.pieces("waistcoat"):
        d1, t1, th1 = seams(p); d, t, th = hem(p, allow=.030, fell=0, lift=.0003, top=(.0050,)); n1, n2, n3 = p.n(.3, 301), p.n(.07, 302), p.n(.02, 303, "rough"); back = "Back" in p.name; wa, we = np.sin(2 * np.pi * p.x / .0021), np.sin(2 * np.pi * p.y / .0021); lv = np.clip(.8 + .3 * p.n(.03, 304) + .2 * n3, .2, 1.3); ha = .5 + .5 * wa * we; y1, y2, _f = yarn(p, 305, wide=.0021, long=.03); c = dim(np.broadcast_to(hx("#2e2822" if back else TOBACCO), p.m.shape + (3,)), 1 + .02 * n1 + .02 * n2 + .04 * n3 + .24 * (ha - .5) * lv + .16 * y1 - .12 * y2); p.h += .00009 * ha * lv + .00004 * (y1 + y2); wr = ss(.007, .0005, np.abs(d)) * np.clip(.6 + .6 * n2, 0, 1); c = lay(c, hx("#7a6143"), .55 * wr); ri, va = folds(p, n3); c = lay(c, hx("#5d482f"), .18 * ri); c = lay(c, hx("#2e2319"), .22 * va); c = lay(c, hx("#251b13"), .5 * ss(.75, .35, p.ao)); c = lay(c, hx("#33261b"), .8 * th); p.h += .0001 * n2; p.put(c, .90 - .08 * wr, 0, 1)
    shirts(S, "a")
    for p in S.pieces("trousers"):
        d1, t1, th = seams(p, allow=.016); outseam(p, pocket=False); c, R, D = twill(p, S, wet=.44, flat=d1, press=None if p.name.endswith(":in") else pressed(p, .52)); p.put(c, R, 0, D)
    glove(S)
    for q in ("Left", "Right"):
        for p in S.pieces(q + "Boot"): c, R, M, D = boot(p, S, q + "Boot", True); p.put(c, R, M, D)
        for p in S.pieces(q + "Sole0", q + "Sole1"): p.put(*sole(p, S, p.name.split(":")[0].split(".")[0]))
        for p in S.pieces(q + "Laces"): c, R, _ = cord(p, "#1c1815" if q == "Left" else "#8d7c5c", dirty=.25 if q == "Left" else .5); p.put(c, R, 0, 0)  # the right lace is binder's cord
    for p in S.pieces("wbuttons"): c, R = button(p, "#3a2f24"); p.put(c, R, 0, 0)
    small(S); leathers(S)


def glove(S):
    """The reading room's handling glove: thin grey suede a size too big. Three raised lines on the back, seams along the fingers; the thumb and the two fingers that turn pages are rubbed dark and smooth."""
    for p in S.pieces("glove"):
        bk_ = ss(.15, .65, -(p.N @ palm(joints()))) * p.m; S.still[p.k] = .72 * bk_, 60; p.ao = S.calm(p.ao[..., None], p.k, p.b)[..., 0]  # a size too big: her sinews do not show through it
        P = p.P; n1, n2, n3 = p.n(.10, 311), p.n(.026, 312), p.n(.007, 313, "rough"); d, t, th = seams(p, kinds=(2, 1), allow=.0035, lift=.0003, pucker=.00025, groove=.0004, w=.0008, top=(.0018,), pitch=.0021, high=.0002, wide=.0006); J = joints(); d0 = np.full(p.m.shape, 9., np.float32); t0 = 0 * d0
        if p.name.endswith("cuff"):  # the upper edge, turned in once and sewn down
            ax_ = un(J["LeftLowerArm"] - J["LeftHand"]); q_ = P - J["LeftHand"]; l_ = q_ @ ax_; e1 = un(np.cross(ax_, [0, 0, 1.0])); g_ = np.degrees(np.arctan2(q_ @ np.cross(ax_, e1), q_ @ e1)) % 360; o_ = np.full(72, -9.); np.maximum.at(o_, (g_[p.m] / 5).astype(int) % 72, l_[p.m]); o_ = np.where(o_ < -8, np.median(o_), o_); d0 = np.where(p.m, np.interp(g_.ravel(), np.arange(-1, 74) * 5 - 2.5, np.take(o_, np.arange(-1, 74) - 1, mode="wrap")).reshape(g_.shape) - l_, 9.).astype(np.float32); t0 = np.radians(g_) * .036; p.h += .0012 * ss(.0092, .0078, d0) + .00025 * wave(t0, .016, 9) * ss(.012, .004, d0)
        th0 = rows(p, d0, t0, (.0066,), .0024); p.h -= .0006 * bump(d0 - .0096, .0009); d1, d2, _ = cells(p.x + .002 * n2, p.y, .0016, 3); p.h += .00005 * ss(0, .5, d2 - d1) + .00018 * (1 - np.minimum(np.abs(p.n(.035, 314)), 1)) ** 6
        c = dim(np.broadcast_to(hx("#4d4f52"), p.m.shape + (3,)), 1 + .03 * n1 + .015 * n2 + .05 * n3); ri, va = folds(p, n3); c = lay(c, hx("#70747a"), .15 * ri * (1 - .7 * bk_)); c = lay(c, hx("#2d2f33"), .44 * va * (1 - .7 * bk_)); tip = 0
        for f in ("Thumb", "Index", "Middle", "Ring", "Little"): e = J["Left%sDistal" % f]; k = J["Left%sIntermediate" % f]; tp = e + (e - k) * .85; tip = np.maximum(tip, dict(Thumb=1.0, Index=1.0, Middle=.85, Ring=.30, Little=.15)[f] * ss(.038, .017, np.linalg.norm(P - tp, axis=-1) + .004 * n2))
        c = lay(c, hx("#37393c"), .50 * ss(.026, .008, np.abs(d0)) * np.clip(.7 + .4 * n2, 0, 1)); c = lay(c, hx("#2c2721"), .80 * ss(.0086, .0076, np.abs(d0)) * np.clip(.88 + .15 * n2, 0, 1)); H, M_ = J["LeftHand"], J["LeftMiddleProximal"]; ax = un(M_ - H); pn = palm(J); heel = H + .24 * (J["LeftLittleProximal"] - H) + .018 * pn; tip = np.maximum(tip, .70 * ss(.036, .014, np.linalg.norm(P - heel, axis=-1) + .004 * n2)); inn = ss(0, .8, p.N @ pn); c = lay(c, hx("#3a3b3d"), .62 * inn * np.clip(.75 + .3 * n1, 0, 1)); nap = .6 * p.n(.0032, 317, "rough") + .5 * p.n(.0068, 320, "rough"); way = ss(-1.1, 1.1, p.n(.085, 319, "calm") + .35 * p.n(.024, 321, "calm")) * (1 - .8 * tip); c = dim(c, .955 + .075 * way + .045 * nap * (1 - tip)); p.h += .000024 * nap * (1 - tip); cl, li = glovecreases(p, J, pn); p.h += .00016 * li - .00044 * cl; c = lay(c, hx("#222325"), .55 * cl); c = lay(c, hx("#676a6f"), .24 * li); pad_ = np.clip(1.2 * tip * (.46 + .54 * ss(-.45, .35, p.N @ pn)), 0, 1) * np.clip(.90 + .20 * n2, 0, 1); c = lay(c, hx("#2a241e"), .88 * pad_); c = lay(c, hx("#2e261d"), .82 * bump(d, .0021) * np.clip(.80 + .3 * n2, 0, 1)); back = ss(.35, .7, -(p.N @ pn)); pts = 0
        for f in ("Index", "Middle", "Ring"):  # the three points on the back
            a = J["Left%sProximal" % f]; b = H + (a - H) * .28; u = un(a - b); q = P - b; l = q @ u; off = np.linalg.norm(q - l[..., None] * u - ((q - l[..., None] * u) @ pn)[..., None] * pn, axis=-1); w = back * ss(0, .006, l) * ss(np.linalg.norm(a - b) * .93, np.linalg.norm(a - b) * .86, l); p.h += w * ((.0011 + .0003 * np.sin(2 * np.pi * l / .0026)) * bump(off, .0011) - .0005 * bump(off - .0025, .0010)); pts = np.maximum(pts, w * bump(off, .0010) * (np.sin(2 * np.pi * l / .0026) > -.2))
        sew = gloveseams(p, J, -pn); p.h += .00035 * bump(sew[0], .0016) * sew[2] - .00030 * bump(np.abs(sew[0]) - .0028, .0012) * sew[2]; c = lay(c, hx("#2c2b2b"), .50 * bump(sew[0], .0070) * sew[2]); c = lay(c, hx("#121110"), .92 * bump(sew[0], .0022) * sew[2]); pts = np.maximum(pts, sew[1])
        c = lay(c, hx("#111010"), .88 * pts); c = lay(c, hx("#191817"), .75 * np.maximum(th, th0)); c = lay(c, hx("#8f8c84"), .80 * ss(.0013, .0004, np.abs(d0))); c = lay(c, hx("#33302a"), .5 * ss(.7, .3, p.ao)); R = .86 - .50 * pad_ - .05 * inn - .05 * ri + .03 * n3 + .05 * (way - .5)  # and the nap: stroked one way here, the other way there
        for (e, r) in [(np.array(q[0]), q[1]) for q in comps(S, "gloveslit")] if "gloveslit|DV" in S.Z else []:
            pass
        if "gloveslit|DV" in S.Z: c, R = gloveopening(p, S.Z["gloveslit|DV"].astype(float), c, R)
        p.put(c, np.clip(R, .32, 1), 0, .8 * (1 - .8 * pad_))
    for p in S.pieces("glovebutton"): c, R = button(p, "#1f1814", 2, rough=.26); p.put(c, R, 0, 0)


def glovecreases(p, J, pn):
    """Where thin leather has bent ten thousand times in the same place: a few short sharp lines over every knuckle, and a fan of them in the crook of the thumb. Returns the lines and the pale lips beside them."""
    P = p.P; o, lip = [np.zeros(p.m.shape, np.float32)], [np.zeros(p.m.shape, np.float32)]; r = np.random.default_rng(77); back = ss(.05, .55, -(p.N @ pn)); w1 = .00022 * p.n(.030, 331, "calm")
    def line(s, on, w=.00050): s = np.where(p.m, s + w1, 9.); o[0] = np.maximum(o[0], on * bump(s, w)); lip[0] = np.maximum(lip[0], on * bump(np.abs(s) - .0014, .0008))
    for f, k in (("Index", 1.0), ("Middle", 1.0), ("Ring", .8), ("Little", .7), ("Thumb", .9)):
        q = [J["Left%s%s" % (f, n)] for n in ("Proximal", "Intermediate", "Distal")]
        for at, nx, off, wide, st in ((0, 1, (-.0034, .0036), .0095, .65), (1, 2, (-.0040, .0002, .0046), .0084, 1.0)):
            u = un(q[nx] - q[at]); la = un(np.cross(u, pn)); v = P - q[at]; l, x = v @ u, v @ la; near = (np.linalg.norm(v, axis=-1) < .022) * (back if f != "Thumb" else 1)
            for o_ in off: e, t, c_ = r.uniform(-.30, .30), r.uniform(-.16, .16), r.uniform(-9, 9); line(l - o_ - t * x - c_ * x * x, near * st * k * r.uniform(.55, 1.0) * ss(1.15, .60, np.abs(x / wide - e)))
    W = np.array([.470, -.118, .947]); a2 = un(J["LeftHand"] - W); a1 = J["LeftThumbIntermediate"] - J["LeftIndexProximal"]; a1 = un(a1 - a2 * (a1 @ a2)); v = P - W; l, x = v @ a2, v @ a1; near = np.linalg.norm(v, axis=-1) < .036
    for x0, l0, l1, k in ((-.0062, .002, .017, .7), (-.0022, -.004, .024, 1.0), (.0016, .001, .019, .8), (.0056, -.003, .026, 1.0), (.0095, .004, .016, .6)): line(x - x0 * (1 + 34 * np.maximum(l, 0)), near * k * ss(l0 - .003, l0 + .003, l) * ss(l1 + .005, l1 - .005, l), .00055)
    return o[0], lip[0]


_J = {}
def gloveseams(p, J, dors):
    """The seams of a sewn glove, raised and overcast. Back and palm of each finger are two panels with a strip between them: two seams on both sides of the finger, joined round its tip. The thumb is one piece, set into an oval hole. The long seam runs down the little finger's side to the cuff.
    Returns the distance to the nearest seam, its stitches, and where there are any."""
    P = p.P; best, seg_, L = np.full(p.m.shape, 9., np.float32), {}, 0; near = np.full(p.m.shape, 9., np.float32); far, sti, on = np.full(p.m.shape, 9., np.float32), np.zeros(p.m.shape, np.float32), np.zeros(p.m.shape, np.float32); cand = []
    for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
        a, b, d = (J["Left%s%s" % (f, k)] for k in ("Proximal", "Intermediate", "Distal")); tp = d + un(d - b) * np.linalg.norm(d - b) * .80; l0 = 0.0; r3, y, t, x, dist = (np.full(p.m.shape, 9., np.float32) for _ in range(5))
        for i, (q0, q1) in enumerate(((a, b), (b, d), (d, tp))):
            ax = q1 - q0; le = np.linalg.norm(ax); ax = ax / le; up = un(dors - ax * (dors @ ax)); la = np.cross(ax, up); v = P - q0; l = v @ ax; k = np.clip(l, 0 if i else -.02, le); w = v - k[..., None] * ax; r = np.linalg.norm(w, axis=-1); g = r < dist; dist = np.where(g, r, dist); r3 = np.where(g, r, r3); y = np.where(g, w @ up, y); x = np.where(g, w @ la, x); t = np.where(g, l0 + l + (np.maximum(l - le, 0) if i == 2 else 0), t); l0 += le
        out_ = (y * (p.N @ dors) + x * (p.N @ un(np.cross(un(tp - a), dors)))) / np.maximum(r3, 1e-5); cand.append((f, dist + .014 * ss(.15, -.45, out_), r3, y, x, t, l0))
    who = np.argmin(np.stack([q[1] for q in cand]), 0)
    for i, (f, dist, r3, y, x, t, l0) in enumerate(cand):
        psi = np.arccos(np.clip(y / np.maximum(r3, 1e-5), -1, 1)); w0 = ss(.017, .023, t) if f != "Thumb" else ss(.024, .029, t); mine = (who == i) & (dist < .024); tipw = ss(l0 - .0130, l0 - .0015, t)
        for ang, h in ((1.00, .0011), (2.10, .0007)) if f != "Thumb" else ((1.45, .0010),):
            ang = ang + (1.50 - ang) * tipw; s = r3 * (psi - ang); m = mine * w0 * (1 if h > .0009 else 1 - ss(.55, .95, tipw)); st = np.sin(2 * np.pi * t / .0027 + s / .0011); p.h += m * ((h + .00025 * st) * bump(s, .00095) - .45 * h * bump(np.abs(s) - .0023, .0009)); g = mine & (np.abs(s) < far) & (w0 > .1); far = np.where(g, np.abs(s), far); on = np.where(g, w0, on); sti = np.maximum(sti, m * bump(s, .0009) * (st > -.1) * (1 if h > .0009 else .6))
    a, b = J["LeftThumbProximal"], J["LeftThumbIntermediate"]; ax = un(b - a); v = P - a; s = v @ ax + .10 * (v @ dors) - .0118; r = np.linalg.norm(v - (v @ ax)[..., None] * ax, axis=-1); la = np.cross(ax, dors); t = r * np.arctan2(v @ un(la), v @ dors); m = ss(.027, .021, r) * (np.abs(s) < .012); st = np.sin(2 * np.pi * t / .0027 + s / .0011); p.h += m * ((.0011 + .00025 * st) * bump(s, .0010) - .0005 * bump(np.abs(s) - .0024, .0009)); g = (np.abs(s) < far) & (m > .1); far = np.where(g, np.abs(s), far); on = np.where(g, m, on); sti = np.maximum(sti, m * bump(s, .0009) * (st > -.1))
    H, K = J["LeftHand"], J["LeftLittleProximal"]; ax = un(K - H); v = P - H; l = v @ ax; out = K - J["LeftIndexProximal"]; out = un(out - ax * (out @ ax)); nd = p.N @ dors - .10; s = .015 * nd; m = ss(.3, .75, p.N @ out) * ss(-.045, -.038, l) * ss(np.linalg.norm(K - H) + .026, np.linalg.norm(K - H) + .018, l); st = np.sin(2 * np.pi * l / .0027 + s / .0011); p.h += m * ((.0010 + .00025 * st) * bump(s, .00095) - .00045 * bump(np.abs(s) - .0023, .0009)); g = (np.abs(s) < far) & (m > .1); far = np.where(g, np.abs(s), far); on = np.where(g, m, on); sti = np.maximum(sti, m * bump(s, .0009) * (st > -.1))
    return far, sti, on


def gloveopening(p, E, c, R):
    """The slit on the inside of the wrist: two turned and stitched edges that stand apart towards the rim, a tab with a sewn hole over the gap, and the button in it."""
    m0 = E.mean(0); u = np.linalg.svd(E - m0, full_matrices=False)[2]; ax, sd = u[0], u[1]; q = p.P - m0; l, x = q @ ax, q @ sd; far = np.abs(q @ u[2]); lo, hi = ((E - m0) @ ax).min(), ((E - m0) @ ax).max(); d0 = p.edge(0)[0]; w = d0  # which end is the rim: where the free edge is near
    k = (np.abs(x) < .012) & (far < .014) & (l > lo - .012) & (l < hi + .012)
    if not k.any(): return c, R
    c0, h0 = c.copy(), p.h.copy()
    rim = np.mean(d0[k & (l > (lo + hi) / 2)]) < np.mean(d0[k & (l < (lo + hi) / 2)]); s = (l - lo) / (hi - lo); s = s if rim else 1 - s; near = ss(.016, .011, far) * ss(1.45, 1.30, s); g = .0031 * np.clip(s + .02, 0, 1.3) ** .75 * (s > -.02); a = np.abs(x) - g; body = near * ss(-.10, -.02, s)
    gap = body * ss(.0003, -.0004, a) * (s > 0); p.h -= .0019 * gap; c = lay(c, hx("#121110"), .92 * gap); edge = body * ss(.0036, .0030, a) * ss(-.0002, .0004, a); p.h += .0008 * edge; t = l / .0025; st = body * bump(a - .0024, .00055) * (np.sin(2 * np.pi * t) > -.25); p.h += .00022 * st - .0002 * body * bump(a - .0024, .0007); c = lay(c, hx("#807c70"), .6 * st); p.h -= .0004 * body * bump(a - .0042, .0007)
    bl = .5; dl = (s - bl) * (hi - lo); tx = x + .0015; tab = near * ss(.0060, .0054, np.maximum(np.abs(dl), 0)) * ss(.0098, .0092, np.abs(tx)); rnd = near * ss(.0060, .0054, np.hypot(dl, np.maximum(np.abs(tx) - .0040, 0))); tab = np.minimum(tab, rnd); k_ = ss(.0, .7, tab); p.h = p.h * (1 - k_) + (h0 + .0014) * k_; c = c * (1 - k_[..., None]) + lay(c0, hx("#4c4b47"), .30 + 0 * k_) * k_[..., None]; low_ = np.hypot(dl + (.0009 if rim else -.0009), np.maximum(np.abs(tx) - .0040, 0)); c = dim(c, 1 - .55 * near * ss(.0082, .0058, low_) * (1 - k_)); c = dim(c, 1 - .50 * near * ss(.0062, .0040, np.hypot(l - lo - (hi - lo) * (bl if rim else 1 - bl), x))); e = np.hypot(dl, np.maximum(np.abs(tx) - .0040, 0)); st = near * bump(e - .0043, .0005) * (np.sin(2 * np.pi * np.arctan2(dl, tx) * 3.4) > -.2); p.h += .0002 * st; c = lay(c, hx("#8a8678"), .6 * st)
    return c, R


def turnfold(p):
    """How far up from the fold of a turned-back left sleeve a point lies, and the angle round the arm."""
    J = joints(); ax = np.asarray(J["LeftHand"], float) - J["LeftLowerArm"]; ax = ax / np.linalg.norm(ax); q = p.P - J["LeftHand"]; s_ = q @ ax; u0 = np.cross(ax, [0, 1.0, 0]); u0 = u0 / np.linalg.norm(u0); v0 = np.cross(ax, u0); ph = np.arctan2(q @ v0, q @ u0); g = (ph + np.pi) / (2 * np.pi) * 72; m_ = np.asarray(p.m) > 0
    e_ = np.full(72, -9.0); np.maximum.at(e_, g[m_].astype(int) % 72, s_[m_]); e_ = np.where(e_ < -8, np.median(e_), e_); return np.interp(g.ravel(), np.arange(-1, 74) + .5, np.take(e_, np.arange(-1, 74), mode="wrap")).reshape(g.shape) - s_, ph


def joints():
    if not _J: import json; _J.update({b["name"]: np.array(b["head"]) for b in json.load(open(os.path.join(T.WORK, "rig", "skeleton.json")))})
    return _J


def palm(J, side="Left"):
    """Unit vector out of the palm."""
    H, a, b = J[side + "Hand"], J[side + "IndexProximal"], J[side + "LittleProximal"]; n = un(np.cross(a - H, b - H)); th = J[side + "ThumbDistal"] - (a + b) / 2; return n if n @ th > 0 else -n


def type_(p, t, d, on, pitch=.0385):
    """Lead type under the cloth: bars of one size, laid end to end along the hem with gaps between them, each a little askew. The wool runs over every one without an edge, and running stitches all round make it a pocket of its own. Returns the bars, the furrow the stitches pull, and the stitches."""
    o, f_, s_ = (np.zeros(p.m.shape, np.float32) for _ in range(3)); k0 = np.floor(t / pitch)
    for j in (-1, 0, 1):
        k = k0 + j; w = (p.rnd(k, 12) > .16) * on; u = t - (k + .5) * pitch - .0100 * (p.rnd(k, 7) - .5); v = d - .0165 - .0050 * (p.rnd(k, 6) - .5); an = .34 * (p.rnd(k, 9) - .5); a, b = u * np.cos(an) + v * np.sin(an), v * np.cos(an) - u * np.sin(an); L, W = .0108 + .0010 * (p.rnd(k, 5) - .5), .0026 + .0005 * (p.rnd(k, 8) - .5)
        q = np.hypot(np.maximum(np.abs(a) - L + .0016, 0), np.maximum(np.abs(b) - W + .0016, 0)); o = np.maximum(o, w * ss(.0044, .0004, q)); r = q - .0062 - .0004 * np.sin(a * 700 + k * 3); f_ = np.maximum(f_, w * bump(r, .0016)); along_ = np.where(np.abs(a) - L > np.abs(b) - W, b, a) + .0013 * k; s_ = np.maximum(s_, w * bump(r, .00055) * tick(along_, .0050, .0015))
    return o, f_, s_


def pull(p, knob, look, deep=.00045):
    """Short creases that start at a button and die out along the band."""
    o = np.zeros(p.m.shape, np.float32)
    for q, r in middles(knob, look):
        e = np.linalg.norm(p.P - q, axis=-1); e = np.where(p.m, e, 9.)
        if e.min() > .012: continue
        i = np.unravel_index(np.argmin(e), e.shape); u, v = p.x - p.x[i], p.y - p.y[i]; a = np.abs(u)
        for sg, k, l, w in ((1, .30, .024, 1.0), (1, -.06, .030, .8), (1, -.42, .017, .7), (-1, .22, .012, .9), (-1, -.25, .010, .7)): o = np.maximum(o, w * np.exp(-((v - k * a * (1 + 9 * a)) / (.0009 + .05 * a)) ** 2) * ss(.0045, .0085, a) * np.exp(-(a / l) ** 2) * (u * sg > 0))
    return deep * o


def shirts(S, look):
    """One shirt in every look. The collar has been turned once; the cuff is grey where it meets the desk."""
    for p in S.pieces("shirt", "pshirt", "jshirt"):
        part = p.name.split(".")[1]; d1, t1, th1 = seams(p, allow=.007, lift=.0003, pucker=.0005, top=(.0015, .0062), pitch=.0024, high=.0002, wide=.0006); ths = [th1]; g = []; P = p.P
        if "Front" in part:
            d, t, _ = p.edge(0, 1, sides=(3,)); ths.append(rows(p, d, t, (.0030, .0290), pitch=.0024, high=.0002, wide=.0006)); p.h += .0004 * ss(.0322, .0312, d); g.append((ss(.012, .001, np.abs(d)) * ss(1.32, 1.50, P[..., 2]), "#6e685a", .40))
        if "Sleeve" in part: d, t, th = hem(p, allow=.006, fell=0, top=(.005,), pitch=.0024); ths.append(th)
        arm = np.minimum(np.linalg.norm(P - np.array([.155, .02, 1.41]), axis=-1), np.linalg.norm(P - np.array([-.155, .02, 1.41]), axis=-1)); g.append((ss(.085, .03, arm), "#7f7354", .60))
        if p.name.startswith("pshirt"): br = np.minimum(away(p, cloud("brace0", "under")), away(p, cloud("brace1", "under"))); g.append((ss(.013, .002, br), "#706a5c", .55))
        c, R, D = linen(p, S, g, top=ths, creases=1.4); p.put(c, R, 0, D)
    for p in S.pieces("scollar"):
        d, t, th = hem(p, allow=.006, fell=0, lift=.0002, top=(.0055,), pitch=.0022); up = ss(.004, .0005, np.abs(d)); inn = ss(.075, .055, np.hypot(p.P[..., 0], p.P[..., 1] - .012)) * ss(-.050, -.015, p.P[..., 1]); az = np.degrees(np.arctan2(p.P[..., 0], .012 - p.P[..., 1])); zc = p.P[..., 2]
        for a0, k_, z0, l_ in ((-62, .9, 1.580, .013), (-104, -.6, 1.587, .010), (41, -.8, 1.578, .014), (84, .7, 1.588, .010), (-158, -.7, 1.593, .009)): u_ = ((az - a0 + 180) % 360 - 180) * .00108 - k_ * (zc - z0) - 14 * (zc - z0) ** 2; w_ = np.exp(-((zc - z0) / l_) ** 2) * (np.abs(u_) < .02); p.h += w_ * (.00034 * bump(u_, .0021) - .00026 * bump(u_ - .0036, .0020))  # creases that stay where it is folded over every day
        c, R, D = linen(p, S, [(inn, "#5f5a4c", .74), (up, "#57534a", .62)], top=[th], creases=.5); p.put(c, R, 0, D)
    for p in S.pieces("lcuff"):
        d, t, th = hem(p, allow=.006, fell=0, lift=.0002, top=(.0055,), pitch=.0022); low = ss(1.075, 1.030, p.P[..., 2]); q = splash(p, .007, 318, .10) * low; p.h -= pull(p, "lcuffb", look); c, R, D = linen(p, S, [(ss(.016, .001, np.abs(d)), "#5f594c", .70), (low, "#7d7665", .22), (q, "#20202a", .8)], top=[th], creases=.5); p.put(c, R, 0, D)
    for p in S.pieces("rsleeve"): d, t, th = hem(p, allow=.012, fell=0, top=(.011,), pitch=.0024); c, R, D = linen(p, S, [(ss(.010, 0, np.abs(d)), "#6f695b", .40), (ss(.85, .45, p.ao), "#6a6253", .50)], top=[th], creases=.55, seed=4); p.put(c, R, 0, D)
    for p in S.pieces("garter"):  # a coiled spring under a brass clip
        a, b = axes(p); q = np.sin(2 * np.pi * a / .0021); p.h += .00035 * q; c, R, M = brass(p, rough=.34); c = dim(c, .85 + .18 * q); p.put(c, R, M, 0)
    for p in S.pieces("sbuttons", "lcuffb"): c, R = button(p, "#cbc2aa", rough=.28, streak=False); p.put(c, R, 0, 0)


def small(S):
    for p in S.pieces("buckle", "prongs", "chainring", "dees", "studs", "frogrivets", "satbuckle*", "satrings", "penclip", "shoepinL"):
        nm, z, up = p.name.split(".")[0], p.P[..., 2], ss(.55, .85, p.ao); br = None  # bright only where a hand is every day: the outer bar and the prongs of a buckle, the clip of the pen
        if nm == "buckle": br = .95 * ss(.004, .013, p.P[..., 0]) * up
        elif nm == "prongs": br = .85 * ss(.0, .7, -p.N[..., 1]) * up
        elif nm == "penclip": br = .7 * up
        elif nm.startswith("satbuckle"): lo, hi = np.quantile(z[p.m], [.01, .99]); br = .85 * ss(.30, .10, (z - lo) / max(hi - lo, 1e-4)) * up
        c, R, M = brass(p, seed=int(p.k), bright=None if br is None else br * np.clip(.80 + .30 * p.n(.010, 119), 0, 1)); p.put(c, R, M, 0)


def bends(p, c, R, seed=0, deep=1.0, step=(.022, .060)):
    """Where a strap has bent for years it keeps the bend: a few soft furrows across it, cracked at the bottom, rubbed pale on their backs. Nowhere is it as even as cloth."""
    a, b = axes(p); m = p.m; w = max(np.ptp(b[m]), .008); r = np.random.default_rng(700 + seed); lo, hi = a[m].min(), a[m].max(); s = lo + r.uniform(.012, .035); n1, n2 = p.n(.011, 640 + seed), p.n(.045, 641 + seed); p.h += .00010 * n2
    while s < hi - .010:
        st = r.uniform(.35, 1.0) * deep; sl, sd, e0, ph = r.uniform(-.24, .24), r.choice((-1, 1)), r.uniform(-.75, .15), r.uniform(0, 6)
        for j in range(int(r.integers(1, 4))):
            u = a - s - j * r.uniform(.0034, .0062) - sl * b - .0012 * np.sin(b / w * 5 + ph) - .0004 * n1; on = st * ss(e0 - .25, e0 + .15, sd * b / (.5 * w)) * (np.abs(u) < .012); f = on * np.exp(-(u / .0011) ** 2); g = on * np.exp(-((np.abs(u) - .0032) / .0018) ** 2); k = on * bump(u, .00034) * ss(-.3, .5, p.n(.007, 643 + seed + j))
            p.h += -.00024 * f + .00010 * g - .00016 * k; c = lay(c, hx("#7a5a3e"), .30 * g * np.clip(.7 + .6 * n1, 0, 1)); c = lay(c, hx("#120b08"), .80 * k); R = R + .10 * k + .05 * g
        s += r.uniform(*step)
    return c, np.clip(R, .25, 1)


def shoulder(p):
    """Where a strap lies on the shoulder and carries: pressed smooth and dark by ten years of sweat and wool. It fades out over a hand's breadth."""
    return ss(1.455, 1.535, p.P[..., 2] + .012 * p.n(.06, 655)) * np.clip(.85 + .2 * p.n(.03, 656), 0, 1)


def leathers(S):
    """An officer's belt out of a pawn shop: somebody else's holes, and hers, one further in."""
    for p in S.pieces("belt", "belttail", "keeper", "deeloop0", "deeloop1", "cross", "crossend0", "crossend1"):
        nm = p.name; st = (.0045,) if nm in ("belt", "belttail", "cross", "crossend0", "crossend1") else None; c, R, D = hide(p, STRAP, stitches=st, seed=len(nm), **BELT); M = 0; hand = np.clip(.55 + .55 * p.n(.075, 657), 0, 1); R = R - .19 * hand; c = dim(c, 1 - .10 * hand)  # where coat and hand rub it is dark and catches the light
        if st: sh = shoulder(p) if nm == "cross" else 0; c, R = bends(p, c, R, seed=len(nm) + 3 * int(p.k), deep=.75 * (1 - .8 * sh)); c = lay(c, hx("#211813"), .55 * sh); R = R + sh * (.24 * hand + .13)
        if nm in ("belt", "belttail", "cross"): _a, b_ = axes(p); hi_ = b_ * np.sign(np.corrcoef(b_[p.m], p.P[..., 2][p.m])[0, 1]); e_ = np.quantile(hi_[p.m], .995) - hi_; ed_ = bump(e_ - .0030, .0044) * np.clip(.62 + .5 * p.n(.045, 662), 0, 1) * (1 - .6 * sh); c = lay(c, hx("#87694a"), .52 * ed_); R = R - .05 * ed_  # the upper edge, where coat, thumb and book rub
        # on the ridge of the shoulder it meets every light at a graze: polished there it would look like foil
        if nm == "belttail" and "beltholes|DV" in S.Z:
            H = comps(S, "beltholes")
            for i, (e, r, nn) in enumerate(H): q = np.linalg.norm(p.P - e, axis=-1); w = q * (1 + .0 * q); hole = ss(r * .85, r * .60, w); p.h += -.0011 * hole + .0003 * bump(w - r * 1.15, r * .3); c = lay(c, hx("#050403"), .95 * hole); g_ = ss(r * 3.6, r * 1.1, w * (1 + .10 * p.n(.006, 658))); c = lay(c, hx("#150d09"), .72 * g_); R = R - .16 * g_
            q = p.P - .5 * (H[3][0] + H[7][0] if len(H) == 8 else 2 * H[-1][0]); u = q @ un(H[-1][0] - H[-2][0]); on = np.linalg.norm(q, axis=-1) < .050; k = on * np.clip(.70 + .35 * p.n(.012, 659), 0, 1); sc = k * np.maximum(bump(u + .0072, .0013), .75 * bump(u - .0066, .0011)); p.h -= .00042 * sc; c = lay(c, hx("#120b08"), .72 * sc); c = lay(c, hx("#1f1510"), .45 * k * ss(.0062, .0045, np.abs(u))); R = R - .10 * k * ss(.0062, .0045, np.abs(u)); c = lay(c, hx("#8a6847"), .42 * k * (bump(u + .0098, .0013) + bump(u - .0090, .0012)))  # the officer was a wider man: his buckle sat at the last hole, and the leather has not forgotten it
        p.put(c, R, M, D)


BATH = ("#7b6e5c", "#8f8672", "#6b3a32", "#6f7674", "#54302a", "#565c5c", "#b9ad92")  # two buffs of the bath, oxblood, slate, a deeper red, a deeper slate, bone. A middle grey as a whole: seen from the front, from as high up as in the game, dark boards beside dark hair are the turned-up brim of a hat


GLYPH = {"M": (1.75, [[(0, 0), (.14, 1.62)], [(.12, 1.60), (.66, .30), (1.20, 1.62)], [(1.20, 1.62), (1.34, 0), (1.46, .10)]]), ".": (.62, [[(.06, .02), (.13, .10)]]), "i": (.55, [[(-.06, .84), (.10, 1.0), (.10, .12), (.27, .10)], [(.10, 1.40), (.17, 1.48)]]), "x": (1.12, [[(0, 1.0), (.16, 1.0), (.66, 0), (.84, .06)], [(.78, 1.02), (-.08, -.12)]]), "4": (1.1, [[(.56, 1.55), (.0, .50), (.94, .52)], [(.62, 1.0), (.50, -.16)]])}
def inked(text, u, v, nib=.24, ang=38, n=48):
    """Letters written with a broad reed pen: how much ink lies at the places u (along the line) and v (up), both in heights of a small letter."""
    from PIL import ImageDraw
    from scipy.ndimage import map_coordinates, gaussian_filter1d
    L = sum(GLYPH[c][0] for c in text) + 1; im = Image.new("L", (int(L * n), int(3 * n)), 0); g = ImageDraw.Draw(im); e = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))]) * nib / 2; x = .5; r = np.random.default_rng(4)
    for c in text:
        w, S = GLYPH[c]; j = r.normal(0, .035, 2)
        for s in S:
            q = np.array(s, float) + [x, .6] + j; q = np.stack([np.interp(np.linspace(0, len(q) - 1, 40), np.arange(len(q)), q[:, k]) for k in (0, 1)], 1); q = gaussian_filter1d(q, 1.6, axis=0, mode="nearest"); th = .82 + .25 * np.sin(np.linspace(0, 3.1, 40))
            for a, b, t in zip(q[:-1], q[1:], th): g.polygon([tuple(z * n) for z in (a - e * t, a + e * t, b + e * t, b - e * t)], fill=255)
        x += w
    A = gaussian(np.asarray(im, np.float32) / 255, np.ones((im.height, im.width), bool), .8); return np.clip(map_coordinates(A, [(v + .6) * n, (u + .5) * n], order=1, mode="constant"), 0, 1).astype(np.float32), x - .5


def combs(u, v, seed):
    """Marbled paper as the binder made it: drops of colour thrown on the bath, drawn into bands, then a comb pulled through once. Large and never quite even, so that it is still paper from across a yard. u across the teeth, v along the pull, in metres. Returns linear or sRGB colours, whatever BATH is read as."""
    r = np.random.default_rng(seed); pal = np.array([hx(q) for q in BATH]); wob = lambda k, lo, hi: sum(np.sin((u * np.cos(o) + v * np.sin(o)) * w + h) for o, w, h in zip(r.uniform(0, 6.28, k), r.uniform(lo, hi, k), r.uniform(0, 6.28, k))) / k ** .5
    s = v + .0075 * wob(5, 18, 60) + .0016 * wob(5, 120, 260); t = u + .0030 * wob(5, 20, 70); tk = np.cumsum(np.r_[t.min() - .08, r.uniform(.0125, .0215, 60)]); am = .0300 * r.uniform(.62, 1.20, len(tk)) * np.where(np.arange(len(tk)) % 2, .80, 1.0)
    j = np.clip(np.searchsorted(tk, t), 1, len(tk) - 1); s = s + am[j - 1] * np.exp(-np.abs(t - tk[j - 1]) / .0046) + am[j] * np.exp(-np.abs(tk[j] - t) / .0046)
    n = 700; wd = np.clip(np.exp(r.normal(np.log(.0058), .55, n)), .0018, .0170); pick = r.choice(6, n, p=(.30, .33, .10, .15, .04, .08)); pick = np.where(np.append(False, pick[1:] == pick[:-1]), (pick + 2) % 6, pick); ln = r.random(n) < .24; wd = np.where(ln, r.uniform(.0007, .0013, n), wd); pick = np.where(ln, 6, pick)  # bone only as a thin line here and there
    ed = np.cumsum(wd); ed = ed - ed[n // 2] + (s.min() + s.max()) / 2; k = np.clip(np.searchsorted(ed, s), 1, n - 1); d0, d1 = s - ed[k - 1], ed[k] - s; w = np.clip(.5 + np.minimum(d0, d1) / .0005, 0, 1)[..., None]; near = np.where(d0 < d1, pick[k - 1], pick[np.minimum(k + 1, n - 1)]); return (pal[pick[k]] * w + pal[near] * (1 - w)).astype(np.float32)


def marble(p, u, v, seed=0, pale=.1):
    """Combed marbled paper: the prettiest thing she owns, and it is on the inside of what she tore."""
    m = p.m; n1, n2, n3, n4 = p.n(.032, 401 + seed), p.n(.009, 402 + seed), p.n(.032, 403 + seed), p.n(.009, 404 + seed); c = np.zeros((*m.shape, 3), np.float32); k = m > 0; c[k] = combs((u + .0009 * n1 + .0003 * n2)[k], (v + .0012 * n3 + .0003 * n4)[k], 31 + seed); fade = ss(-.4, 1.6, p.n(.11, 405 + seed)); return lay(c, hx("#7f725d"), pale * (.75 + .5 * fade))  # dust and daylight; no shadow is painted here


def book_sheet(S):
    whip = cloud("whip")
    for S_, nm in (("L", "boardL"), ("R", "boardR")):
        for p in S.pieces(nm):
            kind = p.name.split(":")[1] if ":" in p.name else "out"; n1, n2, n3 = p.n(.10, 411), p.n(.025, 412), p.n(.007, 413, "rough"); a, b = axes(p)
            if kind == "out":
                d, t, _ = p.edge(0, 2, 1); cd = p.edge(0)[0]; fr = np.zeros(p.m.shape, np.float32)
                for o in (.0125, .0150, .0270): fr = np.maximum(fr, bump(d - o, .00055))
                p.h -= .00055 * fr; c, R, D = hide(p, BOARD, worn="#66463a", dark="#1c0f0c", rough=.46, crack=.35, edge=False, seed=7, wear=.40, cloud=.6); gold = fr * ss(.5, 1.3, n1 + .4 * n2); c = lay(c, hx("#a5873f"), .8 * gold); c = lay(c, hx("#20100b"), .55 * fr * (1 - gold)); cn = near_corner(S, p, nm); bruise = ss(.012, .002, np.abs(d)) * ss(-.2, 1.1, n2) * (.10 + .90 * cn); c = lay(c, hx("#80533f"), .62 * bruise); sf = scuffs(p, 451); c = lay(c, hx("#80655a"), .42 * sf); p.h -= .00004 * sf; R = R + .16 * sf; R = R + .22 * bruise; dr = 1 - np.minimum(np.abs(p.n(.30, 416, "rough")), 1); c = lay(c, hx("#7d5f52"), .22 * dr ** 34); ho = ss(.0030, .0006, away(p, whip)); p.h -= .0004 * ho; c = dim(c, 1 - .45 * ho); p.put(c, np.clip(R + .1 * ho, .25, 1), .8 * gold, D)  # the thread of the collar has pressed itself into the boards
            elif kind == "inside":
                r, q = np.nonzero(p.m); c = marble(p, p.x, p.y, 3 if S_ == "L" else 8, .34 if S_ == "L" else .13); d = p.edge(0, 1, 2)[0]; fox = ss(1.8, 2.6, p.n(.09, 414, "spot")); c = lay(c, hx("#6a573d"), .35 * fox); w = ss(.4, 1.6, n1); c = lay(c, hx("#43382f"), .25 * w); rub = 1 - np.minimum(np.abs(p.n(.22, 415, "rough")), 1); c = lay(c, hx("#8a7f69"), .34 * rub ** 14)
                # the leather comes round the edge a thumb wide, cut by hand; the paper was pasted over it, and in one corner it has come away
                turn = away(p, np.concatenate([cloud(q, n=2) for q in ("turnL", "turnR")])); kn = (.0165 if S_ == "L" else .0118) + .0012 * wave(a, .050, 21) + .0005 * wave(b, .021, 22); le = ss(kn + .0003, kn - .0003, turn); out_ = turn - kn; lift_ = np.clip(wave(a + 1.7 * b, .075, 25 if S_ == "L" else 27) - .25, 0, 1); cur = ss(.0010 + .0150 * lift_, .0004 + .0140 * lift_, out_) * ss(0, .0003, out_) * (lift_ > .02); lc = dim(np.broadcast_to(hx("#5a4033" if S_ == "L" else "#4d3128"), p.m.shape + (3,)), 1 + .06 * n2 + .05 * n3); cn = near_corner(S, p, nm); lc = lay(lc, hx("#84695a"), (.20 + .45 * cn) * ss(-.3, 1.2, n2 + .5 * n1)); lc = lay(lc, hx("#b3a086"), ((.66 if S_ == "L" else .26) + .20 * cn) * ss(.0070 if S_ == "L" else .0050, .0012, d + .0004 * n2)); c = c * (1 - le[..., None]) + lc * le[..., None]; c = lay(c, hx("#83775f"), .85 * cur * np.clip(.85 + .2 * n3, 0, 1)); c = lay(c, hx("#8a7f69"), .55 * bump(out_ - .0004, .00035) * (1 - ss(.02, .10, lift_))); c = dim(c, 1 - .55 * bump(out_ + .0006, .0008) - .45 * bump(out_ - .0024 - .0145 * lift_, .0016) * ss(.02, .10, lift_)); p.h += .00035 * (1 - le) + .00060 * cur
                ck = p.n(.21, 417, "calm", up=.30); ho = ss(.0030, .0006, away(p, whip)); c = dim(c, 1 - .45 * ho); p.h += .00030 * np.exp(-(ck / .34) ** 2) * ss(0, 1.1, p.n(.16, 418)) + .00003 * n2 + ss(.0110, .0010, d) * (.00030 * p.n(.0042, 419, "rough") - .00022) - .0004 * ho; p.put(c, np.clip(.94 + .03 * n3 - .22 * le, 0, 1), 0, 0)
            else: c, R = wood(p, p.P[..., 2], p.P[..., 0] + p.P[..., 1], fresh=.9 if kind == "break" else .2); saw = np.sin(2 * np.pi * p.P[..., 2] / .0016) if kind == "saw" else 0; p.h += .0001 * saw; p.put(c, R, 0, 0)
    for p in S.pieces("turnL", "turnR", "calfR"): d, t, _ = p.edge(0); c, R, D = hide(p, CALF, worn="#8a6148", dark="#1c0e0a", rough=.54, crack=.5, crease=0, seed=9); eg = level(p.cv + 12 * p.n(.03, 6), p.m, .45, .93) * np.clip(.75 + .35 * p.n(.018, 7), 0, 1); cn = near_corner(S, p, "boardL" if p.name.startswith("turnL") else "boardR"); c = lay(c, hx("#a48c70"), ((.40 if p.name.startswith("turnL") else .12) + .45 * cn) * eg); sk = ss(.0030, .0004, d) * np.clip(.7 + .4 * p.n(.02, 5), 0, 1); c = lay(c, hx("#6e5646"), (.30 + .45 * cn) * sk); p.put(c, np.clip(R + .25 * sk, .3, 1), 0, D * .5)
    for p in S.pieces("shoeL"): d, t, _ = p.edge(0); gv = bump(d - .0030, .0007); p.h -= .0004 * gv; c, R, M = brass(p, seed=2, rough=.50, bright=.80 * bump(d - .0004, .0010) * np.clip(.7 + .4 * p.n(.02, 8), 0, 1)); c = lay(c, hx(VERDI), .75 * bump(d - .0030, .0011)); p.put(c, np.clip(R + .25 * gv, .3, 1), M * (.72 - .5 * gv), 0)  # one closed piece of brown metal; only its outer edge is bright, and the line cut into it is green
    for p in S.pieces("shoepinL", "frogrivets"): c, R, M = brass(p, seed=3); p.put(c, R, M, 0)
    for p in S.pieces("stumps"): c, R, _ = cord(p, "#7a6748", ply=.0030, dirty=.6); p.put(c, .85, 0, 0)
    for p in S.pieces("spine"):  # raised bands, and a label nobody can read any more
        if p.name.endswith(":in"):  # inside: the gauze and the glue that held the leaves
            a, b = axes(p); n1, n2 = p.n(.06, 31), p.n(.012, 32, "rough"); q = np.clip(tick(a, .0021, .0007) + tick(b, .0021, .0007), 0, 1); gl = ss(.1, 1.3, n1 + .5 * n2); fz = p.n(.0045, 36, "rough"); c = dim(np.broadcast_to(hx("#5d3a29"), p.m.shape + (3,)), 1 + .10 * n1 + .10 * n2 + .12 * fz); c = lay(c, hx("#8b7656"), .34 * q * ss(-.6, .8, -n1)); c = lay(c, hx("#33190f"), .55 * gl); c = lay(c, hx("#1c1512"), .5 * ss(.7, .3, p.ao)); p.h += .00010 * q + .00022 * n2 + .00012 * fz; p.put(c, np.clip(.95 - .06 * gl, .3, 1), 0, 0); continue  # the flesh side: red, rough, torn out in fibres
        a, b = axes(p); c, R, D = hide(p, BOARD, worn="#6e4a3c", dark="#140a07", rough=.68, crack=1.1, crease=0, seed=12, wear=.7); d, t, _ = p.edge(0); sk = ss(.0040, .0004, d) * np.clip(.7 + .4 * p.n(.02, 5), 0, 1); c = lay(c, hx("#8a553c"), .8 * sk); p.put(c, np.clip(R + .25 * sk, .3, 1), 0, D * .5)
    for p in S.pieces("stubs"): c, R = paper(p, "#bdb196", seed=int(p.k) % 7, edge=.0016, stain=.45); d_ = p.edge(0)[0]; c = lay(c, hx("#d8cdb4"), .85 * np.exp(-np.maximum(d_ + .0012 * p.n(.008, 33, "rough"), 0) / .0018)); a, b = axes(p); lines = tick(a, .0062, .0004) * .25; c = lay(c, hx("#4c4232"), lines * np.clip(.5 + .8 * p.n(.02, 7), 0, 1)); p.put(c, R, 0, 0)
    for p in S.pieces("pages"):  # the fore edge: hundreds of leaves, swollen by damp
        fr = ss(.45, .75, -p.N[..., 1]) * p.m; S.still[p.k] = .95 * p.m, 60; p.ao = S.calm(p.ao[..., None], p.k, p.b)[..., 0]  # the fine model has every gathering as a ridge of its own height: under a lamp that is the grain of a board
        a, b = axes(p); n1, n2, n3 = p.n(.12, 421), p.n(.03, 422), p.n(.006, 423, "rough"); wet_ = ss(.835, .745, p.P[..., 2] + .012 * n1); w = b + (.0011 + .0015 * wet_) * wave(a, .070, 5) + (.0004 + .0007 * wet_) * wave(a, .027, 6); sg = .0040; k = np.floor(w / sg); w = w + (.00008 + .00020 * wet_) * wave(a + 3.1 * p.rnd(k, 9), .060, 8); k = np.floor(w / sg); u = w / sg - k  # every gathering has dried in a wave of its own
        kb = np.where(u < .5, k, k + 1); du = np.minimum(u, 1 - u) * sg; gr = ss(.00080, .0, du) * .10; bu = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))  # sewn gatherings of eight leaves, all equally thick, each a little round, a faint line between any two, every one like the next. All of them ripple together where the block has swollen. Whatever makes one line stronger than its neighbour, colour or relief, makes the grain of a plank, and red sprinkles on it are worm holes
        q9 = w / .00066; i9 = np.floor(q9); lf = (.5 - .5 * np.cos(2 * np.pi * q9)) * (.90 + .10 * p.rnd(i9, 62)); f1, f2 = n3, n3; p.h += .00002 * bu - .000014 * lf - .00003 * gr + .0010 * wet_ * bump(b, .5 * np.ptp(b[p.m]) * .8)  # the leaves: straight lines from end to end, close together and nearly alike. Soft waves, three pixels long: sharp ones fell between the pixels, and from two steps away what was left of them was the grain of a pine board
        c = dim(np.broadcast_to(hx("#8d897a"), p.m.shape + (3,)), 1 - .13 * lf + .03 * (bu - .8) + .010 * (p.rnd(k, 3) - .5) + .015 * n1 + .010 * n3); c = lay(c, hx("#7d735f"), .30 * ss(.0, 1.3, n1 + .4 * n2)); c = lay(c, hx("#3a342c"), .85 * gr)
        for z0, am, dk, kk in ((.862, .0060, .17, 1), (.812, .0074, .24, 2), (.764, .0052, .32, 3)):  # three times it stood in water, each time a little less: scallops across the leaves, sharp above, soft below
            z = p.P[..., 2] - z0 + am * wave(b + .013 * kk, .031, 424 + kk) + .45 * am * wave(b, .0125, 434 + kk) + .0006 * (p.rnd(k, 30 + kk) - .5) * 2 + .0009 * n2; c = lay(c, hx("#75695a"), 1.25 * dk * ss(.0006, -.0040, z)); c = lay(c, hx("#5f5140"), (.42 + .06 * kk) * np.exp(-np.maximum(-z, 0) / .0024) * ss(.0009, -.0003, z) * np.clip(.75 + .4 * n2, .2, 1))
        for s_ in (-1, 1):  # damp crept up from the end that hangs lowest and in from both boards, and left its lines. Faint: two brown sides along the leaves are the heart and the sap of a board
            e_ = s_ * b; hw_ = np.quantile(e_[p.m], .995); q = hw_ - e_ + .0056 * wave(a, .046, 426 + s_) + .0024 * wave(a, .017, 428 + s_) - (.0135 if s_ > 0 else .0095); c = lay(c, hx("#857b69"), .20 * ss(.0010, -.0060, q)); c = lay(c, hx("#6f6250"), .22 * np.exp(-np.maximum(-q, 0) / .0022) * ss(.0009, -.0004, q) * np.clip(.7 + .5 * n2, .1, 1))
        m = fr > .5
        if m.sum() > 999:  # in a chained library the books stood with this side out, and the shelf mark was written across the leaves. Without covers it is what tells a book from a plank
            bm = np.median(b[m]); hw = np.quantile(np.abs(b[m] - bm), .99); p.h -= .0032 * fr * np.clip(1 - ((b - bm) / hw) ** 2, 0, 1)  # hollow, as the fore edge of every book with a round back is
            sa, sb = (np.sign(np.corrcoef(k[m], q[m])[0, 1]) for k, q in ((a, p.P[..., 2]), (b, p.P[..., 0]))); at = np.abs(p.P[..., 2] - .945) < .002; a0, b0 = np.median(a[m & at]), np.median(b[m]); un_ = .0235; ink, _l = inked("M.ix.4", (a0 - a) * sa / un_, (b - b0) * sb / un_ + .70); ink = ink * fr * np.clip(.80 + .22 * f1 + .30 * n2, .15, 1); c = lay(c, hx("#33281c"), .54 * ink * np.clip(.85 + .3 * n2, 0, 1))
        th = np.exp(-((p.P[..., 2] - .905) / .042) ** 2) * np.exp(-(b / .020) ** 2); c = lay(c, hx("#5b5245"), .42 * th * np.clip(.7 + .5 * n2 + .1 * f2, 0, 1)); c = lay(c, hx("#4a3f31"), .40 * ss(.70, .30, gauss(p.ao * p.m, 40) / np.maximum(gauss(p.m.astype(float), 40), .02))); p.put(np.clip(c * np.array([.94, .985, 1.06]), 0, 1), .94, 0, 0)  # where the thumb opens it
    for p in S.pieces("slips", "leaf"): c, R = paper(p, ("#5a666b", "#7a4a3a", "#8c7a58")[int(p.k) % 3] if p.name == "slips" else "#a39a85", seed=int(p.k) % 5, edge=.003); a, b = axes(p); la = tick(b, .00115, .00036); ch = tick(a, .026, .0005); c = dim(c, 1 - .055 * la - .085 * ch); p.h += .000010 * la; p.put(c, R, 0, 0)  # the lines of the sieve the paper was made on
    for p in S.pieces("wrap"):  # the sleeve she cut from her own coat; damp where it hangs lowest
        d, t, rm = raw(p, reach=.004); d3, _t, r3 = raw(p, sides=(3,), reach=.0055, seed=5); n2, n3 = p.n(.03, 8), p.n(.012, 10, "rough"); dc = away(p, cloud("bookchain", n=8)); rub = ss(.007, .001, dc); c, R, D = wool(p, S, tone="#43413c", wet=False, fade=.35, rawm=r3, rub=rub, olive=[d3], dye=.1, nap=.5)
        c = lay(c, hx("#232322"), .6 * rm * (1 - r3)); co = np.min([np.linalg.norm(p.P - np.array([x, y, zz]), axis=-1) for x in (.127, .308) for y in (-.127, .137) for zz in (.724, 1.012)], axis=0); wo = np.clip(ss(.046, .012, co + .008 * n2) + .55 * level(p.cv + 10 * n2, p.m, .93, .998), 0, 1) * np.clip(.75 + .35 * n3, 0, 1); c = lay(c, hx("#66635a"), .52 * wo); wv = np.sin(2 * np.pi * p.x / .0021) * np.sin(2 * np.pi * p.y / .0021); c = dim(c, 1 + .14 * wo * wv); p.h += .00006 * wo * wv  # handled, soaked, and at the corners of the book rubbed down to the threads
        s = np.sin(2 * np.pi * (t / .011)); ru = ss(.006, .0005, dc) * np.clip(.5 + .6 * n2, 0, 1); c = lay(c, hx("#33271f"), .45 * ru); lo = ss(.86, .74, p.P[..., 2] + .02 * p.n(.1, 9)); c = dim(c, 1 - .22 * lo); R = R - .10 * lo; p.put(c, np.clip(R, .3, 1), 0, D - .3 * lo)
    for p in S.pieces("whipping"): c, R, _ = cord(p, "#a89a78", dirty=.5); p.put(c, R, 0, 0)
    for p in S.pieces("frog", "frogstrap"): c, R, D = hide(p, STRAP, stitches=(.0040,), seed=5, **STRAPS); c, R = bends(p, c, R, seed=5 + int(p.k), deep=.6); p.put(c, R, 0, D)
    for p in S.pieces("cuffbuttons"): p.put(*eagle(p))
    for p in S.pieces("bookchain", "swag"): c, R, M = iron(p, rust=.10, base="#57524a", lo=.86, hi=.99, shine=1.0); p.put(c, np.clip(R - .14, .20, 1), M, 0)  # wet and rubbed: a dark chain on dark stones is not there


def plain_sheet(S):
    shirts(S, "under")
    for p in S.pieces("ptrousers"):
        P = p.P; left = "Left" in p.name; d1, t1, th = seams(p, allow=.016); ths = [(th, "#2a2926")]; z = P[..., 2]
        tp, pk = outseam(p); ths.append((tp, "#5a5446"))
        if left: df, tf, _ = p.edge(1, sides=(3,), where=lambda P_, Q: (P_[:, 1] < -.03) & (P_[:, 2] > .97)); fly = ss(.985, 1.010, z); r, m = p.stitch(df, tf, .034, pitch=.003, long=.0022, wide=.0007, high=.0002); p.h += r * fly + .0004 * ss(.036, .0345, df) * fly; ths.append((m * fly, "#6a6354"))
        x = P[..., 0] * (1 if left else -1); fr = p.N[..., 1] < -.05; dk = np.zeros(p.m.shape, np.float32)
        for (q, *_a), deep in zip(gear.Under.PLEATS["Left" if left else "Right"], (.0009, .0008)):  # the folded edge of a pleat: sharp where it leaves the band, dark under it, a hand lower nothing but a fold
            q = gear.spline(np.array([[a, 0, b] for a, b in q], float), 80)[::-1]; e = x - np.interp(z, q[:, 2], q[:, 0]) - .0010; w = fr * ss(1.075, 1.150, z) * ss(1.216, 1.208, z); p.h += deep * w * np.exp(-np.maximum(-e, 0) / .008) * ss(.0007, -.0007, e); dk = np.maximum(dk, w * bump(e - .0010, .0014))
        if not left:  # one pocket behind, two narrow lips and a button that is never closed
            u, v = P[..., 0] + .086, z - 1.088 - .10 * (P[..., 0] + .086); bk = (p.N[..., 1] > .05) & (np.abs(u) < .066); ln = ss(.0615, .0600, np.abs(u)) * bk; p.h += ln * (.0006 * bump(np.abs(v) - .0046, .0040) - .0010 * bump(v, .0010)); bar = bk * bump(np.abs(u) - .0610, .0014) * ss(.0085, .0070, np.abs(v)); p.h += .0004 * bar; dk = np.maximum(dk, ln * bump(v, .0011) * 1.3); ths.append((np.clip(bar + .8 * ln * bump(np.abs(v) - .0085, .0005) * (np.sin(P[..., 0] * 2 * np.pi / .0028) > -.3), 0, 1), "#6a6354")); b_ = np.hypot(u - .002, v + .0195); p.h += bk * (.0011 * ss(.0078, .0070, b_) - .00025 * ss(.0056, .0048, b_) - .0009 * bump(np.hypot(np.abs(u - .002) - .0015, np.abs(v + .0195) - .0015), .0010) - .0004 * bump(b_ - .0090, .0016)); kn = bk * ss(.0077, .0070, b_)
        c, R, D = twill(p, S, threads=ths, flat=d1, press=None if p.name.endswith(":in") else pressed(p, .36)); c = lay(c, hx("#0e0d0c"), .8 * pk); c = lay(c, hx("#15161a"), .55 * np.clip(dk, 0, 1))
        if not left: c = lay(c, hx("#2b211b"), .95 * kn); R = R - .45 * kn; D = D * (1 - kn)
        dust = ss(.22, .13, z) * np.clip(.4 + .4 * p.n(.05, 5), 0, 1); c = lay(c, hx("#5a5142"), .35 * dust); p.put(c, R, 0, D)
    for p in S.pieces("turnupLeft", "turnupRight", "waistband", "bandend"):
        bd = p.name in ("waistband", "bandend"); g_ = 1 if "Left" in p.name else -1; q_ = np.where(g_ * p.P[..., 0] > .111, np.abs(p.P[..., 1] - OUTSEAM[g_][0](np.maximum(p.P[..., 2], OUTSEAM[g_][1]))), 9.) if not bd else None; d, t, th = hem(p, allow=.012, fell=0, lift=.0002, top=(.0030,) if bd else (), pitch=.003); p.h += 0 if bd else -.0008 * bump(q_, .0014) + .00035 * ss(.0125, .0095, q_); c, R, D = twill(p, S, threads=[(th, "#5a5446")])
        if not bd:  # mud climbs from the lower edge and thins out, more of it at the heel and where the other foot throws it; above that single splashes
            P = p.P; an = np.degrees(np.arctan2(P[..., 0] - g_ * .111, P[..., 1] - .050)) % 360; bn = (an / 10).astype(int) % 36; lo_ = np.full(36, 9.); np.minimum.at(lo_, bn[p.m], P[..., 2][p.m]); lo_ = np.where(lo_ > 8, np.median(lo_), lo_); up_ = P[..., 2] - np.interp(an.ravel(), np.arange(-1, 37) * 10 + 5, np.take(lo_, np.arange(-1, 37), mode="wrap")).reshape(an.shape); he = ss(-.2, .8, np.cos(np.radians(an))); inn = ss(-.1, .8, -g_ * np.sin(np.radians(an))); hi_ = .0075 + .0150 * he + .0075 * inn; n2, n3 = p.n(.022, 5), p.n(.007, 6, "rough"); mud = np.exp(-np.maximum(up_ - .0015, 0) / (hi_ * np.clip(.75 + .5 * n2, .25, 1.6))) * np.clip(.80 + .25 * n3, 0, 1); dr = splash(p, .0032, 219, .10) * ss(.055, .012, up_); mud = np.maximum(mud, .85 * dr); c = lay(c, hx("#6d604b"), .78 * mud); R = np.clip(R + .08 * mud, 0, 1); p.h += .00012 * mud * n3 + .00014 * dr
        p.put(c, R, 0, D)
    for q in ("Left", "Right"):
        for p in S.pieces(q + "Boot"): c, R, M, D = boot(p, S, q + "Boot", False, "#221b16"); p.put(c, R, M, D * .5)
        for p in S.pieces(q + "Sole0", q + "Sole1"): p.put(*sole(p, S, p.name.split(":")[0].split(".")[0]))
    for p in S.pieces("LeftSock", "RightSock"): c, R, D = knit(p, S, "#6a675f"); p.put(c, R, 0, D)
    for p in S.pieces("brace0", "brace1"):  # webbing with two dark lines
        a, b = axes(p); w = np.ptp(b[p.m]); n2 = p.n(.05, 5); hw = .5 * w; sv = ss(hw - .0046, hw - .0038, np.abs(b)); rib = np.sin(2 * np.pi * a / .0026) * (1 - sv) + .5 * np.sin(2 * np.pi * a / .0013) * sv; p.h += .00007 * rib + .00045 * sv - .0003 * bump(np.abs(b) - hw + .0050, .0006); c = dim(np.broadcast_to(hx("#55534a"), p.m.shape + (3,)), .93 + .085 * rib + .05 * n2); ln = bump(np.abs(b) - .0078, .0011) + bump(np.abs(b) - .0110, .0005); c = lay(c, hx("#3a2420"), .8 * np.clip(ln, 0, 1)); c = lay(c, hx("#2c2a25"), .4 * ss(.7, .3, p.ao)); sh = shoulder(p); c = lay(c, hx("#33312b"), .55 * sh); p.put(c, .88, 0, 0)
    for p in S.pieces("bracetab*"): c, R, D = hide(p, STRAP, stitches=(.0030,), **STRAPS); p.put(c, R, 0, D)
    for p in S.pieces("bracebutton*"): c, R = button(p, "#2b211b"); p.put(c, R, 0, 0)


def tweed_sheet(S):
    shirts(S, "tweed"); band = cloud("satband", "tweed", 5)
    for p in S.pieces("jacket", "jlapel*", "jcollar", "jpocket*", "jflap*", "jbreast", "jtuck", "jseam"):
        if p.name.endswith(":in"):  # turned up with a hand's breadth of tweed, then the lining: worn alpaca
            d, t, th = hem(p, allow=.036, lift=.0006, fell=.010); n1, n2 = p.n(.12, 25), p.n(.03, 26); c, R, D = tweed(p, S); al = ss(.0375, .0355, d); ln = lay(dim(np.broadcast_to(hx("#39302a"), p.m.shape + (3,)), 1 + .07 * n1 + .05 * n2), hx("#574a3c"), .35 * ss(.3, 1.6, n1)); ln = lay(ln, hx("#1c1816"), .4 * ss(.7, .3, p.ao)); c = c * al[..., None] + ln * (1 - al[..., None]); p.put(c, R * al + .58 * (1 - al), 0, D * al); continue
        part = p.name; P, z = p.P, p.P[..., 2]; ths = []; d1, t1, th1 = seams(p, allow=.013, pucker=.0005); rub = np.zeros(p.m.shape, np.float32); dirt = None; way = away(p, band); rub = np.maximum(rub, ss(.012, .001, way) * .8); dirt = .55 * ss(.026, .006, way)
        if part.startswith("jpocket"): zt = np.quantile(z[p.m], .97); dirt = np.maximum(dirt, .75 * ss(.026, .004, zt - z) * np.clip(.75 + .4 * p.n(.03, 91), 0, 1))
        if part.startswith("jacket"):
            if "RightSleeve" in part:  # unpicked, not cut: the fold line of the old hem of the lining is still there, and the holes of the thread
                d, t, _ = p.edge(0, sides=(2,)); p.h -= .0005 * bump(d - .010, .0010); c0 = bump(d - .010, .0012)
            else: d, t, th = hem(p, allow=.038, fell=.012); d3, t3, th3 = hem(p, sides=(3,), allow=.055, fell=0, lift=.0003, top=(.0070,)); ths.append((th3, "#3a3023"))
            if "LeftSleeve" in part: ds = p.edge(0, sides=(2,))[0]; rub = np.maximum(rub, ss(.010, .001, np.abs(ds)))
            pk = p.edge(0)[0]; rub = np.maximum(rub, .6 * ss(.005, .0005, np.abs(pk)))
        else: d, t, th = hem(p, allow=.012, fell=0, lift=.0004, top=(.0060,)); ths.append((th, "#3a3023")); rub = np.maximum(rub, .7 * ss(.005, .0005, np.abs(d)))
        fd = ss(.25, .80, p.N[..., 2]) * ss(1.26, 1.40, z)
        if part.startswith("jacket") and "Front" in part: fd = np.maximum(fd, ss(.034, .004, np.abs(p.edge(0, sides=(3,))[0]) + .007 * p.n(.05, 93, "calm")))
        if part.startswith("jflap"): fd = np.full(p.m.shape, .85, np.float32)
        if part.startswith(("jlapel", "jcollar")): fd = np.maximum(fd, .8 * ss(.020, .002, np.abs(p.edge(0)[0])))
        c, R, D = tweed(p, S, threads=ths, rub=rub, dirt=dirt, seed=zlib.crc32(part.split(".")[0].encode()) % 50, fade=fd * np.clip(.85 + .25 * p.n(.12, 94, "calm"), 0, 1))
        if part.startswith("jacket"):
            if "RightSleeve" in part: c = lay(c, hx("#3b3021"), .5 * c0)
            if "jholes|DV" in S.Z:
                H = np.array([q[0] for q in comps(S, "jholes")]); q = away(p, H); m = ss(.0010, .0004, q); c = lay(c, hx("#120d0a"), .85 * m); p.h -= .0006 * m
            for (b, r) in middles("jbuttons", "tweed") + middles("jbutton1", "tweed"):
                q = P - b; dist = np.linalg.norm(q, axis=-1); p.h -= .0010 * np.exp(-(dist / .014) ** 2); c = dim(c, 1 - .35 * ss(.0130, .0095, dist))
                if "LeftFront" in part or "RightFront" in part:
                    de = p.edge(0, sides=(3,))[0]
                    if (dist[p.m] < .02).any() and de[p.m & (dist < .015)].size and de[p.m & (dist < .015)].min() < .03: hole = np.abs(q[..., 0] - .004) < .013; hole &= dist < .03; lip = bump(np.abs(q[..., 2]) - .0013, .0009) * hole; p.h += .0004 * lip - .0008 * bump(q[..., 2], .0006) * hole; c = lay(c, hx("#33291c"), .8 * lip); c = lay(c, hx("#0c0a08"), .8 * bump(q[..., 2], .0006) * hole)
        p.put(c, R, 0, D)
    for p in S.pieces("jelbow"): d, t, _ = p.edge(0); c, R, D = hide(p, "#33271c", worn="#614c37", crack=.3, seed=6, rough=.64, grain=1.1, cloud=.45, wear=.8); r_, th = p.stitch(d, t, .0046, pitch=.0062, long=.0042, wide=.0013, high=.0007, wob=.35, seed=3); p.h += r_ - .0006 * bump(d - .0046, .0026); c = lay(c, hx("#8f7f5c"), .9 * th); R = R + .15 * th; mid = ss(.15, .95, np.exp(-(np.linalg.norm((p.P - p.P[p.m].mean(0)) * [1, 1, .75], axis=-1) / .036) ** 2) + .06 * p.n(.018, 661, "calm")); c = lay(c, hx("#1f1710"), .45 * mid); p.put(c, np.clip(R - .15 * mid, .25, 1), 0, D * (1 - .5 * mid))  # brown calf from the bindery's box of scraps; the point that lies on desks is dark and smooth as a spoon
    for p in S.pieces("jlining"): n1, n2 = p.n(.12, 5), p.n(.03, 6); a, b = axes(p); st = bump((b / .011 % 1 - .5) * .011, .0006); c = dim(np.broadcast_to(hx("#aea388"), p.m.shape + (3,)), 1 + .05 * n1 + .04 * n2); c = lay(c, hx("#5b5a63"), .55 * st); c = lay(c, hx("#7a6d50"), .4 * ss(.2, 1.4, n1)); p.h += .0002 * n2; p.put(c, .50, 0, .3)
    for p in S.pieces("jturn"):  # the sleeve turned back shows its inside: on top the tweed of the old hem, below it, down to the new fold, the striped lining that was felled to it, shiny from two owners' wrists
        low, ph = turnfold(p); low = low + .0010 * p.n(.06, 19) + .0005 * p.n(.022, 21) - .0192; band = ss(-.0003, .0003, low); arc = ph * .046; h0 = p.h.copy(); tw, Rt, _D = tweed(p, S, seed=9); p.h = h0 + (p.h - h0) * band
        d, t, th = hem(p, allow=.010, fell=0, lift=.0002); n1, n2 = p.n(.12, 15), p.n(.03, 16); a, b = axes(p); st = bump((b / .011 % 1 - .5) * .011, .0007); c = dim(np.broadcast_to(hx("#6b6050"), p.m.shape + (3,)), 1 + .06 * n1 + .05 * n2); c = lay(c, hx("#2f3338"), .55 * st); rub = ss(.008, .0008, np.abs(d)) * np.clip(.7 + .5 * p.n(.03, 17), 0, 1); c = lay(c, hx("#9a8d74"), .45 * rub); c = lay(c, hx("#2c2620"), .40 * ss(.8, .35, p.ao))
        c = c * (1 - band[..., None]) + tw * band[..., None]; c = lay(c, hx("#7a6c50"), .45 * rub * band); k_ = np.floor(arc / .0125); f_ = arc / .0125 - k_ - .5; fell_ = ss(1.2, .7, np.abs(low - .0003 - .35 * f_ * .0125) / .0007) * ss(.21, .15, np.abs(f_ - .4 * (p.rnd(k_, 41) - .5))) * (p.rnd(k_, 42) > .15); c = dim(c, 1 - .55 * bump(low - .0008, .0009)); c = lay(c, hx("#8a7d60"), .75 * fell_)
        cr = (1 - np.minimum(np.abs(p.n(.050, 20)), 1)) ** 6; p.h += (1 - band) * (.0006 + .00018 * cr + .00007 * n2) - .0003 * bump(low - .0008, .0008) + .0003 * fell_
        p.put(c, (.62 - .10 * rub) * (1 - band) + Rt * band, 0, band)
    for p in S.pieces("jthreads"): c, R, _ = cord(p, "#54452f"); p.put(c, R, 0, 0)
    for p in S.pieces("jtuckst"): c, R, _ = cord(p, "#2a2320"); p.put(c, R, 0, 0)
    for p in S.pieces("tie", "tieloop*", "tieknot"):
        c, R, D = knit(p, S, "#363c41", rib=.0046, deep=1.8)
        if p.name.split(".")[0].split(":")[0] == "tie":  # the knot gathers it: a dent under the knot that opens and is lost a hand's breadth further down
            t = (1.451 - p.P[..., 2]) / .238; dx = p.P[..., 0] - (-.007 + .016 * t + .004 * np.sin(5 * t)); f_ = np.exp(-(np.maximum(t, 0) / .16) ** 2); g = np.exp(-(dx / (.0026 + .010 * np.maximum(t, 0))) ** 2) * f_; p.h += .0006 * f_ * np.exp(-((np.abs(dx) - .0070) / .0034) ** 2) - .0014 * g; c = dim(c, 1 - .30 * g)
        p.put(c, R, 0, D)
    for p in S.pieces("jbuttons"): c, R = button(p, "#33271f"); p.put(c, R, 0, 0)
    for p in S.pieces("jbutton1"): p.put(*eagle(p))
    for p in S.pieces("pen"): c, R, D = hide(p, "#19151a", crack=0, edge=False, rough=.24, wear=.3, grain=0); p.put(c, R, 0, 0)
    for q in ("Left", "Right"):
        for p in S.pieces(q + "Oxford", q + "OxTongue"): c, R, M, D = boot(p, S, q + "Oxford", False, "#412f23"); p.put(c, R, M, D)
        for p in S.pieces(q + "OxSole0", q + "OxSole1"): p.put(*sole(p, S, p.name.split(":")[0].split(".")[0]))
        for p in S.pieces(q + "OxLaces"): c, R, _ = cord(p, "#8d7c5c" if q == "Left" else "#1c1815"); p.put(c, R, 0, 0)
    for p in S.pieces("LeftSock", "RightSock"): c, R, D = knit(p, S, "#6a675f"); p.put(c, R, 0, D)
    for p in S.pieces("satchel"):  # canvas; twelve years of lecture notes have pushed its corners out
        n1, n2, n3 = p.n(.25, 501), p.n(.05, 502), p.n(.012, 503, "rough"); w = np.sin(2 * np.pi * p.x / .0034) * np.sin(2 * np.pi * p.y / .0034); th_ = np.abs(np.sin(2 * np.pi * p.x / .0034)) * (w > 0) + np.abs(np.sin(2 * np.pi * p.y / .0034)) * (w <= 0); y1, y2, _f = yarn(p, 504, wide=.0022, long=.022); lv = np.clip(.8 + .35 * n2 + .25 * n3, .25, 1.3); d, t, th = seams(p, kinds=(2, 1), allow=.010, lift=.0006, pucker=.0005, top=(.0040, .0080), pitch=.0035); c = dim(np.broadcast_to(hx("#665a48"), p.m.shape + (3,)), 1 + .03 * n1 + .03 * n2 + .03 * n3 + (.15 * (th_ - .55) + .035 * np.sign(w)) * lv + .055 * y1 - .045 * y2); p.h += .00010 * th_ * lv; z = p.P[..., 2]; c = lay(c, hx("#8d816a"), .5 * level(p.cv + 20 * n2, p.m, .9, .995)); dirt = np.clip(.75 * ss(.880, .800, z + .012 * n2) + .65 * np.exp(-np.abs(d) / .016) * np.clip(.6 + .5 * n2, 0, 1), 0, 1); c = lay(c, hx("#372e22"), .62 * dirt * np.clip(.85 + .25 * n3, 0, 1)); c = lay(c, hx("#26201a"), .5 * ss(.7, .3, p.ao)); c = lay(c, hx("#85795c"), .6 * th); p.h += .0001 * n2; p.put(c, .90, 0, 1)
    for p in S.pieces("satflap", "satstrap*", "satband", "sattab*"):
        nm = p.name; sh = shoulder(p) if nm.startswith("satstrap") else 0; c, R, D = hide(p, "#483626" if nm == "satflap" else "#493424", stitches=(.0050,), seed=len(nm), **(dict(worn="#80684b", crack=.6, rough=.70, grain=1.9, thread="#7a6a4c", cloud=.35) if nm == "satflap" else {**DRY, "crack": DRY["crack"] * (1 - .85 * sh)})); M = np.zeros(p.m.shape, np.float32)
        if nm.startswith("satstrap"): c = lay(c, hx("#211813"), .55 * sh); R = R - .10 * sh
        if nm == "satflap":  # the hand lifts it by the lower edge, always at the same place; short scuffs without a direction everywhere else
            q = p.P; e_ = p.edge(0)[0]; zt = np.quantile(q[..., 2][p.m], .10); hold = np.exp(-((q[..., 1] + .035) / .040) ** 2) * ss(.060, .004, q[..., 2] - zt) * ss(.030, .002, e_); n2, n3 = p.n(.030, 506), p.n(.0075, 507, "rough"); k_ = 1 - np.minimum(np.abs(p.n(.060, 508, "rough")), 1); sc = np.clip(hold * (.6 + .6 * n2) + .55 * k_ ** 12 * ss(-.2, 1.0, n2), 0, 1); c = lay(c, hx("#806a4e"), .46 * sc); R = R + .12 * sc; p.h -= .00004 * sc; y_, z_ = q[..., 1], q[..., 2]; low_ = z_ < zt + .010; cor = [np.array([q[..., 0][p.m & low_].mean(), f_(y_[p.m & low_]), z_[p.m & low_].min()]) for f_ in (np.min, np.max)]; ck = np.max([ss(.034, .006, np.linalg.norm(q - k, axis=-1) + .006 * n2) for k in cor], axis=0); fo_ = ss(.30, .62, p.N[..., 2]) * ss(1.0, .80, p.N[..., 2]) * np.clip(.65 + .45 * n2 + .25 * n3, 0, 1); wr_ = np.clip(np.maximum(.85 * ck * np.clip(.7 + .4 * n3, 0, 1), .70 * fo_), 0, 1); c = lay(c, hx("#8d7555"), .62 * wr_); R = R + .10 * wr_; p.h -= .00006 * wr_  # scuffed corners, and a pale line where it has folded over the top twice a day
            us = np.min([away(p, cloud("sattab%d" % k, "tweed")) for k in (-1, 1)], axis=0); c = lay(c, hx("#2b1f15"), .55 * ss(.0045, .0005, us)); c = lay(c, hx("#8a7253"), .34 * bump(us - .0075, .0034) * np.clip(.6 + .5 * n2, 0, 1))  # and the scars of the two straps that close it
        if nm == "satband": c, R = bends(p, c, R, seed=31, deep=.7)
        if nm.startswith("satband") and "satrivets|DV" in S.Z:
            for (e, r, nn) in comps(S, "satrivets"): q = np.linalg.norm(p.P - e, axis=-1); m = ss(r * 1.0, r * .8, q); p.h += .0008 * np.sqrt(np.clip(1 - (q / r) ** 2, 0, 1)); c = lay(c, hx(BRASS), .95 * m); R = np.where(m > .5, .40, R); M = np.maximum(M, m)
        p.put(c, R, M, D)
    small(S)


SHEETS = dict(Coat=coat_sheet, Kit=kit_sheet, Book=book_sheet, Plain=plain_sheet, Tweed=tweed_sheet)


# ------------------------------------------------------------------------------------------------ onto disk
def pad(A, m, px=16):
    """Colours run out over the border of every piece, so that small mips do not pull grey in."""
    from scipy.ndimage import distance_transform_edt as edt
    i = edt(~m, return_distances=False, return_indices=True); return A[i[0], i[1]]


def save(S, name):
    os.makedirs(OUT, exist_ok=True); m = S.id > 0; f = lambda A: (np.clip(A, 0, 1) * 255 + .5).astype(np.uint8)[::-1]; C = pad(np.clip(S.C, hx("#141414"), 1), m); ao = np.array(S.m["ao"], np.float32); inn = np.isin(S.id, [i + 1 for i, n in enumerate(S.isl) if str(n).endswith(":in")]); ao = np.where(inn, .30 + .70 * ao, ao)  # the inner side of a coat that swings open is not a hole
    for k in S.still: b = S.box[k]; ao[b] = np.where(S.id[b] == k + 1, S.calm(ao[b][..., None], k, b)[..., 0], ao[b])
    N = S.normal(); Image.fromarray(f(C)).save(os.path.join(OUT, name + "_C.png"), compress_level=1); Image.fromarray(f(pad(N, m) * .5 + .5)).save(os.path.join(OUT, name + "_N.png"), compress_level=1)
    Image.fromarray(f(pad(np.stack([S.M, np.where(m, ao, 1), S.D, 1 - S.R], -1), m))).save(os.path.join(OUT, name + "_M.png"), compress_level=1); Image.fromarray(f(pad(np.stack([S.E, S.S, getattr(S, "K", np.zeros_like(S.E))], -1), m))).save(os.path.join(OUT, name + "_E.png"), compress_level=1)


def run(name, q):
    t = time.time(); S = Sheet(name, q); SHEETS[name](S); rest = [S.isl[k] for k in S.box if k not in S.done]; save(S, name); print("TEX %-6s %dpx %.0fs%s" % (name, S.n, time.time() - t, "  NOT PAINTED: " + ", ".join(sorted(set(rest))) if rest else ""), flush=True)


if __name__ == "__main__":
    q = 1; names = []
    for a in sys.argv[1:]:
        if a.startswith("q="): q = int(a[2:])
        else: names.append(a)
    try:
        import skin; SHEETS.update(skin.SHEETS)
    except ImportError: pass
    for n in names or list(SHEETS): run(n, q)
