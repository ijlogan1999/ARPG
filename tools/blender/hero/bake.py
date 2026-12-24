"""Fine shape of the dense meshes, written onto the layout of the light ones. No rays: both share the same layout, so every point finds its twin.

python bake.py [Skin Coat ...]   -> hero/work/game/bake_<sheet>.npz-like folder of .npy files, row 0 is v = 0
  nrm  normal in the tangent space of the light mesh       pos  where the point is in the world (rest pose)     wn  its normal there
  ao   how open it is                                      cv   curvature in 1/m, + is a ridge                  id  piece of the layout + 1 (0: nothing)
"""
import sys, os, time
import numpy as np
import tailor as T
G = os.path.join(T.WORK, "game"); SIZE = int(os.environ.get("SIZE", 4096)); GUT = 14
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
STEP = [1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 26, 32, 42, 56, 74, 98, 130, 172, 228, 300, 400, 530, 700, 930, 1230, 1640, 2200, 3000, 4200]


def raster(P, F, n):
    """Triangle and weights of its corners 1 and 2 for every texel. P: layout 0..1. What comes first in F lies on top."""
    tri = np.full(n * n, -1, np.int32); w1 = np.zeros(n * n, np.float32); w2 = np.zeros(n * n, np.float32); Q = P[F].astype(np.float64) * n - .5; lo = np.maximum(np.ceil(Q.min(1) - 1e-6), 0).astype(int); hi = np.minimum(np.floor(Q.max(1) + 1e-6), n - 1).astype(int); wh = hi - lo + 1; ok = (wh > 0).all(1); k = np.searchsorted(STEP, np.maximum(wh, 1)); key = k[:, 0] * 64 + k[:, 1]; key[~ok] = -1
    e1, e2 = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; key[np.abs(det) < 1e-9] = -1; best = np.full(n * n, len(F), np.int32)
    for q in np.unique(key[key >= 0]):
        cw, ch = STEP[q // 64], STEP[q % 64]; ids = np.nonzero(key == q)[0]; m = max(1, 6000000 // (cw * ch)); gx, gy = np.meshgrid(np.arange(cw), np.arange(ch)); gx, gy = gx.ravel(), gy.ravel()
        for a in range(0, len(ids), m):
            i = ids[a:a + m]; x = (lo[i, 0] - Q[i, 0, 0])[:, None] + gx; y = (lo[i, 1] - Q[i, 0, 1])[:, None] + gy; d = det[i][:, None]; b1 = (x * e2[i, 1][:, None] - y * e2[i, 0][:, None]) / d; b2 = (y * e1[i, 0][:, None] - x * e1[i, 1][:, None]) / d; g = (b1 > -1e-5) & (b2 > -1e-5) & (b1 + b2 < 1 + 1e-5) & (gx < wh[i, 0][:, None]) & (gy < wh[i, 1][:, None]); r, c = np.nonzero(g); t = (lo[i[r], 1] + gy[c]) * n + lo[i[r], 0] + gx[c]; f = i[r]; o = np.argsort(-f, kind="stable"); t, f, r, c = t[o], f[o], r[o], c[o]; w = f < best[t]; t, f, r, c = t[w], f[w], r[w], c[w]; best[t] = f; z = best[t] == f; t, f, r, c = t[z], f[z], r[z], c[z]; tri[t] = f; w1[t] = b1[r, c]; w2[t] = b2[r, c]
    return tri.reshape(n, n), w1.reshape(n, n), w2.reshape(n, n)


def curvature(V, N, F, W):
    """Mean curvature per point, + where it bulges."""
    m = W.max() + 1; E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); d = V[E[:, 1]] - V[E[:, 0]]; l2 = np.maximum((d * d).sum(1), 1e-10); k = ((N[E[:, 1]] - N[E[:, 0]]) * d).sum(1) / l2; s = np.zeros(m); c = np.zeros(m); w = np.sqrt(l2)
    for j in (0, 1): np.add.at(s, W[E[:, j]], k * w); np.add.at(c, W[E[:, j]], w)
    return (s / np.maximum(c, 1e-9))[W].astype(np.float32)


def mix(A, F, tri, w1, w2):
    """Values at the corners -> values at the texels (flat list of texels)."""
    f = F[tri]; w0 = (1 - w1 - w2)
    if A.ndim == 1: return A[f[:, 0]] * w0 + A[f[:, 1]] * w1 + A[f[:, 2]] * w2
    return A[f[:, 0]] * w0[:, None] + A[f[:, 1]] * w1[:, None] + A[f[:, 2]] * w2[:, None]


SHALLOW = ("coat.RightSleeve",)  # frayed rim, rolled outward: the light mesh has no room for the shadow inside the roll


def gentle(t, a0=52.0, k=.25):
    """Relief steeper than the light mesh can carry comes from a fold which that mesh does not have; seen on its flat face it is a black slot. Beyond a0 degrees only a quarter of the tilt is left."""
    ang = np.degrees(np.arccos(np.clip(t[:, 2], -1, 1))); new = np.radians(np.where(ang > a0, a0 + (ang - a0) * k, ang)); xy = t[:, :2] / np.maximum(np.linalg.norm(t[:, :2], axis=1, keepdims=True), 1e-9); o = np.concatenate([xy * np.sin(new)[:, None], np.cos(new)[:, None]], 1); return np.where(ang[:, None] > a0, o, t), ang


def facing(t, q, g, c=.35, k=.6):
    """The rounded edge of a strap, cover or cuff goes on round the corner where the light mesh still shows its front. Turned away from the viewer it is a black hairline, so it may only become as steep as a face seen at a slant. q: tangent, bitangent, normal of the light mesh, g: normal of its flat face."""
    w = un(np.einsum("ni,nij->nj", t, q)); d = (w * g).sum(1); m = np.nonzero(d < k - 1e-4)[0]; w, G_, d = w[m], g[m], d[m]; e = c + (k - c) * np.exp((d - k) / (k - c)); p = un(w - d[:, None] * G_); new = p * np.sqrt(1 - e * e)[:, None] + e[:, None] * G_
    t = t.copy(); t[m] = un(np.linalg.solve(q[m].transpose(0, 2, 1).astype(np.float64), new[..., None].astype(np.float64))[..., 0]); return t, len(m) / len(t)


def bake(sheet, n=SIZE):
    from scipy.ndimage import distance_transform_edt as edt
    t0 = time.time(); S = np.load(os.path.join(G, "sheet_%s.npz" % sheet)); A = np.load(os.path.join(G, "tang_%s.npz" % sheet)); out = os.path.join(G, "bake_" + sheet); os.makedirs(out, exist_ok=True); HV, HN, HF, HT, HI, HW, AO = S["HV"], S["HN"], S["HF"], S["HT"], S["HI"], S["HW"], A["AO"]; CV = curvature(HV.astype(float), HN.astype(float), HF, HW)
    LF, LX = S["LF"], S["LX"]; tr, w1, w2 = raster(HT, HF, n); so = np.argsort(LF.min(1), kind="stable"); lt, l1, l2 = raster(S["LT"], np.where(LX[:, None], 0, LF)[so], n); lt = np.where(lt >= 0, so[np.maximum(lt, 0)], -1)  # of pieces that share a place only the first counts
    print(sheet, "raster %.0fs" % (time.time() - t0), flush=True)
    # every texel within reach of a piece looks up the nearest place of both meshes, but never one of another piece
    idh = np.where(tr >= 0, HI[HF[np.maximum(tr, 0), 0]] + 1, 0).astype(np.int16); idl = np.where(lt >= 0, S["LI"][LF[np.maximum(lt, 0), 0]] + 1, 0).astype(np.int16); d, ix = edt((idh == 0) & (idl == 0), return_indices=True); reach = d <= GUT; ident = np.where(idh > 0, idh, idl); ident = ident[ix[0], ix[1]] * reach; core = d == 0; del d
    def near(t, idx):
        bad = (idx == 0) | (idx != ident); _d, j = edt(bad, return_indices=True); j = j.astype(np.int32); return (j[0] * n + j[1]).ravel()
    sel = np.nonzero(reach.ravel())[0]; jh = near(tr, idh)[sel]; jl = near(lt, idl)[sel]; a, b, c = tr.ravel()[jh], w1.ravel()[jh], w2.ravel()[jh]; put = lambda name, v, ty: np.save(os.path.join(out, name + ".npy"), fill(v, ty)); fz = lambda sh, ty: np.zeros((n * n,) + sh, ty)
    def fill(v, ty): o = fz(v.shape[1:], ty); o[sel] = v; return o.reshape((n, n) + v.shape[1:])
    W = un(mix(HN, HF, a, b, c)); put("wn", W, np.float16); put("pos", mix(HV, HF, a, b, c), np.float32); AOT = mix(AO, HF, a, b, c); rim = np.isin(ident.ravel()[sel], [i + 1 for i, s in enumerate(S["isl"]) if str(s) in SHALLOW]); AOT = np.where(rim, .45 + .55 * AOT, AOT); AOT = AOT + .2 * (1 - AOT) ** 3; put("cv", np.clip(mix(CV, HF, a, b, c), -4000, 4000), np.float16); np.save(os.path.join(out, "id.npy"), ident.astype(np.int16)); np.save(os.path.join(out, "core.npy"), core)
    a, b, c = lt.ravel()[jl], l1.ravel()[jl], l2.ravel()[jl]; k = np.arange(3 * len(LF)).reshape(-1, 3); N = mix(A["N"].reshape(-1, 3), k, a, b, c); Tn = mix(A["T"].reshape(-1, 4)[:, :3], k, a, b, c); sg = A["T"].reshape(-1, 4)[3 * a, 3]; B = np.cross(N, Tn) * sg[:, None]; q = np.stack([Tn, B, N], 1); det = np.linalg.det(q); bad = np.abs(det) < 1e-3; q[bad] = np.eye(3); t = un(np.linalg.solve(q.transpose(0, 2, 1).astype(np.float64), W[..., None].astype(np.float64))[..., 0]); t[bad] = [0, 0, 1]; low = t[:, 2] < .12; t[low] = un(t[low] * [1, 1, 0] + [0, 0, .12]); t, ang = gentle(t); X = S["LV"][LF].astype(float); g = un(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])); g *= np.where((g * S["LN"][LF].mean(1)).sum(1) < 0, -1, 1)[:, None]; t, turned = facing(t, q, g[a]); keep = np.clip((ang - 55) / 20, 0, 1) * .55; put("ao", np.maximum(AOT, keep), np.float16); put("nrm", t, np.float16); print("BAKE %-6s %d px, %.0f%% used, steep %.2f%%, turned to the front %.2f%%, tilt mean %.1f deg, %.0fs" % (sheet, n, core.mean() * 100, low.mean() * 100, turned * 100, np.degrees(np.arccos(np.clip(t[:, 2], -1, 1))).mean(), time.time() - t0), flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:] or ("Skin", "Arm", "Coat", "Kit", "Book", "Plain", "Tweed"): bake(a)
