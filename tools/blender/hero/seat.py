"""seat.py [Kit Plain Tweed ...]   straps lie on the cloth in the light mesh too.

The dense cloth has a pressed bed under every strap. A light mesh cuts across that bed with large faces and swallows the strap. Here the
corners of those faces go in until no point of the strap's outer face is covered any more; the baked relief gives the bed its shape back.
"""
import os, sys, time
import numpy as np
from scipy.spatial import cKDTree

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work/game"))
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
# sheet and parts of the strap, sheet and parts of the cloth under it, how far its outer face stands proud (m)
ON = [("Kit", ("cross", "crossend", "belt", "belttail", "keeper"), "Coat", ("coat", "turnback"), .0016), ("Plain", ("brace0", "brace1", "bracetab"), "Plain", ("pshirt", "waistband"), .0012),
      ("Tweed", ("satstrap", "satband"), "Tweed", ("jacket", "jcollar"), .0016), ("Coat", ("epaulette", "flapRight", "flapLeft"), "Coat", ("coat",), .0005, .0030)]


def samples(V, F, step=.005):
    """Points spread over triangles, with their normals."""
    P, N = [], []
    for t in F:
        a, b, c = V[t]; n = np.cross(b - a, c - a); l = np.linalg.norm(n)
        if l < 1e-10: continue
        k = int(np.clip(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / step), 1, 40)); i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); m = i + j <= k; u, v = i[m] / k, j[m] / k
        P.append(a + (b - a) * u[:, None] + (c - a) * v[:, None]); N.append(np.broadcast_to(n / l, (m.sum(), 3)))
    return np.concatenate(P), np.concatenate(N)


def hits(P, N, V, F, reach):
    """For every point the highest hit along its normal within reach: (distance, triangle, weights), distance = -inf where nothing lies there."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; e1, e2 = B - A, C - A; cen = (A + B + C) / 3; rad = np.sqrt(((V[F] - cen[:, None]) ** 2).sum(2).max(1)); fn = un(np.cross(e1, e2)); t = cKDTree(P); best = np.full(len(P), -np.inf); tri = np.full(len(P), -1); W = np.zeros((len(P), 3))
    for f in range(len(F)):
        q = t.query_ball_point(cen[f], rad[f] + reach)
        if not q: continue
        q = np.array(q); d = N[q]; q, d = q[d @ fn[f] > .25], d[d @ fn[f] > .25]
        if not len(q): continue
        h = np.cross(d, e2[f]); a = h @ e1[f]; ok = np.abs(a) > 1e-14; q, d, h, a = q[ok], d[ok], h[ok], a[ok]; s = P[q] - A[f]; u = (s * h).sum(1) / a; r = np.cross(s, e1[f]); v = (d * r).sum(1) / a; x = (r @ e2[f]) / a; g = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1 + 1e-4) & (np.abs(x) < reach) & (x > best[q]); q = q[g]; best[q] = x[g]; tri[q] = f; W[q] = np.stack([1 - u[g] - v[g], u[g], v[g]], 1)
    return best, tri, W


def seat(SV, SF, V, F, proud, reach=.013, it=14, most=.010):
    """Moves of the cloth's corners V (welded: one row per place) so that it stays `proud` below the strap's outer face."""
    P, N = samples(SV, SF); cn = np.zeros_like(V); fc = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for c in range(3): np.add.at(cn, F[:, c], fc)
    use = np.unique(F); g = (un(cn)[use[cKDTree(V[use]).query(P, 4)[1]]].mean(1) * N).sum(1) > .35; P, N = P[g], N[g]; lo, hi = P.min(0) - .05, P.max(0) + .05; near = ((V > lo) & (V < hi)).all(1); keep = near[F].all(1); G = F[keep]; X = V.copy(); first = None
    for k in range(it):
        x, tri, W = hits(P, N, X, G, reach); e = np.where(np.isfinite(x), x + proud, 0); bad = e > 1e-5
        if first is None: first = (int(((x > 0) & np.isfinite(x)).sum()), len(P))
        if not bad.any(): break
        f = G[tri[bad]]; w = W[bad]; s = e[bad] / (w ** 2).sum(1); A, B = np.zeros_like(X), np.zeros(len(X))
        for c in range(3): np.add.at(A, f[:, c], -N[bad] * (w[:, c] ** 2 * s)[:, None]); np.add.at(B, f[:, c], w[:, c])
        X += A / np.maximum(B, 1e-9)[:, None] * 1.15; d = X - V; l = np.linalg.norm(d, axis=1, keepdims=True); X = V + d * np.minimum(1, most / np.maximum(l, 1e-9))
    e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    for w in (.60, .45):  # the cloth beside a pressed corner gives way too, or the corner would stand as a step
        d = X - V; l = np.linalg.norm(d, axis=1); k = np.argsort(l[e[:, 1]]); i, j = e[k].T; m = l[j] * w > l[i]; q = d.copy(); q[i[m]] = d[j[m]] * w; X = V + q
    x, *_ = hits(P, N, X, G, reach); return X, first, int(((x > 0) & np.isfinite(x)).sum()), np.linalg.norm(X - V, axis=1).max()


def skirts(SV, SF, V, F, most):
    """Moves of the strap's lower corners down into the cloth. Where a light cloth went in under the strap, its side would otherwise end in the air and throw a black line."""
    P, N = samples(SV, SF, .004); use = np.unique(F); cn = np.zeros_like(V); fc = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for c in range(3): np.add.at(cn, F[:, c], fc)
    g = (un(un(cn)[use[cKDTree(V[use]).query(P, 4)[1]]].mean(1)) * N).sum(1) > .75; P, N = P[g], N[g]; k = cKDTree(P).query(SV, 6)[1]; n = un(N[k].mean(1)); deep = ((P[k] - SV[:, None]) * n[:, None]).sum(2).mean(1); low = deep > .0007
    x, *_ = hits(SV, n, V, F, .013); go = np.where(low & np.isfinite(x) & (x < .0004) & (x > -most), .0006 - x, 0); return SV - n * go[:, None], int((go > 0).sum()), int(low.sum()), go.max()


def pick(D, names): n = [str(q) for q in D["names"]]; return np.isin(D["LP"][D["LF"][:, 0]], [k for k, q in enumerate(n) if any(q == a or (q.startswith(a) and a not in ("belt", "cross", "coat", "jacket")) for a in names)])


def welded(D, m):
    """Places instead of corners: faces m of a sheet over points that lie together."""
    f = D["LF"][m]; u = np.unique(f); key = np.round(D["LV"][u].astype(float) / 2e-5).astype(np.int64); q, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); P = np.zeros((len(q), 3)); c = np.bincount(inv); np.add.at(P, inv, D["LV"][u].astype(float)); P /= c[:, None]; to = np.full(len(D["LV"]), -1); to[u] = inv; return P, to[f], u, inv


def run(sheets):
    D = {}
    for a, sp, b, cp, proud, *most in ON:
        if a not in sheets and b not in sheets: continue
        for k in (a, b):
            p = os.path.join(OUT, "sheet_%s.npz" % k)
            if k not in D and os.path.exists(p): D[k] = dict(np.load(p))
        if a not in D or b not in D: continue
        t = time.time(); ms, mc = pick(D[a], sp) & ~D[a]["LX"], pick(D[b], cp) & ~D[b]["LX"]
        if not ms.any() or not mc.any(): continue
        SV, SF, *_ = welded(D[a], ms); V, F, u, inv = welded(D[b], mc); X, first, left, far = seat(SV, SF, V, F, proud, most=most[0] if most else .008); D[b]["LV"][u] += (X - V)[inv].astype(D[b]["LV"].dtype); D[b]["|"] = 1; SV, SF, su, si = welded(D[a], ms); Y, went, low, deep = skirts(SV, SF, X, F, .0050 if "brace0" in sp else .0022); D[a]["LV"][su] += (Y - SV)[si].astype(D[a]["LV"].dtype); D[a]["|"] = 1; print("     lower corners down into the cloth: %d of %d, up to %.1f mm" % (went, low, deep * 1000)); print("SEAT %-34s on %-22s covered %5d of %6d > %4d, cloth in by up to %.1f mm, %.1fs" % (",".join(sp)[:34], ",".join(cp), *first, left, far * 1000, time.time() - t), flush=True)
    for k, d in D.items():
        if d.pop("|", 0): np.savez(os.path.join(OUT, "sheet_%s.npz" % k), **d)


if __name__ == "__main__": run(sys.argv[1:] or ["Coat", "Kit", "Plain", "Tweed"])
