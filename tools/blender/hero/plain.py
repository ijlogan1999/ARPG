"""What every class wears under its gear, and the three class bodies in the same clothes.  python plain.py scholar gun zealot [walk] [coat]

A class is a body (bone lengths, build) and a stance; everything worn is an item. Clothes are drafted once and fitted to each body.
"""
import sys, os
import numpy as np
import rig, figure as f, tailor as T, coat as C, boots
from hero import *
from designs import two, flat, blades, band
from classes import Man, Gun, Zealot, SPEC, make_body
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components as components
Zx, Yx, Xx = rig.Z, rig.Y, rig.X
SHIRT, CLOTHC = LINEN, "#3a3835"


def regrid(g, V, name, k0, G, Pn):
    """Panel `name` keeps its rows up to k0 and goes on with the rows G, lying flat as Pn."""
    n = T.Garment(g.name); mp = np.full(g.n, -1); W = []
    for k, p in g.panels.items():
        a = k == name; X0, X, P = (np.concatenate([p["X"][:k0 + 1], G]), np.concatenate([V[p["id"][:k0 + 1]], G]), np.concatenate([p["P"][:k0 + 1], Pn])) if a else (p["X"], V[p["id"]], p["P"])
        i = n.add(k, X0, P, None, mask=p["mask"]); m = k0 + 1 if a else len(i); mp[p["id"][:m]] = i[:m]; n.panels[k]["ease"] = p["ease"]; W.append(X.reshape(-1, 3))
    for q in g.sews: q = mp[q]; n.sews.append(q[(q >= 0).all(1)])
    i = n.panels[name]["id"]; n.sew(i[k0:, 0], i[k0:, -1]); n.ids = {k: mp[v] if isinstance(v, np.ndarray) else v for k, v in g.ids.items()}; n.ids[name.replace("Sleeve", "S")] = i
    for k, v in g.__dict__.items(): n.__dict__.setdefault(k, v)
    return n, np.concatenate(W)


def ends(Y, A, c, cs):
    """First and last row stay as straight between the old columns as the edge they are sewn to."""
    for r in (0, -1): Y[r] = np.stack([np.interp(cs, c, A[r, :, k]) for k in range(A.shape[2])], 1)
    return Y


def recols(g, V, name, cs):
    """Panel `name` on the columns cs: every whole one is kept, new ones lie between them. Where the first or last row is sewn to another piece, the new points stay on the old ones: the seam does not change."""
    n = T.Garment(g.name); mp = np.full(g.n, -1); W = []; q = np.concatenate([np.asarray(z).reshape(-1, 2) for z in g.sews]); lab = components(csr_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (g.n, g.n)), directed=False)[1]; w = np.bincount(lab)[lab]; V = np.where((w > 1)[:, None], np.stack([np.bincount(lab, V[:, j])[lab] for j in range(3)], 1) / w[:, None], V); tie = []
    for k, p in g.panels.items():
        if k != name: i = n.add(k, p["X"], p["P"], None, mask=p["mask"]); mp[p["id"]] = i; n.panels[k]["ease"] = p["ease"]; W.append(V[p["id"]].reshape(-1, 3)); continue
        c = np.arange(p["id"].shape[1]); go = lambda A: ends(CubicSpline(c, np.asarray(A, float), axis=1)(cs), np.asarray(A, float), c, cs); i = n.add(k, go(p["X"]), go(p["P"]), None, mask=p["mask"]); mp[p["id"]] = i[:, np.searchsorted(cs, c)]; n.panels[k]["ease"] = p["ease"]; X = go(V[p["id"]]); near = np.minimum(np.floor(cs + .5), c[-1]).astype(int); new = np.nonzero(np.abs(cs - np.round(cs)) > 1e-6)[0]
        for r in (0, -1):
            if (w[p["id"][r]] > 1).mean() > .5: X[r] = V[p["id"][r]][near]; tie.append(np.stack([i[r, new], i[r, np.searchsorted(cs, near[new])]], 1))
        W.append(X.reshape(-1, 3))
    for q in g.sews: q = mp[q]; n.sews.append(q[(q >= 0).all(1)])
    n.sews += tie; n.ids = {k: mp[v] if isinstance(v, np.ndarray) else v for k, v in g.ids.items()}
    for k, v in g.__dict__.items(): n.__dict__.setdefault(k, v)
    return n, np.concatenate(W)


def tucked_in(D, g, low=1.200):
    """Faces of the shirt above the waistband: the rest is inside the trousers."""
    t = np.concatenate([(p["X"][..., 2] > (0 if "Sleeve" in k else low)).ravel() for k, p in g.panels.items()]); return D["F"][t[D["F"]].all(1)]


def cuffed(s, u0=.016, u1=.078, split=-2.25, down=0.0, slim=1.0, start=.150, twist=0.0, seg=(2, 2, 2, 2, 2, 2, 2, 1), rows=((.128, 0, .0105, .0030, .15), (.110, 0, .0112, .0045, .45), (.096, .002, .0118, .0060, .85), (.0865, .005, .0112, .0070, 1.0), (.0815, .0075, .0092, .0050, .95), (.0808, .0035, .0068, .0012, .8), (.0785, 0, .0040, 0, .4), (.0680, 0, .0034, 0, .1))):
    """The left sleeve is pleated into a real cuff: a doubled band of linen, buttoned on the outside of the wrist. u counts up the arm from the wrist; down moves cuff and sleeve together towards the hand, slim presses the fullness flat under a heavy coat."""
    u0, u1 = u0 - down, u1 - down
    g, V = s.gs, s.Vs; p = g.panels["LeftSleeve"]; X = V[p["id"]]; e, w = s.J2["LeftLowerArm"], s.J2["LeftHand"]; L = np.linalg.norm(w - e); ax = (w - e) / L; lm = T.Limb(s.b1, [e, e + ax * L * .5, w, w + ax * .02], s.b1.bone(("LeftLowerArm", "LeftHand", "LeftUpperArm")) > .4)
    tt = np.linspace(0, 1, len(lm.ax)); at = lambda u: np.interp(L - np.asarray(u, float), lm.len, tt); A, B = lm.A[40], lm.B[40]; cen = lambda u: w - ax * np.asarray(u, float)[..., None]; ring = lambda th, u, off: lm.p(th, at(u), off); mean = lambda u: np.interp(at(u), tt, lm.R.mean(1)); rad = lambda th, u: np.linalg.norm(ring(th, u, 0 * th) - cen(u + 0 * th), axis=-1); rnd = lambda th, u: .55 * np.maximum(mean(u) - rad(th, u), 0); band_ = lambda th, u: .22 * np.maximum(mean(u) - rad(th, u), 0)
    U = ((w - X) @ ax); k0 = int(np.argmin(np.abs(U.mean(1) - start + down))); q = X[k0] - cen(U[k0]); th = np.unwrap(np.arctan2(q @ B, q @ A)); dn = np.array([0, 0, -1.0]); dn -= ax * (dn @ ax); pd = np.arctan2(dn @ B, dn @ A); low = .5 + .5 * np.cos(th - pd)
    pl = (.45 + .95 * np.exp(-(np.angle(np.exp(1j * (th - split - .75))) / .95) ** 2)); fold = lambda sh: 1 - 2.2 * (1 - np.abs(np.sin(3.5 * (th - split) + .5 * np.sin(th + 1) + sh))) ** 1.6
    R = [X[k0]]; o0 = np.linalg.norm(q, axis=1) - rad(th, U[k0].mean() + 0 * th)
    for u, ov, off, lo, am in rows:
        k = smoothstep((start - .010 - u) / (.035 if start < .16 else .060)); fold0 = fold(twist * (u - .0785)); fold0[-1] = fold0[0]; u = u - down; uu = u - ov * slim * low ** 1.5; off = .0040 + (off - .0040) * slim if off > .0040 else off; R.append(ring(th, uu, (o0 * (1 - k) + off * k) + lo * slim * low * k + rnd(th, uu) * k + .0046 * am * (.4 + .6 * slim) * pl * fold0))
    R = np.array(R); R[:, -1] = R[:, 0]; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))); t0 = X[k0] - X[k0 - 2]; t0 /= np.linalg.norm(t0, axis=1)[:, None]; sp = CubicSpline(l, R, axis=0, bc_type=((1, t0), (2, np.zeros_like(t0)))); G = sp(np.concatenate([np.linspace(l[k], l[k + 1], m + 1)[1:] for k, m in enumerate(seg)])); P = p["P"]
    Xn = np.concatenate([X[k0:k0 + 1], G]); arc = np.append(0, np.cumsum(np.linalg.norm(np.diff(Xn, axis=0), axis=2).mean(1)))[1:]; lp = np.append(0, np.cumsum(np.linalg.norm(np.diff(P[k0:], axis=0), axis=2).mean(1))); u = np.interp(arc, lp, np.arange(len(lp))); i = np.minimum(u.astype(int), len(lp) - 2); f_ = (u - i)[:, None, None]; Pn = P[k0:][i] * (1 - f_) + P[k0:][i + 1] * f_; Pn[..., 1] += (np.sign(P[k0 + 1, 0, 1] - P[k0, 0, 1]) * np.maximum(arc - lp[-1], 0))[:, None]
    s.gs, s.Vs = n, V = regrid(g, V, "LeftSleeve", k0, G, Pn); s.sleeve0 = k0; D = n.pack(); D["F"] = f.outward(D, V, n, s.J2); D["F"] = tucked_in(D, n, getattr(s, "low_", 1.200)); s.Ds = D; W, F = f.weld(D, V); a = s.P.get("pshirt"); s.P["pshirt"] = (np.asarray(W, np.float32), F, *a[2:])
    # the band: one turn and a finger's breadth more, the lower corners cut round
    nc, nr = 67, 9; ov = .019 / mean(.045); a = np.linspace(0, 2 * np.pi + ov, nc); al = a * mean(.045); t = split - .35 + a; end = np.minimum(al, al[-1] - al); lo_ = u0 + .0065 * (1 - np.sqrt(1 - np.clip(1 - end / .0065, 0, 1) ** 2)) + .0012 * np.sin(t * 2 + 1); C = []
    for v in np.linspace(1, 0, nr): uu = lo_ + (u1 + .0010 * np.sin(t * 3) - lo_) * v; C.append(ring(t, uu, .0024 + .0030 * v + band_(t, uu) + .0024 * smoothstep((a - 2 * np.pi + .22) / .30) - .0004 * np.exp(-((al[-1] - al) / .006) ** 2) + .0013 * np.exp(-((al - al[-1] + .030) / .0075) ** 2) * np.exp(-((v - .5 - .012 * (al - al[-1])) / .30) ** 2) + .0007 * np.sin(t * 5 + v * 4) * np.sin(np.pi * v)))
    C = np.array(C); F = T.grid_faces(nr, nc); N = np.cross(C[1:, :-1] - C[:-1, :-1], C[:-1, 1:] - C[:-1, :-1]); F = F if (N * (C[:-1, :-1] - cen(np.full(C[:-1, :-1].shape[:2], .045)))).sum() < 0 else F[:, ::-1]; s.P.put("lcuff", C.reshape(-1, 3), F, SHIRT, .0022, 1, .85); s.cuffC = C
    j = nc - 5; b = C[nr // 2, j]; nn = np.cross(C[nr // 2, j + 1] - C[nr // 2, j - 1], C[nr // 2 + 1, j] - C[nr // 2 - 1, j]); nn /= np.linalg.norm(nn); nn *= np.sign(nn @ (b - cen(np.array((w - b) @ ax)))); s.P.put("lcuffb", *button(b + nn * .0021, nn, .0052), "#cfc6ae", 0, 0, .35)


class Plain:
    """Shirt and trousers of no particular person."""
    SH = dict(d=.0060, pad=.002, wide=-.008, neck=(.060, .012, 1.524), st=(.190, .012, 1.486), throat=1.452, hem=flat(.965), flare=flat(.02), folds=(9.5, .003, .004), belt=True, zk=1.12, zh=.98, ease_waist=.007, ease_hip=.006, ease_above=.026,
              overlap=(.0, .0), sleeve=(1.0, 1.0), sleeve_ease=.017, cuff_ease=.009, vent=None, nl=30, va=20)
    BELT, SHOE = .016, .150
    OPEN = 2  # rows of the front left unbuttoned
    TR = (1.0, .070); HEM = .116; LOW = .0; TILT = .030; DEEP = False  # looseness of the leg, half width of the hem opening; height of the hem

    def plain_shirt(s, **kw):
        g = C.coat(s.b, s.tr, s.J, **{**s.SH, **kw}); a, b = (g.ids[S + "F"][:, 0] for S in ("Left", "Right")); o_ = s.OPEN + (g.nt if s.DEEP else 0); g.sew(a[o_:], b[o_:]); D, V = f.drape("p_shirt_" + s.tag, g, s.M, [(s.b1.V, s.b1.F)], frames=36, quality=6, bend=.03, gsm=.18); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); V = f.despike(D, V); D["F"] = f.outward(D, V, g, s.J2); D["F"] = tucked_in(D, g); W, F = f.weld(D, V)
        s.P.put("pshirt", W, F, SHIRT, .0012, 1, .85); s.gs, s.Vs, s.Ds = g, V, D

    def shirt(s):
        s.rsleeve() if s.pose == "a" else super().shirt(); [s.P.pop(k, None) for k in ("shirt", "scollar")]; s.plain_shirt(); s.collar_on()

    def shirtbuttons(s, zs=(1.392, 1.322, 1.252), *over):
        """Bone buttons down the front, the second one hanging a little loose."""
        S = s.surface("pshirt" if "pshirt" in s.P else "shirt"); L = []; C_ = s.surface(*over) if over else None
        fr = S.V[(S.V[:, 1] < -.02) & (np.abs(S.V[:, 0]) < .04)]
        for k, z in enumerate(zs):
            x = .0045 + .001 * k; j = np.argsort(np.hypot(fr[:, 0] - x, fr[:, 2] - z))[:6]; q = np.array([[x, fr[j, 1].min() - .0014, z]]); n = S.dist(q, 24)[1][0]; n = n * np.sign(-n[1]); n = n + [0, 0, -.16 * (k == 1)]; n /= np.linalg.norm(n)
            if C_ is not None and C_.t.query(q[0] + n * .004)[0] < .0095: continue
            L.append(button(q[0] + n * .0004, n, .0051))
        if L: v, F = join(L); s.P.put("sbuttons", v, F, "#cfc6ae", 0, 0, .35)

    def collar_on(s, stand=.030, leaf=.046, point=.026, gapw=.0, sink=0.0, cross=.55):
        """A soft turn-down collar sewn to the neckline as the cloth hangs: stand, fold, leaf."""
        g, V = s.gs, s.Vs; R = []
        for S in ("Right", "Left"):
            p = g.panels[S + "Front"]; X = p["X"][:, 0]; n = g.nt; r = np.concatenate([V[p["id"][:n + 1, 0]][::-1], V[g.panels[S + "Back"]["id"][0, :g.ids[S + "nk"] + 1]][::-1][1:]]); R.append(r if S == "Right" else r[::-1])
        r = np.concatenate([R[0], R[1][1:]]); n = 73; r = T.resample(r, n); lev = lambda zt: (lambda c_: np.where(np.arange(n) <= c_, (np.max(zt[:c_ + 1]) - zt) * (np.arange(n) >= np.argmax(zt[:c_ + 1])), (np.max(zt[c_:]) - zt) * (np.arange(n) <= c_ + np.argmax(zt[c_:]))))(n // 2)
        for _ in range(8): r[1:-1] = .25 * r[:-2] + .5 * r[1:-1] + .25 * r[2:]
        ax = s.J2["Head"] - s.J2["Neck"]; ax = ax / np.linalg.norm(ax) + [0, 0, 1.2]; ax /= np.linalg.norm(ax); c = r.mean(0); o = r - c; o -= ax * (o @ ax)[:, None]; o /= np.linalg.norm(o, axis=1)[:, None]; tg = np.gradient(r, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; ph = np.linspace(-1, 1, n); f1 = np.abs(ph); e = np.sign(ph)[:, None] * tg; up_ = .62 * np.maximum(lev(r[:, 2]), 0)
        for _ in range(12): up_[1:-1] = .25 * up_[:-2] + .5 * up_[1:-1] + .25 * up_[2:]  # behind the neck the collar is cut higher: its upper edge runs level, it does not sag between the shoulders
        if sink:  # the fold runs down from the side of the neck into the fold of the lapel; in front the leaf lies on the chest, nothing stands up
            st = (stand * (1 - sink * smoothstep((f1 - .42) / .46)) * (1 - .22 * np.exp(-((f1 - .38) / .16) ** 2)) + up_)[:, None]; L = leaf * (.86 - .20 * smoothstep((f1 - .55) / .4)) + .9 * up_; rows = [r - ax * .004 - o * .002, r + ax * st * .35 - o * .001, r + ax * st * .9 - o * .0016, r + ax * st * 1.12 + o * .0018]; b = T.Body(*f.weld(s.Ds, V)); lay = smoothstep((f1 - .50) / .34)[:, None]; dn = -ax + o * .30; dn = dn / np.linalg.norm(dn, axis=1)[:, None]
            for t in (.2, .45, .7, .9, 1.0):
                q = r + ax * (st[:, 0] * 1.05 - L * t)[:, None] + o * (.0050 + .0085 * t + .002 * np.sin(ph * 6 + 1) * t)[:, None] + e * (f1 ** 6 * t * point)[:, None]; g_ = r + dn * (L * t)[:, None] + e * (.010 * t * f1 ** 4)[:, None]; d_, N_, c_ = b.dist(g_, 10); N_ = N_ * np.sign((N_ * o).sum(1))[:, None]; rows.append(q * (1 - lay) + (c_ + N_ * (.0046 + .0014 * np.sin(np.pi * t))) * lay)
            X = np.array(rows); X[4:] = .5 * X[4:] + .25 * (np.roll(X[4:], 1, 1) + np.roll(X[4:], -1, 1)) * np.where((np.arange(n) > 0) & (np.arange(n) < n - 1), 1, 0)[None, :, None] + .5 * X[4:] * np.where((np.arange(n) > 0) & (np.arange(n) < n - 1), 0, 1)[None, :, None]; q = X[5:].reshape(-1, 3); d, N, _c = b.dist(q, 10); sg = np.sign((N * np.repeat(o[None], len(X) - 5, 0).reshape(-1, 3)).sum(1))[:, None]; d = d * sg[:, 0]; X[5:] = (q + N * sg * np.maximum(.0038 - d, 0)[:, None]).reshape(len(X) - 5, n, 3); s.P.put("scollar", X.reshape(-1, 3), T.grid_faces(len(X), n), SHIRT, .0014, 1, .85); return
        st = (stand + up_)[:, None]; L = leaf * (.72 + .28 * f1 ** 3) + .9 * up_; rows = [r - ax * .004 - o * .002, r + ax * st * .35 - o * .001, r + ax * st * .9 - o * .002, r + ax * (st + stand * .12) + o * .002]
        for t in (.2, .45, .7, .9, 1.0): rows.append(r + ax * (st[:, 0] + stand * .05 - L * t)[:, None] + o * (.0055 + .010 * t + .003 * np.sin(ph * 6 + 1) * t)[:, None] + (e * cross - ax * (1 - abs(cross))) * (f1 ** 9 * t * point)[:, None])
        X = np.array(rows); b = T.Body(*f.weld(s.Ds, V)); q = X[5:].reshape(-1, 3); d, N, _c = b.dist(q, 10); sg = np.sign((N * o.repeat(1, 0)[None].repeat(len(X) - 5, 0).reshape(-1, 3)).sum(1))[:, None]; d = d * sg[:, 0]; X[5:] = (q + N * sg * np.maximum(.0035 - d, 0)[:, None]).reshape(len(X) - 5, n, 3); s.P.put("scollar", X.reshape(-1, 3), T.grid_faces(len(X), n), SHIRT, .0014, 1, .85)

    def trousers(s, frames=40):
        """Straight wool trousers down to the shoe: the front breaks once over the instep."""
        b, J = s.b, s.J; g = T.Garment("ptrousers"); V = b.V; zc = V[(np.abs(V[:, 0]) < .004) & (b.bone(("Hips", "UpperLeg")) > .5)][:, 2].min(); s.zc = zc; ids = {}; loose, hw = s.TR; HZ = s.HEM
        nl, nc = 76, 44; zs = np.concatenate([np.linspace(1.235, zc + .012, 22), np.linspace(zc - .004, HZ, nl - 21)]); u = np.linspace(0, 1, nc + 1)
        for q, S in ((1, "Left"), (-1, "Right")):
            sel = (b.bone((S + "UpperLeg", S + "LowerLeg", S + "Foot")) + .5 * b.bone(("Hips",)) > .45) & (V[:, 0] * q > -.004); VV = V[sel]; X = []; zz = np.arange(.16, zc + .001, .012); C0, R0 = [], []
            for z in zz: m = np.abs(VV[:, 2] - z) < .006; P = VV[m][:, :2]; c = (P.min(0) + P.max(0)) / 2; C0.append(c); R0.append(T.hull_radius(P, c))
            C0, R0 = np.array(C0), np.array(R0); R0 = np.concatenate([R0, R0[:, :1]], 1)
            r80 = R0[np.argmin(np.abs(zz - .80))].mean() + .016
            for z in zs:
                zq = np.clip(z, .17, zc - .004); i = np.clip((zq - zz[0]) / .012, 0, len(zz) - 1.001); k = int(i); w = i - k; c = C0[k] * (1 - w) + C0[k + 1] * w; R = R0[k] * (1 - w) + R0[k + 1] * w
                off = lin(z, [.06, .40, .56, .70, .93, 1.10, 1.24], np.array([.004, .012, .020, .024, .021, .014, .009]) * np.array([1, loose, loose, loose, loose, 1, 1])); ph = q * (-np.pi / 2 + 2 * np.pi * u); th = (ph + np.pi) % (2 * np.pi) - np.pi
                rad = np.interp(th, np.append(T.TH, np.pi), R) + off; k_ = smoothstep((.52 - z) / .30); fall = getattr(s, "FALL", 0); rad = np.maximum(rad, fall * np.interp(z, [.10, .80], [hw, r80])) if fall and z < .80 else rad; rad = rad * (1 - k_) + np.maximum(hw * (1 + .12 * np.cos(ph)), rad) * k_; c = c + np.array([0, -.004]) * k_
                leg = np.stack([c[0] + rad * np.sin(ph), c[1] - rad * np.cos(ph), np.full(nc + 1, z)], 1); leg[:, 2] += s.TILT * np.cos(ph) * smoothstep((.24 - z) / .12)
                if z > zc: tr = s.tr.p(q * np.pi * u, z, off); w = smoothstep((z - zc) / .125); p = leg * (1 - w) + tr * w; p[[0, -1], 0] = 0
                else: p = leg
                X.append(p)
            X = np.array(X); X[zs > .2] = b.push(X[zs > .2], .008); X[zs > zc, 0, 0] = 0; X[zs > zc, -1, 0] = 0; ids[S] = g.add(S + "Leg", X, long=1.012); low = zs <= zc; g.sew(ids[S][low, 0], ids[S][low, -1])
        up = zs > zc - .001
        for e in (0, -1): g.sew(ids["Left"][up, e], ids["Right"][up, e])
        for S in ids: g.pin[S] = (ids[S][:2].ravel(), 1.0)
        g.ids = ids; col = [s.seat()]
        D, V = f.drape("p_trousers_" + s.tag, g, s.M, col, frames=frames, quality=7, bend=.06, gsm=.36); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); s.gt, s.Vt, s.Dt = g, V, D; j = int(np.argmax(low)); q = np.array([[ids["Left"][j, 0], ids["Right"][j, 0]]]); g.sews.append(q); D["sew"] = np.concatenate([D["sew"], q])  # the point where the four seams meet
        D["F"] = f.outward(D, V, g, s.J2); W, F = f.weld(D, V); s.P.put("ptrousers", W, F, CLOTHC, .0016, 1, .9)

    def seat(s):
        """Body for the trousers to hang on: linen drawers bridge every dip between the hips."""
        from sculpt import Mesh
        r = f.rest("L1")[0]; m = Mesh(r.V.copy(), r.F); z = r.V[:, 2] - s.zc; w = smoothstep((z + .06) / .06) * smoothstep((.17 - z) / .06) * smoothstep((.13 - np.abs(r.V[:, 0])) / .05) * (r.bone(("Hips", "UpperLeg", "Spine")) > .4); k = smoothstep((.085 - np.abs(r.V[:, 0])) / .05) * w
        for sg in (-1, 1):  # front and back: what lies deeper than its neighbours left and right comes out to them, what sticks out goes in
            a = sg * m.V[:, 1] > .02 * 0; q = np.nonzero(a & (w > .01))[0]; t = T.cKDTree(np.stack([m.V[q, 2]], 1)); 
            for i in q:
                j = q[t.query_ball_point([m.V[i, 2]], .010)]; x = np.abs(m.V[j, 0]); e = j[(x > .055) & (x < .100)]
                if len(e): m.V[i, 1] = m.V[i, 1] * (1 - k[i]) + k[i] * sg * np.quantile(sg * m.V[e, 1], .85)
        m.smooth(w, 8); V = rig.skin(m.V, r.W, s.M, r.names); return V, s.b1.F

    LINE = None  # top edge of the low shoe: distances in front of the ankle, heights

    def lowshoe(s, S):
        B = boots.Boot(s.b, s.J, s.Tp, S, top=.205, low=s.LOW); return B, (boots.lowline(B, *s.LINE) if s.LINE else boots.topline(B, [0, .2, .45, .8, 1], [.146, .140, .118, .118, .126]))

    def boots(s):
        """Low shoes: the same last as the boots, cut below the ankle."""
        for S in ("Left", "Right"):
            B, vt = s.lowshoe(S); B.wear = "low"; u, v = np.meshgrid(np.linspace(-1, 1, 45), np.linspace(0, 1, 101)); G = B.p(u, vt(u, v))
            for k, h in ((1, .55), (0, 0.0)): c = G[k + 1].mean(0); G[k] = c + (G[k + 1] - c) * h + B.f * (.0018 if k else .0026)
            X, Fb = closed(boots.toe(G)); s.put(S + "Boot", X, Fb, "#1f1712", .002, 1, .42)
            for i, (V, F, n) in enumerate(boots.sole(B)): s.put(f"{S}Sole{i}", V, F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)

    def waist(s):
        z = 1.205; th = np.linspace(-np.pi, np.pi, 90, endpoint=False); L = s.tr.p(th, z, s.BELT); L = follow(L, s.M); up = np.array([0, 0, 1.0]); o = L - L.mean(0); o[:, 2] = 0; o /= np.linalg.norm(o, axis=1)[:, None]; v, F = [], []
        R = [L + up * .017, L + up * .017 + o * .003, L - up * .017 + o * .003, L - up * .017]; X = np.array(R); i = np.arange(4 * 90).reshape(4, 90); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); s.P.put("pbelt", X.reshape(-1, 3), F, "#241a14", 0, 0, .5)

    ST = (.215, .012, 1.490)

    def same_coat(s):
        """The same army greatcoat on every class: only the body inside it changes."""
        s.COAT = dict(d=.0075, hem=two(blades(.20, .46, .32), blades(.38, .50, .22)), flare=two(flat(.085), flat(.085)), sleeve=s.CS, overlap=(.070, .055), neck_open=.35, vopen=(.052, .046), zbreak=1.165, folds=(6.5, .006, .026), wide=.022, pad=.010, st=s.ST, cuff_ease=.028, ease_waist=.010, ease_above=.018, ease_hip=.016, ease_free=.016, sleeve_ease=.022, belt=True, vent=.93)
        Man.coat_(s, "#2b2a27", "#46442f", frames=84); s.lapels(); o = s.o; q = np.concatenate([(np.abs(p["X"][..., 2] - (1.135 + o)) < .018).ravel() & ("Sleeve" not in k) for k, p in s.g.panels.items()]); X = s.V[q]; c = X.mean(0); th = np.linspace(-np.pi, np.pi, 141)[:-1]; r = np.interp(th, np.append(T.TH, np.pi), np.append(T.hull_radius((X - c)[:, :2], np.zeros(2)), 0) if False else np.append(T.hull_radius((X - c)[:, :2], np.zeros(2)), T.hull_radius((X - c)[:, :2], np.zeros(2))[0])); L = np.stack([c[0] + r * np.sin(th), c[1] - r * np.cos(th), 0 * th], 1); A = np.c_[X[:, :2] - c[:2], np.ones(len(X))]; k, *_ = np.linalg.lstsq(A, X[:, 2], rcond=None); L[:, 2] = np.c_[L[:, :2] - c[:2], np.ones(140)] @ k; band(s.P, "cbelt", L, .050, off=.004, th=.005, col="#2c1d15")
        if s.CS[1] > .9: s.P.pop("rsleeve", None)
        q = [s.Vs[s.gs.panels[k]["id"][:int(len(s.gs.panels[k]["id"]) * .90)]].reshape(-1, 3) for k in s.gs.panels if "Sleeve" in k and s.CS[k.startswith("Right")] > .9]; W, F, *r = s.P["pshirt"]; far = T.cKDTree(np.concatenate(q)).query(W)[0] > .0015; s.P["pshirt"] = (W, [t for t in F if far[list(t)].any()], *r)  # shirt sleeves end inside the coat sleeves
        for k in ("wound", "lace"): s.P.pop(k, None)

    WALK = True; CS = (1.0, 1.0); LETGO = ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")

    def bare(s):
        s.skin(); s.eyes(); s.boots(); s.shirt(); s.trousers(); s.waist()


class Scholar(Plain, Hero):
    SHOE = .128; CS = (1.0, .13); ST = (.205, .012, 1.486); SH = dict(Plain.SH, sleeve=(1.0, .40), st=(.182, .012, 1.484))

    def __init__(s, pose): Hero.__init__(s, pose); s.tag = "scholar_" + pose

    def glove(s, rgb): pass

    ROLL = 12  # the rolled part begins under the garter

    def rsleeve(s):
        super().rsleeve(); X, F, *a = s.P["rsleeve"]; q = np.asarray(X).reshape(-1, 72, 3); n = s.ROLL; s.P["rsleeve"] = (q[n:].reshape(-1, 3), T.grid_faces(len(q) - n, 72) if False else np.asarray(F)[np.asarray(F).min(1) >= n * 72] - n * 72, SHIRT, *a[1:])

    def skin(s):
        super().skin(); b = f.rest("L3")[0]; k = b.bone(("LeftLowerArm", "LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle")) > .5; F = b.F[k[b.F].all(1)]; X = rig.skin(b.V, b.W, s.M, b.names); have = cKDTree(s.P["body"][0]).query(X)[0] < 1e-5; F = F[~have[F].all(1)]; u = np.unique(F)  # the wrist belongs to the body already
        m = np.full(len(k), -1); m[u] = np.arange(len(u)); s.P.put("lhand", X[u], m[F], "#a28b79", 0, 0, .5)

    def hairdo(s): s.hair()


class PGun(Plain, Gun):
    ST = (.240, .012, 1.500); TR = (1.05, .072); SH = dict(Plain.SH, st=(.226, .012, 1.496), neck=(.064, .012, 1.524), ease_above=.020)

    def __init__(s, pose): Hero.__init__(s, pose); s.tag = "gun_" + pose

    def hairdo(s): s.hair(n=700, seed=5)


class PZealot(Plain, Zealot):
    BELT = .021; ST = (.252, .012, 1.498); TR = (1.15, .080); SH = dict(Plain.SH, st=(.236, .012, 1.492), neck=(.076, .012, 1.522), ease_above=.018, sleeve_ease=.020, cuff_ease=.012)

    def __init__(s, pose): Hero.__init__(s, pose); s.tag = "zealot_" + pose

    def hairdo(s): pass


LEN = {"scholar": None,
       "gun": {"UpperLeg": 1.065, "LowerLeg": 1.05, "Spine": .97, "Chest": .98, "UpperChest": .99, "Neck": .82, "UpperArm": 1.01, "LowerArm": .99},
       "zealot": {"UpperLeg": .895, "LowerLeg": .90, "Spine": .96, "Chest": .98, "UpperChest": 1.0, "Neck": .70, "UpperArm": .95, "LowerArm": .97}}
BUILD = {"gun": {"Hips": (.94, 1, .95), "Spine": (.95, 1.03, .92), "UpperArm": (.87, 1.12, .87), "LowerArm": (.85, 1.14, .85), "UpperLeg": (.84, 1.13, .86)},
         "zealot": {"Shoulder": (1.1, 1.12, 1.1), "Head": (1.09, 1.06, 1.08), "UpperChest": (1.20, 1.03, 1.20), "UpperArm": (1.10, 1.05, 1.10), "LowerArm": (1.24, 1.05, 1.24), "Hand": (1.20, 1.10, 1.20), "UpperLeg": (1.05, 1.10, 1.05), "Hips": (1.12, 1, 1.14)}}
KIND = {"scholar": Scholar, "gun": PGun, "zealot": PZealot}
P = f.POSES
UP = dict(scholar={"Hips": [(Yx, -2), (Zx, 5)], "Spine": [(Yx, 2), (Xx, 0)], "Chest": [(Yx, 2), (Zx, -2)], "UpperChest": [(Yx, -.5), (Zx, -3), (Xx, 4)], "Neck": [(Xx, 12), (Zx, -4)], "Head": [(Xx, -3), (Zx, -8), (Yx, -3)], "LeftShoulder": [(Yx, 5)], "RightShoulder": [(Yx, 2)]},
          gun={"Hips": [(Yx, 7), (Zx, -12)], "Spine": [(Yx, -5), (Xx, -4)], "Chest": [(Yx, -5), (Zx, 5)], "UpperChest": [(Zx, 6), (Xx, 3), (Yx, -3)], "Neck": [(Xx, 10), (Zx, 7)], "Head": [(Xx, 9), (Zx, 14), (Yx, 6)], "LeftShoulder": [(Yx, -3)], "RightShoulder": [(Yx, 6)]},
          zealot={"Hips": [(Xx, 5), (Zx, 4)], "Spine": [(Xx, 5)], "Chest": [(Xx, 6), (Zx, -2)], "UpperChest": [(Xx, 8), (Zx, -4)], "Neck": [(Xx, 6), (Zx, -3)], "Head": [(Xx, -11), (Zx, -7), (Yx, -3)], "LeftShoulder": [(Zx, -10), (Yx, 3)], "RightShoulder": [(Zx, 10), (Yx, -2)]})
HANDS = dict(scholar={"Left": (22, 26, 30, 34, 10), "Right": (2, 18, 28, 36, 8)}, gun={"Left": (24, 28, 34, 40, 10), "Right": (12, 20, 28, 34, 8)}, zealot={"Left": (52, 58, 62, 66, 26), "Right": (46, 54, 60, 64, 24)})
P["scholar_stand"] = dict(root=(.012, .0, -.006), G=UP["scholar"], hands=HANDS["scholar"], feet={"Left": (-.012, .015, 5), "Right": (.018, -.065, -9)},
    arms={"Left": dict(to=(.300, .010, 1.000), elbow=(.35, .95, 0), twist=-8, hand=[("x", 10)]), "Right": dict(to=(-.355, -.230, 1.085), elbow=(-.40, .90, -.1), twist=34, hand=[("x", -10)])})
P["gun_stand"] = dict(root=(-.048, .0, -.014), G=UP["gun"], hands=HANDS["gun"], feet={"Left": (.040, -.125, 22), "Right": (.020, .030, -12)},
    arms={"Right": dict(to=(-.385, -.040, 1.047), elbow=(-.50, .85, 0), twist=14, hand=[("x", 14)]), "Left": dict(to=(.300, -.070, 1.062), elbow=(.55, .80, 0), twist=-6, hand=[("x", 14)])})
P["zealot_stand"] = dict(root=(.0, -.030, -.040), G=UP["zealot"], hands=HANDS["zealot"], feet={"Left": (.095, -.070, 20), "Right": (-.092, .070, -23)},
    arms={"Right": dict(to=(-.470, -.190, .905), elbow=(-.75, .60, 0), twist=22, hand=[("x", 14)]), "Left": dict(to=(.480, -.170, .885), elbow=(.75, .60, 0), twist=-20, hand=[("x", 10)])})
def more(g, **k):  # extra turns on top of a stance
    g = {b: list(v) for b, v in g.items()}
    for b, v in k.items(): g[b] = g.get(b, []) + v
    return g
# walking: heel strike of the right foot, then the left leg passing under the body
P["scholar_walk1"] = dict(root=(.0, .0, -.040), G=more(UP["scholar"], Hips=[(Zx, -5)], UpperChest=[(Zx, 6)]), hands=HANDS["scholar"], feet={"Left": (-.055, .330, 4), "Right": (.060, -.340, -4), "LeftPitch": 34, "LeftLift": .068, "RightPitch": -16, "RightLift": .012},
    arms={"Left": dict(to=(.262, -.230, 1.020), elbow=(.25, .95, -.2), twist=-8, hand=[("x", 10)]), "Right": dict(to=(-.330, -.250, 1.085), elbow=(-.40, .90, -.1), twist=34, hand=[("x", -10)])})
P["scholar_walk2"] = dict(root=(-.018, .0, .0), G=more(UP["scholar"], Hips=[(Yx, 3)]), hands=HANDS["scholar"], feet={"Right": (.070, -.010, -4), "Left": (-.050, .090, 3), "LeftPitch": 30, "LeftLift": .120},
    arms={"Left": dict(to=(.270, -.020, .995), elbow=(.30, .95, 0), twist=-8, hand=[("x", 10)]), "Right": dict(to=(-.345, -.240, 1.090), elbow=(-.40, .90, -.1), twist=34, hand=[("x", -10)])})
P["gun_walk1"] = dict(root=(-.010, -.020, -.040), G=more(UP["gun"], Hips=[(Xx, -7), (Zx, 4)], Spine=[(Xx, 2)], UpperChest=[(Zx, 12)], Chest=[(Zx, 5)]), hands=HANDS["gun"], feet={"Left": (-.045, .300, 8), "Right": (.040, -.300, -8), "LeftPitch": 44, "LeftLift": .088, "RightPitch": -12, "RightLift": .008},
    arms={"Left": dict(to=(.300, -.255, 1.122), elbow=(.55, .80, -.2), twist=-6, hand=[("x", 14)]), "Right": dict(to=(-.330, .145, 1.072), elbow=(-.45, .90, 0), twist=14, hand=[("x", 10)])})
P["gun_walk2"] = dict(root=(-.045, -.015, -.004), G=more(UP["gun"], Hips=[(Xx, -5), (Yx, 2)]), hands=HANDS["gun"], feet={"Right": (.060, .010, -6), "Left": (-.030, .110, 10), "LeftPitch": 40, "LeftLift": .135},
    arms={"Left": dict(to=(.280, -.080, 1.062), elbow=(.55, .80, 0), twist=-6, hand=[("x", 14)]), "Right": dict(to=(-.350, .000, 1.047), elbow=(-.50, .85, 0), twist=14, hand=[("x", 14)])})
P["zealot_walk1"] = dict(root=(-.050, -.040, -.050), G=more(UP["zealot"], Hips=[(Yx, 5), (Zx, -6)], Spine=[(Yx, 2)], UpperChest=[(Zx, 10), (Yx, 4)], Head=[(Yx, -5)]), hands=HANDS["zealot"], feet={"Left": (.055, .190, 18), "Right": (-.055, -.210, -18), "LeftPitch": 12, "LeftLift": .024},
    arms={"Left": dict(to=(.420, -.330, .930), elbow=(.75, .60, 0), twist=-20, hand=[("x", 10)]), "Right": dict(to=(-.500, -.030, .900), elbow=(-.75, .60, 0), twist=22, hand=[("x", 14)])})
P["zealot_walk2"] = dict(root=(-.078, -.030, -.028), G=more(UP["zealot"], Hips=[(Yx, 7)], UpperChest=[(Yx, 4)], Head=[(Yx, -6)]), hands=HANDS["zealot"], feet={"Right": (-.045, -.010, -18), "Left": (.075, .040, 18), "LeftPitch": 6, "LeftLift": .070},
    arms={"Left": dict(to=(.440, -.200, .930), elbow=(.75, .60, 0), twist=-20, hand=[("x", 10)]), "Right": dict(to=(-.520, -.130, .880), elbow=(-.75, .60, 0), twist=22, hand=[("x", 14)])})


def body(cls):
    f.REST.clear(); f.FIT = None
    if cls != "scholar": make_body({**SPEC[cls][1], **BUILD[cls]}, KIND[cls].shape)
    f.fit(LEN[cls])


if __name__ == "__main__":
    COAT = "coat" in sys.argv
    for a in [q for q in sys.argv[1:] if q != "coat"]:
        cls, pose = a.split("_", 1); body(cls); h = KIND[cls](a); h.tag = a; h.bare(); h.hairdo(); h.P.save(os.path.join(f.FIG, "p_" + a + ".npz")); z0 = COAT and h.same_coat(); COAT and h.P.save(os.path.join(f.FIG, "pc_" + a + ".npz")); z = np.asarray(h.P["body"][0])[:, 2].max(); print(a, "top of head %.3f m" % z, "shoulders", np.round(h.J2["LeftUpperArm"][0] - h.J2["RightUpperArm"][0], 3), flush=True)
