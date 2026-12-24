"""Weights of head, jaw and neck.

The heat that gives all other weights does not know that a mouth is a slit: chin and lids moved with the neck and the jaw moved nothing.
Here the skin is shared out by the way along its surface to three places that surely belong to one bone: the skull, the jaw, the neck.
The way from the upper to the lower lip leads round the corner of the mouth, so the lips part.
"""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import dijkstra

CORNER = .017  # how far from the corner of the mouth the lips take to part, along the skin
step = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def headweights(b, log=False):
    """b: the finest body at rest (V, F, W, names). Returns its weights with the head made new."""
    V, F, n = np.asarray(b.V, float), np.asarray(b.F), list(b.names); W = np.asarray(b.W, float); arm = W[:, [i for i, q in enumerate(n) if "Arm" in q or "Hand" in q]].sum(1); k = (V[:, 2] > 1.49) & (np.abs(V[:, 0]) < .13) & (arm < .3); u = np.nonzero(k)[0]; m = np.full(len(V), -1); m[u] = np.arange(len(u)); P = V[u]; x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); E = np.unique(np.sort(m[E[k[E].all(1)]], 1), axis=0); E = E[E[:, 0] != E[:, 1]]; N = len(u); G = coo_matrix((np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) + 1e-7, (E[:, 0], E[:, 1])), (N, N)).tocsr()
    a, c = np.array([.016, -.128, 1.644]), np.array([.057, -.064, 1.660]); q = np.stack([x, y, z], 1); t = np.clip(((q - a) @ (c - a)) / ((c - a) @ (c - a)), 0, 1); line = np.linalg.norm(q - a - t[:, None] * (c - a), axis=1)
    skull = (z > 1.712) | ((y > .02) & (z > 1.668)) | ((x < .019) & (y < -.128) & (z > 1.6845)); jaw = ((x < .019) & (y < -.122) & (z > 1.636) & (z < 1.6715)) | ((line < .008) & (z < 1.669)); neck = z < 1.602
    d = np.stack([dijkstra(G, directed=False, indices=np.nonzero(s)[0], min_only=True) for s in (skull, jaw, neck)], 1); d = np.where(np.isfinite(d), d, 1.0); w = (1 / (d + .002)) ** 2.6; w /= w.sum(1, keepdims=True)
    A = coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (N, N)).tocsr(); A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(24): w = .5 * w + .5 * (A @ w)
    w /= w.sum(1, keepdims=True); j = w[:, 1] / np.maximum(w[:, 0] + w[:, 1], 1e-9)  # share of the jaw against the skull
    for c0 in ((.0207, -.1376, 1.6791), (-.0192, -.1399, 1.6768)):  # the corners of the mouth: half jaw, half skull, and from there the lips part slowly. Otherwise the skin tears within two millimetres
        g = dijkstra(G, directed=False, indices=np.linalg.norm(P - c0, axis=1).argmin()); s_ = step(np.where(np.isfinite(g), g, 1.0) / CORNER) ** .8; j = .44 + (j - .44) * s_
    hj = w[:, 0] + w[:, 1]; w = np.stack([hj * (1 - j), hj * j, w[:, 2]], 1); f = step((z - 1.560) / .045)[:, None]; R = np.zeros((N, len(n))); R[:, [n.index("Head"), n.index("Jaw"), n.index("Neck")]] = w; out = W.copy(); out[u] = W[u] * (1 - f) + R * f
    if log:
        for nm, c0 in (("chin", (0, -.140, 1.650)), ("lower lip", (0, -.152, 1.671)), ("upper lip", (0, -.153, 1.686)), ("mouth corner", (.026, -.142, 1.678)), ("jaw corner", (.057, -.064, 1.660)), ("under the chin", (0, -.095, 1.632)), ("cheek", (.050, -.105, 1.690)), ("lid", (.032, -.134, 1.752)), ("nape", (0, .045, 1.640)), ("throat", (0, -.045, 1.590))): i = np.linalg.norm(V - c0, axis=1).argmin(); print("%-15s %s" % (nm, "  ".join("%s %.2f" % (n[j], out[i, j]) for j in np.argsort(-out[i])[:4] if out[i, j] > .01)))
    return out


def lips(V, F, W, names, log=True):
    """The game mesh takes its weights from the nearest point of the fine body. Where the lips lie on each other that is the wrong lip every second time, and the open mouth is hung with curtains.
    So here the share of the jaw is measured again along this mesh: how much further is it to the upper lip than to the lower one? At the corner both are equally far, inside the cheek too."""
    V, F = np.asarray(V, float), np.asarray(F); key = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].ravel(); n = key.max() + 1; P = np.zeros((n, 3)); P[key] = V; G = key[F]; N = np.zeros((n, 3)); fn = np.cross(P[G[:, 1]] - P[G[:, 0]], P[G[:, 2]] - P[G[:, 0]])
    for k in range(3): np.add.at(N, G[:, k], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; near = (np.abs(P[:, 0]) < .05) & (P[:, 1] < -.05) & (P[:, 2] > 1.625) & (P[:, 2] < 1.725); E = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]); E = np.unique(np.sort(E[near[E].all(1)], 1), axis=0); E = E[E[:, 0] != E[:, 1]]
    D = coo_matrix((np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) + 1e-7, (E[:, 0], E[:, 1])), (n, n)).tocsr(); x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; out = near & (N[:, 1] < -.35) & (x < .0185) & (y < -.141); up, lo = out & (z > 1.6825) & (z < 1.691), out & (z > 1.665) & (z < 1.6745)
    dU, dL = (np.minimum(dijkstra(D, directed=False, indices=np.nonzero(s)[0], min_only=True), .2) for s in (up, lo)); m = np.minimum(dU, dL); inside = near & ((N * (P - [0, -.105, 1.680])).sum(1) < 0) & (x < .040) & (y > -.150); t = (dU - dL) / (2 * np.where(inside, .0045, CORNER)); j = np.where(t > 0, .44 + .56 * step(np.abs(t)), .44 - .44 * step(np.abs(t))); A = coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(3): j = np.where(near, .6 * j + .4 * (A @ j), j)
    q = near & (np.abs(z - 1.6785) < .010) & (y < -.125) & (x < .024)
    for low in (True, False):  # the inner side of a lip goes with its outer side at the same place, or it stands up behind it like a torn curtain
        a = np.nonzero(q & ((dL < dU) == low))[0]; r = a[np.abs(z[a] - 1.6785) < .004]; front = np.array([y[r][np.abs(P[r, 0] - k) < .002].min() if (np.abs(P[r, 0] - k) < .002).any() else -.13 for k in P[a, 0]]); deep = y[a] - front; o = a[deep < .0025]; g = np.exp(-((P[a, 0][:, None] - P[o, 0]) / .0018) ** 2) + 1e-12; g = (g * j[o]).sum(1) / g.sum(1); k = step((deep - .0010) / .0020) * (1 - step((m[a] - .014) / .010)) * step((.0185 - x[a]) / .004); j[a] = j[a] + (g - j[a]) * k; inside[a[deep > .002]] = True
    on = np.where(near, np.maximum(1 - step((m - .016) / .016), inside), 0)  # on the skin it fades out, inside the mouth it holds everywhere
    for _ in range(4): on = np.where(near, .5 * on + .5 * (A @ on), on)
    h, w = names.index("Head"), names.index("Jaw"); W = np.array(W, float); s = W[:, h] + W[:, w]; old = W[:, w] / np.maximum(s, 1e-9); new = old + (j[key] - old) * on[key]; W[:, h], W[:, w] = s * (1 - new), s * new
    if log: print("   lips: %d points, %d of them had hung on the wrong lip" % ((on[key] > .5).sum(), ((np.abs(new - old) > .35) & (on[key] > .5)).sum()))
    return W
