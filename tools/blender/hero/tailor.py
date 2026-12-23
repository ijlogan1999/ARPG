"""Pattern drafting: panels are drawn as grids on the body, flattened into real pattern pieces, and handed to drape.py.

A Panel is a (rows, cols) grid. Row 0 is the top (shoulder, armhole), columns run from the first edge to the second.
Everything here is normal Python (numpy + scipy); the simulation itself is Blender's cloth.
"""
import os
import numpy as np
from scipy.sparse import coo_matrix, csc_matrix
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree, ConvexHull
import rig
from sculpt import smoothstep, spline
WORK = rig.WORK


def lerp(a, b, t):
    return a + (b - a) * t


def interp(x, xs, ys):
    """Smooth 1D curve through (xs, ys) (monotone enough for our use: cosine blends)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = np.clip((x - xs[i]) / (xs[i + 1] - xs[i]), 0, 1)
    return ys[i] + (ys[i + 1] - ys[i]) * smoothstep(t)


def lin(x, xs, ys):
    return np.interp(x, xs, ys)


class Body:
    """Surface of a posed body with fast distance queries and slices."""

    def __init__(s, V, F, W=None, names=None, J=None):
        s.V, s.F, s.W, s.names = np.asarray(V, float), F, W, names
        n = np.cross(s.V[F[:, 2]] - s.V[F[:, 0]], s.V[F[:, 3]] - s.V[F[:, 1]])
        N = np.zeros_like(s.V)
        for k in range(4):
            np.add.at(N, F[:, k], n)
        s.N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        s.t = cKDTree(s.V)
        s.J = J

    def dist(s, P, k=6):
        sh = P.shape; q = P.reshape(-1, 3)
        d, i = s.t.query(q, k=k)
        w = 1 / (d + 1e-3) ** 2; w /= w.sum(1, keepdims=True)
        n = (s.N[i] * w[..., None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        c = (s.V[i] * w[..., None]).sum(1)
        return ((q - c) * n).sum(1).reshape(sh[:-1]), n.reshape(sh), c.reshape(sh)

    def push(s, P, d, it=4):
        """Move points out until they are at least d away from the skin."""
        P = P.copy()
        for _ in range(it):
            e, n, _c = s.dist(P)
            m = np.maximum(d - e, 0)
            P += n * m[..., None]
        return P

    def drop(s, P, d, it=4):
        """Put points exactly d above the skin."""
        P = P.copy()
        for _ in range(it):
            e, n, _c = s.dist(P)
            P += n * (d - e)[..., None]
        return P

    def bone(s, pre):
        return sum(s.W[:, k] for k, n in enumerate(s.names) if any(p in n for p in pre))


NT = 180
TH = np.linspace(-np.pi, np.pi, NT, endpoint=False)  # 0 = front, + = her left


def hull_radius(P2, c, th=TH):
    """Radius of the convex hull of 2D points seen from c, for directions th (0 = -Y, + toward +X)."""
    H = P2[ConvexHull(P2).vertices] - c
    A, B = H, np.roll(H, -1, 0)
    d = np.stack([np.sin(th), -np.cos(th)], 1)
    e = B - A
    out = np.zeros(len(th))
    den = d[:, None, 0] * -e[None, :, 1] + d[:, None, 1] * e[None, :, 0]
    # solve r*d = A + t*e
    with np.errstate(divide="ignore", invalid="ignore"):
        r = (A[None, :, 0] * -e[None, :, 1] + A[None, :, 1] * e[None, :, 0]) / den
        t = (d[:, None, 0] * A[None, :, 1] - d[:, None, 1] * A[None, :, 0]) / den
    ok = (t >= -1e-9) & (t <= 1 + 1e-9) & (r > 0)
    r = np.where(ok, r, 0)
    return r.max(1)


class Trunk:
    """Convex cross sections of torso and both legs: what a coat hangs on."""

    def __init__(s, body, zmin=.04, zmax=1.50, dz=.01, smooth=3):
        V = body.V
        arm = body.bone(("Arm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))
        keep = arm < .45
        s.z = np.arange(zmin, zmax, dz)
        R, C = [], []
        for z in s.z:
            m = keep & (np.abs(V[:, 2] - z) < .006)
            P = V[m][:, :2]
            lo, hi = P.min(0), P.max(0)
            c = np.array([0.0, (lo[1] + hi[1]) / 2])
            C.append(c); R.append(hull_radius(P, c))
        s.R, s.C = np.array(R), np.array(C)
        for _ in range(smooth):
            for A in (s.R, s.C):
                A[1:-1] = .25 * A[:-2] + .5 * A[1:-1] + .25 * A[2:]
        s.R = np.concatenate([s.R, s.R[:, :1]], 1); s.th = np.append(TH, np.pi)

    def r(s, th, z):
        th = (np.asarray(th) + np.pi) % (2 * np.pi) - np.pi
        a = np.clip((np.asarray(z) - s.z[0]) / (s.z[1] - s.z[0]), 0, len(s.z) - 1.001); i = a.astype(int); f = a - i
        b = (th + np.pi) / (2 * np.pi) * NT; j = np.clip(b.astype(int), 0, NT - 1); g = b - j
        return (s.R[i, j] * (1 - g) + s.R[i, j + 1] * g) * (1 - f) + (s.R[i + 1, j] * (1 - g) + s.R[i + 1, j + 1] * g) * f

    def c(s, z):
        return np.stack([np.interp(z, s.z, s.C[:, k]) for k in (0, 1)], -1)

    def p(s, th, z, off):
        """Point at angle th and height z, off metres outside the hull."""
        th, z, off = np.broadcast_arrays(*(np.asarray(q, float) for q in (th, z, off)))
        r = s.r(th, z) + off; c = s.c(z)
        return np.stack([c[..., 0] + r * np.sin(th), c[..., 1] - r * np.cos(th), z], -1)


class Limb:
    """Round cross sections along a bent axis (arm or leg)."""

    def __init__(s, body, pts, sel, n=80, rmax=.12, smooth=4):
        s.ax = spline(pts, n)
        t = np.gradient(s.ax, axis=0); s.T = t / np.linalg.norm(t, axis=1)[:, None]
        s.len = np.append(0, np.cumsum(np.linalg.norm(np.diff(s.ax, axis=0), axis=1)))
        ref = np.array([0, -1.0, 0]); s.A, s.B = [], []
        for q in s.T:
            a = ref - q * (ref @ q); a /= np.linalg.norm(a); s.A.append(a); s.B.append(np.cross(q, a))
        s.A, s.B = np.array(s.A), np.array(s.B)
        V = body.V[sel]; R = []
        for k in range(n):
            q = V - s.ax[k]; h = q @ s.T[k]
            m = (np.abs(h) < .006) & (np.linalg.norm(q, axis=1) < rmax)
            P = np.stack([q[m] @ s.B[k], -(q[m] @ s.A[k])], 1)
            R.append(hull_radius(P, np.zeros(2)) if len(P) > 8 else np.full(NT, np.nan))
        R = np.array(R); ok = np.isfinite(R).all(1) & (R.min(1) > 0)
        for j in range(NT):
            R[:, j] = np.interp(np.arange(n), np.nonzero(ok)[0], R[ok, j])
        for _ in range(smooth):
            R[1:-1] = .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]
        s.R = np.concatenate([R, R[:, :1]], 1)

    def p(s, ph, t, off):
        """ph: angle around the limb (0 = front), t: 0..1 along the axis."""
        ph, t, off = np.broadcast_arrays(*(np.asarray(q, float) for q in (ph, t, off)))
        ph = (ph + np.pi) % (2 * np.pi) - np.pi
        a = np.clip(t * (len(s.ax) - 1), 0, len(s.ax) - 1.001); i = a.astype(int); f = (a - i)
        b = (ph + np.pi) / (2 * np.pi) * NT; j = np.clip(b.astype(int), 0, NT - 1); g = b - j
        r = (s.R[i, j] * (1 - g) + s.R[i, j + 1] * g) * (1 - f) + (s.R[i + 1, j] * (1 - g) + s.R[i + 1, j + 1] * g) * f + off
        L = lambda M: M[i] * (1 - f)[..., None] + M[i + 1] * f[..., None]
        return L(s.ax) + r[..., None] * (np.cos(ph)[..., None] * L(s.A) + np.sin(ph)[..., None] * L(s.B))


# ------------------------------------------------------------------------------------------------ patches

def resample(P, n):
    """n points at equal arc length along a polyline."""
    P = np.asarray(P, float)
    s = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)))
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(P.shape[1])], 1)


def coons(top, bottom, left, right):
    """Grid (rows, cols, 3) from four edges: top/bottom run left to right, left/right run top to bottom."""
    nu, nv = len(top), len(left)
    u, v = np.linspace(0, 1, nu)[None, :, None], np.linspace(0, 1, nv)[:, None, None]
    return ((1 - v) * top[None] + v * bottom[None] + (1 - u) * left[:, None] + u * right[:, None]
            - ((1 - u) * (1 - v) * top[0] + u * (1 - v) * top[-1] + (1 - u) * v * bottom[0] + u * v * bottom[-1]))


def grid_faces(nv, nu, mask=None):
    i = np.arange(nv * nu).reshape(nv, nu)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)
    if mask is not None:
        q = q[mask]
    return q.reshape(-1, 4)


def flatten(X, it=30, grain=None):
    """As-rigid-as-possible flattening of a grid panel: returns (rows, cols, 2) in metres, +v down the page."""
    nv, nu = X.shape[:2]
    V = X.reshape(-1, 3); F = grid_faces(nv, nu)
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]], F[:, [1, 2, 3]], F[:, [0, 1, 3]]])  # both diagonals: no bias
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    e1 = b - a; l1 = np.linalg.norm(e1, axis=1); x = e1 / np.maximum(l1, 1e-9)[:, None]
    n = np.cross(e1, c - a); A2 = np.linalg.norm(n, axis=1); n = n / np.maximum(A2, 1e-12)[:, None]; y = np.cross(n, x)
    Q = np.zeros((len(T), 3, 2)); Q[:, 1, 0] = l1; Q[:, 2, 0] = ((c - a) * x).sum(1); Q[:, 2, 1] = ((c - a) * y).sum(1)
    cot = np.zeros((len(T), 3))
    for k in range(3):
        p, q = Q[:, (k + 1) % 3] - Q[:, k], Q[:, (k + 2) % 3] - Q[:, k]
        cot[:, k] = (p * q).sum(1) / np.maximum(np.abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]), 1e-10)
    cot = np.clip(cot, 1e-3, 1e3)
    I, Jx, Wt, tri, ei = [], [], [], [], []
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        I.append(T[:, i]); Jx.append(T[:, j]); Wt.append(cot[:, k] / 2); tri.append(np.arange(len(T))); ei.append(Q[:, i] - Q[:, j])
    I, Jx, Wt, tri, ei = (np.concatenate(q) for q in (I, Jx, Wt, tri, ei))
    m = len(V)
    L = coo_matrix((np.concatenate([Wt, Wt, -Wt, -Wt]), (np.concatenate([I, Jx, I, Jx]), np.concatenate([I, Jx, Jx, I]))), (m, m)).tocsc()
    L = L + csc_matrix(([1e-3 * Wt.mean()], ([0], [0])), (m, m)); lu = splu(L)
    # start: rows and columns laid out by their lengths
    du = np.linalg.norm(np.diff(X, axis=1), axis=2); dv = np.linalg.norm(np.diff(X, axis=0), axis=2)
    U = np.stack([np.concatenate([np.zeros((nv, 1)), np.cumsum(du, 1)], 1) - du.sum(1)[:, None] / 2,
                  -np.concatenate([np.zeros((1, nu)), np.cumsum(dv, 0)], 0)], -1).reshape(-1, 2)
    # orientation of the 3D panel against the grid must match
    p, q = U[T[0, 1]] - U[T[0, 0]], U[T[0, 2]] - U[T[0, 0]]
    if p[0] * q[1] - p[1] * q[0] < 0:
        U[:, 0] *= -1; flip = True
    else:
        flip = False
    for _ in range(it):
        S = np.zeros((len(T), 2, 2))
        d = U[I] - U[Jx]
        np.add.at(S, tri, Wt[:, None, None] * d[:, :, None] * ei[:, None, :])
        co, si = S[:, 0, 0] + S[:, 1, 1], S[:, 1, 0] - S[:, 0, 1]
        h = np.maximum(np.hypot(co, si), 1e-12); co, si = co / h, si / h
        r = np.stack([co[tri] * ei[:, 0] - si[tri] * ei[:, 1], si[tri] * ei[:, 0] + co[tri] * ei[:, 1]], 1) * Wt[:, None]
        b = np.zeros((m, 2)); np.add.at(b, I, r); np.add.at(b, Jx, -r)
        U = lu.solve(b)
    G = U.reshape(nv, nu, 2)
    if flip:
        G = G * [-1, 1]
    # grain line: middle column runs straight down
    g = (G[-1] - G[0])[nu // 2] if grain is None else G[-1, grain] - G[0, grain]
    a = np.arctan2(g[0], -g[1]); c, s = np.cos(-a), np.sin(-a)
    G = (G - G[0, nu // 2]) @ np.array([[c, -s], [s, c]]).T
    if (G[-1] - G[0])[nu // 2][1] > 0:
        G = -G
    return G


def strain(X, P):
    """How much the flat piece differs from the drafted one: mean and max of |stretch - 1| over the grid edges."""
    e = []
    for ax in (0, 1):
        a = np.linalg.norm(np.diff(X, axis=ax), axis=2); b = np.linalg.norm(np.diff(P, axis=ax), axis=2)
        e.append(np.abs(b / np.maximum(a, 1e-9) - 1).ravel())
    e = np.concatenate(e)
    return float(e.mean()), float(np.quantile(e, .99))


class Garment:
    def __init__(s, name):
        s.name, s.panels, s.sews, s.n = name, {}, [], 0
        s.pin, s.shrink = {}, {}

    def add(s, name, X, P=None, wide=1.0, long=1.0, mask=None):
        """wide / long: ease of the flat piece against the drafted shape (number or function of row and column 0..1)."""
        nv, nu = X.shape[:2]
        if P is None:
            P = flatten(X)
        if wide is not None and not (np.isscalar(wide) and wide == 1.0 and long == 1.0):
            P = P * [wide, long]
        s.panels[name] = dict(X=X, P=P, ease=(wide, long), id=np.arange(s.n, s.n + nv * nu).reshape(nv, nu), mask=mask)
        s.n += nv * nu
        return s.panels[name]["id"]

    def sew(s, a, b):
        a, b = np.asarray(a).ravel(), np.asarray(b).ravel()
        assert len(a) == len(b), (len(a), len(b))
        s.sews.append(np.stack([a, b], 1))

    def pack(s):
        X = np.concatenate([p["X"].reshape(-1, 3) for p in s.panels.values()])
        off, R = 0.0, []
        for p in s.panels.values():
            q = p["P"].reshape(-1, 2); q = q - q.min(0); R.append(q + [off, 0]); off += q[:, 0].max() + .05
        F = []
        for p in s.panels.values():
            nv, nu = p["id"].shape
            F.append(grid_faces(nv, nu, p["mask"]) + p["id"][0, 0])
        pin = np.zeros(s.n); shr = np.zeros(s.n)
        for i, w in s.pin.values(): pin[i] = np.maximum(pin[i], w)
        for i, w in s.shrink.values(): shr[i] = np.maximum(shr[i], w)
        used = np.zeros(s.n, bool); used[np.concatenate(F).ravel()] = True
        sew = np.concatenate(s.sews) if s.sews else np.zeros((0, 2), int)
        sew = sew[used[sew].all(1)]
        return dict(X=X, R=np.concatenate(R), F=np.concatenate(F), sew=sew, pin=pin, shrink=shr, used=used,
                    pname=np.array(list(s.panels)), pshape=np.array([p["id"].shape for p in s.panels.values()]), pstart=np.array([p["id"][0, 0] for p in s.panels.values()]))


def load_body(which="body1.npz", level="L2", pose=None):
    D = np.load(os.path.join(WORK, "base.npz")); B = np.load(os.path.join(WORK, which)); W = np.load(os.path.join(WORK, "w3.npy"), mmap_mode="r")
    idx, F = (slice(None), D["F"]) if level == "L3" else (D[level], D["F" + level[1]].reshape(-1, 4))
    names = [str(n) for n in B["names"]]
    J = {n: j for n, j in zip(names, B["J"])}; T = {str(n): t for n, t in zip(B["Tn"], B["T"])}
    return Body(B["V"][idx], F, np.asarray(W[idx]), names, J), J, T
