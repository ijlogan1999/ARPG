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
    OPEN = 3; TR = (1.0, .064)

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
            k = (b.bone((S + "Foot", S + "Toes", S + "LowerLeg")) > .5) & (b.V[:, 2] < .30); F = b.F[k[b.F].all(1)]; u = np.unique(F); m = np.full(len(k), -1); m[u] = np.arange(len(u)); X = Mesh(b.V[u].copy(), m[F]); toes = smoothstep((b.bone((S + "Toes",))[u] - .3) / .5); z = X.V[:, 2].copy()
            for _ in range(3):  # wool bridges the toes
                X.smooth(.15 + .85 * toes, 14); N = X.normals(); X.V += N * (.0011 + .0016 * toes)[:, None]
            q = np.maximum(X.V[:, 2], np.where(z < .012, z, 0)); X.V[:, 2] = np.where(X.V[:, 2] < .0015, .0015, X.V[:, 2]); h = X.V[:, 2]; X.V += X.normals() * (.0012 * np.sin(h * 420) * smoothstep((h - .12) / .05))[:, None]; s.P.put(S + "Sock", X.V, m[F], "#6a675f", .0012, 1, .95)

    def iron(s, name, seeds, V, D):
        s.D = D; V = s.relax(V, seeds); W, F = f.weld(D, V); q = s.P[name]; s.P[name] = (W, F, *q[2:]); return V

    def trousers(s):
        super().trousers(); d = np.load(os.path.join(f.FIG, "p_trousers_" + s.tag + "_out.npz"))["V"]; D = dict(s.gt.pack()); D["F"] = f.outward(D, d, s.gt, s.J2); s.iron("ptrousers", (((0, .085, .955), .060, 60), ((0, .050, .915), .045, 60), ((0, -.030, .925), .040, 25)), d, D)

    def waist(s):
        """The waistband lies on the shirt, no belt: braces hold the trousers up."""
        P = np.concatenate([np.asarray(s.P[k][0]) for k in ("pshirt", "ptrousers")]); q = P[(np.abs(P[:, 2] - 1.205) < .018) & (np.hypot(P[:, 0], P[:, 1]) < .22)]; c = np.append((q[:, :2].min(0) + q[:, :2].max(0)) / 2, 1.205); R = T.hull_radius(q[:, :2], c[:2]) + .0022; m = len(R); o = np.stack([np.sin(T.TH), -np.cos(T.TH), 0 * T.TH], 1); L = c + o * R[:, None]; up = np.array([0, 0, 1.0]); L[:, 2] += .010 * np.maximum(o[:, 1], 0); X = np.array([L + up * .018 - o * .004, L + up * .019 + o * .0008, L + up * .017 + o * .0024, L - up * .016 + o * .0026, L - up * .019 + o * .0012, L - up * .019 - o * .003]); i = np.arange(6 * m).reshape(6, m); s.P.put("waistband", X.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4), CLOTHC, 0, 0, .9); s.bandL, s.bando = L, o

    def braces(s):
        """Button braces over the shirt, crossed behind."""
        S = s.surface("pshirt", "waistband"); z0 = 1.200
        front = lambda x: S.drop(np.array([[x, -.20, z0]]), .0025)[0]; L = []; bk = S.drop(np.array([[.0, .25, 1.33]]), .0025)[0]
        for k, q in ((0, 1), (1, -1)):
            sh = S.drop(np.array([[q * .098, .012, 1.62]]), .0025)[0]; end = S.drop(np.array([[-q * .062, .22, z0 + .012]]), .0025)[0]; Q = resample(spline([front(q * .082), front(q * .084) * [1, 1, 0] + [0, 0, 1.36], front(q * .090) * [1, 1, 0] + [0, .010, 1.50], sh, [q * .080, .100, 1.50], [q * .030, .105, 1.38], end], 90), 90); Q, N = s.lie(Q, S, .0022 + .0016 * k); s.ribbon("brace%d" % k, Q, N, .030, .0016, "#4a4a44", .85)
            for a, m in ((0, slice(0, 9)), (1, slice(len(Q) - 9, len(Q)))):
                s.ribbon("bracetab%d%d" % (k, a), Q[m] + N[m] * .0014, N[m], .021, .0022, LEATHER); j = 1 if a == 0 else -2; b_ = np.cross(N[j], [0, 0, 1.0]); [s.P.put("bracebutton%d%d%d" % (k, a, e > 0), *button(Q[j] + N[j] * .0036 + b_ * .0048 * e, N[j], .0046), HORN, 0, 0, .35) for e in (-1, 1)]

    def bare(s):
        s.skin(); s.eyes(); s.shirt(); s.trousers(); s.waist(); Plain.boots(s); s.braces(); s.hair()


class Tweed(Under):
    """What she owned on the day she was dismissed: a jacket bought for a taller man, the right sleeve unpicked above the elbow."""
    COATKW = dict(d=.0065, pad=(.004, .003), wide=(.006, .004), hem=(lambda a: .842 + .010 * np.cos(a * DEG), lambda a: .846 + .010 * np.cos(a * DEG)), flare=two(flat(.020), flat(.020)), sleeve=(.985, .262), overlap=(.026, .018), neck_open=.10, vopen=(.036, .032), zbreak=1.215, folds=(5.5, .0020, .0050),
                  belt=False, ease_waist=.012, ease_free=.017, ease_hip=.012, ease_above=.016, sleeve_ease=.020, cuff_ease=.022, vent=.93, sweep=(9, 11), nl=44, zk=1.105, zh=.96, st=((.205, .012, 1.487), (.199, .012, 1.487)))
    BTN = (1.262, 1.150, 1.040); GORGE = 6; LAPEL = 7; PADS = (.004, .007)

    def jacket(s, frames=64):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); g = C.coat(m2, T.Trunk(m2), s.J, **s.COATKW); pt = {S: g.panels[S + "Front"]["X"] for S in ("Left", "Right")}; c = {S: int(np.abs(pt[S][g.va + 6, :, 0]).argmin()) for S in pt}
        for z in s.BTN: a, b = (int(np.abs(pt[S][:, c[S], 2] - z).argmin()) for S in ("Left", "Right")); g.sew(g.ids["LeftF"][a:a + 1, c["Left"]], g.ids["RightF"][b:b + 1, c["Right"]])
        for S in ("Left", "Right"):  # collar seam and canvas: the neckline stays where the tailor put it, the fold of the lapel nearly so
            i, b_ = g.ids[S + "F"], g.ids[S + "B"]; nk = g.ids[S + "nk"]; r1 = g.va + s.LAPEL; g.pin["neck" + S] = (np.concatenate([i[:s.GORGE + 1, 0], b_[0, :nk + 1], i[0, :4], b_[0, nk:nk + 3]]), 1.0); g.pin["fold" + S] = (i[s.GORGE + 1:r1 + 1, 0], .55); g.pin["canvas" + S] = (i[1:r1 + 1, 1:7].ravel(), .10)
        D, V = f.drape("j_coat_a", g, s.M, [(m1.V, m1.F)], legs=.15, frames=frames, quality=8, bend=.32, gsm=.45); D["F"] = f.outward(D, V, g, s.J2); s.g, s.D = g, D; V = s.relax(V, (((0, 0, 1.22), .62, 4), ((0, .10, 1.40), .22, 5), ((-.20, .02, 1.42), .12, 8)))  # an iron, not a new jacket
        B = T.Body(m1.V, m1.F); B.N *= np.sign((B.N * (B.V - [0, 0, 1.2])).sum()); e, n, _c = B.dist(V, 6); V = V + n * np.clip(.0020 - e, 0, .012)[:, None]
        s.V = V; W, F = f.weld(D, V); s.P.put("jacket", W, F, TWEED, .0032, 1, .95); s.P.inside("jacket", TWEED2); s.W, s.F = W, F; s.weave()
        # shirt sleeve ends inside the jacket sleeve; its cuff shows two fingers wide
        q = s.gs.panels["LeftSleeve"]["id"]; q = s.Vs[q[: int(len(q) * .74)]].reshape(-1, 3); W2, F2, *r = s.P["pshirt"]; far = cKDTree(q).query(W2)[0] > .0015; J_ = T.Body(W, F); o = W - s.J2["Chest"]; e, n, _c = J_.dist(W2, 8); ax = (s.J2["LeftHand"] - s.J2["LeftLowerArm"]); u = (W2 - s.J2["LeftLowerArm"]) @ ax / (ax @ ax); k = smoothstep((.97 - u) / .06) * (W2[:, 0] > .24)
        cen = s.J2["LeftLowerArm"] + ax * u[:, None]; r_ = W2 - cen; W2 = cen + r_ * (1 - .12 * k)[:, None]; s.P["pshirt"] = (W2, [t for t in F2 if far[list(t)].any()], *r)

    def weave(s, name="jacket"):
        W = s.P[name][0]; n1, n2 = noise(W, .16, 51), noise(W, .02, 52); rgb = np.tile(hexc(TWEED), (len(W), 1)) * (1 + .10 * n1 + .12 * n2)[:, None]; s.P.paint(name, np.clip(rgb, 0, 1))

    def jlapels(s):
        va = s.g.va
        for S, wmax, peak in (("Left", .078, 1.6), ("Right", .074, 1.4)):
            X, N = s.panel(S + "Front"); r0, r1 = s.GORGE + .2, va + s.LAPEL; ns = 10; ts = np.linspace(0, 1, 27); G = np.zeros((27, ns + 1, 3))
            for i, t in enumerate(ts):
                w = wmax * np.interp(t, [0, .05, .16, .5, .8, 1], [.86, 1.0, .97, .74, .36, .03]); up = -peak * np.interp(t, [0, .12, .3], [1.0, .5, 0])
                for j, u in enumerate(np.linspace(0, 1, ns + 1)): G[i, j] = s.on(X, N, r0 + t * (r1 - r0) + up * u ** 1.4, u * w, .0040 + .0075 * np.sin(np.pi * min(u * 3.0 + .12, 1)) * np.exp(-u * 3.0) + .0016 * u)
            s.P.put("jlapel" + S, G.reshape(-1, 3), T.grid_faces(27, ns + 1), TWEED, .0036, 1, .95); s.weave("jlapel" + S)

    def jcollar(s):
        keep = s.P.pop("scollar"), s.gs, s.Vs, s.Ds; s.g.nt = s.GORGE; s.gs, s.Vs, s.Ds = s.g, s.V, s.D; s.collar_on(stand=.027, leaf=.050, point=.010); q = s.P.pop("scollar"); s.P["scollar"], s.gs, s.Vs, s.Ds = keep; s.P.put("jcollar", q[0], q[1], TWEED, .0036, 1, .95); s.weave("jcollar")

    def details(s):
        """Horn buttons, one replaced; patch pockets pulled out of shape by books; leather on the elbow; a pen."""
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; row = lambda zz: float(np.interp(-zz, -z, np.arange(len(z)))); L = []
        for k, zz in enumerate(s.BTN): p, q = s.on(X, N, row(zz), .024, .0035), s.on(X, N, row(zz), .024, .02); n = (q - p) / np.linalg.norm(q - p); (s.P.put("jbutton1", *button(p, n, .0100), BRASS, 0, 0, .4, 1.0) if k == 1 else L.append(button(p, n, .0105)))
        v, F = join(L); s.P.put("jbuttons", v, F, HORN, 0, 0, .35)
        for S, q in (("Left", 1), ("Right", -1)):
            A, B = s.panel(S + "Front"); zz = s.g.panels[S + "Front"]["X"][:, 0, 2]; r = lambda h: float(np.interp(-h, -zz, np.arange(len(zz)))); s.patch("jpocket" + S, A, B, (r(1.010) + r(.868)) / 2, .152, (r(.868) - r(1.010)) / 2, .072, .0030, .0030, TWEED, .22, .95, puff=.0065 if q > 0 else .0040, top=lambda u: .5 * np.cos(u * 1.4)); s.weave("jpocket" + S); s.patch("jflap" + S, A, B, r(1.004), .152, 1.9, .075, .0088 if q > 0 else .0072, .0030, TWEED, .16, .95, nv=6, lift=lambda u, v: .0022 * (v + 1) / 2 + .0014 * np.sin(u * 3) * (v + 1)); s.weave("jflap" + S)
        s.patch("jbreast", X, N, row(1.345), .118, 2.2, .040, .0026, .0026, TWEED, .10, .95, nv=8); s.weave("jbreast"); p, q = s.on(X, N, row(1.392), .132, .0062), s.on(X, N, row(1.335), .134, .0050); s.P.put("pen", *tube(np.array([p + (p - q) * .22, p, q]), np.array([.0034, .0040, .0036]), 8), "#151213", 0, 0, .25); s.P.put("penclip", *tube(np.array([p + (p - q) * .14 + s.on(X, N, row(1.392), .132, .012) - p, p * .5 + q * .5 + (s.on(X, N, row(1.36), .132, .0125) - s.on(X, N, row(1.36), .132, .0065))]), .0009, 6), BRASS, 0, 0, .3, 1.0)
        A, B = s.panel("LeftSleeve"); e = s.J2["LeftLowerArm"] + [.010, .060, -.004]; d = np.linalg.norm(A - e, axis=2); r_, c_ = np.unravel_index(d.argmin(), d.shape); l = np.append(0, np.cumsum(np.linalg.norm(np.diff(A[r_], axis=0), axis=1))); wrap_ = l[c_]; hr = .068 / np.linalg.norm(A[min(r_ + 3, len(A) - 1), c_] - A[r_ - 3, c_]) * 6
        if .05 < wrap_ < l[-1] - .05: s.patch("jelbow", A, B, r_ + .5, wrap_, hr, .044, .0022, .0020, PATCH, .95, .6)

    def tie(s):
        """Knitted tie, pulled loose years ago."""
        S = s.surface("pshirt", "scollar"); S2 = S; z0 = 1.507; top = S2.drop(np.array([[.006, -.20, z0]]), .010)[0]; Q = np.array([S2.drop(np.array([[.006 + .010 * t + .004 * np.sin(5 * t), -.20, z0 - .012 - .262 * t]]), .0060)[0] for t in np.linspace(0, 1, 30)]); Q, N = s.lie(Q, S2, .0058, 6); s.ribbon("tie", Q, N, np.interp(np.arange(30), [0, 4, 29], [.026, .036, .058]), .0030, TIE, .95)
        n = N[0]; up = np.array([0, 0, 1.0]); t = np.cross(up, n); t /= np.linalg.norm(t); P = [];
        for zz, w, h in ((.018, .0125, .0062), (.013, .0165, .0088), (.002, .0160, .0096), (-.010, .0128, .0088), (-.017, .0105, .0062)): a = np.linspace(0, 2 * np.pi, 17)[:-1]; P.append(top + up * zz + t * (np.cos(a) * w)[:, None] + n * (np.sin(a) * h + .001)[:, None])
        P = np.array(P); i = np.arange(80).reshape(5, 16); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist() + [list(range(16)), list(range(64, 80))[::-1]]; s.P.put("tieknot", P.reshape(-1, 3), [q[::-1] for q in F], TIE, 0, 1, .95)

    def oxfords(s):
        Plain.boots(s)
        for S in ("Left", "Right"):
            X, F, *r = s.P.pop(S + "Boot"); s.P.put(S + "Oxford", X, F, "#3a2416", .0022, 1, .45)
            for i in range(2): X, F, *r = s.P.pop(f"{S}Sole{i}"); s.P[f"{S}OxSole{i}"] = (X, F, *r)
            B = boots.Boot(s.b, s.J, s.Tp, S, top=s.SHOE); L = []; rows = np.linspace(.615, .86, 5)
            for k, v in enumerate(rows):
                q = np.linspace(-.075, .075, 9); L.append(tube(B.p(q, np.full(9, v) + .003 * np.sin(q * 30), .0036), .0016, 5))
                if k < 4: L.append(tube(B.p(q * (1 if k % 2 else -1), np.linspace(v, rows[k + 1], 9), .0028), .0014, 5))
            for sg, a in ((1, .0), (-1, .3)):  # a bow, tied by one hand
                e = np.linspace(0, 1, 12); L.append(tube(B.p(sg * (.02 + .16 * np.sin(np.pi * e)), .86 + .05 * e * (1 - .6 * a) - .10 * np.sin(np.pi * e) * .5, .0046 + .006 * np.sin(np.pi * e)), .0015, 5))
            v, F = join(L); s.P.put(S + "OxLaces", v, F, "#1c1815" if S == "Right" else "#8d7c5c", 0, 0, .7)
            for k in (-1, 1): s.P.put(f"{S}OxFacing{k}", *tube(B.p(np.full(20, k * .100), np.linspace(.575, .97, 20), .0012), .0016, 5), "#22150d", 0, 0, .5)
            q = np.linspace(-.62, .62, 40); s.P.put(S + "OxCap", *tube(B.p(q, .255 + .05 * np.abs(q) ** 2, .0008), .0011, 5), "#22150d", 0, 0, .5)

    def satchel(s):
        """Canvas and leather, twelve years of lecture notes: over the left shoulder, against the right hip, out of the way of the hand that matters."""
        S = s.surface("jacket", "jlapelLeft", "jlapelRight", "jcollar"); hip = S.drop(np.array([[-.30, .075, .955]]), .0)[0]; up = np.array([0, 0, 1.0]); n = hip - s.J2["Hips"]; n[2] = 0; n /= np.linalg.norm(n); t = np.cross(up, n); t *= np.sign(t[1] * -1); R = np.stack([t, up, n], 1); W_, H_, D_ = .285, .205, .070; c = hip + n * (D_ / 2 + .004) - up * .010; R = rig.rot(n, -5) @ rig.rot(t, 4) @ R
        w = lambda q: c + np.asarray(q, float) @ R.T; bx = lambda W2, H2, D2, r, k=5: None
        def pad(W2, H2, z0, z1, bulge, m=20, sag=0.0):  # a soft box: rounded outline, front and back bellied
            a = np.linspace(0, 2 * np.pi, 65)[:-1]; se = lambda v, e: np.sign(v) * np.abs(v) ** e; o = np.stack([W2 / 2 * se(np.cos(a), .32), H2 / 2 * se(np.sin(a), .32)], 1); o[:, 1] -= sag * np.cos(np.clip(o[:, 0] / W2 * np.pi, -1.5, 1.5)) * (o[:, 1] < 0); L = []
            for q, e in ((.0, .0), (.55, .0), (.86, .0), (.96, .0), (1.0, .10), (1.0, .5), (1.0, .9), (.96, 1.0), (.86, 1.0), (.55, 1.0), (.0, 1.0)): z = z0 + (z1 - z0) * e; b = bulge * (1 - q ** 2) * (1 if e == 1.0 else -.4 if e == 0.0 else 0); L.append(np.concatenate([o * max(q, .02), np.full((64, 1), z + b)], 1))
            X = np.array(L); i = np.arange(len(L) * 64).reshape(-1, 64); return X.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
        v, F = pad(W_, H_, -D_ / 2, D_ / 2 - .006, .010, sag=.012); o = v - v.mean(0); nn = T.Body(v, F).N; F = F if (nn * o).sum() > 0 else F[:, ::-1]; s.P.put("satchel", w(v), F, "#5d5138", 0, 1, .9)
        u, q = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 22)); half = W_ / 2 + .006 - .012 * np.clip(q - .8, 0, 1) * 5 * np.abs(u) ** 6; y = np.interp(q, [0, .18, .30, 1], [H_ / 2 - .020, H_ / 2 + .004, H_ / 2 - .004, -H_ / 2 + .045]) - .016 * (1 - np.abs(u) ** 2.2) * smoothstep((q - .75) / .25); z = np.interp(q, [0, .10, .18, .24, .32, 1], [-D_ / 2 - .003, -D_ / 2 + .010, 0, D_ / 2 - .010, D_ / 2 + .001, D_ / 2 + .004]) + .010 * np.cos(u * 1.5) * smoothstep((q - .3) / .3) * (1 - .4 * q) + .0018 * np.sin(u * 7 + q * 5); G = np.stack([u * half, y, z], -1); F = T.grid_faces(22, 25); nn = T.Body(G.reshape(-1, 3), F).N; F = F if nn[:, 2].sum() > 0 else F[:, ::-1]; s.P.put("satflap", w(G.reshape(-1, 3)), F, PATCH, .0030, 1, .5)
        for k in (-1, 1):  # two straps with buckles, one torn off and mended with cord
            x = k * .080; C_ = np.array([[x, H_ / 2 - .03 - .012 * i, D_ / 2 + .0150 + .0015 * np.sin(i)] for i in range(10)] + [[x, -H_ / 2 + .042 - .010 * i, D_ / 2 + .0095 - .0016 * i] for i in range(4)]); C_ = resample(C_, 24); s.ribbon("satstrap%d" % k, w(C_), n, .020, .0026, LEATHER); a = np.linspace(0, 2 * np.pi, 33)[:-1]; sq = lambda v: np.sign(v) * np.abs(v) ** .35; b = w(np.stack([x + .0145 * sq(np.cos(a)), -H_ / 2 + .058 + .0115 * sq(np.sin(a)), np.full(32, D_ / 2 + .0165)], 1)); s.P.put("satbuckle%d" % k, *tube(b, .0017, 6, True), BRASS, 0, 0, .35, 1.0)
        # the strap: from ring to ring over the left shoulder
        A0, B0 = w([W_ / 2 + .004, H_ / 2 - .006, 0]), w([-W_ / 2 - .004, H_ / 2 - .006, 0]); fr, bk = (A0, B0) if A0[1] < B0[1] else (B0, A0); la = s.J2["LeftUpperArm"]; sh = S.drop(np.array([[la[0] - .062, la[1] + .004, la[2] + .14]]), .003)[0]; Q = resample(spline([fr, (-.150, -.105, 1.085), (-.060, -.170, 1.240), (.040, -.150, 1.400), sh + [-.004, -.060, -.012], sh, sh + [-.004, .060, -.020], (.050, .130, 1.400), (-.060, .140, 1.230), (-.150, .125, 1.080), bk], 150), 150); Q, N = s.lie(Q, S, .0030, 14, .5); s.ribbon("satband", Q, N, .034, .0034, LEATHER); a = np.linspace(0, 2 * np.pi, 25)[:-1]; L = []
        for p in (fr, bk): L.append(tube(p + np.outer(np.cos(a), R[:, 0] * .3 + up * .95) * .0125 + np.outer(np.sin(a), n) * .0125, .0018, 6, True))
        v, F = join(L); s.P.put("satrings", v, F, BRASS, 0, 0, .35, 1.0)

    def bare(s):
        super().bare(); s.jacket(); s.jlapels(); s.jcollar(); s.details(); s.tie(); s.oxfords(); s.satchel()


if __name__ == "__main__":
    for a in sys.argv[1:]:
        t = time.time(); body("scholar"); h = {"under": Under, "tweed": Tweed}[a](); h.bare(); h.P.save(os.path.join(f.FIG, "hero_" + a + ".npz")); print(a, "%.1fs" % (time.time() - t), sorted(h.P))
