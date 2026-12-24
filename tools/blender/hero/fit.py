"""python fit.py   -> hero/work/zones/<Zone>_<P|T|C>_LOD0.npz: what is worn over other clothes, fitted to each of them (P plain shirt, T tweed jacket, C greatcoat).

Belt and book were made over the coat, the satchel over the jacket. Over another surface every point moves along the body's own normal by as much as the cloth under it is
thicker or thinner. Straps bend with it, buckles, rings and the book move as the stiff things they are. Bound_Hipstrap: the narrow strap the book hangs on when no belt is worn.
Run after weights.py: weights and layout are those of the original.
"""
import os, sys, fnmatch, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import zones
Z, RIG = zones.OUT, os.path.join(zones.WORK, "rig"); un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); hit = lambda n, p: any(fnmatch.fnmatchcase(n, q) for q in p)
OVER = dict(C=(("Bound_Coat", ("coat", "lapel*", "gusset")),), T=(("Tweed_Jacket", ("jacket", "jlapel*", "jcollar", "jpocket*", "jflap*", "jtuck")), ("Plain_Hips", ("ptrousers",)), ("Plain_Trousers", ("ptrousers",))), P=(("Plain_Shirt", ("pshirt",)), ("Plain_Waist", ("*",)), ("Plain_Hips", ("ptrousers",)), ("Plain_Trousers", ("ptrousers",))))
MADE = dict(Bound_Belt="C", Bound_Hipstrap="C", Bound_Folio="C", Tweed_Satchel="T")
STIFF = ("buckle", "prongs", "keeper", "chainring", "deeloop?", "dees", "studs", "crossend?", "satbuckle*", "satrings", "satrivets", "sattab*", "satchel", "satflap", "satstrap*"); ONE = ("satchel", "satflap", "satstrap*", "satbuckle*"); BOOK = ("pages", "leaf", "slips", "wrap", "whipping", "frog", "frogrivets", "frogstrap", "cuffbuttons", "bookchain")
load = lambda z: dict(np.load(os.path.join(Z, z + "_LOD0.npz")))


def spread(V, F, step=.006):
    """Points and normals all over some triangles."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; n = un(np.cross(b - a, c - a)); m = np.maximum(np.ceil(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1)) / step).astype(int), 1); P, N = [], []
    for k in np.unique(m): i = np.nonzero(m == k)[0]; u, v = np.meshgrid((np.arange(k) + .33) / k, (np.arange(k) + .33) / k); q = u + v < 1; u, v = u[q], v[q]; P.append((a[i, None] + (b - a)[i, None] * u[None, :, None] + (c - a)[i, None] * v[None, :, None]).reshape(-1, 3)); N.append(np.repeat(n[i], len(u), 0))
    return np.concatenate(P), np.concatenate(N)


class Trunk:
    """Her body without head, arms and shins, as evenly spread points, and how far each set of clothes stands off it."""
    def __init__(s):
        A = np.load(os.path.join(RIG, "actor.npz")); B = [str(b) for b in A["bones"]]; V, F = A["V"].astype(float), A["F"]; W = A["W"]; part = W.argmax(1); trunk = np.isin(part, [B.index(b) for b in B if b in ("Hips", "Spine", "Chest", "UpperChest", "Neck", "LeftShoulder", "RightShoulder", "LeftUpperLeg", "RightUpperLeg")]); F = F[:, :3] if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); P, N = spread(V, F, .012); s.all = cKDTree(V); s.trunk = trunk
        o = np.nonzero(trunk[s.all.query(P)[1]])[0]; r = np.random.default_rng(4); r.shuffle(o); g = np.unique(np.round(P[o] / .010).astype(int), axis=0, return_index=True)[1]; s.P, N = P[o[g]], N[o[g]]; s.t = cKDTree(s.P); s.nb = s.t.query(s.P, k=16)[1]
        if ((s.P - [0, 0, 1.2]) * [1, 1, 0] * N).sum() < 0: N = -N
        for _ in range(10): N = un(N[s.nb].mean(1))
        s.N = N; s.h, s.q = {}, {}
        for k, L in OVER.items():
            X = []
            for z, pats in L:
                D = load(z); names = [str(p) for p in D["parts"]]; inn = np.array([str(q).endswith(":in") for q in D["isls"]])[D["isl"]]; f = np.array([hit(n, pats) for n in names])[D["part"]] & ~inn[D["F"]].any(1); X.append(spread(D["V"].astype(float), D["F"][f]))
            X, Y = np.concatenate([x[0] for x in X]), np.concatenate([x[1] for x in X]); i = s.t.query(X)[1]; h = ((X - s.P[i]) * s.N[i]).sum(1); side = np.linalg.norm(X - s.P[i] - s.N[i] * h[:, None], axis=1); ok = s.trunk[s.all.query(X)[1]] & (h > -.01) & (h < .16) & (side < .03); H = np.full(len(s.P), -1.0); np.maximum.at(H, i[ok], h[ok]); H = H[s.nb[:, :9]].max(1); lack = H < 0
            for _ in range(60):
                if not lack.any(): break
                w = (~lack)[s.nb]; c = w.sum(1); m = lack & (c > 0); H[m] = (H[s.nb] * w).sum(1)[m] / c[m]; lack &= ~m
            for _ in range(8): H = .3 * H + .7 * H[s.nb].mean(1)
            s.h[k] = H; keep = s.trunk[s.all.query(X)[1]]; s.q[k] = (cKDTree(X[keep]), X[keep], Y[keep])

    def shift(s, P, a, b):
        """How a point over clothes a has to move to lie over clothes b."""
        d, i = s.t.query(P, k=12); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); return ((s.N[i] * (s.h[b] - s.h[a])[i][..., None]) * w[..., None]).sum(1)

    def out(s, P, b, gap=.0014):
        """How deep points lie in clothes b, and the way out."""
        t, X, Y = s.q[b]; d, i = t.query(P); h = ((P - X[i]) * Y[i]).sum(1); n = s.N[s.t.query(P)[1]]; return np.where(d < .035, np.clip(gap - h, 0, .03), 0), n


def loose(D, own):
    """Number of the loose piece each point of the chosen points belongs to."""
    F, w = D["F"], D["weld"]; f = own[F].all(1); e = np.concatenate([F[f][:, :2], F[f][:, 1:]]); return connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), (w.max() + 1,) * 2), False)[1][w]


def stiff(X, Y):
    """The rigid motion that comes closest to X -> Y."""
    a, b = X.mean(0), Y.mean(0)
    if np.ptp(X, 0).max() < .012: return X + b - a, np.eye(3)
    u, _s, v = np.linalg.svd((X - a).T @ (Y - b)); R = v.T @ np.diag([1, 1, np.sign(np.linalg.det(v.T @ u.T))]) @ u.T; return (X - a) @ R.T + b, R


def fit(T, name, b):
    D = load(name); a = MADE[name]; V, N = D["V"].astype(float), D["N"].astype(float); names = [str(p) for p in D["parts"]]; of = np.zeros(len(V), int); of[D["F"].ravel()] = np.repeat(D["part"], 3); isp = lambda pats: np.array([hit(n, pats) for n in names])[of]; S = T.shift(V, a, b); soft = ~isp(STIFF) & ~isp(BOOK) & ~isp(("swag",))
    if soft.any():
        t = cKDTree(V[soft]); X = V[soft] + S[soft]
        for _ in range(3):
            g, n = T.out(X, b, .0040 if b == "P" else .0014); near = cKDTree(X[::3]); q = np.maximum(g, 0); src = np.nonzero(q > 0)[0]
            if not len(src): break
            d, i = cKDTree(X[src]).query(X, k=min(8, len(src)), distance_upper_bound=.045); d, i = d.reshape(len(X), -1), i.reshape(len(X), -1); w = np.where(np.isfinite(d), 1 - sm((d - .012) / .033), 0); X = X + n * (np.where(np.isfinite(d), q[src][np.minimum(i, len(src) - 1)], 0) * w).max(1)[:, None]
        S[soft] = X - V[soft]
    if name == "Bound_Folio":  # the book hangs as one stiff thing where its strap goes round the belt, the chain spans from the ring to it
        f_ = isp(("frog", "frogrivets")); E = load("Bound_Belt"); g_ = np.array([(u, v, 1 - u - v) for u in np.linspace(0, 1, 9) for v in np.linspace(0, 1, 9) if u + v < 1.001]); fb = E["F"][np.array([str(p) in ("belt", "belttail") for p in E["parts"]])[E["part"]]]; B0, B1 = (np.einsum("gk,fkx->fgx", g_, q["V"].astype(float)[fb]).reshape(-1, 3) for q in (E, load("Bound_Belt_" + b))); near = np.linalg.norm(B0[:, :2] - V[f_][V[f_][:, 2] > V[f_][:, 2].max() - .05][:, :2].mean(0), axis=1) < .05; j = cKDTree(B0[near]).query(V[f_], k=8)[1]; Sb = (B1 - B0)[near][j].mean(1); low = B0[near][:, 2].min() - .003  # round the belt the strap moves exactly as the belt does
        k = isp(BOOK); m = Sb[V[f_][:, 2] > low].mean(0) * [1, 1, .3]; g, n = T.out(V[k] + m, b, .004); m = m + un((n * g[:, None]).sum(0) * [1, 1, 0] + 1e-9) * np.percentile(g, 99.5); S[k] = m; c = isp(("swag",)); z = V[f_][:, 2]; u = sm((z - z.min() - .008) / max(low - z.min() - .008, .01))[:, None]; S[f_] = m * (1 - u) + Sb * u; print("strap: belt from %.3f, strap %.3f to %.3f" % (low, z.min(), z.max()))
        ring = T.shift(np.array([[.067, -.134, 1.126]]), a, b)[0]; l = loose(D, c)
        for q in np.unique(l[c]): i = np.nonzero(c & (l == q))[0]; x = V[i].mean(0); u = sm((1.105 - x[2]) / .24) if x[1] < -.08 else 0; S[i] = ring * (1 - u) + m * u
        V2 = V + S
    else:
        V2 = V + S; k = isp(STIFF); one = isp(ONE); l = loose(D, k); l[one] = -1
        for q in np.unique(l[k]):
            i = np.nonzero(k & (l == q))[0]; V2[i], R = stiff(V[i], V2[i]); N[i] = N[i] @ R.T
            if q == -1: g, n = T.out(V2[i], b, .003); V2[i] += un((n * g[:, None]).sum(0) * [1, 1, 0] + 1e-9) * np.percentile(g, 99)
    D["V"], D["N"] = V2.astype(np.float32), un(N).astype(np.float32); d = np.linalg.norm(V2 - V, axis=1); np.savez(os.path.join(Z, "%s_%s_LOD0.npz" % (name, b)), **D); print("%-14s over %s: moved %.0f mm on average, most %.0f" % (name, b, 1e3 * d.mean(), 1e3 * d.max()))


def hipstrap():
    """A narrow strap from the parts of the belt, for the book when no belt is worn."""
    D = load("Bound_Belt"); names = [str(p) for p in D["parts"]]; f = np.array([hit(n, ("belt", "belttail", "buckle", "prongs", "keeper", "chainring")) for n in names])[D["part"]]; F = D["F"][f]; u, i = np.unique(F, return_inverse=True); own = np.zeros(len(u), int); F = i.reshape(-1, 3); own[F.ravel()] = np.repeat(D["part"][f], 3); belt = np.array([n == "belt" for n in names])[own]
    for k in ("V", "N", "UV0", "UV1", "isl", "W"): D[k] = D[k][u]
    D["weld"] = np.unique(D["weld"][u], return_inverse=True)[1].ravel().astype(np.int32); V = D["V"].astype(float); a = np.arctan2(V[:, 0], -V[:, 1]); g = np.linspace(-np.pi, np.pi, 73); X = spread(V, F[belt[F].all(1)], .004)[0]; b = np.arctan2(X[:, 0], -X[:, 1]); near = [np.abs(np.angle(np.exp(1j * (b - q)))) < .06 for q in g]; ok = np.array([q.any() for q in near]); mid = np.interp(g, g[ok], [X[q, 2].mean() for q in near if q.any()]); ring = np.array([n == "chainring" for n in names])[own]; m = np.interp(a, g, mid); V[:, 2] = np.where(ring, V[:, 2] + .010, m + (V[:, 2] - m) * .52); D.update(V=V.astype(np.float32), F=F.astype(np.int32), mat=D["mat"][f], part=D["part"][f]); np.savez(os.path.join(Z, "Bound_Hipstrap_LOD0.npz"), **D)


if __name__ == "__main__":
    hipstrap(); T = Trunk()
    for n, a in MADE.items():
        for b in OVER:
            if a != b: fit(T, n, b)
