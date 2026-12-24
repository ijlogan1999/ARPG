"""Which faces of the base body are ever seen, and where its skin is cut open for the texture.  python unwrap_prep.py  -> hero/work/game/unwrap_in.npz"""
import os, sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import rig, figure as f, tailor as T
OUT = os.path.join(T.WORK, "game"); D = np.load(os.path.join(T.WORK, "base.npz")); b, J, Tp = f.rest("L0")
S0, F0, UV0 = D["S0"], D["F0"], D["UV0"]; st = np.append(0, np.cumsum(S0)); nf = len(S0); own = np.repeat(np.arange(nf), S0); V = b.V; Vs = D["VF"][D["L0"]]  # V: her body, Vs: the symmetric original
c = np.zeros((nf, 3)); np.add.at(c, own, V[F0]); c /= S0[:, None]; see = np.zeros(nf, bool)
for n in ("hero_a", "hero_under", "hero_tweed"): see |= cKDTree(np.load(os.path.join(f.FIG, n + ".npz"))["body|V"]).query(c)[0] < .009  # what any of her clothes leaves open
bone = lambda *n: np.bincount(own, b.bone(n)[F0], nf) / S0
if os.path.exists(os.path.join(OUT, "unwrap.npz")):  # exactly: a face is seen if one of its fine faces is
    o3 = np.load(os.path.join(OUT, "unwrap.npz"))["own3"]; b3 = f.rest("L3")[0]
    for n in ("hero_a", "hero_under", "hero_tweed"): k = cKDTree(np.load(os.path.join(f.FIG, n + ".npz"))["body|V"]).query(b3.V, distance_upper_bound=.0025, workers=-1)[0] < .0025; see[np.unique(o3[k[b3.F].all(1)])] = True
e, w, a_ = J["RightLowerArm"], J["RightHand"], J["RightUpperArm"]; up = (a_ - e) / np.linalg.norm(a_ - e); see &= ~((bone("RightUpperArm", "RightShoulder") > .5) & ((c - e) @ up > .125) & (c[:, 0] < -.150))  # the rest is inside the rolled sleeve
e, w = J["LeftLowerArm"], J["LeftHand"]; ax = (w - e) / np.linalg.norm(w - e); see |= (bone("LeftLowerArm", "LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle") > .5) & ((c - w) @ ax > -.095)
nxt = np.concatenate([np.arange(1, len(F0)), [0]]); nxt[st[1:] - 1] = st[:-1]; A, B = F0, F0[nxt]; key = np.sort(np.stack([A, B], 1), 1); o = np.lexsort((key[:, 1], key[:, 0])); k = key[o]; same = (k[1:] == k[:-1]).all(1); i, j = o[:-1][same], o[1:][same]  # i, j: the two corners (edges) that meet
def ring(m, it):
    for _ in range(it): q = m[own[i]] | m[own[j]]; m = m.copy(); m[own[i][q]] = True; m[own[j][q]] = True
    return m
see = ring(see, 1); u = lambda a, b_: np.linalg.norm(UV0[a] - UV0[b_], axis=1) < 1e-5; flip = A[i] != A[j]; whole = np.where(flip, u(i, nxt[j]) & u(nxt[i], j), u(i, j) & u(nxt[i], nxt[j]))
isl = connected_components(coo_matrix((np.ones(whole.sum()), (own[i][whole], own[j][whole])), (nf, nf)), False)[1]
on = see[own[i]] & see[own[j]]; comp = connected_components(coo_matrix((np.ones(on.sum()), (own[i][on], own[j][on])), (nf, nf)), False)[1]; ids, cnt = np.unique(comp[see], return_counts=True); print("seen components", [(int(q), int(n), c[(comp == q) & see].mean(0).round(2).tolist()) for q, n in zip(ids, cnt) if n > 20])
fr = rig.frames(J, Tp); fn = np.zeros((nf, 3)); np.add.at(fn, own, b.N[F0]); fn /= np.linalg.norm(fn, axis=1)[:, None]
for q in np.unique(isl[see]): m = (isl == q) & see; print("island", int(q), int(m.sum()), "of", int((isl == q).sum()), "centre", c[m].mean(0).round(3).tolist(), "normal", fn[m].mean(0).round(2).tolist())
# seams: one at the back of the head, round the ears, at the lid and lip edges, under the arm, along the sides of the hand. Nothing across the face or the wrist
hd = lambda q: (fn[isl == q].mean(0) @ (-fr["RightHand"][:, 2] if q < 25 else -fr["LeftHand"][:, 2])) > 0
back = {q for q in (18, 19, 37, 38) if hd(q)}; print("backs of the hands", back); p, q = isl[own[i]], isl[own[j]]; lo, hi = np.minimum(p, q), np.maximum(p, q); is_ = lambda *pairs: np.any([(lo == min(x)) & (hi == max(x)) for x in pairs], 0)
mid = (Vs[A[i]] + Vs[B[i]]) / 2; seam = ~whole; seam &= ~(is_((4, 25), (5, 26)) & (mid[:, 1] < .035 + Vs[:, 1][np.abs(Vs[:, 2] - Vs[:, 2].max()) < .004].mean())); seam &= ~is_((6, 9), (7, 27), (4, 5), (25, 26), (4, 8), (25, 28), (11, 20), (30, 39), *[(20 if k < 25 else 39, k) for k in back])
print("seam edges", int((seam & on).sum()), "crown y", Vs[:, 1][np.abs(Vs[:, 2] - Vs[:, 2].max()) < .004].mean())
np.savez(os.path.join(OUT, "unwrap_in.npz"), V=V, Vs=Vs, F=F0, S=S0, see=see, comp=comp, isl=isl, seam=np.stack([A[i], B[i]], 1)[seam & on])
