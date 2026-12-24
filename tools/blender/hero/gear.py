"""The same woman out of her coat: the plain layer every item lies on, and her starting gear as a second set.

python gear.py under     body, shirt, braces, trousers, socks          -> hero_under.npz
python gear.py tweed     the same with tweed jacket, oxfords, satchel  -> hero_tweed.npz
"""
import sys, os, time
import numpy as np
from plain import *
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from sculpt import Mesh, smoothstep, spline
TWEED, TWEED2, PATCH, HORN, TIE = "#54452f", "#332b22", "#3f2a1c", "#2b211b", "#2e2a30"


def creases(a, h, R, F, sharp=1.0):
    """Folds on a tube of cloth. a: degrees round it, h: height in metres, R: its radius, so that both count in metres. F: folds, each (points (degrees, height), how high, breadth of the steep side, breadth of the soft side, which side is steep (1: the lower one or, where it runs down more than across, the one with the larger angle), where it is highest (0..1), depth of the hollow at its foot).
    A fold has a cause at one end, a sharp foot on one side and dies out; it knows nothing of seams, so it runs over them."""
    H = np.zeros(np.shape(a)); m = R * np.pi / 180; Q = np.stack([np.ravel(a) * m, np.ravel(h)], 1)
    for P, am, st, so, side, top, dent in F:
        P = np.array([(x * m, 0, z) for x, z in P], float); C = spline(P, 160)[:, [0, 2]]; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))); L = l[-1]; g = C[-1] - C[0]; side = side * ((1 if g[0] < 0 else -1) if abs(g[0]) >= abs(g[1]) else (1 if g[1] < 0 else -1)); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; best = np.full(len(Q), 9.0); sg = np.zeros(len(Q)); u = np.zeros(len(Q))
        for w in (0, 360 * m, -360 * m): d, j = cKDTree(C + [w, 0]).query(Q); k = d < best; o = Q[k] - C[j[k]] - [w, 0]; best[k] = d[k]; sg[k] = t[j[k], 0] * o[:, 1] - t[j[k], 1] * o[:, 0]; u[k] = l[j[k]] / L
        q = best * np.sign(sg) * side; k = 1 - .30 * np.abs(u - top) / max(top, 1 - top); w = smoothstep(np.minimum(u / max(top, .06), 1)) * smoothstep(np.minimum((1 - u) / max(1 - top, .06), 1)); H += (am * w * np.where(q > 0, np.exp(-(np.abs(q) / (st * k)) ** (1.7 * sharp)) - dent * np.exp(-((q - 2.1 * st * k) / (1.0 * st * k)) ** 2), np.exp(-(np.abs(q) / (so * k)) ** (1.35 * sharp)))).reshape(H.shape)
    return H


def opened(s):
    """Top button undone: the neck of the shirt stands open."""
    g, V, D = s.gs, s.Vs.copy(), s.Ds; n = g.nt
    for q, S in ((1, "Left"), (-1, "Right")):
        i = g.panels[S + "Front"]["id"]; X = V[i]; z0, z1 = X[n + s.OPEN, 0, 2], X[n, 0, 2]; k = smoothstep((X[..., 2] - z0) / (z1 - z0 + .012)) * np.exp(-(np.abs(X[..., 0]) / .050) ** 2); X[..., 0] += q * .019 * k; e, m, _c = s.b1.dist(X, 8); V[i] = X + m * (np.maximum(.0045 - e, 0) * smoothstep(k * 4))[..., None]
    s.Vs = V


class Under(Scholar):
    OPEN = 5; CUFF = 0.0; TR = (1.0, .064); HEM = .094; SOCK = .080; IRON = (((.12, 0, .88), .23, 2), ((-.12, 0, .88), .23, 2), ((.12, 0, .62), .27, 3), ((-.12, 0, .62), .27, 3), ((0, .085, .955), .060, 60), ((0, .050, .915), .045, 60), ((0, -.030, .925), .040, 25)); LINE = ([-.065, -.045, -.015, .015, .042, .066, .090], [.101, .098, .091, .090, .096, .108, .118]); LOW = .024; TILT = .002; DEEP = True

    def __init__(s): super().__init__("a"); s.tag = "scholar_a"

    # ------------------------------------------------------------ helpers
    def lie(s, Q, S, h=.0022, it=12, pull=1.0):
        """A strap lying on cloth: smooth where the cloth is not, never inside it."""
        Q = np.array(Q, float); a, b = Q[0].copy(), Q[-1].copy()
        for _ in range(it):
            for _i in range(4): Q[1:-1] = .25 * Q[:-2] + .5 * Q[1:-1] + .25 * Q[2:]
            q = S.drop(Q, h, 1); Q[1:-1] = q[1:-1] * pull + Q[1:-1] * (1 - pull); Q = S.push(Q, h, 1); Q[0], Q[-1] = a, b; Q = resample(Q, len(Q))
        _e, N, _c = S.dist(Q, 24)
        for _ in range(8): N[1:-1] = .25 * N[:-2] + .5 * N[1:-1] + .25 * N[2:]
        return Q, N / np.linalg.norm(N, axis=1)[:, None]

    def patch(s, name, X, N, row, arc, hr, ha, h, th, col, disc=.35, rough=.9, nu=16, nv=16, puff=0.0, lift=None, top=None):
        """A piece of cloth sewn onto a panel: centre (row, arc), half sizes in rows and metres, disc 0 square .. 1 oval."""
        u, v = np.meshgrid(np.linspace(-1, 1, nu + 1), np.linspace(-1, 1, nv + 1)); a = u * ((1 - disc) + disc * np.sqrt(1 - v ** 2 / 2)); b = v * ((1 - disc) + disc * np.sqrt(1 - u ** 2 / 2)); G = np.zeros((nv + 1, nu + 1, 3))
        for i in range(nv + 1):
            for j in range(nu + 1):
                e = min(1 - abs(u[i, j]), 1 - abs(v[i, j])); q = h + puff * smoothstep(e / .5) + (lift(u[i, j], v[i, j]) if lift else 0); G[i, j] = s.on(X, N, row + b[i, j] * hr + (top(u[i, j]) * (1 - v[i, j]) / 2 if top else 0), (arc(row + b[i, j] * hr) if callable(arc) else arc) + a[i, j] * ha, q)
        F = T.grid_faces(nv + 1, nu + 1); n = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0]); m = s.on(X, N, row, arc(row) if callable(arc) else arc, h + .02) - s.on(X, N, row, arc(row) if callable(arc) else arc, h); s.P.put(name, G.reshape(-1, 3), F if n @ m > 0 else F[:, ::-1], col, th, 1, rough); return G

    # ------------------------------------------------------------ the plain layer
    def socks(s):
        """Grey wool, darned at the left heel. What she walks in when nothing is on the feet slot."""
        b = f.rest("L2")[0]
        for S in ("Left", "Right"):
            k = (b.bone((S + "Foot", S + "Toes", S + "LowerLeg")) > .5) & (b.V[:, 2] < .30) & (b.V[:, 2] > s.SOCK); F = b.F[k[b.F].all(1)]; u = np.unique(F); m = np.full(len(k), -1); m[u] = np.arange(len(u)); X = Mesh(b.V[u].copy(), m[F]); toes = smoothstep((b.bone((S + "Toes",))[u] - .3) / .5); z = X.V[:, 2].copy()
            for _ in range(3):  # wool bridges the toes
                X.smooth(.15 + .85 * toes, 14); N = X.normals(); X.V += N * (.0011 + .0016 * toes)[:, None]
            if s.SOCK > 0:  # only what the low shoe leaves free
                an, tp = s.J[S + "Foot"], s.Tp[S + "Toes"]; d_ = tp - an; d_[2] = 0; d_ /= np.linalg.norm(d_); q = X.V - an; a_ = np.abs(np.arctan2(q @ np.array([-d_[1], d_[0], 0]), q @ d_ - .012)) / np.pi; Q_ = m[F]; tr = X.V[np.concatenate([Q_[:, [0, 1, 2]], Q_[:, [0, 2, 3]]])]; cen = an + d_ * .012; sd = np.array([-d_[1], d_[0], 0]); an_ = np.linspace(-np.pi, np.pi, 49)[:-1]; B_, vt_ = s.lowshoe(S); uq = np.linspace(-1, 1, 121); pt = B_.p(uq, vt_(uq)) - cen; aq = np.arctan2(pt @ sd, pt @ d_); oq = np.argsort(aq); lo_ = np.interp(an_, aq[oq], (pt[oq, 2] + cen[2]), period=2 * np.pi) - .008; rt_ = np.interp(an_, aq[oq], np.hypot(pt[oq] @ d_, pt[oq] @ sd), period=2 * np.pi); G = np.zeros((13, 48, 3))
                for r_, t_ in enumerate(np.linspace(0, 1, 13)):  # rings round the ankle, from inside the shoe to inside the trouser leg
                    O = np.repeat(cen[None], 48, 0); O[:, 2] = lo_ + (.215 - lo_) * t_; dr = d_ * np.cos(an_)[:, None] + sd * np.sin(an_)[:, None]; e1, e2 = tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]; pv = np.cross(dr[:, None], e2[None]); det = (e1[None] * pv).sum(2); tv = O[:, None] - tr[None, :, 0]; iv = 1 / np.where(np.abs(det) < 1e-14, 1e-14, det); u_ = (tv * pv).sum(2) * iv; qv = np.cross(tv, np.broadcast_to(e1[None], tv.shape)); v_ = (dr[:, None] * qv).sum(2) * iv; l_ = (e2[None] * qv).sum(2) * iv; l_ = np.where((u_ > -1e-6) & (v_ > -1e-6) & (u_ + v_ < 1 + 1e-6) & (l_ > 0), l_, -1).max(1); bad = l_ < 0; l_[bad] = np.interp(np.nonzero(bad)[0], np.nonzero(~bad)[0], l_[~bad], period=48); g_ = np.maximum(O[:, 2] - lo_ - .008, 0); l_ = np.clip(l_, rt_ - .0030 - 1.5 * g_, rt_ - .0030 + .9 * g_); G[r_] = O + dr * l_[:, None]
                i_ = np.arange(13 * 48).reshape(13, 48); i_ = np.concatenate([i_, i_[:, :1]], 1); F_ = np.stack([i_[:-1, :-1], i_[:-1, 1:], i_[1:, 1:], i_[1:, :-1]], -1).reshape(-1, 4); V_ = G.reshape(-1, 3); n_ = np.cross(V_[F_[:, 2]] - V_[F_[:, 0]], V_[F_[:, 3]] - V_[F_[:, 1]]); s.P.put(S + "Sock", V_, F_ if (n_ * (V_[F_].mean(1) - cen) * [1, 1, 0]).sum() > 0 else F_[:, ::-1], "#6a675f", .0012, 1, .95); continue
            q = np.maximum(X.V[:, 2], np.where(z < .012, z, 0)); X.V[:, 2] = np.where(X.V[:, 2] < .0015, .0015, X.V[:, 2]); h = X.V[:, 2]; X.V += X.normals() * (.0012 * np.sin(h * 420) * smoothstep((h - .12) / .05))[:, None]; s.P.put(S + "Sock", X.V, m[F], "#6a675f", .0012, 1, .95)

    def plain_shirt(s, **kw):
        super().plain_shirt(**kw); opened(s); i = s.gs.panels["RightSleeve"]["id"]; X = s.Vs[i]; c = X.mean(1, keepdims=True); o = X - c; r = np.linalg.norm(o, axis=2, keepdims=True); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(c[:, 0], axis=0), axis=1))); d = (l[-1] - l)[:, None]; ph = np.linspace(0, 2 * np.pi, X.shape[1])[None]
        k = smoothstep((.115 - d) / .080) * smoothstep((d + .004) / .012); s.Vs = V = s.Vs.copy(); V[i] = X + o / r * (k * (.0034 * np.sin(ph * 5 + d * 38 + 1.2 * np.sin(ph * 2)) + .0022 * np.sin(ph * 9 - d * 55 + 2) + .0030 * np.exp(-((d - .020) / .014) ** 2)))[..., None]
        a, e = s.J2["RightUpperArm"], s.J2["RightLowerArm"]; ax = (e - a) / np.linalg.norm(e - a); Y = V[i]; o = np.maximum((Y - a) @ ax - .165, 0); Y = Y - ax * (o - o * min(.040 / max(o.max(), .040), 1))[..., None]; e_, n_, _c = s.b1.dist(Y.reshape(-1, 3)); V[i] = (Y.reshape(-1, 3) - n_ * np.maximum(e_ - np.interp((Y.reshape(-1, 3) - a) @ ax, [.095, .126, .150, .168, .192], [.034, .0098, .0092, .0080, .0036]), 0)[:, None]).reshape(Y.shape)  # under the garter it is tight, its end stays inside the roll
        s.linensleeve(); s.gs, s.Vs = recols(s.gs, s.Vs, "LeftSleeve", np.arange(0, s.gs.panels["LeftSleeve"]["id"].shape[1] - .75, .5)); cuffed(s, down=s.CUFF, start=.186, twist=7.0, seg=(2, 2, 3, 3, 2, 2, 2, 2, 2, 1), rows=((.170, 0, .0108, .0022, .10), (.150, 0, .0108, .0030, .30), (.128, 0, .0108, .0038, .58), (.110, .0005, .0106, .0050, .85), (.097, .0015, .0098, .0060, 1.05), (.0885, .0035, .0084, .0062, 1.15), (.0830, .0050, .0066, .0042, 1.15), (.0803, .0026, .0050, .0014, .95), (.0785, 0, .0038, 0, .60), (.0680, 0, .0032, 0, .1)))  # the gathers run far up the forearm before they are lost

    # degrees round the arm: 0 in the bend of the elbow, 90 under the arm, 180 outside; metres along it, up from the elbow
    ELBOW = (((196, .222), (246, .166), (298, .106), (344, .052), (374, .020)), .0062, .0100, .034, 1, .55, .40), (((172, .196), (124, .146), (78, .094), (38, .050)), .0056, .0100, .032, 1, .50, .40), (((222, .128), (268, .086), (312, .044)), .0040, .0090, .028, 1, .45, .35), \
            (((-74, .014), (-30, .002), (18, .000), (70, .018)), .0088, .0062, .017, 1, .48, .60), (((-46, .034), (2, .022), (54, .030)), .0060, .0060, .015, 1, .50, .55), (((-84, -.028), (-34, -.018), (22, -.022), (80, -.044)), .0070, .0066, .018, 1, .46, .55), \
            (((206, -.010), (158, -.040), (112, -.070), (74, -.096)), .0056, .0090, .028, 1, .42, .40), (((300, -.030), (258, -.062), (222, -.092)), .0042, .0090, .026, 1, .45, .35)

    def linensleeve(s):
        """Thin linen, washed for twenty years, wider than her arm: it lies on top and hangs underneath. Two long folds run from the back of the shoulder to the bend of the elbow, one on each side of the arm; only in the bend itself it is creased sharply."""
        g, V = s.gs, s.Vs.copy(); p = g.panels["LeftSleeve"]; X = V[p["id"]]; n = len(X); r = np.arange(6.5, n - .75, .5); g, V = regrid(g, V, "LeftSleeve", 6, CubicSpline(np.arange(n), X, axis=0)(r), CubicSpline(np.arange(n), p["P"], axis=0)(r)); i = g.panels["LeftSleeve"]["id"]; X = V[i]; n = len(X); c = X[:, :-1].mean(1); tg = np.gradient(c, axis=0); k = np.exp(-(np.arange(-9, 10) / 4.0) ** 2); k /= k.sum(); tg = np.stack([np.convolve(np.pad(tg[:, m], 9, mode="edge"), k, "valid") for m in range(3)], 1); tg /= np.linalg.norm(tg, axis=1)[:, None]; fr = np.array([0, -1.0, 0]) - tg * -tg[:, 1:2]; fr /= np.linalg.norm(fr, axis=1)[:, None]; sd = np.cross(tg, fr)
        q = X - c[:, None]; al, u, v = ((q * w[:, None]).sum(2) for w in (tg, fr, sd)); L = np.append(0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))); Le = L[np.linalg.norm(c - s.J2["LeftLowerArm"], axis=1).argmin()]; e = Le - L[:, None] - al; on = smoothstep((.205 - e) / .060); Z = np.fft.fft((u + 1j * v)[:, :-1], axis=1); o_ = np.abs(np.fft.fftfreq(Z.shape[1], 1 / Z.shape[1])); d2 = np.diff(np.eye(n), 2, axis=0); w = np.where(np.arange(n) < 8, 50.0, 1.0); Z = np.linalg.solve(np.diag(w) + 90 * d2.T @ d2, w[:, None] * Z) * np.where(o_ < 2, 1.0, np.where(o_ < 3, .55, 0)); Z = np.fft.ifft(Z, axis=1); Z = np.concatenate([Z, Z[:, :1]], 1); Z = (u + 1j * v) * (1 - on) + Z * on
        ph, r = np.angle(Z), np.abs(Z); a = np.degrees(ph); b = (L[-1] - L)[:, None]; H = 1.12 * creases(a, e, .046, s.ELBOW, .76) * on * smoothstep((b - .050) / .040); r = r + (.0034 + .0040 * smoothstep(np.cos(ph - 95 * DEG)) * smoothstep((b - .03) / .05)) * on + H; Y = c[:, None] + tg[:, None] * (al + .30 * np.gradient(H, axis=0))[..., None] + (fr[:, None] * np.cos(ph)[..., None] + sd[:, None] * np.sin(ph)[..., None]) * r[..., None]; Y[:, -1] = Y[:, 0]; Y = X * (1 - on[..., None]) + Y * on[..., None]
        for _ in range(3): e_, n_, _c = s.b1.dist(Y, 6); Y = Y + n_ * (np.clip(.0042 - e_, 0, .010) * (s.b1.t.query(Y)[0] < .03) * on)[..., None]
        V[i] = Y; s.gs, s.Vs = g, V; D = g.pack(); D["F"] = f.outward(D, V, g, s.J2); s.low_ = 1.105 if type(s) is Under else 1.200; D["F"] = tucked_in(D, g, s.low_); s.Ds = D  # without a jacket the shirt shows when she bends down: there it goes a hand's breadth down into the trousers

    def iron(s, name, seeds, V, D):
        s.D = D; V = s.relax(V, seeds); W, F = f.weld(D, V); q = s.P[name]; s.P[name] = (W, F, *q[2:]); return V

    # the folds of the legs: one long one from each knee, never the same on both, and a few short pulls in the hollow behind it
    LEGS = (("LeftLeg", ((.068, .545), (.073, .470), (.093, .375), (.117, .290), (.121, .230), (.111, .182)), .0115, dict(side=1, steep=.0125, soft=.036, up=.16, cs=(2, 22))),)
    # degrees round the leg: 0 in front, 90 outside, 180 behind, 270 inside. Every stroke of the Z starts where the last one ends
    KNEE = dict(Left=(((288, .628), (252, .612), (214, .592), (180, .580)), .0070, .0125, .034, 1, .34, .25), Left2=(((278, .594), (246, .576), (212, .550), (184, .526)), .0060, .0120, .030, 1, .38, .25), Left3=(((264, .558), (238, .532), (216, .500)), .0040, .0115, .028, 1, .35, .20), Left5=(((112, .634), (142, .650), (178, .672)), .0034, .0120, .030, 1, .40, .20), Left4=(((318, .575), (352, .548), (390, .540), (422, .556)), .0050, .0130, .034, 1, .5, .3),
                Right=(((290, .664), (252, .644), (210, .622), (172, .610)), .0068, .0130, .036, 1, .36, .25), Right2=(((146, .572), (180, .556), (218, .552)), .0036, .0110, .030, 1, .50, .25), Right4=(((58, .604), (22, .578), (-16, .574), (-46, .586)), .0046, .0130, .036, 1, .5, .3))
    SHIN = dict(Left=(((292, .196), (328, .170), (366, .160), (408, .176), (446, .204)), .0120, .0105, .028, 1, .50, .45), Left2=(((70, .262), (28, .238), (-12, .226), (-48, .234)), .0090, .0100, .026, 1, .42, .40), Left3=(((96, .196), (132, .180), (170, .178), (206, .190)), .0055, .0100, .024, 1, .4, .3),
                Right=(((-74, .274), (-34, .250), (6, .222), (40, .206)), .0064, .0115, .030, 1, .42, .30), Right2=(((132, .420), (100, .345), (62, .268), (24, .212)), .0092, .0130, .038, -1, .45, .42), Right3=(((150, .262), (190, .240), (232, .238), (264, .252)), .0062, .0100, .028, 1, .45, .35))

    def trousers(s):
        super().trousers(); D = s.D = s.Dt; old = {k: s.__dict__[k] for k in ("g", "V") if k in s.__dict__}; s.g = s.gt; V = s.even(s.relax(s.Vt.copy(), s.IRON))
        for S in ("Left", "Right"):  # a fold that crosses the leg needs rows closer together than the drape did
            p = s.g.panels[S + "Leg"]; X = V[p["id"]]; k0, n = 23, len(X); r = np.arange(k0 + .5, n - .75, .5); s.g, V = regrid(s.g, V, S + "Leg", k0, CubicSpline(np.arange(n), X, axis=0)(r), CubicSpline(np.arange(n), p["P"], axis=0)(r))
        D = s.g.pack(); D["F"] = f.outward(D, V, s.g, s.J2); s.D = s.Dt = D; s.gt = s.g
        for S in ("Left", "Right"):
            i = s.g.panels[S + "Leg"]["id"]; X = V[i][:, :-1]; l = np.concatenate([np.cumsum(np.linalg.norm(np.diff(X[::-1], axis=0), axis=2).mean(1))[::-1], [0]]); X = s.onshoe(s.breaks(X, l, S), S); V[i[:, :-1]] = X; k = l < .70; V[i[k, -1]] = X[k, 0]
        for *a, kw in s.LEGS: V = s.ridge(V, *a, **kw)
        V = s.pleats(s.seatfolds(s.bends(V))); D = s.g.pack(); D["F"] = f.outward(D, V, s.g, s.J2); s.D = s.Dt = D; s.gt = s.g
        s.reflat(V); W, F = f.weld(D, V); s.P["ptrousers"] = (W, F, *s.P["ptrousers"][2:]); s.Vt = V; [s.__dict__.pop(k) for k in ("g", "V")]; s.__dict__.update(old); s.turnups()

    def even(s, V, stiff=150.0):
        """Heavy wool hangs: what the simulation dented is drawn out along the leg, and the seat comes down from the band in one piece, its two halves closed in one pressed seam."""
        V = V.copy(); C = [s.g.panels[S + "Leg"]["id"] for S in ("Left", "Right")]
        for i in C:
            X = V[i]; n = len(X); k = smoothstep((np.arange(n) - 25) / 11.0); w = 1 + 60.0 * (k < .02); d = np.diff(np.eye(n), 2, axis=0); Y = np.einsum("rq,qck->rck", np.linalg.solve(np.diag(w) + 160 * d.T @ d, np.diag(w)), X); Q = np.fft.rfft(Y[:, :-1], axis=1); Q[:, 2] *= .85; Q[:, 3] *= .35; Q[:, 4:] *= .06; Y = np.fft.irfft(Q, X.shape[1] - 1, axis=1); V[i] = X + (np.concatenate([Y, Y[:, :1]], 1) - X) * k[:, None, None]
        sw, F, n = np.asarray(s.D["sew"]), np.asarray(s.D["F"]), len(V); lab = sp_cc(csr_matrix((np.ones(len(sw)), (sw[:, 0], sw[:, 1])), (n, n)), directed=False)[1]; m = lab.max() + 1; q = lab[F]; E = np.unique(np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]), 1), axis=0); A = csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)); L = (diags(np.asarray(A.sum(1)).ravel()) - A).tocsc()
        Q = np.stack([np.bincount(lab, V[:, k], m) for k in range(3)], 1) / np.bincount(lab, minlength=m)[:, None]; w = 1 + 60.0 * (Q[:, 2] > 1.200); Q = splu((diags(w) + stiff * (L @ L)).tocsc()).solve(Q * w[:, None]); on = smoothstep((V[:, 2] - .840) / .07); V += (Q[lab] - V) * on[:, None]; b = T.Body(s.b1.V, s.b1.F); q = np.nonzero(on > 0)[0]; V[q] = b.push(V[q], .0045, 3)
        X = [V[i] for i in C]; r = np.arange(len(X[0])); k = smoothstep((r - .5) / 2.0) * (1 - smoothstep((r - 17) / 4.0)); m = (X[0][:, -1] + X[1][:, -1]) / 2; m[:, 0] *= 1 - .8 * k; m[:, 1] -= .0020 * k  # the seat seam: straight, narrow, closed
        for i, Y in zip(C, X):
            e = Y[:, -1].copy()
            for j, t in ((2, .52), (3, .20), (4, .06)): Y[:, -j] += (m + (Y[:, -j] - e) - Y[:, -j]) * k[:, None] * [1, 0, 0] + (e - Y[:, -j]) * (t * k)[:, None]
            Y[:, -1] = e + (m - e) * k[:, None]; V[i] = Y
        return V

    SEAT = dict(Left=(((242, .932), (206, .914), (160, .925), (112, .958)), .0105, .0110, .032, 1, .36, .50), Left2=(((236, .868), (196, .858), (150, .872)), .0065, .0110, .030, 1, .40, .40), Right=(((250, .904), (214, .888), (172, .892), (128, .916)), .0100, .0110, .034, 1, .42, .50), Right2=(((222, .990), (186, .972), (142, .980), (106, 1.004)), .0060, .0110, .034, 1, .45, .40))

    def seatfolds(s, V):
        """She has lost eleven kilos since she bought them: the cloth under the seat has nothing in it and falls into loose folds, lower on her right than on her left."""
        V = V.copy()
        for S, sg in (("Left", 1), ("Right", -1)):
            i = s.g.panels[S + "Leg"]["id"]; X = V[i]; o = X[..., :2] - [sg * .086, .010]; r = np.linalg.norm(o, axis=2); o /= r[..., None]; a = np.degrees(np.arctan2(sg * o[..., 0], -o[..., 1])) % 360; h = X[..., 2]; H = creases(a, h, .088, [v for k, v in s.SEAT.items() if k.startswith(S)]) * smoothstep((sg * X[..., 0] - .006) / .020); X[..., :2] += o * H[..., None]; X[..., 2] -= .30 * np.gradient(H, axis=0); V[i] = X
        return V

    def bends(s, V):
        """Where a trouser leg bends all day it keeps the fold: behind the knee it crosses the hollow in a flat Z that is seen in the outline, in front the cloth is a little too long over the kneecap, and over the left shoe it breaks once."""
        V = V.copy()
        for S, sg in (("Left", 1), ("Right", -1)):
            i = s.g.panels[S + "Leg"]["id"][:, :-1]; X = V[i]; c = X.mean(1, keepdims=True); o = X - c; o[..., 2] = 0; r = np.linalg.norm(o, axis=2); o /= r[..., None]; a = np.degrees(np.arctan2(sg * o[..., 0], -o[..., 1])) % 360; h = X[..., 2]; H = creases(a, h, .064, [v for k, v in (*s.KNEE.items(), *s.SHIN.items()) if k.startswith(S)])
            X = X + o * (H * smoothstep((.72 - h) / .05))[..., None]; X[..., 2] -= .35 * np.gradient(H, axis=0); V[i] = X; j = s.g.panels[S + "Leg"]["id"]; k = h.mean(1) < .70; V[j[k, -1]] = X[k, 0]
        return V

    def reflat(s, V):
        """Pads, folds and hem have pulled the cloth about since it was cut: every piece is laid flat again and turned back onto its old pattern, or the weave would be stretched."""
        for p in s.g.panels.values(): P = np.asarray(p["P"], float); a, b = T.flatten(V[p["id"]]).reshape(-1, 2), P.reshape(-1, 2); u, _s, v = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0))); p["P"] = ((a - a.mean(0)) @ (u @ v) + b.mean(0)).reshape(P.shape)

    def ridge(s, V, name, pts, amp, side=1, steep=.0075, soft=.026, across=1, up=.16, tight=1.0, cs=None):
        """One fold with a cause. It starts at the first point, falls off steeply on one side of its crest and softly on the other, narrows and dies out; the nearest line of the cloth is laid on the crest. pts: (x, z), or (column, row) for across 2 and 3; across 1 and 2 run down the rows, 0 and 3 along them; cs: only between these columns."""
        V = V.copy(); i = s.g.panels[name]["id"]; dn = across in (1, 2); i = i if dn else i.T; X = V[i]; P = spline(np.array([[x, 0, z] for x, z in pts], float), 80)[:, [0, 2]]; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); l /= l[-1]; u, v = (2, 0) if dn else (0, 2); pu, pv = (P[:, 1], P[:, 0]) if dn else (P[:, 0], P[:, 1]); o = np.argsort(pu); k = np.arange(X.shape[1]); C, t_ = np.full((2, len(X)), np.nan); c0, c1 = cs or (0, s.g.panels[name]["id"].shape[1] - 1)
        for r in range(len(X)):
            if not dn and not c0 <= r <= c1: continue
            if across > 1:
                if pu.min() <= r <= pu.max(): C[r], t_[r] = np.interp(r, pu[o], pv[o]), np.interp(r, pu[o], l[o])
            else:
                a, b = (c0, c1 + 1) if dn else (0, X.shape[1]); g = (X[r, :, v] - np.interp(X[r, :, u], pu[o], pv[o]))[a:b]; j = np.nonzero(g[:-1] * g[1:] <= 0)[0]
                if len(j): j = j[0]; c = a + j + g[j] / (g[j] - g[j + 1] + 1e-12); q = np.interp(c, k, X[r, :, u]); C[r], t_[r] = (c, np.interp(q, pu[o], l[o])) if pu.min() < q < pu.max() else (np.nan, np.nan)
            if np.isnan(C[r]): continue
            c, y, w = C[r], k - np.round(C[r]), tight * smoothstep(t_[r] / .10) * (1 - smoothstep((t_[r] - .75) / .25)); X[r] = np.stack([np.interp(k + ((c - np.round(c)) * np.exp(-(y / 1.8) ** 2) - .55 * y * np.exp(-(y / 1.7) ** 2)) * w, k, X[r, :, m]) for m in range(3)], 1); C[r] = np.round(c) if w > .5 else c
        V[i] = X; s.V = V; N = s.panel(name)[1]; N = N if dn else N.transpose(1, 0, 2); L = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); d = np.gradient(P, axis=0); f_ = float(np.median(np.abs(d[:, 1 if dn else 0]) / np.linalg.norm(d, axis=1)))
        for r in np.nonzero(~np.isnan(C))[0]: t = t_[r]; w = 1 - .40 * t; q = (L[r] - np.interp(C[r], k, L[r])) * f_ * side / w; h = np.where(q > 0, np.exp(-(np.abs(q) / steep) ** 1.5) - .22 * np.exp(-((q - 2.2 * steep) / (1.1 * steep)) ** 2), np.exp(-(np.abs(q) / soft) ** 1.4)); V[i[r]] += N[r] * (amp * float(smoothstep(t / up) * (1 - smoothstep((t - .40) / .60))) * h)[:, None]
        s.V = V; return V

    # the folded edges: (x, z) from the band down, how high the cloth stands at the band and at its highest, where that is (0..1)
    PLEATS = dict(Left=((((.066, 1.214), (.070, 1.140), (.079, 1.040), (.089, .930), (.095, .800), (.097, .690)), .0036, .0088, .30), (((.104, 1.214), (.108, 1.150), (.116, 1.075), (.121, 1.020)), .0034, .0066, .36)),
                  Right=((((.062, 1.214), (.067, 1.145), (.076, 1.060), (.085, .960), (.091, .850), (.094, .760)), .0036, .0082, .32), (((.099, 1.214), (.104, 1.140), (.113, 1.050), (.119, .985)), .0034, .0070, .34)))  # tex.py sharpens them
    DRAGS = dict(Left=((((.013, .956), (.026, .966), (.040, .980), (.052, .996)), .0040), (((.016, .926), (.030, .915), (.046, .897), (.058, .874)), .0034)), Right=((((.013, .948), (.026, .953), (.040, .961), (.053, .972)), .0038),))

    def pleats(s, V):
        """Two pleats a side, bought for somebody with a belly: each is a fold of the cloth caught in the seam of the band. Its edge lies on top, towards the pocket, sharp as it was sewn; a hand lower it opens, and the longer one runs on as the fold down to the knee. The fly between them lies flat, and the crotch, cut too long for her now, pulls two short folds to the side."""
        for S, sg in (("Left", 1), ("Right", -1)):
            nm = S + "Leg"; X = V[s.g.panels[nm]["id"]]; r = int(np.abs(X[:, 3, 2] - 1.10).argmin()); x, y = sg * X[r, :, 0], X[r, :, 1]; c = np.nonzero((x > .042) & (x < .134) & (y < 0))[0]; n = X.shape[1]; cs = np.unique(np.concatenate([np.arange(n), np.arange(c[0] - 1, c[-1] + 1.01, 1 / 3)]).round(6)); s.g, V = recols(s.g, V, nm, cs)
            i = s.g.panels[nm]["id"]; X = V[i]; x, z = sg * X[..., 0], X[..., 2]; s.V = V; N = s.panel(nm)[1]; H = np.zeros_like(x); L = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); k = np.arange(X.shape[1])
            for P, a0, a1, top in s.PLEATS[S]:
                q = spline(np.array([[a, 0, b] for a, b in P], float), 80)[:, [0, 2]][::-1]
                for j in range(len(X)):
                    g = x[j] - np.interp(z[j], q[:, 1], q[:, 0]); m = np.nonzero((g[:-1] <= 0) & (g[1:] > 0) & (X[j, :-1, 1] < 0))[0]
                    if not len(m): continue
                    m = m[0]; e = np.interp(m + g[m] / (g[m] - g[m + 1]), k, L[j]); t = np.interp(z[j], [q[0, 1], q[-1, 1]], [1, 0]); d = L[j] - e; w = .0020 + .0150 * smoothstep((t - .16) / .60); so = .024 + .012 * t
                    a = np.where(t < top, a0 + (a1 - a0) * smoothstep(t / top), a1 * (1 - smoothstep((t - top) / (1 - top))) ** 1.15); H[j] += a * np.where(d < 0, np.exp(-(np.abs(d) / so) ** 1.7), 1 - smoothstep(d / w)) - a * .34 * smoothstep((t - .05) / .2) * np.exp(-((d - 1.9 * w) / (1.1 * w)) ** 2)
            V[i] = X + N * (H * smoothstep((x - .024) / .018))[..., None]
            for P, a in s.DRAGS[S]: V = s.ridge(V, nm, [(sg * a_, b_) for a_, b_ in P], a, side=1, steep=.0095, soft=.026, across=0, up=.22)
        return V

    def breaks(s, X, l, S):
        """Cut long enough for a shoe: in front the hem rests on the instep, dented and a little higher, behind it hangs a finger lower over the heel. So the leg gives way once, just above the turn-up, in a fold that climbs to the outside, and a smaller one crosses above it; on her right less than on her left. Behind it hangs straight."""
        z = X[..., 2]; X = X.copy(); X[..., 2] = z - .037 * smoothstep((.48 - z) / .34); X[..., 1] -= .012 * smoothstep((.40 - z) / .28); o = X - X.mean(1, keepdims=True); o[..., 2] = 0; o /= np.linalg.norm(o, axis=2)[..., None]; l = np.asarray(l)[:, None]; a0, am = (.30, 1.0) if S == "Left" else (-.35, .35)
        h = X[-1, :, 2]; k = float(np.polyfit(o[-1, :, 1], h, 1)[0]); a_ = np.angle(np.exp(1j * (np.arctan2(o[..., 0], -o[..., 1]) - a0))); a = np.abs(a_); up = np.tanh(a_ / .8) * (1 if S == "Left" else -1); X[..., 2] += (-k * o[..., 1] + am * .0065 * np.exp(-(a / .62) ** 2) - .0075 * np.clip(o[..., 1], 0, 1) ** 1.4) * smoothstep((.20 - l) / .17)
        w = am * np.exp(-(a / .84) ** 2); q = l - (.078 if S == "Left" else .090) - .044 * up; q2 = l - (.128 if S == "Left" else .134) + .034 * up; X[..., 2] -= .0050 * w * np.exp(-(q / .016) ** 2)
        edge = lambda q, u, v: np.where(q < 0, np.exp(-(np.abs(q) / u) ** 1.8), np.exp(-(np.abs(q) / v) ** 1.4))  # steep below the crest, soft above it
        return X

    def onshoe(s, X, S):
        """A turn-up is folded level: in front it touches the shoe and the leg breaks once above it."""
        B, vt = s.lowshoe(S); U, t = np.meshgrid(np.linspace(-1, 1, 81), np.linspace(.15, 1, 16)); G = B.p(U.ravel(), (vt(U.ravel()) * t.ravel())).reshape(16, 81, 3); F = T.grid_faces(16, 81); b = T.Body(G.reshape(-1, 3), F); c = G.mean((0, 1)); b = b if ((b.V - c) * b.N).sum() > 0 else T.Body(G.reshape(-1, 3), F[:, ::-1]); Q = X.reshape(-1, 3).copy(); lo = np.nonzero(Q[:, 2] < .20)[0]; mv = np.zeros(len(Q))
        e, n, _c = b.dist(Q[lo], 8); near = b.t.query(Q[lo])[0] < .03; o = Q[lo] - Q[lo].mean(0); o[:, 2] = 0; o /= np.linalg.norm(o, axis=1)[:, None]; mv[lo] = np.maximum(.0062 - e, 0) * near / np.maximum((n * o).sum(1), .5); M = mv.reshape(X.shape[:2])
        for _ in range(10): M = np.maximum(M, .25 * (np.roll(M, 1, 1) + np.roll(M, -1, 1)) + .25 * (np.concatenate([M[1:], M[-1:]]) + np.concatenate([M[:1], M[:-1]])))
        P = X - X.mean(1, keepdims=True); P[..., 2] = 0; P /= np.linalg.norm(P, axis=2)[..., None]; return X + P * np.minimum(M, .022)[..., None]

    def fold(s, X, w, prof, wob=0.0, seam=0.0, press=None, wave=0.0, **k):
        """See hero.turned."""
        return turned(X, prof, wob, seam, press, wave, **k)

    def turnups(s, w=.038):
        """Four centimetres of the same wool turned up and pressed: the hem has a thickness and falls straight."""
        for S in ("Left", "Right"):
            X = s.Vt[s.gt.panels[S + "Leg"]["id"]][::-1]; du = np.roll(X[:, :-1], -1, 1) - np.roll(X[:, :-1], 1, 1); X = X[:, :-1]; dv = np.gradient(X, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=2)[..., None]; o = X - X.mean(1, keepdims=True); n *= np.sign((n * o).sum()); l = np.concatenate([np.zeros((1, X.shape[1])), np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=2), axis=0)]); G = []
            for _ in range(3): n = .25 * np.roll(n, 1, 1) + .5 * n + .25 * np.roll(n, -1, 1)
            fi = np.degrees(np.arctan2((1 if S == "Left" else -1) * o[0, :, 0], -o[0, :, 1])); near = lambda q, w_: np.exp(-(((fi - q + 180) % 360 - 180) / w_) ** 2); sn = lambda q, k=1: np.sin(k * fi * DEG + q)
            gape, lift = (.0020 * near(128, 40) + .0022 * near(262, 30) - .0010 * near(0, 40), .060 * sn(-.7) + .030 * sn(1.4, 2)) if S == "Left" else (.0024 * near(215, 40) + .0012 * near(62, 28) - .0010 * near(0, 40), .055 * sn(2.1) + .030 * sn(-.5, 2))  # folded up by hand: it gapes at one place and lies flat at another
            for a, h in ((.014, -.0014), (.003, -.0014), (-.0008, -.0006), (-.0014, .0006), (-.0008, .0018), (.003, .0024), (.012, .0025), (.022, .0026), (.031, .0028), (w - .0008, .0030), (w, .0025), (w - .0004, .0016), (w - .0045, -.0030)):  # its inner edge is sewn to the leg: nobody looks down between the two
                av = np.maximum(a, 0) * (1 + lift * (h > .001)); h = h + gape * smoothstep((a - .008) / .022) * (h > .001); p = np.stack([[np.interp(av[c], l[:, c], X[:, c, k]) for k in range(3)] for c in range(X.shape[1])]); m = np.stack([[np.interp(av[c], l[:, c], n[:, c, k]) for k in range(3)] for c in range(X.shape[1])]); m /= np.linalg.norm(m, axis=1)[:, None]; d = X[0] - X[1]; d /= np.linalg.norm(d, axis=1)[:, None]; G.append(p + d * max(-a, 0) + m * np.reshape(h, (-1, 1)))
            G = np.array(G); i = np.arange(G.shape[0] * G.shape[1]).reshape(G.shape[:2]); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); V = G.reshape(-1, 3); q = 6 * G.shape[1]; f_ = F[q]; F = F if np.cross(V[f_[1]] - V[f_[0]], V[f_[3]] - V[f_[0]]) @ (V[f_[0]] - G[6].mean(0)) > 0 else F[:, ::-1]; s.P.put("turnup" + S, V, F, CLOTHC, 0, 1, .9)

    def strip(s, Q, S, hw, h, side=None, ends=(None, None), n0=44, n=150, it=(260, 60), free=.12):
        """A loaded strap: the shortest way over the cloth, straight across its width, never inside the cloth. side(c): what holds it from slipping. ends: width directions it takes at the rings."""
        xs = np.linspace(-1, 1, 5)[:, None, None]; c = np.array(Q, float); a, b = c[0].copy(), c[-1].copy(); un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
        def frame(c, tau):
            N = S.dist(c, 24)[1]
            for _ in range(6): N[1:-1] = .25 * N[:-2] + .5 * N[1:-1] + .25 * N[2:]
            t = un(np.gradient(c, axis=0)); B = un(np.cross(N, t)); N = np.cross(t, B); co, si = np.cos(tau)[:, None], np.sin(tau)[:, None]; B, N = B * co + N * si, N * co - B * si; al = np.append(0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1)))
            for e, d in ((ends[0], al), (ends[1], al[-1] - al)):
                if e is not None: k = smoothstep(1 - d / free)[:, None]; q = np.asarray(e, float) * np.sign((B[np.argmin(np.abs(d - free))] @ np.asarray(e, float))); B = un(B * (1 - k) + q * k); B = un(B - t * (B * t).sum(1)[:, None]); N = np.cross(t, B)
            return t, B, N
        for m, k in ((n0, it[0]), (n, it[1])):
            c = resample(c, m); tau = np.zeros(m)
            for q in range(k + 12):
                if q < k:
                    for _ in range(4): c[1:-1] += .5 * (.5 * (c[:-2] + c[2:]) - c[1:-1])
                    if side is not None: c = side(c)
                    c[0], c[-1] = a, b
                t, B, N = frame(c, tau); A = c + B * hw * xs; e = S.dist(A, 6)[0]; pen = np.maximum(h - e, 0); lift = .5 * pen.max(0) + .5 * pen.mean(0); tl = (pen * xs[..., 0]).sum(0) / (2.5 * hw)
                if q >= k: lift = np.maximum.reduce([lift, np.roll(lift, 1) * .8, np.roll(lift, -1) * .8])
                for v in (lift, tl): v[1:-1] = .25 * v[:-2] + .5 * v[1:-1] + .25 * v[2:]
                tau = np.clip(tau * .97 + tl * .6, -.45, .45)
                for _ in range(2): tau[1:-1] = .25 * tau[:-2] + .5 * tau[1:-1] + .25 * tau[2:]
                c = c + N * lift[:, None]; c[0], c[-1] = a, b
        t, B, N = frame(c, tau); return c, N, B

    def press(s, names, S, c, N, B, hw, h, depth=.0035, soft=0):
        """The cloth gives way under a loaded strap: where it lies on, strap and cloth go in together, beside it the cloth stands up again."""
        c0 = c.copy(); m = len(c); w = smoothstep((np.arange(m) - 5) / 8) * smoothstep((m * .40 - np.arange(m)) / 14) * soft
        for _ in range(600 if soft else 0): L = ((.5 * (c[:-2] + c[2:]) - c[1:-1]) * N[1:-1]).sum(1); c[1:-1] += N[1:-1] * (.5 * L * w[1:-1])[:, None]
        c = c0 + N * np.clip(((c - c0) * N).sum(1), -.014, .004)[:, None]
        g = S.dist(c, 8)[0] - h; k = smoothstep((.0050 - g) / .0040); k[:6] = 0; k[-6:] = 0
        for _ in range(8): k[1:-1] = .25 * k[:-2] + .5 * k[1:-1] + .25 * k[2:]
        c = c - N * (depth * k)[:, None]; t = cKDTree(c)
        for nm in names:
            V, F, *r = s.P[nm]; V = np.array(V, float); th = r[1]; d, i = t.query(V); q = V - c[i]; x, y = np.abs((q * B[i]).sum(1)), (q * N[i]).sum(1); e = np.maximum(x - hw - .001, 0); lim = -(th / 2 + .0007) + .010 * (e / .010) ** 1.5; m = (d < .06) & (np.abs(y) < .030); V += N[i] * (np.where(m, np.minimum(y, lim), y) - y)[:, None]; s.P[nm] = (np.asarray(V, np.float32), F, *r)
        return c

    def ringstrap(s, name, c, N, B, w, th, wire, turn=.050):
        """Strap whose two ends go round a wire, fold back on the outside and are riveted. Returns the centres of the two bars and the rivets."""
        t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; al = np.append(0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))); P, M, W, bars, riv = [], [], [], [], []; R = wire + th
        def end(c, N, B, t, al):  # seen from the ring: back along the outside, round the wire, then the strap itself
            q = np.linspace(turn, .001, 9); k = lambda A: np.stack([np.interp(q, al, A[:, j]) for j in range(3)], 1); gap = np.interp(q, [0, .012, turn], [2 * wire, .0006, .0003]); up = k(c) + k(N) * (2 * th + gap)[:, None]; cb = c[0] + N[0] * R - t[0] * .0006; an = np.linspace(90, -90, 9)[1:-1] * DEG; lp = cb - t[0] * (np.cos(an) * R)[:, None] + N[0] * (np.sin(an) * R)[:, None]; nl = (cb - lp) / R; bars.append(cb)
            for z in (.017, .036): p = np.array([np.interp(z, al, c[:, j]) for j in range(3)]); n = np.array([np.interp(z, al, N[:, j]) for j in range(3)]); riv.append((p + n * (2 * th + .0007), n))
            return np.concatenate([up, lp]), np.concatenate([-k(N), nl]), np.concatenate([k(B), np.repeat(B[:1], 7, 0)])
        a = end(c, N, B, t, al); b = end(c[::-1], N[::-1], B[::-1], -t[::-1], (al[-1] - al)[::-1])
        C = np.concatenate([a[0], c, b[0][::-1]]); n = np.concatenate([a[1], N, b[1][::-1]]); u = np.concatenate([a[2], B, b[2][::-1]]); ww = np.full(len(C), w); ww[0] = ww[-1] = w * .72; V, F = s.ribbon(None, C, n, ww, th, up=u); s.P.put(name, V, F, LEATHER, 0, 0, .68); return bars, riv

    def bandz(s, a):
        """How far the waistband lies above its mean height at the angle a (0 in front, positive on her left): it is higher behind, the four ends of the braces carry it, between them it sags, and in front the button lets it down."""
        a = np.angle(np.exp(1j * np.asarray(a, float))) / DEG; g = lambda c, w, h: h * np.exp(-((a - c) / w) ** 2); return .010 * np.maximum(-np.cos(a * DEG), 0) + g(41, 15, .0072) + g(-41, 15, .0056) + g(149, 14, .0050) + g(-149, 14, .0060) - g(92, 26, .0066) - g(-94, 27, .0052) - g(4, 17, .0036)

    def waist(s):
        """The waistband lies on the shirt in front and at the sides, no belt: braces hold the trousers up. They were bought eleven kilos ago, so behind, where the braces lift it, the band stands off by a finger."""
        P = np.concatenate([np.asarray(s.P[k][0]) for k in ("pshirt", "ptrousers")]); q = P[(np.abs(P[:, 2] - 1.205) < .018) & (np.hypot(P[:, 0], P[:, 1]) < .22)]; c = np.append((q[:, :2].min(0) + q[:, :2].max(0)) / 2, 1.205); R = T.hull_radius(q[:, :2], c[:2]) + .0026; skin = lambda z: (lambda b_: T.hull_radius(b_[(np.abs(b_[:, 2] - z) < .012) & (np.hypot(b_[:, 0], b_[:, 1]) < .22)][:, :2], c[:2]))(s.b1.V); K0, K1 = skin(1.205), skin(1.265); gp = 1 - smoothstep(((np.pi - np.abs(T.TH)) / DEG - 20) / 44); R = np.minimum(R, K0 + .0080) * (1 - gp) + (R + .0035) * gp + .0030 * np.exp(-((np.abs(T.TH) / DEG - 92) / 24) ** 2); m = len(R); o = np.stack([np.sin(T.TH), -np.cos(T.TH), 0 * T.TH], 1); L = c + o * R[:, None]; up = np.array([0, 0, 1.0]); L[:, 2] += s.bandz(T.TH) - .004 * gp; X = np.array([L + up * .012 - o * .0030, L + up * .018 - o * .0022, L + up * .019 + o * .0006, L + up * .017 + o * .0020, L - up * .016 + o * .0019, L - up * .019 + o * .0009, L - up * .0186 - o * .0062]); i = np.arange(7 * m).reshape(7, m); s.P.put("waistband", X.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4), CLOTHC, 0, 0, .9); s.bandL, s.bando = L, o; s.bandout = (X[2:6].reshape(-1, 3), np.stack([i[:3], np.roll(i, -1, 1)[:3], np.roll(i, -1, 1)[1:4], i[1:4]], -1).reshape(-1, 4))
        for nm, inn in (("pshirt", .0048), ("ptrousers", .0038)):  # shirt and trousers go in behind it
            V, F, *r = s.P[nm]; V = np.array(V, float); d = V[:, :2] - c[:2]; a = np.arctan2(d[:, 0], -d[:, 1]); rr = np.hypot(*d.T); Rb = np.interp(a, np.append(T.TH, np.pi), np.append(R, R[0])); zb = c[2] + s.bandz(a); up_ = np.maximum(V[:, 2] - zb - .017, 0); dn = np.maximum(zb - .019 - V[:, 2], 0); lim = Rb - inn + (up_ * 1.3 if nm == "pshirt" else np.maximum(dn - .005, 0) * .95); V[:, 2] = np.minimum(V[:, 2], zb + (.013 if nm == "ptrousers" else 9)); m_ = (rr < .19) & (np.abs(V[:, 2] - zb) < .055) & (rr > lim); V[m_, :2] = c[:2] + d[m_] * (lim[m_] / rr[m_])[:, None]; on = lambda q: np.interp(a, np.append(T.TH, np.pi), np.append(q, q[0]))
            if nm == "pshirt":  # behind it is tucked in close to her back, elsewhere it blouses over the edge of the band
                rr = np.hypot(*(V[:, :2] - c[:2]).T); u_ = V[:, 2] - zb; k_ = on(K0) + (on(K1) - on(K0)) * np.clip(u_ / .060, -.3, 2.0) + .0060; t_ = rr + np.minimum(k_ - rr, 0) * on(gp) ** .5 * (1 - smoothstep((u_ - .055) / .070)) * smoothstep((u_ + .060) / .030); t_ += np.maximum(Rb + .0055 - t_, 0) * np.exp(-((u_ - .033) / .013) ** 2) * (1 - on(gp)) ** 2; t_ = np.where(rr < .19, t_, rr); t_ += np.maximum(Rb - .0064 + .10 * np.maximum(u_ - .02, 0) - t_, 0) * np.exp(-((np.pi - np.abs(a)) / DEG / 24) ** 2) * smoothstep((u_ + .030) / .020) * (1 - smoothstep((u_ - .045) / .055)) * (rr < .19); V[:, :2] = c[:2] + (V[:, :2] - c[:2]) * (t_ / np.maximum(rr, 1e-6))[:, None]  # and under the crossing of the braces it fills the hollow
            if nm == "ptrousers": rr = np.hypot(*(V[:, :2] - c[:2]).T); e_ = np.maximum(zb - .019 - V[:, 2], 0); w_ = (1 - smoothstep(e_ / .030)) * (V[:, 2] < zb - .012) * (rr < .19) * (rr > 1e-6); V[:, :2] += (V[:, :2] - c[:2]) * (w_ * np.maximum(Rb - .0032 + .30 * e_ - rr, 0) / np.maximum(rr, 1e-6))[:, None]; rr = np.hypot(*(V[:, :2] - c[:2]).T); d = V[:, :2] - c[:2]  # every fold is caught in the seam of the band
            if nm == "ptrousers": g_ = on(gp) * smoothstep((V[:, 2] - zb + .060) / .045) * (rr < .19) * (rr < lim); V[:, :2] += d * (g_ * (lim / np.maximum(rr, 1e-6) - 1))[:, None]  # the trousers are sewn to it and stand off with it, the shirt stays on her back
            s.P[nm] = (np.asarray(V, np.float32), F, *r)
        V, F, *r = s.P["pshirt"]; V = np.array(V, float); B = T.Body(np.asarray(s.P["ptrousers"][0], float), np.asarray(s.P["ptrousers"][1])); B.N *= np.sign((B.N * ((B.V - [0, .02, 1.0]) * [1, 1, 0])).sum()); i = np.nonzero((V[:, 2] < 1.202) & (np.hypot(V[:, 0], V[:, 1]) < .22))[0]
        for _ in range(5): e, n, _c = B.dist(V[i], 6); V[i] -= n * np.maximum(e + .0036, 0)[:, None]
        s.P["pshirt"] = (V.astype(np.float32), F, *r)  # what is tucked in stays inside
        th_ = np.linspace(21, -8.5, 15) * DEG; Rf = np.interp(th_, T.TH, R); o_ = np.stack([np.sin(th_), -np.cos(th_), 0 * th_], 1); C_ = c + o_ * (Rf - .0032 + .0052 * smoothstep((19 * DEG - th_) / .13) + .0010 * smoothstep((8 * DEG - th_) / .12))[:, None] + up * s.bandz(th_)[:, None]; q_ = np.linspace(0, 1, 15); s.ribbon("bandend", C_, o_, .0372 * np.where(q_ > .86, np.sqrt(np.clip(1 - ((q_ - .86) / .165) ** 2, .1, 1)), 1), .0021, CLOTHC, .9, up=up)
        k = 11; s.P.put("bracebutton900", *button(C_[k] + o_[k] * .0030, o_[k], .0072), HORN, 0, 0, .35)

    def braces(s):
        """Button braces over the shirt, crossed behind: loaded webbing that lies on the linen with its whole width and presses a shallow bed into it."""
        s.P.put("_band", *s.bandout, CLOTHC); S = s.surface("pshirt", "_band"); s.P.pop("_band"); z0 = 1.200
        front = lambda x: S.drop(np.array([[x, -.20, z0 + s.bandz(np.arctan2(x, .090))]]), .0025)[0]; first = None
        for k, q in ((0, 1), (1, -1)):
            sh = S.drop(np.array([[q * .098, .012, 1.62]]), .0025)[0]; end = S.drop(np.array([[-q * .062, .22, z0 + s.bandz(np.arctan2(-q * .062, -.100)) + .002]]), .0025)[0]; Q = resample(spline([front(q * .082), front(q * .084) * [1, 1, 0] + [0, 0, 1.36], front(q * .090) * [1, 1, 0] + [0, .010, 1.50], sh, [q * .080, .100, 1.50], [q * .030, .105, 1.38], end], 90), 90)
            def hold(c): c[:, 0] += (q * .097 - c[:, 0]) * .30 * np.exp(-((c[:, 2] - 1.60) / .060) ** 2); return c  # the slope of the shoulder keeps it where it is
            Q, N, B = s.strip(Q, S, .0150, .0012, hold, n=90, it=(120, 40)); Q = s.press(("pshirt",), S, Q, N, B, .0150, .0012, depth=.0026)
            if k: d_ = cKDTree(first).query(Q)[0]; Q = Q + N * (.0024 * (1 - smoothstep((d_ - .014) / .024)) * (Q[:, 2] < 1.45))[:, None]  # one lies over the other where they cross
            else: first = Q.copy()
            V, F = s.ribbon("", Q[6:-6], N[6:-6], .030, .0021, up=B[6:-6]); m_ = len(Q) - 12; hh = np.tile(np.array([-.0026, .0014, .0024, .0025, .0025, .0024, .0014, -.0026]), m_); d, n_ = s.surface("pshirt", "waistband").dist(V, 8)[:2]; e_ = np.repeat(smoothstep((np.minimum(np.arange(m_), np.arange(m_)[::-1]) + 1) / 3), 8)
            if k: hh = hh + .0024 * (1 - smoothstep((cKDTree(first).query(V)[0] - .020) / .020)) * (V[:, 2] < 1.45)
            s.P.put("brace%d" % k, V + n_ * (np.clip(hh - d, -.006, .006) * e_)[:, None], F, "#4a4a44", 0, 0, .85)  # webbing gives way across its width: both edges lie on the linen
            for a, m in ((0, slice(0, 9)), (1, slice(len(Q) - 9, len(Q)))):
                s.ribbon("bracetab%d%d" % (k, a), Q[m] + N[m] * .0014, N[m], .021, .0022, LEATHER); j = 1 if a == 0 else -2; b_ = np.cross(N[j], [0, 0, 1.0]); [s.P.put("bracebutton%d%d%d" % (k, a, e > 0), *button(Q[j] + N[j] * .0036 + b_ * .0048 * e, N[j], .0046), HORN, 0, 0, .35) for e in (-1, 1)]

    def bare(s):
        s.skin(); s.eyes(); s.shirt(); s.trousers(); s.waist(); s.shirtbuttons(); Plain.boots(s); s.socks(); s.braces(); s.hair()


class Tweed(Under):
    """What she owned on the day she was dismissed: a jacket bought for a taller man, the right sleeve unpicked above the elbow."""
    ROLL = 15  # without the garter the turned-up edge lies straight on the sleeve
    COATKW = dict(d=.0065, pad=(.005, .004), wide=(.026, .024), hem=(lambda a: .7665 + .012 * np.cos(a * DEG) - .047 * np.exp(-((a - 68) / 60) ** 2) + .006 * (a / 180) ** 2, lambda a: .7665 + .012 * np.cos(a * DEG) + .034 * np.exp(-((a - 88) / 46) ** 2) + .004 * (a / 180) ** 2), flare=two(flat(.030), flat(.024)), sleeve=(1.035, .300), scut=(None, None), sopen=(0, 0), overlap=(.046, .036), neck_open=.10, vopen=(.004, .008), zbreak=1.199, roll=True, cut=((1.006, .112, .040), (1.006, .100, .040)), over=.0055, cuffr=.0470, folds=(5.5, .0024, .0060),
                  belt=False, ease_waist=.006, ease_free=(.006, .018), ease_hip=.017, ease_above=.020, sleeve_ease=.024, cuff_ease=.024, vent=.50, sweep=(0, 0), nl=50, zk=1.105, zh=.96, st=((.212, .012, 1.487), (.208, .012, 1.487)))
    CUFF = .018; BTN = (1.244, 1.130, 1.018); GORGE = 6; LAPEL = 7; SOCK = .080; LINE = ([-.066, -.045, -.015, .015, .040, .064, .090], [.106, .103, .094, .093, .104, .127, .142]); LOW = .026; PADS = (.004, .007)

    def jacket(s, frames=64):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); g = C.coat(m2, T.Trunk(m2), s.J, **s.COATKW); pt = {S: g.panels[S + "Front"]["X"] for S in ("Left", "Right")}; c = {S: int(np.abs(pt[S][g.va + 14, :, 0]).argmin()) for S in pt}
        for z in s.BTN: a, b = (int(np.abs(pt[S][:, c[S], 2] - z).argmin()) for S in ("Left", "Right")); g.sew(g.ids["LeftF"][a:a + 1, c["Left"]], g.ids["RightF"][b:b + 1, c["Right"]])
        for S in ("Left", "Right"):  # collar seam and canvas: the neckline stays where the tailor put it, the fold of the lapel nearly so
            i, b_ = g.ids[S + "F"], g.ids[S + "B"]; nk = g.ids[S + "nk"]; r1 = g.va + s.LAPEL; g.pin["neck" + S] = (np.concatenate([i[:s.GORGE + 1, 0], b_[0, :nk + 1], i[0, :4], b_[0, nk:nk + 3]]), 1.0); g.pin["fold" + S] = (i[s.GORGE + 1:r1 + 1, 0], .55); g.pin["canvas" + S] = (i[1:r1 + 1, 1:7].ravel(), .10)
            g.pin["edge" + S] = (i[r1:, :6].ravel(), np.repeat(np.array([[.80, .78, .72, .60, .45, .25]]), len(i) - r1, 0).ravel())  # facing and canvas: the front edges stay flat and shut
        D, V = f.drape("j_coat_a", g, s.M, [(m1.V, m1.F)], legs=.15, frames=frames, quality=8, bend=.32, gsm=.45); D["F"] = f.outward(D, V, g, s.J2); s.g, s.D = g, D; V = s.relax(V, (((0, 0, 1.22), .62, 4), ((0, .10, 1.40), .22, 5), ((-.20, .02, 1.42), .12, 8), ((.178, .055, 1.362), .075, 5), ((.178, -.030, 1.362), .070, 5), ((-.178, .055, 1.362), .070, 4)))  # an iron, not a new jacket
        arm = m1.bone(("LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand", "Thumb", "Index", "Middle", "Ring", "Little")) > .5; sg_ = np.sign((T.Body(m1.V, m1.F).N * (m1.V - [0, 0, 1.2])).sum()); V = V.copy()
        V = s.hang(s.waist_in(V, m2)); s.V = V; V = s.droop(V)
        for sel, want in ((~arm, False), (arm, True)) * 3:  # the trunk pushes the body of the jacket, the arm its sleeve, never one the other
            F_ = np.asarray(m1.F); F_ = F_[sel[F_].all(1)]; u_ = np.unique(F_); m_ = np.full(len(sel), -1); m_[u_] = np.arange(len(u_)); B = T.Body(m1.V[u_], m_[F_]); B.N *= sg_; q_ = np.concatenate([p_["id"].ravel() for k_, p_ in g.panels.items() if ("Sleeve" in k_) == want])
            for _ in range(4): e, n, _c = B.dist(V[q_], 6); near = B.t.query(V[q_])[0]; V[q_] += n * (np.clip(.0030 - (0 if want else .0140) * np.exp(-((V[q_, 2] - 1.205) / .085) ** 2) * smoothstep((V[q_, 0] - .060) / .05) - e, 0, .012) * smoothstep((.060 - near) / .02))[:, None]  # at the waist the shirt gives way, not the jacket
            if want: V = s.relax(V, (((.178, .055, 1.362), .070, 3), ((.178, -.030, 1.362), .060, 2), ((-.178, .055, 1.362), .060, 2)))
        V = s.sink(s.unpicked(s.elbow(s.cuff(V)))); s.V = V; V = s.hemline(s.front_edge(V)); s.V = V; s.V = V = s.shut(V); s.V = V = s.corner(s.calm(V)); s.V = V = s.load(s.pull(s.fallen(V))); g, D = s.g, s.D
        X = V[g.panels["LeftSleeve"]["id"]][::-1][:, :-1]; w = .043; un_ = X[0] - X[0].mean(0); un_ = smoothstep((-un_[:, 2] / np.linalg.norm(un_, axis=1) + .1) / .9); G, F_ = s.fold(X, w, ((.016, -.0018), (.0050, -.0018), (.0006, -.0012), (-.0010, -.0002), (-.0014, .0008), (-.0009, .0022), (.0030, .0035), (.012, .0040), (.023, .0041), (.033, .0042), (w - .0032, .0043), (w - .0009, .0041), (w, .0032), (w - .0006, .0020), (w - .0012, .0004), (w - .0062, -.0026)), .19, seam=.0008, wave=.0005, lo=.0030, least=.0035, sag=.0036 * un_); s.P.put("jturn", G, F_, "#5e5445", 0, 1, .8)  # a hand too long: turned back once, so the sleeve shows its lining and an inch of her own cuff
        ax = s.J2["LeftHand"] - s.J2["LeftLowerArm"]; ax /= np.linalg.norm(ax); bw = T.Body(s.b1.V, s.b1.F)
        for k in ("lcuff", "lcuffb"): q = s.P[k]; Y = np.asarray(q[0], float); Y = bw.push(Y, .0022, 3) if k == "lcuff" else Y; s.P[k] = (Y.astype(np.float32), *q[1:])
        s.reflat(V); W, F = f.weld(D, V); s.P.put("jacket", W, F, TWEED, .0032, 1, .95); s.P.inside("jacket", TWEED2); s.W, s.F = W, F; s.weave()
        # shirt sleeve ends inside the jacket sleeve
        q = s.gs.panels["LeftSleeve"]["id"]; q = s.Vs[q[:35]].reshape(-1, 3); W2, F2, *r = s.P["pshirt"]; far = cKDTree(q).query(W2)[0] > .0015
        ax = (s.J2["LeftHand"] - s.J2["LeftLowerArm"]); u = (W2 - s.J2["LeftLowerArm"]) @ ax / (ax @ ax); k = smoothstep((.66 - u) / .08) * (W2[:, 0] > .24)
        cen = s.J2["LeftLowerArm"] + ax * u[:, None]; r_ = W2 - cen; W2 = cen + r_ * (1 - .12 * k)[:, None]; sl = s.g.panels["LeftSleeve"]["id"]; B = T.Body(s.V[sl].reshape(-1, 3), T.grid_faces(*sl.shape)); cs = s.V[sl].mean(1); B.N *= np.sign((B.N * (B.V - np.repeat(cs, sl.shape[1], 0))).sum()); arm_ = W2[:, 0] > .24
        for _ in range(4): h_, n_, _c = B.dist(W2, 6); near = B.t.query(W2)[0] < .030; W2 = W2 - n_ * (np.clip(h_ + .0046, 0, .012) * (arm_ & near))[:, None]
        s.P["pshirt"] = (W2, [t for t in F2 if far[list(t)].any()], *r)

    def weave(s, name="jacket"):
        W = s.P[name][0]; n1, n2 = noise(W, .16, 51), noise(W, .02, 52); rgb = np.tile(hexc(TWEED), (len(W), 1)) * (1 + .10 * n1 + .12 * n2)[:, None]; s.P.paint(name, np.clip(rgb, 0, 1))

    def cuff(s, V):
        """A man's sleeve on her arm: from the elbow on a plain wide tube that rests on the forearm and hangs open below it, two soft folds where the elbow bends."""
        V = V.copy(); i = s.g.panels["LeftSleeve"]["id"]; X = V[i]; D = s.g.panels["LeftSleeve"]["X"]; n = len(D); t = np.linspace(0, 1, n); a, e, w_ = s.J2["LeftElbow"] if "LeftElbow" in s.J2 else s.J2["LeftLowerArm"], s.J2["LeftHand"], s.J2["LeftHand"]; ax = e - a; ax /= np.linalg.norm(ax); dn = np.array([0, 0, -1.0]); dn -= ax * (dn @ ax); dn /= np.linalg.norm(dn); sd = np.cross(ax, dn)
        c = D.mean(1, keepdims=True); q = D - c; al, u, v = q @ ax, q @ dn, q @ sd; sh = .0560 * smoothstep((t - .50) / .50) ** .8; al = al - sh[:, None]; P_ = s.g.panels["LeftSleeve"]["P"]; P_[..., 1] -= np.sign(P_[-1, 0, 1] - P_[0, 0, 1]) * sh[:, None]; ph = np.arctan2(v, u); r = np.hypot(u, v); k = smoothstep((t - .52) / .24)[:, None]; hang = (np.interp(t, [.5, 1], [.004, .0150]))[:, None, None] * dn
        fold = .0036 * np.sin(ph * 2 + 9.0 * t[:, None] + .6) * np.exp(-((t[:, None] - .62) / .16) ** 2) + .0022 * np.sin(ph * 3 - 14 * t[:, None]) * np.exp(-((t[:, None] - .84) / .12) ** 2); flat = 1 - .10 * np.cos(2 * ph)  # the tube lies a little flat: wider across than deep
        r = r * (1 + smoothstep((t - .70) / .26)[:, None] * (.050 * np.sin(2 * ph + 2.1) + .045 * np.sin(3 * ph + .4 + 2.0 * t[:, None]) - .085 * np.exp(-(np.angle(np.exp(1j * (ph - 2.35))) / .42) ** 2) - .060 * np.exp(-(np.angle(np.exp(1j * (ph + 1.75))) / .34) ** 2))); al = al + (.0060 * np.sin(ph + 2.4) + .0032 * np.sin(2 * ph + .5)) * smoothstep((t - .80) / .2)[:, None]; Y = c + hang + ax * al[..., None] + (dn * np.cos(ph)[..., None] + sd * np.sin(ph)[..., None]) * (r * flat + fold)[..., None]; V[i] = X * (1 - k[..., None]) + Y * k[..., None]; return V

    def droop(s, V):
        """Shoulders cut for a broader man: past her own bone nothing carries the cloth, the outer four centimetres drop."""
        V = V.copy(); ax, z = np.abs(V[:, 0]), V[:, 2].copy(); a = smoothstep((ax - .186) / .052) * smoothstep((z - 1.385) / .085); V[:, 2] -= (.0205 + .0025 * (V[:, 0] < 0)) * a; return V

    # her shoulder seen from the front, sideways and up from the joint: flat as far as the bone, over it, down to the seam and on into the sleeve in one line
    SLOPE = dict(Left=((-.0513, .0862), (-.0213, .0785), (.0027, .0705), (.0187, .0633), (.0312, .0545), (.0417, .0435), (.0509, .0295), (.0599, .0118), (.0687, -.0072), (.0782, -.0287), (.0877, -.0505), (.0967, -.0717), (.1062, -.0937)),
                 Right=((-.0513, .0871), (-.0213, .0790), (.0007, .0705), (.0157, .0625), (.0280, .0525), (.0380, .0405), (.0467, .0253), (.0549, .0063), (.0622, -.0132), (.0689, -.0327), (.0757, -.0517), (.0817, -.0672)))

    def sink(s, V):
        """The pads were made for the shoulders of a taller man. Here the seam lies two fingers past her bone and tips down. This is the cloth without its padding; corner() puts that back."""
        V = V.copy(); F, sw, n = np.asarray(s.D["F"]), np.asarray(s.D["sew"]), len(V); lab = sp_cc(csr_matrix((np.ones(len(sw)), (sw[:, 0], sw[:, 1])), (n, n)), directed=False)[1]; m = lab.max() + 1; cnt = np.bincount(lab, minlength=m)[:, None]
        E = lab[np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])]; A = csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)); A.data[:] = 1; dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]; SH = T.Body(*s.P["pshirt"][:2])
        for S, sg in (("Left", 1), ("Right", -1)):
            fr, bk, sl = (s.g.panels[S + q]["id"] for q in ("Front", "Back", "Sleeve")); j0 = s.J2[S + "UpperArm"]; flat_ = lambda X: np.stack([sg * (X[:, 0] - j0[0]), X[:, 2] - j0[2]], 1); pol = lambda q: (np.arctan2(q[:, 1] + .0567, q[:, 0] + .0063), np.hypot(q[:, 0] + .0063, q[:, 1] + .0567))  # everything turns round a point inside the shoulder
            ao, ro = pol(flat_(np.concatenate([V[fr[0]], V[sl[1:16, sl.shape[1] // 2]]]))); an, rn = pol(spline(np.array(s.SLOPE[S]), 200)); o, q = np.argsort(ao), np.argsort(an); th = np.linspace(an.min(), an.max(), 160); e = (th - th[0]) / (th[-1] - th[0]); d = (np.interp(th, an[q], rn[q]) - np.interp(th, ao[o], ro[o])) * smoothstep(e / .10) * smoothstep((1 - e) / .10)
            for _ in range(5): d[1:-1] = .25 * d[:-2] + .5 * d[1:-1] + .25 * d[2:]
            i = np.unique(np.concatenate([fr[:26].ravel(), bk[:26].ravel(), sl.ravel()])); a, r = pol(flat_(V[i])); dr = np.interp(a, th, d, left=0, right=0) * smoothstep((r / np.interp(a, ao[o], ro[o]) - .30) / .70); V[i] += np.stack([sg * np.cos(a) * dr, 0 * dr, np.sin(a) * dr], 1)
            Q = np.stack([np.bincount(lab, V[:, k], m) for k in range(3)], 1) / cnt; w = smoothstep((.085 - np.linalg.norm((Q - j0 - [sg * .0507, .0035, .0233]) * [1, .75, 1], axis=1)) / .055)[:, None]  # ironed where the pad used to stand
            for _ in range(14): Q += w * .5 * (A @ Q / dg - Q)
            V = np.where(w[lab] > 0, Q[lab], V)
            for _ in range(4): h, n_, _c = SH.dist(V[i], 6); near = SH.t.query(V[i])[0]; V[i] += n_ * (np.clip(.0050 - h, 0, .006) * (near < .025) * w[lab[i], 0] ** .25)[:, None]  # her shirt stays under it
        return V

    # the same line with the padding in it: past her bone it sinks, the left one more; at its end a small round, then the sleeve straight down and always a little further out
    CORNER = dict(Left=((-.0513, .0850), (-.0210, .0765), (-.0020, .0708), (.0120, .0655), (.0240, .0585), (.0360, .0512), (.0480, .0458), (.0580, .0405), (.0665, .0330), (.0726, .0235), (.0764, .0125), (.0787, -.0005), (.0803, -.0140), (.0823, -.0280), (.0855, -.0425), (.0903, -.0572), (.0968, -.0725), (.1050, -.0890), (.1145, -.1065), (.1255, -.1265), (.1375, -.1490)),
                  Right=((-.0513, .0871), (-.0210, .0806), (-.0020, .0763), (.0120, .0716), (.0240, .0684), (.0380, .0664), (.0510, .0646), (.0620, .0612), (.0706, .0540), (.0760, .0438), (.0784, .0315), (.0793, .0170), (.0799, .0020), (.0806, -.0130), (.0816, -.0280), (.0829, -.0430), (.0846, -.0590), (.0868, -.0770)))
    PRESS = dict(Left=(.030, .0046, .020), Right=(.026, .0030, .018))  # the dent just past her bone: how far out, how deep, how wide

    def corner(s, V):
        """Thin old padding, made for a broader man: past her own bone nothing carries it, it dents there and its outer end drops, more under the strap. The sleeve starts at that end, goes over a small round and hangs from it; nowhere does it slip in under it."""
        V = V.copy(); SH = T.Body(*s.P["pshirt"][:2])
        for S, sg in (("Left", 1), ("Right", -1)):
            fr, bk, sl = (s.g.panels[S + q]["id"] for q in ("Front", "Back", "Sleeve")); j0 = s.J2[S + "UpperArm"]; top = V[sl[:, sl.shape[1] // 2]]
            def pol(X):  # the edge of the pad follows the round of the armhole: beside the top everything counts as if it lay that much higher
                dy = X[:, 1] - np.interp(-X[:, 2], -top[:, 2], top[:, 1]); x, z = sg * (X[:, 0] - j0[0]) + .0063, X[:, 2] - j0[2] + .0567; z = z + 9.0 * np.minimum(np.abs(dy), .075) ** 2 * smoothstep((np.arctan2(z, x) + .10) / .55); return np.arctan2(z, x), np.hypot(x, z), dy
            ao, ro, _d = pol(np.concatenate([V[fr[0]], top[1:16]])); c = spline(np.array(s.CORNER[S]), 300) + [.0063, .0567]; an, rn = np.arctan2(c[:, 1], c[:, 0]), np.hypot(*c.T); o, q = np.argsort(ao), np.argsort(an); th = np.linspace(an.min(), an.max(), 240); e = (th - th[0]) / (th[-1] - th[0]); d = (np.interp(th, an[q], rn[q]) - np.interp(th, ao[o], ro[o])) * smoothstep(e / .14) * smoothstep((1 - e) / .22)
            i = np.unique(np.concatenate([fr[:26].ravel(), bk[:26].ravel(), sl.ravel()])); a, r, dy = pol(V[i]); ay = np.abs(dy); dr = np.interp(a, th, d, left=0, right=0) * smoothstep((r / np.interp(a, ao[o], ro[o]) - .30) / .70) * (1 - smoothstep((ay - .018) / np.where(dy < 0, .095, .088))); ad = a * (1 - .65 * np.minimum(ay / .07, 1) ** 2 * (a > 0)); V[i] += np.stack([sg * np.cos(ad) * dr, np.sign(dy) * .30 * np.minimum(ay / .06, 1) * np.maximum(dr, 0), np.sin(ad) * dr], 1)
            dx, h, wx = s.PRESS[S]; y0 = np.interp(-(j0[2] + .06), -top[:, 2], top[:, 1]) - .020; g = np.exp(-((sg * (V[i, 0] - j0[0]) - dx) / wx) ** 2 - ((V[i, 1] - y0) / .030) ** 2) * smoothstep((V[i, 2] - j0[2]) / .03); V[i] += np.array([-.25 * sg, .25, -1.0]) * (h * g)[:, None]
            Y0 = V[sl[0]].copy(); Y = Y0[:-1].copy(); va = s.g.va  # the seam of the sleeve: one clean line from the shoulder to the armpit
            for q in (.5, -.53) * 24: Y = Y + q * ((np.roll(Y, 1, 0) + np.roll(Y, -1, 0)) / 2 - Y)  # in and out again, the hole keeps its size
            e = np.concatenate([Y, Y[:1]]) - Y0; w = np.exp(-(np.arange(6) / 2.6) ** 2); V[sl[:6]] += e[None] * w[:, None, None]; near = cKDTree(Y0)
            for G in (fr, bk): go = e[near.query(V[G[:va + 1, -1]])[1]]; go = np.concatenate([go, go[-1] * np.exp(-(np.arange(1, 9) / 3.0) ** 2)[:, None]]); V[G[:va + 9, :-7:-1]] += go[:, None] * w[None, :, None]  # and it runs out down the side
            X = V[sl]; N = np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None]; N *= np.sign((N * (X - X.mean(1, keepdims=True))).sum()); k = np.abs(np.arange(X.shape[1]) - X.shape[1] // 2)
            for _ in range(3): N[:, 1:-1] = .25 * N[:, :-2] + .5 * N[:, 1:-1] + .25 * N[:, 2:]
            Y0 = V[sl[0]].copy(); hi = ((1 - .35 * np.exp(-(k / 4.0) ** 2)) * smoothstep((X.shape[1] // 2 - k) / 4.0))[:, None]; fur = -N[0] * .0024 * hi; V[sl] = X + N * np.interp(np.arange(len(X)), [0, 1, 2, 3, 5], [0, .0014, .0014, .0008, 0])[:, None, None] * hi[None]; V[sl[0]] = Y0 + fur; near = cKDTree(Y0)  # a fine furrow, the sleeve a little fuller
            for j in (fr[:va + 1, -1], bk[:va + 1, -1]): V[j] += fur[near.query(V[j])[1]]
            for _ in range(4): h, n_, _c = SH.dist(V[i], 6); q = SH.t.query(V[i])[0]; V[i] += n_ * (np.clip(.0050 - h, 0, .006) * (q < .025) * smoothstep((V[i, 2] - j0[2] + .060) / .04))[:, None]
        return V

    def calm(s, V, stiff=500.0):
        """Thick tweed hangs almost flat. What the simulation left between strap, buttons and pockets is ironed out; the edges and the folds of the lower sleeve stay. Folds with a cause come back in pull() and load()."""
        V = V.copy(); sw, Fq = np.asarray(s.D["sew"]), np.asarray(s.D["F"])
        for names in (("LeftFront", "LeftBack", "RightBack", "RightFront"), ("LeftSleeve",), ("RightSleeve",)):
            own = np.zeros(len(V), bool); own[np.concatenate([s.g.panels[k]["id"].ravel() for k in names])] = True; q = sw[own[sw].all(1)]; lab = sp_cc(csr_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (len(V), len(V))), directed=False)[1]; m = lab.max() + 1  # these pieces with their seams closed
            q = lab[Fq[own[Fq].all(1)]]; E, c = np.unique(np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]), 1), axis=0, return_counts=True); own = np.nonzero(own)[0]; put = lambda Y: np.stack([np.bincount(lab[own], Y[:, k], m) for k in range(3)], 1); Q = put(V[own]) / np.maximum(np.bincount(lab[own], minlength=m), 1)[:, None]; W, on_ = np.ones(m), np.ones(m); W[E[c == 1]] = 60
            if len(names) > 1: i = s.g.panels["LeftFront"]["id"]; X = V[i]; arc = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); W[lab[i]] = np.maximum(W[lab[i]], 25 * (1 - smoothstep((arc - .040) / .022)) * smoothstep((X[..., 2] - .96) / .05) * (1 - smoothstep((X[..., 2] - 1.250) / .025)))
            else: i = s.g.panels[names[0]]["id"]; n = len(i); on_[lab[i]] = (1 - smoothstep((np.arange(n) - (8 if n > 20 else 3)) / (7.0 if n > 20 else 6.0)))[:, None]
            A = csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (m, m)); use = np.unique(lab[own]); L = (diags(np.asarray(A.sum(1)).ravel()) - A)[use][:, use].tocsc(); w = W[use]; Q[use] = splu((diags(w) + (stiff if len(names) > 1 else .4 * stiff) * (L @ L)).tocsc()).solve(Q[use] * w[:, None])
            go = Q[lab[own]] - V[own]; N = np.zeros_like(V); s.V = V.copy(); s.V[own] = Q[lab[own]]
            for k in names: N[s.g.panels[k]["id"]] = s.panel(k)[1]
            N = put(N[own])[lab[own]]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; V[own] += N * ((go * N).sum(1) * on_[lab[own]])[:, None]  # only in and out: sideways the weave and the pockets stay where they are
        SH = T.Body(*s.P["pshirt"][:2]); q = np.concatenate([p["id"][:36].ravel() for p in s.g.panels.values()])
        for _ in range(3): h, n_, _c = SH.dist(V[q], 6); near = SH.t.query(V[q])[0]; V[q] += n_ * (np.clip(.0040 - h, 0, .004) * (near < .025) * smoothstep((V[q, 2] - 1.43) / .04))[:, None]
        X = V[s.g.panels["LeftFront"]["id"]]; F = T.grid_faces(*X.shape[:2]); X = X.reshape(-1, 3); B = T.Body(X, F); B = B if (B.N * X * [1, 1, 0]).sum() > 0 else T.Body(X, F[:, ::-1]); q = s.g.panels["RightFront"]["id"].ravel()
        for _ in range(3): h, n_, _c = B.dist(V[q], 6); near = B.t.query(V[q])[0]; V[q] -= n_ * (np.clip(h + .0044, 0, .01) * smoothstep((.022 - near) / .008))[:, None]  # the right front stays behind the left one
        return V

    def hang(s, V):
        """Nobody took in the sides. On her left the book in the pocket pulls the cloth straight from the armpit to the hem, and the hem down with it; on her right it gives way a little towards the one closed button."""
        V = V.copy(); c = np.array([0, -.020]); z1, z0 = 1.335, .885
        for S, k in (("Left", .95), ("Right", .45)):
            for n in ("Front", "Back"):
                i = s.g.panels[S + n]["id"]; X = V[i]; z = X[..., 2]; q = X[..., :2] - c; r = np.linalg.norm(q, axis=-1); an = np.degrees(np.arctan2(np.abs(q[..., 0]), -q[..., 1])); go = np.zeros_like(r); t = np.clip((z1 - z) / (z1 - z0), 0, 1); va = s.g.va - 3
                for j in range(i.shape[1]): A, B = (np.array([np.interp(-h, -z[va:, j], X[va:, j, m]) for m in (0, 1)]) for h in (z1, z0)); go[:, j] = np.linalg.norm(A + (B - A) * t[:, j, None] - c, axis=1) - r[:, j]
                go = np.maximum(go - (.007 if S == "Left" else 0) * np.sin(np.pi * t), 0) * (t > 0) * (t < 1) * k * smoothstep((an - 32) / 34) * (1 - smoothstep((an - 116) / 34))
                for _ in range(3): e = np.pad(go, 1, mode="edge"); go = .5 * go + .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:])
                V[i] = X + np.concatenate([q / np.maximum(r, 1e-6)[..., None] * go[..., None], -(.018 * smoothstep((1.00 - z) / .17) * np.exp(-((an - 66) / 42) ** 2) if S == "Left" else 0 * z)[..., None]], -1)
        return V

    def elbow(s, V):
        """Too long and too wide for her: the sleeve breaks at the elbow, one deep fold in the bend and one flat plane outside. Below it the cloth rests on top of the forearm, and what is left over sags under it in two folds that run across to the turn-up."""
        V = V.copy(); i = s.g.panels["LeftSleeve"]["id"]; X = V[i]; n, k0 = len(X), 18; ln = lambda X: np.append(0, np.cumsum(np.linalg.norm(np.diff(X[:, :-1].mean(1), axis=0), axis=1))); L = ln(X); q = np.interp(np.linspace(L[k0], L[-1], n - k0), L[k0:], np.arange(k0, n)); a = np.clip(q.astype(int), 0, n - 2); f_ = (q - a)[:, None, None]; P_ = s.g.panels["LeftSleeve"]["P"]
        for G in (X, P_): G[k0:] = G[a] * (1 - f_) + G[a + 1] * f_  # rows at even distances: a fold needs four of them
        c = X[:, :-1].mean(1); L = ln(X); tg = np.gradient(c, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; fr = np.array([0, -1.0, 0]) - tg * -tg[:, 1:2]; fr /= np.linalg.norm(fr, axis=1)[:, None]; sd = np.cross(tg, fr); q = X - c[:, None]; al, u, v = ((q * w[:, None]).sum(2) for w in (tg, fr, sd)); ph, r = np.arctan2(v, u), np.hypot(u, v); Le = L[np.linalg.norm(c - s.J2["LeftLowerArm"], axis=1).argmin()]; e = L[:, None] + al - Le; b = L[-1] - .043 - L[:, None] - al  # ph: 0 in the bend, 90 under the arm, 180 outside; e: below the elbow; b: above the turn-up
        away = lambda m: np.degrees(np.abs(np.angle(np.exp(1j * (ph - m * DEG))))); win = lambda m, w: .5 + .5 * np.cos(np.pi * np.minimum(away(m) / w, 1)); g = lambda x, m, w: np.exp(-((x - m) / w) ** 2); e1 = e - .010 * np.sin(ph)
        lo, hi = smoothstep((e - .012) / .050), smoothstep((b - .002) / .030); k = np.arange(n); w = np.where((k > k0 + 1) & (k < n - 4), 1.0, 60.0); d2 = np.diff(np.eye(n), 2, axis=0); Q = np.fft.fft(np.linalg.solve(np.diag(w) + 60 * d2.T @ d2, w[:, None] * (u + 1j * v)[:, :-1]), axis=1); o_ = np.abs(np.fft.fftfreq(Q.shape[1], 1 / Q.shape[1])); Z = np.fft.ifft(Q * np.where(o_ < 2, 1.0, np.where(o_ < 4, .35, 0)), axis=1); Z = np.concatenate([Z, Z[:, :1]], 1) * (1 - .10 * hi); Z = (u + 1j * v) * (1 - lo) + Z * lo  # below the elbow first a calm tube, and a narrower one
        u, v = Z.real, Z.imag; ph, r = np.angle(Z), np.abs(Z); h = -.0150 * g(e1, 0, .0130) * win(8, 88) + .0060 * g(e1, -.031, .0165) * win(-12, 95) + .0045 * g(e1, .030, .0165) * win(10, 80)
        psi, le = np.degrees(np.angle(np.exp(1j * (ph - 114 * DEG)))), np.maximum(e + b, .05); push = 0 * h  # psi: 0 where the sleeve hangs away from the arm; two folds sag there, each from the bend side high up to the back of the arm lower down
        for p0, p1, s0, s1, am, st, so in ((-116, 128, .04, .70, .0190, .0090, .044), (-60, 120, .36, .80, .0085, .0075, .018), (-92, 138, .60, 1.02, .0135, .0085, .030)):
            t = (psi - p0) / (p1 - p0); k = np.clip(t, 0, 1); d = (e - le * (s0 + (s1 - s0) * k + .035 * np.sin(np.pi * k))) * .77; w = smoothstep(k / .34) * (1 - smoothstep((k - .58) / .42)) * smoothstep((b - .001) / .012) * smoothstep((e - .004) / .02)
            h += am * w * np.where(d > 0, np.exp(-(np.abs(d) / st) ** 1.5) - .50 * np.exp(-((d - 1.9 * st) / (.85 * st)) ** 2), np.exp(-(np.abs(d) / so) ** 1.25)); push += .0085 * w * np.exp(-(d / .013) ** 2)
        out = away(180); R = (r * (out < 60)).sum(1) / np.maximum((out < 60).sum(1), 1); r1 = r - np.maximum(r - R[:, None] * .90 / np.cos(np.minimum(out, 50) * DEG), 0) * (out < 50) * smoothstep((e + .085) / .030) * (1 - smoothstep((e - .060) / .030)) + h; ra = fr[:, None] * np.cos(ph)[..., None] + sd[:, None] * np.sin(ph)[..., None]; X = c[:, None] + tg[:, None] * (al + push)[..., None] + ra * r1[..., None]; X[:, -1] = X[:, 0] = (X[:, 0] + X[:, -1]) / 2; SH = T.Body(*s.P["pshirt"][:2]); w = smoothstep((104 - np.abs(np.degrees(np.angle(np.exp(1j * (ph + 66 * DEG)))))) / 52) * smoothstep((e - .020) / .055) * smoothstep((b + .012) / .040)
        for _ in range(4): d = SH.dist(X, 6)[0]; X = X - ra * (np.clip(d - .0075, 0, .010) * (SH.t.query(X)[0] < .04) * w * .7)[..., None]  # on top of the forearm the cloth rests on the arm
        for _ in range(3): E = np.concatenate([X[:, -2:-1], X, X[:, 1:2]], 1); Y = X.copy(); Y[1:-1] = .5 * X[1:-1] + .125 * (X[2:] + X[:-2] + E[1:-1, :-2] + E[1:-1, 2:]); X = X + (Y - X) * w[..., None]
        for _ in range(3): d, n_, _c = SH.dist(X, 6); X = X + n_ * (np.clip(.0040 - d, 0, .008) * (SH.t.query(X)[0] < .025) * (np.arange(n)[:, None] > 10))[..., None]
        V[i] = X; return V

    def waist_in(s, V, m):
        """Cut for a man with a stomach, taken in for her: the cloth follows the waist and no longer stands off in front."""
        t = T.Trunk(T.Body(rig.skin(m.V, m.W, s.M, m.names), m.F, m.W, m.names, s.J2), zmin=.78, zmax=1.45); V = V.copy()
        for S, lift in (("Left", .0040), ("Right", 0.0)):
            for n in ("Front", "Back"):
                i = s.g.panels[S + n]["id"]; X = V[i]; z = X[..., 2]; c = t.c(z); q = X[..., :2] - c; r = np.linalg.norm(q, axis=-1); th = np.arctan2(q[..., 0], -q[..., 1]); lim = np.interp(z, [.86, 1.00, 1.10, 1.205, 1.30, 1.38, 1.44], [.050, .025, .0080, -.0035, .0040, .0150, .0240]) + (.5 * lift if n == "Front" else 0) + .0085 * np.exp(-((np.abs(np.degrees(th)) - 180) / 40) ** 2) - (.0030 * np.exp(-((np.degrees(th) - 100) / 42) ** 2) * np.exp(-((z - 1.205) / .085) ** 2) if S == "Left" else 0) + (.0130 * smoothstep((np.abs(np.degrees(th)) - 20) / 34) * (1 - smoothstep((np.abs(np.degrees(th)) - 146) / 28)) if S == "Right" else 0); w = np.interp(z, [.86, .97, 1.37, 1.44], [0, 1, 1, 0]); col = np.arange(i.shape[1])[None]
                if n == "Front": w = w * (1 - smoothstep((z - 1.250) / .07) * smoothstep((11 - col) / 5))
                go = np.maximum(r - t.r(th, z) - lim, 0) * .95 * w
                for _ in range(5): e = np.pad(go, 1, mode="edge"); go = .5 * go + .125 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:])
                V[i] = X - np.concatenate([q / np.maximum(r, 1e-6)[..., None] * go[..., None], 0 * go[..., None]], -1)
        return V

    def front_edge(s, V):
        """A front edge is taped and pressed: one calm curve from the lowest button to the hem."""
        V = V.copy(); r1 = s.g.va + s.LAPEL
        for S in ("Left", "Right"):
            i = s.g.panels[S + "Front"]["id"]; P = V[i[r1:, 0]]; t = np.linspace(-1, 1, len(P)); A = np.polynomial.polynomial.polyvander(t, 7); w = np.ones(len(P)); w[0] = 6; d = np.stack([A @ np.linalg.lstsq(A * w[:, None], P[:, k] * w, rcond=None)[0] - P[:, k] for k in range(3)], 1); d *= smoothstep(np.arange(len(P)) / 4)[:, None]; X = V[i[r1:]]; arc = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); V[i[r1:]] = X + d[:, None] * np.exp(-(arc / .050) ** 2)[..., None]
        return V

    def hemline(s, V):
        """The hem was pressed with the rest: it runs in one line round the back, no nick at the seam."""
        V = V.copy(); C_ = [(S, q, s.g.panels[S + q]["id"]) for S, q in (("Left", "Front"), ("Left", "Back"), ("Right", "Back"), ("Right", "Front"))]; L = []
        for S, q, i in C_: c = np.arange(i.shape[1]); c = c if (S, q) in (("Left", "Front"), ("Right", "Back")) else c[::-1]; L += [(i, k) for k in c]
        z = np.array([V[i[-1, k], 2] for i, k in L]); t = z.copy()
        for _ in range(60): t[1:-1] = .25 * t[:-2] + .5 * t[1:-1] + .25 * t[2:]
        t = z + (t - z) * smoothstep(np.minimum(np.arange(len(z)), np.arange(len(z))[::-1]) / 9.0)
        for (i, k), d in zip(L, t - z): n = len(i); w = np.exp(-((n - 1 - np.arange(n)) / 7.0) ** 2); V[i[:, k], 2] += d * w
        n = min(len(i) for i, _ in L); H = np.stack([V[i[-n:, k]] for i, k in L], 1); D = H[..., :2].copy(); a = np.arange(len(L)); mid = sum(1 for i, k in L if any(i is j for S, q, j in C_[:2])) - .5  # and no dent at the seam in the back
        for _ in range(90): D[:, 1:-1] = .25 * D[:, :-2] + .5 * D[:, 1:-1] + .25 * D[:, 2:]
        W = np.exp(-((a - mid) / 9.0) ** 2)[None] * np.exp(-((n - 1 - np.arange(n)) / 12.0) ** 2)[:, None]
        for q, (i, k) in enumerate(L): V[i[-n:, k], :2] += (D[:, q] - H[:, q, :2]) * W[:, q, None]
        return V

    def unpicked(s, V):
        """The right sleeve was taken off along its seam: a straight edge that lies on the arm and hangs a finger's breadth free below it."""
        V = V.copy(); i = s.g.panels["RightSleeve"]["id"]; X = V[i]; n = len(X); t = np.linspace(0, 1, n)[:, None]; a, e = s.J2["RightUpperArm"], s.J2["RightLowerArm"]; ax = e - a; ax /= np.linalg.norm(ax); dn = np.array([0, 0, -1.0]); dn -= ax * (dn @ ax); dn /= np.linalg.norm(dn); sd = np.cross(ax, dn)
        P = np.concatenate([np.asarray(s.P[k][0], float) for k in ("pshirt", "rsleeve") if k in s.P] + [s.b1.V[s.b1.bone(("RightUpperArm", "RightLowerArm")) > .5]]) - a; pa, pr, pp = P @ ax, np.hypot(P @ dn, P @ sd), np.arctan2(P @ sd, P @ dn); q = X - a; al, ph, r = q @ ax, np.arctan2(q @ sd, q @ dn), np.hypot(q @ dn, q @ sd)
        for k in range(n):  # below the armpit the cloth had folded over itself: every row goes once round the arm, evenly
            u = np.unwrap(ph[k]); sg = np.sign(u[-1] - u[0]); s_ = np.linspace(0, 1, len(u)); go = u.mean() + sg * 2 * np.pi * (s_ - .5); ph[k] = u + (go - u) * smoothstep((t[k, 0] - .22) / .40)
        al = al + (al[-1, :-1].mean() - al[-1]) * smoothstep((t - .25) / .75); R = np.zeros_like(r); bins = np.linspace(-np.pi, np.pi, 33); cb = (bins[1:] + bins[:-1]) / 2
        for k in range(n):
            m = (np.abs(pa - al[k].mean()) < .016) & (pr < .09); v = np.array([pr[m & (np.abs(np.angle(np.exp(1j * (pp - c)))) < .22)].max(initial=.030) for c in cb])
            for _ in range(3): v = .25 * np.roll(v, 1) + .5 * v + .25 * np.roll(v, -1)
            R[k] = np.interp(ph[k], cb, v, period=2 * np.pi)
        want = R + .0042 + .0075 * smoothstep((np.cos(ph) + .25) / 1.1) + .0018 * np.sin(ph * 3 + 1.0) - .0022 * np.sin(ph * 5 + 2.2) * smoothstep((t - .55) / .4); al = al + (.0110 * smoothstep((np.cos(ph - .75) - .15) / .85) - .0035 * smoothstep((-np.cos(ph - .4) - .3) / .7)) * smoothstep((t - .55) / .45); w = smoothstep((t - .30) / .50); r = r * (1 - w) + want * w; Y = a + ax * al[..., None] + (dn * np.cos(ph)[..., None] + sd * np.sin(ph)[..., None]) * r[..., None]; k = smoothstep((t - .20) / .25)[..., None]; V[i] = X * (1 - k) + Y * k; return V

    def pull(s, V):
        """What holds the jacket together pulls folds into it, and nothing else does: one runs out of each end of the tuck and a short one out of four of its stitches, one lies along the strap where that catches the loose cloth of the chest, one short one leaves the closed top button."""
        s.V = V; X, N = s.panel("LeftBack"); at, a0, wd, _k = s.dart(X); on = lambda r, a: tuple(s.on(X, N, r, a, 0)[[0, 2]]); pl = []
        for t, d in ((.03, ((1.6, .001), (-1.4, .003), (-4.6, .018), (-7.8, .044))), (.97, ((-1.6, .001), (1.6, .003), (5.2, .015), (9.0, .036)))): pl.append(("LeftBack", [on(at(t) + r, a0(t) + a) for r, a in d], .0090, -1, .0080, .024, 1, .10))
        for k, ln, r in ((1, .056, -2.8), (4, .078, -1.1), (5, .046, .9), (7, .064, 2.9)): t = s.STS[k]; q = a0(t) + wd(t); pl.append(("LeftBack", [on(at(t), q - .004), on(at(t) + .35 * r, q + .45 * ln), on(at(t) + r, q + ln)], .0066 if k == 4 else .0052, 1 if r < 0 else -1, .0070, .0160, 0, .06))
        for a in (*pl, ("RightFront", ((-.082, 1.360), (-.103, 1.324), (-.125, 1.287), (-.149, 1.244)), .0078, -1, .0125, .028, 1, .30, 0), ("RightFront", ((-.004, 1.236), (-.036, 1.234), (-.068, 1.228), (-.100, 1.218)), .0060, 1, .0075, .022, 0)): V = s.ridge(V, *a)
        L, R = (s.g.panels[S + "Back"]["id"] for S in ("Left", "Right")); m = (V[L[:, 0]] + V[R[:, 0]]) / 2  # the seam in the middle belongs to both halves
        for i in (L, R): e = m - V[i[:, 0]]; V[i[:, :6]] += e[:, None] * (1 - np.arange(6) / 6.0)[None, :, None]
        return V

    # degrees round the trunk: 0 in front, 90 her left side, 180 the back, 270 her right side
    HANG = (((78, 1.312), (70, 1.222), (61, 1.108), (55, .975)), .0165, .0052, .040, 1, .68, .42), \
           (((86, 1.284), (102, 1.264), (122, 1.236), (140, 1.200)), .0105, .0100, .032, 1, .44, .55), (((82, .996), (98, 1.012), (120, 1.050), (138, 1.098)), .0100, .0100, .034, 1, .34, .55), \
           (((130, 1.455), (140, 1.360), (149, 1.255), (158, 1.140)), .0130, .0115, .036, 1, .34, .45), (((226, 1.470), (219, 1.350), (211, 1.220), (204, 1.060)), .0140, .0115, .038, -1, .36, .45), \
           (((298, 1.308), (270, 1.272), (244, 1.232), (222, 1.196)), .0130, .0100, .034, 1, .40, .55), (((350, 1.226), (330, 1.186), (306, 1.158), (280, 1.150)), .0095, .0095, .028, 1, .22, .45), (((276, 1.090), (252, 1.108), (228, 1.142)), .0085, .0095, .028, 1, .40, .45)
    WAVES = (126, 15, .0190, 1.085), (152, 11, -.0110, 1.020), (103, 10, -.0080, .980), (214, 17, .0200, 1.110), (190, 11, -.0090, 1.000), (240, 11, -.0110, 1.040), (264, 14, .0110, 1.000)  # crest or hollow at, half its breadth, how far out at the hem, where it begins

    def fallen(s, V):
        """What a jacket for a taller man does on her: it hangs from the two points of the shoulders and from one button. A loose fold falls from each shoulder blade, the side sinks into itself under the arm, the book pulls one long fold from the breast pocket down to its own and lets the cloth behind it bag, and the hem goes round her in slow waves."""
        c = np.array([0, -.020]); X = V[s.g.panels["LeftFront"]["id"]]; r_ = int(np.abs(X[:, 9, 2] - 1.12).argmin()); a = np.degrees(np.arctan2(X[r_, :, 0], -X[r_, :, 1] - .020)); j = np.nonzero((a > 46) & (a < 82))[0]; s.g, V = recols(s.g, V, "LeftFront", np.unique(np.concatenate([np.arange(X.shape[1]), np.arange(j[0], j[-1] + .01, 1 / 3)]).round(6))); D = s.g.pack(); D["F"] = f.outward(D, V, s.g, s.J2); s.D = D  # the one long fold needs columns closer together
        for S in ("Left", "Right"):
            for n in ("Front", "Back"):
                i = s.g.panels[S + n]["id"]; X = V[i]; q = X[..., :2] - c; r = np.linalg.norm(q, axis=-1); q /= r[..., None]; a = np.degrees(np.arctan2(q[..., 0], -q[..., 1])) % 360; z = X[..., 2]; H = creases(a, z, .160, s.HANG)
                H += sum(am * np.exp(-(np.abs((a - m + 180) % 360 - 180) / w) ** 2) * smoothstep((z0 - z) / (z0 - .79)) ** 1.25 for m, w, am, z0 in s.WAVES); H *= smoothstep((np.minimum(a, 360 - a) - 9) / 13) * smoothstep((1.47 - z) / .06); V[i] = X + np.concatenate([q * H[..., None], -.30 * np.gradient(H, axis=0)[..., None] * (z < 1.40)[..., None]], -1)
        return V

    def shut(s, V):
        """The left front lies flat on the right one from the top button to the last."""
        V = V.copy(); iL, iR = s.g.panels["LeftFront"]["id"], s.g.panels["RightFront"]["id"]; R = V[iR].reshape(-1, 3); F = T.grid_faces(*iR.shape); B = T.Body(R, F); o = R - s.J2["Chest"]; o[:, 2] = 0; F = F if (B.N * o).sum() > 0 else F[:, ::-1]; B = T.Body(R, F)
        for _ in range(3): X = V[iL]; arc = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); e, n, _c = B.dist(X.reshape(-1, 3), 6); e, n = e.reshape(arc.shape), n.reshape(X.shape); w = smoothstep((X[..., 2] - .960) / .05) * (1 - smoothstep((X[..., 2] - 1.262) / .025)) * (1 - smoothstep((arc - .062) / .055)); V[iL] = X + n * ((.0044 - e) * w)[..., None]
        return V

    def load(s, V):
        """The book hangs on the left front: its long fold is in fallen(); from the dent in the shoulder one drops into the empty head of the sleeve."""
        for a in (("LeftSleeve", ((26.6, 0), (26.0, 4), (24.6, 9), (22.8, 15)), .0065, 1, .0075, .024, 2, .38),): V = s.ridge(V, *a)
        return V

    def inside(s, name, *cover, d=.0050, edge=.016):
        """What lies under a coat stays under it: every point of the lower layer behind the cover is brought in behind it."""
        C_ = s.surface(*cover); F = np.asarray(C_.F); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); rim = cKDTree(C_.V[np.unique(E[n == 1])]); q = s.P[name]; V = np.array(q[0], float); V0 = V.copy()
        for _ in range(4): h, n_, c = C_.dist(V, 6); near = C_.t.query(V)[0]; w = smoothstep((rim.query(V)[0] - .006) / edge) * smoothstep((.045 - near) / .015) * (np.abs(V[:, 0]) < .205) * (h < .035); V -= n_ * (np.minimum(np.maximum(h + d, 0), .010) * w)[:, None]
        print(name, "under", cover, "moved %d points, most %.4f" % ((np.linalg.norm(V - V0, axis=1) > 1e-4).sum(), np.linalg.norm(V - V0, axis=1).max())); s.P[name] = (np.asarray(V, np.float32), *q[1:])

    STS = (.115, .205, .275, .385, .455, .640, .715, .815, .885)  # her stitches along the tuck, by eye; between the fifth and the sixth one has torn out

    def dart(s, X):
        """Line of the tuck she has sewn: row, distance of its root from the seam and width at t (0 top, 1 bottom)."""
        z = s.g.panels["LeftBack"]["X"][:, 0, 2]; row = lambda zz: float(np.interp(-zz, -z, np.arange(len(z)))); k = lambda t: float(np.sin(np.pi * np.clip(t, 0, 1) ** 1.12)) ** 1.45
        return lambda t: row(1.350 - .300 * t), lambda t: .0060 + .0035 * np.sin(np.pi * t), lambda t: .0012 + .0278 * k(t), k

    def tuck(s):
        """She has taken the back in herself: a dart beside the seam, widest in the middle, running out to nothing at both ends, held down with big stitches."""
        X, N = s.panel("LeftBack"); ts = np.linspace(0, 1, 37); G = np.zeros((37, 11, 3)); L = []; at, a0_, wd, full = s.dart(X); st = np.array(s.STS)
        sec = ((0, -.0006), (.015, .0034), (.07, .0070), (.20, .0096), (.42, .0102), (.66, .0092), (.86, .0076), (.97, .0056), (1.0, .0038), (.965, .0021), (.86, .0012))  # a real fold: the cloth stands up, lies over and comes back under itself; at its ends it goes down into the back
        for a, t in enumerate(ts):
            j = np.clip(np.searchsorted(st, t), 1, len(st) - 1); f_ = full(t); gap = np.sin(np.pi * np.clip((t - st[j - 1]) / (st[j] - st[j - 1]), 0, 1)) ** 2 * min(f_, 1) * (2.0 if j == 5 else .8)
            for b, (u, h) in enumerate(sec): G[a, b] = s.on(X, N, at(t), a0_(t) + wd(t) * u + .0012 * gap * smoothstep((u - .5) / .4), h * min(1, 1.25 * f_) ** .85 - .0036 * (1 - min(1, 6.0 * f_)) ** 2 + .0020 * gap * smoothstep((u - .45) / .4))
        F = T.grid_faces(37, 11); n = np.cross(G[18, 5] - G[18, 4], G[19, 4] - G[18, 4]); F = F if n @ (s.on(X, N, at(.5), .01, .02) - s.on(X, N, at(.5), .01, 0)) > 0 else F[:, ::-1]; s.P.put("jtuck", G.reshape(-1, 3), F, TWEED, .0014, 1, .95); s.weave("jtuck")
        rn = np.random.default_rng(12)
        for t in st: a0, r0, k, q, c = a0_(t) + wd(t), at(t), full(t), rn.uniform(.75, 1.30), rn.uniform(-.16, .16); p = np.array([s.on(X, N, r0 - .20 * q - c, a0 + .0054 * q, -.0006), s.on(X, N, r0 - .14 * q - c * .7, a0 + .0042 * q, .0020), s.on(X, N, r0 - .04, a0 + .0014, .0058 * k), s.on(X, N, r0 + .06, a0 - .0016, .0092 * k), s.on(X, N, r0 + .14 * q + c * .7, a0 - .0058 * q, .0104 * k), s.on(X, N, r0 + .18 * q + c, a0 - .0070 * q, .0078 * k)]); L.append(tube(spline(p, 12), .0008, 5))
        v, F = join(L); s.P.put("jtuckst", v, F, "#2a2320", 0, 0, .8)

    def jlapels(s):
        """Two layers of cloth with air between them, not a line in one."""
        va = s.g.va
        for S, wmax, peak in (("Left", .086, 1.7), ("Right", .080, 1.5)):
            X, N = s.panel(S + "Front"); r0, r1 = s.GORGE + .2, va + s.LAPEL; ns = 16; ts = np.linspace(0, 1, 47); G = np.zeros((47, ns + 1, 3))
            for i, t in enumerate(ts):
                w = wmax * np.interp(t, [0, .05, .16, .5, .8, 1], [.86, 1.0, .97, .74, .36, .03]); up = -peak * np.interp(t, [0, .12, .3], [1.0, .5, 0])
                for j, u in enumerate(np.linspace(0, 1, ns + 1)): G[i, j] = s.on(X, N, r0 + t * (r1 - r0) + up * u ** 1.4, u * w, .0046 * np.interp(t, [0, .86, 1], [1, 1, .55]) + .0085 * min(1, w / .046) ** 1.5 * np.sin(np.pi * min(u * 3.0 + .12, 1)) * np.exp(-u * 3.0) + min(1, w / .040) * (.0040 + (.0030 if S == "Right" else .0012) * np.sin(t * 9 + 1) ** 2) * u ** 1.5 * np.interp(t, [0, .7, 1], [1, 1, .2]))
            if S == "Right":  # where they cross, the right lapel goes in under the left front
                i = s.g.panels["LeftFront"]["id"]; X_ = s.V[i]; F_ = T.grid_faces(*i.shape); B_ = T.Body(X_.reshape(-1, 3), F_); o_ = X_.reshape(-1, 3) - s.J2["Chest"]; o_[:, 2] = 0; F_ = F_ if (B_.N * o_).sum() > 0 else F_[:, ::-1]; B_ = T.Body(X_.reshape(-1, 3), F_); ed = X_[r0_ if (r0_ := s.GORGE) else 0:, 0]; V_ = G.reshape(-1, 3)
                for _ in range(3): h_, n_, c_ = B_.dist(V_, 6); de = cKDTree(resample(ed, 400)).query(V_)[0]; on_ = np.linalg.norm(V_ - c_ - n_ * h_[:, None], axis=1) < .004; V_ = V_ - n_ * (np.maximum(h_ + .0052, 0) * np.where(on_, smoothstep((de + .001) / .008), 0) * (h_ < .03))[:, None]
                G = V_.reshape(G.shape); k_ = smoothstep((ts - .66) / .16)[:, None, None]
                for _ in range(10): e_ = np.pad(G, ((1, 1), (1, 1), (0, 0)), mode="edge"); q_ = .5 * G + .125 * (e_[:-2, 1:-1] + e_[2:, 1:-1] + e_[1:-1, :-2] + e_[1:-1, 2:]); q_[:, [0, -1]] = G[:, [0, -1]]; G = G + (q_ - G) * k_
            s.P.put("jlapel" + S, G.reshape(-1, 3), T.grid_faces(47, ns + 1), TWEED, .0032, 0, .95); s.weave("jlapel" + S)

    def jcollar(s):
        keep = s.P.pop("scollar"), s.gs, s.Vs, s.Ds; s.g.nt = s.GORGE; s.gs, s.Vs, s.Ds = s.g, s.V, s.D; s.collar_on(stand=.027, leaf=.047, point=.004, sink=.93); q = s.P.pop("scollar"); s.P["scollar"], s.gs, s.Vs, s.Ds = keep; s.P.put("jcollar", q[0], q[1], TWEED, .0030, 1, .95); s.weave("jcollar")

    def tucked(s, name, X, N, rim, arc, hw, uc=-.34, over=.0130, long=.0335, nu=40, nv=18):
        """The flap of the right pocket, pushed inside with the hand and forgotten: from its seam it goes down behind the edge of the pocket; only the front corner has stayed outside, hangs over the edge and turns up.
        rim(a): row of the pocket's edge, a metres from its middle. uc: where the flap crosses the edge; over: how far above the edge it is sewn on; long: what hangs below the edge."""
        dr = np.linalg.norm(np.diff(X, axis=0), axis=2)[int(rim(0.0)) - 1:int(rim(0.0)) + 4].mean(); G = np.zeros((nv + 1, nu + 1, 3))
        for j, u in enumerate(np.linspace(-1, 1, nu + 1)):
            out = float(smoothstep((uc + .09 - u) / .18)); lo = long * (np.clip((uc - .07 - u) / (uc + .93), 0, 1) ** .80 * (1 - .10 * smoothstep((-u - .84) / .16)) if u < uc else smoothstep((u - uc - .08) / .40)) - .0022 * np.exp(-((u - uc) / .11) ** 2)
            for i, t in enumerate(np.linspace(0, 1, nv + 1)):
                w = -over + (over + lo) * t; k = np.clip((w + over) / over, 0, 1.6); hi = np.interp(k, [0, .22, .50, .80, 1.05, 1.6], [.0046, .0078, .0088, .0070, .0047, .0044]); ho = np.interp(k, [0, .22, .50, .80, 1.0, 1.6], [.0046, .0085, .0112, .0128, .0132, .0128]); h = hi * (1 - out) + ho * out
                h += .0034 * np.exp(-((u - uc + .17 - .10 * k) / .060) ** 2) * np.sin(np.pi * min(k, 1.0)) - .0022 * np.exp(-((u - uc - .10 - .05 * k) / .055) ** 2) * np.sin(np.pi * min(k, 1.0)) + .0008 * np.sin(u * 9 + 1) * min(k, 1)  # where it crosses the edge the cloth is bunched
                h = .0044 + (h - .0044) * (1 - .55 * smoothstep((u - .72) / .28)); a = u * (hw - .0140 * smoothstep(u / .9)); a = a * (1 - out) * (1 - .15 * smoothstep(k) * smoothstep((abs(u) - .35) / .65)) + (a + .0050 * max(w, 0) / long) * out
                e = max(0.0, (-(u + 1) * hw + (w - long) + .0265) / 2 ** .5) * out; R = .0095; bend = e / R; a += (e - R * np.sin(bend)) / 2 ** .5; w -= (e - R * np.sin(bend)) / 2 ** .5; h += R * (1 - np.cos(bend))  # the corner turns up round a slanting line
                q = rim(a) + w / dr; G[i, j] = s.on(X, N, q, arc(q) + a, h)
        F = T.grid_faces(nv + 1, nu + 1); n = np.cross(G[3, nu // 2 + 1] - G[3, nu // 2], G[4, nu // 2] - G[3, nu // 2]); m = s.on(X, N, rim(0.0), arc(rim(0.0)), .02) - s.on(X, N, rim(0.0), arc(rim(0.0)), 0); s.P.put(name, G.reshape(-1, 3), F if n @ m > 0 else F[:, ::-1], TWEED, .0034, 1, .95); s.weave(name); return G

    def flap(s, name, X, N, r0, arc, hw, G, long=.062, nu=28, nv=16):
        """The flap of the left pocket: sewn on in one straight line (row r0), it lies flat on the jacket for two fingers and is lifted only where the book sits. G: the pocket under it."""
        dr = np.linalg.norm(np.diff(X, axis=0), axis=2)[int(r0):int(r0) + 5].mean(); P, D = np.zeros((nv + 1, nu + 1, 3)), np.zeros((nv + 1, nu + 1, 3))
        for i, t in enumerate(np.linspace(0, 1, nv + 1)):
            for j, u in enumerate(np.linspace(-1, 1, nu + 1)): q = r0 + t * (1 - .09 * smoothstep((abs(u) - .76) / .24) ** 2) * long / dr; a = arc(q) + u * (hw + .004 * t); P[i, j] = s.on(X, N, q, a, 0); D[i, j] = s.on(X, N, q, a, 1) - P[i, j]
        d = np.asarray(G, float).reshape(1, -1, 3) - P.reshape(-1, 1, 3); h = (d * D.reshape(-1, 1, 3)).sum(2); lat = np.linalg.norm(d - h[..., None] * D.reshape(-1, 1, 3), axis=2); low = np.maximum(np.where(lat < .008, h + .0046, 0).max(1).reshape(nv + 1, nu + 1), .0022); H = low.copy()
        for _ in range(14): e = np.pad(H, 1, mode="edge"); H = np.maximum(.4 * H + .15 * (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]), low); H[0], H[1] = -.0012, .0014
        G = P + D * H[..., None]; F = T.grid_faces(nv + 1, nu + 1); n = np.cross(G[3, nu // 2 + 1] - G[3, nu // 2], G[4, nu // 2] - G[3, nu // 2]); s.P.put(name, G.reshape(-1, 3), F if n @ D[3, nu // 2] > 0 else F[:, ::-1], TWEED, .0034, 1, .95); s.weave(name)

    def details(s):
        """Horn buttons, one replaced; patch pockets pulled out of shape by books; leather on the elbow; a pen."""
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; row = lambda zz: float(np.interp(-zz, -z, np.arange(len(z)))); L = []; cf = s.COATKW["overlap"][0]
        for k, zz in enumerate(s.BTN): p, q = s.on(X, N, row(zz), cf, .0035), s.on(X, N, row(zz), cf, .02); n = (q - p) / np.linalg.norm(q - p); (s.P.put("jbutton1", *button(p, n, .0100), BRASS, 0, 0, .4, 1.0) if k == 1 else L.append(button(p, n, .0105)))
        v, F = join(L); s.P.put("jbuttons", v, F, HORN, 0, 0, .35)
        for S, q, z0, z1, arc, ha, pf, gp in (("Left", 1, .958, .816, .158, .074, .0150, .013), ("Right", -1, .996, .866, .176, .070, .0050, .006)):  # left: a book in it; right: worn flat by the bag, its flap pushed inside
            A, B = s.panel(S + "Front"); zz = s.g.panels[S + "Front"]["X"][:, 0, 2]; r = lambda h: float(np.interp(-h, -zz, np.arange(len(zz)))); L_ = np.linalg.norm(np.diff(A, axis=1), axis=2).sum(1); L0 = np.interp(r(1.03), np.arange(len(A)), L_); arc = (lambda q_, a0=arc, L_=L_, L0=L0: a0 + np.interp(q_, np.arange(len(L_)), L_) - L0);  # measured from the side seam: the front edge runs away below
            book_ = (lambda u, v: .0060 * smoothstep((.80 - abs(u)) / .10) * smoothstep((.86 - v) / .10) * smoothstep((v + .75) / .3)) if q > 0 else (lambda u, v: .0032 * smoothstep((u + .30) / .22) * smoothstep((.99 - u) / .20) * smoothstep((-.44 - v) / .12))  # left the corners of the book, right the flap that lies inside
            pk = s.patch("jpocket" + S, A, B, (r(z0) + r(z1)) / 2, arc, (r(z1) - r(z0)) / 2, ha, .0032, .0034, TWEED, .20, .95, nu=30, nv=30, puff=pf, lift=lambda u, v: (.0075 * smoothstep((1 - abs(u)) / .13) * smoothstep((1 - v) / .13) * smoothstep((v + 1.0) / .5) if q > 0 else 0) + gp * smoothstep((-.45 - v) / .55) * (1 - u ** 2) ** .7 + book_(u, v), top=lambda u: (.9 if q > 0 else .5) * (1 - u ** 2)); s.weave("jpocket" + S)
            if q > 0: s.flap("jflap" + S, A, B, r(z0 + .036), arc, ha + .003, pk)
            else: s.tucked("jflap" + S, A, B, lambda a, ha=ha, m=(r(z0) + r(z1)) / 2, hr=(r(z1) - r(z0)) / 2: (lambda u: m - (.80 + .20 * np.sqrt(1 - u ** 2 / 2)) * hr + .5 * (1 - u ** 2))(np.clip(a / (.941 * ha), -1, 1)), arc, ha + .004)
        al = np.concatenate([np.zeros((len(X), 1)), np.cumsum(np.linalg.norm(np.diff(X, axis=1), axis=2), axis=1)], 1); xb = s.on(X, N, row(1.335), .122, 0)[0]; ab = np.array([np.interp(xb, X[k, :, 0], al[k]) for k in range(len(X))])  # it stands upright, though the front edge slants
        G = s.patch("jbreast", X, N, row(1.335), lambda q_: .030 + .75 * np.interp(q_, np.arange(len(ab)), ab), 2.4, .037,.0036, .0030, TWEED, .10, .95, nv=8, nu=20, lift=lambda u, v: .0034 * smoothstep(-v) * (1 - u ** 2)); s.weave("jbreast")
        G = G if G[0, 10, 2] > G[-1, 10, 2] else G[::-1]; e_, b_ = G[0, 13], G[-1, 13]; u_ = e_ - b_; a_ = G[0, 14] - G[0, 12]; m_ = np.cross(a_, u_); m_ /= np.linalg.norm(m_); m_ *= np.sign(m_ @ (e_ - [0, 0, e_[2]])); u_ = np.array([.09, 0, 1.0]); u_ -= m_ * (u_ @ m_); u_ /= np.linalg.norm(u_)  # the pen stands in the pocket, only its cap looks out; the clip holds the welt
        s.P.put("pen", *tube(np.array([e_ + u_ * a + m_ * h for a, h in ((.0262, .0022), (.0250, .0021), (.0100, .0002), (-.004, -.0016), (-.022, -.0040))]), np.array([.0026, .0040, .0042, .0042, .0040]), 10), "#151213", 0, 0, .25); s.P.put("penclip", *tube(np.array([e_ + u_ * a + m_ * h for a, h in ((.0215, .0050), (.0205, .0072), (.0060, .0066), (-.0080, .0060), (-.0110, .0068))]), np.array([.0011, .0011, .0011, .0011, .0014]), 6), BRASS, 0, 0, .3, 1.0)
        A, B = s.panel("LeftSleeve"); e = s.J2["LeftLowerArm"] + [.010, .060, -.004]; d = np.linalg.norm(A - e, axis=2); r_, c_ = np.unravel_index(d.argmin(), d.shape); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(A[r_], axis=0), axis=1))); wrap_ = l[c_]; hr = .068 / np.linalg.norm(A[min(r_ + 3, len(A) - 1), c_] - A[r_ - 3, c_]) * 6
        if .05 < wrap_ < l[-1] - .05: s.patch("jelbow", A, B, r_ + .5, wrap_, hr, .044, .0013, .0022, PATCH, .95, .6, nu=30, nv=30, lift=lambda u, v: .0017 * smoothstep((1 - np.hypot(u, v) * .96) / .20))
        s.lining(); s.tuck()

    def lining(s):
        """The right sleeve was unpicked, not cut: the seam allowance turned out, one centimetre with the needle holes of the old stitches in it, the lining cut back inside, a few threads left."""
        X, N = s.panel("RightSleeve"); nr, nc = X.shape[:2]; cen = X.mean(1); rn = np.random.default_rng(8); a = np.linspace(0, 2 * np.pi, nc); ax = cen[-1] - cen[-4]; ax /= np.linalg.norm(ax); rows = []
        out = np.stack([X[r] - cen[r] for r in range(nr)]); out /= np.linalg.norm(out, axis=2)[..., None]; w = .0125
        for k in range(nr - 6, nr): rows.append(X[k] - out[k] * .0030)
        rows[-1] = X[-1] - ax * .0060 - out[-1] * .0030
        E, F_ = s.fold(s.V[s.g.panels["RightSleeve"]["id"]][::-1][:, :-1], w, ((.012, -.0020), (.004, -.0020), (-.0008, -.0014), (-.0015, .0004), (-.0007, .0025), (.0018, .0031), (.0065, .0033), (w - .0010, .0031), (w, .0025), (w - .0003, .0016), (w - .003, .0013)), .10); s.P.put("jseam", E, F_, "#5b4d3a", 0, 1, .95)
        G = np.array(rows); V = G.reshape(-1, 3); s.P.put("jlining", V, T.grid_faces(len(G), nc), "#5e5445", .0008, 0, .5); l = np.tile(np.append(0, np.cumsum(np.linalg.norm(np.diff(X[-1], axis=0), axis=1))), len(G)); st = np.abs(((l / .0115) % 1) - .5) < .13; s.P.paint("jlining", np.where(st[:, None], hexc("#3a383a"), hexc("#5e5445"))); L = []
        for k, j in enumerate((nc * np.array([.14, .20, .47, .62, .83])).astype(int)): p = X[-1, j]; ln = (.018, .034, .012, .026, .015)[k]; q = np.linspace(0, 1, 7)[:, None]; L.append(tube(p - ax * .002 + ax * ln * q ** 1.1 * .35 + np.array([0, 0, -1.0]) * ln * .8 * q ** 1.3 + out[-1, j] * (.003 + .006 * np.sin(q * 3 + k)) * q, .00032, 4))
        v, F = join(L); s.P.put("jthreads", v, F, TWEED, 0, 0, .9); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(X[-1], axis=0), axis=1))); L = []
        for d in np.arange(.004, l[-1] - .003, .0062) + rn.normal(0, .0004, len(np.arange(.004, l[-1] - .003, .0062))):
            g_ = lambda A, r: np.array([np.interp(d, l, A[r, :, k]) for k in range(3)]); e = g_(X, -2) - g_(X, -1); e /= np.linalg.norm(e); m = g_(N, -1); m /= np.linalg.norm(m); m *= np.sign(m @ np.array([np.interp(d, l, out[-1, :, k]) for k in range(3)])); t_ = np.cross(m, e); q = np.linspace(0, 2 * np.pi, 7)[:-1]; p = g_(X, -1) + e * .0050 + m * .0036; L.append((p + e * (np.cos(q) * .0009)[:, None] + t_ * (np.sin(q) * .0007)[:, None], [list(range(6))]))
        v, F = join(L); s.P.put("jholes", v, F, "#120d0a", 0, 0, .95)

    def tie(s):
        """Knitted tie, pulled loose years ago: both sides of the loop show in the open collar."""
        S = s.surface("pshirt"); S2 = s.surface("pshirt", "scollar"); z0 = 1.463; top = S.drop(np.array([[-.007, -.20, z0]]), .0105)[0]; Q = np.array([S.drop(np.array([[-.007 + .016 * t + .004 * np.sin(5 * t), -.20, z0 - .012 - .238 * t]]), .0060)[0] for t in np.linspace(0, 1, 30)]); Q, N = s.lie(Q, S, .0058, 6); s.ribbon("tie", Q, N, np.interp(np.arange(30), [0, 1, 4, 11, 29], [.0185, .0205, .033, .047, .058]), .0030, TIE, .95)
        n = N[0]; up = np.array([0, 0, 1.0]); t = np.cross(up, n); t /= np.linalg.norm(t); P = []; r_ = np.array(s.P["scollar"][0], float).reshape(-1, 73, 3)
        SK = s.surface("body")
        for je, sg in ((1, -1), (71, 1)):  # the band lies round the stand of the collar, under its leaves, and comes out where they end
            js = np.arange(36, je, -1 if sg < 0 else 1); o_ = r_[4, js] - r_[2, js]; o_[:, 2] = 0; o_ /= np.linalg.norm(o_, axis=1)[:, None]; q0 = .74 * r_[1, js] + .26 * r_[2, js] + o_ * .0036; tg = t * np.sign(t[0]) * sg; e = q0[-1]; q1 = np.array([e * .80 + top * .20 + [0, -.0030, -.0020], e * .45 + top * .55 + [0, -.0030, .0020], top + tg * .0085 + up * .0110 - n * .0010, top + tg * .0050 + up * .0020 - n * .0010]); q = resample(spline(np.concatenate([q0[::3], q1]), 160), 70); k = smoothstep((cKDTree(q0).query(q)[0] - .004) / .018)[:, None]; N0 = o_[cKDTree(q0).query(q)[1]]; free = k[:, 0] > .05
            for _ in range(4): p_ = S.push(q, .0036, 1); p_ = SK.push(p_, .0060, 1); q = q + (p_ - q) * k; q[1:-1] += .5 * k[1:-1] * (.5 * (q[:-2] + q[2:]) - q[1:-1])
            m = N0 * (1 - k) + S.dist(q, 24)[1] * k; m[-6:] = m[-6:] * .4 + n * .6; m /= np.linalg.norm(m, axis=1)[:, None]
            for _ in range(6): m[1:-1] = .25 * m[:-2] + .5 * m[1:-1] + .25 * m[2:]
            m /= np.linalg.norm(m, axis=1)[:, None]; s.ribbon("tieloop%d" % sg, q, m, np.interp(np.linspace(0, 1, 70), [0, .70, .92, 1], [.018, .018, .019, .013]), .0022, TIE, .95); d, i = cKDTree(q).query(r_[4:].reshape(-1, 3)); p = r_[4:].reshape(-1, 3) - q[i]; hh = (p * m[i]).sum(1); lat = np.linalg.norm(p - m[i] * hh[:, None], axis=1); r_[4:] += (m[i] * (np.maximum(.0042 - hh, 0) * smoothstep((.030 - lat) / .016) * (hh > -.012))[:, None]).reshape(r_[4:].shape)
        V_, F_, *k_ = s.P["scollar"]; s.P["scollar"] = (np.asarray(r_.reshape(-1, 3), np.float32), F_, *k_)
        a = np.linspace(0, 2 * np.pi, 37)[:-1]; fr_ = smoothstep(np.sin(a) / .5)  # a plain knot, drawn tight once and never opened since: one turn lies over the other, the shoulders are pinched, underneath it closes round the blade
        for zz, w, h, b_ in ((.0168, .0088, .0022, .0030), (.0172, .0112, .0046, .0036), (.0155, .0138, .0070, .0042), (.0122, .0154, .0084, .0046), (.0082, .0158, .0092, .0048), (.0040, .0152, .0096, .0048), (.0000, .0143, .0097, .0046), (-.0040, .0133, .0095, .0044), (-.0080, .0122, .0089, .0040), (-.0118, .0112, .0079, .0036), (-.0150, .0104, .0063, .0030), (-.0170, .0098, .0042, .0024), (-.0172, .0088, .0018, .0018)):
            c_, s_ = np.cos(a), np.sin(a); x = np.sign(c_) * np.abs(c_) ** .86 * w; y = np.where(s_ > 0, np.abs(s_) ** .72 * h, s_ * b_); z = zz + .0021 * c_ * smoothstep((zz + .004) / .016) - .0015 * c_ * smoothstep((-.004 - zz) / .010); v = z - .30 * x; g_ = lambda q, w_: np.exp(-((v - q) / w_) ** 2)
            y = y + fr_ * (.0016 * smoothstep((v + .0012) / .0011) * smoothstep((.0150 - zz) / .005) - .0010 * g_(.0072, .0011) * smoothstep((x + .009) / .008) - .0009 * g_(-.0078, .0012) * smoothstep((.006 - x) / .008) + .0006 * g_(.0100, .0016) + .0005 * g_(-.0052, .0016) - .0006 * np.exp(-((x - .0016 - .10 * z) / .0016) ** 2) * smoothstep((-.0060 - z) / .006)); x = x * (1 - .07 * np.exp(-((zz - .0010) / .0035) ** 2) * (c_ > 0)); P.append(top + up * (z * np.cos(.09) + x * np.sin(.09))[:, None] + t * (x * np.cos(.09) - z * np.sin(.09))[:, None] + n * (y + .001)[:, None])
        P = np.array(P); m_ = len(P); i = np.arange(m_ * 36).reshape(m_, 36); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist() + [list(range(36)), list(range((m_ - 1) * 36, m_ * 36))[::-1]]; s.P.put("tieknot", P.reshape(-1, 3), [q[::-1] for q in F], TIE, 0, 1, .95)

    def oxfords(s):
        """Low town shoes, resoled twice: cut below the ankle bone, two facings laced over a tongue, a flat heel."""
        for S in ("Left", "Right"):
            B, vt = s.lowshoe(S); gap = lambda f_: np.interp(f_, [0, .06, .30, 1], [.012, .036, .043, .054]); us = np.unique(np.round(np.concatenate([np.linspace(-1, 1, 53), [q * a for q in (-1, 1) for a in (.004, .010, .016, .021, .026, .031, .036, .042, .190, .198, .206, .214)]]), 4)); u, v = np.meshgrid(us, np.linspace(0, 1, 231)); q_ = np.linspace(0, .45, 400); fp = B.p(np.zeros(400), q_); d_ = (fp - B.an) @ B.f; arc = np.append(0, np.cumsum(np.linalg.norm(np.diff(fp, axis=0), axis=1))); at = lambda d: np.interp(-np.asarray(d, float), -np.minimum.accumulate(d_), q_); vf = float(at(.114)); vc = float(at(B.tip - .056)); v1 = float(vt(np.zeros(1))[0]); a1, af = np.interp([v1, vf], q_, arc); va = lambda a: np.interp(a, arc, q_)
            seam = lambda a: at(np.interp(a, [0, .08, .16, .30, .50, .75, 1], [.117, .117, .123, .124, .100, .070, .055]))
            def lift(u, vv):  # thickness of what lies on what: cap, vamp, facings; between the facings the tongue
                a = np.abs(u); f_ = np.clip((vv - vf) / (v1 - vf), 0, 1); w = gap(f_); fac = smoothstep((vv - seam(a)) / .0085 + .5); in_ = smoothstep((w + .003 - a) / .005) * smoothstep((vv - vf + .001) / .003)
                return .0027 * fac * (1 - in_) + .0013 * smoothstep((vc + .012 * a ** 2 - vv) / .004 + .5) - .0022 * in_ + .0007 * fac * np.exp(-((a - .204) / .0075) ** 2) * (vv > vf)
            vv = vt(u, v); G = B.p(u, vv, lift(u, vv)); tn = np.linspace(-1, 1, 11)[None] * np.interp(np.linspace(0, 1, 9), [0, .6, .85, 1], [.150, .165, .150, .110])[:, None]; tv = va(a1 + np.linspace(-.024, .013, 9)[:, None] - .003 * (tn / .16) ** 2); TG = B.p(tn, tv, -.0006 + .0026 * np.linspace(0, 1, 9)[:, None] ** 2)
            for k, q in ((1, .55), (0, 0.0)): c = G[k + 1].mean(0); G[k] = c + (G[k + 1] - c) * q + B.f * (.0018 if k else .0026)
            X, F = closed(boots.toe(G)); s.P.put(S + "Oxford", X, F, "#3a2416", .0024, 1, .45); F = T.grid_faces(9, 11); n_ = np.cross(TG[4, 6] - TG[4, 5], TG[5, 5] - TG[4, 5]); s.P.put(S + "OxTongue", TG.reshape(-1, 3), F if n_ @ B.f > 0 else F[:, ::-1], "#2c1a10", .0022, 1, .55); L, Le = [], []; ra = af + (a1 - af) * np.linspace(.06, .80, 5); rows = va(ra); hs = lambda u, v: lift(np.asarray(u, float), np.asarray(v, float))
            for i, (V, F, n) in enumerate(boots.sole(B)): s.P.put(f"{S}OxSole{i}", V, F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)
            ue = .082; mu = float(np.linalg.norm(B.p(.05, rows[2]) - B.p(-.05, rows[2]))) / .10; lay = lambda uu, aa, h_: B.p(uu, va(aa), np.maximum(hs(uu, va(aa)), hs(np.full(len(uu), .05), va(aa))) + h_)
            def lace(uu, aa, hh, w=.0036, th=.0024):  # a flat woven lace, an oval that lies on the leather
                uu, aa, hh = np.broadcast_arrays(*(np.asarray(q, float) for q in (uu, aa, hh))); p = lay(uu, aa, hh); m = len(p); nn = lay(uu, aa, hh + .004) - p; d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; sd = np.cross(d, nn); sd /= np.linalg.norm(sd, axis=1)[:, None]; e = np.linspace(0, 2 * np.pi, 7)[:-1]; w, th = (np.broadcast_to(q, (m,))[:, None] / 2 for q in (w, th)); L.append(((p[:, None] + (w * np.cos(e))[..., None] * sd[:, None] + (th * np.sin(e))[..., None] * np.cross(d, sd)[:, None]).reshape(-1, 3), tube(p, .001, 6)[1]))
            for k, v in enumerate(rows):
                for sg in (-1, 1): h_ = float(hs(np.array([ue]), np.array([v]))[0]) + .0022; p = B.p(np.array([sg * ue]), np.array([v]), h_)[0]; r = B.p(np.array([sg * ue]), np.array([v + .008]), h_)[0] - p; r /= np.linalg.norm(r); x = B.p(np.array([sg * (ue + .03)]), np.array([v]), h_)[0] - p; x -= r * (x @ r); x /= np.linalg.norm(x); e = np.linspace(0, 2 * np.pi, 13)[:-1]; Le.append(tube(p + np.cos(e)[:, None] * r * .0030 + np.sin(e)[:, None] * x * .0030, .0009, 5, True))
            q = np.linspace(-1.16, 1.16, 15); dip = lambda q: .0016 - .0042 * (np.abs(q) / 1.16) ** 12; na = lambda q: .0036 * (1 - .30 * np.minimum(np.abs(q), 1.1) ** 6); lace(ue * q, ra[0], dip(q), na(q))  # one bar at the bottom, then over and under from eyelet to eyelet
            for k in range(4):
                for sg in (-1, 1): lace(-sg * ue * q, ra[k] + (ra[k + 1] - ra[k]) * (np.clip(q, -1, 1) + 1) / 2, dip(q) + .0023 * np.exp(-(q / .34) ** 2) * ((k + (S == "Left")) % 2 == (sg > 0)), na(q))
            ak = ra[3] - .0010; e = np.linspace(-.16, 1, 12)  # the bow has slipped down in front of the hem
            for sg in (-1, 1): lace(sg * ue * (1 - e), ra[4] + (ak - ra[4]) * np.maximum(e, 0), dip(1 - e) + .0034 * smoothstep(e / .30), na(1 - e))
            m = 1 if S == "Left" else -1  # tied in a hurry: two loops of different size, two ends of different length, all of it slipped to one side
            for sg, R_, wl, be in ((m, .0215, .0050, 30), (-m, .0165, .0042, 48)): e = np.linspace(0, 1, 19); y, z = R_ * np.sin(np.pi * e) ** .9, wl * np.sin(2 * np.pi * e); lace(sg * (np.cos(be * DEG) * y - np.sin(be * DEG) * z) / mu, ak - np.sin(be * DEG) * y - np.cos(be * DEG) * z, .0040 + .0016 * np.sin(np.pi * e) ** 2, .0034 - .0008 * np.abs(2 * e - 1) ** 4)
            for sg, ln, be, cu in ((m, .031, 72, .005), (-m, .019, 58, -.003)): e = np.linspace(0, 1, 13); y, z = ln * e, cu * np.sin(np.pi * e * .9); f_ = np.where(e < .96, 1, .35); lace(sg * (.0020 + np.cos(be * DEG) * y - np.sin(be * DEG) * z) / mu, ak - np.sin(be * DEG) * y - np.cos(be * DEG) * z, .0044 - .0018 * e + .0006 * np.sin(np.pi * e), .0034 * f_, .0022 * f_)
            e = np.linspace(-1, 1, 9); f_ = np.maximum(1 - e ** 4, .16) ** .6; lace(.0052 * e / mu, ak + .0012 * e, .0056, .0068 * f_, .0050 * f_); v, F = join(L); s.P.put(S + "OxLaces", v, F, "#1c1815" if S == "Right" else "#8d7c5c", 0, 0, .7); v, F = join(Le); s.P.put(S + "OxEyelets", v, F, "#4b3520", 0, 0, .5)

    def satchel(s):
        """Canvas and leather, twelve years of lecture notes: over the left shoulder, against the right hip, out of the way of the hand that matters."""
        CL = ("jacket", "jlapelLeft", "jlapelRight", "jcollar", "jpocketRight"); S = s.surface(*CL); hip = S.drop(np.array([[-.30, .018, .945]]), .0)[0]; up = np.array([0, 0, 1.0]); n = hip - s.J2["Hips"]; n[2] = 0; n /= np.linalg.norm(n); t = np.cross(up, n); t *= np.sign(t[1] * -1); R = np.stack([t, up, n], 1); W_, H_, D_ = .285, .205, .070; c = hip + n * (D_ / 2 + .004) - up * .010; R = rig.rot(n, -5) @ rig.rot(t, 4) @ R
        def w(q):  # canvas gives way: the top hangs through between the rings, one lower corner has dropped, the flap has a dent where the arm presses
            q = np.array(q, float); x, y, z = q[..., 0], q[..., 1], q[..., 2]; k = np.clip(y / H_ + .5, 0, 1.1); q[..., 1] = y - .024 * np.cos(np.clip(x / W_ * np.pi, -np.pi / 2, np.pi / 2)) ** .8 * k ** 1.3 - (.0110 * smoothstep((x / W_ + .5) / 1.0) - .0030) * (1 - k); q[..., 2] = z - .0110 * np.exp(-((x - .050) / .042) ** 2 - ((y - .002) / .034) ** 2) * smoothstep(z / .02) + .0040 * np.sin(x * 21 + 1) * (1 - k) * np.sign(z); return c + q @ R.T
        def pad(W2, H2, z0, z1, bulge, m=20, sag=0.0):  # a soft box: rounded outline, front and back bellied
            a = np.linspace(0, 2 * np.pi, 65)[:-1]; se = lambda v, e: np.sign(v) * np.abs(v) ** e; o = np.stack([W2 / 2 * se(np.cos(a), .32), H2 / 2 * se(np.sin(a), .32)], 1); o[:, 1] -= sag * np.cos(np.clip(o[:, 0] / W2 * np.pi, -1.5, 1.5)) * (o[:, 1] < 0); L = []
            for q, e in ((.0, .0), (.55, .0), (.86, .0), (.96, .0), (1.0, .10), (1.0, .5), (1.0, .9), (.96, 1.0), (.86, 1.0), (.55, 1.0), (.0, 1.0)): z = z0 + (z1 - z0) * e; b = bulge * (1 - q ** 2) * (1 if e == 1.0 else -.4 if e == 0.0 else 0); L.append(np.concatenate([o * max(q, .02), np.full((64, 1), z + b)], 1))
            X = np.array(L); i = np.arange(len(L) * 64).reshape(-1, 64); return X.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
        v, F = pad(W_, H_, -D_ / 2, D_ / 2 - .006, .010, sag=.012); o = v - v.mean(0); nn = T.Body(v, F).N; F = F if (nn * o).sum() > 0 else F[:, ::-1]; s.P.put("satchel", w(v), F, "#5d5138", 0, 1, .9)
        u, q = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 22)); kq = smoothstep((q - .30) / .26); half = W_ / 2 * .955 * (1 - kq) + (W_ / 2 + .004) * kq - .012 * np.clip(q - .8, 0, 1) * 5 * np.abs(u) ** 6; y = - H_ / 2 * (1 - (1 - np.minimum(np.abs(u * half) / (W_ / 2), .97) ** 6.25) ** .16) * (1 - smoothstep((q - .34) / .22)) + np.interp(q, [0, .18, .30, 1], [H_ / 2 - .020, H_ / 2 + .004, H_ / 2 - .004, -H_ / 2 + .045]) - .016 * (1 - np.abs(u) ** 2.2) * smoothstep((q - .75) / .25); z = np.interp(q, [0, .10, .18, .24, .32, 1], [-D_ / 2 - .003, -D_ / 2 + .010, 0, D_ / 2 - .010, D_ / 2 + .001, D_ / 2 + .004]) + .010 * np.cos(u * 1.5) * smoothstep((q - .3) / .3) * (1 - .4 * q) + .0018 * np.sin(u * 7 + q * 5); G = np.stack([u * half, y, z], -1); F = T.grid_faces(22, 25); nn = T.Body(G.reshape(-1, 3), F).N; F = F if nn[:, 2].sum() > 0 else F[:, ::-1]; s.P.put("satflap", w(G.reshape(-1, 3)), F, PATCH, .0030, 1, .5)
        for k in (-1, 1):  # two straps with buckles, one torn off and mended with cord
            x = k * .080; C_ = np.array([[x, H_ / 2 - .03 - .012 * i, D_ / 2 + .0150 + .0015 * np.sin(i)] for i in range(10)] + [[x, -H_ / 2 + .042 - .010 * i, D_ / 2 + .0095 - .0016 * i] for i in range(4)]); C_ = resample(C_, 24); s.ribbon("satstrap%d" % k, w(C_), n, .020, .0026, LEATHER); a = np.linspace(0, 2 * np.pi, 33)[:-1]; sq = lambda v: np.sign(v) * np.abs(v) ** .35; b = w(np.stack([x + .0145 * sq(np.cos(a)), -H_ / 2 + .058 + .0115 * sq(np.sin(a)), np.full(32, D_ / 2 + .0165)], 1)); s.P.put("satbuckle%d" % k, *tube(b, .0017, 6, True), BRASS, 0, 0, .35, 1.0)
        # the strap: one taut line from ring to ring over the left shoulder, outside the collar, over everything that lies under it
        hw, th, wire, rl = .017, .0034, .0019, .0125; lean = {k: .46 for k in (-1, 1)}; tb = lambda k, x, y, z=0: w([k * x, H_ / 2 - .040 + (y - H_ / 2 + .040) * np.cos(lean[k]) + z * np.sin(lean[k]), .002 - (y - H_ / 2 + .040) * np.sin(lean[k]) + z * np.cos(lean[k])]); bar = {k: tb(k, W_ / 2 + .0075, H_ / 2 + .010) for k in (-1, 1)}; fk = 1 if bar[1][1] < bar[-1][1] else -1; la = s.J2["LeftUpperArm"]; jc = np.asarray(s.P["jcollar"][0]); e_ = jc[(np.abs(jc[:, 1] - la[1]) < .05) & (jc[:, 0] > 0)][:, 0].max(); x0 = max(e_ + hw + .006, la[0] - .055); sh = S.drop(np.array([[x0, la[1] + .004, la[2] + .14]]), .003)[0]; dn = R[:, 2]; dk = {k: R[:, 2] * np.cos(lean[k]) + R[:, 1] * np.sin(lean[k]) for k in bar}; uk = {k: R[:, 1] * np.cos(lean[k]) - R[:, 2] * np.sin(lean[k]) for k in bar}
        side = lambda c: np.concatenate([np.maximum(c[:, :1], (x0 - .62 * np.maximum(sh[2] - .012 - c[:, 2:], 0) - 1.2 * np.maximum(sh[2] - .182 - c[:, 2:], 0) ** 1.2)), c[:, 1:]], 1); d = {k: up.copy() for k in bar}
        for _ in range(2): fr, bk = (bar[k] + d[k] * 2 * rl for k in (fk, -fk)); Q = spline([fr, (-.160, -.160, 1.215), (-.060, -.180, 1.320), (.040, -.150, 1.430), sh + [.0, -.060, -.012], sh, sh + [.0, .060, -.020], (.040, .140, 1.430), (-.060, .150, 1.320), (-.170, .150, 1.200), bk], 150); c_, N, B = s.strip(Q, S, hw, .0030, side, (dk[fk], dk[-fk]), free=.16); d = {fk: (c_[6] - fr) / np.linalg.norm(c_[6] - fr), -fk: (c_[-7] - bk) / np.linalg.norm(c_[-7] - bk)}
        c_ = s.press([k for k in CL if k != "jpocketRight"], S, c_, N, B, hw, .0030, soft=1); bars, riv = s.ringstrap("satband", c_, N, B, 2 * hw, th, wire); L, Lr = [], []; a = np.linspace(0, 2 * np.pi, 41)[:-1]; sq = lambda v: np.sign(v) * np.abs(v) ** .42
        for k, b1, B1 in ((fk, bars[0], B[0]), (-fk, bars[1], B[-1])):
            v_ = bar[k] - b1; l = np.linalg.norm(v_); v_ /= l; B1 = B1 * np.sign(B1 @ dk[k]) + dk[k]; B1 = B1 - v_ * (B1 @ v_); B1 /= np.linalg.norm(B1); L.append(tube(b1 + v_ * l / 2 + B1 * (sq(np.cos(a)) * (hw + .0042))[:, None] + v_ * (sq(np.sin(a)) * (l / 2))[:, None], wire, 6, True)); out = R[:, 0] * k; y = np.linspace(H_ / 2 - .062, H_ / 2 - .002, 8); Rt = wire + .0030  # a tab of the same leather holds the ring on the narrow side of the bag
            pt = np.concatenate([[tb(k, W_ / 2 + a_, b_) for a_, b_ in zip(np.linspace(.0030, .0072, 8), y)], [bar[k] - out * Rt * np.cos(q) + uk[k] * Rt * np.sin(q) for q in np.linspace(0, np.pi, 9)], [tb(k, W_ / 2 + .0088 - .0010 * min(j, 3), H_ / 2 - .004 - .010 * j) for j in range(4)]]); nt = np.concatenate([np.repeat(out[None], 8, 0), [out * np.cos(q) - uk[k] * np.sin(q) for q in np.linspace(0, np.pi, 9)], np.repeat(-out[None], 4, 0)]); s.ribbon("sattab%d" % k, pt, nt, .032, .0030, LEATHER, up=dk[k]); p = tb(k, W_ / 2 + .0092, H_ / 2 - .024); Lr.append(button(p, out, .0042))
        for p, m in riv: Lr.append(button(p - m * .0008, m, .0040))
        v, F = join(L); s.P.put("satrings", v, F, BRASS, 0, 0, .35, 1.0); v, F = join(Lr); s.P.put("satrivets", v, F, BRASS, 0, 0, .4, 1.0)

    def bare(s):
        super().bare(); [s.P.pop(k) for k in [q for q in s.P if q[-4:] == "Boot" or q[-5:-1] == "Sole" or q == "garter" or q[:5] == "brace"]]; s.jacket(); s.inside("pshirt", "jacket"); s.inside("ptrousers", "jacket", d=.0060); s.inside("waistband", "jacket", d=.0052); s.jlapels(); s.jcollar(); s.details(); s.tie(); s.oxfords(); s.socks(); s.satchel()


if __name__ == "__main__":
    q = "f" if "fine" in sys.argv else ""; f.FINE.update(f.FINEST if q else {})
    for a in sys.argv[1:]:
        if a == "fine": continue
        a, _e, nm = a.partition("="); t = time.time(); body("scholar"); h = {"under": Under, "tweed": Tweed}[a](); h.bare(); h.P.save(os.path.join(f.FIG, (nm or "hero_" + a + q) + ".npz")); print(a, "%.1fs" % (time.time() - t), sorted(h.P))
