"""What the parts of the three looks are made of: numbers for game.py. One entry only where the default does not fit."""
import os, sys, time, json
import numpy as np
from scipy.spatial import cKDTree
import rig, tailor as T, figure as f, hero, gear, game
from game import Kit, Mesh, Sheet, convert, save, normals, low, OUT, un

SOLE = dict(kind="prism", skip=(0,), tol=.0010)
SPEC = dict(
    coat={}, lapelLeft=dict(tol=.0007), lapelRight=dict(tol=.0007), turnback=dict(tol=.0010), gusset=dict(rim=False, tol=.0018), cuff=dict(tol=.0010), flapLeft=dict(tol=.0008), flapRight=dict(tol=.0008), epauletteLeft=dict(tol=.0008), epauletteRight=dict(tol=.0008), stand=dict(tol=.0014),
    bands=dict(kind="tube", ring=7, tol=.0009, ups=2), lacing=dict(ring=3, rows=4), whip=dict(ring=3), buttons=dict(rings=4, ring=12),
    shirt=dict(tol=.0020), scollar=dict(tol=.0008), rsleeve=dict(tol=.0020, ups=1), garter=dict(ring=4, tol=.0009), waistband=dict(tol=.0010, ups=1),
    calfR=dict(tol=.0014, ups=1), spine=dict(tol=.0012), stubs=dict(rim=False, tol=.0030, ups=1, lo=(2, 1)), pages=dict(rim=False, tol=.0016, ups=1), slips=dict(rim=False, tol=.002, ups=1), leaf=dict(rim=False, tol=.0012, ups=1), wrap=dict(tol=.0022, ups=1),
    whipping=dict(share=1, ring=4, tol=.0009), bookchain=dict(share=1, ring=4, rows=8), swag=dict(share=1, ring=4, rows=10), cuffbuttons=dict(ring=10),
    belt=dict(tol=.0009, ups=1), belttail=dict(tol=.0008), buckle=dict(ring=6, tol=.0009), prongs=dict(ring=5, tol=.0008), keeper=dict(tol=.0010), chainring=dict(ring=5, rows=12), deeloop=dict(tol=.0010), cross=dict(tol=.0010), crossend=dict(tol=.0008), dees=dict(ring=5, tol=.0009, share=1), studs=dict(ring=8, rings=3), frog=dict(tol=.0010), frogstrap=dict(tol=.0010),
    LeftSole0=SOLE, RightSole0=SOLE, LeftSole1=SOLE, RightSole1=SOLE, LeftOxSole0=SOLE, RightOxSole0=SOLE, LeftOxSole1=SOLE, RightOxSole1=SOLE, LeftBoot=dict(tol=.0013), RightBoot=dict(tol=.0013), LeftOxford=dict(tol=.0013), RightOxford=dict(tol=.0013),
    LeftSock=dict(), tendons=dict(kind="tube", ring=6, tol=.0007, cap=False), armstitch=dict(ring=3, rows=0, tol=.0006),
    jlapelLeft=dict(tol=.0008, ups=1), jlapelRight=dict(tol=.0008, ups=1), jcollar=dict(tol=.0008), jpocketLeft=dict(tol=.0014, ups=1), jpocketRight=dict(tol=.0014, ups=1), jflapLeft=dict(tol=.0010, ups=1), jbreast=dict(tol=.0010), jelbow=dict(tol=.0014, ups=1), jlining=dict(rim=False, tol=.0010, ups=1), tieknot=dict(kind="tube", ring=10, tol=.0008, ups=2),
    satchel=dict(kind="prism", tol=.0016), satflap=dict(tol=.0010), satband=dict(tol=.0010), satrings=dict(ring=5, rows=14, share=1), satbuckle=dict(ring=5, tol=.0008), pen=dict(ring=8, tol=.0003), satstrap=dict(tol=.0010), sattab=dict(tol=.0010))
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
    P3 = B["F"]; L = {l: (P3 if l == 3 else B["L%d" % l][B["F%d" % l].reshape(-1, 4)]) for l in (1, 2, 3)}; ids, cn = np.unique(comp[see], return_counts=True); big = ids[cn > 100]; names = {}
    for q in big: x = c[(comp == q) & see].mean(0); names["head" if x[2] > 1.5 else "arm" if x[0] < 0 else "lhand"] = q
    print("body", {k: int(((comp == v) & see).sum()) for k, v in names.items()}); J = rig_joints(); e, w = J["RightLowerArm"], J["RightHand"]; ax = un(w - e); ln = np.linalg.norm(w - e); A = np.array([0, -1.0, 0]); A = un(A - ax * (A @ ax)); Bx = np.cross(ax, A); holes = [e + ax * t * ln + (np.cos(p) * A + np.sin(p) * Bx) * .030 for t, p, *_ in hero.Hero.HOLES]
    for part, dens in (("head", 1.25), ("arm", 1.0), ("lhand", 1.0)):
        q = names[part]; fs = (comp == q) & see; M = {}; key = {}
        for z in np.unique(isl[fs]): key[z] = K.island("%s.%d" % (part, z), dens)
        def level(l, pick):
            fa = np.nonzero(pick)[0]; return L[l][fa], U["UV%d" % l][fa].astype(float), isl[U["own%d" % l][fa]]
        def emit(M, Fv, uv_, ii, V):
            Fv = np.asarray(Fv); k3 = np.concatenate([Fv.reshape(-1, 1).astype(np.float64), np.round(uv_.reshape(-1, 2) * sc[ii].repeat(4)[:, None], 6)], 1); u_, inv = np.unique(k3, axis=0, return_inverse=True); inv = inv.ravel(); v = u_[:, 0].astype(int); W = np.unique(v, return_inverse=True)[1]; I = np.zeros(len(u_), int); I[inv] = np.array([key[z] for z in ii]).repeat(4) if len(ii) < 50 else np.vectorize(key.get)(ii).repeat(4); F = inv.reshape(-1, 4); X = V[v]; M.add(X, normals(X, F, W), u_[:, 1:], I, F, W)
        sc = np.ones(n0); F3, U3, I3 = level(3, fs[U["own3"]]); P = Vf[F3]; a3 = np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1) / 2; D1, D2 = U3[:, 2] - U3[:, 0], U3[:, 3] - U3[:, 1]; a2 = np.abs(D1[:, 0] * D2[:, 1] - D1[:, 1] * D2[:, 0]) / 2
        for z in np.unique(isl[fs]): m = I3 == z; sc[z] = np.sqrt(a3[m].sum() / a2[m].sum())
        Lo, Hi = Mesh(), Mesh(); emit(Hi, F3, U3, I3, Vf)
        if part == "head": F, uv_ = F0, U["UV0"]; f4 = np.nonzero(fs)[0]; Q = np.stack([np.where(k < S0[f4], st[f4] + np.minimum(k, S0[f4] - 1), st[f4] + S0[f4] - 1) for k in range(4)], 1); emit(Lo, B["L0"][F0[Q]], U["UV0"][Q], isl[f4], Vf)
        else:
            F1, U1, I1 = level(1, fs[U["own1"]]); V1 = Vf
            if part == "arm":  # four times the faces round the holes, joined without cracks
                near_ = np.min([np.linalg.norm(Vf[F1].mean(1) - h, axis=1) for h in holes], 0) < .024; fa = np.nonzero(fs[U["own1"]])[0]; o2 = np.arange(len(U["own2"])) // 4; assert (U["own1"][o2] == U["own2"]).all(); pick = np.isin(o2, fa[near_]); F2, U2, I2 = level(2, pick); V1 = Vf.copy(); E1 = np.sort(np.concatenate([F1[near_][:, [a, (a + 1) % 4]] for a in range(4)]), 1); u1, n1 = np.unique(E1, axis=0, return_counts=True); rim_ = u1[n1 == 1]; e2 = np.sort(np.concatenate([F2[:, [a, (a + 1) % 4]] for a in range(4)]), 1); nb = {}
                for a, b in np.unique(e2, axis=0): nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
                fixed = 0
                for a, b in rim_:
                    m_ = [x for x in nb.get(a, set()) & nb.get(b, set())]; m_ = m_ if len(m_) < 2 else [min(m_, key=lambda x: np.linalg.norm(Vf[x] - (Vf[a] + Vf[b]) / 2))]
                    for x in m_: V1[x] = (Vf[a] + Vf[b]) / 2; fixed += 1
                print("arm: round the holes", int(near_.sum()), "faces refined, rim", len(rim_), "closed", fixed); F1 = np.concatenate([F1[~near_], F2]); U1 = np.concatenate([U1[~near_], U2]); I1 = np.concatenate([I1[~near_], I2])
            emit(Lo, F1, U1, I1, V1)
        K.close(part, Lo, Hi)


def rig_joints(): return f.rest("L2")[1]


def glove(K, h):
    """The glove: hand from the layout of her own hand, cuff as a strip. The light version is made by Blender (decimate) later."""
    V, F, *_ = h.P["glove"]; V = np.asarray(V, float); F = np.asarray(F); U = np.load(os.path.join(OUT, "unwrap.npz")); nf = len(h.glovef); uv = U["UV2"][h.glovef].astype(float); P = V[F[:nf]]; a3 = np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1).sum(); D1, D2 = uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1]; uv *= np.sqrt(a3 / np.abs(D1[:, 0] * D2[:, 1] - D1[:, 1] * D2[:, 0]).sum()); L, H = Mesh(), Mesh(); W_ = np.arange(len(V)); Nn = normals(V, F, W_)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    k = np.concatenate([F[:nf].reshape(-1, 1).astype(float), np.round(uv.reshape(-1, 2), 6)], 1); u, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel().reshape(-1, 4); lab = cc(coo_matrix((np.ones(3 * nf), (np.repeat(inv[:, 0], 3), inv[:, 1:].ravel())), (len(u), len(u))), False)[1]; ids = {z: K.island("glove.%d" % z, 1.0) for z in np.unique(lab)}; v = u[:, 0].astype(int); I = np.vectorize(ids.get)(lab)
    rest = F[nf:]; n = (len(rest)) // ((len(rest)) // max(1, len(np.unique(rest)) - 0)) if 0 else None; n = int(np.abs(np.diff(np.sort(np.unique(rest)))).size); rows = []; r = rest; m = next(z for z in range(20, 400) if len(rest) % z == 0 and len(np.unique(rest[:z])) == 2 * z); nr = len(rest) // m; q0 = rest[:m]; nxt = {}
    side = np.isin(q0, F[:nf]); a = [q[s] for q, s in zip(q0, side)]; first = np.array([q0[i][0] if side[i][0] and side[i][1] else q0[i][3] for i in range(m)]); G = [first]
    for z in range(nr): qz = rest[z * m:(z + 1) * m]; G.append(np.array([qz[i][3] if qz[i][0] == G[-1][i] else qz[i][0] for i in range(m)]))
    G = np.array(G); X = V[G]; X1 = np.concatenate([X, X[:, :1]], 1); Pc = T.flatten(X1); Ic = K.island("glove.cuff", 1.0); W2 = np.concatenate([G, G[:, :1]], 1).ravel(); Q = T.grid_faces(*X1.shape[:2]); nn = np.cross(X1.reshape(-1, 3)[Q[:, 2]] - X1.reshape(-1, 3)[Q[:, 0]], X1.reshape(-1, 3)[Q[:, 3]] - X1.reshape(-1, 3)[Q[:, 1]]); Q = Q if (nn * Nn[W2[Q[:, 0]]]).sum() > 0 else Q[:, ::-1]
    VV, NN, UU, II, WW, FF = np.concatenate([V[v], V[W2]]), np.concatenate([Nn[v], Nn[W2]]), np.concatenate([u[:, 1:], Pc.reshape(-1, 2)]), np.concatenate([I, np.full(len(W2), Ic)]), np.concatenate([v, W2]), np.concatenate([inv, Q + len(v)]); H.add(VV, NN, UU, II, FF, WW); K.close("glove", H, H)


# ------------------------------------------------------------------------------------------------ the three looks
def covered(V, N, C, reach=.060, off=.010, step=.006):
    """True where cloth C lies outside the points V."""
    t = cKDTree(C); g = np.zeros(len(V), bool)
    for h in np.arange(.002, reach, step): d, i = t.query(V + N * h, distance_upper_bound=off, workers=-1); ok = np.isfinite(d); q = np.nonzero(ok)[0]; s = ((C[i[q]] - V[q]) * N[q]).sum(1) > .001; g[q[s]] = True
    return g


def run(a):
    t0 = time.time(); f.FINE.update(f.FINEST)
    if a == "a":
        h = hero.build("a"); K = Kit(h.b); L, H = Mesh(), Mesh(); K.garment("coat", h.g, h.V, h.D, .0038, L, H, inner=low, soft=(.55, 7)); K.close("coat", L, H)
        L, H = Mesh(), Mesh(); K.garment("waistcoat", *trip(h.gw, h.Vw, h.Dw), .0028, L, H, cul=h.culled["waistcoat"], step=1); K.close("waistcoat", L, H)
        L, H = Mesh(), Mesh(); K.garment("trousers", h.gt, h.Vt, h.Dt, .0016, L, H, cul=h.culled["trousers"], step=2, rim=False); K.close("trousers", L, H)
        L, H = Mesh(), Mesh(); grids_culled(K, "shirt", h.culled["shirt"], .001, SPEC["shirt"], L, H); K.close("shirt", L, H); glove(K, h); convert(h.P, K, SPEC=SPEC)
    elif a in ("under", "tweed"):
        gear.body("scholar"); h = {"under": gear.Under, "tweed": gear.Tweed}[a](); h.bare(); K = Kit(h.b)
        if a == "under":
            b3 = f.rest("L3")[0]; Vf = b3.V.copy(); Vf[h.bodyidx] = np.asarray(h.P["body"][0], float); bodyparts(K, Vf)
            L, H = Mesh(), Mesh(); K.garment("pshirt", h.gs, h.Vs, h.Ds, .0012, L, H, welded=np.asarray(h.P["pshirt"][0], float), faces=h.P["pshirt"][1]); K.close("pshirt", L, H)
            L, H = Mesh(), Mesh(); K.garment("ptrousers", h.gt, h.Vt, h.Dt, .0016, L, H, welded=np.asarray(h.P["ptrousers"][0], float), faces=h.P["ptrousers"][1], step=2); K.close("ptrousers", L, H); np.savez(os.path.join(OUT, "vf.npz"), V=Vf.astype(np.float32)); convert(h.P, K, SPEC=SPEC)
        else:
            L, H = Mesh(), Mesh(); K.garment("jacket", h.g, h.V, h.D, .0032, L, H, welded=np.asarray(h.P["jacket"][0], float)); K.close("jacket", L, H); W, F, *r = h.P["pshirt"]; F = np.asarray(F); W = np.asarray(W, float)  # what shows of the shirt
            N = T.Body(W, F).N; sg = np.sign((N * (W - [0, 0, 1.2]) * [1, 1, 0]).sum()); cov = covered(W, N * sg, np.concatenate([np.asarray(h.P[k][0], float) for k in ("jacket", "jlapelLeft", "jlapelRight", "jcollar", "satband")])); arm = W[:, 0] > .24; hid = cov | arm
            for _ in range(3): vis = np.zeros(len(W), bool); vis[F[(~hid)[F].any(1)].ravel()] = True; hid = ~vis
            np.savez(os.path.join(OUT, "jshirt.npz"), V=W.astype(np.float32), F=F[~hid[F].all(1)]); h.jshirt = (W, F[~hid[F].all(1)])
            L, H = Mesh(), Mesh(); convert(h.P, K, SPEC=SPEC, only=[k for k in h.P if k not in ("pshirt", "ptrousers", "rsleeve", "waistband", "scollar") and not k.startswith("brac")])
            for k in ("pshirt",): L, H = Mesh(), Mesh(); K2 = K; [K.island("pshirt." + n) for n in h.gs.panels]; K.garment("jshirt", h.gs, h.Vs, h.Ds, .0012, L, H, welded=W, faces=h.jshirt[1], alias="pshirt"); K.close("jshirt", L, H)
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
