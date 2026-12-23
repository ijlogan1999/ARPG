"""The Occult Scholar, built part by part. Everything is drafted on her rest pose and carried or simulated into the wanted pose.

python hero.py <pose> [out name]      -> hero/work/fig/<name>.npz
"""
import sys, os, time
import numpy as np
from scipy.spatial import cKDTree
import rig, figure as f, tailor as T, coat as C, boots, hair as H
from figure import Parts, tube, chain, box, place, join, follow
from sculpt import smoothstep, spline, fall
from tailor import interp, lin, resample
from designs import two, flat, blades, board_shape, strap, band, belt_loop, bones, folio, INK, WOOL, SKIN, CALF, BONE, BRASS, SLATE, TOB
DEG = np.pi / 180
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
OLIVE, VELLUM, GLOVE, LEATHER, LINEN, IRON, THREAD = "#3a3a2b", "#c6b792", "#5c5b57", "#33211a", "#b5a888", "#4b443a", "#a89a78"


def noise(P, scale, seed=0, octaves=3):
    """Cheap smooth 3D value noise in -1..1."""
    r = np.random.default_rng(seed); out = np.zeros(len(P)); amp = 1.0; tot = 0
    for o in range(octaves):
        k = r.normal(0, 1, (10, 3)); k /= np.linalg.norm(k, axis=1)[:, None]; w = 2 * np.pi / (scale / 2 ** o) * r.uniform(.6, 1.4, 10); ph = r.uniform(0, 6.28, 10)
        out += amp * np.sin((P @ k.T) * w + ph).sum(1) / 3.2; tot += amp; amp *= .55
    return np.clip(out / tot, -1, 1)


class Hero:
    def __init__(s, pose="lucid"):
        s.b, s.J, s.Tp = f.rest(); s.pose = pose; s.body, s.J2, s.T2, s.M = f.posed(pose); s.P = Parts(); s.tr = T.Trunk(s.b)
        r = f.rest("L1"); s.b1 = f.posed(pose, "L1")[0]; s.M1 = s.M; s.r1 = r
        s.drafts = []; s.o = s.J["LeftUpperArm"][2] - 1.438  # heights in coat.py were drafted barefoot

    # ---------------------------------------------------------------- helpers
    def put(s, name, X, F, *a, smooth=None):
        s.P.put(name, follow(np.asarray(X, float), s.M, smooth=smooth) if s.pose != "a" else X, F, *a)

    def under(s, **kw):
        r = s.r1; U = f.under(r[0].V, r[0].N, r[0].W, r[0].names, r[1], **kw); return rig.skin(U, r[0].W, s.M, r[0].names), s.b1.F

    def mannequin(s, level):
        """Her rest body blown up until shirt, waistcoat, trousers and the coat's shoulder pads are inside. The coat is drafted and hung on this."""
        b, J, _t = f.rest(level); U = f.under(b.V, b.N, b.W, b.names, J, torso=.006, pad=.034, arm=.007, wide=.034); q = T.Body(U, b.F, b.W, b.names, J); t = T.cKDTree(np.concatenate(s.drafts)); P = t.data; d, i = t.query(U, k=24, distance_upper_bound=.045); ok = np.isfinite(d); D = P[np.where(ok, i, 0)] - U[:, None]
        h = (D * q.N[:, None]).sum(2); lat = np.linalg.norm(D - h[..., None] * q.N[:, None], axis=2); h = np.where(ok & (lat < .016), h, -1).max(1) + .0055; far = b.bone(("Hand", "LowerArm", "Head", "Neck", "Foot", "Toes", "Thumb", "Index", "Middle", "Ring", "Little")) > .3; h = np.where(far, 0, np.clip(h, 0, .030)); from sculpt import Mesh
        m = Mesh(U, b.F); h = np.maximum(m.diffuse(h, 14 if level == "L1" else 40), 0); return T.Body(U + q.N * h[:, None], b.F, b.W, b.names, J)

    def surface(s, *names):
        V, F, n = [], [], 0
        for k in names:
            v, q = s.P[k][0], np.asarray(s.P[k][1]); nn = T.Body(v, q).N; o = v - s.J2["Chest"]; o[:, 2] = 0
            if (nn * o).sum() < 0: q = q[:, ::-1]
            V.append(v); F.append(q + n); n += len(v)
        return T.Body(np.concatenate(V), np.concatenate(F))

    HOLES = ((.70, .55, .036, .0135, 12), (.40, .10, .026, .0105, -14), (.56, -1.15, .019, .008, 8)); WRITE = 0.0; CORDS = 5; STRAPS = ("Left", "Right"); LOOSE = 1.0; WLONG = 0.0; WOPEN = (.030, .034)

    # ---------------------------------------------------------------- body
    def skin(s):
        """Face and neck, the glove, and the arm that has turned to vellum."""
        b, J = s.b, s.J; V = b.V.copy(); n = len(V); rgb = np.tile(hexc("#a28b79"), (n, 1)); q = noise(V, .05, 1); rgb *= (1 + .05 * q)[:, None]
        arm = b.bone(("RightUpperArm", "RightLowerArm", "RightHand", "RightThumb", "RightIndex", "RightMiddle", "RightRing", "RightLittle")); hand = b.bone(("LeftHand", "LeftThumb", "LeftIndex", "LeftMiddle", "LeftRing", "LeftLittle"))
        e, w = J["RightLowerArm"], J["RightHand"]; ax = w - e; L = np.linalg.norm(ax); ax /= L; t = (V - e) @ ax / L
        a = arm > .5; up = (J["RightUpperArm"] - e); up /= np.linalg.norm(up); tu = (V - e) @ up  # distance above the elbow along the upper arm
        edge = .075 + .010 * noise(V, .03, 5); v = a * smoothstep((edge - np.where(t > 0, -1.0, tu)) / .012)
        vel = hexc(VELLUM) * (1 + .05 * noise(V, .025, 9)[:, None]) * (1 - .10 * smoothstep(noise(V, .012, 3) - .3)[:, None]); rgb = rgb * (1 - v[:, None]) + vel * v[:, None]
        tide = a * np.exp(-((np.where(t > 0, -1.0, tu) - edge) / .006) ** 2); rgb = rgb * (1 - .75 * tide[:, None]) + hexc("#5a3b22") * .75 * tide[:, None]
        sc = H.scalp(b, J) * .8; rgb = rgb * (1 - sc[:, None]) + hexc("#4b4139") * sc[:, None]
        # ink on the fingertips
        ink = np.zeros(n)
        for k, a0 in (("Index", 1.0), ("Middle", .8), ("Thumb", .7), ("Ring", .35)):
            d = J["Right" + k + "Distal"]; tip = s.Tp["Right" + k + "Distal"]; m = b.bone(("Right" + k,)); u = (V - d) @ (tip - d) / ((tip - d) @ (tip - d)); ink = np.maximum(ink, m * a0 * smoothstep((u + .55 + .3 * noise(V, .015, 11)) / .9))
        rgb = rgb * (1 - .88 * ink[:, None]) + hexc("#231f22") * .88 * ink[:, None]
        # three holes, the way they open in stretched parchment
        s.holes = []; A = np.array([0, -1.0, 0]); A -= ax * (A @ ax); A /= np.linalg.norm(A); B = np.cross(ax, A); glow = np.zeros(n); C0 = e + ax * (t * L)[:, None]; rad = V - C0; r = np.linalg.norm(rad, axis=1); ph = np.arctan2(rad @ B, rad @ A)
        for t0, p0, la, lb, tilt in s.HOLES:
            du = (t - t0) * L; dv = ((ph - p0 + np.pi) % (2 * np.pi) - np.pi) * r; c, si = np.cos(tilt * DEG), np.sin(tilt * DEG); x, y = du * c + dv * si, -du * si + dv * c; k = np.sqrt((x / la) ** 2 + (y / lb) ** 2 + 1e-9); k = np.where(a & (t > 0), k, 9)
            dep = -.0075 * smoothstep((1.02 - k) / .30) + .0016 * np.exp(-((k - 1.16) / .13) ** 2); V += b.N * dep[:, None]; glow = np.maximum(glow, smoothstep((.80 - k) / .25)); rim = np.exp(-((k - 1.14) / .14) ** 2); rgb = rgb * (1 - .35 * rim[:, None]) + hexc("#8b6a3f") * .35 * rim[:, None]; rgb *= (1 - .85 * smoothstep((.92 - k) / .2))[:, None]
            s.holes.append((t0, p0, la, lb, tilt))
        if s.WRITE:  # her own hand, mirrored, shows through from the inside
            ln = np.exp(-(((ph * .034 / .0066) % 1 - .5) / .20) ** 2); wd = smoothstep((noise(np.stack([t * L * 6, np.floor(ph * .034 / .0066) * .37, ph * 0], 1), .085, 61) + .25) / .2); wr = v * ln * wd * s.WRITE * (glow < .1); rgb = rgb * (1 - .72 * wr[:, None]) + hexc("#2b2320") * .72 * wr[:, None]
        g = hand > .5; rgb = np.where(g[:, None], hexc(GLOVE) * (1 + .06 * noise(V, .03, 2)[:, None]), rgb); V[g] += b.N[g] * .0016
        keep = (b.bone(("Head", "Neck", "Jaw", "Eye", "UpperChest", "Shoulder")) > .3) & (V[:, 2] > 1.36) | (arm > .3) | (hand > .3) | (b.bone(("LeftLowerArm",)) > .5)
        F = b.F[keep[b.F].all(1)]; u = np.unique(F); m = np.full(n, -1); m[u] = np.arange(len(u)); X = rig.skin(V, b.W, s.M, b.names)[u]
        s.P.put("body", X, m[F], SKIN, 0, 0, .5); s.P.paint("body", rgb[u], glow[u] * 9.0, np.where(v > .5, .38, np.where(g, .8, .5))[u]); s.armframe = (e, ax, L, A, B)
        # tendons behind the holes, and the stitches that keep the edges from running
        Ld, Lt = [], []
        def at(tt, pp, rr):
            tt, pp = np.broadcast_arrays(np.asarray(tt, float), np.asarray(pp, float)); c0 = e + ax * (tt * L)[..., None]; dirn = np.cos(pp)[..., None] * A + np.sin(pp)[..., None] * B; p = c0 + dirn * .03
            for _ in range(3):
                dd, nn, _c = b.dist(p); p = p + dirn * (rr - dd)[..., None]
            return p
        for t0, p0, la, lb, tilt in s.holes:
            rr = .030; tl = np.tan(tilt * DEG)
            for o in (-.55, .05, .60):
                u_ = np.linspace(-1.15, 1.15, 12); Ld.append(tube(at(t0 + u_ * la / L, p0 + (o * lb + u_ * la * tl * .6) / rr, -.0052), .0017 + .0004 * o, 6))
            for q in np.linspace(0, 2 * np.pi, 11, endpoint=False) + .2:
                c, si = np.cos(tilt * DEG), np.sin(tilt * DEG); pts = []
                for k in (.93, 1.10, 1.30):
                    x, y = la * k * np.cos(q), lb * k * np.sin(q) * (1.0 if k < 1.2 else 1.15); pts.append((t0 + (x * c - y * si) / L, p0 + (x * si + y * c) / rr))
                pts = np.array(pts); Lt.append(tube(spline(np.stack([at(pts[i, 0], pts[i, 1], h) for i, h in enumerate((-.0002, .0020, .0004))]), 6), .00055, 4))
        v_, F_ = join(Ld); s.put("tendons", v_, F_, "#8d7f6a", 0, 0, .35); v_, F_ = join(Lt); s.put("armstitch", v_, F_, "#2c2622", 0, 0, .6)

    # ---------------------------------------------------------------- under the coat
    def trousers(s, frames=40):
        b, J = s.b, s.J; g = T.Garment("trousers"); V = b.V; zc = V[(np.abs(V[:, 0]) < .004) & (b.bone(("Hips", "UpperLeg")) > .5)][:, 2].min(); s.zc = zc; ids = {}
        nl, nc = 64, 46; zs = np.concatenate([np.linspace(1.235, zc + .012, 22), np.linspace(zc - .004, .405, nl - 21)]); u = np.linspace(0, 1, nc + 1)
        for q, S in ((1, "Left"), (-1, "Right")):
            sel = (b.bone((S + "UpperLeg", S + "LowerLeg", S + "Foot")) + .5 * b.bone(("Hips",)) > .45) & (V[:, 0] * q > -.004); VV = V[sel]; X = []
            def ring(z):
                m = np.abs(VV[:, 2] - z) < .006; P = VV[m][:, :2]; c = (P.min(0) + P.max(0)) / 2; return c, T.hull_radius(P, c)
            zz = np.arange(.38, zc + .001, .012); C0, R0 = zip(*[ring(z) for z in zz]); C0, R0 = np.array(C0), np.array(R0); R0 = np.concatenate([R0, R0[:, :1]], 1)
            for z in zs:
                zq = min(z, zc - .004); i = np.clip((zq - zz[0]) / .012, 0, len(zz) - 1.001); k = int(i); w = i - k; c = C0[k] * (1 - w) + C0[k + 1] * w; R = R0[k] * (1 - w) + R0[k + 1] * w
                off = lin(z, [.40, .47, .56, .70, .93, 1.10, 1.24], np.array([.010, .016, .018, .026, .022, .014, .009]) * np.array([1, s.LOOSE, s.LOOSE, s.LOOSE, s.LOOSE, 1, 1])); ph = q * (-np.pi / 2 + 2 * np.pi * u); th = (ph + np.pi) % (2 * np.pi) - np.pi
                r = np.interp(th, np.append(T.TH, np.pi), R) + off * np.where(np.abs(ph) > np.pi * 1.0, 1, 1); leg = np.stack([c[0] + r * np.sin(ph), c[1] - r * np.cos(ph), np.full(nc + 1, z)], 1)
                if z > zc:
                    tr = s.tr.p(q * np.pi * u, z, off); w = smoothstep((z - zc) / .125); p = leg * (1 - w) + tr * w; p[[0, -1], 0] = 0
                else: p = leg
                X.append(p)
            X = np.array(X); X = b.push(X, .007); X[zs > zc, 0, 0] = 0; X[zs > zc, -1, 0] = 0; ids[S] = g.add(S + "Leg", X, long=1.055)
            low = zs <= zc; g.sew(ids[S][low, 0], ids[S][low, -1])
        up = zs > zc - .001
        for e in (0, -1): g.sew(ids["Left"][up, e], ids["Right"][up, e])
        for S in ids:
            g.pin[S] = (np.concatenate([ids[S][:2].ravel(), ids[S][-3:].ravel()]), 1.0)
        D, V = f.drape("h_trousers_" + s.pose, g, s.M, [(s.b1.V, s.b1.F)], frames=frames, quality=6, bend=.04, gsm=.32); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); W, F = f.weld(D, V); s.P.put("trousers", W, F, "#383a3a", .0016, 1, .9)

    def boots(s):
        for S in ("Left", "Right"):
            B = boots.Boot(s.b, s.J, s.Tp, S); G = B.grid(44, 100); X = G.reshape(-1, 3); s.put(S + "Boot", X, T.grid_faces(101, 45), "#2a1c15", .002, 1, .42)
            for i, (V, F, n) in enumerate(boots.sole(B)): s.put(f"{S}Sole{i}", V, F.tolist() + [list(range(n))[::-1], list(range(len(V) - n, len(V)))], "#15110e", 0, 0, .7, 0, 0)
            v0 = .555; L = []; rows = np.linspace(v0 - .16, .975, 13)
            for k, v in enumerate(rows):  # laces: straight bars, hooks above the ankle
                q = np.linspace(-.085, .085, 9); L.append(tube(B.p(q, np.full(9, v) + .004 * np.sin(q * 30), .0035), .0016, 5))
                if k < len(rows) - 1:
                    q2 = np.linspace(-.085, .085, 9) * (1 if k % 2 else -1); L.append(tube(B.p(q2, np.linspace(v, rows[k + 1], 9), .0028), .0015, 5))
            v, F = join(L); s.put(S + "Laces", v, F, "#1c1815" if S == "Left" else "#8d7c5c", 0, 0, .7)
            # tongue gap and facings as slim ridges
            for k in (-1, 1):
                pts = B.p(np.full(24, k * .105), np.linspace(v0 - .19, 1.0, 24), .0010); s.put(f"{S}Facing{k}", *tube(pts, .0016, 5), "#1f1510", 0, 0, .5)

    def waistcoat(s):
        b, J = s.b, s.J; hem = lambda a: np.interp(a, [0, 10, 40, 95, 180], [1.120, 1.100, 1.140, 1.155, 1.155]) - s.WLONG
        g = C.coat(b, s.tr, J, d=.0080, pad=.001, wide=-.050, hem=hem, flare=flat(.02), folds=(0, 0, 0), belt=False, overlap=(.012, .012), sleeves=False, vent=1.0, zk=1.215, zh=1.05, zwaist=1.135, nl=20, ease_hip=.012, ease_waist=.004, ease_free=.008, vopen=s.WOPEN, zbreak=1.292, neck_open=.0)
        D, V = f.drape("h_waist_" + s.pose, g, s.M, [(s.b1.V, s.b1.F)], frames=24, quality=6, bend=.05, gsm=.35); s.drafts.append(np.concatenate([p["X"].reshape(-1, 3) for p in g.panels.values()])); W, F = f.weld(D, V); s.P.put("waistcoat", W, F, TOB, .0028, 1, .85); s.gw, s.Vw = g, V
        L = []
        G = V[g.ids["LeftF"]]
        for z in np.linspace(1.350, 1.190, 5):
            r = np.abs(g.panels["LeftFront"]["X"][:, 0, 2] - z).argmin(); p = G[r, 1]; n = T.Body(W, F).dist(p[None])[1][0]; L.append(button(p + n * .003, n, .0075))
        v, F2 = join(L); s.P.put("wbuttons", v, F2, "#3a2f24", 0, 0, .4)

    def shirt(s):
        """Linen: what shows between the lapels, the soft collar, and the rolled right sleeve."""
        b, J = s.b, s.J; V, N = b.V, b.N; m = (N[:, 1] < -.15) & (V[:, 1] < .0) & (V[:, 2] > 1.15) & (V[:, 2] < 1.62) & (np.abs(V[:, 0]) < .16) & (b.bone(("Arm", "Hand", "Head", "Jaw")) < .4); P2, y2 = V[m][:, [0, 2]], V[m][:, 1]; tf = cKDTree(P2); L = []
        def front(x, z):
            d, i = tf.query(np.stack([x, z], -1).reshape(-1, 2), k=20); y = y2[i]; w = (y < y.min(1, keepdims=True) + .008) / (d + .002) ** 2; return ((y * w).sum(1) / w.sum(1)).reshape(x.shape)
        nz, nx = 64, 22; c = np.linspace(0, 1, nx); v = np.linspace(0, 1, nz)[:, None]
        for q in (1, -1):  # two fronts and a placket, open at the throat, the collar stud hangs from its hole
            top = 1.538 + .30 * np.maximum(c * .105 - .012, 0) ; zz = 1.215 + (top - 1.215) * v; sl = .0015 + .024 * smoothstep((zz - 1.425) / .115) - .009 * (1 - smoothstep((zz - 1.40) / .05)); xx = q * (sl + (.112 - sl) * c ** 1.1) + .004; k = c[None] * .105; plc = .0013 * smoothstep((.026 - k) / .002); X = np.stack([xx, np.zeros_like(xx), zz], -1); wr = .0024 * noise((X * [1, 1, .30]).reshape(-1, 3), .034, 21 + q).reshape(xx.shape) * smoothstep(k / .03); y = front(xx, zz)
            for _ in range(6): y[1:-1, 1:-1] = .2 * (y[:-2, 1:-1] + y[2:, 1:-1] + y[1:-1, :-2] + y[1:-1, 2:] + y[1:-1, 1:-1])
            X[..., 1] = y - (.0060 + (.0016 if q > 0 else 0) + plc + wr); L.append((X.reshape(-1, 3), (T.grid_faces(nz, nx) if q < 0 else T.grid_faces(nz, nx)[:, ::-1]).tolist()))
        vs, Fs = join(L); s.put("shirt", vs, np.array(Fs), LINEN, .001, 0, .8)
        # collar: a stand round the neck and two soft leaves, one tired
        n = 72; ph = np.linspace(-1, 1, n); th = ph * 158 * DEG; R = []; neck = (b.bone(("Neck", "Head", "UpperChest", "Shoulder")) > .5)
        base = []
        for a in th:  # around the neck, back = 0
            z = 1.560 - .034 * (1 - np.cos(a)) / 2 * 1.55; c = np.array([0, lerp1(z, 1.50, 1.60, .000, -.022), z]); d = np.array([np.sin(a), np.cos(a), 0]); q = V[neck & (np.abs(V[:, 2] - z) < .008)] - c; h = q @ d; side = np.abs(q @ np.array([d[1], -d[0], 0])) < .010; base.append(c + d * (min(h[side].max() if side.any() else .06, .075) + .004))
        base = np.array(base); 
        for _ in range(6): base[1:-1] = .25 * base[:-2] + .5 * base[1:-1] + .25 * base[2:]
        o = np.stack([np.sin(th), np.cos(th), np.zeros(n)], 1); up = np.array([0, 0, 1.0]); f1 = np.abs(ph); leaf = .040 + .028 * f1 ** 3; rows = [base - up * .006, base + up * .012, base + up * .030 + o * .0015, base + up * .036 + o * .0045]
        tip = np.sign(ph)[:, None] * np.array([1.0, 0, 0]) * (f1 ** 6)[:, None] * .022
        for t in (.25, .5, .75, 1.0): rows.append(base + up * (.035 - leaf * t * (.92 if t < 1 else .95))[:, None] + o * (.0065 + .012 * t ** .8 + .004 * np.sin(ph * 5 + 1) * t)[:, None] + tip * t - np.array([0, .010, 0]) * (f1 ** 5 * t)[:, None])
        X = np.array(rows); s.put("scollar", X.reshape(-1, 3), T.grid_faces(len(rows), n), LINEN, .0016, 1, .75)
        # rolled sleeve on the right upper arm
        A = J["RightUpperArm"]; E = J["RightLowerArm"]; ax = (E - A) / np.linalg.norm(E - A); sel = b.bone(("RightUpperArm", "RightLowerArm", "RightShoulder")) > .4; limb = T.Limb(b, [A, E, J["RightHand"]], sel); tt, oo = [], []
        for k, (t0, o0) in enumerate(((.14, .010), (.22, .012), (.300, .013), (.325, .020), (.345, .0245), (.370, .0245), (.385, .021), (.387, .0185), (.391, .022), (.410, .0255), (.432, .0235), (.442, .015), (.438, .008))): tt.append(t0); oo.append(o0)
        ph = np.linspace(0, 2 * np.pi, 61)[:-1]; X = []
        for t0, o0 in zip(tt, oo):
            wv = .0022 * np.sin(ph * 7 + t0 * 60) + .0018 * np.sin(ph * 13 + t0 * 35) + .0012 * np.sin(ph * 23 + 2); X.append(limb.p(ph, t0 + .006 * np.sin(ph * 2 + 1) + .004 * np.sin(ph * 5), np.maximum(o0 + wv * (1 if o0 > .012 else .4), .003)))
        X = np.array(X); i = np.arange(len(X) * 60).reshape(-1, 60); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); s.put("rsleeve", X.reshape(-1, 3), F, LINEN, 0, 1, .8)
        t = .300; r = limb.p(ph, np.full(60, t) + .004 * np.sin(ph + 2), .0165); v, F = tube(r, .0032, 6, True); s.put("garter", v, F, BRASS, 0, 0, .35, 1.0)

    # ---------------------------------------------------------------- the coat
    COAT = dict(d=.0075, hem=two(blades(.150, .30, .12), blades(.90, .60, .17, .8)), flare=two(flat(.075), flat(.030)), sleeve=(1.0, .13), overlap=(.055, .030), neck_open=.35, vopen=(.052, .046), zbreak=1.165,
                sweep=(14, 26), short=(None, (26, 1.000, 1.3)), folds=(6.5, .0080, .026), wide=.012, pad=.001, st=(.232, .012, 1.500), cuff_ease=.030, ease_waist=.009, ease_above=.014, ease_hip=.011, sleeve_ease=.022)

    def coat(s, frames=75, **kw):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); g = C.coat(m2, T.Trunk(m2), s.J, **{**s.COAT, **kw}); D, V = f.drape("h_coat_" + s.pose, g, s.M, [(rig.skin(m1.V, m1.W, s.M, m1.names), m1.F)], legs=.15, frames=frames, quality=7); s.g, s.V, s.D = g, V, D; D["F"] = f.outward(D, V, g, s.J2); W, F = f.weld(D, V)
        s.P.put("coat", W, F, WOOL, .0038, 1, .9); s.P.inside("coat", "#46442f"); s.W, s.F = W, F; s.dye(); s.lapels(); s.belt(); s.back(); s.buttons(); s.cuff(); s.flaps()

    def dye(s):
        W = s.W; b = T.Body(W, s.F); z = W[:, 2]; n1, n2 = noise(W, .22, 41), noise(W, .05, 42); rgb = np.tile(hexc("#232427"), (len(W), 1)) * (1 + .10 * n1 + .06 * n2)[:, None]
        fade = smoothstep((b.N[:, 2] - .25) / .5) * smoothstep((z - 1.38) / .12); rgb = rgb * (1 - .45 * fade[:, None]) + hexc("#45433a") * .45 * fade[:, None]
        seam = np.zeros(len(W)); t = T.cKDTree(np.concatenate([s.V[s.D["sew"][:, 0]]])); d, _i = t.query(W); seam = np.exp(-(d / .010) ** 2) * (.6 + .4 * n2); rgb = rgb * (1 - .55 * seam[:, None]) + hexc("#4c4b36") * .55 * seam[:, None]
        mud = smoothstep((.42 + .12 * n1 + .05 * n2 - z) / .34); rgb = rgb * (1 - .62 * mud[:, None]) + hexc("#4b4134") * .62 * mud[:, None]; salt = np.exp(-((z - (.44 + .11 * n1 + .03 * n2)) / .012) ** 2); rgb = rgb * (1 - .30 * salt[:, None]) + hexc("#8d8674") * .30 * salt[:, None]; s.P.paint("coat", np.clip(rgb, 0, 1))

    def panel(s, name):
        """Grid of a simulated panel and its outward normals."""
        X = s.V[s.g.panels[name]["id"]]; du, dv = np.gradient(X, axis=1), np.gradient(X, axis=0); n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2), 1e-9)[..., None]
        c = X.mean((0, 1)); o = X - c * [0, 0, 1] - [0, 0, 0]; o[..., 2] = 0
        if (n * o).sum() < 0: n = -n
        return X, n

    def on(s, X, N, row, arc, h):
        """Point on a panel: fractional row, distance along the row from its first edge, height above the cloth."""
        row = np.clip(row, 0, len(X) - 1.001); i = int(row); w = row - i; A = X[i] * (1 - w) + X[i + 1] * w; n = N[i] * (1 - w) + N[i + 1] * w; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))); p = np.array([np.interp(arc, l, A[:, k]) for k in range(3)]); q = np.array([np.interp(arc, l, n[:, k]) for k in range(3)]); return p + q / np.linalg.norm(q) * h

    def lapels(s):
        va = s.g.va
        for S, wmax, peak, r1 in (("Left", .118, 3.6, va + 8), ("Right", .098, 2.6, va + 7)):
            X, N = s.panel(S + "Front"); r0 = 2.0; nt, ns = 30, 12; G = np.zeros((nt + 1, ns + 1, 3))
            for i, t in enumerate(np.linspace(0, 1, nt + 1)):
                w = wmax * np.interp(t, [0, .10, .22, .5, .8, 1], [.62, .92, 1.0, .74, .32, .012]); up = -peak * np.interp(t, [0, .10, .22, .4], [1.0, .75, .2, 0])
                for j, u in enumerate(np.linspace(0, 1, ns + 1)): G[i, j] = s.on(X, N, r0 + t * (r1 - r0) + up * u ** 1.3, u * w, .0045 + .0085 * np.sin(np.pi * min(u * 3.2 + .12, 1)) * np.exp(-u * 3.0) + .0028 * u + .0015 * np.sin(t * 9 + u * 4))
            s.P.put("lapel" + S, G.reshape(-1, 3), T.grid_faces(nt + 1, ns + 1), WOOL, .0042, 1, .9)

    def belt(s):
        s.L, s.oL = band(s.P, "belt", belt_loop(s.g, s.V), .047, off=.0055, th=.0045); L = s.L; S = s.surface("coat", "lapelRight", "lapelLeft"); r, l = s.J2["RightUpperArm"], s.J2["LeftUpperLeg"]; near = lambda x, y: L[np.argmin(np.linalg.norm(L[:, :2] - [x, y], axis=1))]
        a, bk = near(l[0] + .05, l[1] - .07), near(l[0] + .02, l[1] + .10); s.hip = a
        s.cross = strap(s.P, "cross", [a, (.050, -.150, 1.335), (-.050, -.130, 1.455), (r[0] + .078, r[1] - .050, r[2] + .055), (r[0] + .080, r[1] + .015, r[2] + .072), (r[0] + .098, r[1] + .075, r[2] + .010), (-.020, .125, 1.40), bk], .031, body=S, off=.0065)
        # buckle of the belt: plain two prong frame, slightly left of the middle
        i = np.argmin(np.linalg.norm(L[:, :2] - [-.030, L[:, 1].min()], axis=1)); c, n = L[i], s.oL[i]; t = np.cross(n, [0, 0, 1.0]); s.P.put("buckle", *frame_ring(c + n * .004, t, np.array([0, 0, 1.0]), n, .033, .030, .0032), BRASS, 0, 0, .35, 1.0, 0)

    def back(s):
        """Centre back seam laced over five cords, like the spine of a book."""
        XL, NL = s.panel("LeftBack"); XR, NR = s.panel("RightBack"); z = s.g.panels["LeftBack"]["X"][:, 0, 2]; Lb, Lt = [], []; zs = np.linspace(1.500, 1.235, 5) ; R = [np.interp(-q, -z, np.arange(len(z))) for q in zs]
        for k, r in enumerate(R):
            wd = .070 - .004 * k; a = np.linspace(1, 0, 9) ** 1.0; pts = np.array([s.on(XR, NR, r, q * wd, .0020) for q in a] + [s.on(XL, NL, r, q * wd, .0020) for q in a[::-1][1:]]); rad = .0085 * np.interp(np.linspace(0, 1, len(pts)), [0, .10, .5, .9, 1], [.25, .85, 1, .85, .25]); Lb.append(tube(pts, rad, 10))
        v, F = join(Lb); s.P.put("bands", v, F, WOOL, 0, 0, .9)
        E = 0.022
        for k in range(min(len(R), s.CORDS) - 1):  # the lace crosses between the cords
            for q in (0, 1):
                A, NA, B, NB = (XR, NR, XL, NL) if q else (XL, NL, XR, NR); p0, p1 = s.on(A, NA, R[k] + .55, E, .004), s.on(B, NB, R[k + 1] - .55, E, .004); mid = (s.on(XL, NL, (R[k] + R[k + 1]) / 2, 0, .0065 + .002 * q)); Lt.append(tube(spline([p0, mid, p1], 12), .0021, 6))
            for A, NA in ((XL, NL), (XR, NR)): Lt.append(tube(spline([s.on(A, NA, R[k] + .55, E, .004), s.on(A, NA, R[k], E, .0115), s.on(A, NA, R[k] - .55, E, .004)], 8), .0021, 6))
        for q, (A, NA) in ((-1, (XL, NL)), (1, (XR, NR))):  # loose ends below the last cord
            p = s.on(A, NA, R[-1] + .5, E * .6, .005); Lt.append(tube(spline([s.on(A, NA, R[-1] - .55, E, .004), s.on(A, NA, R[-1], E * .8, .0115), p, p + [.010 * -q, .006, -.055], p + [.004 * -q, .004, -.115 - .02 * q]], 20), .0021, 6))
        v, F = join(Lt); s.P.put("lacing", v, F, THREAD, 0, 0, .7)

    def buttons(s):
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; L = []
        for zz, arc, rad in ((1.262, .030, .0135), (1.262, .135, .0135), (1.125, .034, .0135), (1.120, .138, .0110), (1.010, .036, .0135)):
            r = np.interp(-zz, -z, np.arange(len(z))); p, q = s.on(X, N, r, arc, .0025), s.on(X, N, r, arc, .02); n = (q - p) / np.linalg.norm(q - p); L.append(button(p, n, rad))
        v, F = join(L); s.P.put("buttons", v, F, BRASS, 0, 0, .4, 1.0)

    def cuff(s):
        """Left sleeve turned back twice: olive inside, because the dye never reached it."""
        q = s.g.panels["LeftSleeve"]["id"]; X = s.V[q[:, :-1]]; m = len(X) - 1; w = 7; ring = X[m - w:m + 1]; c = ring.mean(1, keepdims=True); o = ring - c; r = np.linalg.norm(o, axis=2, keepdims=True); o = o / r; R = [ring[-1] - o[-1] * .001]
        for i in range(w + 1): R.append(ring[w - i] + o[w - i] * (.0062 + .0052 * (i / w) ** 1.2))
        R = np.array(R); n = R.shape[1]; i = np.arange(len(R) * n).reshape(-1, n); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); s.P.put("cuff", R.reshape(-1, 3), F, OLIVE, .0040, 1, .9)

    def flaps(s):
        """Pocket flaps and shoulder straps: what says army greatcoat even in the dark."""
        for S, z0, a0, w, drop in (("Right", 1.055, .150, .150, .026), ("Left", 1.050, .175, .150, .026)):
            X, N = s.panel(S + "Front"); z = s.g.panels[S + "Front"]["X"][:, 0, 2]; nu, nv = 16, 7; G = np.zeros((nv + 1, nu + 1, 3))
            for i, v in enumerate(np.linspace(0, 1, nv + 1)):
                for j, u in enumerate(np.linspace(0, 1, nu + 1)): zz = z0 - drop * u - (.062 + .006 * np.sin(np.pi * u)) * v; G[i, j] = s.on(X, N, np.interp(-zz, -z, np.arange(len(z))), a0 + w * u, .0040 + .0040 * v)
            s.P.put("flap" + S, G.reshape(-1, 3), T.grid_faces(nv + 1, nu + 1), WOOL, .0040, 1, .9); p = G[-2, nu // 2]; n = np.cross(G[-2, nu // 2 + 1] - p, G[-3, nu // 2] - p); n *= np.sign(n @ (p - s.J2["Hips"]) ); n /= np.linalg.norm(n)
            s.P.put("flapb" + S, *button(p + n * .003, n, .0105), "#2b241c" if S == "Right" else BRASS, 0, 0, .4, 0.0 if S == "Right" else 1.0)
        S_ = s.surface("coat"); C_ = s.surface("coat", "cross")
        for S in s.STRAPS:  # along the shoulder seam, from the sleeve head to the collar
            q = s.V[s.g.ids[S + "F"][0]][::-1]; Q = strap(s.P, "epaulette" + S, resample(q, 12)[0:9] + [0, .006, .0], .042, th=.0042, col=WOOL, body=C_ if S == "Right" else S_, off=.0048); _d, n, _c = S_.dist(Q[-8][None]); s.P.put("epb" + S, *button(Q[-8] + n[0] * .0050, n[0], .0092), BRASS, 0, 0, .4, 1.0)

    # ---------------------------------------------------------------- covers, book, chain, hair
    def collar(s, **kw):
        k = dict(h=.262, width=.190, open_=(40, 44), lean=5, rise=(17, 14), base=(0, .108, 1.560), gap=.034); k.update(kw); s.boards_(**k)

    def boards_(s, h, width, open_, lean, rise, base, gap):
        s.cover = {}
        for q in (1, -1):
            V, F = board_shape(width, h, q < 0); a = open_[q < 0] * DEG; ex = np.array([q * np.cos(a), -np.sin(a), 0]); ez = np.array([0, 0, 1.0]); out = np.array([q * np.sin(a), np.cos(a), 0]); R = np.stack([ex, ez, out], 1)
            if q < 0: F = F[:, ::-1]
            R = rig.rot(np.cross(out, ez), -lean) @ rig.rot(np.cross(ex, ez), rise[q < 0]) @ R; S = "LR"[q < 0]; m = len(V) // 2; bs = np.array(base) + [q * (gap + .004), 0, 0]; at = lambda P, R=R, bs=bs: bones(s.M, "UpperChest", place(P, R, bs)); s.cover[S] = at; s.P.put("board" + S, at(V), F, CALF, 0, 0, .5, 0, 0)
            rgb = np.tile(hexc("#38231b"), (len(V), 1)); nn = noise(V, .06, 31 + q); rgb *= (1 + .18 * nn)[:, None]; u, v = V[:, 0] / width, V[:, 1] / h; top = np.interp(u, [0, .30, .36, .52, .60, .80, .86, 1], [1, .985, .93, .86, .74, .62, .53, .47]) if q < 0 else np.ones(len(u)); ed = np.minimum(np.minimum((1 - u) * width, v * h), (top - v) * h); wear = smoothstep((.007 + .003 * nn - ed) / .006); rgb = rgb * (1 - .6 * wear[:, None]) + hexc("#79593b") * .6 * wear[:, None]
            if q < 0: tear = smoothstep((.006 - (top - v) * h) / .003) * (u > .28); rgb = rgb * (1 - tear[:, None]) + hexc("#8f7f62") * tear[:, None]  # the break shows the pasteboard
            full = np.minimum(np.minimum((1 - u) * width, u * width + .02), np.minimum(v, 1 - v) * h); fr = np.maximum(np.exp(-((full - .021) / .0022) ** 2), .7 * np.exp(-((full - .030) / .0014) ** 2)) * (np.arange(len(V)) < m); inner = np.arange(len(V)) >= m; mar = marble(V[:, :2]); rgb = np.where(inner[:, None], mar * (1 - .5 * wear[:, None]), rgb * (1 - .6 * fr[:, None]) + hexc("#7d6a42") * .6 * fr[:, None]); s.P.paint("board" + S, rgb)
            # brass shoes on the outer corners, where they still exist, and the hinge plate of a lost clasp
            Lm = []
            for cy in ((0, 1) if q > 0 else (0,)):
                c0 = np.array([width, h * cy, 0]); dx, dy = np.array([-1.0, 0, 0]), np.array([0, 1.0 - 2 * cy, 0]); t = .034
                for sd in (1, -1): Lm.append((np.array([c0 + dx * -.0012 + dy * -.0012 + [0, 0, sd * .0048], c0 + dx * t + dy * -.0012 + [0, 0, sd * .0042], c0 + dx * t * .45 + dy * t * .45 + [0, 0, sd * .0060], c0 + dx * -.0012 + dy * t + [0, 0, sd * .0042]]), [[0, 1, 2, 3]] if sd * (1 - 2 * cy) * q > 0 else [[3, 2, 1, 0]]))
            v_, F_ = join(Lm); warp = .010 * ((v_[:, 0] / width - .5) ** 2 * 1.2 + (v_[:, 1] / h - .5) ** 2 * .8 + .5 * v_[:, 0] / width * v_[:, 1] / h); v_[:, 2] += warp; s.P.put("shoe" + S, at(v_), np.array(F_), BRASS, .0012, 0, .42, 1.0, 0)
        # spine: hollow back with five raised bands
        up = np.array([0, np.sin(lean * DEG), np.cos(lean * DEG)]); nv, nu = 90, 25; v = np.linspace(-.02, 1, nv); u = np.linspace(-1, 1, nu); bd = sum(np.exp(-((v - c) / .017) ** 4) for c in (.11, .30, .49, .68, .87)); G = np.zeros((nv, nu, 3))
        for k in range(nv): bulge = .019 * (1 - np.abs(u) ** 2.2) + .0052 * bd[k] * (1 - .35 * np.abs(u) ** 3); G[k] = np.stack([u * (gap + .006), bulge, np.zeros(nu)], 1) + up * (h * v[k] * np.where(k == nv - 1, 1 + .010 * np.sin(u * 5 + 1), 1))[..., None] if np.ndim(v[k]) else np.stack([u * (gap + .006), bulge, np.zeros(nu)], 1) + up[None] * (h * v[k])
        V = G.reshape(-1, 3) + base; s.spineG = bones(s.M, "UpperChest", V).reshape(nv, nu, 3); s.P.put("spine", s.spineG.reshape(-1, 3), T.grid_faces(nv, nu)[:, ::-1], "#2e1c16", .003, 1, .5); b_ = np.repeat(bd, nu); uu = np.tile(np.abs(u), nv); rgb = hexc("#38231b") * (1 + .15 * noise(V, .04, 77))[:, None]; hi = b_ * (1 - uu ** 2) * .55; rgb = rgb * (1 - hi[:, None]) + hexc("#79593b") * hi[:, None]; lab = smoothstep((.075 - np.abs(np.repeat(v, nu) - .585)) / .01) * (uu < .8); rgb = rgb * (1 - .45 * lab[:, None]) + hexc("#6b5a45") * .45 * lab[:, None]; s.P.paint("spine", rgb)
        # the stand of the old collar, whip-stitched round the lower edge of the boards
        L_, R_ = s.g.ids["LeftB"][0], s.g.ids["RightB"][0]; k = s.g.ids["Leftnk"]; fl, fr = s.g.ids["LeftF"], s.g.ids["RightF"]; loop = np.concatenate([s.V[fl[:5, 0]][::-1], s.V[L_[:k + 1]][::-1][1:], s.V[R_[1:k + 1]], s.V[fr[1:5, 0]]]); loop = resample(loop, 60)
        for _ in range(4): loop[1:-1] = .25 * loop[:-2] + .5 * loop[1:-1] + .25 * loop[2:]
        c = loop.mean(0); o = (loop - c) * [1, 1, 0]; o /= np.linalg.norm(o, axis=1)[:, None]; w = np.linspace(-1, 1, 60); hh = .046 * (1 - .55 * np.abs(w) ** 4); X = np.stack([loop + o * (.004 + .016 * t ** 1.4 + .006 * np.sin(np.pi * t))  + np.array([0, 0, 1.0]) * (hh * t - .004)[:, None] for t in np.linspace(0, 1, 9)]); s.P.put("stand", X.reshape(-1, 3), T.grid_faces(9, 60), WOOL, .0046, 1, .9); s.P.inside("stand", "#46442f"); Lt = []; tc = cKDTree(X[4:7].reshape(-1, 3))
        for S, q in (("L", 1), ("R", -1)):
            for x in np.linspace(.012, .100, 7):
                a, b2 = s.cover[S](np.array([[x, .016, .0045], [x + .004, .014, -.0045]])); m = s.cover[S](np.array([[x + .002, -.004, .0]]))[0]; _d, i = tc.query(m); p = X[4:7].reshape(-1, 3)[i]; ov = m - p; g_ = np.linalg.norm(ov); Lt.append(tube(spline([a, m + (a - b2) / .009 * .004, p + [q * .004, .004, -.004], (p + m) / 2 - (a - b2) / .009 * .004, b2], 12), .0012, 5))
        v_, F_ = join(Lt); s.P.put("whip", v_, F_, THREAD, 0, 0, .7)

    def stubs(s, base=(0, .108, 1.560), h=.250, lean=5):
        """What stays in a binding when the text block is cut out: a fan of narrow stubs along the spine, right behind her neck."""
        r = np.random.default_rng(12); L = []; up = np.array([0, np.sin(lean * DEG), np.cos(lean * DEG)])
        for a in np.linspace(-36, 36, 13) + r.normal(0, 1.5, 13):
            w0 = r.uniform(.018, .040) ; d = np.array([np.sin(a * DEG), -np.cos(a * DEG) * .55 - .10, 0]); d /= np.linalg.norm(d); nv, nu = 26, 5; v = np.linspace(.02, 1, nv); hh = h * r.uniform(.90, .99); edge = w0 * (1 + .20 * np.sin(v * r.uniform(5, 14) + r.uniform(0, 6)) + .12 * np.sin(v * 41 + a) + .3 * (r.random(nv) < .08))
            X = np.stack([np.array(base) + [0, -.012, 0] + up * (hh * v)[:, None] + d * (edge * u)[:, None] + np.array([0, 0, 0]) for u in np.linspace(0, 1, nu)], 1); c = np.cross(d, up); X += c * (.004 * np.sin(v * 3 + a)[:, None] * np.linspace(0, 1, nu)[None] ** 2)[..., None]; L.append((X.reshape(-1, 3), T.grid_faces(nv, nu).tolist()))
        v, F = join(L); s.P.put("stubs", bones(s.M, "UpperChest", v), np.array(F), BONE, .0007, 0, .9); s.P.paint("stubs", hexc(BONE) * (.78 + .16 * noise(v, .03, 3) - .25 * smoothstep((base[2] + .05 - v[:, 2]) / .05))[:, None])

    def book(s, z=.845, tilt=5, size=(.232, .300, .078), neck=1.128, swag=True):
        """A girdle book, the way monks carried them: no boards (she wears those), the block wrapped in the sleeve cut off her coat,
        gathered above it, whipped with cord and hung in a leather frog on the belt. The cuff with its buttons opens above the whipping."""
        W = s.W; X, Y, Z = size; y0 = s.J2["LeftUpperLeg"][1] - .006; e = lambda zz: np.quantile(W[(np.abs(W[:, 2] - zz) < .03) & (np.abs(W[:, 1] - y0) < .11) & (W[:, 0] > 0)][:, 0], .97); x1, x2 = e(z + .12), e(z - .12); lay = np.degrees(np.arctan2(x2 - x1, .24)); x = max((x1 + x2) / 2, x1 - .01) + Z / 2 + .014
        R0 = np.stack([np.array([0, -1.0, 0]), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0])], 1); R = rig.rot([1, 0, 0], tilt) @ rig.rot([0, 1, 0], -np.clip(lay, -4, 18)) @ R0; c = np.array([x, y0, z]); w = lambda p: c + np.asarray(p) @ R.T; s.bookR, s.bookc, s.bsize = R, c, size
        L = s.L; top = w([0, Y / 2 + .1, 0]); ia = np.argmin(np.linalg.norm(L[:, :2] - top[:2], axis=1)); bp, bn = L[ia], s.oL[ia]; nk = np.array([bp[0], bp[1], 0]) + bn * .032; nk[2] = neck; NK = (nk - c) @ R  # the neck of the sack in book space
        th = lambda q: Z * (.90 + .20 * (q / X + .5))  # damp has swollen the fore edge
        # page block: bottom, hollow fore edge, top
        nu, per = 60, []; cr = .004
        P2 = resample(np.array([[-X / 2 + .004, -Y / 2, 0], [X / 2 - .010, -Y / 2, 0], [X / 2 - .006, -Y / 2 + cr, 0], [X / 2 - .006, Y / 2 - cr, 0], [X / 2 - .010, Y / 2, 0], [-X / 2 + .004, Y / 2, 0]]), 90); u = np.linspace(-.5, .5, nu + 1); rr = np.random.default_rng(4); pg = np.convolve(rr.normal(0, 1, nu + 9), np.ones(3) / 3, "same")[4:-4]; G = np.zeros((90, nu + 1, 3))
        for a, p in enumerate(P2):
            f1 = np.clip((p[0] / X + .5), 0, 1) ** 6; sag = .0035 * np.sin(p[1] * 21 + 1) * f1; G[a] = np.stack([p[0] - .010 * f1 * np.cos(np.pi * u) + .0016 * pg * f1, p[1] + .0012 * pg * (1 - f1) * np.sign(p[1]), u * (th(p[0]) - .004) + sag], 1)
        s.P.put("pages", w(G.reshape(-1, 3)), T.grid_faces(90, nu + 1), BONE, 0, 0, .9); line = np.tile(.80 + .20 * np.clip(np.convolve(rr.normal(0, 1.2, nu + 5), np.ones(2) / 2, "same")[2:-2], -1, 1), 90); V = G.reshape(-1, 3); s.P.paint("pages", hexc(BONE) * (line * (1 - .35 * smoothstep(noise(V, .09, 6) - .1)))[:, None])
        # paper slips, her place marks
        L2 = []
        for k in range(11):
            onTop = k % 4 == 3; zz = rr.uniform(-.40, .40) * Z; wd = rr.uniform(.010, .018); ln = rr.uniform(.012, .034); t = np.linspace(-.02, ln, 7); cu = rr.uniform(-1, 1) * 9
            if onTop: y1 = rr.uniform(-.05, .09); q = np.stack([np.stack([np.full(7, y1 + b * wd), Y / 2 + t, zz + cu * np.maximum(t, 0) ** 2], 1) for b in (-.5, .5)], 1)
            else: y1 = rr.uniform(-.44, .44) * Y; q = np.stack([np.stack([X / 2 - .010 + t, y1 + b * wd - 6 * np.maximum(t, 0) ** 2, zz + cu * np.maximum(t, 0) ** 2], 1) for b in (-.5, .5)], 1)
            L2.append((q.reshape(-1, 3), T.grid_faces(7, 2).tolist()))
        v, F = join(L2); s.P.put("slips", w(v), np.array(F), "#c9b98f", .0006, 0, .9)
        # the wrap: one piece of wool from the outer fore edge round the spine to the inner one, gathered at the neck
        nc, nb, ng = 96, 16, 22; cc = np.linspace(0, 1, nc); rows = []; o = .0045; zf, zs = th(X / 2) / 2 + o, th(-X / 2) / 2 + o
        base = [np.array([X / 2 + .012 - (X + .012) * q, -(zf + (zs - zf) * q), 0]) for q in np.linspace(0, 1, 30)] + [np.array([-X / 2 - .020 * np.sin(q), -zs * np.cos(q), 0]) for q in np.linspace(0, np.pi, 16)[1:-1]] + [np.array([-X / 2 + (X + .012) * q, zs + (zf - zs) * q, 0]) for q in np.linspace(0, 1, 30)]
        B = resample(np.array(base), nc)[:, :2]; tg = np.gradient(B, axis=0); nn = np.stack([tg[:, 1], -tg[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]; nn *= np.sign((nn * (B - B.mean(0))).sum()); ang = np.pi * (1 - 2 * cc)  # 0 front? the slit faces the fore edge
        KN = np.stack([.0175 * np.cos(ang * .97), -.0150 * np.sin(ang * .97)], 1); pl = np.cos(2 * np.pi * (8.5 * cc + .22 * np.sin(2 * np.pi * cc * 2 + 1))); wr = noise(np.stack([B[:, 0], cc * 0, B[:, 1]], 1), .07, 5)
        for t in np.linspace(0, 1, nb + 1): y = -Y / 2 - .012 + (Y + .016) * t; rows.append(np.stack([B[:, 0] + nn[:, 0] * (.0022 * np.sin(cc * 40 + t * 5) * t ** 2 + .0014 * wr) + .003 * np.sin(t * 17) * (np.abs(cc - .5) > .49), np.full(nc, y) + .004 * np.sin(cc * 55) * (t < .02), B[:, 1] + nn[:, 1] * (.0022 * np.sin(cc * 40 + t * 5) * t ** 2 + .0014 * wr)], 1))
        y1 = Y / 2 + .004
        for t in np.linspace(0, 1, ng + 1)[1:]:
            k = smoothstep(t * .98 + .02) ** .85; m = NK * [k, 0, k]; A = B * (1 - k) + KN * k; amp = .0065 * np.sin(np.pi * np.clip(t * .8, 0, 1)) + .0030 * t; q = A + (nn * (1 - k) + KN / .0165 * k) * (amp * pl)[:, None]; sh = .020 * np.sin(np.pi * t) * (np.abs(B[:, 0]) / X * 2) ** 2; rows.append(np.stack([q[:, 0] + m[0], np.full(nc, y1 + (NK[1] - y1) * t) - sh * (1 - k), q[:, 1] + m[2]], 1))
        outv = (bn @ R); outv /= np.linalg.norm(outv); r0 = np.stack([np.cos(ang), -np.sin(ang)], 1)
        for t in np.linspace(0, 1, 12)[1:]:  # the cuff opens above the whipping and leans out over the belt
            rad = .0165 + .036 * smoothstep(t * 1.15) ** 1.1; am = .0035 * (1 - t) + .0045 * t; q = r0 * (rad + am * pl)[:, None]; ctr = NK + np.array([0, .078 * np.sin(t * 1.05), 0]) + outv * (.030 * t ** 1.7); rows.append(np.stack([ctr[0] + q[:, 0] * 1.05, ctr[1] - .55 * (q @ np.array([outv[0], outv[2]])) * t, ctr[2] + q[:, 1]], 1))
        RW = np.array(rows); s.wrap = RW; nr = len(RW); s.P.put("wrap", w(RW.reshape(-1, 3)), T.grid_faces(nr, nc), WOOL, .0038, 1, .9); vv = w(RW.reshape(-1, 3)); rgb = np.tile(hexc("#232427"), (len(vv), 1)) * (1 + .12 * noise(vv, .05, 44))[:, None]; tt = np.repeat(np.arange(nr), nc); cf = smoothstep((tt - (nr - 7)) / 1.5); rgb = rgb * (1 - .8 * cf[:, None]) + hexc(OLIVE) * .8 * cf[:, None]; e1 = np.tile(np.exp(-((np.minimum(cc, 1 - cc)) / .012) ** 2), nr); s.P.paint("wrap", rgb * (1 - .5 * e1[:, None]) + hexc("#4c4b36") * .5 * e1[:, None])
        # cord whipping, leather frog, buttons
        rg = np.linspace(0, 2 * np.pi, 25)[:-1]; Lw = []
        for k in range(7): Lw.append(tube(w(np.stack([NK[0] + .0215 * np.cos(rg), np.full(24, NK[1] - .010 + .0040 * k), NK[2] + .0190 * np.sin(rg)], 1)), .0021, 6, True))
        v, F = join([(a, np.asarray(b).tolist()) for a, b in Lw]); s.P.put("whipping", v, np.array(F), THREAD, 0, 0, .7)
        t0 = np.cross([0, 0, 1.0], bn); nkw = w(NK); s.nk = nkw
        for k, o1 in enumerate((-1, 1)):
            a = bp + t0 * .024 * o1; low = np.array([0, 0, nkw[2] - .020]); q = [a - bn * .001 + [0, 0, .030], a + bn * .008 + [0, 0, .026], a + bn * .0085, nkw * [1, 1, 0] + low + t0 * .0265 * o1 - bn * .004, nkw * [1, 1, 0] + low + [0, 0, -.004] + t0 * .015 * o1 + bn * .021, nkw * [1, 1, 0] + low + [0, 0, -.005] + bn * .0245]; strap(s.P, f"frog{k}", np.array(q), .016, th=.0032, up=bn)
        Lb = []
        for q in (.16, .245):
            c0 = int(q * (nc - 1)); p = w(RW[-5, c0]); n = p - w(RW[-5].mean(0)); Lb.append(button(p + n / np.linalg.norm(n) * .0035, n, .0095))
        v, F = join(Lb); s.P.put("cuffbuttons", v, F, BRASS, 0, 0, .4, 1.0)
        # library chain: two turns round the block, the rest goes to the front of the belt
        Lc = []; s.turns = []
        for y in (-.078, .070):
            q = np.stack([B[:, 0] + nn[:, 0] * .0085, np.full(nc, y), B[:, 1] + nn[:, 1] * .0085], 1); fr = np.array([[X / 2 + .0135, y - .004, -zf * .5], [X / 2 + .0125, y - .006, 0], [X / 2 + .0135, y - .004, zf * .5]]); path = resample(np.vstack([q, fr[::-1], q[:1]]), 160); s.turns.append(path); Lc.append(chain(path, .028, .0031))
        v, F = join(Lc); s.P.put("bookchain", w(v), F, IRON, 0, 0, .4, .9)
        if swag:
            a = L[np.argmin(np.linalg.norm(L[:, :2] - [.015, L[:, 1].min()], axis=1))] + [0, -.007, -.012]; b2 = w([X / 2 + .016, .064, -.010]); m = (a + b2) / 2 + [.0, -.050, -.120]; s.P.put("swag", *chain(resample(spline([a, m, b2], 60), 80), .028, .0032), IRON, 0, 0, .4, .9)

    def cull(s):
        """Take away what nobody can see: lower layers under the coat, so nothing can poke through."""
        t = T.Body(s.W, s.F); e = np.sort(np.concatenate([s.F[:, [0, 1]], s.F[:, [1, 2]], s.F[:, [2, 3]], s.F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); edge = np.zeros(len(s.W), bool); edge[np.unique(E[n == 1])] = True
        for _ in range(3): edge[np.unique(E[edge[E].any(1)])] = True  # two centimetres of every lower layer stay under the edges
        def behind(V, N, C, off=.0085, reach=.075):  # does a vertex of the cover lie in front of this point?
            d, i = cKDTree(C).query(V, k=48, distance_upper_bound=reach); ok = np.isfinite(d); D = C[np.where(ok, i, 0)] - V[:, None]; t = (D * N[:, None]).sum(2); lat = np.linalg.norm(D - t[..., None] * N[:, None], axis=2); return (ok & (lat < off) & (t > -.016)).any(1)
        def inner(k):
            V, F = np.asarray(s.P[k][0], float), np.asarray(s.P[k][1]); e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1); E, n = np.unique(e, axis=0, return_counts=True); m = np.ones(len(V), bool); m[np.unique(E[n == 1])] = False; return V[m]
        Cv = s.W[~edge]; s.Wv, s.Sv = inner("waistcoat"), inner("shirt")
        for k in ("waistcoat", "shirt", "trousers", "body"):
            V, F, *a = s.P[k]; F = np.asarray(F); N = T.Body(np.asarray(V, float), F).N; N = N * (np.sign((N * ((V - s.J2["Chest"]) * [1, 1, 0])).sum()) if k in ("waistcoat", "shirt") else 1); hid = behind(V, N, Cv)
            if k == "trousers": hid &= V[:, 2] > 1.10
            if k == "body": hid |= behind(V, N, np.concatenate([s.Sv, s.Wv])) & (V[:, 2] < 1.545 + s.J2["Neck"][2] - s.J["Neck"][2]); hid &= (np.linalg.norm(V - s.J2["RightHand"], axis=1) > .30) & (np.linalg.norm(V - s.J2["LeftHand"], axis=1) > .16)
            if k == "shirt": hid |= behind(V, N, s.Wv)
            F = F[~hid[F].all(1)]; u = np.unique(F); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.P[k] = (V[u], m[F], *a); vc = s.P.__dict__.get("vc", {})
            if k in vc: vc[k] = tuple(None if q is None else q[u] for q in vc[k])

    def hair(s, n=900, seed=3, **kw):
        G, r = H.guides(s.b, s.J, n, seed, **kw); w = .0020 + .0034 * r; L = []
        for q, k in zip(G, w): L.append(tube(q, k * np.interp(np.linspace(0, 1, len(q)), [0, .2, .7, 1], [.8, 1, .75, .12]), 5))
        v, F = join(L); s.put("hair", v, F, "#26211e", 0, 0, .62); m = len(v); z = np.repeat(np.array([q[0, 2] for q in G]), [len(q) * 5 for q in G]); x = np.repeat(np.array([abs(q[0, 0]) for q in G]), [len(q) * 5 for q in G]); gr = smoothstep((x - .052) / .02) * smoothstep((1.80 - z) / .05); rr = np.repeat(r, [len(q) * 5 for q in G]); g = np.clip(gr * .9 * (rr > .35) + .5 * (rr > .93), 0, 1); s.P.paint("hair", hexc("#26211e") * (1 - g[:, None]) + hexc("#77716a") * g[:, None])

    def eyes(s):
        for S, q in (("Left", 1), ("Right", -1)):
            c = np.array([.0320 * q, -.1181, 1.7486]); V, F = uvsphere(.01165); V = V + c; s.put("eye" + S, V, F, "#c9c2b6", 0, 0, .15)
            d = (V - c); d /= np.linalg.norm(d, axis=1)[:, None]; k = np.degrees(np.arccos(np.clip(-d[:, 1], -1, 1))); rgb = np.tile(hexc("#978c80"), (len(V), 1)); iris = smoothstep((30 - k) / 3); pup = smoothstep(((13 if q > 0 else 7) - k) / 2.5); rgb = rgb * (1 - iris[:, None]) + hexc("#3d463f") * iris[:, None]; rgb = rgb * (1 - pup[:, None]) + .01 * pup[:, None]; s.P.paint("eye" + S, rgb)


def lerp1(x, a, b, u, v):
    t = np.clip((x - a) / (b - a), 0, 1); return u + (v - u) * t


def uvsphere(r, n=32, m=20):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); ph = np.linspace(.02, np.pi - .02, m); V = np.stack([np.stack([r * np.sin(p) * np.cos(th), -np.full(n, r * np.cos(p)), r * np.sin(p) * np.sin(th)], 1) for p in ph]).reshape(-1, 3); i = np.arange(m * n).reshape(m, n)
    return V, np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)


def button(p, n, r):
    """Domed button seen along n."""
    n = n / np.linalg.norm(n); a = np.cross(n, [.3, .2, 1.0]); a /= np.linalg.norm(a); b = np.cross(n, a); th = np.linspace(0, 2 * np.pi, 20, endpoint=False); c = np.cos(th)[:, None] * a + np.sin(th)[:, None] * b; R = [(.92, 0), (1.0, .10), (1.0, .20), (.90, .27), (.80, .24), (.55, .34), (.15, .40)]; V = np.concatenate([p + c * r * k + n * r * h for k, h in R]); F = []
    for k in range(len(R) - 1):
        i = np.arange(20); j = (i + 1) % 20; F += np.stack([k * 20 + i, k * 20 + j, (k + 1) * 20 + j, (k + 1) * 20 + i], 1).tolist()
    return V, F + [list(range((len(R) - 1) * 20, len(R) * 20))]


def frame_ring(c, a, b, n, wa, wb, r):
    """Rectangular wire frame, for buckles and slides."""
    P = np.array([c + a * x * wa + b * y * wb + n * .0015 * (1 - abs(y)) for x, y in ((-1, -1), (0, -1.03), (1, -1), (1.03, 0), (1, 1), (0, 1.03), (-1, 1), (-1.03, 0))]); Q = resample(np.vstack([P, P[:1]]), 49)[:-1]; return tube(Q, r, 6, True)


def marble(P):
    """Combed endpaper: slate, oxblood, bone, all of it old."""
    x, y = P[:, 0], P[:, 1]; k = y * 190 + 2.6 * np.sin(x * 210 + 2 * np.sin(y * 60)) + 1.4 * np.sin(x * 87 + 1); t = (k / 5) % 1; c = np.array([hexc(q) for q in ("#4a2a22", "#5d5341", "#2f363b", "#6f6550", "#3b2f25")]); i = (t * 5).astype(int) % 5; return c[i] * .85


def anchors(h):
    """Points in space for the numbers on the turnaround."""
    J, T2 = h.J2, f.posed(h.pose)[2]; e, ax, L, A, B = h.armframe; w = lambda *p: h.bookc + h.bookR @ np.array(p); c = lambda k, *p: h.cover[k](np.array([p]))[0]; X, Y, Z = h.bsize; m = lambda k: np.asarray(h.P[k][0]).mean(0); hem = lambda q: h.W[np.argmin(h.W @ q)]
    hole = follow((e + ax * .55 * L + A * .03)[None], h.M)[0]; XB, NB = h.panel("RightBack"); XL, NL = h.panel("LeftFront")
    return dict(boardL=c("L", .15, .20, 0), boardR=c("R", .12, .15, 0), spine=h.spineG[45, 12], brow=J["RightEye"] + [0, -.02, .004], nose=J["Head"] + [0, -.13, .03], ep=m("epauletteRight"), cross=m("cross"), garter=m("garter"), hole=hole, tide=follow((e - ax * .02 + A * .03)[None], h.M)[0], nib=T2["RightIndexDistal"], buckle=m("buckle"), flap=m("flapRight"), knee=J["LeftLowerLeg"], kneeR=J["RightLowerLeg"], lace=m("RightLaces"), laceL=m("LeftLaces"), neck=h.nk, pages=w(X / 2, -.03, 0), chain=m("swag"), glove=J["LeftMiddleProximal"], hem=XL[-3, 6], hemB=h.panel("LeftBack")[0][-3, 6], tail=XB[-4, 5], lacing=m("lacing"), cut=XB[60, -1], cuff=m("cuff"), whip=m("whip"), waist=m("waistcoat"), boot=J["RightFoot"], wrap=w(0, -.02, -Z / 2 - .006), rsleeve=m("rsleeve"), sleeveL=J["LeftLowerArm"])


def build(pose="lucid"):
    h = Hero(pose); t = time.time()
    for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "coat", "collar", "stubs", "book", "hair", "cull"):
        getattr(h, k)(); print("%-10s %.1fs" % (k, time.time() - t), flush=True)
    return h


if __name__ == "__main__":
    pose = sys.argv[1] if len(sys.argv) > 1 else "lucid"; h = build(pose); n = sys.argv[2] if len(sys.argv) > 2 else "hero_" + pose; h.P.save(os.path.join(f.FIG, n + ".npz")); np.savez(os.path.join(f.FIG, n + "_anchors.npz"), **anchors(h))
