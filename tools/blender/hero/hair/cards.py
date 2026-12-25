"""Hair cards on the strands of groom.py: a dense layer that hides the scalp, clumps, thin locks, single hairs, baby hairs along the hair line.

Every card is a ribbon with its root at v = 1 and its tip at v = 0 of one column of the sheet (atlas.py).
"""
import numpy as np
import atlas
import groom as G
from groom import ss, un
from scipy.spatial import cKDTree
# triangles are 2 * steps * columns per card. layer: cards, steps, columns, width factor
LOD = [dict(under=(84, 8, 1, 1.0), mid=(230, 10, 1, 1.0), lock=(330, 8, 1, 1.0), free=(23, 14, 1, 1.0), thin=(345, 5, 1, 1.0), fly=(290, 4, 1, 1.0), baby=(590, 2, 1, 1.0)),
       dict(under=(66, 7, 1, 1.10), mid=(130, 6, 1, 1.12), lock=(88, 5, 1, 1.18), free=(12, 8, 1, 1.12), thin=(44, 5, 1, 1.25), fly=(0, 3, 1, 1.0), baby=(90, 2, 1, 1.2)),
       dict(under=(50, 5, 1, 1.35), mid=(88, 4, 1, 1.40), lock=(52, 4, 1, 1.7), free=(8, 6, 1, 1.5), thin=(0, 3, 1, 1.0), fly=(0, 3, 1, 1.0), baby=(0, 2, 1, 1.0))]
CHAIN = ("Hair_F_1", "Hair_F_2")
SOFT = np.array([.45, .75, 1.0])  # normals for the light lean less to the sides than the head does: beside a low lamp the edge between light and dark fell on the parting, and she had two colours of hair (D695)


def hug(h, P):
    """Over her right temple the combed locks stood off the skull like a shelf above bare skin: there they lie down to it (D700)."""
    e, n, _f = h.skull(P); q = P - h.J; w = ss((-q[..., 0] - .036) / .022) * ss((.122 - q[..., 2]) / .030) * ss((.045 - q[..., 1]) / .035); return P - n * (np.maximum(e - .0060, 0) * .72 * w)[..., None]


def opening(y):
    """Half the width of bare scalp along the parting: widest over the forehead, never even, closed behind the crown."""
    return ss((.028 - y) / .090) * np.clip(.0010 + .0004 * np.sin(y * 230 + 1) + .0003 * np.sin(y * 610), .0004, None)


def greyness(P):
    """Where it went grey first: the temples, less over the ears, hardly at the back. P: strands, seen from the head joint."""
    def f(q): x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]; d = np.hypot((y + .058) / .036, (z - .082) / .040); return ss((x - .036) / .022) * np.maximum(ss(1.75 - d), .42 * ss((.10 - z) / .04) * ss((.05 - y) / .04))
    q = P[:, 0]; top = .46 * ss((q[:, 2] - .060) / .040) * (1 - .55 * ss((q[:, 1] - .015) / .05)) + .12  # the rest is pepper and salt, more of it in front and on top: she is fifty-two, and from above a black head between two boards is a hat
    lie = P[:, int(P.shape[1] * .72)]; top = top * (1 - .8 * ss((q[:, 1] + .02) / .04)); own = np.maximum(f(q), .95 * f(lie)); return np.clip(np.maximum(own * np.where(q[:, 0] < 0, 1.0, .80), top), 0, 1)  # it starts at the roots there, more on the side of the changed arm


STREAK = 149  # the approved lock in its middle
def length(q, r, lo=.045, hi=.100):
    """Long on top, cropped above the ears and at the nape, there cut by touch."""
    x, y, z = q.T; side = ss((np.abs(x) - .045) / .020) * ss((.125 - z) / .03); L = r.uniform(lo, hi, len(q)) * np.where((y > .035) & (z < .10), .46, 1.0) * (1 - .52 * side) * np.where((y < -.050) & (z > .09), 1.15, 1.0)
    zc = -.032 + .014 * np.sin(x * 95 + 1.1) * np.sin(x * 41) + r.uniform(-.012, .012, len(q)); return np.where((y > .022) & (z < .115), np.minimum(L, np.maximum(z - zc, .003) / .88 + .004), L)


def pick(q, kinds, weight, r, near=6):
    """A column for every card; neighbours do not get the same one."""
    t = cKDTree(q); got = np.full(len(q), -1)
    for i in r.permutation(len(q)):
        n = got[t.query(q[i], k=min(near, len(q)))[1]]; w = weight[i] * np.maximum(.45 ** np.bincount(n[n >= 0], minlength=len(kinds)), .35)
        got[i] = r.choice(len(kinds), p=w / w.sum())
    return np.array(kinds)[got]


def kink(P, m=9):
    """The sharpest bend of every line, in degrees: a card that breaks over the edge of the ear shows its strands in zigzag."""
    T = un(np.diff(G.resample(P, m), axis=1)); return np.degrees(np.arccos(np.clip((T[:, 1:] * T[:, :-1]).sum(-1), -1, 1))).max(1)


def plan(h, seed=5):
    """All cards of LOD0 in an order in which any beginning covers the head evenly: strands, width, column, flip, roll, extra height for every layer.
    root: cards at the parting pass the first third of the sheet, where the strands begin one by one, within these few metres; elsewhere 0. tail: the last metres that carry the ragged end of a long strip."""
    r = np.random.default_rng(seed); J = h.J; L = {}; A, R = G.locks(h); h.mass = G.Mass(h, A); S = A[STREAK] - J; rim = lambda p: np.clip((h.border(p) + .004) / .018, .42, 1)  # narrow cards at the hair line, or their corners show
    def layer(name, P, W, kinds, weight, first=(), roll=.10, up=0.0, root=0.0, tail=0.0, order=None, seam=0):
        if name not in ("under", "baby", "temple", "new", "cross", "edge"):  # what the shears left of a lock over the ear is not worth a card
            q = P[:, 1] - J; ok = (np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1) > (.030 if name in ("mid", "lock") else .026)) & ((kink(P) < 33) | (name == "free")) & ~((np.abs(q[:, 0]) > .060) & (np.hypot((q[:, 1] + .011) / .019, (q[:, 2] - .037) / .034) < 1.0)); cut = lambda a: a if np.ndim(a) == 0 else np.asarray(a)[ok]; P, W, weight, up, root, tail, seam = P[ok], cut(W), weight[ok], cut(up), cut(root), cut(tail), cut(seam)
        n = len(P); o = G.spread_order(P[:, len(P[0]) // 3], first) if order is None else order; k = pick(P[:, len(P[0]) // 3] - J, kinds, weight, r); f = lambda a: np.broadcast_to(a, n)[o]
        L[name] = dict(P=P[o], W=f(W) * r.uniform(.86, 1.14, n), K=k[o], flip=r.random(n) < .5, roll=r.normal(0, roll, n), up=f(up), root=f(root), tail=f(tail), seam=f(seam))
    tone = lambda P: (greyness(P - J), np.zeros(len(P))); W3 = lambda g, s: np.stack([np.maximum(1.0 - .85 * g, .10), .001 + 1.3 * g * (1 - .9 * ss((g - .60) / .18)), 1.6 * ss((g - .60) / .18)], 1)
    # ---- under layer: long strips close to the skull, from the parting to the hair line
    P, atpart, bare = G.strips(h, r); P = G.trim(h, G.even(P, 25), r); ok = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1) > .035; P, atpart = P[ok], atpart[ok]; P = h.mass.lift(P, r.uniform(.0018, .0036, len(P))); first = P[:, 0, 1] - J[1] < -.0885; g, st = tone(P); print("strips %d, scalp not covered by them %.1f%%" % (len(P), bare * 100), flush=True)
    layer("under", P, .0245 * np.where(atpart > 0, .92, 1) * np.where((atpart == 1) & (P[:, 0, 1] - J[1] < -.086), .62, 1), ["under_a", "under_b", "under_c"], np.stack([np.maximum(1.05 - .9 * g, .10), .001 + 1.2 * g * (atpart < 2), .35 + 0 * g], 1), roll=.04, root=np.where((atpart > 0) & ~first, r.uniform(.003, .008, len(P)), 0), tail=r.uniform(.026, .038, len(P)), order=np.arange(len(P)), seam=(atpart == 1) & ~first); L["under"]["slim"] = np.where(atpart == 2, .5, np.where((atpart == 0) & (h.border(P[:, 0]) < .016), .25, 1.0))
    # ---- clumps and thin locks lie on the approved ones; beside the parting they begin in the parting
    q = A[:, 0] - J; loose = [486, 501, 353, 743, 209]; hero = [389, 583, STREAK, 703, 860, 333];  # loose: the locks that fall over the forehead and her left temple; they hang free, so no dense card lies in them
    d = G.density(q) > .25; d[loose + hero] = True; ln = np.linalg.norm(np.diff(A, axis=1), axis=2).sum(1); dp = np.abs(q[:, 0] - G.part(q[:, 1])); near = np.nonzero((dp < .016) & (q[:, 1] < .026) & (q[:, 1] > -.100) & (q[:, 2] > .09))[0]; crown = h.V[h.V[:, 2] > J[2] + .095]
    for i in near: k = np.sign(q[i, 0] - G.part(q[i, 1])); y0 = q[i, 1] - .15 * dp[i]; c = np.array([G.part(y0) + k * r.uniform(.0002, .0030) + J[0], y0 + J[1]]); c = crown[np.argmin(np.linalg.norm(crown[:, :2] - c, axis=1))]; A[i, 0] = c; m = c * .45 + A[i, 2] * .55; e, n_, _c = h.dist(m[None]); A[i, 1] = m + n_[0] * max(.0028 - e[0], 0)
    def gather(P, i, m):
        """The free locks do not begin at one point on the forehead: they leave the parting side by side, sweep over the hair line as a bent hair does and fall as approved."""
        i = np.array(i); n = len(P); k = np.where(i == 209, 1.0, -1.0); y = np.where(np.arange(n) < 5, r.uniform(-.0985, -.0850, n), r.uniform(-.0980, -.0730, n)); S = np.stack([G.part(y) + k * .0008, y], 1); S = crown[cKDTree(crown[:, :2]).query(S + J[:2])[1]]; j = np.where(i == 209, 4, 7)
        L = G.even([np.concatenate([S[q:q + 1], P[q, j[q]:]]) for q in range(n)], 37); st = np.linalg.norm(np.diff(L, axis=1), axis=2).mean(1)[:, None]; own = (np.arange(37)[None] * st < np.linalg.norm(P[np.arange(n), j] - S, axis=1)[:, None])[..., None]; go = un(np.stack([.85 * k, np.full(n, -.45), np.full(n, -.12)], 1))
        for t in range(360):
            L[:, 1] = L[:, 0] + go * st; D = np.zeros_like(L); D[:, 1:-1] = L[:, :-2] - 2 * L[:, 1:-1] + L[:, 2:]; L[:, 1:-1] += (.04 * D[:, 1:-1] - .07 * (D[:, :-2] - 2 * D[:, 1:-1] + D[:, 2:])) * own[:, 1:-1]
            if t % 18 == 17: low = np.where(h.border(L) > 0, h.mass(L) + .0012, .0026) * ss(np.arange(37) / 9)[None]; L[:, 1:] = np.where(own[:, 1:], h.clear(L[:, 1:], low[:, 1:]), L[:, 1:])
        return G.even(list(L), m)
    go = r.normal(0, .0036, len(near)); go = np.where(q[near, 1] < -.070, np.abs(go), go); A[near, 1:7] += go[:, None, None] * np.sin(np.linspace(.35, 3.14, 6))[None, :, None] * [0, 1, 0]  # at the front only backward, or they fall over her face
    for _ in range(2): A[near, 1:-1] = .25 * A[near, :-2] + .5 * A[near, 1:-1] + .25 * A[near, 2:]
    edge = (h.border(A[:, 0]) < .010) & (q[:, 1] > .012); A = G.longer(A, np.where((q[:, 1] > .03) & (q[:, 2] < .05), .42, .15)); A = G.thick(h, A, R * .8); A = G.straight(G.rise(h, h.clear(G.trim(h, A, r), .0008), np.where(edge, .30, .60))); A = h.mass.settle(A, r, .42); free_ = ~np.isin(np.arange(900), loose + hero); cutf = np.where(free_ & (r.random(900) < .65), r.uniform(.66, .96, 900), 1.0); m_ = A.shape[1]; at_ = np.arange(m_)[None] * cutf[:, None]; i_ = np.minimum(at_.astype(int), m_ - 2); f_ = (at_ - i_)[..., None]; k_ = np.arange(900)[:, None]; A = A[k_, i_] * (1 - f_) + A[k_, i_ + 1] * f_
    t_ = np.linspace(0, 1, m_)[None, :, None]; A = A + un(np.cross(h.skull(A)[1], np.gradient(A, axis=1))) * (r.normal(0, .0060, 900) * free_)[:, None, None] * ss((t_ - .25) / .75) * t_; A = G.wave(h.clear(A, .0008), r, .0005, h.skull(A)[1])
    seam = np.isin(np.arange(900), near) & ~np.isin(np.arange(900), loose); root = np.where(seam, r.uniform(.004, .017, 900) + .008 * ss((-.070 - q[:, 1]) / .02), np.where(edge, r.uniform(.014, .030, 900), 0)); g, st = tone(A); g[209] = .95; st = np.maximum(st, np.isin(np.arange(900), [STREAK])); o = G.spread_order(np.where(d[:, None], A[:, 5], A[hero[0], 5]), hero); o = np.array([i for i in o if d[i] and i not in loose]); m, rest = o[:230], o[230:]
    B0 = G.locks(h)[0]; far = G.on_ear(h, B0, 1.15).sum(1); cand = np.nonzero(d & (far > 2) & (ln > .040))[0]; over = []
    for side in (1, -1):  # over the ears some approved locks stay whole: they hang free of the ear and do not follow its folds
        k = cand[np.sign(q[cand, 0]) == side]
        if len(k): o_ = G.spread_order(B0[k, 6], [int(np.argmax(ln[k]))]); over += list(k[o_[:4]])
    O = G.even(list(G.thick(h, B0[over], R[over] * .8)), 25)
    for _ in range(3):
        O = h.clear(O, .0030)
        for _k in range(8): O[:, 1:-1] = .25 * O[:, :-2] + .5 * O[:, 1:-1] + .25 * O[:, 2:]
    O = G.longer(G.even(list(O), A.shape[1]), .22); white = [STREAK] * 5; keep = np.concatenate([over, white, hero, rest]).astype(int); n0 = len(over) + len(white); side_ = r.normal(0, 1, (len(white), 1, 3)) * .0016 + np.linspace(-.0062, .0062, len(white))[:, None, None] * [0, .8, .6]
    K = np.concatenate([O, A[white] + side_ * ss(np.linspace(0, 1, A.shape[1]) / .3)[None, :, None], A[keep[n0:]]]); s2, r2 = seam[keep], root[keep]; s2[:len(over)], r2[:len(over)] = False, 0  # the streak lies side by side in five locks that every level keeps
    free = loose + loose + [486, 501, 353, 209, 209] + [486, 501, 353, 743, 486, 501, 209, 353]; nf = len(free); cut = np.append(np.ones(5), r.uniform(.70, .96, nf - 5)); Z = gather(G.even([p[:max(int(round(len(p) * f)), 9)] for p, f in zip(A[free], cut)], A.shape[1]) + np.where(np.arange(nf) < 5, 0, 1)[:, None, None] * r.normal(0, .0046, (nf, 1, 3)) * [1, 1, .6] * ss(np.linspace(0, 1, A.shape[1]) / .4)[None, :, None], free, 19)
    layer("free", Z, np.where(np.arange(nf) < 10, .0056, .0042), ["thin_a", "thin_g"], np.tile([1.0, .0], (nf, 1)), range(nf), .16, .0010, r.uniform(.006, .016, nf), seam=np.ones(nf, bool)); L["free"]["roll"][5:10] += np.array([1, -1, 1, 1, -1]) * 1.05  # some are turned, or she has no forelock from the side
    slim = lambda i: .76 - .18 * ss((q[i, 1] + .035) / .045)  # narrow locks behind the crown: broad ones lay there like shingles (D693)
    layer("mid", A[m], slim(m) * .0112 * np.clip(r.lognormal(0, .28, len(m)), .6, 1.6) * np.where(ln[m] < .040, .82, 1.0) * np.where(seam[m], 1.12, 1.0) * rim(A[m, 0]), ["mid_a", "mid_b", "mid_g"], W3(g[m], st[m]), range(len(hero)), .10, .0010 + .0030 * st[m], root[m], seam=seam[m])
    layer("lock", K + r.normal(0, .0009, (len(keep), 1, 3)) * (np.arange(len(keep)) >= n0)[:, None, None], slim(keep) * .0066 * np.where(np.arange(len(keep)) < n0 + len(hero), 1.3, np.clip(r.lognormal(0, .35, len(keep)), .5, 1.8)), ["lock_a", "lock_b", "lock_g"], W3(g[keep], st[keep]), range(n0 + len(hero)), .22, np.clip(R[keep] * .30, .0008, .0018) + .0032 * st[keep], r2, seam=s2)
    # ---- thin locks and single hairs that left the mass: crown, over the ears, nape, along the parting
    p = G.scatter(h, r, lambda q: .0125, lambda q: h.border(q + J) > .005); q = p - J; calm = np.where((np.abs(q[:, 0] - G.part(q[:, 1])) < .012) & (q[:, 2] > .10), .45, 1); e = r.uniform(.0050, .0120, len(p)) * calm; P = G.grow(h, p, length(q, r, .060, .108), e, r, wild=.26, down=.24, end=e * r.uniform(.4, 1.2, len(p))); P = G.straight(h.clear(G.trim(h, P, r), .0008)); P = G.soft(h, G.wave(P, r, .0016, h.skull(P)[1])); few = loose + [486, 353]; P = np.concatenate([gather(G.resample(A[few], P.shape[1]) + r.normal(0, .0030, (len(few), 1, 3)) * ss(np.linspace(0, 1, P.shape[1]) / .4)[None, :, None], few, P.shape[1]), P]); rt = np.where(np.arange(len(P)) < len(few), .008, 0); e0 = G.scatter(h, r, lambda q: .0062, lambda q: (G.density(q, .016) > .28) & (G.density(q, .016) < .80) & (q[:, 1] > .022) & (q[:, 1] < .062) & (q[:, 2] > -.030) & (q[:, 2] < .070) & (np.abs(q[:, 0]) > .035))[:16]
    E = G.grow(h, e0, r.uniform(.028, .046, len(e0)), .0012, r, wild=.30, down=.40, end=r.uniform(.0015, .0045, len(e0)), pull=np.array([0, .35, -.25])); m0 = len(few)
    # the temples went grey first: thin locks of their own that come out from under the long hair there, more on the side of the changed arm
    t0 = G.scatter(h, r, lambda q: .0060, lambda q: ((np.abs(q[:, 0]) > .046) & (q[:, 1] > -.074) & (q[:, 1] < -.034) & (q[:, 2] > .078) & (q[:, 2] < .112)) * 1.0); sd = t0[:, 0] - J[0]; t0 = np.concatenate([t0[sd < 0][:8], t0[sd > 0][:5]]); nt = len(t0); up_ = h.mass(t0, True) + .0030; E = np.concatenate([G.even(list(E), P.shape[1]), G.even(list(G.grow(h, t0, r.uniform(.034, .058, nt), up_ + .0012, r, wild=.24, down=.30, end=up_ * .8 + r.uniform(.0004, .0026, nt))), P.shape[1])])
    P = np.concatenate([P[:m0], E, P[m0:]]); rt = np.concatenate([rt[:m0], np.zeros(len(E)), rt[m0:]]); few = few + [0] * len(E)
    g, st = tone(P); g = np.maximum(g, st); g[m0 + len(E) - nt:m0 + len(E)] = 1.0; layer("thin", P, np.where((np.arange(len(P)) >= m0 + len(E) - nt) & (np.arange(len(P)) < m0 + len(E)), .0078, .0062), ["thin_a", "thin_g"], np.stack([1.05 - g, .002 + 1.5 * ss((g - .60) / .18)], 1), range(len(few)), .30, 0, rt, seam=rt > 0)
    p = G.scatter(h, r, lambda q: .0150, lambda q: h.border(q + J) > .003); q = p - J; calm = np.where((np.abs(q[:, 0] - G.part(q[:, 1])) < .012) & (q[:, 2] > .10), .5, 1); e = h.mass(p, True) * calm + r.uniform(.0010, .0090, len(p)) * calm; P = G.grow(h, p, length(q, r, .050, .115), e, r, wild=.62, down=.12, end=e * r.uniform(.5, 1.6, len(p))); P = G.soft(h, G.wave(G.straight(h.clear(G.trim(h, P, r), .0008)), r, .0030, h.skull(P)[1])); q = P[:, -1] - J; ok = ~((q[:, 1] < -.095) & (q[:, 2] < .122)); k = P.shape[1] // 2 + 1; way = un(np.gradient(A, axis=1))[:, 1:-1].reshape(-1, 3); near = cKDTree(A[:, 1:-1].reshape(-1, 3)).query(P[:, 1:k], k=12)[1]
    ok &= ((un(np.gradient(P, axis=1))[:, 1:k] * un(way[near].mean(2))).sum(-1).mean(1) > .82) | (P[:, 0, 2] - J[2] < .10)  # on top none lies across the combed locks
    P, e, p = P[ok], e[ok], p[ok]; layer("fly", P, .0058, ["fly0", "fly1"], np.ones((len(p), 2)), (), .5)
    # ---- the hair line: short fine hairs, thinner and shorter outward. Over the forehead they grow back into the mass, elsewhere they lie with it
    p = G.scatter(h, r, lambda q: .0043, lambda q: (G.density(q, .014) > .33) & (G.density(q, .014) < .86)); q = p - J; p = p[(q[:, 2] > -.03) & ~G.on_ear(h, p, 1.25) & ((q[:, 1] > -.074) | ((G.density(q, .014) > .74) & (np.abs(q[:, 0] - .02) > .035)))]; q = p - J; brow = ss((-.060 - q[:, 1]) / .02)[:, None] * [[-.10, .30, .22]]; P = G.grow(h, p, r.uniform(.011, .030, len(p)), r.uniform(.0004, .0014, len(p)), r, wild=.50, down=.15, pull=brow); layer("baby", P, .0056, ["baby0", "baby1", "baby2", "baby3"], np.exp(-((np.arange(4)[None] - 3.3 * (1 - (G.density(q, .014) - .33) / .50)[:, None]) / .7) ** 2) + .02, (), .15)
    for k in ("mid", "lock", "thin"): L[k]["P"] = hug(h, h.mass.press(L[k]["P"]))
    # ---- the edge over the forehead: the combed locks run along it, so it was one straight cut. Short thin hairs leave them there and fall onto the skin (D692)
    r = np.random.default_rng(seed + 211); F = G.resample(np.concatenate([L["mid"]["P"], L["lock"]["P"]]), 40); way_ = un(np.gradient(F, axis=1)).reshape(-1, 3); F = F.reshape(-1, 3); q = F - J; c = np.array([0, 0, .070]); a = np.arctan2(q[:, 2] - c[2], q[:, 0]); rad = np.hypot(q[:, 0], q[:, 2] - c[2]); on = np.nonzero((q[:, 1] < -.052) & (rad > .020))[0]; at = []
    for b in np.radians(np.linspace(4, 176, 185)):
        k = on[np.abs(a[on] - b) < .030]
        if len(k) > 5: at.append(k[np.argsort(rad[k])[r.integers(1, 5)]])
    at = np.array(at); n = len(at); T0 = way_[at]; In = c - q[at]; In[:, 1] = 0; In = un(In); s = np.linspace(0, 1, 19)[None, :, None]; ln_ = r.uniform(.016, .040, (n, 1, 1)); turn = r.uniform(.10, .85, (n, 1, 1)); P = F[at][:, None] - T0[:, None] * .006 + T0[:, None] * ln_ * s * (1 - .25 * s) + In[:, None] * ln_ * turn * s ** 1.5 + r.normal(0, .0022, (n, 1, 3)) * s; low = .0006 + .0016 * (1 - s[..., 0]); P = h.clear(P, np.broadcast_to(low, P.shape[:2])); e, nn, _f = h.skull(P); P = P - nn * (np.maximum(e - .0045, 0) * ss(s[..., 0] / .6))[..., None]
    layer("edge", G.even(list(P), L["thin"]["P"].shape[1]), r.uniform(.0030, .0060, n), ["thin_a", "thin_g", "fly0", "fly1"], np.tile([1.0, .10, .25, .25], (n, 1)), (), .25); a = L.pop("edge"); L["thin"] = {k: np.concatenate([a[k], L["thin"][k]]) for k in a}; print("edge over the forehead: %d cards" % n, flush=True)
    # ---- before the ears, in the corner between the locks over the forehead and the ear: cropped hair, mostly grey, two centimetres long. With bare skin there the hair sat on her like a cap
    r = np.random.default_rng(seed + 77)
    def temple(q): x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]; low = np.interp(y, (-.080, -.074, -.066, -.058, -.050, -.043, -.036), (.112, .106, .092, .076, .060, .046, .040)); return ss((z - low) / .012) * (z < .118) * (x > .040) * (y > -.082) * (y < -.032)
    p = G.scatter(h, r, lambda q: np.where(q[:, 0] < 0, .0042, .0062), temple); p = p[~G.on_ear(h, p, 1.15)]; p = p[r.permutation(len(p))]; q = p - J; n = len(p); g = np.clip(.35 + .75 * greyness(np.repeat(q[:, None], 2, 1)), 0, 1)
    P = G.grow(h, p, r.uniform(.015, .027, n) * (.65 + .35 * temple(q)), r.uniform(.0006, .0018, n), r, wild=.34, down=.16); layer("temple", P, .0066, ["thin_g", "thin_a", "baby0", "baby1"], np.stack([g, 1.02 - .7 * g, .75 - .5 * g, .45 * (1 - temple(q)) + .02], 1), (), .15)
    a, b = L.pop("temple"), L["baby"]; nt, nb = min(150, n), len(b["P"]); o = np.argsort(np.concatenate([np.arange(nt) * 3, np.arange(nb) // 2 * 3 + 1 + np.arange(nb) % 2]), kind="stable"); L["baby"] = {k: np.concatenate([a[k][:nt], b[k]])[o] for k in b}; print("temples: %d cards of %d" % (nt, n), flush=True)
    # ---- the parting: single hairs that fell to the wrong side, and short new ones that stand up from the line. Without them the two halves meet in a hard ridge, like two caps
    r = np.random.default_rng(seed + 131); root_ = lambda y, x: crown[cKDTree(crown[:, :2]).query(np.stack([G.part(y) + x, y], 1) + J[:2])[1]]
    n = 150; k = np.where(np.arange(n) % 5 < 3, 1.0, -1.0); lock_ = np.arange(n) % 3 > 0; S = root_(r.permutation(np.append(np.linspace(-.092, -.034, 105), np.linspace(-.034, .020, 45))) + r.uniform(-.0006, .0006, n), k * r.uniform(.001, .007, n)); e = h.mass(S, True) * r.uniform(.4, 1, n) + r.uniform(.0008, .0024, n)  # thin locks too: a clean line was a scar on a head cropped with shears; now it shows only in places (D699)
    P = G.grow(h, S, np.where(lock_, r.uniform(.016, .034, n), r.uniform(.028, .050, n)), e, r, wild=.35, down=.10, end=e * r.uniform(.6, 1.3, n), pull=np.stack([-2.0 * k * r.uniform(.55, 1, n), r.uniform(.1, 1.3, n), 0 * k], 1)); layer("cross", P, np.where(lock_, .0046, .0062), ["fly0", "fly1", "thin_a"], np.stack([1 - lock_ + .001, 1 - lock_ + .001, lock_ + .001], 1), (), .3); a = L.pop("cross"); L["fly"] = {q: np.concatenate([a[q], L["fly"][q]]) for q in a}
    n = 48; S = root_(np.append(r.uniform(-.090, -.030, 32), r.uniform(-.030, .024, 16)), r.uniform(-.0016, .0016, n)); P = G.grow(h, S, r.uniform(.009, .019, n), r.uniform(.0022, .0060, n), r, wild=1.1, down=0, end=r.uniform(.0014, .0052, n)); layer("new", P, .0054, ["baby0", "baby1", "baby2"], np.ones((n, 3)), (), .4); a = L.pop("new"); L["baby"] = {q: np.concatenate([a[q], L["baby"][q]]) for q in a}
    # ---- her left of the parting the hair begins at the edge of the forehead and lies away from it, so the edge was a cut: fine short hairs of every length grow in front of it (D697)
    r = np.random.default_rng(seed + 307); seen = cKDTree(h.skull(F)[2]); p = G.scatter(h, r, lambda q: .0022, lambda q: (G.density(q, .014) > .30) & (np.abs(seen.query(q + J)[0] - .0030) < .0022) & (q[:, 0] > .0395) & (q[:, 0] < .072) & (q[:, 1] < -.044) & (q[:, 2] > .070)); p = p[r.permutation(len(p))][:80]; n = len(p)
    P = G.grow(h, p, r.uniform(.012, .030, n), r.uniform(.0010, .0030, n), r, wild=.42, down=.12); layer("new", P, r.uniform(.0034, .0056, n), ["baby1", "baby2", "baby3"], np.ones((n, 3)), (), .3); a = L.pop("new"); L["baby"] = {q: np.concatenate([a[q], L["baby"][q]]) for q in a}; print("edge on her left: %d cards" % n, flush=True)
    return L


def ribbons(h, C, n, seg, cols, wide, layer, U, far=1.0):
    """The first n cards of a layer as one mesh. Returns V, F, UV, N, T, S and what every point belongs to."""
    P = G.resample(C["P"][:n], seg + 1, .9, C["root"][:n]); n = len(P); m = seg + 1; dl = np.linalg.norm(np.diff(P, axis=1), axis=2); ln = dl.sum(1); t = np.concatenate([np.zeros((n, 1)), np.cumsum(dl, axis=1)], 1) / ln[:, None]; T = np.gradient(P, axis=1); T[:, 0] = P[:, 1] - P[:, 0]; T = un(T); e, sk, _f = h.skull(P); out = h.out(P); Nf = un(sk * .65 + out * .35); Nf = un(Nf - T * (Nf * T).sum(-1, keepdims=True)); B = np.cross(Nf, T)
    even = ss((sk[..., 2] - .50) / .35); a = (C["roll"][:n, None] * (.3 + .7 * t) * (1 - .85 * even))[..., None]; Nf, B = Nf * np.cos(a) + B * np.sin(a), B * np.cos(a) - Nf * np.sin(a); shape = dict(under=[1, 1, .96], mid=[.62, 1, .34], lock=[.50, 1, .26], thin=[.55, 1, .4], fly=[.8, 1, 1], baby=[1, 1, .9])[layer]; w = C["W"][:n, None] * wide * np.interp(t, [0, .35, 1], shape)
    if layer == "under": w = w * np.clip((h.border(_f) + .005) / .017, .42, 1) * (C["slim"][:n, None] + (1 - C["slim"][:n, None]) * ss(t / .25))  # narrow at the hair line and where they all come from one point
    q0 = P[:, 0] - h.J; behind = (q0[:, 1] > 0) & (q0[:, 2] < .045) & (np.abs(q0[:, 0]) > .030); w = w * np.where(behind[:, None], .28 + .72 * ss(t / .38), 1); q1 = P[:, -1] - h.J; bare = (q1[:, 1] > 0) & (np.abs(q1[:, 2] - .020) < .025) & (np.abs(q1[:, 0]) > .045); w = w * np.where(bare[:, None], 1 - .80 * ss((t - .45) / .55), 1)  # behind the ears a lock begins and ends in a point: a straight edge would lie on bare skin there
    x = np.linspace(-1, 1, cols + 1); arch = dict(mid=.13)[layer] if layer == "mid" else 0; pale = np.array([str(q).endswith("_g") for q in C["K"][:n]])[:, None]; up = (C["up"][:n, None] + .0007 * pale) * np.where(C["root"][:n, None] > 0, ss(t / np.where(pale, .07, .25)), 1); V = P[:, :, None] + B[:, :, None] * (w[..., None] / 2 * x)[..., None] + Nf[:, :, None] * (up[..., None] + arch * w[..., None] * (.5 - np.abs(x)) * (ss(t / .2) * (1 - .9 * even))[..., None])[..., None]
    seam = C["seam"][:n].astype(bool)
    if seam.any():  # the parting is one line: the first edge of every card that begins there runs along it, not across the card
        X = V[seam] - h.J; t0 = T[seam][:, 0]; t0 = un(t0 - sk[seam][:, 0] * (t0 * sk[seam][:, 0]).sum(1)[:, None]); k = np.sign(X[:, 2, :, 0].mean(1) - G.part(X[:, 2, :, 1].mean(1)))[:, None]; gap = np.random.default_rng(seg).uniform(-.0010, .0009, (len(X), 1)) + opening(X[:, 0, :, 1]) + np.random.default_rng(seg + 9).uniform(-.0006, .0006, X[:, 0, :, 0].shape); s0 = 0 * gap  # each begins a little beyond the line or short of it, and in front they leave a finger-drawn line of scalp open: closed, the two halves were two caps that met in a ridge (D697)
        for _ in range(3): q = X[:, 0] + t0[:, None] * s0[..., None]; s0 = np.clip(s0 + (G.part(q[..., 1]) + k * gap - q[..., 0]) / (k * np.maximum(k * t0[:, None, 0], .35)), -.012, .012)
        s0 = s0 * ss((.026 - X[:, 0, :, 1]) / .010); V[seam] += (t0[:, None, None] * s0[:, None, :, None]) * (1 - ss((t[seam] * ln[seam][:, None] - .024) / .045))[..., None, None]  # flat on the head and until the hair has bent over, or every card shows its own corner on the crest
    least = dict(under=.0005, mid=.0009, lock=.0015, thin=.0019, fly=.0019, baby=.0003)[layer] + np.minimum((ln / seg) ** 2 / .75, .003)[:, None, None] * (1 if layer != "baby" else 0); low = 0 if layer in ("under", "baby") else h.mass(V); own = (C["root"][:n] == 0) & (layer not in ("under", "baby")); V[:, 1:] = h.clear(V[:, 1:], least + (low if np.ndim(low) == 0 else low[:, 1:]))
    if own.any(): e = h.skull(V[own, 1])[0]; V[own, 0] = h.clear(V[own, 0], np.maximum(.0006 + low[own, 0], .92 * e))  # what begins in the middle of the head begins on top with loose ends: a card that comes up through others shows a straight edge
    V[~own, 0] -= (h.dist(V[~own, 0])[0] + .0007)[..., None] * h.dist(V[~own, 0])[1] * (1 if layer in ("under", "baby") else .8)  # the others begin just inside the skin
    q = V - h.J; w_ = ss((G.part(q[..., 1]) + .002 - q[..., 0]) / .006) * ss((.062 - (G.part(q[..., 1]) - q[..., 0])) / .034) * ss((q[..., 2] - .095) / .02) * (.42 + .16 * ss((-.02 - q[..., 1]) / .05))  # beyond the parting it lies lower: from her left one looked straight at the cards that stood up there
    ev, nv, _f = h.skull(V); V = V - nv * (np.maximum(ev - .0012, 0) * w_)[..., None]
    if layer in ("lock", "thin", "fly"): ev, nv, _f = h.skull(V); flat = ss((nv[..., 2] - .50) / .35) * dict(lock=.22, thin=.50, fly=.55)[layer] * np.random.default_rng(n + 3 * seg).uniform(.55, 1.25, (n, 1, 1)); V = V - nv * (np.maximum(ev - .0024, 0) * np.clip(flat, 0, .75))[..., None]  # flat over the crown, each a little differently: the outline of the head is no comb
    r = np.random.default_rng(n * 7 + seg); tilt = dict(under=.12, mid=.07, lock=.07, thin=.06, fly=.04, baby=.1)[layer]; top = ss((un(sk)[..., 2:3] - .45) / .40)[:, :, None]; Ns = un(h.out(V) * .58 + un(sk)[:, :, None] * .42 + B[:, :, None] * (x * tilt)[:, None] * (1 - .72 * top) + r.normal(0, .025 if layer not in ("thin", "fly") else .02, (n, 1, 1, 3)) * (1 - .6 * top)); Ns = un(Ns * SOFT + [0, 0, .12]); S = np.broadcast_to(T[:, :, None], V.shape)
    root, tail = C["root"][:n, None], C["tail"][:n, None]; go = t * ln[:, None]; end = ln[:, None] - go; full = np.array([atlas.FULL.get(k, .7) for k in C["K"][:n]])[:, None]; a0, a1 = np.where(root > 0, full, 1.0), np.where(tail > 0, .46, 0.0); vv = a1 + (a0 - a1) * (end - tail) / np.maximum(ln[:, None] - tail - root, 1e-6); vv = np.where((tail > 0) & (end < tail), .46 * end / np.maximum(tail, 1e-6), vv); vv = np.where((root > 0) & (go < root), .97 - (.97 - a0) * go / np.maximum(root, 1e-6), np.minimum(vv, a0)); vv = vv * (np.clip(ln / .055, .4, 1)[:, None] if layer == "under" else 1)  # a short strip shows only the lower part of its column
    f = C["flip"][:n]; u = np.array([U[k][:2] for k in C["K"][:n]]); k = (x + 1) / 2; uu = np.where(f[:, None], u[:, 1:] + (u[:, :1] - u[:, 1:]) * k, u[:, :1] + (u[:, 1:] - u[:, :1]) * k); v0, v1 = np.array([U[k][2:] for k in C["K"][:n]]).T[..., None]; vv = v0 + (v1 - v0) * vv; UV = np.stack([np.broadcast_to(uu[:, None], V.shape[:3]), np.broadcast_to(vv[..., None], V.shape[:3])], -1)
    sg = np.where(f, -1.0, 1.0)[:, None, None, None]; Tu = np.broadcast_to(B[:, :, None], V.shape) * sg; Tu = un(Tu - Ns * (Tu * Ns).sum(-1, keepdims=True)); Tu = np.concatenate([Tu, np.broadcast_to(sg, V.shape[:3] + (1,))], -1)
    i = np.arange(n * m * (cols + 1)).reshape(n, m, cols + 1); a, b, c, d = i[:, :-1, :-1], i[:, 1:, :-1], i[:, 1:, 1:], i[:, :-1, 1:]; F = np.stack([np.stack([a, b, c], -1), np.stack([a, c, d], -1)], 3).reshape(-1, 3); q = lambda z: z.reshape(-1, z.shape[-1])
    who = np.broadcast_to(np.arange(n)[:, None, None], V.shape[:3]).ravel(); tt = np.broadcast_to(t[..., None], V.shape[:3]).ravel(); return dict(V=q(V), F=F, UV=q(UV), N=q(Ns), T=q(Tu), S=q(np.ascontiguousarray(S)), who=who, t=tt)


def spread(d, on, k=4):
    """Points all over the cards (on) of a layer, and the row of the card each of them lies at."""
    n = len(on); V = d["V"].reshape(n, -1, 2, 3)[on]; m = V.shape[1]; a = np.linspace(0, m - 1, k * (m - 1) + 1); i = np.minimum(a.astype(int), m - 2); f = (a - i)[None, :, None, None]; X = V[:, i] * (1 - f) + V[:, i + 1] * f; x = np.array([.04, .35, .65, .96])[None, None, :, None]; return X[:, :, :1] * (1 - x) + X[:, :, 1:] * x, a


def tuck(h, low, on, ups, gap, least, reach, most):
    """The cards (on) of a layer go down until they lie under the points ups. Two cards that run through each other cut a grey lock into dark squares. What stands more than `most` above stays: it lies over the lock."""
    e, _n, f = h.skull(ups); X, a = spread(low, on); eL, _n, fL = h.skull(X); _d, j = cKDTree(f).query(fL.reshape(-1, 3), k=10, distance_upper_bound=reach); need = np.maximum(eL - np.append(e, np.inf)[j].min(1).reshape(eL.shape) + gap, 0).max(2); need = np.where(np.isfinite(need) & (need < most), need, 0)
    A = low["V"].reshape(len(on), -1, 2, 3).astype(float); V = A[on]; m = V.shape[1]; W = np.stack([need[:, np.abs(a - i) < 1].max(1) for i in range(m)], 1); W[:, 1:-1] = np.maximum(W[:, 1:-1], .5 * (W[:, :-2] + W[:, 2:])); W[:, 0] = 0
    ev, nv, _f = h.skull(V); lo = np.where(np.arange(m) < 2, max(least, .0014), least)[None, :, None]; A[on] = V - nv * np.clip(np.minimum(W[..., None], ev - lo), 0, None)[..., None]; low["V"] = A.reshape(-1, 3)


def layers(h, R, C):
    """Which hair lies on which: the grey locks on top, then the thin locks, then the clumps, the dense layer at the bottom."""
    al = lambda k: np.ones(R[k]["who"].max() + 1, bool); pale = {k: np.array([str(q).endswith("_g") for q in C[k]["K"][:len(al(k))]]) for k in ("mid", "lock")}
    def pts(k, on): X, a = spread(R[k], on); return X[:, a >= .03 * a[-1]].reshape(-1, 3)
    top = np.concatenate([pts(k, pale[k]) for k in pale]); [tuck(h, R[k], ~pale[k], top, .0005, .0006, .0040, .0060) for k in pale]; tuck(h, R["mid"], al("mid"), pts("lock", al("lock")), .0003, .0009, .0030, .0012); tuck(h, R["free"], np.ones(R["free"]["who"].max() + 1, bool), np.concatenate([pts(k, al(k)) for k in pale]), .0004, .0009, .0030, .0040); tuck(h, R["under"], al("under"), np.concatenate([pts(k, al(k)) for k in pale]), .0005, .0006, .0030, .0030)


def swing(h, P):
    """Which locks hang free over the forehead and may move."""
    q0, q1 = P[:, 0] - h.J, P[:, -1] - h.J; ln = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1); return (q0[:, 1] < -.055) & (q1[:, 1] < -.098) & (ln > .080) & (q1[:, 0] < -.015) & (q1[:, 2] < .105)


def chain(h, P):
    """Two bones along the middle of those locks, in the format of skeleton.json."""
    M = G.resample(P, 11).mean(0); pts = [M[4], M[7], M[10]]; B = []
    for i in range(2): a, b = pts[i], pts[i + 1]; y = un(b - a); x = np.array([1.0, 0, 0]); x = un(x - y * (x @ y)); x = x if abs(y[0]) < .9 else un(np.cross(y, [0, 0, 1.0])); B.append(dict(name=CHAIN[i], parent="Head" if i == 0 else CHAIN[0], head=a.round(5).tolist(), tail=b.round(5).tolist(), frame=np.stack([x, y, np.cross(x, y)], 1).round(6).tolist()))
    return B


def cap(h, D0, C, U, nu=24, nv=10):
    """LOD3: one hood. Its strands leave the parting to both sides and end ragged at the hair line; the streak and two forehead locks lie on it."""
    J = h.J; c = J + np.array([0, .004, .062]); V = D0["V"]; al = (D0["t"] < .80) & (D0["layer"] <= 2); d = V[al] - c; rr = np.linalg.norm(d, axis=1); e = d / rr[:, None]; az = np.arange(nu) / nu * 2 * np.pi; phi = np.arctan2(d[:, 0], -d[:, 1]); low = []
    for a in az: k = np.abs((phi - a + np.pi) % (2 * np.pi) - np.pi) < .17; low.append(np.percentile(np.arctan2(d[k, 2], np.hypot(d[k, 0], d[k, 1])), 5))  # where the hair ends, all the way round
    low = np.array(low); low = .2 * np.roll(low, 1) + .6 * low + .2 * np.roll(low, -1) - .15 * (1 - ss((np.cos(az) - .55) / .3)); y = -.036 - .060 * np.cos(az); crown = h.V[h.V[:, 2] > J[2] + .095]; S = np.stack([G.part(y), y], 1) + J[:2]; S = crown[cKDTree(crown[:, :2]).query(S)[1]] - c  # ring 0 is the parting, gone round once
    r0 = np.linalg.norm(S, axis=1) + .0015; s0 = un(S); E = np.stack([np.sin(az) * np.cos(low), -np.cos(az) * np.cos(low), np.sin(low)], 1); w = np.arccos(np.clip((s0 * E).sum(1), -1, 1))[None, :, None]; t = np.linspace(0, 1, nv)[:, None, None]; D = (np.sin((1 - t) * w) * s0 + np.sin(t * w) * E) / np.sin(w)
    ii = cKDTree(e).query(D.reshape(-1, 3), k=60)[1]; R = np.percentile(rr[ii], 74, axis=1).reshape(nv, nu); R[0] = r0
    for _ in range(2): R[1:] = .5 * R[1:] + .125 * (np.roll(R, 1, 1) + np.roll(R, -1, 1))[1:] + .125 * (R[:-1] + np.vstack([R[2:], R[-1:]]))
    P = c + D * R[..., None]; P[1:] = h.clear(P[1:], .003); e_, n_, f_ = h.skull(P[-1]); P[-1] = f_ + n_ * (.0025 + .55 * np.maximum(e_ - .0025, 0))[:, None]; P = np.concatenate([P, P[:, :1]], 1)
    M = ((P[:, :-1] + P[:, 1:]) / 2).transpose(1, 0, 2) - J; g = greyness(M); r = np.random.default_rng(4); X = np.stack([P[:, :-1], P[:, 1:]], 2); f = r.random(nu) < .5; K = np.array(["under_b" if q > .30 else ("under_c" if r.random() < .35 else "under_a") for q in g]); u = np.array([U[k][:2] for k in K]) + np.array([1, -1]) * 14 / atlas.N; u = np.where(f[:, None], u[:, ::-1], u); v = np.interp(np.linspace(0, 1, nv), [0, 1], [.70, .03])
    UV = np.stack([np.broadcast_to(u[None], (nv, nu, 2)), np.broadcast_to(v[:, None, None], (nv, nu, 2))], -1); T = np.broadcast_to((X[:, :, 1:] - X[:, :, :1]), X.shape) * np.where(f, -1.0, 1.0)[None, :, None, None]; T = T + (np.abs(T).sum(-1, keepdims=True) < 1e-6) * [1e-3, 0, 0]; A = np.gradient(X, axis=0); N = un(h.out(X) + r.normal(0, .10, X.shape)); T = un(T - N * (T * N).sum(-1, keepdims=True)); sg = np.where((np.cross(N, T) * -A).sum(-1) < 0, -1.0, 1.0)
    i = np.arange(nv * nu * 2).reshape(nv, nu, 2); a_, b_, c_, d_ = i[:-1, :, 0], i[1:, :, 0], i[1:, :, 1], i[:-1, :, 1]; F = np.stack([np.stack([a_, b_, c_], -1), np.stack([a_, c_, d_], -1)], 2).reshape(-1, 3); q = lambda z: np.ascontiguousarray(z).reshape(-1, z.shape[-1]); V, N = q(X), q(N); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (n * N[F].sum(1)).sum() < 0: F = F[:, ::-1]
    X = [dict(V=V, F=F, UV=q(UV), N=N, T=np.column_stack([q(T), sg.ravel()]), S=un(q(A)), who=np.zeros(len(V), int), t=np.zeros(len(V)))]
    for k, i, w in (("mid", 2, 1.5), ("free", 0, 1.7), ("free", 1, 1.7)): d = ribbons(h, {a: b[i:i + 1] for a, b in C[k].items()}, 1, 8, 1, w, "mid" if k == "mid" else "lock", U); d["V"] = d["V"] + d["N"] * .0015 * (d["t"] > 0)[:, None]; d["F"] = d["F"] + sum(len(x["V"]) for x in X); d["who"] = d["who"] + len(X); X.append(d)
    return {k: np.concatenate([x[k] for x in X]) for k in X[0]}


def patch(h, c, U, most, seed=3):
    """Look for scalp that the dense layer leaves open and lay more strips there."""
    r = np.random.default_rng(seed); T = G.scatter(h, r, lambda q: .0036, lambda q: (h.border(q + h.J) > .005) & (q[:, 1] > -.088) & ((np.abs(q[:, 0] - G.part(q[:, 1])) > .0035) | (q[:, 1] > .026) | (q[:, 2] < .09)))
    for turn in range(4):
        n = len(c["P"]); d = ribbons(h, c, n, 9, 1, 1.0, "under", U); V, v = d["V"].reshape(n, 10, 2, 3), (d["UV"][:, 1]).reshape(n, 10, 2)[:, :, :1]; a = np.linspace(0, 9, 46); i = np.minimum(a.astype(int), 8); f = (a - i)[None, :, None, None]; V = V[:, i] * (1 - f) + V[:, i + 1] * f; v = (v[:, i] * (1 - f[..., 0]) + v[:, i + 1] * f[..., 0]); x = np.linspace(.08, .92, 8)[None, None, :, None]; X = V[:, :, :1] * (1 - x) + V[:, :, 1:] * x; ok = (v[..., 0] < .80) & (v[..., 0] > .18); foot = h.skull(X[ok].reshape(-1, 3))[2]; open_ = cKDTree(foot).query(T)[0] > .0030
        if turn == 3: print("scalp not covered by the dense layer %.1f%%, %d strips" % (open_.mean() * 100, n), flush=True); return c
        Q = T[open_]; add = []
        while len(Q) > 2 and n + len(add) < most:
            near = cKDTree(Q).query_ball_point(Q, .010); i = int(np.argmax([len(k) for k in near]))
            if len(near[i]) < 3: break
            m = Q[near[i]].mean(0); add.append(m); Q = Q[np.linalg.norm(Q - m, axis=1) > .011]
        if not add: continue
        p = h.dist(np.array(add))[2]; top = np.array([k[-1] for k in G.run(h, p, .034, .0, r, True)]); L = [k[:26] for k in G.run(h, top, r.uniform(-.004, .008, len(top)), .0016, r) if len(k) > 8]
        if not L: continue
        P = h.mass.lift(G.even(L, 25), r.uniform(-.0006, .0010, len(L))); k = len(P); new = dict(P=P, W=np.full(k, .023), K=np.array(["under_a"] * k), flip=r.random(k) < .5, roll=r.normal(0, .04, k), up=np.zeros(k), root=np.zeros(k), tail=np.full(k, .030), seam=np.zeros(k, bool), slim=np.ones(k)); c = {q: np.concatenate([c[q], new[q]]) for q in c}


def build(h, seed=5):
    """{part: arrays} for Hair_LOD0 to Hair_LOD3 and the bones of the chain."""
    C = plan(h, seed); U = atlas.layout(); C["under"] = patch(h, C["under"], U, LOD[0]["under"][0]); out = {}; bones = None; order = ("under", "baby", "mid", "lock", "thin", "fly", "free")
    lp = np.concatenate([G.even(list(p[swing(h, p)]), 11) for p in (C[k]["P"][:LOD[0][k][0]] for k in ("mid", "lock", "free"))]); bones = chain(h, lp); print("locks on the chain:", len(lp), flush=True)
    for l, spec in enumerate(LOD):
        X = []; n = 0; R = {k: ribbons(h, C[k], spec[k][0], *spec[k][1:], "lock" if k == "free" else k, U) for k in order if spec[k][0]}; layers(h, R, C)
        for i, k in enumerate(order):
            c, seg, cols, w = spec[k]
            if not c: continue
            d = R[k]; W = np.zeros((len(d["V"]), 3)); W[:, 0] = 1
            if k in ("mid", "lock", "thin", "free"): sw = swing(h, C[k]["P"][:c])[d["who"]]; a, b = ss((d["t"] - .28) / .30) * sw, ss((d["t"] - .60) / .32) * sw; W = np.stack([1 - a, a * (1 - b), a * b], 1)
            d["W"], d["layer"] = W, np.full(len(d["V"]), i if k != "baby" else 1); d["card"] = d["who"] + 1000 * i; d["F"] = d["F"] + n; n += len(d["V"]); X.append(d)
        out["Hair_LOD%d" % l] = {k: np.concatenate([d[k] for d in X]) for k in X[0]}; print("Hair_LOD%d %d cards, %d triangles, %d points" % (l, sum(len(np.unique(d["who"])) for d in X), len(out["Hair_LOD%d" % l]["F"]), n), flush=True)
    D0 = dict(out["Hair_LOD0"]); D0["layer"] = np.where(D0["layer"] == 0, 0, np.where(D0["layer"] == 2, 1, np.where(D0["layer"] == 3, 2, 5))); d = cap(h, D0, C, U); d["W"] = np.tile([1.0, 0, 0], (len(d["V"]), 1)); d["card"] = d["who"]; d["layer"] = d["who"]; out["Hair_LOD3"] = d; print("Hair_LOD3 cap, %d triangles" % len(d["F"]), flush=True); return out, bones
