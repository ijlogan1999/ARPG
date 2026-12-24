"""Her and everything on her at any moment of a clip or in a test pose. Plain numpy, works inside Blender.

    s = Stage()
    F = s.play("walk", [0, .1, .2])            # one entry per time: {bone: (A, t)}, point' = A @ point + t; what hangs has moved since the start of the clip
    F = s.still(G={"LeftUpperArm": [("Y", -120)]})   # a test pose, everything hangs still
    V, N = skin(zone, F[0])

Coat, covers, book, chain and satchel move by the same rules as HeroSprings.cs: joints on springs, small implicit steps, capsules for the legs, a floor. Lengths in metres, seconds.
"""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "motion")]
WORK = os.path.normpath(os.path.join(HERE, "../../../hero/work")); ZON, RIG = os.path.join(WORK, "zones"), os.path.join(WORK, "rig")
import rig
G9 = np.array([0, 0, -9.81]); STEP = 1 / 120; AIR = 1.5; MAXBEND = np.radians(80)
# first bone of a chain begins with: swings per second, damping (1 = no swing back), pull of the ground, radius of the cloth
SPRING = dict(Coat=(1.5, .55, .6, .046), Folio=(1.9, .45, .5, .030), Satchel=(1.8, .45, .5, .040), Cover=(4.5, .35, .15, .010), Hair=(2.8, .40, .2, .004))
HOLD = dict(Coat=.7, Hair=.5)  # how much a joint wants to its own place at the body, the rest follows the joint above it
HINGE = dict(Cover=(-14, 165))  # covers turn about their seam only: degrees forward and back
OVER = ("Coat",)  # cloth that stays on the side of a leg on which it lay at rest: the leg pushes it ahead and never comes through
WIDE = 1.6  # so many times wider than it is counts a leg there, so that it does not slip between two chains
# chains sewn to one cloth, and how firmly
LINKS = [(a, b, .6) for a, b in zip(("Coat_F_1", "Coat_LF_1", "Coat_L_1", "Coat_LS_1", "Coat_LB_1"), ("Coat_LF_1", "Coat_L_1", "Coat_LS_1", "Coat_LB_1", "Coat_B_1"))] + [("Coat_RB_1", "Coat_RS_1", .6)]
CAPS = None


def un(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def turn(a, d):
    """Rotations about axes a (n,3) by d radians."""
    a = un(np.atleast_2d(a)); d = np.atleast_1d(d); K = np.zeros((len(a), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -a[:, 2], a[:, 1], a[:, 2], -a[:, 0], -a[:, 1], a[:, 0]; return np.eye(3) + np.sin(d)[:, None, None] * K + (1 - np.cos(d))[:, None, None] * K @ K


def fromto(a, b):
    """Shortest turn that takes a to b, for many."""
    a, b = un(a), un(b); v = np.cross(a, b); s = np.linalg.norm(v, axis=1); c = (a * b).sum(1); ax = np.where(s[:, None] > 1e-9, v, np.array([1.0, 0, 0])); return turn(ax, np.arctan2(s, c))


def roll(R, u):
    """Angle by which R turns about the axis u (swing taken out)."""
    q = np.array([1 + R[0, 0] + R[1, 1] + R[2, 2], R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]); a = 2 * np.arctan2(q[1:] @ u, q[0]) if q[0] > 1e-6 else np.pi; return (a + np.pi) % (2 * np.pi) - np.pi


def capsules(S, actor=None):
    """One capsule per part of a leg, as wide as the leg is (the same as stage/hero_json.py)."""
    A = np.load(actor or os.path.join(RIG, "actor.npz")); names = [str(b) for b in A["bones"]]; C = []
    def add(b, lo, hi, scale=.92, part=.5):
        s = S[b]; h, t, F = np.array(s["head"]), np.array(s["tail"]), np.array(s["frame"]); ln = np.linalg.norm(t - h); q = (A["V"][A["W"][:, names.index(b)] > part] - h) @ F; m = (q[:, 1] > lo * ln) & (q[:, 1] < hi * ln); c = np.median(q[m][:, [0, 2]], 0); r = float(np.median(np.hypot(q[m, 0] - c[0], q[m, 2] - c[1]))) * scale; C.append((b, h + F @ [c[0], lo * ln, c[1]], h + F @ [c[0], hi * ln, c[1]], r))
    for s in ("Left", "Right"): add(s + "UpperLeg", .05, .95); add(s + "LowerLeg", .02, .85)
    add("Hips", .0, .9, .80, .4); return C


class Springs:
    def __init__(s, S, chains, caps, links=(), spring=SPRING, floor=0.0):
        """S: bones by name; chains: lists of bone names from the body to the end."""
        s.S, s.chains, s.floor = S, chains, floor; n = len(chains); m = max(len(c) for c in chains); s.n, s.m = n, m; z = lambda *k: np.zeros((n, m) + k); s.has, s.H, s.D, s.L, s.om, s.da, s.gr, s.ra = np.zeros((n, m), bool), z(3), z(3), z(), z(), z(), z(), z(); s.parent = [S[c[0]]["parent"] for c in chains]; s.hinge = np.zeros(n, bool); s.hold = np.array([HOLD.get(c[0].split("_")[0], 0.0) for c in chains]); s.ax = np.zeros((n, 3)); s.lim = np.zeros((n, 2)); s.corner = [np.array(S[c[0]]["corners"]) - S[c[0]]["head"] if "corners" in S[c[0]] and s.hinge[q] else None for q, c in enumerate(chains)]; s.tips = {(q, j): np.array(S[b]["corners"]) - S[b]["head"] for q, c in enumerate(chains) for j, b in enumerate(c) if "corners" in S[b] and not s.hinge[q]}
        for i, c in enumerate(chains):
            k, d, g, r = spring[c[0].split("_")[0]]; h = c[0].split("_")[0] in HINGE; s.hinge[i] = h
            if h: s.ax[i] = np.array(S[c[0]]["frame"])[:, 0]; s.lim[i] = np.radians(HINGE[c[0].split("_")[0]])
            for j, b in enumerate(c): a, t = np.array(S[b]["head"]), np.array(S[b]["tail"]); s.has[i, j] = True; s.H[i, j], s.L[i, j], s.D[i, j] = a, np.linalg.norm(t - a), un(t - a); s.om[i, j], s.da[i, j], s.gr[i, j], s.ra[i, j] = 2 * np.pi * k, d, g, r
        s.cb = [c[0] for c in caps]; s.ca, s.ce, s.cr = np.array([c[1] for c in caps]), np.array([c[2] for c in caps]), np.array([c[3] for c in caps]); T = s.H + s.D * s.L[..., None]; mid = s.H + s.D * s.L[..., None] / 2; s.clear = np.zeros((n, m, len(caps)))
        for k in range(len(caps)): d = np.minimum(s._far(T, s.ca[k], s.ce[k]), s._far(mid, s.ca[k], s.ce[k])); s.clear[..., k] = np.minimum(s.cr[k] + s.ra, d - .001)
        c0 = np.array(S["Hips"]["head"]) if "Hips" in S else np.zeros(3); s.O = un((s.H[:, 0] - c0) * [1, 1, 0]); s.keep = np.zeros((2, n, m, len(caps))); ov = np.array([c[0].split("_")[0] in OVER for c in chains]); s.cloth = ov
        for w_, P_ in enumerate((T, mid)):
            for k in range(len(caps)): v = P_ - s._near(P_, s.ca[k], s.ce[k]); so = np.einsum("nmi,ni->nm", v, s.O); l = np.linalg.norm(v - so[..., None] * s.O[:, None], axis=2); g = s._wall(l, s.clear[..., k]); s.keep[w_, ..., k] = np.where(ov[:, None] & s.has & (so > .005), np.clip((so - .001) / np.maximum(g, 1e-6), 0, 1), 0)
        ix = {c[0]: i for i, c in enumerate(chains)}; s.links = [(ix[a], ix[b], j, np.linalg.norm(T[ix[a], j] - T[ix[b], j]), q) for a, b, q in links if a in ix and b in ix for j in range(min(len(chains[ix[a]]), len(chains[ix[b]])))]; s.on = False
        s.side = np.repeat(np.arange(n)[:, None], 2, 1); s.mid = mid
        for a, b, _s in links:
            if a in ix and b in ix: s.side[ix[a], 1], s.side[ix[b], 0] = ix[b], ix[a]

    @staticmethod
    def _near(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1); return a + d * t[..., None]
    @staticmethod
    def _far(p, a, b): return np.linalg.norm(p - Springs._near(p, a, b), axis=-1)

    @staticmethod
    def _wall(l, clear): return clear * np.sqrt(np.maximum(1 - (l / np.maximum(WIDE * clear, 1e-6)) ** 2, 0))

    def settle(s, P):
        R = np.stack([P[b][0] for b in s.parent]); t = np.stack([P[b][1] for b in s.parent]); s.R0, s.t0 = R, t; s.capR = np.stack([P[b][0] for b in s.cb]); s.At = np.einsum("nij,nmj->nmi", R, s.H + s.D * s.L[..., None]) + t[:, None]; s.Tg = s.At.copy(); s.V = np.zeros_like(s.At); s.now = np.repeat(R[:, None], s.m, 1); s.cap0 = s._caps(P); s.on = True

    def _caps(s, P): return np.stack([np.stack([P[b][0] @ a + P[b][1], P[b][0] @ e + P[b][1]]) for b, a, e in zip(s.cb, s.ca, s.ce)])

    def tick(s, P, dt):
        """Moves everything on by dt towards the pose P = {bone: (A, t)}."""
        if not s.on: s.settle(P); return
        R1 = np.stack([P[b][0] for b in s.parent]); t1 = np.stack([P[b][1] for b in s.parent]); c1 = s._caps(P); s.capR = np.stack([P[b][0] for b in s.cb]); k = max(1, int(np.ceil(dt / STEP - 1e-6))); h = dt / k; dR = np.einsum("nji,njk->nik", s.R0, R1); an = np.array([np.linalg.norm([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) for q in dR]); ax = np.array([[q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]] for q in dR]); an = np.arctan2(an, np.trace(dR, axis1=1, axis2=2) - 1); ax = np.where(np.abs(an)[:, None] > 1e-7, ax, [1.0, 0, 0])
        for q in range(1, k + 1): f = q / k; s._step(s.R0 @ turn(ax, an * f), s.t0 * (1 - f) + t1 * f, s.cap0 * (1 - f) + c1 * f, h)
        s.R0, s.t0, s.cap0 = R1, t1, c1

    def _tips(s, i, j, T, head, at):
        """Lifts the end of a joint until no corner of the cloth it carries lies in the floor."""
        for k, c in enumerate(i):
            Q = s.tips.get((c, j))
            if Q is None or min(at[k, 2], head[c, 2]) > s.floor + .35: continue
            A = fromto((T[c] @ s.D[c, j])[None], (at[k] - head[c])[None])[0] @ T[c]; low = head[c, 2] + (Q @ A.T)[:, 2].min(); at[k, 2] += max(s.floor + .003 - low, 0)

    def _ground(s, i, T, head, an):
        """The ground folds a cover over: the nearest angle at which none of its corners lies in the floor, or the one at which it lies least deep."""
        for k, c in enumerate(i):
            if s.corner[c] is None: continue
            a, P = T[k] @ s.ax[c], s.corner[c] @ T[k].T; up = a[2] * (P @ a); A, B = P[:, 2] - up, np.cross(a, P)[:, 2]; low = lambda g: head[k][2] + (A * np.cos(g)[:, None] + B * np.sin(g)[:, None] + up).min(1)
            if low(an[k:k + 1])[0] >= s.floor + .002: continue
            g = np.linspace(s.lim[c, 0], s.lim[c, 1], 61); z = low(g); ok = z >= s.floor + .002; an[k] = g[ok][np.abs(g[ok] - an[k]).argmin()] if ok.any() else g[z.argmax()]
        return an

    def _bend(s, i, T, at, head, j):
        """Keeps the length, the cone round the resting direction, and for covers the hinge."""
        rest = np.einsum("nij,nj->ni", T, s.D[i, j]); w = at - head; h = s.hinge[i]
        if h.any(): a = np.einsum("nij,nj->ni", T, s.ax[i]); w = np.where(h[:, None], w - a * (w * a).sum(1, keepdims=True), w); an = np.arctan2((np.cross(rest, w) * a).sum(1), (rest * w).sum(1)); an = s._ground(i, T, head, np.clip(an, s.lim[i, 0], s.lim[i, 1])); wh = np.einsum("nij,nj->ni", turn(a, an), rest); w = np.where(h[:, None], wh, w)
        w = un(np.where(np.linalg.norm(w, axis=1, keepdims=True) > 1e-7, w, rest)); c = (rest * w).sum(1); p = un(w - rest * c[:, None]); most = np.where(s.cloth[i], np.radians(105) if j else MAXBEND + np.radians(40) * np.clip((p * np.einsum("nij,nj->ni", T, s.O[i])).sum(1), 0, 1), MAXBEND); far = (c < np.cos(most)) & ~h  # a skirt may rise over a lifted thigh, but not fold through the body
        if far.any(): w = np.where(far[:, None], rest * np.cos(most)[:, None] + p * np.sin(most)[:, None], w)
        return head + w * s.L[i, j][:, None]

    def _step(s, R, t, C, h):
        pull = G9 - np.einsum("nij,j->ni", R, G9); T = R.copy(); head = np.einsum("nij,nj->ni", R, s.H[:, 0]) + t; start = s.At.copy()
        for j in range(s.m):
            i = np.nonzero(s.has[:, j])[0]; Ti = T[i]; own = np.einsum("nij,nj->ni", R[i], s.D[i, j]); q_ = s.hold[i][:, None]; tg = head[i] + un(np.einsum("nij,nj->ni", Ti, s.D[i, j]) * (1 - q_) + own * q_) * s.L[i, j][:, None]; carried = (tg - s.Tg[i, j]) / h; s.Tg[i, j] = tg; k = s.om[i, j][:, None] ** 2; d = 2 * s.da[i, j][:, None] * s.om[i, j][:, None]
            s.V[i, j] = (s.V[i, j] + h * (k * (tg - s.At[i, j]) + d * carried + s.gr[i, j][:, None] * pull[i])) / (1 + h * (d + AIR) + h * h * k); at = s._bend(i, Ti, s.At[i, j] + s.V[i, j] * h, head[i], j); s.At[i, j] = at; T[i] = fromto(np.einsum("nij,nj->ni", Ti, s.D[i, j]), at - head[i]) @ Ti; head[i] = at
        for _ in range(2):
            for a, b, j, r, q in s.links:
                w = s.At[b, j] - s.At[a, j]; n = np.linalg.norm(w); g = min(max(n, r * .8), r * 1.15)
                if n > 1e-5 and abs(n - g) > 1e-7: w = w * (.5 * q * (n - g) / n); s.At[a, j] += w; s.At[b, j] -= w
            T = R.copy(); head = np.einsum("nij,nj->ni", R, s.H[:, 0]) + t
            for j in range(s.m):
                i = np.nonzero(s.has[:, j])[0]; at = s.At[i, j].copy()
                for k in range(len(s.cr)):
                    o = s.O[i] @ s.capR[k].T; at = s._push(at, C[k], s.clear[i, j, k], o, s.keep[0, i, j, k]); mid = (head[i] + at) / 2; at = at + (s._push(mid, C[k], s.clear[i, j, k], o, s.keep[1, i, j, k]) - mid) * 1.6
                at[:, 2] = np.maximum(at[:, 2], s.floor + np.minimum(s.ra[i, j], .012)); s._tips(i, j, T, head, at); at = s._bend(i, T[i], at, head[i], j); s.At[i, j] = at; T[i] = fromto(np.einsum("nij,nj->ni", T[i], s.D[i, j]), at - head[i]) @ T[i]; s.now[i, j] = T[i]; head[i] = at
        v = (s.At - start) / h; n = np.linalg.norm(v, axis=2, keepdims=True); s.V = v * np.minimum(1, 14 / np.maximum(n, 1e-9))

    @staticmethod
    def _push(p, c, clear, o, keep):
        """Out of a leg: the shortest way, or for cloth with a side (keep > 0) towards that side o of the leg."""
        q = Springs._near(p, c[0], c[1]); w = p - q; d = np.linalg.norm(w, axis=1); m = (d < clear) & (d > 1e-5) & (keep <= 0); so = (w * o).sum(1); g = keep * Springs._wall(np.linalg.norm(w - so[:, None] * o, axis=1), clear)
        return np.where(m[:, None], q + w * (clear / np.maximum(d, 1e-9))[:, None], np.where(((keep > 0) & (g > 0) & (so < g))[:, None], p + o * (g - so)[:, None], p))

    def faces(s):
        """Angle by which every joint turns about its own length, so that it faces as the cloth between its neighbours does. Without it a skirt that is spread wide or pushed into a deep fold keeps the light and the thickness of its resting shape."""
        a = np.zeros((s.n, s.m)); head = np.concatenate([(np.einsum("nij,nj->ni", s.R0, s.H[:, 0]) + s.t0)[:, None], s.At[:, :-1]], 1); mid = (head + s.At) / 2; u = un(s.At - head)
        for i, j in zip(*np.nonzero(s.has)):
            p, q = (k if s.has[k, j] else i for k in s.side[i])
            if p == q: continue
            r, v = s.now[i, j] @ (s.mid[q, j] - s.mid[p, j]), mid[q, j] - mid[p, j]; w = np.linalg.norm(v); r, v = r - u[i, j] * (r @ u[i, j]), v - u[i, j] * (v @ u[i, j]); a[i, j] = np.clip(np.linalg.norm(v) / max(w, 1e-6) * 2.5 - .5, 0, 1) * np.arctan2(u[i, j] @ np.cross(r, v), r @ v)
        return u, a

    def bones(s):
        """{bone: (A, t)} of all chains."""
        o = {}; u, a = s.faces()
        for i, c in enumerate(s.chains):
            head = s.R0[i] @ s.H[i, 0] + s.t0[i]
            for j, b in enumerate(c): A = turn(u[i, j], a[i, j])[0] @ s.now[i, j]; o[b] = (A, head - A @ s.H[i, j]); head = s.At[i, j]
        return o


class Stage:
    SHARE = .6  # of the roll that the twist bones take

    def __init__(s, chains=("chains.json",), hair=True):
        s.B = json.load(open(os.path.join(RIG, "skeleton.json"))); ex = [b for c in chains for b in json.load(open(os.path.join(RIG, c)))]; h = os.path.join(WORK, "hair", "hair_bones.json")
        if hair and os.path.exists(h): ex += json.load(open(h))
        s.S = {b["name"]: b for b in s.B + ex}; g = {}
        for b in ex:
            if not b["name"].startswith("Swag"): g.setdefault(b["name"] if b["name"].startswith("Cover") else b["name"].rsplit("_", 1)[0], []).append(b["name"])
        s.chains = list(g.values()); s.swag = [b["name"] for b in ex if b["name"].startswith("Swag")]; s.links = LINKS; s.caps = capsules(s.S); s.J = {n: np.array(b["head"]) for n, b in s.S.items()}; s.T = {n: np.array(b["tail"]) for n, b in s.S.items()}

    def _twist(s, M):
        for S in ("Left", "Right"):
            for b, src, base, sg in ((S + "LowerArm", S + "Hand", S + "LowerArm", 1), (S + "UpperArm", S + "UpperArm", S + "Shoulder", -1)):
                u = un(s.T[b] - s.J[b]); a = roll(M[base][0].T @ M[src][0], u); A = M[b][0] @ turn(u, sg * s.SHARE * a)[0]; M[b + "_Twist"] = (A, M[b][0] @ s.J[b] + M[b][1] - A @ s.J[b])
        return M

    def _swag(s, M, grip=0.0):
        """The chain from belt to book, the same rules as HeroRopes.cs: it keeps its length, runs out of the ring when the book flies away and goes through the fist while she holds it. What lies behind the ring is shrunk to nothing."""
        if not s.swag: return M
        P = np.array([s.J[b] for b in s.swag] + [s.T[s.swag[-1]]]); n = len(P) - 1; way = np.r_[np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)[::-1])[::-1], 0]; first = sum(1 for b in s.swag if s.S[b].get("park")); shown = way[first]; R, t = M["Hips"]; ring = R @ P[first] + t; end = M["Folio_2"][0] @ P[-1] + M["Folio_2"][1]; h = s.J["LeftHand"]; k = h * .45 + s.J["LeftMiddleProximal"] * .55 + np.array(s.S["LeftHand"]["frame"]) @ [0, 0, .025]; fist = M["LeftHand"][0] @ k + M["LeftHand"][1]
        far, tf, rest = np.linalg.norm(ring - end), np.linalg.norm(end - fist), np.linalg.norm(fist - ring); free = max(shown, far * 1.004); g = grip * grip * (3 - 2 * grip); length = free * (1 - g) + max(shown, tf + rest * 1.05) * g; st = max(1, length / way[0]); calm = (1 - g) * np.clip(1 - abs(far - np.linalg.norm(P[first] - P[-1])) / .12, 0, 1); inn = un(np.array([M["root"][0] if "root" in M else 0, M["root"][1] if "root" in M else 0, ring[2]]) - ring)
        q = way * st; X = np.empty((n + 1, 3)); vis = q <= length + 1e-9; X[~vis] = ring + inn * (q[~vis] - length)[:, None]; a = hang(end, ring, free, at=np.minimum(q[vis], free))
        if g > 0: u = q[vis]; b = end + (fist - end) * np.clip(u / max(tf, 1e-4), 0, 1)[:, None]; o = u > tf; b[o] = hang(fist, ring, max(length - tf, rest * 1.004), at=u[o] - tf); a = a * (1 - g) + b * g
        off = np.zeros((n + 1, 3)); r0 = way <= shown + 1e-6; off[r0] = P[r0] - hang(P[-1], P[first], shown, at=way[r0]); X[vis] = a + (off @ R.T)[vis] * calm
        for i, b in enumerate(s.swag):
            A = fromto((R @ un(P[i + 1] - P[i]))[None], (X[i + 1] - X[i])[None])[0] @ R
            if q[i + 1] > length + .03: A = A * .001
            M[b] = (A, X[i] - A @ P[i])
        return M

    def _frame(s, p):
        """Bones of the body from a Posed of motion/clip.py."""
        import clip
        M = {n: (p.R[i], p.P[i] + p.root - p.R[i] @ clip.J[i]) for i, n in enumerate(clip.NAMES) if not n.endswith("_Twist") and n != "Root"}; return s._twist(M)

    def play(s, name, times, fps=60, rounds=2, before=1.0):
        """Frames of a clip at the given times (seconds from its start). A loop has run some rounds before, a single clip comes out of standing still."""
        import clip
        w = clip.load(name); sp = Springs(s.S, s.chains, s.caps, s.links); out = {}; t0 = -rounds * w.seconds if w.loop else -before; n = int(round((max(times) - t0) * fps)) + 1; tt = sorted(times); k = 0; dt = 1 / fps; sp.floor = 0
        for i in range(n + 1):
            t = t0 + i * dt; q = w.at(t) if w.loop else w.at(max(t, 0)); M = s._frame(q); sp.tick(M, dt)
            while k < len(tt) and tt[k] <= t + dt / 2:
                N = dict(M); N.update(sp.bones())
                if q.folio is not None and t >= 0: s._flying(N, q)
                ev = w.events; gr = float(np.clip((t - ev["grip"]) / .07, 0, 1) * np.clip((ev["let"] - t) / .07, 0, 1)) if "grip" in ev else 0.0; N["root"] = q.root; out[tt[k]] = s._swag(N, gr); k += 1
        return [out[t] for t in times]

    def _flying(s, N, q):
        R, P = q.folio; m = np.array([.226, 0, .868]); A0, t0 = N["Folio_2"]; far = np.linalg.norm((P + q.root) - (A0 @ m + t0)); f = 1.0; N["Folio_2"] = (R, P + q.root - R @ m); h = s.J["Folio_1"]; a = N["Hips"][0] @ h + N["Hips"][1]; e = R @ s.T["Folio_1"] + N["Folio_2"][1]; A = fromto((N["Hips"][0] @ un(s.T["Folio_1"] - h))[None], (e - a)[None])[0] @ N["Hips"][0]
        N["Folio_1"] = (R, N["Folio_2"][1]) if far > .06 else (A, a - A @ h)

    def still(s, G=None, L=None, root=(0, 0, 0), feet=None, arms=None, seconds=1.6, ramp=.9):
        """The body in one pose. It moves there from rest within ramp seconds, so that a leg pushes the cloth ahead of it as it does in the game, and the cloth then has some time to come to rest."""
        J = {k: s.J[k] for k in rig.BONES}; T = {k: s.T[k] for k in rig.TIPS}; ax = dict(X=rig.X, Y=rig.Y, Z=rig.Z)
        def at(k):
            g, l = ({n: [(ax.get(a, a) if isinstance(a, str) and q else a, d * k) for a, d in v] for n, v in (Q or {}).items()} for Q, q in ((G, 1), (L, 0))); r = tuple(np.asarray(root, float) * k); f = {n: tuple(np.asarray(v, float) * k) if np.ndim(v) else v * k for n, v in (feet or {}).items()}
            return s._twist(dict((rig.stand(J, T, g, l, r, f, arms=arms) if feet is not None else rig.pose(G=g, L=l, root=r, J=J, T=T))[0]))
        M = at(1.0); sp = Springs(s.S, s.chains, s.caps, s.links); low = min((M[S + "Toes"][0] @ (s.T[S + "Toes"] - [0, 0, s.T[S + "Toes"][2]]) + M[S + "Toes"][1])[2] for S in ("Left", "Right")); sp.floor = min(0, low); sp.settle(at(0.0)); n = int(ramp * 60)
        for q in range(1, n): k = q / n; sp.tick(at(k * k * (3 - 2 * k)), 1 / 60)
        for _ in range(int(seconds * 60)): sp.tick(M, 1 / 60)
        N = dict(M); N.update(sp.bones()); N["root"] = np.zeros(3); return s._swag(N)


def hang(a, b, L, n=0, g=(0, 0, -1.0), at=None):
    """n points of a chain of length L hanging between a and b, or the points at given distances from a."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = -un(np.asarray(g, float)); d = b - a; v = d @ u; hv = d - u * v; H = np.linalg.norm(hv); L = max(L, np.linalg.norm(d) * 1.0005)
    if H < 1e-4: hv = np.array([1e-4, 0, 0]); H = 1e-4
    e = hv / H; k = np.sqrt(L * L - v * v) / H; lo, hi = 1e-4, 60.0
    for _ in range(70):
        m = (lo + hi) / 2
        if np.sinh(min(m, 300)) / m < k: lo = m
        else: hi = m
    z = (lo + hi) / 2; c = H / (2 * z); x0 = H / 2 - c * np.arctanh(np.clip(v / L, -1 + 1e-12, 1 - 1e-12)); sa = np.linspace(0, L, n) if at is None else np.asarray(at, float); s0 = c * np.sinh(-x0 / c); x = x0 + c * np.arcsinh((sa + s0) / c); y = c * np.cosh((x - x0) / c) - c * np.cosh(x0 / c); return a + e * x[:, None] + u * y[:, None]


def skin(D, M, keys=("V", "N")):
    """Points and normals of a zone (arrays V, N, W, bones) in a frame."""
    V, W, B = np.asarray(D["V"], float), D["W"], [str(b) for b in D["bones"]]; o = np.zeros_like(V); N = np.zeros_like(V); n0 = np.asarray(D["N"], float)
    for k, b in enumerate(B):
        i = np.nonzero(W[:, k] > 1e-5)[0]
        if len(i): A, t = M[b]; w = W[i, k, None]; o[i] += w * (V[i] @ A.T + t); N[i] += w * (n0[i] @ A.T)
    return o, un(N)
