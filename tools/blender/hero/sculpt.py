"""Small sculpting kit on big vertex arrays (normal Python, numpy + scipy)."""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def fall(d, r, p=1.0):
    """1 at the centre, 0 at r, smooth at both ends."""
    return smoothstep(1 - np.asarray(d) / r) ** p


class Mesh:
    def __init__(s, V, F):
        s.V, s.F = np.asarray(V, float).copy(), F
        n = len(V)
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
        E = np.unique(e, axis=0); s.E = E
        A = coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)); A = (A + A.T).tocsr()
        s.A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A

    def normals(s, V=None):
        V = s.V if V is None else V
        F = s.F
        n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        N = np.zeros_like(V)
        for k in range(4):
            np.add.at(N, F[:, k], n)
        return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]

    def smooth(s, mask=None, it=5, lam=0.5):
        for _ in range(it):
            d = (s.A @ s.V - s.V) * lam
            s.V += d if mask is None else d * mask[:, None]

    def diffuse(s, x, it=10, lam=0.6):
        for _ in range(it):
            x = x + (s.A @ x - x) * lam
        return x

    def near(s, c, r, scale=(1, 1, 1)):
        """Falloff weights around c with elliptic radius r * scale."""
        d = np.linalg.norm((s.V - np.asarray(c)) / np.asarray(scale), axis=1)
        return d

    def grab(s, c, r, d, scale=(1, 1, 1), p=1.0, mask=None):
        w = fall(s.near(c, r, scale), r, p)
        if mask is not None:
            w = w * mask
        s.V += w[:, None] * np.asarray(d, float)

    def inflate(s, c, r, amt, scale=(1, 1, 1), p=1.0, mask=None):
        w = fall(s.near(c, r, scale), r, p)
        if mask is not None:
            w = w * mask
        i = np.nonzero(w)[0]
        N = s.normals()
        s.V[i] += w[i, None] * N[i] * amt

    def turn(s, c, r, R, scale=(1, 1, 1), p=1.0, mask=None):
        w = fall(s.near(c, r, scale), r, p)
        if mask is not None:
            w = w * mask
        q = s.V - np.asarray(c)
        s.V += w[:, None] * (q @ R.T - q)

    def scale(s, c, r, k, scale=(1, 1, 1), p=1.0, mask=None):
        w = fall(s.near(c, r, scale), r, p)
        if mask is not None:
            w = w * mask
        q = s.V - np.asarray(c)
        s.V += w[:, None] * (q * (np.asarray(k, float) - 1))

    def curve_dist(s, pts, n=60):
        """Distance to a smooth curve through pts, and position 0..1 along it."""
        P = spline(pts, n)
        t = cKDTree(P)
        d, i = t.query(s.V, distance_upper_bound=0.06)
        # refine to the segment
        i0 = np.clip(i, 0, len(P) - 1)
        best = np.full(len(s.V), np.inf); u = np.zeros(len(s.V))
        ok = np.isfinite(d)
        for off in (-1, 0):
            a = np.clip(i0 + off, 0, len(P) - 2)
            A, B = P[a], P[a + 1]
            ab = B - A
            tt = np.clip(((s.V - A) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
            dd = np.linalg.norm(s.V - (A + tt[:, None] * ab), axis=1)
            m = ok & (dd < best)
            best[m] = dd[m]; u[m] = ((a + tt) / (len(P) - 1))[m]
        return best, u

    def crease(s, pts, width, depth, taper=True, bulge=0.35, mask=None, wide=2.6):
        """Groove along a curve: narrow valley with soft raised banks. depth in metres, positive cuts in."""
        d, u = s.curve_dist(pts)
        f = -np.exp(-(d / width) ** 2) + bulge * np.exp(-((d - width * wide * .6) / (width * wide * .5)) ** 2)
        f[~np.isfinite(d)] = 0
        if taper:
            f = f * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.6
        if mask is not None:
            f = f * mask
        i = np.nonzero(np.abs(f) > 1e-4)[0]
        N = s.normals()
        s.V[i] += (f[i] * depth)[:, None] * N[i]


def spline(pts, n=60):
    """Catmull-Rom through the points."""
    P = np.asarray(pts, float)
    if len(P) == 2:
        t = np.linspace(0, 1, n)[:, None]
        return P[0] * (1 - t) + P[1] * t
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    m = len(P) - 1
    for t in np.linspace(0, m, n):
        k = min(int(t), m - 1); f = t - k
        a, b, c, d = Q[k], Q[k + 1], Q[k + 2], Q[k + 3]
        out.append(.5 * ((2 * b) + (-a + c) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (-a + 3 * b - 3 * c + d) * f ** 3))
    return np.array(out)
