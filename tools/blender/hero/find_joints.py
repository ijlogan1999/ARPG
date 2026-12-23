"""Joint centres of the base body, measured from the mesh (left side, mirrored). Normal Python with scipy."""
import json, os
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "..", "..", "..", "hero", "work")
D = np.load(os.path.join(WORK, "base.npz"))
V3 = D["VF"] * 0.5 + (D["VM"] - [0, 0, 0.0393]) * 0.5
V = V3[D["L1"]]; F = D["F1"].reshape(-1, 4)
E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0)
w = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
G = coo_matrix((w, (E[:, 0], E[:, 1])), (len(V),) * 2).tocsr(); G = G + G.T
hand = np.where((V[:, 0] > 0.30) & (V[:, 2] < 0.92))[0]
# wrist: ring where the forearm is thinnest
arm = V[(V[:, 0] > 0.2) & (V[:, 2] < 1.32)]
c = V[hand]; print("hand box", c.min(0).round(3), c.max(0).round(3))
top = hand[np.argmax(V[hand, 2])]
dist = dijkstra(G, indices=top)
sub = np.zeros(len(V), bool); sub[hand] = True
nb = [[] for _ in range(len(V))]
for a, b in E: nb[a].append(b); nb[b].append(a)
tips = [i for i in hand if all(dist[i] >= dist[j] for j in nb[i]) and dist[i] > 0.16]
keep = []
for i in sorted(tips, key=lambda i: -dist[i]):
    if all(np.linalg.norm(V[i] - V[j]) > 0.012 for j in keep): keep.append(i)
print([(V[i].round(3).tolist(), round(float(dist[i]), 3)) for i in keep])
np.save(os.path.join(WORK, "tips.npy"), np.array(keep))
for i in keep[:6]:
    d = dijkstra(G, indices=i, limit=0.11)
    row = []
    for k in np.arange(0.004, 0.10, 0.004):
        m = np.where((d > k - 0.0025) & (d < k + 0.0025))[0]
        if len(m) < 3: continue
        p = V[m]; cc = p.mean(0); r = np.linalg.norm(p - cc, axis=1).mean()
        row.append((round(k * 1000), cc.round(4).tolist(), round(r * 1000, 1)))
    print("TIP", V[i].round(3)); [print("   ", *x) for x in row]
