"""Brushes for the texture sheets: noise that runs through space and so never shows a seam, distances to hems and seams, stitches, wear.

A Sheet holds the maps; a Piece is one piece of the layout with everything a painter wants to know about each of its points. Lengths are metres,
colours are sRGB 0..1. Row 0 is v = 0.
"""
import os, zlib
import numpy as np
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gauss, map_coordinates
import tailor as T
G = os.path.join(T.WORK, "game"); SIZE = 4096
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def hx(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bump(x, w): return np.exp(-(x / w) ** 2)


def volume(kind):
    """A cube of noise that repeats without a seam. fbm: clouds with fine detail in them; rough: more detail; spot: blobs of one size; calm: wide waves without any detail, for creases and folds."""
    f = os.path.join(G, "vol_%s.npy" % kind)
    if not os.path.exists(f):
        n = 192; r = np.random.default_rng(zlib.crc32(kind.encode())); k = np.fft.fftfreq(n) * n; q = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + np.fft.rfftfreq(n)[None, None] ** 2 * n * n); a = {"fbm": 1 / np.maximum(q, 2.0) ** 2.15, "rough": 1 / np.maximum(q, 3.0) ** 1.65, "spot": np.exp(-((q - 24) / 7) ** 2), "calm": np.exp(-((q - 4.0) / 1.8) ** 2)}[kind]; a[0, 0, 0] = 0
        v = np.fft.irfftn(np.fft.rfftn(r.normal(size=(n, n, n))) * a, (n, n, n)); v = (v / v.std()).astype(np.float32); np.save(f, v)
    return np.load(f, mmap_mode="r")


_V = {}
def noise(P, size, seed=0, kind="fbm"):
    """Noise at the points P, about one unit strong; the cube repeats every `size` metres."""
    if kind not in _V: _V[kind] = np.array(volume(kind))
    v = _V[kind]; r = np.random.default_rng(seed + 991); q, _ = np.linalg.qr(r.normal(size=(3, 3))); s = P.shape[:-1]; c = (P.reshape(-1, 3).astype(np.float32) @ (q.astype(np.float32) * (len(v) / size)) + (r.random(3) * len(v)).astype(np.float32)).T
    return map_coordinates(v, c, order=1, mode="grid-wrap", prefilter=False).reshape(s)


def cells(x, y, size, seed=0, jit=.9):
    """Distance to the nearest and second nearest of scattered points in the plane (in units of size), and a random number per cell."""
    n = 512; r = np.random.default_rng(seed); J = (r.random((n, n, 2)) - .5) * jit + .5; R = r.random((n, n)).astype(np.float32); X, Y = x / size, y / size; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); d1 = np.full(X.shape, 9., np.float32); d2 = d1.copy(); id_ = np.zeros(X.shape, np.float32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): u, v = (i + a) % n, (j + b) % n; d = np.hypot(i + a + J[u, v, 0] - X, j + b + J[u, v, 1] - Y).astype(np.float32); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); id_ = np.where(m, R[u, v], id_); d1 = np.where(m, d, d1)
    return d1, d2, id_


class Sheet:
    def __init__(s, name, q=1):
        s.name, s.q, s.n = name, q, SIZE // q; f = os.path.join(G, "bake_" + name); L = lambda k: np.load(os.path.join(f, k + ".npy"), mmap_mode="r")[q // 2::q, q // 2::q]; s.id, s.core = np.array(L("id")), np.array(L("core")); s.m = {k: L(k) for k in ("pos", "wn", "ao", "cv", "nrm")}; Z = np.load(os.path.join(G, "sheet_%s.npz" % name)); s.isl = [str(k) for k in Z["isl"]]; s.edge = Z["edge"].astype(float); s.dens = Z["dens"]; s.px = float(Z["px"]); s.Z = Z; n = s.n
        s.H = np.zeros((n, n), np.float32); s.C = np.full((n, n, 3), .3, np.float32); s.R = np.full((n, n), .8, np.float32); s.M = np.zeros((n, n), np.float32); s.D = np.zeros((n, n), np.float32); s.S = np.zeros((n, n), np.float32); s.E = np.zeros((n, n), np.float32); s.done = set(); s.still = {}
        ys, xs = [np.full(len(s.isl) + 1, v) for v in (n, -1)], [np.full(len(s.isl) + 1, v) for v in (n, -1)]; r, c = np.nonzero(s.id); i = s.id[r, c]; np.minimum.at(ys[0], i, r); np.maximum.at(ys[1], i, r); np.minimum.at(xs[0], i, c); np.maximum.at(xs[1], i, c); s.box = {k: (slice(ys[0][k + 1], ys[1][k + 1] + 1), slice(xs[0][k + 1], xs[1][k + 1] + 1)) for k in range(len(s.isl)) if ys[1][k + 1] >= 0}

    def pieces(s, *names):
        """Every piece of the layout that belongs to one of the parts: 'coat', 'coat.Back', 'boardL:inside' ... A name with = takes only the main side."""
        for k, b in s.box.items():
            n = s.isl[k]; p = n.split(".")[0].split(":")[0]
            if any(n == q or p == q or (q.endswith("*") and n.startswith(q[:-1])) for q in names): s.done.add(k); yield Piece(s, k, b)

    def calm(s, A, k, b):
        """The baked shape of one piece, smoothed where its painter asked for it: s.still[k] = (how much, 0 to 1; over how many pixels)."""
        if k not in s.still: return A
        m = (s.id[b] == k + 1).astype(np.float32); w, r = s.still[k]; r = r / s.q; d = np.maximum(gauss(m, r), 1e-3); return A + w[..., None] * (np.stack([gauss(A[..., i] * m, r) / d for i in range(A.shape[-1])], -1) - A)

    def normal(s, relief=1.0):
        """Tangent space normals: the baked shape with the painted relief on top."""
        N = np.array(s.m["nrm"], np.float32)
        for k, b in s.box.items(): m = s.id[b] == k + 1; mpp = 1 / (s.px * 1000 / s.q * s.dens[k]); h = s.H[b]; gy, gx = np.gradient(h); w = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1); g = np.stack([-gx, -gy], -1) * (relief / mpp) * w[..., None]; q = s.calm(N[b], k, b); z = np.maximum(q[..., 2:], .2); t = np.concatenate([q[..., :2] / z + g, np.ones_like(z)], -1); q[m] = un(t)[m]; N[b] = q  # calm() gives back a new picture
        N[s.id == 0] = [0, 0, 1]; return N


class Piece:
    """One piece: P where it is, N the way it faces, ao, cv, x and y on the piece in metres (y along the thread), and the brushes."""
    def __init__(s, sh, k, b):
        s.sh, s.k, s.b, s.name = sh, k, b, sh.isl[k]; s.m = sh.id[b] == k + 1; s.mpp = 1 / (sh.px * 1000 / sh.q * sh.dens[k]); s._e = {}; h, w = s.m.shape; s.y, s.x = np.meshgrid((np.arange(h) + b[0].start) * s.mpp, (np.arange(w) + b[1].start) * s.mpp, indexing="ij"); s.x, s.y = s.x.astype(np.float32), s.y.astype(np.float32); s.seed = zlib.crc32(s.name.encode()) % 100000; s.h = np.zeros((h, w), np.float32)

    def __getattr__(s, a):
        if a in ("P", "N", "ao", "cv"):
            v = np.array(s.sh.m[dict(P="pos", N="wn", ao="ao", cv="cv")[a]][s.b], np.float32); v[~s.m] = 0 if a != "ao" else 1; setattr(s, a, v); return v
        raise AttributeError(a)

    def n(s, size, seed=0, kind="fbm", up=1.0): o = np.zeros(s.m.shape, np.float32); o[s.m] = noise(s.P[s.m] if up == 1 else s.P[s.m] * np.float32([1, 1, up]), size, seed, kind); return o  # up < 1: changes less with the height

    def edge(s, *kinds, sides=None, where=None, reach=.05):
        """(distance inwards from the nearest such edge, length along it, total length). Outside of the edge, on the turned rim, the distance is negative. where: test on (u, v, ...) rows."""
        key = (kinds, sides, id(where)); 
        if key in s._e: return s._e[key]
        E = s.sh.edge; E = E[E[:, 0] == s.k]; far = (np.full(s.m.shape, 9., np.float32), np.zeros(s.m.shape, np.float32), np.zeros(s.m.shape, np.float32)); n = s.sh.n; pts = []; tot = 0
        c = E[:, 1:3].mean(0) if len(E) else None
        for q in range(4):
            e = E[E[:, 5] == q]
            if len(e) < 2: continue
            p = e[:, 1:3] * n - .5 - [s.b[1].start, s.b[0].start]; t = np.diff(p, axis=0); L = np.linalg.norm(t, axis=1); ok = np.isin(e[:-1, 4], kinds) & (L > 1e-6) & (True if sides is None else q in sides)
            nr = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(L, 1e-9)[:, None] * (1 if q in (0, 1) else -1); cc = c * n - .5 - [s.b[1].start, s.b[0].start]; tot += (nr * (cc - p[:-1]) * L[:, None]).sum()
            for i in np.nonzero(ok)[0]: k = max(2, int(L[i] * 2) + 1); f = np.linspace(0, 1, k)[:, None]; pts.append(np.column_stack([p[i] + f * t[i], e[i, 3] + f[:, 0] * (e[i + 1, 3] - e[i, 3]), np.broadcast_to(nr[i], (k, 2)), np.full(k, e[i, 6])]))
        if not pts: s._e[key] = far; return far
        Q = np.concatenate(pts); Q[:, 3:5] *= 1 if tot > 0 else -1
        if where is not None:
            r, cl = np.clip(np.round(Q[:, 1]).astype(int), 0, s.m.shape[0] - 1), np.clip(np.round(Q[:, 0]).astype(int), 0, s.m.shape[1] - 1); Q = Q[where(s.P[r, cl], Q)]
            if not len(Q): s._e[key] = far; return far
        pad = 2; h, w = s.m.shape; I = np.full((h + 2 * pad, w + 2 * pad), -1, np.int32); r, cl = np.round(Q[:, 1]).astype(int) + pad, np.round(Q[:, 0]).astype(int) + pad; g = (r >= 0) & (cl >= 0) & (r < h + 2 * pad) & (cl < w + 2 * pad); I[r[g], cl[g]] = np.nonzero(g)[0]; ix = edt(I < 0, return_distances=False, return_indices=True)[:, pad:-pad, pad:-pad]; j = I[ix[0], ix[1]]; yy, xx = np.mgrid[:h, :w]; dx, dy = xx - Q[j, 0], yy - Q[j, 1]; d = np.hypot(dx, dy); a = dx * Q[j, 3] + dy * Q[j, 4]; sg = np.where((a < -.25) & (np.abs(a) > .5 * d) & (d * s.mpp < .011), -1, 1); sc = 1000 * s.sh.px / s.sh.q; o = ((d * sg * s.mpp).astype(np.float32), Q[j, 2].astype(np.float32), Q[j, 5].astype(np.float32)); s._e[key] = o; return o

    def rnd(s, k, seed=0): return np.random.default_rng(s.seed + seed).random(4096).astype(np.float32)[np.asarray(k).astype(int) % 4096]

    def stitch(s, d, t, off, pitch=.0032, long=.0024, wide=.0008, high=.0004, slant=0.0, wob=.12, seed=0):
        """A row of stitches at the distance off from an edge. Returns (relief, where the thread is)."""
        k = np.floor(t / pitch); f = (t / pitch - k - .5) * pitch; j = (s.rnd(k, seed) - .5) * wob * pitch; x = d - off - slant * f - j * .5; w = max(wide / 2, s.mpp * .62); q = (np.abs(x) / w) ** 2 + (np.abs(f - j) / (long / 2)) ** 4; m = ss(1.25, .7, q); hole = bump(np.hypot(x, np.abs(f) - pitch / 2), wide * .7); return high * np.sqrt(np.clip(1 - q, 0, 1)) - high * .8 * hole, m

    def put(s, col=None, rough=None, metal=None, detail=None, sss=None, hue=None, mask=None):
        """Everything painted on this piece goes onto the sheet."""
        b, m = s.b, s.m if mask is None else s.m & mask; S = s.sh; S.H[b][m] = s.h[m]
        for A, v in ((S.C, col), (S.R, rough), (S.M, metal), (S.D, detail), (S.S, sss), (S.E, hue)):
            if v is None: continue
            v = np.asarray(v, np.float32); A[b][m] = np.broadcast_to(v, s.m.shape + A.shape[2:])[m]


def lay(c, col, t):
    """Colour laid over colour with the strength t."""
    return c + (np.asarray(col, np.float32) - c) * np.asarray(t, np.float32)[..., None]


def dim(c, f): return c * np.asarray(f, np.float32)[..., None]
