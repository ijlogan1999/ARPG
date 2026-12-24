"""What the parts of the three looks are made of: numbers for game.py. One entry only where the default does not fit."""
import os, sys, time, json
import numpy as np
from scipy.spatial import cKDTree
import rig, tailor as T, figure as f, hero, gear, game
from game import Kit, Mesh, Sheet, convert, save, normals, low, OUT, un

SOLE = dict(kind="prism", tol=.0014)
neck = lambda c: (np.abs(c[:, 0]) < .10) & (c[:, 2] > np.where(c[:, 1] > 0, 1.43, 1.385))  # where one looks into the open collar
SPEC = dict(
    bthreads=dict(rows=3),
    coat={}, lapelLeft=dict(tol=.0011, inner=lambda c: c[:, 2] > 1.48), lapelRight=dict(tol=.0011, inner=lambda c: c[:, 2] < 1.50), turnback=dict(tol=.0010, both=True, idens=.6), gusset=dict(rim=False, tol=.0018), cuff=dict(tol=.0010, ups=1, probe=(6, 11)), flapLeft=dict(tol=.0008), flapRight=dict(tol=.0008), epauletteLeft=dict(tol=.0010, both=True), epauletteRight=dict(tol=.0010, both=True), stand=dict(tol=.0014, inner=lambda c: np.abs(c[:, 0]) < .05),
    bands=dict(kind="tube", ring=7, tol=.0009, ups=2), lacing=dict(ring=3, rows=3), whip=dict(ring=3, rows=5), buttons=dict(rings=4, ring=12),
    shirt=dict(tol=.0020), scollar=dict(tol=.0008, both=True), rsleeve=dict(tol=.0020, ups=1), garter=dict(ring=4, tol=.0009), waistband=dict(tol=.0010, ups=1, probe=(3, 4)), bandend=dict(tol=.0008),
    calfR=dict(tol=.0014, ups=1), spine=dict(tol=.0012, both=True, idens=.7), shoeL=dict(tol=.0004, ups=1, own=True, both=True, idens=.6), shoepinL=dict(ring=8, rings=3), stumps=dict(ring=7, tol=.0007), stubs=dict(rim=False, tol=.0030, ups=1, lo=(2, 1)), pages=dict(rim=False, tol=.0016, ups=1), slips=dict(rim=False, tol=.0006, ups=1), leaf=dict(rim=False, tol=.0012, ups=1), wrap=dict(tol=.0030, ups=1, cut=-8, inner=lambda c: ((c[:, 1] < -.080) & (c[:, 2] < 1.01)) | (c[:, 2] < .785) | ((c[:, 1] < -.045) & (c[:, 2] < .840)) | ((c[:, 1] < 0) & (c[:, 2] > .92) & (c[:, 2] < 1.01))),
    whipping=dict(share=1, ring=4, tol=.0009), bookchain=dict(share=1, ring=4, rows=7), swag=dict(share=1, ring=5, rows=8), cuffbuttons=dict(ring=10),
    belt=dict(tol=.0009, ups=1), belttail=dict(tol=.0008), buckle=dict(ring=6, tol=.0009), prongs=dict(ring=5, tol=.0008), keeper=dict(tol=.0010), chainring=dict(ring=6, rows=18), deeloop=dict(tol=.0010), cross=dict(tol=.0011, both=True, idens=.6), crossend=dict(tol=.0008, both=True), dees=dict(ring=5, tol=.0009, share=1), studs=dict(ring=8, rings=3), frog=dict(tol=.0010, both=True), frogstrap=dict(tol=.0010, both=True), frogrivets=dict(ring=8, rings=3), turnL=dict(tol=.0008, ups=1, own=-1), turnR=dict(tol=.0008, ups=1, own=True), welt=dict(tol=.0014, ups=1, both=True, idens=.7), lcuff=dict(tol=.0008, ups=1), lcuffb=dict(ring=10), sbuttons=dict(ring=10, share=1),
    LeftLaces=dict(ring=3, rows=0, tol=.0012), RightLaces=dict(ring=3, rows=0, tol=.0012), LeftOxLaces=dict(ring=6, rows=0, tol=.0006), RightOxLaces=dict(ring=6, rows=0, tol=.0006),
    LeftSole0=SOLE, RightSole0=SOLE, LeftSole1=SOLE, RightSole1=SOLE, LeftOxSole0=SOLE, RightOxSole0=SOLE, LeftOxSole1=SOLE, RightOxSole1=SOLE, LeftBoot=dict(tol=.0013), RightBoot=dict(tol=.0013), LeftOxford=dict(tol=.0013), RightOxford=dict(tol=.0013),
    LeftSock=dict(tol=.0016, rim=False, ups=1), RightSock=dict(tol=.0016, rim=False, ups=1), turnupLeft=dict(tol=.0009, ups=1, probe=(4, 9)), turnupRight=dict(tol=.0009, ups=1, probe=(4, 9)), jturn=dict(tol=.0009, ups=1, probe=(4, 9)), jseam=dict(tol=.0008, ups=1, own=1), jtuck=dict(tol=.0009, ups=1), tendons=dict(kind="tube", ring=6, tol=.0007, cap=False), armstitch=dict(ring=3, rows=0, tol=.0006),
    jlapelLeft=dict(tol=.0008, ups=1, both=True), jlapelRight=dict(tol=.0008, ups=1, both=True), jcollar=dict(tol=.0008, inner=lambda c: c[:, 1] < .035), jpocketLeft=dict(tol=.0014, ups=1), jpocketRight=dict(tol=.0014, ups=1), jflapLeft=dict(tol=.0010, ups=1), jflapRight=dict(tol=.0010, ups=1), jbreast=dict(tol=.0010), jelbow=dict(tol=.0008, ups=1), jlining=dict(rim=False, tol=.0010, ups=1), tieknot=dict(kind="tube", ring=10, tol=.0008, ups=2),
    satchel=dict(kind="prism", tol=.0016), satflap=dict(tol=.0010, both=True), satband=dict(tol=.0010), satrings=dict(ring=5, rows=14, share=1), satbuckle=dict(ring=5, tol=.0008), pen=dict(ring=8, tol=.0003), satstrap=dict(tol=.0010, both=True), sattab=dict(tol=.0010, both=True, idens=1.0))
SPEC["satstrap-"] = SPEC["satstrap"]; SPEC["satbuckle-"] = SPEC["satbuckle"]; SPEC["sattab-"] = SPEC["sattab"]


def grids_culled(K, name, cul, t, spec, L, H):
    """The two shirt fronts after cull(): the same grids, with the hidden faces left out."""
    F, go, V = cul
    for i, cr, cc, rest in game.grids(V, F): g = go[i]; kp = ~(g[:-1, :-1] & g[1:, :-1] & g[1:, 1:] & g[:-1, 1:]); K.grid(name, V[i], t, L, H, keep=kp, **spec)


# ------------------------------------------------------------------------------------------------ her own body
def bodyparts(K, Vf):
    """Head, right arm and left hand from the levels of the base body. Vf: every point of the finest level, already hers."""
    B = np.load(os.path.join(T.WORK, "base.npz")); U = np.load(os.path.join(OUT, "unwrap.npz")); see, S0 = U["see0"], B["S0"]; st = np.append(0, np.cumsum(S0)); F0 = B["F0"]; n0 = len(S0); c = np.zeros((n0, 3)); own0 = np.repeat(np.arange(n0), S0); V0 = Vf[B["L0"]]; np.add.at(c, own0, V0[F0]); c /= S0[:, None]
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    nx = np.arange(len(F0)) + 1; nx[st[1:] - 1] = st[:-1]; k = np.sort(np.stack([F0, F0[nx]], 1), 1); o = np.lexsort((k[:, 1], k[:, 0])); q = k[o]; m = (q[1:] == q[:-1]).all(1); i, j = o[:-1][m], o[1:][m]; uv = U["UV0"]; near = lambda a, b: np.abs(uv[a] - uv[b]).max(1) < 1e-5; same = F0[i] != F0[j]; joined = np.where(same, near(i, nx[j]) & near(nx[i], j), near(i, j) & near(nx[i], nx[j])) & see[own0[i]] & see[own0[j]]
    isl = cc(coo_matrix((np.ones(joined.sum()), (own0[i][joined], own0[j][joined])), (n0, n0)), False)[1]; on = see[own0[i]] & see[own0[j]]; comp = cc(coo_matrix((np.ones(on.sum()), (own0[i][on], own0[j][on])), (n0, n0)), False)[1]
    fb = K.fine; P3 = fb.F; NV = normals(Vf, np.asarray(P3), np.arange(len(Vf))); L = {l: (P3 if l == 3 else B["L%d" % l][B["F%d" % l].reshape(-1, 4)]) for l in (1, 2, 3)}; ids, cn = np.unique(comp[see], return_counts=True); big = ids[cn > 100]; names = {}
    for q in big: x = c[(comp == q) & see].mean(0); names["head" if x[2] > 1.5 else "arm" if x[0] < 0 else "lhand"] = q
    print("body", {k: int(((comp == v) & see).sum()) for k, v in names.items()}); J = rig_joints(); e, w = J["RightLowerArm"], J["RightHand"]; ax = un(w - e); ln = np.linalg.norm(w - e); A = np.array([0, -1.0, 0]); A = un(A - ax * (A @ ax)); Bx = np.cross(ax, A); holes = [e + ax * t * ln + (np.cos(p) * A + np.sin(p) * Bx) * .030 for t, p, *_ in hero.Hero.HOLES]
    for part, dens in (("head", 1.25), ("arm", 1.0), ("lhand", 1.0)):
        q = names[part]; fs = (comp == q) & see; M = {}; key = {}
        for z in np.unique(isl[fs]): key[z] = K.island("%s.%d" % (part, z), dens)
        def level(l, pick):
            fa = np.nonzero(pick)[0]
            if l < 3: return L[l][fa], U["UV%d" % l][fa].astype(float), isl[U["own%d" % l][fa]]
            ch = np.nonzero(pick[fb.par])[0]; u4 = U["UV3"][fb.par[ch]].astype(float); a, b = fb.pc[ch][..., :1], fb.pc[ch][..., 1:]; u4 = u4[:, None, 0] * (1 - a) * (1 - b) + u4[:, None, 1] * a * (1 - b) + u4[:, None, 2] * a * b + u4[:, None, 3] * (1 - a) * b; return L[3][ch], u4, isl[U["own3"][fb.par[ch]]]
        def emit(M, Fv, uv_, ii, V):
            Fv = np.asarray(Fv); k3 = np.concatenate([Fv.reshape(-1, 1).astype(np.float64), np.round(uv_.reshape(-1, 2) * sc[ii].repeat(4)[:, None], 6)], 1); u_, inv = np.unique(k3, axis=0, return_inverse=True); inv = inv.ravel(); v = u_[:, 0].astype(int); W = np.unique(v, return_inverse=True)[1]; I = np.zeros(len(u_), int); I[inv] = np.array([key[z] for z in ii]).repeat(4) if len(ii) < 50 else np.vectorize(key.get)(ii).repeat(4); F = inv.reshape(-1, 4); X = V[v]; M.add(X, NV[v], u_[:, 1:], I, F, W)
        sc = np.ones(n0); F3, U3, I3 = level(3, fs[U["own3"]]); P = Vf[F3]; a3 = np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1) / 2; D1, D2 = U3[:, 2] - U3[:, 0], U3[:, 3] - U3[:, 1]; a2 = np.abs(D1[:, 0] * D2[:, 1] - D1[:, 1] * D2[:, 0]) / 2
        for z in np.unique(isl[fs]): m = I3 == z; sc[z] = np.sqrt(a3[m].sum() / a2[m].sum())
        Lo, Hi = Mesh(), Mesh(); emit(Hi, F3, U3, I3, Vf)
        if part == "head": F, uv_ = F0, U["UV0"]; f4 = np.nonzero(fs)[0]; Q = np.stack([np.where(k < S0[f4], st[f4] + np.minimum(k, S0[f4] - 1), st[f4] + S0[f4] - 1) for k in range(4)], 1)
        if part == "head":  # lids, bags under the eyes, nostrils, lips and ears one level finer: there the coarse faces cut the folds away
            x = c[f4]; fine_ = np.zeros(len(f4), bool)
            for s_ in (1, -1): fine_ |= (((x - J["LeftEye" if s_ > 0 else "RightEye"] - [0, 0, .0070]) / [.0265, .05, .0250]) ** 2).sum(1) < 1; fine_ |= (((x - [.0665 * s_, -.040, 1.722]) / [.022, .034, .044]) ** 2).sum(1) < 1
            fine_ |= (((x - [0, -.150, 1.672]) / [.031, .05, .0130]) ** 2).sum(1) < 1; fine_ |= (((x - [0, -.155, 1.702]) / [.021, .04, .0125]) ** 2).sum(1) < 1
            A1 = level(1, np.isin(U["own1"], f4[fine_])); A0 = conform((B["L0"][F0[Q]][~fine_], U["UV0"][Q][~fine_].astype(float), isl[f4][~fine_]), A1[0], Vf); print("head: faces per level", len(A0[0]), len(A1[0]))
            for p in (A0, A1): emit(Lo, *p, Vf)
        else:
            f1 = fs[U["own1"]]; polys = [level(1, f1)]
            if part == "arm":  # finer and finer towards the holes; the coarse faces beside a finer one take its middle points in, so nothing gapes
                def oval(Q, g):  # inside the oval of a hole, g wider
                    x = Vf0[Q].mean(1); t_ = (x - e) @ ax / ln; r_ = x - e - ax * (t_ * ln)[:, None]; rr = np.linalg.norm(r_, axis=1); ph = np.arctan2(r_ @ Bx, r_ @ A); o_ = np.zeros(len(Q), bool)
                    for t0, p0, la, lb, tilt in hero.Hero.HOLES: du = (t_ - t0) * ln; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * rr; q_ = np.radians(tilt); x_, y_ = du * np.cos(q_) + dv * np.sin(q_), -du * np.sin(q_) + dv * np.cos(q_); o_ |= ((x_ / (la + g)) ** 2 + (y_ / (lb + g)) ** 2 < 1) & (rr < .07) & (t_ > 0) & (t_ < 1)
                    return o_
                Vf0 = f.rest("L3")[0].V; n2 = np.nonzero(f1)[0][oval(L[1][f1], .0125)]; k1 = f1.copy(); k1[n2] = False; nv_ = len(B["VF"]); o2 = parents(L[1], L[2], B["L1"], nv_); o3 = parents(L[2], B["F"], B["L2"], nv_)
                k2 = np.isin(o2, n2); n3 = np.nonzero(k2)[0][oval(L[2][k2], .0030)]; k2[n3] = False; k3 = np.isin(o3, n3); L3 = B["F"]; A1, A2 = level(1, k1), level(2, k2); f3 = np.nonzero(k3)[0]; A3 = (L3[f3], U["UV3"][f3].astype(float), isl[U["own3"][f3]]); polys = [conform(A1, A2[0], Vf), conform(A2, A3[0], Vf), A3]; print("arm: faces per level", [len(p[0]) for p in polys])
            for p in polys: emit(Lo, *p, Vf)
        K.close(part, Lo, Hi)
        if part == "arm": K.lo[part] = lookin(K.lo[part], e, ax, ln, A, Bx)


def peek(V, F, i, n, rays=160):
    """Which of the faces i show their back to somebody outside. From just behind each of them rays go out all round; one that meets no skin has found the open air. The open end under the sleeve gets a lid first."""
    T3 = F if F.shape[1] == 3 else np.concatenate([F[:, :3], F[:, [0, 2, 3]]]); key = np.unique(np.round(V / 2e-6).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); G = key[T3]; e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]); _u, k, c = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True); X = np.zeros((key.max() + 1, 3)); X[key] = V; rim = e[k[c == 1]]; X = X.astype(np.float64)
    Q = np.concatenate([V[T3], np.stack([X[rim[:, 0]], X[rim[:, 1]], np.broadcast_to(X[rim].mean((0, 1)), (len(rim), 3))], 1)]); a, e1, e2 = Q[:, 0], Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]; C = Q.mean(1); rad = np.linalg.norm(Q - C[:, None], axis=2).max(1); g = np.random.default_rng(5).normal(size=(rays, 3)); g /= np.linalg.norm(g, axis=1)[:, None]; o = np.zeros(len(i), bool)
    for j, f_ in enumerate(i):
        m = n[f_]; q = V[F[f_]].mean(0) - 2e-5 * m; d = g[g @ m < -.08]; v = C - q; L = np.linalg.norm(v, axis=1); cs = np.where(rad >= L * .999, -2, np.sqrt(np.maximum(1 - (rad / np.maximum(L, 1e-9)) ** 2, 0))); r_, t_ = np.nonzero(d @ (v / np.maximum(L, 1e-9)[:, None]).T > cs - 1e-6)
        h = np.cross(d[r_], e2[t_]); det = (e1[t_] * h).sum(1); ok = np.abs(det) > 1e-14; det = np.where(ok, det, 1); s = q - a[t_]; u = (s * h).sum(1) / det; z = np.cross(s, e1[t_]); w = (d[r_] * z).sum(1) / det; t = (e2[t_] * z).sum(1) / det; hit = ok & (u >= -1e-5) & (w >= -1e-5) & (u + w <= 1 + 1e-5) & (t > 0); free = np.ones(len(d), bool); free[r_[hit]] = False; o[j] = free.any()
    return o


def lookin(D, e, ax, ln, A, Bx):
    """In the holes of the arm the floor folds under the edge here and there: such faces get a second one that looks the other way. X marks the copies, nothing is baked from them."""
    V, F = D["V"], D["F"]; c = V[F].mean(1); n = un(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])); t = (c - e) @ ax / ln; r = c - e - ax * (t * ln)[:, None]; rr = np.linalg.norm(r, axis=1); ph = np.arctan2(r @ Bx, r @ A); bad = np.zeros(len(F), bool)
    for t0, p0, la, lb, tilt in hero.Hero.HOLES: o = np.cos(p0) * A + np.sin(p0) * Bx; du = (t - t0) * ln; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * .030; q_ = np.radians(tilt); x, y = du * np.cos(q_) + dv * np.sin(q_), -du * np.sin(q_) + dv * np.cos(q_); bad |= ((x / (la + .004)) ** 2 + (y / (lb + .012)) ** 2 < 1) & (n @ o < .12) & (r @ o > -.006) & (rr < .06)
    j = np.nonzero(bad)[0]; bad[j] = peek(V, F, j, n)
    if not bad.any(): return D
    u = np.unique(F[bad]); m = np.full(len(V), -1); m[u] = len(V) + np.arange(len(u)); F = np.concatenate([F, m[F[bad]][:, ::-1]]); o = {k: np.concatenate([D[k], D[k][u]]) for k in "VUI"}; o["N"] = np.concatenate([D["N"], -D["N"][u]]); o["W"] = np.concatenate([D["W"], D["W"].max() + 1 + np.arange(len(u))]); o["F"] = F; o["X"] = np.arange(len(F)) >= len(D["F"]); print("arm: seen from behind", int(bad.sum()), "of", len(D["F"])); return o


def parents(C, F, vc, n):
    """Coarse face of every fine face. C, F: quads of a level and of the next finer one, vc: the points of the coarse level. Every fine face has one corner that is a coarse point; opposite lies the middle of the coarse face."""
    is_ = np.zeros(n, bool); is_[vc] = True; m = is_[F]; assert (m.sum(1) == 1).all(); k = m.argmax(1); a = np.arange(len(F)); own, mid = F[a, k], F[a, (k + 2) % 4]; o = np.argsort(mid, kind="stable"); assert (mid[o].reshape(-1, 4) == mid[o].reshape(-1, 4)[:, :1]).all()
    d = {tuple(q): i for i, q in enumerate(np.sort(C, 1).tolist())}; p = np.empty(len(F), int); p[o] = np.repeat([d[tuple(q)] for q in np.sort(own[o].reshape(-1, 4), 1).tolist()], 4); return p


def conform(A, fine, V):
    """Quads next to a finer mesh, cut into triangles so that they use the finer mesh's points on the common edges."""
    Q, uv, ii = A; nb = {}; fine = np.asarray(fine); E = np.unique(np.sort(np.concatenate([fine[:, [a, (a + 1) % 4]] for a in range(4)]), 1), axis=0)
    for a, b in E.tolist(): nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
    F_, U_, I_ = [], [], []; plain = np.ones(len(Q), bool)
    for q in np.nonzero(np.isin(Q, np.fromiter(nb, int)).sum(1) >= 2)[0]:
        P, W, hit = [], [], None
        for k in range(4):
            a, b = int(Q[q, k]), int(Q[q, (k + 1) % 4]); P.append(a); W.append(uv[q, k]); m = [x for x in nb.get(a, set()) & nb.get(b, set())]
            if m: x = min(m, key=lambda z: np.linalg.norm(V[z] - (V[a] + V[b]) / 2)); hit = len(P) if hit is None else hit; P.append(x); W.append((uv[q, k] + uv[q, (k + 1) % 4]) / 2)
        if hit is None: continue
        plain[q] = False; P, W = P[hit:] + P[:hit], W[hit:] + W[:hit]
        for k in range(1, len(P) - 1): F_.append([P[0], P[k], P[k + 1], P[k + 1]]); U_.append([W[0], W[k], W[k + 1], W[k + 1]]); I_.append(ii[q])
    if not F_: return A
    return np.concatenate([Q[plain], np.array(F_)]), np.concatenate([uv[plain], np.array(U_)]), np.concatenate([ii[plain], np.array(I_)])


def rig_joints(): return f.rest("L2")[1]


MEND = (((-.4520, -.0715, .9515), .0070, 40), ((-.4590, -.0768, .9418), .0100, 70), ((-.5080, -.0650, .8880), .0060, 40), ((.0650, -.0530, 1.7012), .0105, 40))


def mend(V, F):
    """Pits too small and too deep for the relief: the heel of the right palm, the furrow under the ear lobe. The skin is drawn smooth there."""
    from sculpt import Mesh as M; V = V.copy(); F = np.asarray(F)
    for c, r, it in MEND:
        d = np.linalg.norm(V - c, axis=1); fs = np.nonzero((d < r * 1.6)[F].all(1))[0]; u, inv = np.unique(F[fs], return_inverse=True); m = M(V[u], inv.reshape(-1, 4)); rim = np.bincount(m.E.ravel(), minlength=len(u)) < 4; w = np.clip(1 - (d[u] / r) ** 2, 0, 1) ** .5 * ~rim; m.smooth(w, it); print("mended", c, len(u), "points, by up to %.1f mm" % (1000 * np.linalg.norm(m.V - V[u], axis=1).max())); V[u] = m.V
    return V


def glove(K, h):
    """The glove: hand from the layout of her own hand, cuff as a strip. The light version is made by Blender (decimate) later."""
    V, F, *_ = h.P["glove"]; V = np.asarray(V, float); F = np.asarray(F); U = np.load(os.path.join(OUT, "unwrap.npz")); nf = len(h.glovef); uv = U["UV2"][h.glovef].astype(float); P = V[F[:nf]]; a3 = np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1).sum(); D1, D2 = uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1]; a2_ = np.abs(D1[:, 0] * D2[:, 1] - D1[:, 1] * D2[:, 0]).sum(); uv *= np.sqrt(a3 / a2_); L, H = Mesh(), Mesh(); W_ = np.arange(len(V)); Nn = normals(V, F, W_)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    k = np.concatenate([F[:nf].reshape(-1, 1).astype(float), np.round(uv.reshape(-1, 2), 6)], 1); u, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel().reshape(-1, 4); lab = cc(coo_matrix((np.ones(3 * nf), (np.repeat(inv[:, 0], 3), inv[:, 1:].ravel())), (len(u), len(u))), False)[1]; ids = {z: K.island("glove.%d" % z, 1.0) for z in np.unique(lab)}; v = u[:, 0].astype(int); I = np.vectorize(ids.get)(lab)
    rest = F[nf:]; n = (len(rest)) // ((len(rest)) // max(1, len(np.unique(rest)) - 0)) if 0 else None; n = int(np.abs(np.diff(np.sort(np.unique(rest)))).size); rows = []; r = rest; m = next(z for z in range(20, 400) if len(rest) % z == 0 and len(np.unique(rest[:z])) == 2 * z); nr = len(rest) // m; q0 = rest[:m]; nxt = {}
    side = np.isin(q0, F[:nf]); a = [q[s] for q, s in zip(q0, side)]; first = np.array([q0[i][0] if side[i][0] and side[i][1] else q0[i][3] for i in range(m)]); G = [first]
    for z in range(nr): qz = rest[z * m:(z + 1) * m]; G.append(np.array([qz[i][3] if qz[i][0] == G[-1][i] else qz[i][0] for i in range(m)]))
    G = np.array(G); X = V[G]; X1 = np.concatenate([X, X[:, :1]], 1); Pc = T.flatten(X1); Ic = K.island("glove.cuff", 1.0); W2 = np.concatenate([G, G[:, :1]], 1).ravel(); Q = T.grid_faces(*X1.shape[:2]); nn = np.cross(X1.reshape(-1, 3)[Q[:, 2]] - X1.reshape(-1, 3)[Q[:, 0]], X1.reshape(-1, 3)[Q[:, 3]] - X1.reshape(-1, 3)[Q[:, 1]]); Q = Q if (nn * Nn[W2[Q[:, 0]]]).sum() > 0 else Q[:, ::-1]
    VV, NN, UU, II, WW, FF = np.concatenate([V[v], V[W2]]), np.concatenate([Nn[v], Nn[W2]]), np.concatenate([u[:, 1:], Pc.reshape(-1, 2)]), np.concatenate([I, np.full(len(W2), Ic)]), np.concatenate([v, W2]), np.concatenate([inv, Q + len(v)]); H.add(VV, NN, UU, II, FF, WW)
    B = np.load(os.path.join(T.WORK, "base.npz")); n3 = len(B["VF"]); C1, C2 = (B["L%d" % l][B["F%d" % l].reshape(-1, 4)] for l in (1, 2)); pa = parents(C1, C2, B["L1"], n3)[h.glovef]; g2 = C2[h.glovef]; to = np.full(n3, -1); to[g2.ravel()] = F[:nf].ravel(); assert (to[g2] == F[:nf]).all()
    u, cn = np.unique(pa, return_counts=True); full = u[cn == 4]; big = np.isin(pa, full); uv1 = U["UV1"][full].astype(float) * np.sqrt(a3 / a2_); i2 = I[inv]; one = np.zeros(len(C1), int); one[pa] = i2[:, 0]; A1 = (to[C1[full]], uv1, one[full]); fine = np.concatenate([F[:nf][~big], F[nf:]]); parts = [conform(A1, fine, V), (F[:nf][~big], uv[~big], i2[~big, 0])]
    for Q_, u_, i_ in parts: k = np.concatenate([Q_.reshape(-1, 1).astype(float), np.round(u_.reshape(-1, 2), 6)], 1); q, iv = np.unique(k, axis=0, return_inverse=True); iv = iv.ravel(); vi = q[:, 0].astype(int); ii = np.zeros(len(q), int); ii[iv] = np.repeat(i_, 4); L.add(V[vi], Nn[vi], q[:, 1:], ii, iv.reshape(-1, 4), vi)
    G1 = np.concatenate([G, G[:, :1]], 1); st = max(m // 36, 1); c_ = np.unique(np.append(np.arange(0, m - st // 2, st), m)); r_ = [1, 2, 4, 6, 7, nr]; W3 = np.concatenate([G1[0], G1[np.ix_(r_, c_)].ravel()]); P3 = np.concatenate([Pc[0], Pc[np.ix_(r_, c_)].reshape(-1, 2)]); X3 = V[W3]; q = []  # the wrist has the corners of the hand, below it two dozen are enough
    o0 = m + 1; nc = len(c_)
    for j in range(nc - 1):  # a fan from the many corners to the few
        a, b = c_[j], c_[j + 1]; h = (a + b) // 2; q += [(i, i + 1, o0 + j, o0 + j) for i in range(a, h)] + [(h, o0 + j + 1, o0 + j, o0 + j)] + [(i, i + 1, o0 + j + 1, o0 + j + 1) for i in range(h, b)]
    q += [(o0 + r * nc + j, o0 + r * nc + j + 1, o0 + (r + 1) * nc + j + 1, o0 + (r + 1) * nc + j) for r in range(len(r_) - 1) for j in range(nc - 1)]; Q3 = np.array(q); d1, d2 = X3[Q3[:, 2]] - X3[Q3[:, 0]], X3[Q3[:, 1]] - X3[Q3[:, 0]]; sg = (np.cross(d2, d1) * Nn[W3[Q3[:, 0]]]).sum(); L.add(X3, Nn[W3], P3, Ic, Q3 if sg > 0 else Q3[:, ::-1], W3); K.close("glove", L, H); return
    r_ = [0, *range(2, nr, 3), nr]; X3 = X1[r_]; W3 = np.concatenate([G, G[:, :1]], 1)[r_].ravel(); Q3 = T.grid_faces(*X3.shape[:2]); Q3 = Q3 if (np.cross(X3.reshape(-1, 3)[Q3[:, 2]] - X3.reshape(-1, 3)[Q3[:, 0]], X3.reshape(-1, 3)[Q3[:, 3]] - X3.reshape(-1, 3)[Q3[:, 1]]) * Nn[W3[Q3[:, 0]]]).sum() > 0 else Q3[:, ::-1]; L.add(V[W3], Nn[W3], Pc[r_].reshape(-1, 2), Ic, Q3, W3); K.close("glove", L, H)


# ------------------------------------------------------------------------------------------------ the three looks
def covered(V, N, C, reach=.060, off=.010, step=.006):
    """True where cloth C lies outside the points V."""
    t = cKDTree(C); g = np.zeros(len(V), bool)
    for h in np.arange(.002, reach, step): d, i = t.query(V + N * h, distance_upper_bound=off, workers=-1); ok = np.isfinite(d); q = np.nonzero(ok)[0]; s = ((C[i[q]] - V[q]) * N[q]).sum(1) > .001; g[q[s]] = True
    return g


def run(a):
    t0 = time.time()
    if a == "a":
        h = hero.build("a"); K = Kit(h.b); L, H = Mesh(), Mesh(); K.garment("coat", *trip(h.g, h.V, h.D), .0038, L, H, inner=lambda c: low(c) | ((c[:, 0] > .33) & (c[:, 2] < 1.15)) | ((c[:, 0] < -.19) & (c[:, 2] < 1.46)), cuts={next(n for n, p in h.g.panels.items() if p["id"][-1, 0] == i[0]): (o[0], sd) for i, o, sd in h.cuts.values()}); K.close("coat", L, H)
        L, H = Mesh(), Mesh(); K.garment("waistcoat", *trip(h.gw, h.Vw, h.Dw), .0028, L, H, cul=h.culled["waistcoat"], step=2); K.close("waistcoat", L, H)
        L, H = Mesh(), Mesh(); Ft, gt, Xt = h.culled["trousers"]; K.garment("trousers", *trip(h.gt, h.Vt, h.Dt), .0016, L, H, cul=(Ft, gt & ((Xt[:, 2] > 1.020) | (Xt[:, 2] < .52)), Xt), step=2, rim=False); K.close("trousers", L, H)
        L, H = Mesh(), Mesh(); K.garment("shirt", *trip(h.gs, h.Vs, h.Ds), .0012, L, H, cul=h.culled["shirt"]); K.close("shirt", L, H); glove(K, h); convert(h.P, K, SPEC=SPEC)
    elif a in ("under", "tweed"):
        gear.body("scholar"); h = {"under": gear.Under, "tweed": gear.Tweed}[a](); h.bare(); K = Kit(h.b)
        if a == "under":
            K.fine = h.fineb; Vf = h.fineb.V.copy(); Vf[h.bodyidx] = np.asarray(h.P["body"][0], float); Vf = mend(Vf, K.fine.F); bodyparts(K, Vf)
            L, H = Mesh(), Mesh(); K.garment("pshirt", *trip(h.gs, h.Vs, h.Ds), .0012, L, H, welded=np.asarray(h.P["pshirt"][0], float), faces=h.P["pshirt"][1], inner=neck); K.close("pshirt", L, H)
            L, H = Mesh(), Mesh(); K.garment("ptrousers", *trip(h.gt, h.Vt, h.Dt), .0016, L, H, welded=np.asarray(h.P["ptrousers"][0], float), faces=h.P["ptrousers"][1], step=2, inner=lambda c: c[:, 2] < .34); K.close("ptrousers", L, H); np.savez(os.path.join(OUT, "vf.npz"), V=Vf.astype(np.float32)); convert(h.P, K, SPEC=SPEC)
        else:
            L, H = Mesh(), Mesh(); K.garment("jacket", *trip(h.g, h.V, h.D), .0032, L, H, welded=np.asarray(h.P["jacket"][0], float), inner=lambda c: (c[:, 2] < 1.105) | ((c[:, 0] > .30) & (c[:, 2] < 1.15))); K.close("jacket", L, H); W, F, *r = h.P["pshirt"]; F = np.asarray(F); W = np.asarray(W, float)  # what shows of the shirt
            N = T.Body(W, F).N; sg = np.sign((N * (W - [0, 0, 1.2]) * [1, 1, 0]).sum()); cov = covered(W, N * sg, np.concatenate([np.asarray(h.P[k][0], float) for k in ("jacket", "jlapelLeft", "jlapelRight", "jcollar", "satband")])); arm = W[:, 0] > .115; rs = h.gs.panels["RightSleeve"]["id"]; own = cKDTree(np.asarray(h.Vs, float)[rs].reshape(-1, 3)).query(f.weld(h.Ds, np.asarray(h.Vs, float))[0])[0] < 1e-6; hid = (cov & ~own) | arm  # the right sleeve of the shirt stays whole: a raised arm shows it in the short sleeve of the jacket
            for _ in range(3): vis = np.zeros(len(W), bool); vis[F[(~hid)[F].any(1)].ravel()] = True; hid = ~vis
            np.savez(os.path.join(OUT, "jshirt.npz"), V=W.astype(np.float32), F=F[~hid[F].all(1)]); h.jshirt = (W, F[~hid[F].all(1)])
            L, H = Mesh(), Mesh(); convert(h.P, K, SPEC=SPEC, only=[k for k in h.P if k not in ("pshirt", "ptrousers", "rsleeve", "waistband", "bandend", "scollar", "lcuffb", "sbuttons") and not k.startswith(("brac", "turnup"))])
            for k in ("pshirt",): L, H = Mesh(), Mesh(); K.garment("jshirt", *trip(h.gs, h.Vs, h.Ds), .0012, L, H, welded=W, faces=h.jshirt[1], inner=neck); K.close("jshirt", L, H)
            convert({"scollar": h.P["scollar"], "rsleeve": h.P["rsleeve"]}, K, SPEC=SPEC) if 0 else convert(P2(h.P, ("scollar", "rsleeve")), K, SPEC=SPEC)
    K.P = h.P; save(K, "parts_" + a); print(a, "%.0fs" % (time.time() - t0), json.dumps(K.sums())); return K, h


def P2(P, names):
    q = f.Parts(); q.__dict__.update(P.__dict__)
    for k in names: dict.__setitem__(q, k, P[k])
    return q


def trip(g, V, D):
    """A garment that never had a fine pass: its own shape on the finer grid, smooth."""
    if not hasattr(g, "fine"):
        G = f.refine(g); X = np.zeros((G.n, 3))
        for n, p in g.panels.items(): X[G.panels[n]["id"]] = f.up2(V[p["id"]])
        g.fine = (G, X, V.copy())
    return g, V, D
