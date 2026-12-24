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
SPRING = dict(Coat=(1.5, .55, .6, .020), Folio=(1.9, .45, .5, .030), Satchel=(1.8, .45, .5, .040), Cover=(4.5, .35, .15, .010), Hair=(2.8, .40, .2, .004))
HOLD = dict(Coat=.7, Hair=.5)  # how much a joint wants to its own place at the body, the rest follows the joint above it
HINGE = dict(Cover=(-14, 165))  # covers turn about their seam only: degrees forward and back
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
        s.S, s.chains, s.floor = S, chains, floor; n = len(chains); m = max(len(c) for c in chains); s.n, s.m = n, m; z = lambda *k: np.zeros((n, m) + k); s.has, s.H, s.D, s.L, s.om, s.da, s.gr, s.ra = np.zeros((n, m), bool), z(3), z(3), z(), z(), z(), z(), z(); s.parent = [S[c[0]]["parent"] for c in chains]; s.hinge = np.zeros(n, bool); s.hold = np.array([HOLD.get(c[0].split("_")[0], 0.0) for c in chains]); s.ax = np.zeros((n, 3)); s.lim = np.zeros((n, 2))
        for i, c in enumerate(chains):
            k, d, g, r = spring[c[0].split("_")[0]]; h = c[0].split("_")[0] in HINGE; s.hinge[i] = h
            if h: s.ax[i] = np.array(S[c[0]]["frame"])[:, 0]; s.lim[i] = np.radians(HINGE[c[0].split("_")[0]])
            for j, b in enumerate(c): a, t = np.array(S[b]["head"]), np.array(S[b]["tail"]); s.has[i, j] = True; s.H[i, j], s.L[i, j], s.D[i, j] = a, np.linalg.norm(t - a), un(t - a); s.om[i, j], s.da[i, j], s.gr[i, j], s.ra[i, j] = 2 * np.pi * k, d, g, r
        s.cb = [c[0] for c in caps]; s.ca, s.ce, s.cr = np.array([c[1] for c in caps]), np.array([c[2] for c in caps]), np.array([c[3] for c in caps]); T = s.H + s.D * s.L[..., None]; mid = s.H + s.D * s.L[..., None] / 2; s.clear = np.zeros((n, m, len(caps)))
        for k in range(len(caps)): d = np.minimum(s._far(T, s.ca[k], s.ce[k]), s._far(mid, s.ca[k], s.ce[k])); s.clear[..., k] = np.minimum(s.cr[k] + s.ra, d - .001)
        ix = {c[0]: i for i, c in enumerate(chains)}; s.links = [(ix[a], ix[b], j, np.linalg.norm(T[ix[a], j] - T[ix[b], j]), q) for a, b, q in links if a in ix and b in ix for j in range(min(len(chains[ix[a]]), len(chains[ix[b]])))]; s.on = False

    @staticmethod
    def _near(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1); return a + d * t[..., None]
    @staticmethod
    def _far(p, a, b): return np.linalg.norm(p - Springs._near(p, a, b), axis=-1)

    def settle(s, P):
        R = np.stack([P[b][0] for b in s.parent]); t = np.stack([P[b][1] for b in s.parent]); s.R0, s.t0 = R, t; s.At = np.einsum("nij,nmj->nmi", R, s.H + s.D * s.L[..., None]) + t[:, None]; s.Tg = s.At.copy(); s.V = np.zeros_like(s.At); s.now = np.repeat(R[:, None], s.m, 1); s.cap0 = s._caps(P); s.on = True

    def _caps(s, P): return np.stack([np.stack([P[b][0] @ a + P[b][1], P[b][0] @ e + P[b][1]]) for b, a, e in zip(s.cb, s.ca, s.ce)])

    def tick(s, P, dt):
        """Moves everything on by dt towards the pose P = {bone: (A, t)}."""
        if not s.on: s.settle(P); return
        R1 = np.stack([P[b][0] for b in s.parent]); t1 = np.stack([P[b][1] for b in s.parent]); c1 = s._caps(P); k = max(1, int(np.ceil(dt / STEP - 1e-6))); h = dt / k; dR = np.einsum("nji,njk->nik", s.R0, R1); an = np.array([np.linalg.norm([q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]]) for q in dR]); ax = np.array([[q[2, 1] - q[1, 2], q[0, 2] - q[2, 0], q[1, 0] - q[0, 1]] for q in dR]); an = np.arctan2(an, np.trace(dR, axis1=1, axis2=2) - 1); ax = np.where(np.abs(an)[:, None] > 1e-7, ax, [1.0, 0, 0])
        for q in range(1, k + 1): f = q / k; s._step(s.R0 @ turn(ax, an * f), s.t0 * (1 - f) + t1 * f, s.cap0 * (1 - f) + c1 * f, h)
        s.R0, s.t0, s.cap0 = R1, t1, c1

    def _bend(s, i, T, at, head, j):
        """Keeps the length, the cone round the resting direction, and for covers the hinge."""
        rest = np.einsum("nij,nj->ni", T, s.D[i, j]); w = at - head; h = s.hinge[i]
        if h.any(): a = np.einsum("nij,nj->ni", T, s.ax[i]); w = np.where(h[:, None], w - a * (w * a).sum(1, keepdims=True), w); an = np.arctan2((np.cross(rest, w) * a).sum(1), (rest * w).sum(1)); an = np.clip(an, s.lim[i, 0], s.lim[i, 1]); wh = np.einsum("nij,nj->ni", turn(a, an), rest); w = np.where(h[:, None], wh, w)
        w = un(np.where(np.linalg.norm(w, axis=1, keepdims=True) > 1e-7, w, rest)); c = (rest * w).sum(1); far = (c < np.cos(MAXBEND)) & ~h
        if far.any(): p = un(w - rest * c[:, None]); w = np.where(far[:, None], rest * np.cos(MAXBEND) + p * np.sin(MAXBEND), w)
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
                    at = s._push(at, C[k], s.clear[i, j, k]); mid = (head[i] + at) / 2; at = at + (s._push(mid, C[k], s.clear[i, j, k]) - mid) * 1.6
                at[:, 2] = np.maximum(at[:, 2], s.floor + np.minimum(s.ra[i, j], .012)); at = s._bend(i, T[i], at, head[i], j); s.At[i, j] = at; T[i] = fromto(np.einsum("nij,nj->ni", T[i], s.D[i, j]), at - head[i]) @ T[i]; s.now[i, j] = T[i]; head[i] = at
        v = (s.At - start) / h; n = np.linalg.norm(v, axis=2, keepdims=True); s.V = v * np.minimum(1, 14 / np.maximum(n, 1e-9))

    @staticmethod
    def _push(p, c, clear): q = Springs._near(p, c[0], c[1]); w = p - q; d = np.linalg.norm(w, axis=1); m = (d < clear) & (d > 1e-5); return np.where(m[:, None], q + w * (clear / np.maximum(d, 1e-9))[:, None], p)

    def bones(s):
        """{bone: (A, t)} of all chains."""
        o = {}
        for i, c in enumerate(s.chains):
            head = s.R0[i] @ s.H[i, 0] + s.t0[i]
            for j, b in enumerate(c): A = s.now[i, j]; o[b] = (A, head - A @ s.H[i, j]); head = s.At[i, j]
        return o


class Stage:
    SHARE = .6  # of the roll that the twist bones take

    def __init__(s, chains=("chains.json",), hair=True):
        s.B = json.load(open(os.path.join(RIG, "skeleton.json"))); ex = [b for c in chains for b in json.load(open(os.path.join(RIG, c)))]; h = os.path.join(WORK, "hair", "hair_bones.json")
        if hair and os.path.exists(h): ex += json.load(open(h))
        s.S = {b["name"]: b for b in s.B + ex}; g = {}
        for b in ex:
            if not b["name"].startswith("Swag"): g.setdefault(b["name"] if b["name"].startswith("Cover") else b["name"].rsplit("_", 1)[0], []).append(b["name"])
        s.chains = list(g.values()); s.swag = [b["name"] for b in ex if b["name"].startswith("Swag")]; o = ["Coat_F_1", "Coat_LF_1", "Coat_L_1", "Coat_LS_1", "Coat_LB_1", "Coat_B_1"]; s.links = [(a, b, .6) for a, b in zip(o, o[1:])] + [("Coat_RB_1", "Coat_RS_1", .6)]; s.caps = capsules(s.S); s.J = {n: np.array(b["head"]) for n, b in s.S.items()}; s.T = {n: np.array(b["tail"]) for n, b in s.S.items()}

    def _twist(s, M):
        for S in ("Left", "Right"):
            for b, src, base, sg in ((S + "LowerArm", S + "Hand", S + "LowerArm", 1), (S + "UpperArm", S + "UpperArm", S + "Shoulder", -1)):
                u = un(s.T[b] - s.J[b]); a = roll(M[base][0].T @ M[src][0], u); A = M[b][0] @ turn(u, sg * s.SHARE * a)[0]; M[b + "_Twist"] = (A, M[b][0] @ s.J[b] + M[b][1] - A @ s.J[b])
        return M

    def _swag(s, M):
        """The chain from belt to book: a hanging line of fixed length between two ends."""
        if not s.swag: return M
        P = np.array([s.J[b] for b in s.swag] + [s.T[s.swag[-1]]]); a = M["Hips"][0] @ P[0] + M["Hips"][1]; e = M["Folio_2"][0] @ P[-1] + M["Folio_2"][1]; L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); X = hang(a, e, max(L, np.linalg.norm(e - a) * 1.02), len(P)); R = M["Hips"][0]
        for i, b in enumerate(s.swag): A = fromto((R @ un(P[i + 1] - P[i]))[None], (X[i + 1] - X[i])[None])[0] @ R; M[b] = (A, X[i] - A @ P[i])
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
                N["root"] = q.root; out[tt[k]] = s._swag(N); k += 1
        return [out[t] for t in times]

    def _flying(s, N, q):
        R, P = q.folio; m = np.array([.226, 0, .868]); A0, t0 = N["Folio_2"]; far = np.linalg.norm((P + q.root) - (A0 @ m + t0)); f = 1.0; N["Folio_2"] = (R, P + q.root - R @ m); h = s.J["Folio_1"]; a = N["Hips"][0] @ h + N["Hips"][1]; e = R @ s.T["Folio_1"] + N["Folio_2"][1]; A = fromto((N["Hips"][0] @ un(s.T["Folio_1"] - h))[None], (e - a)[None])[0] @ N["Hips"][0]
        N["Folio_1"] = (R, N["Folio_2"][1]) if far > .06 else (A, a - A @ h)

    def still(s, G=None, L=None, root=(0, 0, 0), feet=None, arms=None, seconds=2.0):
        J = {k: s.J[k] for k in rig.BONES}; T = {k: s.T[k] for k in rig.TIPS}; ax = dict(X=rig.X, Y=rig.Y, Z=rig.Z); G = {k: [(ax.get(a, a) if isinstance(a, str) else a, d) for a, d in v] for k, v in (G or {}).items()}; M, _j, _t = rig.stand(J, T, G, L, root, feet, arms=arms) if feet is not None else rig.pose(G=G, L=L, root=root, J=J, T=T); M = s._twist(dict(M)); sp = Springs(s.S, s.chains, s.caps, s.links); low = min((M[S + "Toes"][0] @ (s.T[S + "Toes"] - [0, 0, s.T[S + "Toes"][2]]) + M[S + "Toes"][1])[2] for S in ("Left", "Right")); sp.floor = min(0, low); sp.settle(M)
        for _ in range(int(seconds * 60)): sp.tick(M, 1 / 60)
        N = dict(M); N.update(sp.bones()); N["root"] = np.zeros(3); return s._swag(N)


def hang(a, b, L, n, g=(0, 0, -1.0)):
    """n points of a chain of length L hanging between a and b."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = -un(np.asarray(g, float)); d = b - a; v = d @ u; hv = d - u * v; H = np.linalg.norm(hv); L = max(L, np.linalg.norm(d) * 1.0005)
    if H < 1e-4: hv = np.array([1e-4, 0, 0]); H = 1e-4
    e = hv / H; k = np.sqrt(L * L - v * v) / H; lo, hi = 1e-4, 60.0
    for _ in range(70):
        m = (lo + hi) / 2
        if np.sinh(min(m, 300)) / m < k: lo = m
        else: hi = m
    z = (lo + hi) / 2; c = H / (2 * z); x0 = H / 2 - c * np.arctanh(np.clip(v / L, -1 + 1e-12, 1 - 1e-12)); sa = np.linspace(0, L, n); s0 = c * np.sinh(-x0 / c); x = x0 + c * np.arcsinh((sa + s0) / c); y = c * np.cosh((x - x0) / c) - c * np.cosh(x0 / c); return a + e * x[:, None] + u * y[:, None]


def skin(D, M, keys=("V", "N")):
    """Points and normals of a zone (arrays V, N, W, bones) in a frame."""
    V, W, B = np.asarray(D["V"], float), D["W"], [str(b) for b in D["bones"]]; o = np.zeros_like(V); N = np.zeros_like(V); n0 = np.asarray(D["N"], float)
    for k, b in enumerate(B):
        i = np.nonzero(W[:, k] > 1e-5)[0]
        if len(i): A, t = M[b]; w = W[i, k, None]; o[i] += w * (V[i] @ A.T + t); N[i] += w * (n0[i] @ A.T)
    return o, un(N)
