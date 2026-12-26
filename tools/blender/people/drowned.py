"""The Tidebound: people the sea gave back. Each keeps the work clothes and the tool he went down with."""
import numpy as np
import figure as f, tailor as T, rig
from hero import *
from sculpt import smoothstep
from person import Person, head_ring


def closed_rings(m, n): i = np.arange(m * n).reshape(m, n); return np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)


def bump(q, c, r): return np.exp(-(((q - c) / r) ** 2).sum(1))


class Drowned(Person):
    def mark(s, V, rgb, glow, rough):
        """Skin like wet china: grey-green, violet where the blood settled, slits under the jaw where the neck has room for them."""
        b, J = s.b, s.J; q = V - J["Head"]; hd = b.bone(("Head", "Jaw", "Neck")) > .4; n = noise(V, .045, 11); vein = np.exp(-(noise(V, .030, 17) / .055) ** 2) * smoothstep((noise(V, .10, 19) + .15) / .4)
        rgb = rgb * (1 + .10 * n)[:, None]; low = smoothstep((n + .9 * noise(V, .11, 5) - .10) / .5) * .50; right = smoothstep(-V[:, 0] / .06) * hd * .35; w = np.clip(low + right, 0, .75)[:, None]; rgb = rgb * (1 - w) + hexc("#4c3557") * w
        rgb = rgb * (1 - .30 * vein[:, None]) + hexc("#33404a") * .30 * vein[:, None]
        for sx in (1, -1): d = (bump(q, [sx * .033, -.10, .045], .017) * hd)[:, None]; rgb = rgb * (1 - .62 * d) + hexc("#2a2430") * .62 * d
        lip = (bump(q, [0, -.125, -.020], [.028, .03, .010]) * hd)[:, None]; rgb = rgb * (1 - .5 * lip) + hexc("#38303c") * .5 * lip
        for S in ("Left", "Right"):  # fingers wrinkled and dark from the tips
            tip = b.bone(tuple(S + k for k in ("Thumb", "Index", "Middle", "Ring", "Little")))[:, None] * .5; rgb = rgb * (1 - tip) + hexc("#4a4752") * tip
        p = V - J["Neck"]; nk = b.bone(("Neck", "Head", "UpperChest", "Shoulder")) > .5; a = np.arctan2(p[:, 0], -p[:, 1]); rough = np.full(len(V), .24)
        for sd in (1, -1):
            for k in range(3):
                z0 = .086 - .021 * k; u = (a * sd - (1.50 - .06 * k)) * .066; h = p[:, 2] - z0 - .55 * u; w = nk * np.exp(-(u / .031) ** 6); V = V + b.N * (w * (-.0085 * np.exp(-(h / .0032) ** 2) + .0046 * np.exp(-((h + .0076) / .0042) ** 2)))[:, None]
                glow = np.maximum(glow, w * np.exp(-(h / .0026) ** 2) * (.42 if sd > 0 else .30)); rd = (w * np.exp(-(h / .0085) ** 2) * .6)[:, None]; rgb = rgb * (1 - rd) + hexc("#5a2f3c") * rd
        return V, np.clip(rgb, 0, 1), glow, rough

    def eyes(s):
        """Boiled white, a thin ring of the Hue where the iris was."""
        super().eyes()
        for S in ("Left", "Right"): V = np.asarray(s.P["eye" + S][0]); c = V.mean(0); fw = s.M["Head"][0] @ np.array([0, -1.0, 0]); k = np.degrees(np.arccos(np.clip((V - c) @ fw / .0116, -1, 1))); rgb = np.tile(hexc("#7f867c"), (len(V), 1)); s.P.paint("eye" + S, rgb, np.exp(-((k - 20) / 7) ** 2) * .5)

    def souwester(s, col, z0=.074, tilt=-13):
        """Oiled hat: crown of six gores, brim short in front and long over the neck."""
        J, b = s.J, s.b; n = 96; th = np.linspace(-np.pi, np.pi, n, endpoint=False); base = head_ring(b, J, z0, th, .006); c = base.mean(0); o = base - c; o[:, 2] = 0; r = np.linalg.norm(o, axis=1); o /= r[:, None]; back = .5 - .5 * np.cos(th); R = []
        reach = .030 + .066 * back ** 1.5; sag = .3 * np.sin(3 * th + .8) + .25 * np.sin(5 * th + 2.1)
        for t in (1.0, .97, .75, .5, .25, .06): R.append(c + o * (r + reach * t)[:, None] + np.stack([0 * th, 0 * th, -(.020 + .048 * back) * t ** 1.3 + .008 * sag * t + .004 - .003 * (t == 1)], 1))
        seam = np.abs(np.sin(3 * th)) ** .35
        for up, k in ((.010, 1.0), (.028, 1.01), (.048, .97), (.066, .87), (.081, .70), (.091, .48), (.097, .24), (.099, .06)): R.append(c + o * (r * k * (.965 + .035 * seam) + .003)[:, None] + np.array([0, .006 * up / .1, up]) + np.array([-.010, 0, -.012]) * (bump(o, [-.7, -.5, 0], .5) * smoothstep(up / .05))[:, None])  # dented on the side he lay on
        R = np.array(R); X = R.reshape(-1, 3); i = np.arange(len(X)).reshape(len(R), n); F = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4); X = np.concatenate([X, [R[-1].mean(0) + [0, 0, .001]]]); top = [(i[-1, k], i[-1, (k + 1) % n], len(X) - 1) for k in range(n)]
        Rt = rig.rot(rig.X, tilt); x = (X - c) @ Rt.T + c; s.P.put("cap", rig.skin(x, np.tile(np.eye(len(b.names))[b.names.index("Head")], (len(x), 1)), s.M, b.names), [*map(tuple, F), *top], col, .0024, 1, .62)

    def rope(s, z, r=.0085, turns=2):
        """An end of mooring line, wound round the coat and tied over the left hip."""
        X = np.asarray(s.P["coat"][0], float); P = []; m = 120
        for k in range(turns):
            for th in np.linspace(0, 2 * np.pi, m, endpoint=False) + .75: zz = z + .021 * (k + (th - .75) / (2 * np.pi)) - .012 * np.cos(th); q = X[(np.abs(X[:, 2] - zz) < .012) & (np.abs(X[:, 0]) < .24)]; c = np.array([0, X[np.abs(X[:, 2] - z) < .012][:, 1].mean()]); d = np.array([np.sin(th), -np.cos(th)]); v = q[:, :2] - c; near = np.abs(v @ [d[1], -d[0]]) < .022; P.append([*(c + d * ((v[near] @ d).max() + r * .7)), zz])
        P = np.array(P)
        for _ in range(6): P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
        k0, k1 = P[0], P[-1]; o = k0 - X[np.abs(X[:, 2] - z) < .012].mean(0); o[2] = 0; o /= np.linalg.norm(o); side = np.cross(o, [0, 0, 1.0]); mid = (k0 + k1) / 2 + o * .010; knot = [mid + side * .020 * np.cos(a) + np.array([0, 0, .019]) * np.sin(a) + o * .007 * np.sin(2 * a) for a in np.linspace(0, 4 * np.pi, 40)]
        hang = lambda w, L, sw: T.resample(spline([mid + o * .006, mid + side * w + o * .012 - [0, 0, .04], mid + side * (w + sw) + o * .022 - [0, 0, L * .6], mid + side * (w + sw * 1.6) + o * .034 - [0, 0, L]], 40), 40); L, low = [], []
        for Q in (P, np.array(knot), hang(.012, .22, .010), hang(-.014, .13, -.012)):
            t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; Q = T.resample(Q, max(40, int(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum() / .0035))); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; a = np.cross(t, [.13, .21, 1.0]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(t, a); u = np.arange(len(Q)) * .0035 / .034 * 2 * np.pi
            low.append(f.tube(T.resample(Q, max(8, len(Q) // 12)), r * 1.02, 6)); L += [f.tube(Q + r * .5 * (np.cos(u + p)[:, None] * a + np.sin(u + p)[:, None] * b), r * .56, 6) for p in (0, 2.094, 4.189)]
        s.P.put("rope", *f.join(L), "#6d6350", 0, 0, .8); s.__dict__.setdefault("light", {})["rope"] = f.join(low)

    def gaff(s, ahead=.66, behind=.26, r=.0145):
        """The boat hook. The palm has closed over the wood and will not open again."""
        J = s.J2; H, kn = J["RightHand"], {k: J["Right" + k + "Proximal"] for k in ("Index", "Middle", "Ring", "Little")}; d = kn["Middle"] - H; d /= np.linalg.norm(d); ax = kn["Index"] - kn["Little"]; ax -= d * (ax @ d); ax /= np.linalg.norm(ax); pal = np.cross(d, ax); tip = J["RightMiddleDistal"] - kn["Middle"]; pal *= np.sign(pal @ (tip - d * (tip @ d))) or 1; ax = -ax  # the hook on the side of the little finger: it trails behind him as he walks and comes round in front when he strikes
        c = (H * .20 + kn["Middle"] * .80) + pal * (r + .013); w = np.linspace(-behind, ahead, 60); Q = c + ax * w[:, None] + pal * (.006 * np.sin(w * 5))[:, None]; s.P.put("gaffpole", *f.tube(Q, r * (1 - .12 * np.linspace(0, 1, 60)) * (1 + .03 * np.sin(np.arange(60) * 1.7)), 14), "#5c4c39", 0, 0, .7)
        e = Q[-1]; dn = -d if d[2] > 0 else d; bend = [e - ax * .10, e, e + ax * .050, e + ax * .088 + dn * .018, e + ax * .100 + dn * .058, e + ax * .076 + dn * .092, e + ax * .034 + dn * .098]; hk = T.resample(spline(bend, 80), 60); rr = np.interp(np.linspace(0, 1, 60), [0, .33, .45, .8, 1], [r * 1.02, r * 1.0, .0085, .0072, .0012]); spike = T.resample(np.array([e + ax * .040, e + ax * .090, e + ax * .150]), 12)
        s.P.put("gaffhook", *f.join([f.tube(hk, rr, 12), f.tube(spike, np.linspace(.0085, .0010, 12), 10), f.tube(np.array([e - ax * .100, e - ax * .092]), r * 1.22, 14), f.tube(np.array([e - ax * .034, e - ax * .026]), r * 1.22, 14)]), "#4b3a30", 0, 0, .55, .8); s.grip = c, ax, pal

    def seaboots(s, top=.40):
        """Rubber boots to the calf, the tops turned down once; the trousers are stuffed in."""
        s.boots(); b2 = s.b
        for S, q in (("Left", 1), ("Right", -1)):
            B = s.body.V if hasattr(s.body, "V") else np.asarray(s.body); leg = B[(b2.bone((S + "LowerLeg", S + "Foot")) > .5)]; Tq = np.asarray(s.P["ptrousers"][0], float); Tq = Tq[Tq[:, 0] * q > 0]; Bt = np.asarray(s.P[S + "Boot"][0], float); C0, R0 = [], []; zs = np.linspace(.105, top, 24)
            for z in zs:
                L = leg[np.abs(leg[:, 2] - z) < .008][:, :2]; c = (L.min(0) + L.max(0)) / 2; r = T.hull_radius(L, c) + .012; bq = Bt[np.abs(Bt[:, 2] - z) < .010][:, :2]; w = smoothstep((z - .27) / .08)
                if z < .15 and len(bq) > 6: r = np.maximum(r, T.hull_radius(bq, c) + .003)
                r = r * (1 - w) + np.maximum(r, T.hull_radius(Tq[np.abs(Tq[:, 2] - z) < .012][:, :2], c) + .0035) * w; C0.append(c); R0.append(r)
            C0, R0 = np.array(C0), np.array(R0)
            for _ in range(4): R0[1:-1] = .25 * R0[:-2] + .5 * R0[1:-1] + .25 * R0[2:]; C0[1:-1] = .25 * C0[:-2] + .5 * C0[1:-1] + .25 * C0[2:]; R0 = .25 * np.roll(R0, 1, 1) + .5 * R0 + .25 * np.roll(R0, -1, 1)
            th = np.asarray(T.TH); ring = lambda c, r, z, dz=0: np.stack([c[0] + r * np.sin(th), c[1] - r * np.cos(th), z + dz * np.cos(th)], 1); X = [ring(C0[i], R0[i] + .0035 * np.sin(z * 150 + 1.2 * np.cos(th)) * np.exp(-((z - .185) / .05) ** 2), z) for i, z in enumerate(zs)]; Y = [ring(C0[-1], R0[-1] + d, top + h) for d, h in ((.0035, .006), (.0075, .002), (.0085, -.016), (.0080, -.036), (.0060, -.040))]
            Y = np.array([X[-1]] + Y)[::-1, ::4]; s.P.put(S + "Top", Y.reshape(-1, 3), closed_rings(*Y.shape[:2]), "#232424", .0020, 1, .4); X = np.array(X)[:, ::4]; s.P.put(S + "Shaft", X.reshape(-1, 3), closed_rings(*X.shape[:2]), "#1b1c1c", .0020, 1, .34)
        for S in ("Left", "Right"): V, F, _c, *r = s.P[S + "Boot"]; s.P[S + "Boot"] = (V, F, "#1b1c1c", *r)
        V, F, *r = s.P["ptrousers"]; s.P["ptrousers"] = (V, [t for t in F if V[list(t), 2].max() > top - .045], *r)

    def age(s, hem):
        """What salt water does to oilskin: black where it stayed wet, a white line for every tide, the right side silted, the hem in rags."""
        V, F, *r = s.P["coat"]; V = np.asarray(V, float).copy(); c = V[V[:, 2] < hem + .2].mean(0); th = np.arctan2(V[:, 0] - c[0], -(V[:, 1] - c[1])); A = np.zeros(len(V))
        for a, w, h in ((-2.5, .10, .13), (-1.7, .16, .10), (-1.15, .07, .17), (-.35, .09, .07), (.5, .12, .05), (1.4, .06, .11), (2.3, .11, .06), (2.95, .08, .14)): d = np.abs(np.angle(np.exp(1j * (th - a)))); A = np.maximum(A, h * np.clip(1 - d / w, 0, 1) ** .8)
        t = np.clip((hem + .24 - V[:, 2]) / .24, 0, 1); arm = np.abs(V[:, 0]) > .30; V[:, 2] += np.where(arm, 0, t ** 2.2 * (A + .012 * np.sin(th * 23) + .010 * np.sin(th * 41 + 1))); s.P["coat"] = (V.astype(np.float32), F, *r)
        z = V[:, 2]; n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = np.tile(hexc(r[0]), (len(V), 1)) * (1 + .16 * n1 + .10 * n2)[:, None]; mix = lambda a, col, w: a * (1 - w[:, None]) + hexc(col) * w[:, None]
        wet = smoothstep((.98 + .10 * n1 - z) / .30); rgb = mix(rgb, "#2f281a", .72 * wet); side = smoothstep((-V[:, 0] + .06 * n1 - .06) / .16); rgb = mix(rgb, "#4c5143", .55 * side)
        for zt, k in ((1.36, .30), (1.17, .42), (.99, .55), (.80, .45)): rgb = mix(rgb, "#b5ab92", k * np.exp(-((z - zt - .022 * n1 - .006 * n2) / .0085) ** 2) * np.clip(.7 + n2, 0, 1)); rgb = mix(rgb, "#2f281a", .22 * smoothstep((zt - z) / .01) * smoothstep((z - zt + .07) / .06))
        crack = np.exp(-(noise(V, .022, 57) / .05) ** 2) * smoothstep((n1 + .1) / .4); rgb = mix(rgb, "#a08a5a", .35 * crack); s.P.paint("coat", np.clip(rgb, 0, 1), None, np.clip(.74 - .20 * wet + .14 * n2 - .16 * crack, .36, .92))

    def shells(s, n=190, seed=4):
        """Barnacles where he lay on the bottom: right shoulder, upper arm and hip, and over the hand on the gaff."""
        g = np.random.default_rng(seed); L = []; X, G = np.asarray(s.P["coat"][0], float), s.P["coat"][1]; N = T.Body(X, np.array([t if len(t) == 4 else (*t, t[-1]) for t in G])).N; mid = np.array([0, X[:, 1].mean()]); out = np.sign(((X[:, :2] - mid) * N[:, :2]).sum(1).mean()); N = N * out; Sh = s.J2["RightUpperArm"]; El = s.J2["RightLowerArm"]
        w = np.exp(-(np.linalg.norm(X - Sh - [-.02, .02, .03], axis=1) / .085) ** 2) + .55 * np.exp(-(np.linalg.norm(X - (Sh * .5 + El * .5) - [-.03, .02, 0], axis=1) / .07) ** 2) + .5 * np.exp(-(np.linalg.norm(X - [X[:, 0].min() * .55, .05, .80], axis=1) / .08) ** 2); clump = smoothstep((noise(X, .040, 8) - .02) / .10); w = w * (N[:, 0] < .1) * clump; crust = smoothstep((w - .05) / .22); vc = s.P.vc["coat"]; s.P.paint("coat", np.clip(vc[0] * (1 - .8 * crust[:, None]) + hexc("#8f8874") * (.8 * crust * (1 + .25 * noise(X, .006, 9)))[:, None], 0, 1), vc[1], np.maximum(vc[2], .9 * crust)); w /= w.sum(); pick = g.choice(len(X), n * 3, False, w); at = [(X[i], N[i], 1.0) for i in pick]
        B, F, *_ = s.P["body"]; B = np.asarray(B, float); M = T.Body(B, np.array([t if len(t) == 4 else (*t, t[-1]) for t in F])).N; H, k = s.J2["RightHand"], s.J2["RightMiddleProximal"]; hand = np.nonzero((np.linalg.norm(B - (H + k) / 2, axis=1) < .055) & (M @ s.grip[2] < -.2))[0]; at += [(B[i], M[i], .62) for i in g.choice(hand, 40, False)]; used = []
        for p, v, q in at:
            r = q * (.0042 + .0135 * g.random() ** 2.2)
            if any(np.linalg.norm(p - u) < .82 * (r + k_) for u, k_ in used): continue
            used.append((p, r)); v = v + g.normal(0, .18, 3); v /= np.linalg.norm(v); a = np.cross(v, [.3, .5, .8]); a /= np.linalg.norm(a); b = np.cross(v, a); m = 9; th = np.linspace(0, 2 * np.pi, m, endpoint=False) + g.random() * 6; rib = 1 + .10 * np.cos(th * 3 + g.random() * 6); h = r * g.uniform(.75, 1.2); R = [p - v * .002 + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * (rib * r * e)[:, None] + v * h * z for e, z in ((1.0, 0), (.78, .55), (.50, 1.0), (.34, .96), (.26, .35))]; i = np.arange(5 * m).reshape(5, m); L.append((np.concatenate(R), [*np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist(), i[-1].tolist()]))
        s.P.put("shells", *f.join(L), "#a59c88", 0, 0, .8); tone = np.repeat(g.uniform(.62, 1.08, len(L)), 45) * np.tile(np.repeat([.62, .86, 1.08, .8, .22], 9), len(L)); s.P.paint("shells", np.clip(hexc("#a59c88") * tone[:, None], 0, 1)); print("shells", len(L))


def dockhand(s):
    s.TR = (.70, .056); s.skin(); s.eyes(); s.shirt(); s.trousers(); s.seaboots(); s.jacket("#74603a", "#3a3222", hem=.56, flare=(lambda a: 0 * a + .07,) * 2, last=-.10, cloth=dict(bend=.45, gsm=.75, bdamp=1.0, frames=50), collar=False, openat=7, ease_above=.046, ease_waist=.044, pad=.007, sleeve_ease=.030, stiff=.7); s.age(.56); s.souwester("#5f4f30")
    s.P["pshirt"] = (*s.P["pshirt"][:2], "#3b4248", *s.P["pshirt"][3:]); s.P.pop("scollar"); V, F, _c, *r = s.P["ptrousers"]; s.P["ptrousers"] = (V, F, "#262b31", *r); s.hair(n=300, seed=21); s.under_cap(z0=.074, tilt=-13, low=.016)
    s.gaff(); s.rope(1.05); s.shells(); s.tuck("ptrousers", "coat"); s.inside("pshirt", low=1.1); s.inside("body", low=1.1); s.hide("pshirt", ["coat"], .035); s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .06)
