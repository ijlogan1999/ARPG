"""The same woman out of her coat: the plain layer every item lies on, and her starting gear as a second set.

python gear.py under     body, shirt, braces, trousers, socks          -> hero_under.npz
python gear.py tweed     the same with tweed jacket, oxfords, satchel  -> hero_tweed.npz
"""
import sys, os, time
import numpy as np
from plain import *
from scipy.spatial import cKDTree
from sculpt import Mesh, smoothstep, spline
TWEED, TWEED2, PATCH, HORN, TIE = "#54452f", "#332b22", "#3f2a1c", "#2b211b", "#2e2a30"


class Under(Scholar):
    OPEN = 5; TR = (1.0, .064); SOCK = -1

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
                e = min(1 - abs(u[i, j]), 1 - abs(v[i, j])); q = h + puff * smoothstep(e / .5) + (lift(u[i, j], v[i, j]) if lift else 0); G[i, j] = s.on(X, N, row + b[i, j] * hr + (top(u[i, j]) * (1 - v[i, j]) / 2 if top else 0), arc + a[i, j] * ha, q)
        F = T.grid_faces(nv + 1, nu + 1); n = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0]); m = s.on(X, N, row, arc, h + .02) - s.on(X, N, row, arc, h); s.P.put(name, G.reshape(-1, 3), F if n @ m > 0 else F[:, ::-1], col, th, 1, rough); return G

    # ------------------------------------------------------------ the plain layer
    def socks(s):
        """Grey wool, darned at the left heel. What she walks in when nothing is on the feet slot."""
        b = f.rest("L2")[0]
        for S in ("Left", "Right"):
            k = (b.bone((S + "Foot", S + "Toes", S + "LowerLeg")) > .5) & (b.V[:, 2] < .30) & (b.V[:, 2] > s.SOCK); F = b.F[k[b.F].all(1)]; u = np.unique(F); m = np.full(len(k), -1); m[u] = np.arange(len(u)); X = Mesh(b.V[u].copy(), m[F]); toes = smoothstep((b.bone((S + "Toes",))[u] - .3) / .5); z = X.V[:, 2].copy()
            for _ in range(3):  # wool bridges the toes
                X.smooth(.15 + .85 * toes, 14); N = X.normals(); X.V += N * (.0011 + .0016 * toes)[:, None]
            if s.SOCK > 0:  # only what the low shoe leaves free
                an, tp = s.J[S + "Foot"], s.Tp[S + "Toes"]; d_ = tp - an; d_[2] = 0; d_ /= np.linalg.norm(d_); q = X.V - an; a_ = np.abs(np.arctan2(q @ np.array([-d_[1], d_[0], 0]), q @ d_ - .012)) / np.pi; ok = X.V[:, 2] > np.interp(a_, *s.TOPL) - .007; F = m[F]; F = F[ok[F].all(1)]; w_ = np.unique(F); m = np.full(len(X.V), -1); m[w_] = np.arange(len(w_)); s.P.put(S + "Sock", X.V[w_], m[F], "#6a675f", .0012, 1, .95); continue
            q = np.maximum(X.V[:, 2], np.where(z < .012, z, 0)); X.V[:, 2] = np.where(X.V[:, 2] < .0015, .0015, X.V[:, 2]); h = X.V[:, 2]; X.V += X.normals() * (.0012 * np.sin(h * 420) * smoothstep((h - .12) / .05))[:, None]; s.P.put(S + "Sock", X.V, m[F], "#6a675f", .0012, 1, .95)

    def plain_shirt(s, **kw):
        """Top button undone: the neck of the shirt stands open."""
        super().plain_shirt(**kw); g, V, D = s.gs, s.Vs.copy(), s.Ds; n = g.nt
        for q, S in ((1, "Left"), (-1, "Right")):
            i = g.panels[S + "Front"]["id"]; X = V[i]; z0, z1 = X[n + s.OPEN, 0, 2], X[n, 0, 2]; k = smoothstep((X[..., 2] - z0) / (z1 - z0 + .012)) * np.exp(-(np.abs(X[..., 0]) / .050) ** 2); X[..., 0] += q * .019 * k; e, m, _c = s.b1.dist(X, 8); V[i] = X + m * (np.maximum(.0045 - e, 0) * smoothstep(k * 4))[..., None]
        s.Vs = V; W, F = f.weld(D, V); q = s.P["pshirt"]; s.P["pshirt"] = (np.asarray(W, np.float32), F, *q[2:])

    def iron(s, name, seeds, V, D):
        s.D = D; V = s.relax(V, seeds); W, F = f.weld(D, V); q = s.P[name]; s.P[name] = (W, F, *q[2:]); return V

    def trousers(s):
        super().trousers(); d, D = s.Vt, s.Dt; s.Vt = s.iron("ptrousers", (((0, .085, .955), .060, 60), ((0, .050, .915), .045, 60), ((0, -.030, .925), .040, 25)), d, D)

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
                tau = np.clip(tau * .97 + tl * .6, -.6, .6); c = c + N * lift[:, None]; c[0], c[-1] = a, b
        t, B, N = frame(c, tau); return c, N, B

    def press(s, names, S, c, N, B, hw, h, depth=.0035):
        """The cloth gives way under a loaded strap: where it lies on, strap and cloth go in together, beside it the cloth stands up again."""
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
        C = np.concatenate([a[0], c, b[0][::-1]]); n = np.concatenate([a[1], N, b[1][::-1]]); u = np.concatenate([a[2], B, b[2][::-1]]); ww = np.full(len(C), w); ww[0] = ww[-1] = w * .72; V, F = s.ribbon(None, C, n, ww, th, up=u); s.P.put(name, V, F, LEATHER, 0, 0, .5); return bars, riv

    def waist(s):
        """The waistband lies on the shirt, no belt: braces hold the trousers up."""
        P = np.concatenate([np.asarray(s.P[k][0]) for k in ("pshirt", "ptrousers")]); q = P[(np.abs(P[:, 2] - 1.205) < .018) & (np.hypot(P[:, 0], P[:, 1]) < .22)]; c = np.append((q[:, :2].min(0) + q[:, :2].max(0)) / 2, 1.205); R = T.hull_radius(q[:, :2], c[:2]) + .0026; m = len(R); o = np.stack([np.sin(T.TH), -np.cos(T.TH), 0 * T.TH], 1); L = c + o * R[:, None]; up = np.array([0, 0, 1.0]); L[:, 2] += .010 * np.maximum(o[:, 1], 0); X = np.array([L + up * .012 - o * .0030, L + up * .018 - o * .0022, L + up * .019 + o * .0006, L + up * .017 + o * .0024, L - up * .016 + o * .0026, L - up * .019 + o * .0012, L - up * .019 - o * .003]); i = np.arange(7 * m).reshape(7, m); s.P.put("waistband", X.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4), CLOTHC, 0, 0, .9); s.bandL, s.bando = L, o; s.bandout = (X[2:6].reshape(-1, 3), np.stack([i[:3], np.roll(i, -1, 1)[:3], np.roll(i, -1, 1)[1:4], i[1:4]], -1).reshape(-1, 4))
        for nm, inn in (("pshirt", .0048), ("ptrousers", .0034)):  # shirt and trousers go in behind it
            V, F, *r = s.P[nm]; V = np.array(V, float); d = V[:, :2] - c[:2]; a = np.arctan2(d[:, 0], -d[:, 1]); rr = np.hypot(*d.T); Rb = np.interp(a, np.append(T.TH, np.pi), np.append(R, R[0])); zb = c[2] + .010 * np.maximum(-np.cos(a), 0); up_ = np.maximum(V[:, 2] - zb - .032, 0); dn = np.maximum(zb - .019 - V[:, 2], 0); lim = Rb - inn + (up_ * .75 if nm == "pshirt" else dn * 1.0); V[:, 2] = np.minimum(V[:, 2], zb + (.013 if nm == "ptrousers" else 9)); m_ = (rr < .24) & (np.abs(V[:, 2] - zb) < .055) & (rr > lim); V[m_, :2] = c[:2] + d[m_] * (lim[m_] / rr[m_])[:, None]; s.P[nm] = (np.asarray(V, np.float32), F, *r)

    def braces(s):
        """Button braces over the shirt, crossed behind."""
        s.P.put("_band", *s.bandout, CLOTHC); S = s.surface("pshirt", "_band"); s.P.pop("_band"); z0 = 1.200
        front = lambda x: S.drop(np.array([[x, -.20, z0]]), .0025)[0]; L = []; bk = S.drop(np.array([[.0, .25, 1.33]]), .0025)[0]
        for k, q in ((0, 1), (1, -1)):
            sh = S.drop(np.array([[q * .098, .012, 1.62]]), .0025)[0]; end = S.drop(np.array([[-q * .062, .22, z0 + .012]]), .0025)[0]; Q = resample(spline([front(q * .082), front(q * .084) * [1, 1, 0] + [0, 0, 1.36], front(q * .090) * [1, 1, 0] + [0, .010, 1.50], sh, [q * .080, .100, 1.50], [q * .030, .105, 1.38], end], 90), 90); Q, N = s.lie(Q, S, .0022 + .0016 * k); s.ribbon("brace%d" % k, Q[6:-6], N[6:-6], .030, .0016, "#4a4a44", .85)
            for a, m in ((0, slice(0, 9)), (1, slice(len(Q) - 9, len(Q)))):
                s.ribbon("bracetab%d%d" % (k, a), Q[m] + N[m] * .0014, N[m], .021, .0022, LEATHER); j = 1 if a == 0 else -2; b_ = np.cross(N[j], [0, 0, 1.0]); [s.P.put("bracebutton%d%d%d" % (k, a, e > 0), *button(Q[j] + N[j] * .0036 + b_ * .0048 * e, N[j], .0046), HORN, 0, 0, .35) for e in (-1, 1)]

    def bare(s):
        s.skin(); s.eyes(); s.shirt(); s.trousers(); s.waist(); Plain.boots(s); s.braces(); s.hair()


class Tweed(Under):
    """What she owned on the day she was dismissed: a jacket bought for a taller man, the right sleeve unpicked above the elbow."""
    COATKW = dict(d=.0065, pad=(.005, .004), wide=(.026, .024), hem=(lambda a: .812 + .010 * np.cos(a * DEG), lambda a: .806 + .010 * np.cos(a * DEG)), flare=two(flat(.040), flat(.036)), sleeve=(1.140, .300), scut=(None, lambda ph: .016 * np.sin(ph + 2.4) + .009 * np.sin(ph * 3 + .6) + .005 * np.sin(ph * 7)), sopen=(0, 6), overlap=(.046, .036), neck_open=.10, vopen=(.040, .036), zbreak=1.195, folds=(5.5, .0024, .0060),
                  belt=False, ease_waist=.022, ease_free=.032, ease_hip=.019, ease_above=.026, sleeve_ease=.024, cuff_ease=.024, vent=.90, sweep=(4, 8), nl=48, zk=1.105, zh=.96, st=((.212, .012, 1.487), (.208, .012, 1.487)))
    BTN = (1.244, 1.130, 1.018); GORGE = 6; LAPEL = 8; SOCK = .080; TOPL = ([0, .06, .14, .24, .42, .70, .90, 1], [.150, .150, .143, .126, .105, .103, .114, .119]); PADS = (.004, .007)

    def jacket(s, frames=64):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); g = C.coat(m2, T.Trunk(m2), s.J, **s.COATKW); pt = {S: g.panels[S + "Front"]["X"] for S in ("Left", "Right")}; c = {S: int(np.abs(pt[S][g.va + 6, :, 0]).argmin()) for S in pt}
        for z in s.BTN: a, b = (int(np.abs(pt[S][:, c[S], 2] - z).argmin()) for S in ("Left", "Right")); g.sew(g.ids["LeftF"][a:a + 1, c["Left"]], g.ids["RightF"][b:b + 1, c["Right"]])
        for S in ("Left", "Right"):  # collar seam and canvas: the neckline stays where the tailor put it, the fold of the lapel nearly so
            i, b_ = g.ids[S + "F"], g.ids[S + "B"]; nk = g.ids[S + "nk"]; r1 = g.va + s.LAPEL; g.pin["neck" + S] = (np.concatenate([i[:s.GORGE + 1, 0], b_[0, :nk + 1], i[0, :4], b_[0, nk:nk + 3]]), 1.0); g.pin["fold" + S] = (i[s.GORGE + 1:r1 + 1, 0], .55); g.pin["canvas" + S] = (i[1:r1 + 1, 1:7].ravel(), .10)
        q = g.panels["LeftSleeve"]["id"]; g.pin["hand"] = (q[-3:].ravel(), .62)  # the cuff rests on the hand
        D, V = f.drape("j_coat_a", g, s.M, [(m1.V, m1.F)], legs=.15, frames=frames, quality=8, bend=.32, gsm=.45); D["F"] = f.outward(D, V, g, s.J2); s.g, s.D = g, D; V = s.relax(V, (((0, 0, 1.22), .62, 4), ((0, .10, 1.40), .22, 5), ((-.20, .02, 1.42), .12, 8)))  # an iron, not a new jacket
        B = T.Body(m1.V, m1.F); B.N *= np.sign((B.N * (B.V - [0, 0, 1.2])).sum()); e, n, _c = B.dist(V, 6); V = V + n * np.clip(.0020 - e, 0, .012)[:, None]; s.V = V; s.V = V = s.drag(V)
        W, F = f.weld(D, V); s.P.put("jacket", W, F, TWEED, .0032, 1, .95); s.P.inside("jacket", TWEED2); s.W, s.F = W, F; s.weave()
        # shirt sleeve ends inside the jacket sleeve
        q = s.gs.panels["LeftSleeve"]["id"]; q = s.Vs[q[: int(len(q) * .74)]].reshape(-1, 3); W2, F2, *r = s.P["pshirt"]; far = cKDTree(q).query(W2)[0] > .0015
        ax = (s.J2["LeftHand"] - s.J2["LeftLowerArm"]); u = (W2 - s.J2["LeftLowerArm"]) @ ax / (ax @ ax); k = smoothstep((1.02 - u) / .06) * (W2[:, 0] > .24)
        cen = s.J2["LeftLowerArm"] + ax * u[:, None]; r_ = W2 - cen; W2 = cen + r_ * (1 - .12 * k)[:, None]; s.P["pshirt"] = (W2, [t for t in F2 if far[list(t)].any()], *r)

    def weave(s, name="jacket"):
        W = s.P[name][0]; n1, n2 = noise(W, .16, 51), noise(W, .02, 52); rgb = np.tile(hexc(TWEED), (len(W), 1)) * (1 + .10 * n1 + .12 * n2)[:, None]; s.P.paint(name, np.clip(rgb, 0, 1))

    def drag(s, V):
        """Twelve years of the same bag on the same side: the hem is pulled down there, and folds run from the bag towards the shoulder that carries it."""
        V = V.copy(); p0 = np.array([-.17, -.04, 1.005])
        for S in ("Right", "Left"):
            for q in ("Front", "Back"):
                X, N = s.panel(S + q); i = s.g.panels[S + q]["id"]; d = X - p0; f_ = -1 if q == "Front" else 1; al = np.arctan2(d[..., 0], np.maximum(d[..., 2], .001) + .06); rho = np.hypot(d[..., 0], d[..., 2]); w = smoothstep((rho - .03) / .07) * np.exp(-(rho / .22) ** 2) * smoothstep((d[..., 2] + .02) / .06) * smoothstep((al + .2) / .3) * smoothstep((1.35 - al) / .3); h = .0050 * np.sin(al * (8.5 if f_ < 0 else 7.2) + 1.1 + .8 * np.sin(rho * 14)) * w
                hang = -.014 * np.exp(-((X[..., 0] + .19) / .13) ** 2) * smoothstep((1.12 - X[..., 2]) / .20); V[i] += N * h[..., None]; V[i, 2] += hang
        return V

    def jlapels(s):
        """Two layers of cloth with air between them, not a line in one."""
        va = s.g.va
        for S, wmax, peak in (("Left", .086, 1.7), ("Right", .080, 1.5)):
            X, N = s.panel(S + "Front"); r0, r1 = s.GORGE + .2, va + s.LAPEL; ns = 16; ts = np.linspace(0, 1, 47); G = np.zeros((47, ns + 1, 3))
            for i, t in enumerate(ts):
                w = wmax * np.interp(t, [0, .05, .16, .5, .8, 1], [.86, 1.0, .97, .74, .36, .03]); up = -peak * np.interp(t, [0, .12, .3], [1.0, .5, 0])
                for j, u in enumerate(np.linspace(0, 1, ns + 1)): G[i, j] = s.on(X, N, r0 + t * (r1 - r0) + up * u ** 1.4, u * w, .0046 + .0085 * np.sin(np.pi * min(u * 3.0 + .12, 1)) * np.exp(-u * 3.0) + (.0040 + (.0030 if S == "Right" else .0012) * np.sin(t * 9 + 1) ** 2) * u ** 1.5 * np.interp(t, [0, .7, 1], [1, 1, .2]))
            s.P.put("jlapel" + S, G.reshape(-1, 3), T.grid_faces(47, ns + 1), TWEED, .0040, 0, .95); s.weave("jlapel" + S)

    def jcollar(s):
        keep = s.P.pop("scollar"), s.gs, s.Vs, s.Ds; s.g.nt = s.GORGE; s.gs, s.Vs, s.Ds = s.g, s.V, s.D; s.collar_on(stand=.027, leaf=.050, point=.010); q = s.P.pop("scollar"); s.P["scollar"], s.gs, s.Vs, s.Ds = keep; s.P.put("jcollar", q[0], q[1], TWEED, .0036, 1, .95); s.weave("jcollar")

    def details(s):
        """Horn buttons, one replaced; patch pockets pulled out of shape by books; leather on the elbow; a pen."""
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; row = lambda zz: float(np.interp(-zz, -z, np.arange(len(z)))); L = []; cf = s.COATKW["overlap"][0]
        for k, zz in enumerate(s.BTN): p, q = s.on(X, N, row(zz), cf, .0035), s.on(X, N, row(zz), cf, .02); n = (q - p) / np.linalg.norm(q - p); (s.P.put("jbutton1", *button(p, n, .0100), BRASS, 0, 0, .4, 1.0) if k == 1 else L.append(button(p, n, .0105)))
        v, F = join(L); s.P.put("jbuttons", v, F, HORN, 0, 0, .35)
        for S, q, z0, z1, arc, ha, pf, gp in (("Left", 1, .985, .832, .158, .074, .0150, .013), ("Right", -1, .968, .820, .176, .070, .0050, .006)):  # left: a book in it; right: worn flat by the bag, its flap pushed inside
            A, B = s.panel(S + "Front"); zz = s.g.panels[S + "Front"]["X"][:, 0, 2]; r = lambda h: float(np.interp(-h, -zz, np.arange(len(zz)))); book_ = (lambda u, v: .0060 * smoothstep((.80 - abs(u)) / .10) * smoothstep((.86 - v) / .10) * smoothstep((v + .75) / .3)) if q > 0 else (lambda u, v: 0)
            s.patch("jpocket" + S, A, B, (r(z0) + r(z1)) / 2, arc, (r(z1) - r(z0)) / 2, ha, .0042, .0034, TWEED, .20, .95, nu=26, nv=26, puff=pf, lift=lambda u, v: gp * smoothstep((-.45 - v) / .55) * (1 - u ** 2) ** .7 + book_(u, v), top=lambda u: (.9 if q > 0 else .5) * (1 - u ** 2)); s.weave("jpocket" + S)
            if q > 0: s.patch("jflap" + S, A, B, r(z0 + .008), arc, 2.3, ha + .004, .0175, .0034, TWEED, .14, .95, nu=26, nv=10, lift=lambda u, v: -.0125 * (1 - smoothstep((v + 1) / .55)) + .0030 * np.sin(u * 3 + .4) * (v + 1) / 2 + .004 * (1 - u ** 2) * smoothstep(v)); s.weave("jflap" + S)
        s.patch("jbreast", X, N, row(1.335), .128, 2.4, .042, .0036, .0030, TWEED, .10, .95, nv=8, nu=20, lift=lambda u, v: .0030 * smoothstep(-v) * (1 - u ** 2)); s.weave("jbreast"); p, q = s.on(X, N, row(1.384), .142, .0080), s.on(X, N, row(1.327), .144, .0060); s.P.put("pen", *tube(np.array([p + (p - q) * .22, p, q]), np.array([.0034, .0040, .0036]), 8), "#151213", 0, 0, .25); s.P.put("penclip", *tube(np.array([p + (p - q) * .14 + s.on(X, N, row(1.384), .142, .0138) - p, p * .5 + q * .5 + (s.on(X, N, row(1.352), .142, .0143) - s.on(X, N, row(1.352), .142, .0083))]), .0009, 6), BRASS, 0, 0, .3, 1.0)
        A, B = s.panel("LeftSleeve"); e = s.J2["LeftLowerArm"] + [.010, .060, -.004]; d = np.linalg.norm(A - e, axis=2); r_, c_ = np.unravel_index(d.argmin(), d.shape); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(A[r_], axis=0), axis=1))); wrap_ = l[c_]; hr = .068 / np.linalg.norm(A[min(r_ + 3, len(A) - 1), c_] - A[r_ - 3, c_]) * 6
        if .05 < wrap_ < l[-1] - .05: s.patch("jelbow", A, B, r_ + .5, wrap_, hr, .044, .0030, .0022, PATCH, .95, .6, nu=24, nv=24)
        s.lining()

    def lining(s):
        """The right sleeve was unpicked, not cut: striped sleeve lining hangs out of it, the seam stands open, threads are left."""
        X, N = s.panel("RightSleeve"); nr, nc = X.shape[:2]; cen = X.mean(1); rn = np.random.default_rng(8); a = np.linspace(0, 2 * np.pi, nc); ax = cen[-1] - cen[-4]; ax /= np.linalg.norm(ax); rows = []
        out = np.stack([X[r] - cen[r] for r in range(nr)]); out /= np.linalg.norm(out, axis=2)[..., None]; hang = .015 + .008 * np.sin(a * 2 + .5) + .005 * np.sin(a * 5 + 2) + .003 * np.sin(a * 11)
        for k in range(nr - 6, nr): rows.append(X[k] - out[k] * .0030)
        for t in (.25, .5, .75, 1.0): rows.append(X[-1] - out[-1] * (.0034 + .0010 * np.sin(a * 7 + t * 3))[:, None] + ax * (hang * t)[:, None] + out[-1] * (.0040 * t ** 2 * np.sin(a * 3 + 1))[:, None])
        G = np.array(rows); V = G.reshape(-1, 3); s.P.put("jlining", V, T.grid_faces(len(G), nc), "#b9ae94", .0008, 0, .5); l = np.tile(np.append(0, np.cumsum(np.linalg.norm(np.diff(X[-1], axis=0), axis=1))), len(G)); st = np.abs(((l / .0115) % 1) - .5) < .13; s.P.paint("jlining", np.where(st[:, None], hexc("#4a4650"), hexc("#b9ae94"))); L = []
        for k in range(6): j = int(rn.integers(2, nc - 2)); p = X[-1, j]; ln = rn.uniform(.010, .030); q = np.linspace(0, 1, 7)[:, None]; L.append(tube(p - ax * .002 + ax * ln * q ** 1.1 * .35 + np.array([0, 0, -1.0]) * ln * .8 * q ** 1.3 + out[-1, j] * (.003 + .006 * np.sin(q * 3 + k)) * q, .00032, 4))
        v, F = join(L); s.P.put("jthreads", v, F, TWEED, 0, 0, .9)

    def tie(s):
        """Knitted tie, pulled loose years ago: both sides of the loop show in the open collar."""
        S = s.surface("pshirt"); S2 = s.surface("pshirt", "scollar"); z0 = 1.463; top = S.drop(np.array([[.007, -.20, z0]]), .0105)[0]; Q = np.array([S.drop(np.array([[.007 + .012 * t + .004 * np.sin(5 * t), -.20, z0 - .012 - .238 * t]]), .0060)[0] for t in np.linspace(0, 1, 30)]); Q, N = s.lie(Q, S, .0058, 6); s.ribbon("tie", Q, N, np.interp(np.arange(30), [0, 4, 29], [.026, .036, .058]), .0030, TIE, .95)
        n = N[0]; up = np.array([0, 0, 1.0]); t = np.cross(up, n); t /= np.linalg.norm(t); P = []; r_ = np.array(s.P["scollar"][0], float).reshape(-1, 73, 3)
        for j, sg in ((26, -1), (46, 1)):  # the band comes out from under the leaves of the collar
            e = r_[1, j]; e2 = r_[1, j + 12 * int(np.sign(j - 36))]; q = spline(np.array([e2, e, e * .45 + top * .55 + [0, -.002, .004], top + t * sg * np.sign(t[0]) * .006 + up * .008]), 26); q = S.push(q, .0032, 3); _e, m, _c = S.dist(q, 24); s.ribbon("tieloop%d" % sg, q, m, np.interp(np.linspace(0, 1, 26), [0, .8, 1], [.022, .021, .015]), .0024, TIE, .95); d, i = cKDTree(q).query(r_[4:].reshape(-1, 3)); p = r_[4:].reshape(-1, 3) - q[i]; hh = (p * m[i]).sum(1); lat = np.linalg.norm(p - m[i] * hh[:, None], axis=1); r_[4:] += (m[i] * (np.maximum(.0072 - hh, 0) * smoothstep((.034 - lat) / .020) * (hh > -.012))[:, None]).reshape(r_[4:].shape)
        V_, F_, *k_ = s.P["scollar"]; s.P["scollar"] = (np.asarray(r_.reshape(-1, 3), np.float32), F_, *k_)
        for zz, w, h in ((.017, .0120, .0058), (.013, .0160, .0084), (.002, .0158, .0094), (-.010, .0128, .0088), (-.017, .0105, .0062)): a = np.linspace(0, 2 * np.pi, 17)[:-1]; P.append(top + up * zz + t * (np.cos(a) * w)[:, None] + n * (np.sin(a) * h + .001)[:, None])
        P = np.array(P); i = np.arange(80).reshape(5, 16); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist() + [list(range(16)), list(range(64, 80))[::-1]]; s.P.put("tieknot", P.reshape(-1, 3), [q[::-1] for q in F], TIE, 0, 1, .95)

    def oxfords(s):
        """Low town shoes, resoled twice: cut below the ankle bone, laced shut over the instep, a flat heel."""
        for S in ("Left", "Right"):
            B = boots.Boot(s.b, s.J, s.Tp, S, top=.205, low=.013); vt = boots.topline(B, *s.TOPL); us = np.unique(np.round(np.concatenate([np.linspace(-1, 1, 53), [-.110, -.100, -.014, -.008, -.003, .003, .008, .014, .100, .110]]), 4)); u, v = np.meshgrid(us, np.linspace(0, 1, 151)); vv = vt(u, v); a = np.abs(u); q_ = np.linspace(0, .45, 200); d_ = (B.p(np.full(200, .0), q_) - B.an) @ B.f; at = lambda d: np.interp(-np.asarray(d, float), -np.minimum.accumulate(d_), q_); vf = float(at(.088)); vc = float(at(B.tip - .062))
            seam = lambda a: at(np.interp(a, [0, .08, .16, .30, .50, .75, 1], [.090, .090, .097, .102, .085, .060, .050])); h = .0019 * smoothstep((vv - seam(a)) / .0045 + .5) + .0013 * smoothstep((vc + .012 * a ** 2 - vv) / .004 + .5) - .0024 * np.exp(-(u / .0060) ** 2) * smoothstep((vv - vf - .006) / .008); G = B.p(u, vv, h)
            for k, q in ((1, .55), (0, 0.0)): c = G[k + 1].mean(0); G[k] = c + (G[k + 1] - c) * q + B.f * (.0018 if k else .0026)
            X, F = closed(boots.toe(G)); s.P.put(S + "Oxford", X, F, "#3a2416", .0024, 1, .45); L, Le = [], []; rows = vf + (vt(np.zeros(1))[0] - vf) * np.linspace(.08, .90, 5); ue = .092
            for i, (V, F, n) in enumerate(boots.sole(B)): s.P.put(f"{S}OxSole{i}", V, F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)
            for k, v in enumerate(rows):
                q = np.linspace(-ue, ue, 9); L.append(tube(B.p(q, np.full(9, v), .0050 + .0006 * np.cos(q / ue * 1.5)), .0016, 5))
                for sg in (-1, 1): p = B.p(np.array([sg * ue]), np.array([v]), .0038)[0]; r = B.p(np.array([sg * ue]), np.array([v + .008]), .0038)[0] - p; r /= np.linalg.norm(r); x = B.p(np.array([sg * (ue + .03)]), np.array([v]), .0038)[0] - p; x -= r * (x @ r); x /= np.linalg.norm(x); e = np.linspace(0, 2 * np.pi, 9)[:-1]; Le.append(tube(p + np.cos(e)[:, None] * r * .0026 + np.sin(e)[:, None] * x * .0026, .0008, 4, True))
            for sg, a_ in ((1, .0), (-1, .3)):  # a bow, tied by one hand
                e = np.linspace(0, 1, 12); L.append(tube(B.p(sg * (.02 + .17 * np.sin(np.pi * e)), rows[-1] + .01 * e * (1 - .6 * a_) - .040 * np.sin(np.pi * e) * .5, .0072 + .006 * np.sin(np.pi * e)), .0015, 5))
                e = np.linspace(0, 1, 9); L.append(tube(B.p(sg * (.01 + .15 * e), rows[-1] - (.050 + .012 * sg) * e, .0066 + .002 * np.sin(np.pi * e)), .0014, 5))
            v, F = join(L); s.P.put(S + "OxLaces", v, F, "#1c1815" if S == "Right" else "#8d7c5c", 0, 0, .7); v, F = join(Le); s.P.put(S + "OxEyelets", v, F, "#4b3520", 0, 0, .5)

    def satchel(s):
        """Canvas and leather, twelve years of lecture notes: over the left shoulder, against the right hip, out of the way of the hand that matters."""
        CL = ("jacket", "jlapelLeft", "jlapelRight", "jcollar", "jpocketRight"); S = s.surface(*CL); hip = S.drop(np.array([[-.30, .075, .945]]), .0)[0]; up = np.array([0, 0, 1.0]); n = hip - s.J2["Hips"]; n[2] = 0; n /= np.linalg.norm(n); t = np.cross(up, n); t *= np.sign(t[1] * -1); R = np.stack([t, up, n], 1); W_, H_, D_ = .285, .205, .070; c = hip + n * (D_ / 2 + .004) - up * .010; R = rig.rot(n, -5) @ rig.rot(t, 4) @ R
        w = lambda q: c + np.asarray(q, float) @ R.T
        def pad(W2, H2, z0, z1, bulge, m=20, sag=0.0):  # a soft box: rounded outline, front and back bellied
            a = np.linspace(0, 2 * np.pi, 65)[:-1]; se = lambda v, e: np.sign(v) * np.abs(v) ** e; o = np.stack([W2 / 2 * se(np.cos(a), .32), H2 / 2 * se(np.sin(a), .32)], 1); o[:, 1] -= sag * np.cos(np.clip(o[:, 0] / W2 * np.pi, -1.5, 1.5)) * (o[:, 1] < 0); L = []
            for q, e in ((.0, .0), (.55, .0), (.86, .0), (.96, .0), (1.0, .10), (1.0, .5), (1.0, .9), (.96, 1.0), (.86, 1.0), (.55, 1.0), (.0, 1.0)): z = z0 + (z1 - z0) * e; b = bulge * (1 - q ** 2) * (1 if e == 1.0 else -.4 if e == 0.0 else 0); L.append(np.concatenate([o * max(q, .02), np.full((64, 1), z + b)], 1))
            X = np.array(L); i = np.arange(len(L) * 64).reshape(-1, 64); return X.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
        v, F = pad(W_, H_, -D_ / 2, D_ / 2 - .006, .010, sag=.012); o = v - v.mean(0); nn = T.Body(v, F).N; F = F if (nn * o).sum() > 0 else F[:, ::-1]; s.P.put("satchel", w(v), F, "#5d5138", 0, 1, .9)
        u, q = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 22)); half = W_ / 2 + .006 - .012 * np.clip(q - .8, 0, 1) * 5 * np.abs(u) ** 6; y = np.interp(q, [0, .18, .30, 1], [H_ / 2 - .020, H_ / 2 + .004, H_ / 2 - .004, -H_ / 2 + .045]) - .016 * (1 - np.abs(u) ** 2.2) * smoothstep((q - .75) / .25); z = np.interp(q, [0, .10, .18, .24, .32, 1], [-D_ / 2 - .003, -D_ / 2 + .010, 0, D_ / 2 - .010, D_ / 2 + .001, D_ / 2 + .004]) + .010 * np.cos(u * 1.5) * smoothstep((q - .3) / .3) * (1 - .4 * q) + .0018 * np.sin(u * 7 + q * 5); G = np.stack([u * half, y, z], -1); F = T.grid_faces(22, 25); nn = T.Body(G.reshape(-1, 3), F).N; F = F if nn[:, 2].sum() > 0 else F[:, ::-1]; s.P.put("satflap", w(G.reshape(-1, 3)), F, PATCH, .0030, 1, .5)
        for k in (-1, 1):  # two straps with buckles, one torn off and mended with cord
            x = k * .080; C_ = np.array([[x, H_ / 2 - .03 - .012 * i, D_ / 2 + .0150 + .0015 * np.sin(i)] for i in range(10)] + [[x, -H_ / 2 + .042 - .010 * i, D_ / 2 + .0095 - .0016 * i] for i in range(4)]); C_ = resample(C_, 24); s.ribbon("satstrap%d" % k, w(C_), n, .020, .0026, LEATHER); a = np.linspace(0, 2 * np.pi, 33)[:-1]; sq = lambda v: np.sign(v) * np.abs(v) ** .35; b = w(np.stack([x + .0145 * sq(np.cos(a)), -H_ / 2 + .058 + .0115 * sq(np.sin(a)), np.full(32, D_ / 2 + .0165)], 1)); s.P.put("satbuckle%d" % k, *tube(b, .0017, 6, True), BRASS, 0, 0, .35, 1.0)
        # the strap: one taut line from ring to ring over the left shoulder, outside the collar, over everything that lies under it
        hw, th, wire, rl = .017, .0034, .0019, .0125; bar = {k: w([k * (W_ / 2 + .0075), H_ / 2 + .010, .004]) for k in (-1, 1)}; fk = 1 if bar[1][1] < bar[-1][1] else -1; la = s.J2["LeftUpperArm"]; jc = np.asarray(s.P["jcollar"][0]); e_ = jc[(np.abs(jc[:, 1] - la[1]) < .05) & (jc[:, 0] > 0)][:, 0].max(); x0 = max(e_ + hw + .006, la[0] - .055); sh = S.drop(np.array([[x0, la[1] + .004, la[2] + .14]]), .003)[0]; dn = R[:, 2]
        side = lambda c: np.concatenate([np.maximum(c[:, :1], (x0 - 1.15 * np.maximum(sh[2] - .012 - c[:, 2:], 0))), c[:, 1:]], 1); d = {k: up.copy() for k in bar}
        for _ in range(2): fr, bk = (bar[k] + d[k] * 2 * rl for k in (fk, -fk)); Q = spline([fr, (-.150, -.125, 1.085), (-.060, -.180, 1.240), (.050, -.150, 1.400), sh + [.0, -.060, -.012], sh, sh + [.0, .060, -.020], (.060, .130, 1.400), (-.060, .150, 1.230), (-.150, .135, 1.080), bk], 150); c_, N, B = s.strip(Q, S, hw, .0030, side, (dn, dn)); d = {fk: (c_[6] - fr) / np.linalg.norm(c_[6] - fr), -fk: (c_[-7] - bk) / np.linalg.norm(c_[-7] - bk)}
        c_ = s.press([k for k in CL if k != "jpocketRight"], S, c_, N, B, hw, .0030); bars, riv = s.ringstrap("satband", c_, N, B, 2 * hw, th, wire); L, Lr = [], []; a = np.linspace(0, 2 * np.pi, 41)[:-1]; sq = lambda v: np.sign(v) * np.abs(v) ** .42
        for k, b1, B1 in ((fk, bars[0], B[0]), (-fk, bars[1], B[-1])):
            v_ = bar[k] - b1; l = np.linalg.norm(v_); v_ /= l; B1 = B1 - v_ * (B1 @ v_); B1 /= np.linalg.norm(B1); L.append(tube(b1 + v_ * l / 2 + B1 * (sq(np.cos(a)) * (hw + .0042))[:, None] + v_ * (sq(np.sin(a)) * (l / 2))[:, None], wire, 6, True)); out = R[:, 0] * k; y = np.linspace(H_ / 2 - .062, H_ / 2 - .002, 8); Rt = wire + .0030  # a tab of the same leather holds the ring on the narrow side of the bag
            pt = np.concatenate([w(np.stack([k * (W_ / 2 + np.linspace(.0030, .0072, 8)), y, np.full(8, .004)], 1)), [bar[k] - out * Rt * np.cos(q) + up * Rt * np.sin(q) for q in np.linspace(0, np.pi, 9)], [w([k * (W_ / 2 + .0088 - .0010 * min(j, 3)), H_ / 2 - .004 - .010 * j, .004]) for j in range(4)]]); nt = np.concatenate([np.repeat(out[None], 8, 0), [out * np.cos(q) - up * np.sin(q) for q in np.linspace(0, np.pi, 9)], np.repeat(-out[None], 4, 0)]); s.ribbon("sattab%d" % k, pt, nt, .032, .0030, LEATHER, up=dn); p = w([k * (W_ / 2 + .0092), H_ / 2 - .024, .004]); Lr.append(button(p, out, .0042))
        for p, m in riv: Lr.append(button(p - m * .0008, m, .0040))
        v, F = join(L); s.P.put("satrings", v, F, BRASS, 0, 0, .35, 1.0); v, F = join(Lr); s.P.put("satrivets", v, F, BRASS, 0, 0, .4, 1.0)

    def bare(s):
        super().bare(); [s.P.pop(k) for k in [q for q in s.P if q[-4:] == "Boot" or q[-5:-1] == "Sole" or q == "garter"]]; s.jacket(); s.jlapels(); s.jcollar(); s.details(); s.tie(); s.oxfords(); s.socks(); s.satchel()


if __name__ == "__main__":
    q = "f" if "fine" in sys.argv else ""; f.FINE.update(f.FINEST if q else {})
    for a in sys.argv[1:]:
        if a == "fine": continue
        t = time.time(); body("scholar"); h = {"under": Under, "tweed": Tweed}[a](); h.bare(); h.P.save(os.path.join(f.FIG, "hero_" + a + q + ".npz")); print(a, "%.1fs" % (time.time() - t), sorted(h.P))
