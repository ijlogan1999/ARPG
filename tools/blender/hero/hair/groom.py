"""The groom: where hair grows on her head, which way it lies, and the strands that carry the cards. Plain numpy.

python groom.py --freeze     takes the approved locks out of hero_a.npz (part "hair", 900 tubes) into locks.npz; needed only if the sculpted hair changes.

Head space: metres, seen from the head joint. x plus = her left, y minus = her face, z up. Parted on her left, dragged across to her right.
"""
import json, os, sys, time
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "hero", "work")); LOCKS = os.path.join(HERE, "locks.npz")
ss = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def noise(P, scale, seed=0, octaves=2):
    """Smooth 3D noise, about -1..1."""
    r = np.random.default_rng(seed); out = 0; amp = 1.0; tot = 0
    for o in range(octaves): k = un(r.normal(0, 1, (9, 3))); w = 2 * np.pi / (scale / 2 ** o) * r.uniform(.6, 1.4, 9); out = out + amp * np.sin((P @ k.T) * w + r.uniform(0, 6.28, 9)).sum(-1) / 3; tot += amp; amp *= .55
    return np.clip(out / tot, -1, 1)


class Head:
    """Skin of head and neck with quick questions: how far away, which way is out."""
    def __init__(s, path=os.path.join(WORK, "fig", "hero_a.npz")):
        for k in range(8):  # the file is rebuilt now and then
            try: D = np.load(path); V, F = D["body|V"].astype(float), D["body|F"].reshape(-1, 4).astype(int); break
            except Exception as e: print("wait for", path, e, flush=True); time.sleep(30)
        keep = V[:, 2] > 1.48; f = F[keep[F].all(1)]; u = np.unique(f); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.V, s.F, s.id = V[u], m[f], u
        n = np.cross(s.V[s.F[:, 2]] - s.V[s.F[:, 0]], s.V[s.F[:, 3]] - s.V[s.F[:, 1]]); s.A = np.zeros(len(s.V)); N = np.zeros_like(s.V); a = np.linalg.norm(n, axis=1) / 2
        for k in range(4): np.add.at(N, s.F[:, k], n); np.add.at(s.A, s.F[:, k], a / 4)
        s.N = un(N); s.t = cKDTree(s.V); B = {b["name"]: b for b in json.load(open(os.path.join(WORK, "rig", "skeleton.json")))}; s.J = np.array(B["Head"]["head"]); s.bones = B

    def dist(s, P, k=8):
        """Height over the skin, direction out, foot point."""
        q = P.reshape(-1, 3); d, i = s.t.query(q, k=k, workers=2); w = 1 / (d + 1e-3) ** 2; w /= w.sum(1, keepdims=True); n = un((s.N[i] * w[..., None]).sum(1)); c = (s.V[i] * w[..., None]).sum(1); return ((q - c) * n).sum(1).reshape(P.shape[:-1]), n.reshape(P.shape), c.reshape(P.shape)

    def skull(s, P):
        """Like dist, but the ears do not count: hair lies over them, it does not follow their folds."""
        d, n, c = s.dist(P); o = s.out(P); q = P - s.J; e = np.exp(-(((q[..., 1] - .008) / .026) ** 2 + ((q[..., 2] - .026) / .036) ** 2) ** 2) * ss((np.abs(q[..., 0]) - .056) / .008); return d, un(n * (1 - e[..., None]) + o * e[..., None]), c

    def border(s, P):
        """How far places on the skin are from the edge of the hair, in metres; 0 where none grows."""
        if not hasattr(s, "_edge"): s._in = density(s.V - s.J) > .5; s._edge = cKDTree(s.V[~s._in])
        return s._edge.query(P, workers=2)[0] * s._in[s.t.query(P, workers=2)[1]]

    def out(s, P):
        """Outside of the head's volume: the crop shades as one soft mass."""
        c = np.stack([0 * P[..., 0], np.full(P.shape[:-1], s.J[1] + .012), np.minimum(P[..., 2], s.J[2] + .072)], -1); return un(P - c)

    def clear(s, P, least):
        """Lift points until they are at least that far off the skin."""
        for _ in range(3): d, n, _c = s.skull(P); P = P + n * np.maximum(least - d, 0)[..., None]
        return P


class Mass:
    """How high the inside of the hair stands over the skull: under the middle of the approved locks, falling to nothing at the parting and at the hair line. The dense layer lies on it, the rest above it, so no light comes through from the side."""
    def __init__(s, h, A):
        e, _n, f = h.skull(A[:, 2:]); e, f = e.ravel(), f.reshape(-1, 3); s.h = h; u = np.nonzero(density(h.V - h.J) > .3)[0]; u = u[::max(len(u) // 7000, 1)]; V = h.V[u]; E = e[cKDTree(f).query(V, k=45, workers=2)[1]]; m, o = np.percentile(E, 45, axis=1), np.percentile(E, 74, axis=1); s.t = cKDTree(V); nb = s.t.query(V, k=40, workers=2)[1]; s.o = o
        for _ in range(3): m, s.o = m[nb].mean(1), s.o[nb].mean(1)
        q = V - h.J; x, y = q[:, 0], q[:, 1]; d = np.where(y < .030, np.abs(x - part(y)), np.hypot(x - part(.030), y - .030)); s.m = np.clip(.90 * m + .0008 * ss((q[:, 2] - .085) / .02) + .0008, .0006, .0140) * np.where(q[:, 2] > .085, .08 + .92 * ss((d - .0005) / .034), 1) * (.12 + .88 * ss((h.border(V) - .002) / .024))

    def __call__(s, P, top=False):
        q = P.reshape(-1, 3); d, i = s.t.query(q, k=6, workers=2); w = 1 / (d + 1e-3) ** 2; return (((s.o if top else s.m)[i] * w).sum(1) / w.sum(1)).reshape(P.shape[:-1])

    def lift(s, P, more):
        """Lines on the skull -> lines on the mass, `more` metres above it, rising from where they begin."""
        l = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1); e, n, _f = s.h.skull(P); return P + n * (np.maximum(s(P) + np.reshape(more, (-1, 1)) - e, 0) * ss(l / .013) ** .8)[..., None]

    def settle(s, P, r, share, rough=.0012):
        """Neighbours lie at nearly one height, as combed hair does; what hangs free at a tip stays as it is. share: how much of the difference is taken away (more beside the parting)."""
        l = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1); e, n, _f = s.h.skull(P); q = P - s.h.J; near = ss((.055 - np.abs(q[..., 0] - part(q[..., 1]))) / .03) * ss((q[..., 2] - .085) / .02); w = np.clip(share + (.82 - share) * near, 0, 1) * ss((.030 - e) / .010) * ss((s.h.border(P) - .003) / .012); want = np.minimum(1.05 * s(P, True) + .0046 - .0024 * near * ss((.024 - l) / .014) + r.normal(0, rough, len(P))[:, None] * (1 - .5 * near), .0006 + (.75 - (.20 + .30 * ss((.026 - l) / .016)) * near) * l); return P + n * ((want - e) * w)[..., None]


    def press(s, P, more=.0056):
        """On top of the head no lock stands up in a hoop: at most `more` over the height of the approved ones there."""
        e, n, _f = s.h.skull(P); q = P - s.h.J; near = ss((.060 - np.abs(q[..., 0] - part(q[..., 1]))) / .025) * ss((q[..., 2] - .080) / .02); return P - n * (np.maximum(e - 1.05 * s(P, True) - more, 0) * near)[..., None]


def wave(P, r, size, n=None):
    """Unwashed hair keeps a bend: every line sways sideways a little, more toward the tip."""
    l = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1); T = un(np.gradient(P, axis=1)); B = un(np.cross(n if n is not None else np.array([0, 0, 1.0]), T)); k = len(P); return P + B * (r.normal(0, size, k)[:, None] * np.sin(6.28 * l / r.uniform(.045, .085, k)[:, None] + r.uniform(0, 6.28, k)[:, None]) * ss(l / .030))[..., None]


def part(y):
    """The parting: drawn with the fingers, so it wanders."""
    return .0305 + .0022 * np.sin(y * 105 + .6) + .0010 * np.sin(y * 330 + 2)


def line(q):
    """Height of the hair line over the head joint for every place (x, y): high forehead, thin temples, down behind the ear."""
    x, y = np.abs(q[..., 0]), q[..., 1]; front = .112 - .5 * np.maximum(.030 - np.abs(x - .045), 0); side = .112 - .070 * ss((y + .040) / .035) - .076 * ss(y / .055); l = np.where(y < -.040, front, side)
    return l + .0032 * noise(q, .030, 4) + .0016 * noise(q, .009, 5)


def density(q, soft=.010):
    """0..1: how much hair grows at places q on the skin."""
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]; ear = (x > .058) & (np.abs(y - .012) < .024) & (z < .062); return ss((z - line(q)) / soft + .5) * ~ear * (y > -.110) * (z > -.045)


def field(q):
    """Combing direction at places q."""
    x, y, z = q[..., 0], q[..., 1], q[..., 2]; one = np.ones_like(x); d0 = x - part(y); s = np.where(y < .012, np.sign(d0), np.tanh(d0 / (.002 + .55 * np.maximum(y - .012, 0))))
    top = ss((z - .095) / .05); front = ss((-.050 - y) / .035) * (d0 < .008); nape = ss((y - .045) / .035) * (1 - top); W = lambda k: k[..., None]
    d = np.stack([s * .95, .42 * one + .5 * (1 - np.abs(s)), -.05 * one], -1) * W(top) + np.stack([s * .10, .62 * one, -.78 * one], -1) * W(1 - top); d = d * W(1 - front) + np.stack([-.96 * one, .06 * one, -.12 * one], -1) * W(front)
    return un(d * W(1 - nape) + np.stack([-.15 * np.sign(x), .05 * one, -1.0 * one], -1) * W(nape))


def grow(h, p, L, lift, r, steps=10, wild=.10, down=.30, end=None, pull=0.0):
    """Strands combed over the skull step by step, so they hug it. p: roots on the skin, L: lengths, lift: height in the middle. Returns (n, steps + 1, 3)."""
    n = len(p); nd = r.normal(0, 1, (n, 3)); wl = np.broadcast_to(wild, n)[:, None]; P = [p - h.dist(p)[1] * .0012]; d = un(field(p - h.J) + nd * wl * .6 + pull); L, lift = np.broadcast_to(L, n), np.broadcast_to(lift, n); end = lift if end is None else np.broadcast_to(end, n)
    for k in range(steps):
        t = (k + 1) / steps; d = un(.62 * d + .38 * field(P[-1] - h.J) + nd * wl * .25 * t + np.array([0, 0, -down]) * t); e, nn, _c = h.skull(P[-1]); d = un(d - nn * np.minimum((d * nn).sum(1), 0)[:, None] - nn * ((d * nn).sum(1) * (e < .03))[:, None] * .55)
        x = P[-1] + d * (L / steps)[:, None]; e, nn, _c = h.skull(x); want = lift * np.sin(np.pi * min(.12 + t * .62, .62)) * (1 - t ** 2) + end * t ** 2; over = np.maximum(want - e, 0) + np.minimum(want + .004 * t - e, 0) * .5 * (e < .05); P.append(x + nn * over[:, None])
    return np.stack(P, 1)


def run(h, p, over, lift, r, back=False, step=.004, wild=.05, far=.20):
    """Long strands along the skull to the hair line and over it by `over` metres or that much short of it (back: against the flow, `over` metres far or to the parting). Returns a list of (k, 3)."""
    n = len(p); x = p.copy(); P = [x]; nd = r.normal(0, 1, (n, 3)); sg = -1 if back else 1; d = un(field(p - h.J) * sg + nd * wild); over = np.broadcast_to(over, n); left = over.copy(); go = np.ones(n, bool); m = np.ones(n, int); lift = np.broadcast_to(lift, n)
    for k in range(int(far / step)):
        q = x - h.J; left = left - step if back else np.where(density(q, .004) > .5, np.maximum(over, step * .5), left - step); go &= left > 0
        if back: go &= (np.abs(q[:, 0] - part(q[:, 1])) > .006) | (q[:, 2] < .10)
        if not go.any(): break
        d = un(.6 * d + .4 * sg * field(q) + nd * wild * .2); nn = h.skull(x)[1]; d = un(d - nn * (d * nn).sum(1)[:, None]); y = x + d * step; e, nn, _c = h.skull(y); y = y + nn * (lift * ss((k + 1) * step / .018) - e)[:, None]; x = np.where(go[:, None], y, x); m += go; P.append(x)
    P = np.stack(P, 1); cut = np.zeros(n, int) if back else np.round(np.maximum(-over, 0) / step).astype(int); return [P[i, :max(m[i] - cut[i], 2)] for i in range(n)]


def strips(h, r, width=.024, need=2, most=84):
    """Middle lines for the dense cards: from the parting all the way down, so that this layer has no beginnings in the middle of the head. Where they spread, others start behind a neighbour. The first ones cover most.
    Returns the lines, 1 for those that begin at the parting, 2 at the whorl behind it, and the share of scalp nothing covers."""
    y = np.arange(-.094, .027, .0082); y = y + r.uniform(-.0016, .0016, len(y)); a = np.radians(np.linspace(-84, 84, 7)); row = np.concatenate([np.stack([part(y) + k * r.uniform(-.0006, .0018, len(y)), y], 1) for k in (1, -1)] + [np.stack([part(.036) + .004 * np.sin(a), .037 + .004 * np.cos(a)], 1)])
    crown = h.V[h.V[:, 2] > h.J[2] + .095]; row = crown[cKDTree(crown[:, :2]).query(row + h.J[:2])[1]]; p = scatter(h, r, lambda q: .0100, lambda q: density(q) > .6); p = np.array([k[-1] for k in run(h, p, .020, .0, r, True)]); p = np.concatenate([row, p]); n = len(p)
    q = p - h.J; over = r.uniform(-.004, .010, n) + np.where(q[:, 1] > .02, r.uniform(-.004, .012, n), 0); S = run(h, p, over, r.uniform(.0008, .0028, n), r); T = scatter(h, r, lambda q: .0055, lambda q: h.border(q + h.J) > .001); C = np.zeros((n, len(T)), bool)
    for i, k in enumerate(S): C[i] = cKDTree(k).query(T, distance_upper_bound=width * .40)[0] < width * .40
    c = np.zeros(len(T), int); o = []; ok = np.array([len(k) > 6 for k in S])
    for stage in (np.arange(n) < len(row), np.ones(n, bool)):
        while len(o) < most:
            g = (C & (c < need)).sum(1) + .3 * (C & (c < 1)).sum(1); g = np.where(stage & ok, g, -1).astype(float); g[o] = -1; i = int(np.argmax(g))
            if g[i] < (0 if stage is not None and stage.sum() < n else 4): break
            o.append(i); c += C[i]
    fan = len(row) - len(a); return [S[i] for i in o], np.array([(i < len(row)) + (fan <= i < len(row)) for i in o]), (c < 1).mean()


def scatter(h, r, gap, where, most=20000):
    """Places on the skin, none closer than gap(q), where where(q) says so (0..1)."""
    q = h.V - h.J; w = where(q); c = r.choice(len(q), most, p=w * h.A / (w * h.A).sum()); P = h.V[c] + r.normal(0, .0004, (most, 3)); g = np.broadcast_to(gap(P - h.J), most); t = cKDTree(P); off = np.zeros(most, bool); keep = []
    for i in range(most):
        if off[i]: continue
        keep.append(i); off[t.query_ball_point(P[i], g[i])] = True
    return P[keep]


def spread_order(P, first=()):
    """An order in which any beginning is spread evenly over the head; first come the ones that must not go."""
    n = len(P); o = list(first) or [0]; d = np.full(n, np.inf)
    for i in o: d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
    d[o] = -1
    while len(o) < n: i = int(np.argmax(d)); o.append(i); d = np.minimum(d, np.linalg.norm(P - P[i], axis=1)); d[i] = -1; d[o] = -1
    return np.array(o)


def even(S, m):
    """Lines with any number of points -> m points each, evenly spaced."""
    out = np.zeros((len(S), m, 3))
    for i, P in enumerate(S): l = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); out[i] = np.stack([np.interp(np.linspace(0, l[-1], m), l, P[:, j]) for j in range(3)], 1)
    return out


def resample(P, m, bend=0.0, first=None):
    """m points along every line, laid on a smooth curve through the old ones. bend > 0 puts more of them where the line turns. first: length of the first step where it is not 0. P: (n, k, 3)."""
    from scipy.interpolate import CubicSpline
    k = P.shape[1]; x = np.linspace(0, 1, 49); Q = CubicSpline(np.linspace(0, 1, k), P, axis=1)(x); d = np.diff(Q, axis=1); l = np.linalg.norm(d, axis=2); T = d / np.maximum(l, 1e-9)[..., None]; a = np.zeros_like(l); a[:, 1:] = np.arccos(np.clip((T[:, 1:] * T[:, :-1]).sum(2), -1, 1)); a[:, 0] = a[:, 1]; w = l / l.sum(1, keepdims=True) + bend * a / np.maximum(a.sum(1, keepdims=True), .3)
    c = np.concatenate([np.zeros((len(P), 1)), np.cumsum(w, axis=1)], 1); c /= c[:, -1:]; out = np.zeros((len(P), m, 3)); y = np.linspace(0, 1, m)
    for i in range(len(P)):
        z = y
        if first is not None and first[i] > 0: z = np.append(0, np.linspace(np.interp(first[i], np.append(0, np.cumsum(l[i])), c[i]), 1, m - 1))
        out[i] = np.stack([np.interp(z, c[i], Q[i, :, j]) for j in range(3)], 1)
    return out


def trim(h, P, r, more=.008):
    """Cut off what would run into an ear: round the ears she cropped it, by touch, so no two locks end at one height."""
    q = P - h.J; k = P.shape[1]; e = (np.abs(q[..., 0]) > .060) & (np.hypot((q[..., 1] + .011) / .019, (q[..., 2] - .037) / .034) < r.uniform(.82, 1.16, len(P))[:, None]); e[:, :2] = False; out = []
    for i in range(len(P)):
        if not e[i].any(): out.append(P[i]); continue
        j = int(np.argmax(e[i])); d = P[i, j] - P[i, j - 1]; out.append(np.concatenate([P[i, :j], (P[i, j - 1] + un(d) * min(more * r.random(), np.linalg.norm(d)))[None]]))
    return even(out, k)


def on_ear(h, P, size=1.0):
    q = P - h.J; return (np.abs(q[..., 0]) > .062) & (np.hypot((q[..., 1] + .011) / .019, (q[..., 2] - .037) / .034) < size)


def straight(P, most=38):
    """End a lock where it would have to turn sharply: at an ear or a fold it stands off or is cut, it does not go round the corner."""
    T = un(np.diff(P, axis=1)); a = np.degrees(np.arccos(np.clip((T[:, 1:] * T[:, :-1]).sum(2), -1, 1))); a[:, :2] = 0; k = P.shape[1]; return even([p[:max(int(np.argmax(b > most)) + 2, 3)] if (b > most).any() else p for p, b in zip(P, a)], k)


def soft(h, P, turns=5):
    """Take the corners out of single hairs, without pushing them into the skin."""
    for _ in range(turns): P = P.copy(); P[:, 1:-1] = .25 * P[:, :-2] + .5 * P[:, 1:-1] + .25 * P[:, 2:]
    return np.concatenate([P[:, :1], h.clear(P[:, 1:], .0012)], 1)


def rise(h, P, slope=.55):  # slope: one number or one per line
    """Hair leaves the skin at a slant, also where a short lock would jump up."""
    e, n, _c = h.skull(P); s = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1); return P - n * np.maximum(e - .0003 - np.reshape(slope, (-1, 1)) * s, 0)[..., None]


def longer(P, share):
    """The same lines, longer by that share at the tip, in the direction they had."""
    k = P.shape[1]; d = P[:, -1] - P[:, -2]; Q = np.concatenate([P, (P[:, -1] + d * np.reshape(share, (-1, 1)) * (k - 1))[:, None]], 1); return even(list(Q), k)


def thick(h, P, more):
    """Move lines outward by `more` metres: the outline was that of tubes, the cards lie where their outsides were."""
    l = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], 1); _e, n, _f = h.skull(P); o = h.out(P); return P + un(n + o) * (np.reshape(more, (-1, 1)) * ss(l / .020))[..., None]


def locks(h):
    """The 900 approved locks (middle lines, radius), set back onto the skin if the head has moved since."""
    D = np.load(LOCKS); G = D["G"].astype(float); r0 = D["root"].astype(float); G = G + (h.dist(G[:, 0])[2] - r0)[:, None]; return G, D["R"].astype(float)


if __name__ == "__main__" and "--freeze" in sys.argv:
    h = Head(); H = np.load(os.path.join(WORK, "fig", "hero_a.npz"))["hair|V"].reshape(900, 11, 5, 3).astype(float); G = H.mean(2); np.savez_compressed(LOCKS, G=G.astype(np.float32), R=np.linalg.norm(H - G[:, :, None], axis=3).mean(2)[:, 3].astype(np.float32), root=h.dist(G[:, 0])[2].astype(np.float32)); print("frozen", G.shape, os.path.getsize(LOCKS))
