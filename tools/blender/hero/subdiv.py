"""Sparse matrix that carries any per-vertex data from level 1 of the base body to level 3 (bilinear). Normal Python."""
import os, numpy as np
from scipy.sparse import coo_matrix, identity, vstack, save_npz
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "..", "..", "..", "hero", "work")
D = np.load(os.path.join(WORK, "base.npz"))


def split(F, n):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1)
    E, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.reshape(-1); m = len(F); ne = len(E)
    A = coo_matrix((np.full(2 * ne, .5), (np.repeat(np.arange(ne), 2), E.reshape(-1))), (ne, n))
    B = coo_matrix((np.full(4 * m, .25), (np.repeat(np.arange(m), 4), F.reshape(-1))), (m, n))
    S = vstack([identity(n), A, B]).tocsr()
    e0, e1, e2, e3 = (n + inv[i * m:(i + 1) * m] for i in range(4)); c = n + ne + np.arange(m)
    G = np.concatenate([np.stack(q, 1) for q in ((F[:, 0], e0, c, e3), (e0, F[:, 1], e1, c), (c, e1, F[:, 2], e2), (e3, c, e2, F[:, 3]))])
    return S, G


F1 = D["F1"].reshape(-1, 4); n = len(D["L1"])
S1, F2 = split(F1, n); S2, F3 = split(F2, S1.shape[0]); S = (S2 @ S1).tocsr()
P = S @ D["P1"].astype(np.float64)
d, i = cKDTree(P).query(D["P3"])
print("match", d.max(), len(np.unique(i)) == len(i), S.shape, len(D["P3"]))
save_npz(os.path.join(WORK, "S13.npz"), S[i].astype(np.float32))
