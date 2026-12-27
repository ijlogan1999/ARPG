"""The other two classes, for their concept sheets only (not game models).  python classes.py gun zealot

Both stand on the male base body with her bone lengths, so every garment routine of hero.py fits them unchanged.
"""
import sys, os
import numpy as np
import rig, body as BD, figure as f, tailor as T, coat as C, sculpt, designs as DS
from hero import *
Zx, Yx, Xx = rig.Z, rig.Y, rig.X


def make_body(prop, shape=None, mix=(1.0, 1.0, 1.0)):
    D = np.load(os.path.join(T.WORK, "base.npz")); names = [str(n) for n in np.load(os.path.join(T.WORK, "w1.npz"))["names"]]; W = np.load(os.path.join(T.WORK, "w3.npy")).astype(np.float64); V = BD.base_mix(D, *mix); p = BD.proportions()
    for k, v in prop.items():
        for q in ([k] if k in p else ["Left" + k, "Right" + k]): p[q] = v
    M, J, Tn = rig.pose(G=BD.REST, L=BD.RESTL, scale=p); P = rig.skin(V, W, M, names); dz = .014 - P[:, 2].min(); P[:, 2] += dz
    for d in (J, Tn):
        for k in d: d[k] = d[k] + [0, 0, dz]
    if shape: P = shape(sculpt.Mesh(P, D["F"]), J)
    for lv in ("L1", "L2"): i = D[lv]; f.REST[lv] = (T.Body(P[i], D["F" + lv[1]].reshape(-1, 4), np.asarray(W[i]), names, J), J, Tn)
    print("body", P[:, 2].max().round(3), {k: J[k].round(3).tolist() for k in ("Neck", "Head", "LeftUpperArm", "LeftHand", "Hips")})


f.POSES["gun"] = dict(root=(-.022, .0, -.016), G={"Hips": [(Yx, 4), (Zx, -10)], "Spine": [(Yx, -3), (Xx, -2)], "Chest": [(Yx, -3), (Zx, 4)], "UpperChest": [(Zx, 5), (Xx, 2)], "Neck": [(Xx, 10), (Zx, 7)], "Head": [(Xx, 8), (Zx, 12), (Yx, 4)], "LeftShoulder": [(Yx, -5)], "RightShoulder": [(Yx, -4)]},
    arms={"Right": dict(to=(-.395, -.060, 1.000), elbow=(-.7, .7, 0), twist=-4, hand=[("x", 12)]), "Left": dict(to=(.262, -.140, 1.165), elbow=(.95, .35, -.1), twist=30, hand=[("x", 16)])},
    feet={"Left": (.050, -.140, 16), "Right": (-.030, .060, -16)}, hands={"Left": (26, 30, 36, 42, 10), "Right": (16, 24, 34, 40, 10)})
f.POSES["zealot"] = dict(root=(.0, -.030, -.070), G={"Hips": [(Xx, 7), (Zx, 5)], "Spine": [(Xx, 6)], "Chest": [(Xx, 8), (Zx, -2)], "UpperChest": [(Xx, 9), (Zx, -5)], "Neck": [(Xx, 4), (Zx, -4)], "Head": [(Xx, -9), (Zx, -8), (Yx, -3)], "LeftShoulder": [(Zx, -10), (Yx, 3)], "RightShoulder": [(Zx, 10), (Yx, -2)]},
    arms={"Right": dict(to=(-.420, -.200, 1.010), elbow=(-.8, .6, 0), twist=14, hand=[("x", 14)]), "Left": dict(to=(.440, -.170, .985), elbow=(.8, .6, 0), twist=-10, hand=[("x", 10)])},
    feet={"Left": (.130, -.110, 20), "Right": (-.120, .110, -24)}, hands={"Left": (84, 88, 90, 92, 34), "Right": (78, 84, 88, 90, 32)})


def spiral(b, J, S, t0, t1, turns, off=.006, ridge=.0042, n=64, m=90):
    """A strip wound round the forearm: overlapping edges climb with the winding."""
    A, E, H_ = J[S + "UpperArm"], J[S + "LowerArm"], J[S + "Hand"]; sel = b.bone((S + "UpperArm", S + "LowerArm", S + "Hand")) > .4; limb = T.Limb(b, [A, E, H_], sel); ph = np.linspace(0, 2 * np.pi, n + 1)[:-1]; X, U = [], []
    for t in np.linspace(t0, t1, m): k = ((t - t0) / (t1 - t0) * turns + ph / (2 * np.pi) + .06 * np.sin(ph * 2 + t * 30)) % 1; o = off + ridge * np.where(k < .86, k / .86, (1 - k) / .14) + .0012 * np.sin(ph * 5 + t * 70); o = o * min(1, (t - t0) / .012 + .15) ; X.append(limb.p(ph, np.full(n, t), o)); U.append(k)
    X = np.array(X); i = np.arange(m * n).reshape(m, n); F = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4); return X.reshape(-1, 3), F, np.array(U).ravel()


class Man(Hero):
    SK = "#9c7f6b"
    WALK = False; LETGO = ("none",)  # bones that do not touch the coat while it is hung

    def skin(s, keep_z=1.36, fore=("LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")):
        b, J = s.b, s.J; V = b.V.copy(); n = len(V); rgb = np.tile(hexc(s.SK), (n, 1)) * (1 + .07 * noise(V, .05, 1) + .03 * noise(V, .012, 2))[:, None]; glow = np.zeros(n); rough = np.full(n, .5); q = V - J["Head"]
        beard = smoothstep((.020 - q[:, 2]) / .02) * smoothstep((q[:, 2] + .085) / .02) * smoothstep((.02 - q[:, 1]) / .03) * (b.bone(("Head", "Jaw", "Neck")) > .4); rgb = rgb * (1 - .30 * beard[:, None]) + hexc("#4d463f") * .30 * beard[:, None]
        V, rgb, glow, rough = s.mark(V, rgb, glow, rough); arm = b.bone(fore); keep = (b.bone(("Head", "Neck", "Jaw", "Eye", "UpperChest", "Chest", "Shoulder")) > .3) & (V[:, 2] > keep_z) | (arm > .3); F = b.F[keep[b.F].all(1)]; u = np.unique(F); m = np.full(n, -1); m[u] = np.arange(len(u)); X = rig.skin(V, b.W, s.M, b.names)[u]; s.P.put("body", X, m[F], SKIN, 0, 0, .5); s.P.paint("body", np.clip(rgb[u], 0, 1), glow[u] * 9, rough[u])

    def eyes(s):
        for S in ("Left", "Right"):
            c = s.J[S + "Eye"] + [0, .0036, 0]; V, F = uvsphere(.0116); V = V + c; s.put("eye" + S, V, F, "#b8b0a4", 0, 0, .15); d = (V - c) / .0116; k = np.degrees(np.arccos(np.clip(-d[:, 1], -1, 1))); rgb = np.tile(hexc("#8f857a"), (len(V), 1)); ir = smoothstep((30 - k) / 3)[:, None]; rgb = rgb * (1 - ir) + hexc("#33302b") * ir; s.P.paint("eye" + S, rgb)

    def shirt(s):
        super().shirt(); [s.P.pop(k, None) for k in ("rsleeve", "garter")]

    def coat_(s, base, inside, mudc="#4b4134", frames=60, zmud=.42, **kw):
        m2, m1 = s.mannequin("L2"), s.mannequin("L1"); g = C.coat(m2, T.Trunk(m2), s.J, **{**s.COAT, **kw}); D, V = f.drape("h_coat_" + s.pose, g, s.M, [(rig.skin(m1.V, m1.W, s.M, m1.names), m1.F[(m1.bone(s.LETGO) < .4)[m1.F].all(1)], *([m1.V if f.FIT is None else rig.skin(m1.V, m1.W, f.FIT[0], m1.names)] if s.WALK else []))], legs=.15, frames=frames, quality=7); s.g, s.V, s.D = g, V, D; D["F"] = f.outward(D, V, g, s.J2); W, F = f.weld(D, V); s.W, s.F = W, F; s.P.put("coat", W, F, base, .0038, 1, .9); s.P.inside("coat", inside)
        z = W[:, 2]; n1, n2 = noise(W, .22, 41), noise(W, .05, 42); rgb = np.tile(hexc(base), (len(W), 1)) * (1 + .045 * n1 + .03 * n2)[:, None]; b = T.Body(W, F); fade = smoothstep((b.N[:, 2] - .2) / .5) * smoothstep((z - 1.36) / .14); rgb = rgb * (1 + .45 * fade[:, None]); mud = smoothstep((zmud + .12 * n1 + .05 * n2 - z) / .34); rgb = rgb * (1 - .6 * mud[:, None]) + hexc(mudc) * .6 * mud[:, None]; t = T.cKDTree(s.V[D["sew"][:, 0]]); d, _i = t.query(W); seam = np.exp(-(d / .008) ** 2); rgb *= (1 - .25 * seam)[:, None]; s.P.paint("coat", np.clip(rgb, 0, 1))


class Gun(Man):
    """Wedge. The iron cut out of his side was forged into the gun."""
    COAT = dict(d=.0075, hem=two(blades(.30, .40, .17), blades(.36, .44, .15)), flare=two(flat(.060), flat(.060)), sleeve=(1.0, 1.0), overlap=(-.075, -.085), neck_open=.45, vopen=(.018, .018), zbreak=1.165, sweep=(20, 34), folds=(6.5, .006, .030), wide=.030, pad=.012, st=(.246, .012, 1.506), cuff_ease=.030, ease_waist=.012, ease_above=.018, ease_hip=.022, ease_free=.016, sleeve_ease=.024, belt=False, vent=1.02, zk=1.10)

    LOOSE = 1.25; WLONG = .045; WOPEN = (.012, .014)

    def __init__(s): super().__init__("gun")

    def mark(s, V, rgb, glow, rough):  # the blast took the brim, the ear and the cheek on the same side
        q = V - s.J["Head"]; n = noise(V, .02, 7); m = smoothstep((q[:, 0] - .030 - .018 * n) / .02) * smoothstep((.075 + .02 * n - q[:, 2]) / .02) * smoothstep((q[:, 2] + .15 + .03 * n) / .03) * (s.b.bone(("Head", "Jaw", "Neck")) > .4); w = noise(V, .009, 8); rgb = rgb * (1 - .75 * m[:, None]) + (hexc("#8a5548") * (1 + .25 * w)[:, None]) * .75 * m[:, None]; V = V + s.b.N * (m * .0012 * w)[:, None]; return V, rgb, glow, rough * (1 - .4 * m)

    def shape(m, J):
        h = J["Head"]; x, y, z = (m.V - h).T; low = smoothstep((.06 - z) / .1) * smoothstep((z + .10) / .03) * (np.abs(m.V[:, 0]) < .1); m.V[:, 2] -= .008 * low * smoothstep((.05 - z) / .12); [m.inflate(h + [s_ * .052, -.070, .0], .034, -.007, (.9, 1, 1.1)) for s_ in (1, -1)]; return m.V

    def dress(s):
        s.skin(); s.eyes(); s.shirt(); s.boots(); s.trousers(); s.waistcoat(); s.P["trousers"] = (*s.P["trousers"][:2], "#2c2d2e", *s.P["trousers"][3:]); s.P["waistcoat"] = (*s.P["waistcoat"][:2], "#2e2f31", *s.P["waistcoat"][3:]); s.coat_("#4d3b29", "#2b2620"); s.lapels(); [s.P.__setitem__("lapel" + S, (*s.P["lapel" + S][:2], "#46362a", *s.P["lapel" + S][3:])) for S in ("Left", "Right")]; DS.ring_collar(s.P, s.D, s.V, s.g, .085, .055, "#46362a"); s.gear(); s.hat(); s.hair(n=420); s.cull()

    def gear(s):
        P, J, J2 = s.P, s.J, s.J2; b = s.b; tr = T.Trunk(b); th = np.linspace(-np.pi, np.pi, 90, endpoint=False); L = tr.p(th, 1.075 + .030 * np.sin(th), .020); L = follow(L, s.M); s.L, s.oL = band(P, "belt", L, .056, off=.004, th=.005, col="#2c1d15"); L, o = s.L, s.oL
        i = np.argmin(np.linalg.norm(L[:, :2] - [L[:, 0].mean() - .02, L[:, 1].min()], axis=1)); t = np.cross(o[i], [0, 0, 1.0]); P.put("buckle", *frame_ring(L[i] + o[i] * .004, t, np.array([0, 0, 1.0]), o[i], .030, .034, .0034), IRON, 0, 0, .45, .9, 0)
        Lc = []  # cartridges, each one written on before it is loaded
        for k in range(9): j = (i + 9 + k * 3) % len(L); p, n = L[j] + o[j] * .0065, o[j]; Lc.append(tube(np.array([p + [0, 0, -.030], p + [0, 0, .010], p + [0, 0, .022]]), np.array([.0058, .0058, .0035]), 10))
        v, F = join(Lc); P.put("rounds", v, F, BRASS, 0, 0, .35, 1.0)
        # the gun hangs from a stud in a slotted plate on the belt, no holster: it swings up on the pin
        j = np.argmin(np.linalg.norm(L[:, :2] - (J2["Hips"][:2] + [-.118, -.125]), axis=1)); n = o[j]; x = J2["RightLowerLeg"] - J2["RightUpperLeg"]; x = x / np.linalg.norm(x) + [-.05, -.03, 0]; x /= np.linalg.norm(x); z = n - x * (n @ x); z /= np.linalg.norm(z); y = np.cross(z, x); R = np.stack([x, y * (1 if y[1] < 0 else -1), z], 1); c = L[j] + n * .040 + np.array([0, 0, -.020]); at = lambda v: c + np.asarray(v) @ R.T
        P.put("plate", at(box((.085, .034, .006), .003, 2)[0] + [-.004, .0, -.020]), box((.085, .034, .006), .003, 2)[1], BRASS, 0, 0, .45, .9, 0); I = []
        I.append(tube(np.array([[.0, .016, 0], [.44, .016, 0]]), .0115, 8)); I.append(tube(np.array([[.0, -.008, 0], [.30, -.008, 0]]), .0068, 8)); I.append(tube(np.array([[.425, .016, 0], [.44, .016, 0]]), .0135, 8)); I.append((box((.016, .012, .003), .001, 2)[0] + [.428, .032, 0], box((.016, .012, .003), .001, 2)[1])); v, F = box((.105, .058, .024), .006, 3); v = v + [-.048, .004, 0]; I.append((v, F)); v, F = tube(np.array([[-.070, .004, 0], [-.066, .004, 0], [-.020, .004, 0], [-.014, .004, 0]]), np.array([.021, .0245, .0245, .022]), 12); I.append((v, F))
        a = np.linspace(0, 2 * np.pi, 24)[:-1]; I.append(tube(np.stack([-.058 + .024 * np.cos(a), -.038 + .017 * np.sin(a), a * 0], 1), .0026, 6, True)); I.append(tube(spline([[-.056, -.026, 0], [-.058, -.040, 0], [-.050, -.047, 0]], 8), .0026, 6)); v, F = join(I); P.put("gun", at(v), F, "#3a3632", 0, 0, .38, .95, 0)
        q = spline([[-.092, -.004, 0], [-.112, -.030, 0], [-.128, -.070, 0], [-.130, -.110, 0], [-.120, -.128, 0]], 24); v, F = tube(q, np.interp(np.linspace(0, 1, 24), [0, .3, .8, 1], [.017, .0185, .0205, .017]), 14); v = v * [1, 1, .72]; P.put("grip", at(v), F, BONE, 0, 1, .45)
        q = spline([[-.094, .018, 0], [-.106, .038, 0], [-.122, .052, 0], [-.134, .053, 0]], 20); v, F = tube(q, np.interp(np.linspace(0, 1, 20), [0, .6, 1], [.0085, .0065, .0050]), 10); P.put("hammer", at(v), F, "#2a2a26", 0, 0, .35, .6); g = .5 + .5 * noise(v, .016, 5); P.paint("hammer", None, smoothstep((g - .45) / .25) * 3.0)
        # the flank: waistcoat cut open over the wound, laced across it so that he can look at it every evening
        S = T.Body(np.asarray(P["waistcoat"][0], float), np.asarray(P["waistcoat"][1])); 
        S.N = S.N * np.sign((S.N * ((S.V - J2["Chest"]) * [1, 1, 0])).sum(1))[:, None]
        w0 = s.tr.p(np.array([37, 26, 15]) * DEG, np.array([1.285, 1.245, 1.198]), .02); ax = spline(follow(w0, s.M), 26); G, Gd = [], []; u = np.linspace(-1, 1, 9); tg = np.gradient(ax, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; _d, N, _c = S.dist(ax, 12); B = np.cross(N, tg); B /= np.linalg.norm(B, axis=1)[:, None]; k = np.linspace(0, 1, 26); wd = .0125 * np.sin(np.pi * np.clip(k, .01, .99)) ** .7 * (1 + .18 * np.sin(k * 23))
        X = ax[:, None] + B[:, None] * (wd[:, None] * u)[..., None]; X = S.drop(X, .0042); P.put("wound", X.reshape(-1, 3), T.grid_faces(26, 9), "#1d1512", 0, 0, .3); e = np.tile(1 - np.abs(u), 26); P.paint("wound", np.tile(hexc("#2a1512"), (26 * 9, 1)), smoothstep((e - .50) / .4) * 2.6 * np.repeat(np.sin(np.pi * k) ** .5, 9)); Ls = []
        for r in range(26 // 4): i0 = 2 + r * 4; p = X[i0, 0] - B[i0] * .011; q = X[min(i0 + 2, 25), -1] + B[min(i0 + 2, 25)] * .011; m = (X[i0, 4] + X[min(i0 + 2, 25), 4]) / 2; Ls.append(tube(spline(S.drop(np.array([p, m, q]), .0068), 10), .0015, 5))
        v, F = join(Ls); P.put("lace", v, F, THREAD, 0, 0, .7); v = np.asarray(P["waistcoat"][0], float); d = np.min(np.linalg.norm(v[:, None] - ax[::3][None], axis=2), axis=1); st = smoothstep((.055 + .02 * noise(v, .04, 4) - d) / .03); P.paint("waistcoat", hexc("#2e2f31") * (1 - .7 * st[:, None]) + hexc("#1b1310") * .7 * st[:, None])

    def hat(s):
        J0 = s.J["Head"]; n = 96; th = np.linspace(0, 2 * np.pi, n, endpoint=False); r_ = np.random.default_rng(6); jag = np.convolve(np.tile(r_.normal(0, 1, n), 3), np.ones(3) / 3, "same")[n:2 * n]; burn = np.exp(-(((th - 1.15 + np.pi) % (2 * np.pi) - np.pi) / .85) ** 4); prof = [(.0, .222), (.045, .221), (.072, .214), (.086, .196), (.094, .165), (.100, .125), (.104, .100), (.112, .092), (.150, .088), (.190, .085), (.225, .083), (.245, .085)]; X = []
        for r, z in prof:
            k = np.clip((r - .108) / .137, 0, 1); rr = r - k * burn * (.112 + .020 * jag * k); zz = np.full(n, z) + .030 * np.sin(th) ** 2 * k - .012 * np.cos(th) * k - .010 * burn * k * (1 + .6 * jag); 
            if r < .09: x, y = r * np.sin(th), -r * np.cos(th); zz = zz - .030 * np.exp(-(x / .030) ** 2) * smoothstep((.085 - r) / .03) - .012 * np.exp(-((np.abs(x) - .06) / .02) ** 2) * (y < -.02)
            X.append(np.stack([rr * np.sin(th) * .93, -rr * np.cos(th) * 1.08 - .036, zz], 1))
        X = np.array(X); F = []; i = np.arange(len(prof) * n).reshape(-1, n); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); q = X.reshape(-1, 3) @ (rig.rot([1, 0, 0], 7) @ rig.rot([0, 1, 0], -4)).T + J0 + [0, 0, -.004]; s.P.put("hat", bones(s.M, "Head", q), F, "#2b2622", .0034, 1, .92); rad = np.repeat([p[0] for p in prof], n); bb = np.tile(burn, len(prof)) * smoothstep((rad - .10) / .06); rgb = np.tile(hexc("#332c26"), (len(q), 1)) * (1 + .15 * noise(q, .06, 3))[:, None]; s.P.paint("hat", rgb * (1 - .75 * bb[:, None]) + hexc("#17130f") * .75 * bb[:, None]); L = X[6] * [1.012, 1.012, 1]; up = np.array([0, 0, 1.0]); G = np.stack([L, L * [1.0, 1.0, 1] + up * .026 - (L * [1, 1, 0] - [0, -.036, 0]) * .055], 0); q = G.reshape(-1, 3) @ (rig.rot([1, 0, 0], 7) @ rig.rot([0, 1, 0], -4)).T + J0 + [0, 0, -.004]; i = np.arange(2 * n).reshape(2, n); s.P.put("hatband", bones(s.M, "Head", q), np.stack([i[0], np.roll(i[0], -1), np.roll(i[1], -1), i[1]], -1), INK, .002, 0, .8)


class Zealot(Man):
    """Bollard. He gave the collar back and got his breath from somewhere else."""
    SK = "#a08370"
    COAT = dict(d=.0085, hem=two(blades(.80, .88, .84), blades(.86, .90, .84)), flare=two(flat(.02), flat(.02)), sleeve=(.44, .44), overlap=(.105, .080), neck_open=.55, vopen=(.055, .050), zbreak=1.215, sweep=(0, 0), folds=(0, 0, 0), wide=.030, pad=.012, st=(.262, .012, 1.500), cuff_ease=.022, ease_waist=.022, ease_above=.018, ease_hip=.030, ease_free=.022, sleeve_ease=.026, belt=False, vent=1.0, zk=1.0, nl=44)
    SCALE = .955

    LOOSE = 2.1; WLONG = .06; WOPEN = (.02, .02)

    def __init__(s): super().__init__("zealot")

    def shape(m, J):
        h = J["Head"]; V = m.V; z = V[:, 2] - h[2]; hd = smoothstep((z + .06) / .05); V[:, 0] *= 1 + .05 * hd * smoothstep((.06 - z) / .08); m.grab(h + [.0, -.145, .045], .022, (-.007, .004, 0), (.9, 1.3, 1.2)); m.grab(h + [.004, -.140, .066], .016, (.005, .003, 0), (.9, 1.3, 1.0))
        for q in (1, -1): m.grab(h + [q * .034, -.128, .082], .026, (0, -.006, -.003), (1.5, 1, .6)); m.inflate(h + [q * .080, -.004, .030], .020, .003, (1, 1, 1.4))
        return V

    def mark(s, V, rgb, glow, rough):
        b, J = s.b, s.J; q = V - J["Neck"]; nk = b.bone(("Neck", "Head", "UpperChest", "Shoulder")) > .5; sc = H.scalp(b, J) * .55; rgb = rgb * (1 - sc[:, None]) + hexc("#5a524b") * sc[:, None]
        band_ = np.exp(-((q[:, 2] - .030 - .30 * q[:, 1]) / .016) ** 4) * nk * .55; rgb = rgb * (1 - band_[:, None]) + hexc("#c2ab98") * band_[:, None]  # the skin under twenty years of collar never saw the sun
        a = np.arctan2(q[:, 0], -(q[:, 1] - .0))
        for sd in (1, -1):
            for k in range(4):  # slits follow the cord of the neck, where the body has room for them
                z0 = .078 - .0175 * k; u = (a * sd - (1.62 - .05 * k)) * .066; h = q[:, 2] - z0 - .55 * u; w = nk * np.exp(-(u / .027) ** 6); V = V + b.N * (w * (-.0062 * np.exp(-(h / .0026) ** 2) + .0030 * np.exp(-((h + .0062) / .0034) ** 2)))[:, None]; glow = np.maximum(glow, w * np.exp(-(h / .0021) ** 2) * (.42 if sd > 0 else .3)); rd = w * np.exp(-(h / .0075) ** 2) * .5; rgb = rgb * (1 - rd[:, None]) + hexc("#6d3f38") * rd[:, None]
        for S in ("Left", "Right"):  # scarred knuckles
            for k in ("Index", "Middle", "Ring", "Little"): d = np.linalg.norm(V - J[S + k + "Proximal"], axis=1); w = np.exp(-(d / .013) ** 2) * .5; rgb = rgb * (1 - w[:, None]) + hexc("#7a4a40") * w[:, None]
        return V, rgb, glow, rough

    def dress(s):
        s.skin(fore=("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")); s.eyes(); s.shirt(); s.P.pop("scollar", None); s.boots(); s.trousers(); s.waistcoat(); s.P["trousers"] = (*s.P["trousers"][:2], "#33302c", *s.P["trousers"][3:]); [s.P.pop(k, None) for k in ("wbuttons",)]; s.P["waistcoat"] = (*s.P["waistcoat"][:2], "#7d745f", *s.P["waistcoat"][3:]); s.coat_("#2a3037", "#1d2023", zmud=-9); s.lapels(); [s.P.__setitem__("lapel" + S, (*s.P["lapel" + S][:2], "#2a3037", *s.P["lapel" + S][3:])) for S in ("Left", "Right")]; DS.ring_collar(s.P, s.D, s.V, s.g, .078, .062, "#2a3037"); s.gear(); s.cull()

    def gear(s):
        P, b, J = s.P, s.b, s.J
        for S, col in (("Left", OLIVE), ("Right", OLIVE)):  # sleeves shoved up over the elbow
            q = s.g.panels[S + "Sleeve"]["id"]; X = s.V[q[:, :-1]]; m = len(X) - 1; w = 5; ring = X[m - w:m + 1]; c = ring.mean(1, keepdims=True); o = ring - c; o /= np.linalg.norm(o, axis=2, keepdims=True); R = [ring[-1] - o[-1] * .001] + [ring[w - i] + o[w - i] * (.0066 + .0060 * (i / w) ** 1.2) for i in range(w + 1)]; R = np.array(R); n = R.shape[1]; i = np.arange(len(R) * n).reshape(-1, n); P.put("cuff" + S, R.reshape(-1, 3), np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4), "#22272d", .0040, 1, .9)
        # altar linen, torn along the thread, wound from the elbow to the knuckles; the lace edge hangs from the right arm
        for S, turns in (("Left", 8.5), ("Right", 10)):
            X, F, k = spiral(b, J, S, .57, 1.0, turns); s.put("wrap" + S, X, F, "#b5a888", 0, 0, .85); rgb = hexc("#b5a888") * (.80 + .20 * k)[:, None] * (1 + .08 * noise(X, .04, 3))[:, None]; t = np.linspace(0, 1, 90).repeat(64); bl = smoothstep((t + .35 * noise(X, .05, 9) - .72) / .25); P.paint("wrap" + S, rgb * (1 - .6 * bl[:, None]) + hexc("#4d2f25") * .6 * bl[:, None])
            pre = (S + "Hand", S + "Index", S + "Middle", S + "Ring", S + "Little", S + "Thumb"); h = b.bone(pre) > .5; kn = np.mean([J[S + k + "Intermediate"] for k in ("Index", "Middle", "Ring", "Little")], 0); w0 = J[S + "Hand"]; d = kn - w0; Lh = np.linalg.norm(d); d /= Lh; t = (b.V - w0) @ d / Lh; m = h & (t < .93) & (b.bone((S + "Thumb",)) < .55); Fh = b.F[m[b.F].all(1)]; u = np.unique(Fh); mp = np.full(len(m), -1); mp[u] = np.arange(len(u)); x = b.V[u]; ac = np.cross(d, b.N[u]); ph = np.arctan2(b.N[u] @ np.cross(d, [0, 0, 1.0]), b.N[u] @ [0, 0, 1.0]); k = (t[u] * 4.2 + ph / (2 * np.pi)) % 1; off = .0034 + .0034 * np.where(k < .84, k / .84, (1 - k) / .16); s.put("hand" + S, x + b.N[u] * off[:, None], mp[Fh], "#b5a888", 0, 0, .85); rgb = hexc("#b5a888") * (.78 + .22 * k)[:, None]; bl = smoothstep((t[u] - .55 + .3 * noise(x, .03, 5)) / .3); P.paint("hand" + S, rgb * (1 - .65 * bl[:, None]) + hexc("#4d2f25") * .65 * bl[:, None])
        E, H_ = s.J2["RightLowerArm"], s.J2["RightHand"]; p0 = E * .35 + H_ * .65; nu, nv = 14, 34; u, v = np.meshgrid(np.linspace(-.5, .5, nu), np.linspace(0, 1, nv)); X = np.stack([p0[0] - .030 + .050 * u + .012 * np.sin(v * 5) * v, p0[1] + .045 + .030 * u + .020 * np.sin(v * 7 + u * 4) * v, p0[2] - .035 - .40 * v - .05 * u * v], -1); mask = np.ones((nv - 1, nu - 1), bool); mask[-9:-1:2, 1::3] = False; mask[-8:-1:2, 2::3] = False; mask[-1, ::2] = False; P.put("lacehem", X.reshape(-1, 3), T.grid_faces(nv, nu, mask), "#b9ad92", .0008, 1, .85)
        # chain of the sanctuary lamp round the left fist. He put the lamp out himself
        W, K = s.J2["LeftHand"], np.mean([s.J2["Left" + k + "Proximal"] for k in ("Index", "Middle", "Ring", "Little")], 0); B1 = f.posed("zealot")[0]; ax = (K - W) / np.linalg.norm(K - W); L = np.linalg.norm(K - W); a = np.cross(ax, [0, 0, 1.0]); a /= np.linalg.norm(a); b2 = np.cross(ax, a); pts = []
        for th in np.linspace(0, 2 * np.pi * 3.2, 150): c = W + ax * L * (.18 + .85 * th / (2 * np.pi * 3.2)); d = np.cos(th) * a + np.sin(th) * b2; m = B1.V[(np.abs((B1.V - c) @ ax) < .012) & (np.linalg.norm(B1.V - c, axis=1) < .10)] - c; r = np.quantile((m @ d), .985) if len(m) else .05; pts.append(c + d * (max(r, .02) + .0105))
        pts = np.array(pts); 
        for _ in range(3): pts[1:-1] = .25 * pts[:-2] + .5 * pts[1:-1] + .25 * pts[2:]
        e = pts[-1]; tail_ = spline([e, e + [.012, -.010, -.05], e + [.016, -.004, -.16], e + [.010, .004, -.30]], 30); v, F = join([chain(pts, .034, .0042), chain(tail_, .034, .0042)]); P.put("fistchain", v, F, "#5b4636", 0, 0, .5, .9)
        X, N = s.panel("LeftFront"); z = s.g.panels["LeftFront"]["X"][:, 0, 2]; Lb = []
        for zz in (1.180, 1.060, .950):
            for arc in (.036, .175): r = np.interp(-zz, -z, np.arange(len(z))); p, q = s.on(X, N, r, arc, .0025), s.on(X, N, r, arc, .02); n = (q - p) / np.linalg.norm(q - p); Lb.append(button(p, n, .0165))
        v, F = join(Lb); P.put("buttons", v, F, "#17150f", 0, 0, .4)


SPEC = {"gun": (Gun, {"Hips": (1.0, 1, 1.0), "Spine": (.98, 1.03, .96), "Chest": (1.02, 1.03, 1.0), "UpperChest": (1.10, 1.03, 1.02), "Neck": (1.0, 1.18, 1.0), "Shoulder": (1.0, 1.13, 1.0), "UpperArm": (.94, 1.12, .94), "LowerArm": (.92, 1.14, .92), "UpperLeg": (.86, 1.13, .88), "LowerLeg": (.84, 1.14, .84)}),
        "zealot": (Zealot, {"Hips": (1.18, 1, 1.20), "Spine": (1.22, 1.03, 1.28), "Chest": (1.24, 1.03, 1.26), "UpperChest": (1.24, 1.03, 1.22), "Neck": (1.24, 1.0, 1.24), "Head": (1.03, 1.0, 1.02), "Shoulder": (1.1, 1.20, 1.1), "UpperArm": (1.28, 1.05, 1.28), "LowerArm": (1.36, 1.05, 1.36), "Hand": (1.26, 1.12, 1.26), "UpperLeg": (1.10, 1.10, 1.10), "LowerLeg": (1.06, 1.10, 1.06)})}
if __name__ == "__main__":
    for n in sys.argv[1:]:
        K, prop = SPEC[n]; make_body(prop, K.shape); h = K(); h.dress(); k = getattr(h, "SCALE", 1.0)
        if k != 1: 
            for q in h.P: v, *a = h.P[q]; h.P[q] = (np.asarray(v) * np.float32(k), *a)
        h.P.save(os.path.join(f.FIG, "c_" + n + ".npz")); print(n, len(h.P), flush=True)
