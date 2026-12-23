"""Fraying and lost, built from the same parts as the lucid model.  python stages.py fray lost"""
import sys, os
import numpy as np
import figure as f, tailor as T, coat as C, rig
import hero as Hm
from hero import *
Zx, Yx, Xx = rig.Z, rig.Y, rig.X
f.POSES["fray"] = dict(root=(-.035, -.045, -.055), G={"Hips": [(Xx, 6), (Yx, -5), (Zx, 10)], "Spine": [(Xx, 7), (Yx, -5)], "Chest": [(Xx, 7), (Yx, -6), (Zx, 7)], "UpperChest": [(Xx, 6), (Yx, -4), (Zx, 9)], "Neck": [(Xx, 10), (Yx, 6), (Zx, -8)], "Head": [(Xx, 4), (Yx, 13), (Zx, -14)], "LeftShoulder": [(Yx, 9)], "RightShoulder": [(Yx, 7), (Zx, 10)]},
    arms={"Right": dict(to=(-.335, -.560, 1.075), elbow=(-.55, .3, -.75), twist=28, hand=[("x", -22)]), "Left": dict(to=(.330, .080, 1.000), elbow=(.5, .85, 0), twist=-6, hand=[("x", 10)])},
    feet={"Left": (.030, .150, 14), "Right": (-.055, -.190, -12), "LeftPitch": 0}, hands={"Left": (34, 38, 42, 46, 16), "Right": (-8, 4, 10, 20, -8)})
f.POSES["lost"] = dict(root=(.0, .010, .062), G={"Hips": [(Xx, -5), (Zx, 4)], "Spine": [(Xx, -9), (Yx, 3)], "Chest": [(Xx, -11), (Yx, 4)], "UpperChest": [(Xx, -9), (Yx, 3)], "Neck": [(Xx, 2), (Yx, -9)], "Head": [(Xx, 8), (Yx, -16), (Zx, 12)], "LeftShoulder": [(Yx, -10)], "RightShoulder": [(Yx, 14)]},
    arms={"Right": dict(to=(-.640, -.120, 1.640), elbow=(-.2, .6, -.7), twist=10, hand=[("x", 26)]), "Left": dict(to=(.480, -.130, 1.480), elbow=(.3, .7, -.7), twist=-10, hand=[("x", 62)])},
    feet={"Left": (-.030, .015, 4), "Right": (.028, -.020, -5), "LeftLift": .098, "RightLift": .105, "LeftPitch": 52, "RightPitch": 56}, hands={"Left": (22, 28, 34, 40, 12), "Right": (14, 10, 22, 30, 4)})


class Fray(Hero):
    HOLES = ((.66, .42, .066, .0200, 12), (.36, .02, .048, .0165, -12), (.55, -1.15, .036, .0125, 8), (.24, 1.15, .024, .0095, 20), (.84, -.35, .021, .0085, 0)); WRITE = .8; CORDS = 3; STRAPS = ("Left",)

    def __init__(s, pose="fray"): super().__init__(pose)

    def collar(s): super().collar(open_=(34, 66), rise=(15, -20))

    def book(s):
        super().book(size=(.232, .300, .104), tilt=13); r = np.random.default_rng(9); L = []; w = lambda p: s.bookc + np.asarray(p) @ s.bookR.T; X, Y, Z = s.bsize
        for k in range(9):  # leaves have worked themselves loose
            y0 = r.uniform(-.45, .1) * Y; h, wd, z0 = r.uniform(.10, .17), r.uniform(.05, .10), r.uniform(-.4, .4) * Z; u, v = np.meshgrid(np.linspace(0, 1, 6), np.linspace(0, 1, 9)); a = r.uniform(-.5, .5); P = np.stack([X / 2 - .02 + wd * u, y0 + h * v - .06 * u ** 2 * r.uniform(.3, 1.4), z0 + wd * a * u ** 2 + .008 * np.sin(v * 5 + k)], -1); L.append((P.reshape(-1, 3), T.grid_faces(9, 6).tolist()))
        v, F = join(L); s.P.put("loose", w(v), np.array(F), BONE, .0005, 1, .9)


class Lost(Hero):
    HOLES = ((.30, .30, .030, .011, 10), (.62, .1, .036, .013, -8)); WRITE = 1.0; CORDS = 0
    COAT = dict(Hero.COAT, belt=False, split=1.44, spread=66, flare=two(flat(.30), flat(.26)), hem=two(blades(.26, .30, .20), blades(.90, .52, .26, .8)), sweep=(40, 20), overlap=(-.035, -.045), folds=(6.5, .010, .050), ease_free=.022)
    K = (1.42, .52, 74)  # the forearm grows by this factor, bends again at this fraction, by this angle

    def __init__(s, pose="lost"): super().__init__(pose)

    def second(s, X):
        """Second elbow: the forearm is longer than it should be and has learned to bend once more."""
        E, W = s.J2["RightLowerArm"], s.J2["RightHand"]; ax = W - E; L = np.linalg.norm(ax); ax /= L; k, fb, an = s.K; q = X - E; t = q @ ax; lat = q - t[:, None] * ax; t2 = np.where(t < 0, t, np.where(t < L, t * k, L * k + t - L)); S = L * k; sb = S * fb
        n = np.cross(ax, np.array([.25, -.75, -.55])); n /= np.linalg.norm(n); ss = np.linspace(0, S + .3, 400); th = an * DEG * smoothstep((ss - sb) / .055 + .5); D = np.stack([ax * np.cos(a) + np.cross(n, ax) * np.sin(a) for a in th]); P = E + np.vstack([[0, 0, 0], np.cumsum((D[1:] + D[:-1]) / 2 * (ss[1] - ss[0]), 0)]); a = np.interp(t2, ss, th); c = np.stack([np.interp(t2, ss, P[:, i]) for i in range(3)], 1)
        g = 1 + .34 * np.exp(-((t2 - sb + .058) / .032) ** 2) + .24 * np.exp(-((t2 - sb - .060) / .034) ** 2) - .10 * np.exp(-((t2 - sb) / .016) ** 2); rot = lambda v, a: v * np.cos(a)[:, None] + np.cross(n, v) * np.sin(a)[:, None] + n * (v @ n)[:, None] * (1 - np.cos(a))[:, None]; Y = c + rot(lat, a) * g[:, None]; return np.where((t > 0)[:, None], Y, X)

    def skin(s):
        super().skin(); b = s.b; V, F, *a = s.P["body"]; w = np.linalg.norm(V - s.J2["RightLowerArm"], axis=1); E, W = s.J2["RightLowerArm"], s.J2["RightHand"]; m = V[:, 0] < -.30 if False else ((V - E) @ (W - E) > 0) & (np.linalg.norm(V - (E + W) / 2, axis=1) < .42) & (V[:, 0] < s.J2["RightUpperArm"][0]); X = V.copy(); X[m] = s.second(V[m].astype(float)); s.P["body"] = (X.astype(np.float32), F, *a)
        for k in ("tendons", "armstitch"): v, F, *a = s.P[k]; s.P[k] = (s.second(np.asarray(v, float)).astype(np.float32), F, *a)
        # the skin opens in leaves along the ulna, like a book whose spine is the bone
        e, ax, L, A, B = s.armframe; Lv, G = [], []; r = np.random.default_rng(5); base = -A * .55 + B * -.83 if False else A * -.35 + B * .94
        base /= np.linalg.norm(base); side = np.cross(ax, base)
        for k, an in enumerate(np.linspace(-62, 62, 11)):
            d = base * np.cos(an * DEG) + side * np.sin(an * DEG); nu, nv = 9, 34; v = np.linspace(.10, .92, nv); wd = (.105 - .035 * abs(an) / 62) * (np.sin(np.pi * np.clip((v - .10) / .82, 0, 1)) ** .35) * (1 + .10 * np.sin(v * r.uniform(12, 25) + k)); u = np.linspace(0, 1, nu); cu = r.uniform(-.25, .25); P = e + ax * (L * v)[:, None, None] + base * .012 + d * (wd[:, None] * u)[..., None] + np.cross(ax, d) * (cu * wd[:, None] * u ** 2 + .004 * np.sin(v * 20 + k)[:, None] * u)[..., None]; Lv.append((s.second(follow(P.reshape(-1, 3), s.M)), T.grid_faces(nv, nu).tolist())); G.append(np.tile(smoothstep((.22 - u) / .2), nv))
        v, F = join(Lv); G = np.concatenate(G); s.P.put("leaves", v, np.array(F), VELLUM, .0005, 0, .6); ph = np.tile(np.linspace(0, 1, 9), len(v) // 9); tt = np.repeat(np.tile(np.arange(34), 11), 9); ln = ((ph * 9) % 1 < .5) * (np.sin(tt * 1.7 + np.floor(ph * 9) * 2.1) > -.4) * (ph > .15) * (ph < .92); s.P.paint("leaves", hexc(VELLUM) * (1 - .55 * ln[:, None]) * (1 - .1 * noise(v, .04, 3))[:, None], G * 5.0)

    def belt(s): s.L = s.oL = None

    def buttons(s): pass

    def flaps(s): pass

    def back(s):
        """The lace has pulled out of one side; the cords stand like ribs."""
        L = []; r = np.random.default_rng(2)
        for S, q in (("LeftBack", 1), ("RightBack", -1)):
            X, N = s.panel(S); z = s.g.panels[S]["X"][:, 0, 2]
            for zz in np.linspace(1.46, 1.235, 4): k = np.interp(-zz, -z, np.arange(len(z))); p = np.array([s.on(X, N, k, a, .002) for a in np.linspace(.07, .004, 8)]); e_ = p[-1] - p[-2]; e_ /= np.linalg.norm(e_); p = np.vstack([p, p[-1] + e_ * .03 + [0, .004, .006], p[-1] + e_ * .055 + [0, .012, .02]]); L.append(tube(p, .0068 * np.interp(np.linspace(0, 1, 10), [0, .15, .8, 1], [.3, 1, .8, .3]), 8))
        v, F = join(L); s.P.put("bands", v, F, WOOL, 0, 0, .9); X, N = s.panel("LeftBack"); z = s.g.panels["LeftBack"]["X"][:, 0, 2]; k = np.interp(-1.40, -z, np.arange(len(z))); p = s.on(X, N, k, .02, .004); s.P.put("lacing", *tube(spline([p, p + [.05, .06, -.03], p + [-.03, .14, .06], p + [.10, .22, .10], p + [.02, .30, .24]], 60), .0021, 6), THREAD, 0, 0, .7)

    def collar(s): super().collar(open_=(-4, 6), rise=(10, 6), lean=12)

    def book(s):
        """The folio floats, open, and the chain that held it now holds her."""
        c = np.array([.640, -.190, 1.760]); R = rig.rot([0, 1, 0], -20) @ rig.rot([0, 0, 1], 14) @ rig.rot([1, 0, 0], 62); w = lambda p: c + np.asarray(p) @ R.T; X, Y = .225, .300; Lp, G, Lw = [], [], []; r = np.random.default_rng(3)
        for q in (1, -1):
            for k, a in enumerate(np.linspace(8, 74, 15)):  # sheets fan out from the spine: x across, y along the spine, z up
                u, v = np.meshgrid(np.linspace(0, 1, 14), np.linspace(-.5, .5, 12)); an = (a + 10 * np.sin(np.pi * u) - 26 * u ** 2 * (k < 9) + r.uniform(-1.5, 1.5)) * DEG; dx = np.cumsum(np.cos(an), 1) / 14 * X; dz = np.cumsum(np.sin(an), 1) / 14 * X; P = np.stack([q * dx, v * Y, dz * .75 + .004 * np.sin(v * 9 + k)], -1); Lp.append((P.reshape(-1, 3), T.grid_faces(12, 14).tolist())); G.append((smoothstep((.16 - u) / .15) * (k > 8)).ravel())
            u, v = np.meshgrid(np.linspace(0, 1.08, 16), np.linspace(-.56, .56, 16)); Lw.append((np.stack([q * X * u, v * Y, -.010 - .035 * u ** 2 + .012 * np.sin(v * 7 + q) * u - .05 * np.maximum(np.abs(v) - .45, 0) * 4 * u], -1).reshape(-1, 3), T.grid_faces(16, 16).tolist()))
        v, F = join(Lp); s.P.put("pages", w(v), np.array(F), BONE, .0005, 0, .9); s.P.paint("pages", np.tile(hexc(BONE), (len(v), 1)) * (.86 + .1 * noise(v, .05, 2))[:, None], np.concatenate(G) * 2.2); v, F = join(Lw); s.P.put("wrap", w(v), np.array(F), WOOL, .0036, 1, .9)
        L = []
        for k in range(9):  # leaves that have left
            t = k / 8; p = c + np.array([-.10 - .42 * t + .06 * np.sin(k * 2.1), .04 + .22 * np.sin(k * 1.3), .26 + .16 * np.sin(np.pi * t) + .05 * np.cos(k * 3)]); Q = rig.rot(r.normal(size=3), r.uniform(20, 160)); u, v = np.meshgrid(np.linspace(-.5, .5, 7), np.linspace(-.5, .5, 9)); sc = .8 - .3 * t; P = np.stack([u * .16 * sc, v * .23 * sc, .035 * np.sin(u * 4 + v * 3)], -1).reshape(-1, 3) @ Q.T + p; L.append((P, T.grid_faces(9, 7).tolist()))
        v, F = join(L); s.P.put("loose", v, np.array(F), BONE, .0005, 1, .9)
        W, H_ = s.J2["LeftHand"], s.J2["LeftLowerArm"]; ax = (W - H_) / np.linalg.norm(W - H_); a = np.cross(ax, [0, 0, 1.0]); a /= np.linalg.norm(a); b2 = np.cross(ax, a); Lc = []
        for o in (-.032, -.050): th = np.linspace(0, 2 * np.pi, 50); Lc.append(chain(W + ax * o + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b2) * .036, .026, .0030))
        s0 = W - ax * .032 + b2 * .038 * np.sign(b2[2]); Lc.append(chain(resample(spline([s0, (s0 + w([-.02, -.16, -.02])) / 2 + [0, 0, -.012], w([-.02, -.16, -.02])], 40), 60), .028, .0032))
        for y in (-.09, .09): Lc.append(chain(resample(spline([w([-.24, y, -.05]), w([-.12, y, -.03]), w([0, y, -.018]), w([.12, y, -.03]), w([.24, y, -.05]), w([.29, y * 1.1, -.16])], 60), 80), .028, .0031))
        v, F = join(Lc); s.P.put("bookchain", v, F, IRON, 0, 0, .4, .9); s.bookc, s.bookR, s.bsize, s.nk = c, R, (X, Y, .08), W

    def coat(s): super().coat(frames=34)


SIM = {"lost": dict(gravity=.18, air=.6)}
if __name__ == "__main__":
    for n in sys.argv[1:]:
        h = {"fray": Fray, "lost": Lost}[n](); od = f.drape
        def dr(name, g, M, col, **kw):
            if name.startswith("h_coat"): kw.update(SIM.get(n, {}))
            return od(name, g, M, col, **kw)
        f.drape = dr
        for k in ("skin", "eyes", "shirt", "boots", "trousers", "waistcoat", "coat", "collar", "stubs", "book", "hair", "cull"): getattr(h, k)()
        f.drape = od; h.P.save(os.path.join(f.FIG, f"hero_{n}.npz")); print(n, len(h.P), flush=True)
