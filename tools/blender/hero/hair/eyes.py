"""Eyes, tear lines, brows and lashes of the hero. Lid edges are read from the head mesh, so everything follows when the head moves.

Eye space: metres from the middle of the ball, x plus = her left, y minus = forward, z up, the same for both eyes. Nothing is mirrored except where it says so.
"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
import atlas, groom as G, mouth
from groom import ss, un
R = .01165; LIMB = .00570; TH = np.arcsin(LIMB / R)  # ball, edge of the iris
RC = .0076; APEX = R * np.cos(TH) - np.sqrt(RC ** 2 - LIMB ** 2) + RC  # cornea: its own smaller ball through the edge of the iris
IRIS = APEX - .0024  # plane of the iris, measured from the middle
MID = {"L": np.array([.0320, -.1220, 1.7502]), "R": np.array([-.0320, -.1222, 1.7498])}  # a millimetre higher than the balls of the figure, so that the left iris goes under its lid too
BALL = {"L": np.array([.0320, -.1181, 1.7486]), "R": np.array([-.0320, -.1181, 1.7486])}  # where the balls of hero_a.npz lay when MID and BROW were set
PUPIL = dict(L=.00200, R=.00112); GAZE = dict(L=(-1.2, 2.4), R=(1.2, 1.4))  # degrees to her left and up: both a little to the nose


def follow(path):
    """When the eyes of the figure move, ours and the brows go with them. Call it before anything else."""
    D = np.load(path)
    for s, k in (("L", "eyeLeft"), ("R", "eyeRight")):
        V = D[k + "|V"].astype(float); d = (V.min(0) + V.max(0)) / 2 - BALL[s]; far = np.linalg.norm(d)
        if far < 1e-4: continue
        if far > .015: raise SystemExit("the ball %s lies %.0f mm from where it was: set MID, BROW and BALL in eyes.py anew" % (k, far * 1000))
        MID[s] = MID[s] + d; BALL[s] = BALL[s] + d; BROW[s] = (BROW[s][0], [z + d[2] for z in BROW[s][1]]); print("eye", s, "moved by", (d * 1000).round(2), "mm", flush=True)


def section(V, F, N, x0):
    """The head cut at x = x0: ordered lines of (y, z, ny, nz)."""
    s = V[:, 0] - x0; a = F; b = np.roll(F, -1, 1); cut = (s[a] < 0) != (s[b] < 0); f = np.nonzero(cut.sum(1) == 2)[0]; e = np.nonzero(cut[f]); lo, hi = a[f][e], b[f][e]; k = np.stack([np.minimum(lo, hi), np.maximum(lo, hi)], 1); u, i = np.unique(k, axis=0, return_inverse=True); i = i.reshape(-1, 2); t = s[u[:, 0]] / (s[u[:, 0]] - s[u[:, 1]]); g = lambda A: A[u[:, 0]] + (A[u[:, 1]] - A[u[:, 0]]) * t[:, None]; P = np.concatenate([g(V)[:, 1:], g(N)[:, 1:]], 1)
    nb = {}; [nb.setdefault(p, []).append(q) or nb.setdefault(q, []).append(p) for p, q in i]; seen = set(); L = []
    for start in sorted(nb, key=lambda q: len(nb[q])):
        if start in seen: continue
        c = [start]; seen.add(start)
        while True:
            n = [q for q in nb[c[-1]] if q not in seen]
            if not n: break
            c.append(n[0]); seen.add(n[0])
        L.append(P[c])
    return L


def lids(h, side, step=.0004, wide=.0150):
    """Edges of both lids from corner to corner. Returns x (n) and four curves (n, 2) of (y, z): upper front, upper back, lower front, lower back edge of the free margin, seen from the middle of the ball. x runs from her right to her left."""
    c = MID[side]; m = np.linalg.norm(h.V - c, axis=1) < .030; F = h.F[m[h.F].all(1)]; u = np.unique(F); r = np.full(len(h.V), -1); r[u] = np.arange(len(u)); V, F, N = h.V[u] - c, r[F], h.N[u]; got = {}
    for way in (1, -1):
        mid = np.radians(4.0)
        for x in np.arange(0 if way > 0 else step, wide, step) * way:
            Ls = section(V, F, N, x); P = np.concatenate(Ls); who = np.concatenate([np.full(len(l), i) for i, l in enumerate(Ls)]); at = np.concatenate([np.arange(len(l)) for l in Ls]); d = np.hypot(P[:, 0], P[:, 1]); e = np.arctan2(P[:, 1], -P[:, 0]); rho = np.sqrt(max(R * R - x * x, 1e-9)); k = np.nonzero((d > rho - .0030) & (d < rho + .0058) & (P[:, 0] < -.0030) & (np.abs(e) < 1.1))[0]
            up, lo = k[e[k] > mid], k[e[k] <= mid]
            if not len(up) or not len(lo): break
            i, j = up[np.argmin(e[up])], lo[np.argmax(e[lo])]
            if e[i] - e[j] < np.radians(3.5): break
            mid = .5 * mid + .25 * (e[i] + e[j]); E = np.zeros((4, 2))
            for q, sign, col in ((i, -1, 0), (j, 1, 2)):
                L = Ls[who[q]]; ends = []
                for s_ in (1, -1):
                    p = at[q]
                    while 0 < p + s_ < len(L) and L[p + s_, 3] * sign > .72 and np.hypot(*(L[p + s_, :2] - L[at[q], :2])) < .0030: p += s_
                    ends.append(L[p, :2])
                ends.sort(key=lambda v: v[0]); E[col], E[col + 1] = ends
            got[round(x, 6)] = E
    X = np.array(sorted(got)); E = np.stack([got[x] for x in X]); E = gaussian_filter1d(E, 2.2, axis=0, mode="nearest"); return X, E


# ------------------------------------------------------------------------------------------------ ball, cornea, lids' water, shadow
def turn(side):
    """Rotation of the resting gaze. Columns: her left, forward (minus y turned), up."""
    a, b = np.radians(GAZE[side]) * [1, -1]; Z = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); X = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]); return Z @ X


def outer(th):
    """Radius of the wet outside (cornea, then the film over the white) for an angle to the gaze. One soft curve: an edge here would shine as a ring round the iris."""
    t = np.linspace(0, np.pi * .6, 2161); yc = APEX - RC; cor = yc * np.cos(t) + np.sqrt(np.maximum(RC ** 2 - (yc * np.sin(t)) ** 2, 0)); r = np.where(t < TH, cor, R) + .00006; k = 40; r = gaussian_filter1d(np.concatenate([r[k * 4:0:-1], r]), k, mode="nearest")[k * 4:]; return np.interp(th, t, r)


def sheet_r(th):
    """Angle to the gaze -> distance from the middle of the tile, half a tile = 1. The iris takes 56 % of it."""
    return np.where(th < TH, .56 * np.sin(th) / np.sin(TH), .56 + .42 * np.minimum((th - TH) / (np.radians(85) - TH), 1))


def tile(side, a, b): return np.stack([(.25 if side == "L" else .75) + .25 * np.asarray(a), .5 + .5 * np.asarray(b)], -1)


def disc(side, rho, y, uvr, n=24, nrm=None, bone=None):
    """Rings of points round the gaze: rho from the axis, y forward. First ring is one point."""
    f = np.arange(n + 1) / n * 2 * np.pi; c, s = np.cos(f), np.sin(f); m = len(rho); P = np.stack([rho[:, None] * c, np.broadcast_to(-y[:, None], (m, n + 1)), rho[:, None] * s], -1); ny, nr = nrm; N = np.stack([nr[:, None] * c, np.broadcast_to(-ny[:, None], (m, n + 1)), nr[:, None] * s], -1); UV = tile(side, uvr[:, None] * c, uvr[:, None] * s); i = np.arange(m * (n + 1)).reshape(m, n + 1); a, b, d, e = i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]
    F = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, e], -1).reshape(-1, 3)[n:]]); M = turn(side); V, N = P.reshape(-1, 3) @ M.T, un(N.reshape(-1, 3) @ M.T); F = face_out(V, F, N); return dict(V=V + MID[side], F=F, UV=UV.reshape(-1, 2), N=N, T=tangent(N, M[:, 0]))


def face_out(V, F, N):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = (n * N[F].sum(1)).sum(1) < 0; F = F.copy(); F[bad] = F[bad][:, ::-1]; return F


def tangent(N, d, w=1.0):
    d = np.broadcast_to(d, N.shape); t = un(d - N * (d * N).sum(-1, keepdims=True)); return np.concatenate([t, np.full(N.shape[:-1] + (1,), w)], -1)


def ball(side):
    """White of the eye with a flat iris 2.4 mm behind the top of the cornea and a pupil that is a hole."""
    p = PUPIL[side]; k = np.array([.0, .30, .62, .90]); rho = [0, p * .92] + list(p + (LIMB * .975 - p) * k) + [LIMB]; y = [IRIS - .0012, IRIS - .0010] + list(IRIS + .00006 - .00020 * k ** 2) + [R * np.cos(TH)]; th = np.radians([33, 39, 47, 60, 78, 100]); rho, y = np.array(rho + list(R * np.sin(th))), np.array(y + list(R * np.cos(th))); m = len(rho) - len(th); ny = np.concatenate([np.ones(m - 1), [np.cos(TH * .6)], np.cos(th)]); nr = np.concatenate([np.zeros(2), np.full(m - 3, .03), [np.sin(TH * .6)], np.sin(th)])
    return disc(side, rho, y, np.concatenate([.56 * rho[:m] / LIMB, sheet_r(th)]), nrm=(ny, nr))


def cornea(side):
    """The clear bulge. Its edge dives into the white where the dark ring of the iris ends, so no second ring shows; the white is wet by itself (smoothness in the mask map)."""
    th = np.radians([0, 6, 12, 17, 21.5, 25, 27.6, 29.6, 31.4]); r = outer(th); d = (outer(th + .002) - outer(np.maximum(th - .002, 0))) / np.where(th > .002, .004, .002); ny, nr = np.cos(th) + d / r * np.sin(th), np.sin(th) - d / r * np.cos(th); nr[0] = 0; r[-1] = R - .00008; return disc(side, r * np.sin(th), r * np.cos(th), sheet_r(th), nrm=(ny, nr))


def on_ball(side, P, up=0.0):
    """Points in eye space moved onto the wet outside of the eye, `up` metres above it."""
    d = un(P); g = -turn(side)[:, 1]; th = np.arccos(np.clip(d @ g, -1, 1)); return d * (outer(th) + up)[..., None]


def grid(P, N, UV, C=None, along=None):
    """Mesh of a strip: P (columns along the lid, rows across it, 3)."""
    n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]; F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); V, N, UV = P.reshape(-1, 3), un(N.reshape(-1, 3)), UV.reshape(-1, 2); F = face_out(V, F, N); t = np.gradient(P, axis=0).reshape(-1, 3); T = tangent(N, un(t)); du = np.cross(N, T[:, :3]); dv = np.gradient(P, axis=1).reshape(-1, 3); T[:, 3] = np.where((du * dv).sum(1) * (1 if UV[m - 1, 1] >= UV[0, 1] else -1) < 0, -1, 1); o = dict(V=V, F=F, UV=UV, N=N, T=T)
    if C is not None: o["C"] = C.reshape(-1, 4)
    return o


def touch(x, f, b, rr=R):
    """Where the free margin (from its front to its back edge) meets the ball."""
    s = np.linspace(0, 1, 41)[None, :, None]; P = f[:, None] * (1 - s) + b[:, None] * s; d = np.sqrt(x[:, None] ** 2 + (P ** 2).sum(2)); hit = d < rr; j = np.where(hit.any(1), hit.argmax(1), 40); return P[np.arange(len(x)), j]


def corner(side): return 1 if side == "L" else -1  # which way her temple is


def tear(side, X, E, n=30):
    """Water that stands along the lower lid: a hollow fillet from the margin up onto the ball, higher toward the nose."""
    x = np.linspace(X[0] * .97, X[-1] * .97, n); f, b = (np.stack([np.interp(x, X, E[:, k, j]) for j in (0, 1)], 1) for k in (2, 3)); c = gaussian_filter1d(touch(x, f, b), 1.0, axis=0, mode="nearest"); nose = ss(.5 - x * corner(side) / .020); end = ss((x - X[0]) / .003) * ss((X[-1] - x) / .003); hi = (.00050 + .00026 * nose) * (.45 + .55 * end); fr = (.00042 + .00016 * nose) * (.45 + .55 * end)
    C3 = np.column_stack([x, c]); d = f - b; d = d / np.linalg.norm(d, axis=1)[:, None]; M = C3 + np.column_stack([0 * x, d * fr[:, None]]); B = C3 + np.outer(hi, [0, 0, 1.0]); B = on_ball(side, B, .00002); M[:, 2] += .00002; k = np.array([0, .30, .62, 1.0]); mid = C3 + (M - C3) * .30 + (B - C3) * .30; P = np.stack([(1 - t) ** 2 * M + 2 * t * (1 - t) * mid + t * t * B for t in k], 1); P[:, 0, 2] -= .00006; P[:, -1] = on_ball(side, B, -.00004); up = np.array([0, -.45, 1.0]); N = np.stack([un(up * (1 - t) + (un(B) + [0, 0, .25]) * t) for t in k], 1); UV = np.stack(np.broadcast_arrays(((x - x[0]) / (x[-1] - x[0]))[:, None], k[None]), -1); o = grid(P, N, UV); o["V"] = o["V"] + MID[side]; return o


def shade(side, X, E, n=30):
    """Soft dark strip under the upper lid. Alpha is in the point colour and, for a material without it, in T_Eye_Shadow.png."""
    x = np.linspace(X[0] * .97, X[-1] * .97, n); f, b = (np.stack([np.interp(x, X, E[:, k, j]) for j in (0, 1)], 1) for k in (0, 1)); C3 = np.column_stack([x, gaussian_filter1d(touch(x, f, b), 1.0, axis=0, mode="nearest")]); end = np.minimum(ss((x - X[0]) / .005), ss((X[-1] - x) / .005)); reach = np.array([-.0011, 0, .0006, .0013, .0022, .0034]); a = np.array([.78, .72, .44, .20, .07, 0]); th = np.arctan2(C3[:, 2], -C3[:, 1]); P = np.zeros((n, 6, 3))
    for j, d in enumerate(reach): t = th - d * (.45 + .55 * end) / R; h_ = np.hypot(C3[:, 1], C3[:, 2]); P[:, j] = on_ball(side, np.stack([x, -np.cos(t) * h_, np.sin(t) * h_], 1), .00005)
    N = un(P); A = a[None] * (.25 + .75 * end[:, None]); C = np.concatenate([np.zeros((n, 6, 3)), A[..., None]], -1); UV = np.stack(np.broadcast_arrays(((x - x[0]) / (x[-1] - x[0]))[:, None], (1 - (reach - reach[0]) / (reach[-1] - reach[0]))[None]), -1); o = grid(P, N, UV, C); o["V"] = o["V"] + MID[side]; return o


def flesh(side, X, E, n=7, m=6):
    """The small pink corner at the nose, which the head leaves as a hole: a mound that dives under the ball."""
    s = corner(side); x0 = X[0] if s > 0 else X[-1]; x = x0 + s * np.linspace(-.0016, .0034, n); xe = np.clip(x, X[0], X[-1]); g = lambda k: np.stack([np.interp(xe, X, E[:, k, j]) for j in (0, 1)], 1); up, lo = g(1), g(3); P = np.zeros((n, m, 3)); t = np.linspace(-.12, 1.12, m)
    for i in range(n):
        k = i / (n - 1); a, b = lo[i], up[i]; q = a[None] * (1 - t[:, None]) + b[None] * t[:, None]; dome = np.clip(1 - (2 * t - 1) ** 2, -.6, 1); q[:, 0] += .0009 - .0011 * dome * np.sin(np.pi * np.clip(k * .95 + .12, 0, 1)); P[i] = np.column_stack([np.full(m, x[i]), q])
        inside = R - .0005 * ss((k - .55) / .4); r = np.linalg.norm(P[i], axis=1); w = ss((k - .45) / .45); P[i] *= ((1 - w) + w * np.minimum(1, inside / r))[:, None]
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N *= np.sign(-N[..., 1:2] + 1e-9); u = np.linspace(.03, .97, n)[:, None], np.linspace(.03, .97, m)[None]; k = 132 / 1024; UV = np.stack(np.broadcast_arrays((0 if side == "L" else .5) + (.004 + u[0] * k) * .5, .004 + u[1] * k), -1); o = grid(P, N, UV); o["V"] = o["V"] + MID[side]; return o


# ------------------------------------------------------------------------------------------------ brows and lashes
def cards(L, kinds, r):
    """Small cards from middle lines. L: list of (P (k, 3), side direction (k, 3), width root, width tip, normal (k, 3)). Returns one mesh and the card of every point."""
    U = atlas.layout(); V, F, UV, N, T, W, S = [], [], [], [], [], [], []; n = 0
    for i, (P, B, w0, w1, Nf) in enumerate(L):
        k = len(P); u0, u1, v0, v1 = U[kinds[i]]; t = np.linspace(0, 1, k); w = (w0 + (w1 - w0) * t)[:, None] / 2; fl = r.random() < .5; v = v1 + (v0 - v1) * t; X = np.stack([P - B * w, P + B * w], 1).reshape(-1, 3); a, b = (u1, u0) if fl else (u0, u1); q = np.arange(k - 1)[:, None] * 2; f = np.concatenate([q + [0, 2, 3], q + [0, 3, 1]]); M = np.repeat(Nf, 2, 0); f = face_out(X, f, M); D = np.gradient(P, axis=0)
        V.append(X); F.append(f + n); UV.append(np.stack([np.tile([a, b], k), np.repeat(v, 2)], 1)); N.append(M); T.append(tangent(M, np.repeat(B, 2, 0) * (-1 if fl else 1), -1.0 if fl else 1.0)); S.append(np.repeat(un(D), 2, 0)); W.append(np.full(2 * k, i)); n += 2 * k
    o = dict(V=np.concatenate(V), F=np.concatenate(F), UV=np.concatenate(UV), N=un(np.concatenate(N)), T=np.concatenate(T), S=np.concatenate(S), who=np.concatenate(W)); bt = np.cross(o["N"], o["T"][:, :3]) * o["T"][:, 3:]; o["T"][:, 3] *= np.where((bt * -o["S"]).sum(1) < 0, -1, 1); return o


def lashes(edges, r, seg=3):
    """Upper: short, dark, uneven, some missing. The right ones hang with the lid. Lower: hardly there. Roots sit on the front edge of the margin."""
    L, K = [], []; last = ""
    for side in "LR":
        X, E = edges[side]; s = corner(side); hang = 1.0 if side == "R" else 0.0; span = X[-1] - X[0]
        for up, n in ((1, 16 if side == "L" else 14), (0, 9)):
            k = 0 if up else 2; g = (np.arange(n) + .5 + r.uniform(-.34, .34, n)) / n * (.86 if up else .66) + (.10 if up else .26)  # 0 at the nose, 1 at the temple
            if up and side == "R": g = np.delete(g, [3, 7, 12])  # gaps
            if up and side == "L": g = np.delete(g, [7])
            for q in g:
                x = X[0] + span * q if s > 0 else X[-1] - span * q; at = lambda z: np.array([z] + [np.interp(z, X, E[:, k, j]) for j in (0, 1)]); e, b = at(x), np.array([x] + [np.interp(x, X, E[:, k + 1, j]) for j in (0, 1)]); e = e * .80 + b * .20; tg = un(at(x + .0008) - at(x - .0008)); fan = np.interp(q, [0, .3, 1], [-.30, .02, .75]) * s + r.normal(0, .07); t = np.linspace(0, 1, seg + 1 if up else 3)[:, None]
                if up: ln = np.interp(q, [0, .25, .7, 1], [.0038, .0056, .0072, .0062]) * r.uniform(.60, 1.12); y = -(t * (1 - .30 * t)) * .90; z = (-.10 - .30 * hang) * t + (.86 - .24 * hang + r.normal(0, .08)) * t ** 2
                else: ln = r.uniform(.0022, .0036); y = -.66 * t; z = -.80 * t + .30 * t ** 2
                P = e + ln * (np.concatenate([0 * t, y, z], 1) + tg * fan * t * (.6 + .4 * t)); D = un(np.gradient(P, axis=0)); B = np.broadcast_to(tg, D.shape); B = un(B - D * (B * D).sum(1, keepdims=True)); N = np.cross(B, D); N *= np.sign(N[:, 2:] * (1 if up else -1) + 1e-9); N = un(N * .6 + [0, -.8, .35 if up else -.1]); c = "%s%d" % (("lash", r.integers(10)) if up else ("lower", r.integers(6)))
                while c == last: c = "%s%d" % (("lash", r.integers(10)) if up else ("lower", r.integers(6)))
                last = c; K.append(c); L.append((P + MID[side], B, .0023 if up else .0013, .0030 if up else .0018, N))
    return cards(L, K, r)


BROW = {"L": ([.0125, .026, .039, .049], [1.7690, 1.7738, 1.7760, 1.7712]), "R": ([.0125, .026, .039, .049], [1.7718, 1.7782, 1.7822, 1.7770])}  # the approved lines: the right one is up, it helps the lid
def brows(h, r, seg=1):
    """Plucked to a line about 1912 and never quite grown back: thin, with gaps, a few hairs where the pencil used to be."""
    m = (h.V[:, 1] < -.06) & (h.V[:, 2] > 1.735) & (h.V[:, 2] < 1.815); from scipy.spatial import cKDTree
    Vf, Nf = h.V[m], h.N[m]; t2 = cKDTree(Vf[:, [0, 2]]); L, K = [], []; last = ""
    def on(x, z): d, i = t2.query(np.stack([x, z], -1), k=6); w = 1 / (d + 3e-4); w /= w.sum(-1, keepdims=True); return np.stack([x, (Vf[i, 1] * w).sum(-1), z], -1), un((Nf[i] * w[..., None]).sum(-2))
    from scipy.interpolate import PchipInterpolator
    for side in "LR":
        s = corner(side); c = PchipInterpolator(*BROW[side]); gap = dict(L=[(.60, .69)], R=[(.33, .40), (.80, .87)])[side]; u = np.sort(np.concatenate([(np.arange(36) + r.uniform(0, 1, 36)) / 36, r.uniform(.02, .90, 12), dict(L=.46, R=.34)[side] * r.uniform(0, 1, dict(L=16, R=10)[side]) ** 1.4])); stray = np.zeros(len(u), bool); stray[r.choice(len(u), 7, replace=False)] = True
        for q, wild in zip(u, stray):
            if any(a < q < b for a, b in gap) and not wild: continue
            x0 = .0125 + .0355 * q; ln = r.uniform(.0066, .0102) * (1 - .30 * q) * (.7 if wild else 1); rise = np.interp(q, [0, .25, .7, 1], [.85, .40, .10, -.05]) + r.normal(0, .10) + (r.uniform(-.2, .7) if wild else 0); slope = float(c.derivative()(x0)); a = np.arctan(slope) + rise * (1 - .55 * q); off = r.normal(-.0002, .0008) * (1 - .45 * q) + (r.uniform(.0014, .0038) if wild else 0); w = np.linspace(0, 1, seg + 1); x = x0 + ln * w * np.cos(a * (1 - .35 * w)); z = float(c(x0)) + off - .0006 * (1 - q) + ln * np.cumsum(np.append(0, np.sin(a * (1 - .5 * w[1:])) / seg)); P, N = on(x * s, z); P = P + N * (.00012 + .00065 * np.sin(np.pi * w * .75))[:, None]; D = un(np.gradient(P, axis=0)); B = un(np.cross(N, D)); one = lambda: "brow%d" % (r.integers(6, 8) if wild else r.integers(6)); k = one()
            while k == last and not wild: k = one()
            last = k; K.append(k); L.append((P, B, .0021 if not wild else .0016, .0019, N))
    return cards(L, K, r)


# ------------------------------------------------------------------------------------------------ closing the lids
def blinks(h, parts, edges):
    """Offsets shape_Blink_L / _R for everything that hangs on a lid, taken from the shapes the exporter gives the head (stage/face.py): every card or column turns with the bit of lid it stands on."""
    try:
        import importlib.util as iu
        sp = iu.spec_from_file_location("face", os.path.join(atlas.HERE, "..", "stage", "face.py")); face = iu.module_from_spec(sp); sp.loader.exec_module(face)
        m = (h.V[:, 2] > 1.70) & (h.V[:, 2] < 1.80) & (h.V[:, 1] < -.085); f = h.F[m[h.F].all(1)]; u = np.unique(f); k = np.full(len(h.V), -1); k[u] = np.arange(len(u)); f = k[f]; tri = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); V = h.V[u]
        for side in "LR":
            c = MID[side]; S = face.blink(V, c, R, tri); from scipy.spatial import cKDTree
            t = cKDTree(V)
            for name, o in parts.items():
                P = o["V"]; own = (P[:, 0] > 0) == (side == "L"); D = np.zeros_like(P); w = o.get("who")
                if name.startswith(("Lashes", "Shade", "Tear")) and own.any():
                    root = np.array([P[np.nonzero(w == i)[0][:2]].mean(0) if (w == i).any() else c for i in range(w.max() + 1)]); d, i = t.query(root, k=4); s4 = (S[i] * (1 / (d + 1e-4))[..., None]).sum(1) / (1 / (d + 1e-4)).sum(1)[:, None]; q = root - c; q2 = q + s4; a = np.arctan2(q2[:, 2], -q2[:, 1]) - np.arctan2(q[:, 2], -q[:, 1]); g = np.hypot(q2[:, 1], q2[:, 2]) - np.hypot(q[:, 1], q[:, 2]); a, g = a[w], g[w]; p = P - c; y, z = p[:, 1], p[:, 2]; cs, sn = np.cos(-a), np.sin(-a); Q = np.stack([p[:, 0], y * cs - z * sn, y * sn + z * cs], 1); Q += np.stack([0 * a, Q[:, 1], Q[:, 2]], 1) / np.maximum(np.hypot(Q[:, 1], Q[:, 2]), 1e-6)[:, None] * g[:, None]; D = np.where(own[:, None], Q - p, 0)
                if name.startswith(("Lashes", "Shade", "Tear")): o["shape_Blink_" + side] = D
    except Exception as e: print("no blink shapes:", repr(e), flush=True)


def build(h, edges):
    """{part: (arrays, material slot, bone names)}"""
    r = np.random.default_rng(29); out = {}
    P = {"Brows": brows(h, r), "Lashes": lashes(edges, r)}
    for s in "LR": X, E = edges[s]; P["Eye" + s], P["Cornea" + s], P["Tear" + s], P["Shade" + s], P["Corner" + s] = ball(s), cornea(s), tear(s, X, E), shade(s, X, E), flesh(s, X, E); [P[k + s].update(who=np.arange(len(P[k + s]["V"])) // m) for k, m in (("Tear", 4), ("Shade", 6))]
    blinks(h, P, edges); slot = dict(Brows="Hair_Hair", Lashes="Hair_Hair", Eye="Eyes_Eye", Cornea="Eyes_Cornea", Tear="Eyes_Tear", Shade="Eyes_Shadow", Corner="Eyes_Eye")
    for k, o in P.items():
        a = k if k in slot else k[:-1]; o["W"] = np.ones((len(o["V"]), 1)); bone = ("Head",) if a not in ("Eye", "Cornea") else ("LeftEye" if k[-1] == "L" else "RightEye",)
        if a in ("Eye", "Cornea"): o["centre"], o["radius"], o["gaze"] = MID[k[-1]], np.array(R), -turn(k[-1])[:, 1]
        out[k] = (o, slot[a], bone)
    for k, (o, bone) in mouth.build().items(): o["W"] = np.ones((len(o["V"]), 1)); out[k] = (o, "Eyes_Eye", (bone,))
    return out


# ------------------------------------------------------------------------------------------------ the sheet of both eyes
hx = atlas.hx


def cloud(n, size, r):
    """Smooth noise for a tile of n x n pixels with spots of about `size` pixels, -1..1."""
    k = max(int(np.ceil(n / size)) + 3, 4); m = min(n, max(int(n / size * 5), 64)); c = np.arange(m) * (n / m) / size + 1; g = map_coordinates(r.normal(0, 1, (k, k)), np.meshgrid(c, c, indexing="ij"), order=3, mode="reflect"); return np.clip(np.asarray(Image.fromarray(g.astype(np.float32)).resize((n, n), Image.BICUBIC), np.float32) / np.float32(1.6), -1, 1)


def fibres(r, n, width, wob, start, end, rows=640, turns=2048):
    """Fine strands from the pupil (row 0) to the edge of the iris, seen unrolled."""
    t = np.linspace(0, 1, rows)[:, None]; x = r.uniform(0, turns, n) + r.normal(0, wob, n) * turns / 6.28 * np.sin(6.28 * r.uniform(.25, 1.1, n) * t + r.uniform(0, 6.28, n)) + r.normal(0, wob * .7, n) * turns / 6.28 * t; a, b = r.uniform(*start, n), r.uniform(*end, n); g = ss((t - a) / .07) * ss((b - t) / .12) * r.uniform(.35, 1, n) ** 1.2; w = width * r.uniform(.6, 1.5, n) * (1.45 - .75 * t); out = np.zeros((rows, turns)); k0 = int(width * 2.6) + 1; i = np.broadcast_to(np.arange(rows)[:, None], x.shape)
    for k in range(-k0, k0 + 1): c = np.floor(x) + k; np.maximum.at(out, (i, c.astype(int) % turns), g * np.exp(-((c + .5 - x) / w) ** 2))
    return out


def veins(r, n, N, where, spread, wide):
    """Vessels that wander from the corners toward the iris and split. where: share that starts at her left corner. Returns the fine ones, 0..1."""
    A = []; B = []; todo = []
    for i in range(n): f = (0 if r.random() < where else np.pi) + r.normal(0, spread); todo.append((np.array([np.cos(f), np.sin(f)]) * r.uniform(.90, 1.02), f + np.pi + r.normal(0, .5), wide * r.uniform(.55, 1.25), r.uniform(.45, 1), 0))
    while todo:
        p, h_, w, al, gen = todo.pop(); stop = r.uniform(.585, .80); curl = r.uniform(.5, 1.6); ph = r.uniform(0, 6.28); d = r.normal(0, .02)
        A = []
        for k in range(150):
            q = p + .0065 * np.array([np.cos(h_), np.sin(h_)]); rr = np.hypot(*q)
            if rr < stop or rr > 1.05: break
            A.append((q[0], q[1], w * (1 - k / 190), al * min(1, k / 6 + .2) * (1 - ss((k - 95) / 55)))); inward = np.arctan2(-q[1], -q[0]); h_ += r.normal(d, .10) + .16 * np.sin(k * .42 * curl + ph) * curl + .030 * np.angle(np.exp(1j * (inward - h_))); p = q
            if gen < 3 and r.random() < .020: todo.append((p, h_ + r.choice([-1, 1]) * r.uniform(.35, .9), w * .72, al * .85, gen + 1))
        if len(A) > 2: A = np.array(A); j = np.linspace(0, len(A) - 1, len(A) * 6); B.append(np.stack([np.interp(j, np.arange(len(A)), A[:, i]) for i in range(4)], 1))
    A = np.concatenate(B); x, y = (A[:, 0] * .5 + .5) * N, (.5 - A[:, 1] * .5) * N; w = np.maximum(A[:, 2] * N / 2, .8); out = np.zeros((N, N)); k0 = int(w.max() * 2) + 2
    for i in range(-k0, k0 + 1):
        for j in range(-k0, k0 + 1): c, l = np.floor(x).astype(int) + i, np.floor(y).astype(int) + j; m = (c >= 0) & (c < N) & (l >= 0) & (l < N); np.maximum.at(out, (l[m], c[m]), (A[:, 3] * np.exp(-((c + .5 - x) ** 2 + (l + .5 - y) ** 2) / w ** 2))[m])
    return out.astype(np.float32)


def paint_one(side, X, E, N=2048):
    """One tile at N pixels: colour, height in millimetres, occlusion, smoothness."""
    r = np.random.default_rng(1912 if side == "L" else 1926); q = ((np.arange(N, dtype=np.float32) + .5) / N * 2 - 1); a, b = np.meshgrid(q, -q); rho, f = np.hypot(a, b), np.arctan2(b, a); th = np.where(rho < .56, np.arcsin(np.clip(rho / .56 * np.sin(TH), 0, 1)), TH + (rho - .56) / .42 * (np.radians(85) - TH)); mm = np.where(rho < .56, rho / .56 * LIMB, LIMB + (th - TH) * R) * 1e3; pu, lim = PUPIL[side] * 1e3, LIMB * 1e3; mix = lambda c, d, t: (c + (np.asarray(d, np.float32) - c) * np.asarray(t, np.float32)[..., None])
    # iris, unrolled: rows from the pupil to the edge
    H = np.maximum.reduce([.80 * fibres(r, 260, 6.5, .035, (-.05, .30), (.75, 1.1)), fibres(r, 620, 3.4, .030, (-.05, .45), (.55, 1.1)), .62 * fibres(r, 1100, 2.0, .045, (0, .7), (.3, 1.1))]); rows, turns = H.shape; t = np.linspace(0, 1, rows)[:, None]; ang = np.arange(turns) / turns * 6.283; per = lambda k, d=1.3: sum(r.normal(0, 1) / i ** d * np.sin(i * ang + r.uniform(0, 6.28)) for i in range(1, k)) / 1.6
    ring = (.27 if side == "L" else .20) + .030 * per(26, .8); H = H * (1 - .35 * ss((ring - t) / .05)) + .22 * np.exp(-((t - ring) / .026) ** 2) * np.clip(.5 + .7 * per(40, .3), 0, 1.4); pit = np.zeros_like(H)
    for i in range(16): c0, r0, w, l = r.uniform(0, turns), r.uniform(.30, .52), r.uniform(14, 40), r.uniform(.05, .13); d = np.abs((np.arange(turns) - c0 + turns / 2) % turns - turns / 2); pit = np.maximum(pit, np.exp(-((d / w) ** 2 + np.abs((t - r0) / l) ** 2.4)) * r.uniform(.4, 1))
    for rf, k in ((.62, .5), (.74, .8), (.86, .7)): pit = np.maximum(pit, k * .55 * np.exp(-((t - rf - .012 * per(9)) / .011) ** 2) * np.clip(.4 + per(7), 0, 1))
    stops = np.array([0, .10, .28, .50, .78, 1.0]); tone = np.stack([np.interp(t[:, 0], stops, [hx(c)[j] for c in ("#4a4434", "#5e5b48", "#6d705d", "#5f665a", "#48514c", "#2f3735")]) for j in range(3)], 1)[:, None] * (1 + .05 * per(12))[None, :, None]; H = np.clip(H * (1 - .8 * pit), 0, 1); C = tone * (.40 + .82 * H ** .8)[..., None]; C = mix(C, hx("#a9ae9f"), .26 * H ** 3)
    for i in range(2 if side == "L" else 3): c0, r0, w = r.uniform(0, turns), r.uniform(.35, .8), r.uniform(10, 26); d = np.abs((np.arange(turns) - c0 + turns / 2) % turns - turns / 2); C = mix(C, hx("#5c4a36") * (.7 + .5 * H[..., None]), .75 * ss(1.5 - np.hypot(d / w, (t - r0) / .035)))
    rr = np.clip((mm - pu) / (lim - pu), 0, 1) * (rows - 1); cc = (f / 6.28319 % 1) * turns + 8; wrap = lambda A: np.concatenate([A[:, -8:], A, A[:, :8]], 1); take = lambda A: map_coordinates(wrap(A).astype(np.float32), [rr, cc], order=1, mode="nearest"); I = np.stack([take(C[..., j]) for j in range(3)], -1); Hi = take(H)
    I = mix(I, hx("#1d2122"), .93 * ss((mm - lim + 1.30 + .10 * cloud(N, 160, r)) / .95)); edge = pu * (1 + .006 * np.sin(f * 5 + 1) + .005 * np.sin(f * 11)); I = mix(I, hx("#2a2320"), .85 * ss((edge + .16 - mm) / .12)); I = mix(I, np.full(3, .035), ss((edge + .02 - mm) / .06))
    I = I * (1 + .10 * np.clip(-b / .56, -1, 1) * ss((mm - pu) / .5))[..., None]  # light that falls in from above collects at the bottom of the iris
    # white of the eye: never white
    M = turn(side); d = np.stack([np.sin(th) * np.cos(f), -np.cos(th), np.sin(th) * np.sin(f)], -1) @ M.T * R; x, z = d[..., 0], d[..., 2]; up, lo = (np.interp(x, X, E[:, k, 1]) - z for k in (1, 3)); up, lo = up * 1e3, -lo * 1e3; temple = a * corner(side); n1, n2 = cloud(N, 300, r), cloud(N, 70, r)
    W = mix(np.broadcast_to(hx("#9f978b"), I.shape), hx("#a99a7c"), np.clip(.80 * ss((np.abs(a) - .56) / .36) * (.75 + .25 * n1) + .10 * n2, 0, 1)); W = mix(W, hx("#a28072"), .42 * np.clip(ss((.8 - lo) / 1.6) + .7 * ss((.4 - up) / 1.6) + .9 * ss((-temple - .74) / .20), 0, 1)); W = W * (1 + .035 * n1 + .025 * n2)[..., None]; W = mix(W, hx("#8f9496"), .30 * ss((lim + 1.1 - mm) / 1.1))
    if side == "L": v1, v2 = veins(r, 14, N, .62, .42, .0034), veins(r, 10, N, .3, .7, .0024)
    else: v1, v2 = veins(r, 21, N, .30, .50, .0037), veins(r, 18, N, .55, .9, .0025)
    fine = np.maximum(v1, .7 * v2); deep = gaussian_filter(v1, 14 * N / 2048) * 3.2; W = mix(W, hx("#a5705f"), np.clip(deep, 0, 1) * (.26 if side == "L" else .40)); W = mix(W, hx("#85423a"), np.clip(fine * (.62 if side == "L" else .72), 0, 1)); fold = ss((-temple - .600 - .012 * n1 - .10 * b * b) / .085); W = mix(W, hx("#a5786c"), .85 * fold); t = ss((mm - lim + .28) / .62); col = mix(I, W, t); hgt = (Hi - .5) * .050 * ss((mm - pu) / .15) * (1 - t) + t * (.020 * n1 + .010 * n2 + .012 * gaussian_filter(fine, 1.2)); ao = (.42 + .58 * ss(up / 3.0)) * (.72 + .28 * ss(lo / 1.6)); smo = .35 * (1 - t) + .82 * t
    # corner of flesh, in the free corner of the tile
    k = int(N * .140); g = np.s_[N - k:, :k]; u, v = np.meshgrid((np.arange(k) + .5) / k, 1 - (np.arange(k) + .5) / k); c1, c2 = cloud(N, 26, r)[g], cloud(N, 9, r)[g]; rim = np.maximum(np.abs(u - .5), np.abs(v - .5)) * 2; q = mix(np.broadcast_to(hx("#a3756a"), (k, k, 3)), hx("#b8907f"), .5 * ss((.8 - rim) / .6) * (1 + .5 * c1)); q = mix(q, hx("#84493f"), .50 * ss((rim - .60) / .40) * (u < .6) + .14 * np.clip(c2, 0, 1)); q = mix(q, hx("#a5786c"), ss((u - .20 - .10 * c1) / .40)); col[g], hgt[g], ao[g], smo[g] = q * (1 + .06 * c2)[..., None], .030 * c1 + .012 * c2, .55 + .45 * ss((1 - rim) / .5), .74
    if side == "L": mouth.paint(col, hgt, ao, smo, mix, hx, N)
    return col, hgt, ao, smo


def paint(edges, N=1024):
    """T_Eye_BaseColor, T_Eye_Normal (OpenGL), T_Eye_MaskMap (metal, occlusion, detail, smoothness): her left eye in the left half. T_Eye_Shadow: dark with alpha."""
    half = lambda A: (A[0::2, 0::2] + A[1::2, 0::2] + A[0::2, 1::2] + A[1::2, 1::2]) / 4; S = []
    for s in "LR": c, h_, ao, sm = paint_one(s, *edges[s], N=N * 2); px = N / 2 / (LIMB * 1e3 / .56); h1 = half(h_); gy, gx = np.gradient(h1 * px); n = un(np.stack([-gx, gy, np.ones_like(gx)], -1)); S.append((half(c), n * .5 + .5, np.stack([0 * h1, half(ao), 0 * h1 + 1, half(sm)], -1)))
    q8 = lambda v: (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8); os.makedirs(atlas.TEX, exist_ok=True)
    for i, k in enumerate(("BaseColor", "Normal", "MaskMap")): Image.fromarray(q8(np.concatenate([S[0][i], S[1][i]], 1))).save(os.path.join(atlas.TEX, "T_Eye_%s.png" % k), compress_level=4)
    u, v = np.meshgrid((np.arange(64) + .5) / 64, 1 - (np.arange(64) + .5) / 64); al = np.interp((1 - v) * 4.5 - 1.1, [-1.1, 0, .6, 1.3, 2.2, 3.4], [.78, .72, .44, .20, .07, 0]) * (.25 + .75 * np.minimum(ss(u / .23), ss((1 - u) / .23))); Image.fromarray(q8(np.dstack([np.full((64, 64), .04), np.full((64, 64), .025), np.full((64, 64), .02), al]))).save(os.path.join(atlas.TEX, "T_Eye_Shadow.png"))


if __name__ == "__main__":
    import time
    h = G.Head(); t0 = time.time(); e = {s: lids(h, s) for s in "LR"}; print("lids %.1fs" % (time.time() - t0)); paint(e); print("sheet %.1fs" % (time.time() - t0))
