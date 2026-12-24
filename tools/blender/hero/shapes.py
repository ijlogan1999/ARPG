"""python shapes.py [Zone ...] [show]   what cloth and skin do at the joints and bones cannot do: corrective shapes

A small cloth calculation lifts her arms out of the bind pose into a few key poses (posed.KEYS). Skin that slides, seams that are pulled up, folds that
pile up on the shoulder: the difference to what the bones alone make of it is turned back into the bind pose and stored in the zone files as
shape_<name> (places) and nshape_<name> (normals), one set for each side. How much of each a frame needs says posed.drive(), in the game HeroShapes.cs.
Runs after weights.py and fit.py and before lods.py. show: writes the pieces in their key poses to hero/work/t/shape_<zone>_<key>.npz as well.
"""
import os, sys, json, time
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags, identity, vstack
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
import posed, weights, figure, rig
from posed import un
ZON = posed.ZON; OUT = os.path.join(posed.WORK, "t")
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def rotations(A):
    """Nearest rotations of many 3x3 matrices."""
    u, s, v = np.linalg.svd(A); d = np.sign(np.linalg.det(u @ v)); u[:, :, 2] *= d[:, None]; return u @ v


class Net:
    """A mesh with its neighbours: how each point has turned between two states."""
    def __init__(s, X, F):
        s.X, s.F, s.n = X, F, len(X); e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0); s.e = np.concatenate([e, e[:, ::-1]]); s.A = csr_matrix((np.ones(len(s.e)), (s.e[:, 0], s.e[:, 1])), (s.n, s.n)); s.deg = np.maximum(np.asarray(s.A.sum(1)).ravel(), 1)
        q = X[s.e[:, 1]] - X[s.e[:, 0]]; s.w = 1 / np.maximum((q * q).sum(1), 1e-8); s.q = q * s.w[:, None]; s.N0 = s.normals(X)
        s.I = csr_matrix((np.ones(len(s.e)), (s.e[:, 0], np.arange(len(s.e)))), (s.n, len(s.e))); s.len = np.sqrt(1 / np.bincount(s.e[:, 0], s.w, s.n).clip(1e-6) * s.deg)

    def normals(s, x): c = np.cross(x[s.F[:, 1]] - x[s.F[:, 0]], x[s.F[:, 2]] - x[s.F[:, 0]]); o = np.zeros_like(x); [np.add.at(o, s.F[:, k], c) for k in range(3)]; return un(o)

    def turns(s, x, N=None):
        """Rotation of every point's surroundings from the bind pose to x. The normals take part, or a flat piece could flip over."""
        p = x[s.e[:, 1]] - x[s.e[:, 0]]; C = (s.I @ (p[:, :, None] * s.q[:, None, :]).reshape(-1, 9)).reshape(-1, 3, 3); n = s.normals(x) if N is None else N; return rotations(C + (s.deg * .5)[:, None, None] * n[:, :, None] * s.N0[:, None, :])

    def smooth(s, x, n, k=.5):
        P = diags(1 / s.deg) @ s.A
        for _ in range(n): x = x + k * (P @ x - x)
        return x


class Mush:
    """Smooths a posed skin and puts its forms back on: no corners, no swellings where the bones meet."""
    def __init__(s, net, n): s.net, s.n = net, n; s.S = net.smooth(net.X, n); s.low = Net(s.S, net.F); s.d = net.X - s.S
    def __call__(s, x): y = s.net.smooth(x, s.n); return y + np.einsum("nij,nj->ni", s.low.turns(y), s.d)


class Poser:
    """Bones in a key pose, everything that hangs stays where it is."""
    PARTS = dict(arm=("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"), elbow=("LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"), wrist=("Hand", "Thumb", "Index", "Middle", "Ring", "Little"), hip=("Leg", "Foot", "Toes"), knee=("LowerLeg", "Foot", "Toes"))

    def __init__(s): s.st = posed.Stage(); s.J, s.T = s.st.J, s.st.T

    def __call__(s, joint, key, k=1.0):
        """k: share of the way there. The collarbones take their share of a raised arm."""
        M = {b: (np.eye(3), np.zeros(3)) for b in s.st.S}; _p, bone, _k = posed.JOINTS[joint]
        for S, sg in (("Left", 1), ("Right", -1)):
            b = s.J[S + bone]; h = b; d0 = un(s.T[S + bone] - b); d1 = posed.way(s.st.S, joint, key, S, sg); w = np.cross(d0, d1); g = np.arccos(np.clip(d0 @ d1, -1, 1))
            if joint == "arm":
                a = s.J[S + "Shoulder"]; up, front = key; f = np.radians(front); C = posed.turn(np.array([0, 0, 1.0]), -sg * k * np.radians(14) * np.sin(f) * min(up / 90, 1))[0] @ posed.turn(np.array([0, 1.0, 0]), -sg * k * np.radians(max(up - 30, 0) * .33) * np.cos(f))[0]; M[S + "Shoulder"] = (C, a - C @ a); h = C @ (b - a) + a
            R = posed.turn(un(w), g * k)[0]
            for n in M:
                if n.startswith(S) and any(q in n[len(S):] for q in s.PARTS[joint]): M[n] = (R, h - R @ b)
        return s.st._twist(M)


def skin(V, W, names, M):
    """Points under the bones, and the matrix of every point."""
    A = np.zeros((len(V), 3, 3)); t = np.zeros((len(V), 3))
    for k, b in enumerate(names):
        i = np.nonzero(W[:, k] > 1e-6)[0]
        if len(i): R, q = M[b]; A[i] += W[i, k, None, None] * R; t[i] += W[i, k, None] * q
    return np.einsum("nij,nj->ni", A, V) + t, A


class Body:
    """Her own body: the form under every cloth. Round the joint its corners are smoothed away."""
    SOFT = dict(arm=70, elbow=16, wrist=8, hip=60, knee=24)
    # bone that lies right under the skin: carried by which bone, its middle from the joint (across to her outside, along, to the back, metres), half its size, and how far the skin goes over it softly
    BONE = dict(elbow=(("LowerArm", (-.006, -.0140, .0120), (.0095, .0190, .0120)), ("UpperArm", (-.0225, .000, .004), (.0065, .0110, .0095)), ("UpperArm", (.0060, -.002, .004), (.0065, .0095, .0085))))

    def __init__(s):
        r = weights.Rig(); b, J, _t = figure.rest("L1"); b.W = weights.wrists(b, J); q = b.F; V = b.V.astype(float); F = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); s.net = Net(V, F); s.st = posed.Stage(); s.W, s.names = r.half(r.twist(V, r.wide(b.W))), r.names; s.mush = {k: Mush(s.net, n) for k, n in s.SOFT.items()}
        ball = lambda k, a, b: np.maximum(*[step(b, a, np.linalg.norm(V - J[S + k], axis=1)) for S in ("Left", "Right")]); s.near = {k: v[:, None] for k, v in dict(arm=step(.24, .15, np.linalg.norm((V - [0, 0, 1.47]) * [.55, 1, .62], axis=1)), elbow=ball("LowerArm", .07, .12), wrist=ball("Hand", .045, .08), hip=ball("UpperLeg", .16, .24), knee=ball("LowerLeg", .09, .15)).items()}

    def __call__(s, joint, M):
        x, A = skin(s.net.X, s.W, s.names, M); y = s.mush[joint](x); y = x + (y - x) * s.near[joint]
        if joint in s.BONE: y = y + s.net.smooth(s.bones(joint, M, y), 2)
        return y, x, A

    def bones(s, joint, M, y, skin_=.0035, soft=.003):
        """How far bones push the skin out that lie right under it: the tip of the elbow and the two knobs beside it. In the bind pose they do not touch it."""
        o = np.zeros_like(y)
        for S, sg in (("Left", 1), ("Right", -1)):
            f = np.array(s.st.S[S + dict(elbow="LowerArm")[joint]]["frame"]); e = s.st.J[S + dict(elbow="LowerArm")[joint]]; B = np.stack([-sg * f[:, 0], f[:, 1], -f[:, 2]], 1); m = np.linalg.norm(s.net.X - e, axis=1) < .075; N = s.net.normals(y)[m]
            for bone, at, size in s.BONE[joint]:
                size = np.array(size) + skin_; R, t = M[S + bone]; c = R @ (e + B @ np.array(at)) + t; G = R @ B; q = (y[m] - c) @ G; r = np.linalg.norm(q / size, axis=1); n = un(q / size ** 2); d = (1 - r) * (np.linalg.norm(q, axis=1) / np.maximum(r, 1e-6)); d = np.where(d > soft, d, np.where(d > -soft, (d + soft) ** 2 / (4 * soft), 0)); d = d * (r > .05) * step(-.2, .3, (N * (n @ G.T)).sum(1)); o[m] += (n * d[:, None]) @ G.T
        return o


class Sheet:
    """Projective dynamics: cloth keeps the lengths of its threads and, weakly, its bends."""
    def __init__(s, X, F, pull=500.0, bend=2e-3, mass=.35, give=(.82, 1.10), h=1 / 25, ties=None, tie=2500.0):
        s.net = Net(X, F); s.X, s.F, s.give = X, F, give; n, m = len(X), len(F); e1, e2 = X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]; nn = np.cross(e1, e2); a2 = np.linalg.norm(nn, axis=1); l = np.linalg.norm(e1, axis=1); ok = (a2 > 1e-9) & (a2 / np.maximum(l, 1e-9) > 4e-4); u = un(e1); v = un(np.cross(nn, u)); a, b, d = l, (e2 * u).sum(1), (e2 * v).sum(1); a, d = np.where(ok, a, 1), np.where(ok, d, 1)
        i00, i01, i11 = 1 / a, -b / (a * d), 1 / d; area = np.where(ok, a2 / 2, 0); r = np.arange(m); z = np.zeros(m); G = []
        for c0, c1 in ((i00, z), (i01, i11)): G.append(csr_matrix((np.concatenate([-c0 - c1, c0, c1]), (np.tile(r, 3), F.T.ravel())), (m, n)))
        s.G = vstack(G).tocsr(); s.a = np.tile(area * pull, 2); s.m = m; D = diags(s.a); s.K = s.G.T @ D @ s.G; s.area = np.bincount(F.ravel(), np.repeat(area / 3, 3), n) + 1e-9
        Lp = vstack(G).T @ diags(np.tile(area, 2)) @ vstack(G); s.L = Lp.tocsr(); s.Mi = diags(bend / s.area); s.l0 = s.L @ X; s.B = s.L.T @ s.Mi @ s.L; s.mass = mass * s.area / h ** 2; s.h = h; s.GT = (s.G.T @ D).tocsr(); s.LT = (s.L.T @ s.Mi).tocsr(); s.E = None
        if ties is not None and len(ties): r = np.arange(len(ties)); s.E = csr_matrix((np.repeat([1.0, -1.0], len(r)), (np.tile(r, 2), np.asarray(ties).T.ravel())), (len(r), n)); s.K = s.K + tie * s.E.T @ s.E; s.r0 = np.linalg.norm(s.E @ X, axis=1); s.ET = (tie * s.E.T).tocsr()

    def tied(s, x):
        """What is laced together goes no further apart."""
        e = s.E @ x; l = np.linalg.norm(e, axis=1); return s.ET @ (e * (np.clip(l, .5 * s.r0, 1.02 * s.r0) / np.maximum(l, 1e-6))[:, None])

    def ready(s, pin, touch):
        """pin: how firmly a point follows the bones, touch: how firmly it is pushed out of the body (per square metre)."""
        s.pin, s.hard = pin * s.area, touch * s.area; s.H = (s.K + s.B + diags(s.pin + s.mass)).tocsc()

    def threads(s, x):
        f = (s.G @ x).reshape(2, s.m, 3); a, b, c = (f[0] * f[0]).sum(1), (f[0] * f[1]).sum(1), (f[1] * f[1]).sum(1); h = np.sqrt(((a - c) / 2) ** 2 + b * b); l1, l2 = (a + c) / 2 + h, np.maximum((a + c) / 2 - h, 1e-12); s1, s2 = np.sqrt(np.maximum(l1, 1e-12)), np.sqrt(l2); r1, r2 = np.clip(s1, *s.give) / s1, np.clip(s2, *s.give) / s2; t = np.arctan2(2 * b, a - c) / 2; C, S = np.cos(t), np.sin(t)
        k00, k01, k11 = r1 * C * C + r2 * S * S, (r1 - r2) * C * S, r1 * S * S + r2 * C * C; s.s = (s1, s2); return np.concatenate([k00[:, None] * f[0] + k01[:, None] * f[1], k01[:, None] * f[0] + k11[:, None] * f[1]])

    def go(s, x, y, goal, sk, n, every=6):
        """n rounds towards rest. y: where the points would fly by themselves, sk: the skin that pushes them out where they touch it."""
        g = np.array([0, 0, -9.81]) * s.h ** 2
        for k in range(n):
            d, N = sk.dist(x); go = np.maximum(sk.keep - d, 0)
            if k % every == 0: on = (d < sk.keep + 5e-4) & (d > -.08); w = np.where(on, s.hard, 0); s.lu = splu((s.H + diags(w)).tocsc(), permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True))
            if k % 3 == 0: R = s.net.turns(x)
            x = s.lu.solve(s.GT @ s.threads(x) + s.LT @ np.einsum("nij,nj->ni", R, s.l0) + s.pin[:, None] * goal + w[:, None] * (x + N * np.where(on, go, 0)[:, None]) + s.mass[:, None] * (y + g) + (0 if s.E is None else s.tied(x)))
        return x


class Skin:
    """Pushes points out of the body: each keeps the distance it has in the bind pose, but no more than `most`."""
    def __init__(s, body, X, most, low=1.20):
        s.body = body; s.on = np.nonzero(body.net.X[:, 2] > low - .06)[0]; s.keep = np.inf; d = s.dist(X, body.net.X)[0]; s.keep = np.clip(d, .0005, most)

    def set(s, x): s.x = x[s.on]; s.N = s.body.net.normals(x)[s.on]; s.t = cKDTree(s.x)
    def dist(s, X, x=None):
        if x is not None: s.set(x)
        d, i = s.t.query(X, k=4, workers=2); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); n = un((s.N[i] * w[..., None]).sum(1)); q = (s.x[i] * w[..., None]).sum(1); return ((X - q) * n).sum(1), n


class Rider:
    """What is sewn on or lies beside: moves as the nearest place of the cloth does. tag: name of the pattern piece of every point; a piece of the net itself listens only to itself, another one to trunk or sleeve, whichever it lies on: under the arm the two touch."""
    def __init__(s, net, P, tag=None):
        s.net, s.t, s.b, s.d = net, np.zeros(len(P), int), np.zeros((len(P), 3)), np.full(len(P), 1e9); s.near(P, np.arange(len(P)), np.arange(len(net.F)))
        if tag is not None and hasattr(net, "tag"):
            part = lambda a: np.array(["Left" if "LeftSleeve" in k else "Right" if "RightSleeve" in k else "trunk" for k in a]); nt = part(net.tag); of = nt[s.t]
            for q in np.unique(tag):
                i = np.nonzero(tag == q)[0]; own = q.split("|")[1].split(":")[0]; side = "Right" if "lapelRight" in own else "Left" if "lapelLeft" in own else ""; own = next((k for k in np.unique(net.tag) if side and k.endswith(side + "Front")), own)  # a lapel belongs to its own front, also where the other one lies over it
                if (net.tag == own).any(): f = net.tag == own
                else:
                    k, n = np.unique(of[i], return_counts=True)
                    if len(k) == 1 or n.max() < .8 * len(i): continue
                    f = nt == k[n.argmax()]
                s.d[i] = 1e9; s.near(P, i, np.nonzero(f)[0])
        s.f = net.F[s.t]; s.o = P - np.einsum("nk,nkj->nj", s.b, net.X[s.f]); n = un(np.einsum("nk,nkj->nj", s.b, net.N0[s.f])); h = (s.o * n).sum(1); s.h = h * step(.030, .012, np.abs(h)); s.o = s.o - n * s.h[:, None]  # what lies close by keeps its height over the cloth, also in a sharp fold

    def near(s, P, i, own):
        F, X = s.net.F[own], s.net.X; c = X[F].mean(1); near = cKDTree(c).query(P[i], k=min(12, len(c)), workers=2)[1].reshape(len(i), -1)
        for j in range(near.shape[1]): f = F[near[:, j]]; bc, q = weights.closest(P[i], *(X[f[:, z]] for z in range(3))); e = np.linalg.norm(q - P[i], axis=1); m = e < s.d[i]; s.d[i[m]] = e[m]; s.t[i[m]] = own[near[m, j]]; s.b[i[m]] = bc[m]

    def __call__(s, x, R): q = rotations(np.einsum("nk,nkij->nij", s.b, R[s.f])); return np.einsum("nk,nkj->nj", s.b, x[s.f]) + np.einsum("nij,nj->ni", q, s.o) + un(np.einsum("nk,nkj->nj", s.b, s.net.normals(x)[s.f])) * s.h[:, None], q


# ---------------------------------------------------------------------------------------------- what is calculated
# What is calculated: the piece (zone and part), joint, bend of its threads, weight, how near it may come to the skin (what lies between counts), from which height on it is free;
# rides: zones that go with it; under: zones with the shirt below it, they move like the plain shirt (it is the same one) and must stay below; grip: panels whose end holds on to the arm
SHIRT, JACKET, COAT, TWILL = dict(bend=1.5e-3, mass=.18, near=.004), dict(bend=6e-3, mass=.45, near=.009), dict(bend=9e-3, mass=.60, near=.012), dict(bend=3e-3, mass=.30, near=.004)
JOBS = dict(
    shirt_arm=dict(zone="Plain_Shirt", part="pshirt", joint="arm", free=(1.20, 1.28), rides=("Plain_Shirt", "Bound_Belt_P", "Tweed_Satchel_P"), grip="RightSleeve", **SHIRT),
    jacket_arm=dict(zone="Tweed_Jacket", part="jacket", joint="arm", free=(1.02, 1.16), rides=("Tweed_Jacket", "Tweed_Satchel", "Bound_Belt_T"), under=("Tweed_Under",), grip="RightSleeve", **JACKET),
    coat_arm=dict(zone="Bound_Coat", part="coat", joint="arm", free=(1.235, 1.31), rides=("Bound_Coat", "Bound_Belt", "Tweed_Satchel_C"), under=("Bound_Under",), grip="RightSleeve", **COAT),
    skin_arm=dict(joint="arm", rides=("Body_Head", "Body_ArmR")),
    shirt_elbow=dict(zone="Plain_Shirt", part="pshirt", joint="elbow", rides=("Plain_Shirt",), **SHIRT),
    jacket_elbow=dict(zone="Tweed_Jacket", part="jacket", joint="elbow", rides=("Tweed_Jacket",), **JACKET),
    coat_elbow=dict(zone="Bound_Coat", part="coat", joint="elbow", rides=("Bound_Coat",), **COAT),
    skin_elbow=dict(joint="elbow", rides=("Body_ArmR",)), skin_wrist=dict(joint="wrist", rides=("Body_ArmR", "Body_HandL", "Bound_Glove")),
    trousers_hip=dict(zone="Plain_Trousers", part="ptrousers", joint="hip", free=(1.105, 1.03), rides=("Plain_Trousers", "Plain_Hips", "Plain_Waist"), tucked=("Plain_Shirt",), **TWILL),
    trousers_knee=dict(zone="Plain_Trousers", part="ptrousers", joint="knee", rides=("Plain_Trousers",), **TWILL),
    boots_knee=dict(zone="Bound_Boots", part="trousers", joint="knee", rides=("Bound_Boots",), **TWILL))
STRAPS = ("satband", "cross", "brace0", "brace1")
SIDE = .06  # so far beyond her middle a shape of one side fades out


def load(z): return dict(np.load(os.path.join(ZON, z + "_LOD0.npz"), allow_pickle=True))
def points(D): o = np.zeros(len(D["V"]), int); o[D["F"].ravel()] = np.repeat(D["part"], 3); return o


def base(r, z, part, low):
    """A piece of cloth as one connected net, also where the game mesh leaves it out because something lies over it; its weights; the pattern piece of every face."""
    D = load(z); r.zone(z, D); S = weights.sheet(str(D["mats"][0]).split("_")[0]); names = [str(k) for k in S["names"]]; inn = np.array([str(k).endswith(":in") for k in S["isl"]])[S["LI"]]; F = S["LF"]; f = (S["LP"][F[:, 0]] == names.index(part)) & ~inn[F[:, 0]] & (S["LV"][F][:, :, 2] > low).all(1); F = F[f]
    _u, first, inv = np.unique(S["LW"][F.ravel()], return_index=True, return_inverse=True); X = S["LV"][F.ravel()[first]].astype(float); G = inv.reshape(-1, 3); g = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2]); tag = np.array([str(k).split(":")[0] for k in S["isl"]])[S["LI"]][F[:, 0]]; return X, G[g], r.half(r.twist(X, r.cloth[z, part].give(X))), tag[g]


def along(J, X, a, b, c):
    """0 at the first joint of a limb, 1 at its elbow or knee, 2 at wrist or ankle."""
    e, g = J[b] - J[a], J[c] - J[b]; return np.minimum((X - J[a]) @ e / (e @ e), 1) + np.clip((X - J[b]) @ g / (g @ g), 0, 2)


def loose(J, spec, X, F, W, names, tag):
    """How free the cloth is of the bones, and how firmly it still holds on to them where it is free."""
    joint = spec["joint"]; hold = np.full(len(X), 1e4); own = lambda S, *p: W[:, [k for k, n in enumerate(names) if n.startswith(tuple(S + q for q in p))]].sum(1)
    if joint == "arm":
        t = step(*spec["free"], X[:, 2])
        for S in ("Left", "Right"):
            u = along(J, X, S + "UpperArm", S + "LowerArm", S + "Hand"); arm = step(.4, .8, own(S, "UpperArm", "LowerArm", "Hand")); t = t * (1 - arm) + arm * step(1.95, 1.60, u)
            if spec.get("grip", "-").startswith(S): i = np.unique(F[np.char.endswith(tag, spec["grip"])]); hold[i] += 9e4 * step(-.07, -.01, u[i] * .28 - np.percentile(u[i], 98) * .28)
        return np.minimum(t, 1 - .8 * step(.115, .075, np.hypot(X[:, 0], X[:, 1] - .02)) * step(1.47, 1.50, X[:, 2])), hold
    t = np.zeros(len(X))
    for S in ("Left", "Right"):
        if joint == "elbow": u = along(J, X, S + "UpperArm", S + "LowerArm", S + "Hand"); t = np.maximum(t, step(.3, .7, own(S, "UpperArm", "LowerArm")) * step(.40, .68, u) * step(1.62, 1.35, u))
        else:
            sg = 1 if S == "Left" else -1; u = along(J, X, S + "UpperLeg", S + "LowerLeg", S + "Foot"); side = X[:, 0] * sg > 0; t = np.where(side, step(.66, .42, u) * step(*spec["free"], X[:, 2]) if joint == "hip" else step(.48, .72, u) * step(1.62, 1.34, u), t)
    return t, hold


def laces(X, F, tag):
    """What holds two edges together: the fronts of coat and jacket where they are buttoned over each other, the cut back of the coat where five bands hold it."""
    if not (np.char.startswith(tag, "coat") | np.char.startswith(tag, "jacket")).any(): return None
    of = lambda n: np.unique(F[np.char.endswith(tag, n)]); a, b = of("LeftFront"), of("RightFront"); a, b = (k[(X[k, 2] > 1.195) & (X[k, 2] < 1.275)] for k in (a, b)); d, m = cKDTree(X[b]).query(X[a]); o = [np.stack([a, b[m]], 1)[d < .016]]
    if not np.char.startswith(tag, "coat").any(): return o[0]
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, k = np.unique(e, axis=0, return_counts=True); rim = np.zeros(len(X), bool); rim[e[k == 1].ravel()] = True; side = np.zeros(len(X), int)
    for n, q in (("LeftBack", 1), ("RightBack", 2)): side[F[np.char.endswith(tag, n)].ravel()] |= q
    a, b = (np.nonzero(rim & (side == q) & (np.abs(X[:, 0]) < .07) & (X[:, 2] > 1.2))[0] for q in (1, 2))
    for i, j in ((a, b), (b, a)): d, m = cKDTree(X[j] * [.6, 1, 1]).query(X[i] * [.6, 1, 1]); o.append(np.stack([i, j[m]], 1)[d < .040])
    return np.unique(np.sort(np.concatenate(o), 1), axis=0)


def lift(P, body, net, names, spec, key, steps=22, inner=12, settle=70):
    """The cloth on its way into a key pose; what it looks like at the end."""
    X, F, W, tag = net; joint = spec["joint"]; t, hold = loose(P.st.J, spec, X, F, W, names, tag); c = Sheet(X, F, bend=spec["bend"], mass=spec["mass"], ties=laces(X, F, tag) if joint == "arm" else None); c.net.tag = tag; c.ready(3e6 * (1 - t) ** 2 + hold, np.full(len(X), 3e6)); sk = Skin(body, X, spec["near"], X[:, 2].min()); x = X.copy(); p0 = X; v = np.zeros_like(X)
    for q in range(1, steps + 1):
        M = P(joint, key, q / steps); p, _A = skin(X, W, names, M); sk.set(body(joint, M)[0]); old = x; x = c.go(x + (p - p0), x + (p - p0) + .5 * v, p, sk, inner); v = x - old - (p - p0); p0 = p
    for q in range(settle // 10): old = x; x = c.go(x, x + .6 * v, p, sk, 10); v = x - old
    c.threads(x); s1, s2 = c.s; f = (t[F] > .5).all(1); say = "threads %.2f..%.2f, in the skin %.1f mm, moved %.0f mm, last round %.2f mm" % (np.percentile(s2[f], 5), np.percentile(s1[f], 95), 1e3 * max(-sk.dist(x)[0][t > .5].min(), 0), 1e3 * np.linalg.norm(x - p, axis=1).max(), 1e3 * np.abs(v).max()); return c.net, x, p, M, say


def rim(net):
    """Points on the free edges of a cloth."""
    e, k = np.unique(np.sort(np.concatenate([net.F[:, [0, 1]], net.F[:, [1, 2]], net.F[:, [2, 0]]]), 1), axis=0, return_counts=True); return np.unique(e[k == 1])


def store(D, net, x, p, M, near=(.03, .07), cover=None, also=None, J=None):
    """Shape of a zone that rides on a net which should be at x and not at p: places and normals in the bind pose. cover: a net and its place, the zone stays below it.
    also: the calculated shirt; round the shoulders the zone lies on it, whatever its own bones say. Further away it lies still under what is buttoned over it."""
    V, N, names = D["V"].astype(float), D["N"].astype(float), [str(b) for b in D["bones"]]; tag = np.array(["%s|%s" % (str(D["parts"][a]), str(D["isls"][b])) for a, b in zip(points(D), D["isl"])]); r = Rider(net, V, tag); a, q = r(x, net.turns(x)); b, _ = r(p, net.turns(p)); l, A = skin(V, D["W"], names, M); own = 1 - D["W"][:, [k for k, n in enumerate(names) if n.startswith(("Yoke", "Cover", "Head", "Neck"))]].sum(1); d = (a - b) * (step(near[1], near[0], r.d) * own)[:, None]; weld = np.unique(D["weld"], return_inverse=True)[1].ravel(); one = np.unique(weld, return_index=True)[1]; mean = lambda e: (lambda c: c / np.bincount(weld)[:, None])(np.stack([np.bincount(weld, e[:, k]) for k in range(3)], 1))
    if also is not None:
        n2, x2, _p = also; e = Rider(n2, V, tag)(x2, n2.turns(x2))[0] - l; w = step(.25, .16, np.minimum(*[np.linalg.norm(V - J[S + "UpperArm"], axis=1) for S in ("Left", "Right")])) * own; mine = Net(V[one], weld[D["F"]]); d = d * (1 - w)[:, None] + mine.smooth(mean(e), 12)[weld] * w[:, None]
    if cover is not None:
        n, y = cover; h0, _n, side0 = height(n, n.X, V); on = np.nonzero((h0 < .002) & (h0 > -.06) & (side0 < .010))[0]
        whole = Net(V[one], weld[D["F"]]); far = step(.004, .020, cKDTree(n.X[rim(n)]).query(V[on])[0])  # beside a cut edge nothing covers any more
        for k in range(8):  # the cloth below gives way as a sheet, not point by point
            h, m, side = height(n, y, l[on] + d[on], V[on]); g = np.zeros_like(d); g[on] = -m * (far * np.where((side < .012) & (np.abs(h) < .08), np.maximum(h + .0030, 0), 0))[:, None]; d = d + (whole.smooth(mean(g), 3 if k < 6 else 1)[weld] * (1.25 if k < 6 else 1))
    band = np.array([str(k).split(":")[0] in STRAPS for k in D["isls"]])[D["isl"]]
    if band.any() and cover is None:  # a strap is held at the belt: it stays where it runs over the trunk, the cloth slides along under it and only lifts it
        g = D["F"][band[D["F"]].all(1)]; u, inv = np.unique(weld[g], return_inverse=True); y0 = V[one][u]; m_ = Net(y0, inv.reshape(-1, 3)); h0 = height(net, net.X, y0)[0]; e = np.zeros_like(y0); t = cKDTree(y0); h0 = h0 + m_.smooth(np.maximum(.0010 - np.array([h0[i].min() for i in t.query_ball_point(y0, .0045)]), 0) * step(-.01, .03, y0[:, 1]), 6)  # what the collar hides in the bind pose may lie in the cloth there; it comes out when the collar goes up
        slid = cKDTree(net.X); h0 = h0 + .007 * step(.008, .030, np.linalg.norm((x - net.X)[slid.query(y0)[1]], axis=1))  # half-way to a key pose the sliding cloth would come through
        for k in range(18): h, n, side = height(net, x, y0 + e); go = h0 - h; go = np.where(go > 0, np.minimum(go, .02), .5 * np.minimum(go + .010, 0)); e = m_.smooth(e + n * (go * step(.030, .012, side))[:, None], 12 if k < 10 else 2 if k < 14 else 1 if k < 17 else 0)
        z = np.zeros((len(one), 3)); z[u] = y0 + e - mean(l)[u]; d[band] = z[weld[band]]; z = np.zeros((len(one), 3, 3)); z[u] = m_.turns(y0 + e); q[band] = z[weld[band]]
    inn = np.array([str(k).endswith(":in") and "lapel" not in str(k) and not str(k).startswith("nib") for k in D["isls"]])[D["isl"]]; g = D["F"][inn[D["F"]].all(1)]
    if len(g) and cover is None:  # the inner side of a cloth: where a fold is so sharp that it turns over, it goes deeper
        n = un(np.einsum("nk,nkj->nj", r.b, net.normals(x)[r.f])); u = np.unique(g)
        edge = cKDTree(net.X[rim(net)]).query(V)[0]; nm = np.array([str(z) for z in D["isls"]])[D["isl"]]
        for k in {k[:-3] for k in np.unique(nm[u])}:  # beside a cut edge it goes with the outer side: there both hang together
            a, b = np.nonzero(nm == k)[0], np.nonzero((nm == k + ":in") & (edge < .035))[0]
            if len(a) and len(b): c, i = cKDTree(V[a]).query(V[b], k=4); c = 1 / (c + 1e-4) ** 2; c = c / c.sum(1, keepdims=True); t = step(.035, .018, edge[b])[:, None]; d[b] = d[b] * (1 - t) + t * np.einsum("nk,nkj->nj", c, d[a[i]])
        for _ in range(5): y = l + d; c = np.cross(y[g[:, 1]] - y[g[:, 0]], y[g[:, 2]] - y[g[:, 0]]); bad = np.unique(g[(un(c) * un(n[g].sum(1))).sum(1) > -.25]); d[bad] -= n[bad] * .004 * step(.02, .035, edge[bad])[:, None]
    for k in {str(k) for k in D["isls"] if "lapel" in str(k) and not str(k).endswith(":in")}:  # the under side of a lapel goes with its upper side
        nm = np.array([str(z) for z in D["isls"]])[D["isl"]]; a, b = np.nonzero(nm == k)[0], np.nonzero(nm == k + ":in")[0]
        if len(b): c, i = cKDTree(V[a]).query(V[b], k=4); c = 1 / (c + 1e-4) ** 2; c = c / c.sum(1, keepdims=True); d[b] = np.einsum("nk,nkj->nj", c, d[a[i]]); q[b] = q[a[i[:, 0]]]
    d = mean(d)[weld]  # a seam stays closed
    if also is not None: q = mine.turns((l + d)[one])[weld]
    I = np.linalg.inv(A); m = np.einsum("nij,nj->ni", I, np.einsum("nij,nj->ni", q, N)); m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6); w = step(.0002, .003, np.linalg.norm(d, axis=1))[:, None]; return np.einsum("nij,nj->ni", I, d), un(N + (m - N) * w) - N


def face():
    """Two shapes drawn by hand on the head. O, the open mouth: the upper lip draws up and shows the teeth, the corners go down and in, the cheek gets long and hollow, the lower lip lies on its teeth. U, the head laid back: larynx, the two cords from behind the ear to the breastbone, the hollows beside them and the edge of the jaw."""
    D = load("Body_Head"); V = D["V"].astype(float); weld = np.unique(D["weld"], return_inverse=True)[1].ravel(); one = np.unique(weld, return_index=True)[1]; P = V[one]; net = Net(P, weld[D["F"]]); N = net.normals(P); x, y, z = P.T; sg = np.sign(x); names = [str(b) for b in D["bones"]]; j, h = (D["W"][one][:, names.index(k)] for k in ("Jaw", "Head")); j = j / np.maximum(j + h, 1e-6)
    blob = lambda c, r: np.exp(-(((P - np.array(c)) / np.array(r)) ** 2).sum(1)); both = lambda c, r: blob(c, r) + blob((-c[0], *c[1:]), r); away = lambda d, a, n: d + N * (a * n)[:, None]; out = {}
    lip = step(-.112, -.128, y) * step(.026, .012, np.abs(x)); up, lo = lip * step(.40, .12, j) * step(1.704, 1.684, z), lip * step(.50, .85, j) * step(1.664, 1.674, z); d = np.zeros_like(P)
    d[:, 2] += .0030 * up; d[:, 1] += .0006 * up; d[:, 1] += .0012 * lo; d[:, 2] -= .0012 * lo
    rim = np.nonzero((j > .5) & (np.abs(z - 1.6785) < .0032) & (np.abs(x) < .0215) & (y < -.130))[0]; near = lambda i: rim[np.abs(x[rim] - x[i]) < .0022]
    for i in np.nonzero((j > .46) & (z > 1.6745) & (z < 1.6840) & (np.abs(x) < .0205) & (y < -.128))[0]:  # closed, the lower lip has a groove in which the upper one lies, and a ridge behind it. Open, it is round
        r = near(i)
        if len(r): c = r[y[r].argmin()]; c = r[(y[r] < y[c] + .0025)]; yc, zc = y[c].min() + .0008, z[c].max(); b = y[i] - yc; t = zc - .10 * b - 45 * b * b; d[i, 2] += (t - z[i]) * step(.0002, .0014, b) * step(-.0040, -.0028, z[i] - t) if b > 0 else 0
    for c in ((.0207, -.1376, 1.6791), (-.0192, -.1399, 1.6768)): d += np.array([-np.sign(c[0]) * .0032, .0014, -.0034]) * blob(c, (.011, .014, .011))[:, None]
    d = away(d, -.0042, both((.047, -.098, 1.684), (.013, .024, .022))); d = away(d, .0012, both((.034, -.128, 1.697), (.006, .012, .010)))
    st = posed.Stage(); R = posed.turn(np.array([1.0, 0, 0]), np.radians(16))[0]; M = {b: (np.eye(3), np.zeros(3)) for b in st.S}; M["Jaw"] = (R, st.J["Jaw"] - R @ st.J["Jaw"]); l, A = skin(P, D["W"][one], names, M); u = l + np.einsum("nij,nj->ni", A, d)  # what crumples inside the corners when they open is drawn smooth there
    lipline = np.nonzero((np.abs(z - 1.6785) < .004) & (y < -.125) & (np.abs(x) < .026))[0]; front = np.array([y[lipline][np.abs(x[lipline] - k) < .002].min() if (np.abs(x[lipline] - k) < .002).any() else 9 for k in x]); soft = np.maximum(*[np.exp(-(np.linalg.norm((P - np.array(c)) / np.array([1, 1.4, 1]), axis=1) / .0085) ** 4) for c in ((.0180, -.1376, 1.6785), (-.0165, -.1399, 1.6775))]) * step(.0006, .0022, y - front)
    for _ in range(40): u = u + (net.smooth(u, 1) - u) * soft[:, None]
    out["O"] = np.einsum("nij,nj->ni", np.linalg.inv(A), u - l)
    d = np.zeros_like(P); front = step(-.030, -.045, y); d[:, 1] -= .0042 * blob((0, -.074, 1.600), (.0105, .03, .0115)) * front; d = away(d, -.0022, blob((0, -.085, 1.622), (.014, .03, .0075)) * front)
    a, b = np.array([.066, -.022, 1.694]), np.array([.016, -.074, 1.532]); q = P * [1, 1, 1]; q[:, 0] = np.abs(x); t = np.clip(((q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); far = np.linalg.norm(q - a - t[:, None] * (b - a), axis=1); far = np.sqrt(np.maximum(far ** 2 - ((q - a - t[:, None] * (b - a)) * N).sum(1) ** 2, 0)); on = step(1.0, .9, t) * step(.12, .35, t); d = away(d, .0036, np.exp(-(far / .0055) ** 2) * on)
    d = away(d, -.0024, both((.030, -.062, 1.575), (.0085, .03, .022)) * step(.004, .010, far)); d = away(d, -.0030, both((.040, -.075, 1.634), (.016, .034, .007)) + blob((0, -.105, 1.628), (.024, .02, .006))); out["U"] = d
    D = {a: b for a, b in D.items() if not (a.startswith(("shape_", "nshape_")) and a.endswith("_M"))}
    for k, d in out.items(): d = net.smooth(d, 2); n = net.normals(P + d) - N; m = np.linalg.norm(d, axis=1) > 5e-5; D["shape_%s_M" % k] = np.where(m[:, None], d, 0)[weld].astype(np.float32); D["nshape_%s_M" % k] = (un(D["N"] + np.where(m[:, None], n, 0)[weld]) - D["N"]).astype(np.float32); print("face %s: %d points, furthest %.1f mm" % (k, m.sum(), 1e3 * np.linalg.norm(d, axis=1).max()))
    np.savez(os.path.join(ZON, "Body_Head_LOD0.npz"), **D)


def height(net, x, P, V=None, reach=.075):
    """How far points stand out of a net that is at x, which way is out, and how far beside it they are. V: where the points lie in the bind pose; then only what lies near them there as well counts, not the other side of a fold or the sleeve beside the ribs."""
    c = x[net.F].mean(1); near = cKDTree(c).query(P, k=10 if V is None else 40, workers=2)[1]; best = np.full(len(P), 1e9); B, T = np.zeros((len(P), 3)), near[:, 0].copy(); c0 = net.X[net.F].mean(1)
    for j in range(near.shape[1]): f = net.F[near[:, j]]; b, q = weights.closest(P, *(x[f[:, z]] for z in range(3))); e = ((q - P) ** 2).sum(1) + (0 if V is None else 1.0 * (np.linalg.norm(c0[near[:, j]] - V, axis=1) > reach)); m = e < best; best[m] = e[m]; B[m] = b[m]; T[m] = near[m, j]
    f = net.F[T]; n = un(np.einsum("nk,nkj->nj", B, net.normals(x)[f])); v = P - np.einsum("nk,nkj->nj", B, x[f]); h = (v * n).sum(1); return h, n, np.linalg.norm(v - n * h[:, None], axis=1)


def work(job):
    z, k = job; t = time.time(); spec = JOBS[z]; joint = spec["joint"]; key = posed.JOINTS[joint][2][k]; o = {}
    if z in NETS:
        net, x, p, M, say = lift(POSER, BODY, NETS[z], RIG.names, spec, key); o = {q: store(load(q), net, x, p, M) for q in spec["rides"]}; s_ = JOBS["shirt_arm"]; o.update({q: store(load(q), net, x, p, M, cover=(net, x)) for q in spec.get("tucked", ())})
        if spec.get("under"): b, l, _A = BODY(joint, M); also = lift(POSER, BODY, NETS["shirt_arm"], RIG.names, s_, key)[:3]; o.update({q: store(load(q), BODY.net, b, l, M, cover=(net, x), also=also, J=POSER.J) for q in spec["under"]})
    else: M = POSER(joint, key); x, p, _A = BODY(joint, M); net, say = BODY.net, "skin"; o = {q: store(load(q), net, x, p, M) for q in spec["rides"]}
    if SHOW: b = BODY(joint, M)[0]; np.savez(os.path.join(OUT, "shape_%s_%s.npz" % (z, k)), V=x, F=net.F, bV=b, bF=BODY.net.F)
    return z, k, o, say, time.time() - t


def begin(zs, show):
    global POSER, BODY, RIG, NETS, SHOW
    POSER, BODY, RIG, SHOW = Poser(), Body(), weights.Rig(), show; have = {}; NETS = {}
    for z in list(zs) + ["shirt_arm"] * (any(JOBS[z].get("under") for z in zs) and "shirt_arm" not in zs):
        s = JOBS[z]
        if "zone" not in s: continue
        q = (s["zone"], s["part"])
        if q not in have: have[q] = base(RIG, *q, min([g["free"][0] - .13 for g in JOBS.values() if (g.get("zone"), g.get("part")) == q and g["joint"] == "arm"] + [9]) if s["joint"] in ("arm", "elbow") else 0)
        NETS[z] = have[q]


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); a = [q for q in sys.argv[1:] if q != "show"]; zs = [z for z in JOBS if not a or z in a or z.split("_")[1] in a]; got = {}
    if a == ["face"]: face(); sys.exit()
    with ProcessPoolExecutor(8, initializer=begin, initargs=(zs, "show" in sys.argv)) as ex:
        for z, k, o, say, s in ex.map(work, [(z, k) for z in zs for k in posed.JOINTS[JOBS[z]["joint"]][2]]):
            print("%-13s %s  %s  %.0f s" % (z, k, say, s), flush=True)
            for q, v in o.items(): got.setdefault(q, {})[k] = v
    for q, v in got.items():
        D = {a: b for a, b in load(q).items() if not (a.startswith(("shape_", "nshape_")) and a.split("_")[1] in v)}; L = step(-SIDE, SIDE, D["V"][:, 0])[:, None]; n = []
        for k, (d, m) in v.items():
            for S, w in (("L", L), ("R", 1 - L)):
                e, f = d * w, m * w; on = np.linalg.norm(e, axis=1) > 2e-4; n.append(int(on.sum()))
                if n[-1] > 3: D["shape_%s_%s" % (k, S)] = np.where(on[:, None], e, 0).astype(np.float32); D["nshape_%s_%s" % (k, S)] = np.where(on[:, None], f, 0).astype(np.float32)
        np.savez(os.path.join(ZON, q + "_LOD0.npz"), **D); print("%-16s %6d points, moved by each shape: %s; furthest %.0f mm" % (q, len(D["V"]), " ".join(str(k) for k in n), 1e3 * max(np.linalg.norm(d, axis=1).max() for d, _m in v.values())))
    if not a or "face" in a: face()
    print("shapes done %.0f s" % (time.time() - t0))
