"""python hipfit.py   -> hero/work/zones/Plain_Hips_B_LOD0.npz: the seat of the plain trousers as it is worn over the laced boots without the coat.

The boots bring trousers of their own, tucked in, and those were pressed flat at her left hip by belt and book: the plain seat above them stood out 25 mm there like a cut
edge. This one runs into them: towards its lower edge it takes over their surface, their weights and their (missing) corrective shapes. Run after shapes.py, before lods.py.
"""
import os, numpy as np
from scipy.spatial import cKDTree
import zones
from fit import spread, un, sm
Z = zones.OUT; TOP, FULL, GAP, END = 1.096, .975, .0004, .960  # untouched from TOP on, wholly the other trousers from FULL down, so far outside them; it ends above the crotch, which the other trousers have whole

if __name__ == "__main__":
    load = lambda z: dict(np.load(os.path.join(Z, z + "_LOD0.npz"), allow_pickle=True)); D, B = load("Plain_Hips"), load("Bound_Boots"); old = D["V"].astype(float); more = {q: D.pop(q) for q in list(D) if q == "W" or q.startswith(("shape_", "nshape_"))}; D = zones.cut(D, "ptrousers", END, 1); d, i = cKDTree(old).query(D["V"], k=3); u = 1 / (d + 1e-6); u /= u.sum(1, keepdims=True); D.update({q: (x[i] * u[..., None]).sum(1).astype(np.float32) for q, x in more.items()}); V, F, w = D["V"].astype(float), D["F"], D["weld"]
    S = zones.sheet("Kit"); n = [str(k) for k in S["names"]].index("trousers"); inn = np.array([str(k).endswith(":in") for k in S["isl"]])[S["LI"]]; f = S["LF"]; f = f[(S["LP"][f[:, 0]] == n) & ~inn[f].any(1) & (S["LV"][f][:, :, 2] > .86).all(1)]; X, Y = spread(S["LV"].astype(float), f, .004); t = cKDTree(X)
    ln = S["LN"][f].mean(1); g = S["LV"][f].astype(float); Y = Y * np.sign((np.cross(g[:, 1] - g[:, 0], g[:, 2] - g[:, 0]) * ln).sum(1).mean())
    f = B["F"][B["part"] == [str(p) for p in B["parts"]].index("trousers")]; f = f[(B["V"][f][:, :, 2] > .86).all(1)]; bx, by = spread(B["V"].astype(float), f, .003); by = by * np.sign((np.cross(B["V"][f][:, 1] - B["V"][f][:, 0], B["V"][f][:, 2] - B["V"][f][:, 0]) * B["N"][f].mean(1)).sum(1).mean()); bt = cKDTree(bx)  # as they are worn: drawn in a little to go under the coat
    def off(P, t, X, Y): d, i = t.query(P, k=6); y = un(Y[i].mean(1)); return ((P - X[i].mean(1)) * y).sum(1, keepdims=True), y
    def normals(V):
        a = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); q = np.zeros((w.max() + 1, 3)); [np.add.at(q, w[F[:, i]], a) for i in range(3)]; return un(q)[w]
    N0 = normals(V); N0 = N0 * np.sign((N0 * D["N"]).sum(1).mean()); k = sm((TOP - V[:, 2]) / (TOP - FULL))[:, None]; P = V.copy()
    e = np.unique(np.sort(np.concatenate([w[F[:, [0, 1]]], w[F[:, [1, 2]]], w[F[:, [2, 0]]]]), 1), axis=0); m = w.max() + 1; one = np.zeros(m, int); one[w] = np.arange(len(w)); deg = np.bincount(e.ravel(), minlength=m)[:, None]
    for turn in range(4):  # nearest place on the other trousers, the way there smoothed along the cloth, then again from the new place
        h, y = off(P, t, X, Y); g, z = off(P, bt, bx, by); s = sm((.992 - V[:, 2]) / .022)[:, None]; M = (y * (GAP - h) * (1 - s) + z * (GAP - g) * s)[one]
        for _ in range(3 if turn < 3 else 0): q = np.zeros((m, 3)); np.add.at(q, e[:, 0], M[e[:, 1]]); np.add.at(q, e[:, 1], M[e[:, 0]]); M = .5 * M + .5 * q / deg
        P = P + M[w]
    P = V + (P - V) * k; h, y = off(P, bt, bx, by); P += y * np.maximum(.0003 - h, 0) * (V[:, 2] < .996)[:, None]; N1 = normals(P) * np.sign((normals(V) * D["N"]).sum(1).mean()); D["V"], D["N"] = P.astype(np.float32), un(D["N"] + (N1 - N0)).astype(np.float32)
    # weights: those of the boots' trousers at the lower edge
    bn = [str(b) for b in B["bones"]]; dn = [str(b) for b in D["bones"]]; pt = np.zeros(len(B["V"]), int); pt[B["F"].ravel()] = np.repeat(B["part"], 3); own = pt == [str(p) for p in B["parts"]].index("trousers"); d, i = cKDTree(B["V"][own]).query(P, k=4); u = 1 / (d + .002); u /= u.sum(1, keepdims=True); G = (B["W"][own][i] * u[..., None]).sum(1); names = dn + [b for b in bn if b not in dn]; W0 = np.zeros((len(P), len(names))); W0[:, :len(dn)] = D["W"]; W1 = np.zeros_like(W0); W1[:, [names.index(b) for b in bn]] = G
    a = sm((1.030 - V[:, 2]) / .045)[:, None]; W = W0 * (1 - a) + W1 * a; o = np.sort(W, 1)[:, -4][:, None]; W = np.where(W >= o, W, 0); W /= W.sum(1, keepdims=True); use = W.max(0) > 0; D["W"], D["bones"] = W[:, use].astype(np.float32), np.array(names)[use]
    for q in [q for q in D if q.startswith(("shape_", "nshape_"))]: D[q] = (D[q] * (1 - a)).astype(np.float32)
    np.savez(os.path.join(Z, "Plain_Hips_B_LOD0.npz"), **D); r = np.linalg.norm(P - V, axis=1); low = V[:, 2] < .97; h = off(P, bt, bx, by)[0][:, 0]; print("seat over the boots: moved most %.0f mm; along its edge it lies %.1f to %.1f mm outside the other trousers; bones %s" % (1e3 * r.max(), 1e3 * h[low].min(), 1e3 * h[low].max(), " ".join(D["bones"])))
