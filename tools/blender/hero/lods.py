"""python lods.py [zones folder] [Zone ...]   -> <Zone>_LOD1.npz to _LOD3.npz next to every <Zone>_LOD0.npz

The lighter levels of every piece. A level may be as far from the real surface as one pixel is wide when it comes into view, and parts smaller than that are left out.
Points are only taken away, so layout and bone weights of the rest stay as they are and all levels use the same sheets. Only the direction of a corner is made new
where its old one belonged to an edge that is gone (shade).
"""
import json, os, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reduce import simplify, lengths, settle
WORK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work"))
# how far the surface may move, what is left at least, longest edge at the joints (times), smallest piece that stays, how much a face may turn
LEVEL = {1: (.0016, .30, 2.0, .007, .25), 2: (.0050, .09, 3.5, .024, .05), 3: (.0140, .02, 9.0, .060, -.2)}
RIM = {1: 2.0, 2: 6.0, 3: 16.0}  # open edges are kept closer: there one piece meets the next
FINER = {"Body_Head": .34, "Body_ArmR": .55, "Body_HandL": .55, "Bound_Glove": .55, "Bound_Boots": .55, "Plain_Shoes": .6, "Tweed_Oxfords": .6}  # faces and hands turn black in the wrong places first
OVER = [("Bound_Belt", ("cross", "crossend", "belt", "belttail"), "Bound_Coat", ("coat", "turnback")), ("Plain_Waist", ("brace0", "brace1", "bracetab"), "Plain_Shirt", ("pshirt",)), ("Tweed_Satchel", ("satstrap", "satband"), "Tweed_Jacket", ("jacket", "jcollar"))]


def pieces(F, W, n):
    """Number of the connected piece of every triangle."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    f = W[F]; e = np.concatenate([f[:, :2], f[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1][f[:, 0]]


def shade(E, lim=.72, same=.55):
    """A face that is left with the direction of a vanished edge turns black. Such corners get a point of their own, with the direction of the faces round it that look the same way."""
    V, F, N, W = E["V"].astype(float), E["F"].astype(np.int64), E["N"].astype(float), np.unique(E["weld"], return_inverse=True)[1].ravel(); c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = np.linalg.norm(c, axis=1); n = c / np.maximum(A, 1e-14)[:, None]
    bad = ((N[F] * n[:, None]).sum(2) < lim) & (A > 1e-12)[:, None]
    if not bad.any(): return E
    w = W[F].ravel(); o = np.argsort(w, kind="stable"); st = np.searchsorted(w[o], np.arange(w.max() + 2)); own = o // 3; fi, ci = np.nonzero(bad); M = np.zeros((len(fi), 3))
    for j, (f, k) in enumerate(zip(fi, ci)): q = W[F[f, k]]; g = own[st[q]:st[q + 1]]; g = g[n[g] @ n[f] > same]; M[j] = c[g].sum(0)
    M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-14); key = np.concatenate([F[fi, ci][:, None], np.round(M * 40).astype(np.int64)], 1); _u, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); src = F[fi, ci][i]; m = len(V); F = F.copy(); F[fi, ci] = m + inv.ravel()
    R = {a: np.concatenate([x, x[src]]) if getattr(x, "ndim", 0) and len(x) == m and a not in ("F", "part", "mat", "mats", "parts", "isls", "bones") else x for a, x in E.items()}; R["N"][m:] = M[i]; used, inv = np.unique(F, return_inverse=True); q = len(R["V"])
    R = {a: x[used] if getattr(x, "ndim", 0) and len(x) == q and a not in ("F", "part", "mat", "mats", "parts", "isls", "bones") else x for a, x in R.items()}; R["F"] = inv.reshape(-1, 3).astype(np.int32); return R


def level(D, k, skeleton, finer=1.0):
    tol, least, long_, small, flat = LEVEL[k]; tol *= finer; V, F, W = D["V"], D["F"], np.unique(D["weld"], return_inverse=True)[1]; ml = lengths(V, skeleton) * long_; key = D["part"].astype(np.int64) * 100 + D["mat"]; pc = pieces(F, W, W.max() + 1); keep = np.ones(len(F), bool)
    lo = np.full((pc.max() + 1, 3), 1e9); hi = -lo
    for j in range(3): np.minimum.at(lo, pc, V[F[:, j]]); np.maximum.at(hi, pc, V[F[:, j]])
    keep = np.linalg.norm(hi - lo, axis=1)[pc] >= small; out = []
    for q in np.unique(key[keep]): i = keep & (key == q); f = F[i]; r = simplify(V, f, W, D["UV0"].astype(float), None, int(len(f) * least), tol, 6 * k / 4096, None, flat, ml, RIM[k]); r = settle(V, r, D["N"], D["UV0"], gap=max(tol, .0004))[0]; out.append((r, np.full(len(r), q)))
    F2 = np.concatenate([a for a, _ in out]) if out else np.zeros((0, 3), int); q2 = np.concatenate([b for _, b in out]) if out else np.zeros(0, int); u, inv = np.unique(F2, return_inverse=True); E = {}
    for a, x in D.items():
        if a in ("F", "part", "mat"): continue
        E[a] = x[u] if getattr(x, "ndim", 0) and len(x) == len(V) and a not in ("mats", "parts", "isls", "bones") else x
    E.update(F=inv.reshape(-1, 3).astype(np.int32), part=(q2 // 100).astype(D["part"].dtype), mat=(q2 % 100).astype(D["mat"].dtype)); return shade(E)


def seated(Z, done):
    """Straps lie on the cloth at every distance."""
    from seat import seat, skirts
    for a, sp, b, cp in OVER:
        if not {a, b} <= set(done): continue
        for k in LEVEL:
            A, p = dict(np.load(os.path.join(Z, "%s_LOD%d.npz" % (a, k)), allow_pickle=True)), os.path.join(Z, "%s_LOD%d.npz" % (b, k)); B = dict(np.load(p, allow_pickle=True)); R = []
            for E, names in ((A, sp), (B, cp)):
                m = np.isin(E["part"], [j for j, q in enumerate(E["parts"]) if any(str(q) == n or (n in ("bracetab", "satstrap", "crossend") and str(q).startswith(n)) for n in names)]); W = np.unique(E["weld"], return_inverse=True)[1].ravel(); P = np.zeros((W.max() + 1, 3)); P[W] = E["V"]; R.append((P, W[E["F"][m]], W))
            if not len(R[0][1]) or not len(R[1][1]): continue
            X, first, left, far = seat(R[0][0], R[0][1], R[1][0], R[1][1], (.0016, .0022, .0035)[k - 1], (.013, .018, .030)[k - 1], 14, (.008, .012, .020)[k - 1]); B["V"] = (B["V"] + (X - R[1][0])[R[1][2]]).astype(B["V"].dtype); np.savez(p, **shade(B)); Y, *_ = skirts(R[0][0], R[0][1], X, R[1][1], .008 if "brace0" in sp else .004); A["V"] = (A["V"] + (Y - R[0][0])[R[0][2]]).astype(A["V"].dtype); np.savez(os.path.join(Z, "%s_LOD%d.npz" % (a, k)), **shade(A)); print("%-14s LOD%d on %-13s covered %5d of %6d > %4d" % (a, k, b, *first, left))


def zone(a):
    p, S = a; D = dict(np.load(p, allow_pickle=True)); n = [len(D["F"])]; t = time.time(); D.update({q: D.pop(q + "0") for q in ("F", "mat", "part") if q + "0" in D})  # also the cloth under the lapels
    for k in LEVEL: E = level(D, k, S, FINER.get(os.path.basename(p)[:-9], 1.0)); np.savez(p.replace("_LOD0", "_LOD%d" % k), **E); n.append(len(E["F"]))
    return os.path.basename(p)[:-9], n, time.time() - t


if __name__ == "__main__":
    A = sys.argv[1:]; Z = A.pop(0) if A and os.path.isdir(A[0]) else os.path.join(WORK, "zones"); S = json.load(open(os.path.join(WORK, "rig", "skeleton.json"))); S = S if isinstance(S, list) else S["bones"]
    J = [(os.path.join(Z, f), S) for f in sorted(os.listdir(Z)) if f.endswith("_LOD0.npz") and f[:-9] not in ("Body_Hair", "Body_Eyes") and (not A or f[:-9] in A)]; T = {}  # hair brings its own lighter versions, the eyes stay as they are
    with ProcessPoolExecutor(8) as ex:
        for z, n, s in ex.map(zone, sorted(J, key=lambda j: -os.path.getsize(j[0]))): T[z] = n; print("%-16s" % z + " ".join("%6d" % q for q in n) + "  %4.0fs" % s, flush=True)
    seated(Z, T)
    from zones import LOOKS
    for a, zs in LOOKS.items():
        if all(z in T for z in zs): print("%-16s" % a + " ".join("%6d" % sum(T[z][k] for z in zs) for k in range(4)))
