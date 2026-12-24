"""python lods.py [zones folder] [Zone ...]   -> <Zone>_LOD1.npz to _LOD3.npz next to every <Zone>_LOD0.npz

The lighter levels of every piece. A level may be as far from the real surface as one pixel is wide when it comes into view, and parts smaller than that are left out.
Points are only taken away, so layout, normals and bone weights of the rest stay as they are and all levels use the same sheets.
"""
import json, os, sys, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reduce import simplify, lengths
WORK = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../hero/work"))
# how far the surface may move, what is left at least, longest edge at the joints (times), smallest piece that stays, how much a face may turn
LEVEL = {1: (.0016, .30, 2.0, .007, .25), 2: (.0050, .09, 3.5, .024, .05), 3: (.0140, .02, 9.0, .060, -.2)}


def pieces(F, W, n):
    """Number of the connected piece of every triangle."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    f = W[F]; e = np.concatenate([f[:, :2], f[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False)[1][f[:, 0]]


def level(D, k, skeleton):
    tol, least, long_, small, flat = LEVEL[k]; V, F, W = D["V"], D["F"], np.unique(D["weld"], return_inverse=True)[1]; ml = lengths(V, skeleton) * long_; key = D["part"].astype(np.int64) * 100 + D["mat"]; pc = pieces(F, W, W.max() + 1); keep = np.ones(len(F), bool)
    lo = np.full((pc.max() + 1, 3), 1e9); hi = -lo
    for j in range(3): np.minimum.at(lo, pc, V[F[:, j]]); np.maximum.at(hi, pc, V[F[:, j]])
    keep = np.linalg.norm(hi - lo, axis=1)[pc] >= small; out = []
    for q in np.unique(key[keep]): i = keep & (key == q); f = F[i]; r = simplify(V, f, W, D["UV0"].astype(float), None, int(len(f) * least), tol, 6 * k / 4096, None, flat, ml); out.append((r, np.full(len(r), q)))
    F2 = np.concatenate([a for a, _ in out]) if out else np.zeros((0, 3), int); q2 = np.concatenate([b for _, b in out]) if out else np.zeros(0, int); u, inv = np.unique(F2, return_inverse=True); E = {}
    for a, x in D.items():
        if a in ("F", "part", "mat"): continue
        E[a] = x[u] if getattr(x, "ndim", 0) and len(x) == len(V) and a not in ("mats", "parts", "isls", "bones") else x
    E.update(F=inv.reshape(-1, 3).astype(np.int32), part=(q2 // 100).astype(D["part"].dtype), mat=(q2 % 100).astype(D["mat"].dtype)); return E


def zone(a):
    p, S = a; D = dict(np.load(p, allow_pickle=True)); n = [len(D["F"])]; t = time.time()
    for k in LEVEL: E = level(D, k, S); np.savez(p.replace("_LOD0", "_LOD%d" % k), **E); n.append(len(E["F"]))
    return os.path.basename(p)[:-9], n, time.time() - t


if __name__ == "__main__":
    A = sys.argv[1:]; Z = A.pop(0) if A and os.path.isdir(A[0]) else os.path.join(WORK, "zones"); S = json.load(open(os.path.join(WORK, "rig", "skeleton.json"))); S = S if isinstance(S, list) else S["bones"]
    J = [(os.path.join(Z, f), S) for f in sorted(os.listdir(Z)) if f.endswith("_LOD0.npz") and f[:-9] not in ("Body_Hair", "Body_Eyes") and (not A or f[:-9] in A)]; T = {}  # hair brings its own lighter versions, the eyes stay as they are
    with ProcessPoolExecutor(8) as ex:
        for z, n, s in ex.map(zone, sorted(J, key=lambda j: -os.path.getsize(j[0]))): T[z] = n; print("%-16s" % z + " ".join("%6d" % q for q in n) + "  %4.0fs" % s, flush=True)
    from zones import LOOKS
    for a, zs in LOOKS.items():
        if all(z in T for z in zs): print("%-16s" % a + " ".join("%6d" % sum(T[z][k] for z in zs) for k in range(4)))
