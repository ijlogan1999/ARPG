"""The Orchard-Father in two shapes, the Brine Spitter and the scarecrow.

python person.py enemy_mini_orchard_father   (recipes at the end)"""
import numpy as np
import foes as Fo
from foes import *


def out_(F, P):
    """Turns the faces of a front sheet towards the viewer in front."""
    q = P[F[:, :3]]; return F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else F[:, ::-1]


def shade(s, k, *layers, base=None, rough=None):
    """layers: (colour, weight per point) laid over the part's own colour."""
    V = np.asarray(s.P[k][0], float); vc = s.P.vc.get(k); rgb = np.tile(hexc(base or s.P[k][2]), (len(V), 1)) if base or not vc or vc[0] is None else vc[0]
    for col, w in layers: rgb = mix(rgb, col, np.clip(w(V), 0, 1))
    s.P.paint(k, np.clip(rgb, 0, 1), None, None if rough is None else np.full(len(V), rough))


def lathe(o, up, a, b, prof, n=24): t = np.linspace(0, 2 * np.pi, n, endpoint=False); R = np.array([[o + up * h + r * (a * np.cos(q) + b * np.sin(q)) for q in t] for r, h in prof]); return R.reshape(-1, 3), closed_rings(len(prof), n)


def ring(o, a, b, r, w, n=26, k=7): return f.tube(np.array([o + a * r * np.cos(t) + b * r * np.sin(t) for t in np.linspace(0, 2 * np.pi, n)]), w, k)


def frame(d): d = d / np.linalg.norm(d); a = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0]); a /= np.linalg.norm(a); return d, a, np.cross(d, a)


class Jonas(Foe):
    """A farmer and a father. The well is in him now: it shines, and what he planted grows out of him."""
    def shape(s, m, J):
        super().shape(m, J); h = J["Hips"]; m.inflate(h + [0, -.09, .11], .27, .125, (1, 1, 1.1)); [m.inflate(h + [sx * .12, -.02, .10], .19, .038, (1, 1, 1.1)) for sx in (1, -1)]; return m.V

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); J, b = s.J, s.b; n = noise(V, .05, 7); rgb = rgb * .55 + hexc("#8f8877") * .45 * (1 + .08 * n)[:, None]
        for S in ("Left", "Right"):  # light in the flesh of the forearm, two bones dark against it
            a, h = J[S + "LowerArm"], J[S + "Hand"]; u, e, g = frame(h - a); k = V - a; t = (k @ u) / np.linalg.norm(h - a); on = (b.bone((S + "LowerArm", S + "Hand")) > .4) * smoothstep((t - .18) / .15) * smoothstep((1.10 - t) / .15); c = k @ e; bones = np.maximum(np.exp(-((c - .013) / .0062) ** 2), np.exp(-((c + .013) / .0062) ** 2)); L = on * (1 - .95 * bones) * np.clip(.75 + .35 * n, 0, 1) * smoothstep((.036 - np.abs(c)) / .014); rgb = mix(rgb, "#a99b86", .5 * L); rgb = mix(rgb, "#3a2f33", .60 * bones * on); glow = np.maximum(glow, .12 * L)
        q = V - J["Head"]; nk = b.bone(("Neck", "UpperChest", "Jaw", "Head")) > .4; z = q[:, 2]; col = np.exp(-((z + .125) / .040) ** 2) * nk * (q[:, 1] < -.01); pipe = np.exp(-((np.abs(q[:, 0]) - .006) / .006) ** 2); vein = np.exp(-(noise(V, .022, 19) / .10) ** 2); glow = np.maximum(glow, .11 * col * (1 - .8 * pipe) * (.35 + .65 * vein)); rgb = mix(rgb, "#4a3a3a", .45 * col * pipe)
        for sx in (1, -1): rgb = mix(rgb, "#5b4a44", .55 * bump(q, [sx * .034, -.10, .040], [.018, .03, .010]) * (b.bone(("Head", "Jaw")) > .4))
        return V, np.clip(rgb, 0, 1), glow, rough

    def bib(s, col="#3b4650", top=1.355, lo=1.045):
        """Overalls: trousers up to the ribs, a square of the same cloth on the chest, two straps over the shoulders."""
        X = np.concatenate([np.asarray(s.P[k][0], float) for k in ("pshirt", "ptrousers")]); X = X[np.abs(X[:, 0]) < .20]; n, m = 70, 41; G = []
        for z in np.linspace(top, lo, n):
            w = np.interp(z, [min(lo, 1.10), 1.13, 1.22, top], [.180, .165, .122, .108]); x = np.linspace(-w, w, m); q = X[np.abs(X[:, 2] - z) < .012]; y = np.array([q[k][:, 1].min() if (k := np.abs(q[:, 0] - a) < .016).any() else np.nan for a in x]); ok = np.isfinite(y); G.append(np.stack([x, np.interp(x, x[ok], y[ok]) - .009, np.full(m, z)], 1))
        G = np.array(G)
        for _ in range(16): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]; G[:, 1:-1] = .25 * G[:, :-2] + .5 * G[:, 1:-1] + .25 * G[:, 2:]
        P = G.reshape(-1, 3); s.P.put("apron", P, out_(T.grid_faces(n, m), P), col, .0026, 1, .9); s.V = X; s.band("aband", 1.122, col, h=.017, bow=False); B, Fb, *r_ = s.P["aband"]; B = np.asarray(B, float); c_ = np.array([0, (B[:, 1].min() + B[:, 1].max()) / 2]); q_ = B[:, :2] - c_; B[:, :2] -= q_ / np.linalg.norm(q_, axis=1, keepdims=True) * .0085; s.P["aband"] = (B, Fb, *r_)
        v, F = s.over(.083, top - .030, .030, .010, 110, 5, ("pshirt",), meet=.058); s.P.put("bib", v, F, col, .0026, 1, .9); L = []
        for sx in (1, -1): q = v[(np.abs(v[:, 0] - sx * .083) < .012) & (np.abs(v[:, 2] - top + .022) < .014)]; o = np.array([sx * .083, q[:, 1].min() - .002, top - .022]); L.append(lathe(o, np.array([0, -1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), [(.011, 0), (.012, .002), (.010, .0045), (.001, .005)], 14))
        s.P.put("buttons", *f.join(L), "#6f5c34", 0, 0, .45, .9); p = P[(np.abs(P[:, 0]) < .075) & (np.abs(P[:, 2] - 1.265) < .045)]
        seam = lambda V: np.exp(-((np.abs(V[:, 0]) - .070) / .0022) ** 2) * (np.abs(V[:, 2] - 1.262) < .045) + np.exp(-((V[:, 2] - 1.307) / .0025) ** 2) * (np.abs(V[:, 0]) < .072) + np.exp(-((V[:, 2] - 1.217) / .0022) ** 2) * (np.abs(V[:, 0]) < .072) + np.exp(-((V[:, 2] - top + .008) / .002) ** 2)
        for k in ("apron", "bib", "aband", "ptrousers"): shade(s, k, ("#5d6468", lambda V: .20 * smoothstep((noise(V, .10, 41) + .5 * noise(V, .025, 42)) / .8)), ("#2c2a22", lambda V: .23 * smoothstep((noise(V, .14, 43) - .15) / .5)), *([("#20262b", seam)] if k == "apron" else []), base=col)
        s.dirt("ptrousers", "#4a3d2c", .10, .42, .5)

    def rolled(s, at=.16):
        """Sleeves rolled up over the elbow."""
        V, F, *r = s.P["pshirt"]; X = np.asarray(V, float); gone = np.zeros(len(X), bool); L = []; J = s.J2
        for S in ("Left", "Right"):
            a, h = J[S + "LowerArm"], J[S + "Hand"]; l = np.linalg.norm(h - a); u, e, g = frame(h - a); k = X - a; t = k @ u / l; rad = np.linalg.norm(k - (k @ u)[:, None] * u, axis=1); near = (rad < .14) & (X[:, 0] * (1 if S == "Left" else -1) > .16); gone |= near & (t > at)
            for d, w, x in ((.0, .0115, .004), (.055, .0100, .000)):
                q = k[near & (np.abs(t - at + d) < .07)]; an = np.arctan2(q @ g, q @ e); c = np.array([(q @ e).mean(), (q @ g).mean()]); th = np.linspace(-np.pi, np.pi, 25)[:-1]; R = np.array([np.linalg.norm(q[np.abs(np.angle(np.exp(1j * (an - v)))) < .4] @ np.stack([e, g], 1), axis=1).mean() if (np.abs(np.angle(np.exp(1j * (an - v)))) < .4).any() else np.nan for v in th]); R = np.where(np.isfinite(R), R, np.nanmean(R)); R = (np.roll(R, 1) + R + np.roll(R, -1)) / 3 + x; P = a + u * (l * (at - d)) + (e * np.cos(th)[:, None] + g * np.sin(th)[:, None]) * R[:, None] + u * (.004 * np.sin(th * 3))[:, None]; L.append(f.tube(np.concatenate([P, P[:1]]), w, 8))
        s.P["pshirt"] = (V, [t for t in F if not gone[list(t)].all()], *r); s.tied = dict(s.__dict__.get("tied", {}))
        for S, two in (("Left", L[:2]), ("Right", L[2:])): s.P.put("rolls" + S, *f.join(two), s.P["pshirt"][2], 0, 0, .9); s.tied["rolls" + S] = {S + "UpperArm": .5, S + "LowerArm": .5}  # by the nearest skin its inner side went with the trunk: a spike under the raised arm

    def straw(s):
        s.hat_("#8c7552", [(.105, -.026), (.098, -.022), (.070, -.012), (.036, -.004), (.006, .002), (.002, .010), (.001, .040), (-.003, .074), (-.012, .092), (-.034, .100), (-.070, .098)], lift=.076, back=.010, up=.014)
        c = s.J2["Head"]; braid = lambda V: .5 + .5 * np.sin(np.hypot(V[:, 0] - c[0], V[:, 1] - c[1]) * 620 + V[:, 2] * 420); shade(s, "hat", ("#5d4c2c", lambda V: .55 * braid(V) ** 2), ("#4a3d28", lambda V: .5 * smoothstep((noise(V, .05, 3) - .1) / .5)), ("#a8926a", lambda V: .3 * smoothstep((noise(V, .03, 8) - .2) / .4)))

    def fork(s):
        c, ax, pal, d = s.fist("Right", .017); w = np.linspace(-.80, .72, 70); Q = c + ax * w[:, None] + pal * (.006 * np.sin(w * 5))[:, None]; s.P.put("pole_R", *f.tube(Q, .0165 * (1 + .03 * np.sin(np.arange(70) * 1.3)), 12), "#5a4730", 0, 0, .75); e = Q[-1]; L = [f.tube(np.array([e - ax * .10, e + ax * .02]), .0195, 12), f.tube(np.array([e, e + ax * .05]), .012, 10)]; e = e + ax * .045
        for x in (-1, -.34, .34, 1): L.append(f.tube(T.resample(spline([e - ax * .005, e + d * .045 * x + ax * .012 * (1 - abs(x)), e + d * .088 * x + ax * .060 + pal * .012, e + d * .098 * x + ax * .20 + pal * .030, e + d * (.092 * x) + ax * (.335 + .012 * x) + pal * .012], 60), 36), np.interp(np.linspace(0, 1, 36), [0, .75, 1], [.0085, .0070, .0010]), 9))
        s.P.put("blade_R", *f.join(L), "#5b5048", 0, 0, .5, .85)

    def bucket(s):
        """From his own well. The water in it still shines."""
        c, ax, pal, d = s.fist("Left", .010); a_ = np.radians(20); d, pal = d * np.cos(a_) + pal * np.sin(a_), pal * np.cos(a_) - d * np.sin(a_); t0 = c + d * .20;  # the hand slants outwards, the bucket hangs straight
        r = lambda h: .112 + .10 * (.25 - h) / 1.6; th = np.linspace(-np.pi / 2, np.pi / 2, 30); H = np.array([t0 + d * .035 + ax * .124 * np.sin(q) - d * .222 * np.cos(q) for q in th]); I = [f.tube(H, .0052, 8), f.tube(np.array([c - ax * .050, c + ax * .050]), .0135, 10)]
        n = 26; t = np.linspace(0, 2 * np.pi, n * 4, endpoint=False); gap = 1 - .035 * (np.arange(n * 4) % 4 == 0); prof = [(.0, .226), (.93, .226), (.93, .245), (1.0, .245), (1.0, .10), (1.0, .004), (1.0, .0), (.86, .0), (.86, .20), (.0, .205)]; B = np.array([[t0 + d * h + (ax * np.cos(q) + pal * np.sin(q)) * r(.25 - h) * k * (g if k == 1.0 else 1) for q, g in zip(t, gap)] for k, h in prof]); s.P.put("bucket_L", B.reshape(-1, 3), closed_rings(len(prof), n * 4), "#54432f", 0, 0, .7)
        for h in (.055, .195): I += [lathe(t0 + d * h, d, ax, pal, [(r(.25 - h) + .001, -.011), (r(.25 - h) + .0045, -.010), (r(.25 - h) + .0045, .010), (r(.25 - h) + .001, .011)], 30)]
        for sx in (1, -1): o = t0 + d * .035 + ax * .122 * sx; I.append(f.tube(np.array([o - ax * .010, o + ax * .008]), .014, 10))
        s.P.put("hoops_L", *f.join(I), "#4b4038", 0, 0, .55, .85); w = lathe(t0 + d * .085, d, ax, pal, [(.104, 0), (.090, .0015), (.070, -.002), (.050, .002), (.030, -.0015), (.001, 0)], 36); W_, C_, G_ = [w], [np.tile(hexc("#2c3a30"), (len(w[0]), 1))], [np.clip(.10 + .45 * np.exp(-(noise(w[0], .030, 4) / .16) ** 2), 0, .6)]
        for i, (a, e, z, q) in enumerate(((.052, .4, .074, .036), (.060, 2.2, .078, .033), (.050, 3.9, .070, .037), (.071, 5.3, .080, .030), (.004, 1.0, .082, .031))):  # windfalls float in it, half under
            v, F = s.apple(t0 + d * z + ax * a * np.cos(e) + pal * a * np.sin(e), q, 40 + i); W_.append((v, F)); C_.append(mix(np.tile(hexc("#6f4a35" if i % 2 else "#5a2a28"), (len(v), 1)), "#241c1c", .6 * np.exp(-(noise(v, .020, 80 + i) / .12) ** 2))); G_.append(np.zeros(len(v)))
        s.P.put("water_L", *f.join(W_), "#3a4a3c", 0, 0, .12); s.P.paint("water_L", np.clip(np.concatenate(C_), 0, 1), np.concatenate(G_))

    def ribbon_(s, col="#7e4a48"):
        """A child's hair ribbon, tied round his wrist by small hands."""
        J = s.J2; a, h = J["LeftLowerArm"], J["LeftHand"]; u, e, g = frame(h - a); c = h - u * .040; B = np.asarray(s.P["body"][0], float); k = B - c; q = k[(np.abs(k @ u) < .012) & (np.linalg.norm(k, axis=1) < .08)]; m = np.array([(q @ e).mean(), (q @ g).mean()]); th = np.linspace(-np.pi, np.pi, 28)[:-1]; r = T.hull_radius(np.stack([q @ e, q @ g], 1) - m, np.zeros(2)); r = np.interp(th, np.append(T.TH, np.pi), np.append(r, r[0])); P = lambda d, z: c + u * z + e * (m[0] + (r + d) * np.sin(th))[:, None] - g * (m[1] * -1 + (r + d) * np.cos(th))[:, None]; R = np.array([P(.001, -.009), P(.004, -.008), P(.004, .008), P(.001, .009)]); L = [(R.reshape(-1, 3), closed_rings(4, 27))]
        o = P(.006, 0)[np.argmin(P(0, 0)[:, 1])]; n = o - c; n /= np.linalg.norm(n); w = np.cross(u, n)
        for sx in (1, -1): L += [f.tube(T.resample(spline([o, o + n * .012 + w * sx * .026 + u * .008, o + n * .010 + w * sx * .044, o + n * .006 + w * sx * .024 - u * .010, o], 30), 22), .0042, 6), f.tube(T.resample(spline([o, o + n * .010 + w * sx * .014 + u * .025, o + n * .006 + w * sx * .024 + u * (.062 + .012 * sx)], 20), 14), .0040, 6)]
        s.P.put("wristband", *f.join(L), col, 0, 0, .75); s.rigid["wristband"] = "LeftLowerArm"

    def apple(s, o, r, seed, d=np.array([0, 0, -1.0])):
        """Hangs from o; not a ball: shoulders round the stalk, narrower below."""
        t = np.linspace(0, np.pi, 11); d, a, b = frame(d); prof = [(r * np.sin(q) * (1.05 - .14 * q / np.pi), r * (.80 - .88 * np.cos(q)) + r * .42 * np.exp(-(q / .5) ** 2) - r * .16 * np.exp(-((np.pi - q) / .4) ** 2)) for q in t]; v, F = lathe(o + d * r * .15, d, a, b, prof, 14); return v + (v - v.mean(0)) * (.05 * noise(v, .05, seed))[:, None], F

    def apples(s, tips, seed=3):
        """tips: (place, radius, how ripe). The ripe ones shine through their skin."""
        L, C, G = [], [], []
        for i, (o, r, ripe) in enumerate(tips): v, F = s.apple(np.asarray(o, float), r, i); L.append((v, F)); n = noise(v, .025, 30 + i); k = np.exp(-(noise(v, .020, 60 + i) / .10) ** 2); C.append(np.clip(mix(mix(np.tile(hexc("#5f4f37"), (len(v), 1)), "#5a2a28", np.full(len(v), .30 + min(ripe, 1.) * .60) * np.clip(.8 + .4 * n, 0, 1)), "#241c1c", .75 * smoothstep(k * 1.4) * (ripe > 1) + .25 * smoothstep(n / .5)), 0, 1)); G.append(.42 * smoothstep((k - .55) / .35) * (ripe > 1) * (i % 2 == 0))
        v, F = f.join(L); s.P.put("apples", v, F, "#5a2a28", 0, 0, .84); s.P.paint("apples", np.concatenate(C), np.concatenate(G), np.clip(.86 + .10 * noise(np.asarray(v, float), .02, 4), .74, .97)); s.rigid["apples"] = "UpperChest"

    def grow(s, o, d, l, r, g, deep, L, tips, up=.35):
        """One branch and its children: crooked, thinner at every fork."""
        d = d / np.linalg.norm(d); n = 6; P = [o]; q = d.copy()
        for i in range(n): q = q + g.normal(0, .26, 3) + [0, 0, up * .30]; q /= np.linalg.norm(q); P.append(P[-1] + q * l / n)
        P = T.resample(spline(np.array(P), 60), 26 if deep else 16); t = np.linspace(0, 1, len(P)); w = r * (1 - .52 * t) * (1 + .13 * np.sin(t * 23 + l * 90)) if deep else r * (1 - .85 * t); L.append(f.tube(P, w, 8 if deep else 6))
        if not deep: tips.append((P[-1], P[-1] - P[-3])); return
        for a in ([.45, .72, .97] if deep > 1 else [.5, .95]): i = int(a * (len(P) - 1)); h = P[i] - P[i - 1]; h /= np.linalg.norm(h); s.grow(P[i], h + g.normal(0, .60, 3) + [0, .10, up * .4], l * g.uniform(.50, .72), r * (1 - .52 * a) * .80, g, deep - 1, L, tips, up)


def bark(v, seed=3): n = noise(v * [1, 1, .3], .018, seed); m = noise(v, .12, seed + 1); return np.clip(mix(mix(np.tile(hexc("#4c443a"), (len(v), 1)) * (1 + .22 * n)[:, None], "#7d786c", .5 * smoothstep((m - .05) / .5)), "#26211c", .5 * smoothstep((-n - .2) / .4)), 0, 1)


def orchard(s, tree=False):
    s.rigid = {}; s.base("#3b4650", "#8b7f68"); s.tuck("pshirt", "ptrousers", .030, .020); s.rolled(); s.bib(); s.short("#6b655a", seed=12, n=560); s.moustache("#6b655a", n=44, droop=.012); s.straw(); s.ribbon_(); shade(s, "pshirt", ("#5f5340", lambda V: .25 * smoothstep((noise(V, .10, 21) - .05) / .5)))
    X = np.asarray(s.P["pshirt"][0], float); g = np.random.default_rng(11); L, tips = [], []; top = lambda x, y: np.array([x, y, X[np.hypot(X[:, 0] - x, X[:, 1] - y) < .022][:, 2].max() - .012])
    if tree:
        back = lambda x, z: np.array([x, front_of(X, x, z, .03, True) - .02, z])
        for x, z, d, l, r in ((.035, 1.34, (.35, .75, .9), .62, .050), (-.060, 1.40, (-.70, .55, .8), .55, .040), (.105, 1.42, (.95, .35, .7), .46, .032), (-.02, 1.22, (-.25, 1.0, .35), .42, .034)): s.grow(back(x, z), np.array(d), l, r, g, 2, L, tips)
    for x, y, d, l in ((.125, .012, (.4, -.1, 1), .13), (.155, .030, (.8, .2, .7), .10), (.100, .040, (.1, .4, 1), .16), (-.140, .025, (-.6, .2, .9), .09)): s.grow(top(x, y), np.array(d), l, .0105, g, 1, L, tips)
    v, F = f.join(L); v = np.asarray(v, float); s.P.put("branches", v, F, "#4c443a", 0, 0, .9); s.P.paint("branches", bark(v), .16 * np.exp(-(noise(v, .03, 77) / .05) ** 2) * smoothstep((.30 - np.linalg.norm(v - [0, .06, 1.36], axis=1)) / .12)); s.rigid["branches"] = "UpperChest"
    pick = g.permutation(len(tips))[:26 if tree else 7]; s.apples([(tips[i][0] + [0, 0, .004], g.uniform(.026, .037), (1.5 if j % 5 == 0 else g.uniform(.1, 1))) for j, i in enumerate(pick)])
    if not tree: s.fork(); s.bucket()
    s.hide("pshirt", ["ptrousers", "apron"], .035, .085); s.hide("body", ["ptrousers", "pshirt"], .035)
    if tree: s.rooted()


def rooted(s, seed=8):
    """From the thighs down he is roots, and they have gone into the well."""
    s.tear("ptrousers", 1.0, .10, 6); V, F, *q = s.P["ptrousers"]; X = np.asarray(V, float); a = np.arctan2(X[:, 0], -X[:, 1]); lim = .66 + .06 * np.sin(a * 5) + .04 * np.sin(a * 11 + 1); s.P["ptrousers"] = (V, [t for t in F if not (X[:, 2] < lim)[list(t)].any()], *q)
    for k in list(s.P): (k.startswith(("LeftBoot", "RightBoot", "LeftSole", "RightSole")) or k in ("LeftTop", "RightTop", "LeftShaft", "RightShaft")) and s.P.pop(k)
    V, F, *q = s.P["body"]; X = np.asarray(V, float); s.P["body"] = (V, [t for t in F if X[list(t), 2].min() > .84 or abs(X[t[0], 0]) > .24], *q); g = np.random.default_rng(seed); L, G = [], []; J = s.J2
    for i in range(30):
        sx = 1 if i % 2 else -1; c = J["LeftUpperLeg" if sx > 0 else "RightUpperLeg"] * [1, 1, 0]; a = i * 2.399 + g.uniform(-.2, .2); R = g.uniform(.36, .78); h = g.uniform(.66, .79); t = np.linspace(0, 1, 56); rr = .042 + (R - .042) * smoothstep((t - .30) / .70) ** 1.6 + .016 * np.sin(t * 15 + i); aa = a + g.uniform(-.8, .8) * t; m = c * (1 - .5 * t)[:, None]; P = np.stack([m[:, 0] + rr * np.sin(aa), m[:, 1] - rr * np.cos(aa), h * (1 - t) ** 1.12 - .03 * t + .03 * np.sin(np.pi * t)], 1); w = g.uniform(.020, .040) * (1.05 - .80 * t ** 2) * (1 + .10 * np.sin(t * 40 + i)); v, Fq = f.tube(P, w, 8); L.append((v, Fq)); G.append(.18 * np.exp(-(noise(v, .035, 90 + i) / .045) ** 2) * smoothstep((.45 - np.asarray(v)[:, 2]) / .4))
    s.tied = getattr(s, "tied", {}); 
    for q in ("ptrousers", "apron", "aband"): z = np.asarray(s.P[q][0], float)[:, 2]; k, c = smoothstep((z - 1.04) / .10), smoothstep((z - 1.17) / .13); s.tied[q] = {"Hips": 1 - k, "Spine": k * (1 - c), "Chest": k * c}
    # the cloth stands still on the wood
    v, F = f.join(L); v = np.asarray(v, float); s.P.put("roots", v, F, "#4c443a", 0, 0, .9); s.P.paint("roots", bark(v, 5), np.clip(np.concatenate(G), 0, 1)); s.rigid["roots"] = "Hips"


Jonas.rooted = rooted
def orchard2(s): orchard(s, True)


class Spitter(Woman):
    """A fishwife, swollen; the throat has become the largest part of her, and it is never empty."""
    def shape(s, m, J):
        super().shape(m, J); h = J["Hips"]; m.inflate(h + [0, -.07, .09], .30, .135, (1, 1, 1)); m.inflate(h + [0, .06, .0], .26, .075, (1, 1, 1))
        for sx in (1, -1): m.inflate(h + [sx * .13, .0, .06], .24, .085, (1, 1, 1.2)); m.inflate(h + [sx * .10, -.02, .30], .17, .035, (1, 1, 1))
        return m.V

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); rgb, rough = pearl(s, V, rgb, rough); q = V - s.J["Head"]; hd = s.b.bone(("Head", "Jaw")) > .4; x = np.abs(q[:, 0]); z0 = -.0190 - .42 * np.clip(x - .016, 0, 1); cut = np.exp(-((q[:, 2] - z0) / (.0028 + .030 * np.clip(x - .02, 0, .05))) ** 2) * smoothstep((x - .012) / .008) * smoothstep((.071 - x) / .010) * (q[:, 1] < -.02) * hd; V = V - s.b.N * (cut * .0050)[:, None]; rgb = mix(rgb, "#4a1d24", .9 * cut); lip = np.exp(-((np.abs(q[:, 2] - z0) - .0062) / .0026) ** 2) * smoothstep((x - .014) / .008) * smoothstep((.070 - x) / .010) * (q[:, 1] < -.02) * hd; return V, np.clip(mix(rgb, "#a58d86", .5 * lip), 0, 1), glow, rough

    def sac(s):
        J = s.J2; H = J["Head"]; X = np.concatenate([np.asarray(s.P[k][0], float) for k in ("coat", "shawl") if k in s.P]); n, m = 166, 144; zt, zb = H[2] - .030, 1.185; t = np.linspace(0, 1, n); Z = zt + (zb - zt) * t; R = .118 * np.interp(t, [0, .07, .14, .3, .55, .75, .9, .97, 1], [.24, .44, .60, .78, 1.0, 1.08, .88, .52, .01]); R = np.convolve(np.pad(R, 9, "edge"), np.ones(19) / 19, "valid"); R[-1] = .001; y0 = H[1] - .052; fr = np.array([np.nanmin([front_of(X, a, z, .03) for a in (-.05, 0, .05)] + [y0 + .02]) for z in Z]); cy = np.minimum(fr - R * .78, y0 - .030 * t); cy[:10] = y0; cy = np.convolve(np.pad(cy, 18, "edge"), np.ones(37) / 37, "valid"); cy = cy + .042 * np.clip(1 - t / .09, 0, 1) ** 1.5; th = np.linspace(-np.pi, np.pi, m, endpoint=False); lob = 1 + .055 * np.sin(th * 2 + .8)[None] * np.sin(t * 5)[:, None] + .030 * np.cos(th * 7)[None] * smoothstep((.75 - t) / .4)[:, None] + .16 * (np.abs(np.cos(th * 2.5 + .3))[None] ** 3 - .35) * np.exp(-(t[:, None] / .20) ** 2) - .024 * np.exp(-(np.sin(t[:, None] * 17 + .9 * np.sin(th * 2 + 1)[None] + .4 * np.sin(th * 5)[None]) / .30) ** 2) * smoothstep((.80 - t) / .3)[:, None]
        lob = lob + .13 * np.exp(-((th[None] - .9) / .7) ** 2 - ((t[:, None] - .78) / .13) ** 2) + .09 * np.exp(-((th[None] + 1.1) / .6) ** 2 - ((t[:, None] - .56) / .12) ** 2) - .045 * smoothstep((t[:, None] - .25) / .2) * smoothstep((.95 - t[:, None]) / .2) * np.exp(-((th[None] - .15 - .5 * np.sin(t[:, None] * 6)) / .42) ** 2)
        G = np.stack([R[:, None] * lob * np.sin(th) * 1.08 + .034 * (np.sin(np.pi * np.clip(t, 0, 1) * .62) ** 2)[:, None], cy[:, None] - R[:, None] * lob * np.cos(th), np.repeat(Z[:, None], m, 1) - .020 * np.cos(th) * np.sin(np.pi * t)[:, None]], -1); v = G.reshape(-1, 3); F = closed_rings(n, m); tt = np.repeat(t, m); a = np.tile(th, n); g = np.random.default_rng(5); fish = np.zeros(len(v))
        for i in range(9): ta, aa, w = g.uniform(.36, .66), g.uniform(-.9, .9), g.uniform(-.6, .6); dx, dz = (a - aa) * .105, (tt - ta) * (zt - zb); p, o = dx * np.cos(w) + dz * np.sin(w), -dx * np.sin(w) + dz * np.cos(w); p = p * (1 if i % 2 else -1); fish = np.maximum(fish, np.maximum(np.exp(-((p / .026) ** 2 + (o / .0085) ** 2) ** 2), np.exp(-(((p - .035) / .010) ** 2 + (o / (.0030 + .35 * np.clip(p - .025, 0, .02))) ** 2) ** 2)))
        vein = np.zeros(len(v)); gv = np.random.default_rng(23)  # a few long veins that come down from the jaw and fork
        for a0, w0 in ((-1.25, .0040), (-.55, .0074), (.40, .0058), (1.30, .0044)):
            p1, p2, tb, sd = gv.uniform(0, 6.3), gv.uniform(0, 6.3), gv.uniform(.28, .46), gv.choice([-1, 1]); path = a0 * (.75 + .5 * tt) + .30 * np.sin(tt * 7 + p1) + .12 * np.sin(tt * 19 + p2)
            for line, w1, t0 in ((path, w0, .03), (path + sd * .95 * np.clip(tt - tb, 0, 1), w0 * .62, tb), (path - sd * .70 * np.clip(tt - tb - .2, 0, 1), w0 * .5, tb + .2)): vein = np.maximum(vein, np.exp(-((a - line) * .105 / (w1 * .86 * (1.15 - .5 * tt))) ** 2) * (tt > t0) * smoothstep((.90 - tt) / .25) * smoothstep(tt / .08))
        deep = smoothstep((tt - .10) / .42); rgb = mix(np.tile(hexc("#836a60"), (len(v), 1)) * (1 + .05 * noise(v, .010, 41) + .10 * noise(v, .05, 42))[:, None], "#6a625a", .70 * deep); rgb = mix(rgb, "#4b2f3a", .52 * vein * (.55 + .45 * smoothstep(noise(v, .035, 77) / .3 + .5))); rgb = mix(rgb, "#b3a7a2", .95 * smoothstep((.34 + .14 * noise(v, .04, 9) - tt) / .34)); rgb = mix(rgb, "#7d544f", .22 * np.exp(-(noise(v * [1, 1, .35], .028, 21) / .07) ** 2) * smoothstep((.60 - tt) / .3)); rgb = mix(rgb, "#1d2a2e", .14 * fish * deep); s.P.put("sac", v, F, "#a9a79c", 0, 0, .36); s.P.paint("sac", np.clip(rgb, 0, 1), np.clip(.045 * deep * (1 - .8 * vein) * (1 - fish) * (.8 + .4 * noise(v, .07, 3)), 0, 1), np.clip(.52 + .24 * noise(v, .03, 8) - .22 * deep, .22, .9)); k = smoothstep(tt / .55); s.tied = {"sac": {"Jaw": (1 - k) * .5, "Neck": (1 - k) * .5, "UpperChest": k * (1 - .5 * tt ** 2), "Hips": k * .5 * tt ** 2}}  # the weight at the bottom hangs behind the turn of the chest


def spitter(s):
    s.skin(); s.eyes(); s.boots(); s.dress_("#3d4644", "#262b2c", hem=.18, flare=.10, waist=.040, collar=False); s.apron("#6f6a58"); s.headscarf("#6b6552"); s.sac(); V = np.asarray(s.P["coat"][0], float)
    shade(s, "coat", ("#1f2627", lambda V: .65 * smoothstep((.60 + .14 * noise(V, .16, 51) - V[:, 2]) / .25)), ("#9a9683", lambda V: .4 * np.exp(-((V[:, 2] - .68 - .04 * noise(V, .16, 51)) / .007) ** 2)), base="#3d4644"); shade(s, "apron", ("#3f2c25", lambda V: .28 * smoothstep((noise(V, .10, 6) + .1) / .9)), ("#39423f", lambda V: .5 * smoothstep((.62 - V[:, 2]) / .25))); s.inside("body", low=1.30); s.hide("body", ["coat"], .030); s.under_apron()


class Scarecrow(Foe):
    """The coat of a hired man on a cross. Somebody was in it when the crop came up."""
    LONG = ("coat",); BELL = (.80, .22)

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); b = s.b; hand = b.bone([q for q in b.names if any(a in q for a in ("LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]) > .4; st = noise(V * [1, 1, .22], .0045, 5); V = V + b.N * (.0014 * st * hand)[:, None]; rgb = np.where(hand[:, None], mix(np.tile(hexc("#8d8468"), (len(V), 1)) * (1 + .22 * st)[:, None], "#4b4433", .6 * smoothstep((-st - .1) / .4)), rgb)
        for S in ("Left", "Right"):
            for k in FINGERS[2::3]: m = b.bone((S + k,)) > .5; q = V[m]; ax = q.mean(0) - s.J[S + k]; ax /= np.linalg.norm(ax); t = (V - s.J[S + k]) @ ax; hi = t[m].max(); nail = m * smoothstep((t - hi + .013) / .003) * smoothstep(((b.N @ np.cross(ax, np.cross([0, 0, 1.0], ax))) - .1) / .3); rgb = mix(rgb, "#b7a596", .95 * nail); rough = np.where(nail > .5, .3, rough)
        return V, np.clip(rgb, 0, 1), glow, rough

    def sack(s):
        """Burlap, pulled over and tied at the neck. The face is paint."""
        b = s.b; H = s.J["Head"]; hd = b.bone(("Head", "Jaw", "Neck")) > .3; W = b.V[hd]; zt = s.topz() + .020; Z = np.concatenate([np.linspace(-.170, .100, 60), np.linspace(.100, zt, 16)[1:]]); th = np.linspace(-np.pi, np.pi, 73); R = []
        for z in Z:
            q = W[(np.abs(W[:, 2] - H[2] - np.clip(z, -.085, zt - .032)) < .010) & (np.abs(W[:, 0]) < .082)]; m = q[:, :2].mean(0); r = T.hull_radius(q[:, :2] - m, np.zeros(2)); r = np.interp(th, np.append(T.TH, np.pi), np.append(r, r[0])); r = np.minimum(r, .125); k = np.interp(z, [-.170, -.135, -.118, -.100, -.060, .100, zt - .012, zt], [.030, .016, .006, .010, .022, .018, -.030, -.066]); R.append(np.stack([m[0] + (r + k) * np.sin(th), m[1] - (r + k) * np.cos(th), np.full(73, H[2] + z)], 1))
        R = np.array(R)
        for _ in range(8): R[1:-1] = .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]
        c = np.array([R[..., 0].mean(), R[..., 1].mean()]); zz = R[..., 2] - H[2]; fold = np.sin(th * 13 + 2 * np.sin(th * 3))[None] * np.exp(-((zz + .118) / .045) ** 2) * .0060; lump = noise(R.reshape(-1, 3), .055, 9).reshape(zz.shape) * .0055; R[..., :2] += (R[..., :2] - c) / np.linalg.norm(R[..., :2] - c, axis=-1, keepdims=True) * (fold + lump)[..., None]; X = s.crown("sack", R, .006, "#7d6b4c", .0024, .95); q = X - H; fr = q[:, 1] < -.02
        eye = sum(np.exp(-(np.abs(((q[:, 0] - sx * .036) * np.cos(a) + (q[:, 2] - z) * np.sin(a)) / .0042) ** 3)) * np.exp(-(np.abs((-(q[:, 0] - sx * .036) * np.sin(a) + (q[:, 2] - z) * np.cos(a)) / w) ** 4)) for sx, z, w in ((1, .046, .020), (-1, .052, .017)) for a in (.7, -.85)); smile = np.exp(-((q[:, 2] + .030 - 9 * q[:, 0] ** 2 - .006 * np.sin(q[:, 0] * 50)) / .0040) ** 2) * (np.abs(q[:, 0]) < .056); tick = np.exp(-((q[:, 2] + .030 - 9 * q[:, 0] ** 2) / .011) ** 4) * (np.abs(q[:, 0]) < .058) * smoothstep((np.cos(q[:, 0] * 420) - .75) / .15); drip = np.exp(-((np.abs(q[:, 0] - .036) - .003) / .0016) ** 2) * (q[:, 2] < .045) * (q[:, 2] > .006) * .7
        paint = np.clip((eye + smile + tick + drip) * fr * np.clip(.85 + .5 * noise(X, .008, 4), 0, 1), 0, 1); weave = np.sin(X[:, 2] * 1500) * .5 * np.sin(np.arctan2(q[:, 0], -q[:, 1]) * 140); rgb = np.tile(hexc("#7d6b4c"), (len(X), 1)) * (1 + .10 * weave + .12 * noise(X, .04, 2))[:, None]; rgb = mix(rgb, "#4a3d2b", .55 * smoothstep((noise(X, .07, 6) - .05) / .4)); s.P.paint("sack", np.clip(mix(rgb, "#1f1b19", .92 * paint), 0, 1)); s.rigid["sack"] = "Head"
        z = H[2] - .118; rr = R[np.argmin(np.abs(Z + .118))]; P = np.concatenate([rr[:-1], rr[:1]]); P[:, :2] = c + (P[:, :2] - c) * 1.06; L = [f.tube(s.head(P + [0, 0, k * .0095]), .0056, 7) for k in (-1, 0, 1)]; o = P[len(P) // 2 + 4] + [0, -.006, 0]; L += [f.tube(s.head(T.resample(spline([o, o + [dx * .4, -.018, -.03], o + [dx, -.022, -l]], 20), 14)), .0048, 6) for dx, l in ((.02, .13), (-.012, .09))]; s.P.put("cord", *f.join(L), "#6a5a3e", 0, 0, .95); s.rigid["cord"] = "Head"
        V, F, *r = s.P["body"]; cut = s.J2["Neck"][2] - .01; V = np.asarray(V, float); s.P["body"] = (V, [t for t in F if V[list(t), 2].max() < cut], *r); [s.P.pop(k, None) for k in ("eyeLeft", "eyeRight", "hair")]

    def crop(s, seed=6):
        """Grey stalks of what grew in the field, out of every opening. Close to the cloth they shine."""
        g = np.random.default_rng(seed); J = s.J2; K = {}
        def tuft(bone, o, d, n, l, spread, wide):
            d, a, b = frame(np.asarray(d, float))
            for _ in range(n): q = g.uniform(0, 2 * np.pi); w = wide * np.sqrt(g.uniform()); e = d + (a * np.cos(q) + b * np.sin(q)) * spread * g.uniform(.2, 1); e /= np.linalg.norm(e); p = o + (a * np.cos(q) + b * np.sin(q)) * w; k = l * g.uniform(.5, 1.15); K.setdefault(bone, []).append(np.array([p - e * .03, p + e * k * .5, p + e * k + [0, 0, -k * .22]]))
        for S in ("Left", "Right"): h = J[S + "Hand"]; u = h - J[S + "LowerArm"]; u /= np.linalg.norm(u); tuft(S + "LowerArm", h - u * (.055 if S == "Right" else .11), u, 44, .165, .50, .034); k = J[S + "Foot"]; tuft(S + "LowerLeg", k + [0, 0, .085], (0, 0, -1), 34, .130, .60, .046)
        n = J["Neck"]; tuft("UpperChest", n + [0, -.012, -.030], (0, -.35, 1), 46, .125, 1.4, .064); tuft("UpperChest", np.array([.055, front_of(np.asarray(s.P["coat"][0], float), .055, 1.27) + .012, 1.27]), (.1, -1, -.25), 30, .120, .75, .026); s.tied = getattr(s, "tied", {}); s.light = getattr(s, "light", {}); L, l3, C, G, B = [], [], [], [], []
        for bone, Q in K.items():
            for q in Q: P = spline(q, 9); v, F = f.tube(P, np.linspace(.0040, .0014, 9), 5); L.append((v, F)); t = T.cKDTree(P).query(v)[1] / 8; C.append(mix(np.tile(hexc("#7f7c70"), (len(v), 1)) * g.uniform(.75, 1.2), "#aaa58f", .5 * t)); G.append(.38 * np.clip(1 - t / .55, 0, 1)); B += [bone] * len(v); l3.append((f.tube(spline(q, 3), np.array([.0046, .0042, .0018]), 3), bone))
        v, F = f.join(L); s.P.put("crop", v, F, "#7f7c70", 0, 0, .9); s.P.paint("crop", np.clip(np.concatenate(C), 0, 1), np.concatenate(G)); B = np.array(B); s.tied["crop"] = {k: (B == k) * 1.0 for k in K}; s.light["crop"] = f.join([a for a, _ in l3]); b3 = np.concatenate([[k] * len(a[0]) for a, k in l3]); s.tied["crop|L"] = {k: (b3 == k) * 1.0 for k in K}

    def cross(s):
        """What he hung from: a rail through the shoulders of the coat, and the post, still tied to his back."""
        X = np.asarray(s.P["coat"][0], float); back = np.nanmax([front_of(X, x, z, .03, True) for x in (-.08, 0, .08) for z in (1.15, 1.30, 1.42)]) + .046; z = 1.385; w = np.linspace(-1, 1, 40); rail = np.stack([.43 * w, back + .008 * np.sin(w * 4), z + .012 * np.sin(w * 3 + 1)], 1); h = np.linspace(.60, 1.53, 60); post = np.stack([.012 * np.sin(h * 5) - .02, back + .050 + .010 * np.sin(h * 3), h], 1); L = [f.tube(rail, .0200 * (1 + .06 * np.sin(np.arange(40) * .9)), 10), f.tube(post, .0290 * (1 + .05 * np.sin(np.arange(60) * .7)) * np.interp(h, [.60, .72, 1.53], [.35, 1, .95]), 11)]; v, F = f.join(L); v = np.asarray(v, float); s.P.put("post", v, F, "#5b5142", 0, 0, .9); s.P.paint("post", bark(v, 8)); s.rigid["post"] = "UpperChest"
        o = np.array([-.02, back + .025, z]); K = [f.tube(np.array([o + e * .052 * np.cos(q) + np.array([0, 1.0, 0]) * .050 * np.sin(q) + n_ * k * .011 for q in np.linspace(0, 2 * np.pi, 20)]), .0058, 6) for e, n_ in ((np.array([.7, 0, .7]), np.array([-.7, 0, .7])), (np.array([.7, 0, -.7]), np.array([.7, 0, .7]))) for k in (-1, 0, 1)]; s.P.put("lash", *f.join(K), "#6a5a3e", 0, 0, .95); s.rigid["lash"] = "UpperChest"

    def sickle(s):
        c, ax, pal, d = s.fist("Right", .015); L = f.tube(np.array([c + ax * w for w in (-.085, -.075, -.02, .05, .068)]), np.array([.013, .0175, .0155, .0165, .012]), 12); s.P.put("haft_R", *L, "#4f3b27", 0, 0, .7); e = c + ax * .064; a = np.linspace(np.radians(-10), np.radians(205), 44); t = np.linspace(0, 1, 44); r = .165; m = e + ax * .075 + d * .150; P = np.concatenate([[e, e + ax * .03 + d * .004], m + (-d * np.cos(a)[:, None] * r * 1.0 + ax * np.sin(a)[:, None] * r * 1.05)[2:]]); u = np.gradient(P, axis=0); u /= np.linalg.norm(u, axis=1, keepdims=True); inn = np.cross(u, pal); inn *= np.sign(((m - P) * inn).sum(1).mean()); w = np.interp(t, [0, .06, .2, .6, 1], [.006, .009, .017, .019, .001]); k = np.interp(t, [0, .1, 1], [.0045, .0026, .0008]); R = np.stack([P - inn * w[:, None] * .5 + pal * k[:, None], P + inn * w[:, None], P - inn * w[:, None] * .5 - pal * k[:, None], P - inn * (w * .62)[:, None]], 1); s.P.put("blade_R", R.reshape(-1, 3), closed_rings(44, 4), "#6b625a", 0, 0, .45, .85)


def scarecrow(s):
    s.rigid = {}; s.TR = (1.10, .060); s.base("#4a4438", "#6a604c", collar=False); s.coat_over("#4d4030", "#33291f", hem=.50, last=-.10, sleeve=(.80, .96), sleeve_ease=.024, ease_above=.018, ease_waist=.022, flare=(lambda a: 0 * a + .06,) * 2); s.P.pop("lapelLeft", None); s.P.pop("lapelRight", None); s.tear("coat", 1.0, .24, 13); s.tear("ptrousers", 1.0, .09, 4); s.sack(); s.cross(); s.crop(); s.sickle()
    for k in ("coat", "ptrousers", "ccollar"): k in s.P and shade(s, k, ("#77705c", lambda V: .13 * smoothstep((noise(V, .17, 31) + .2) / 1.2)), ("#2a241c", lambda V: .14 * smoothstep((noise(V, .13, 33) + .1) / .9)))
    s.dirt("coat", "#8a8676", .45, .80, .55); s.hat_("#332c25", [(.082, -.040), (.076, -.032), (.050, -.014), (.022, -.004), (.006, .002), (.003, .012), (.002, .040), (-.003, .070), (-.014, .086), (-.038, .080), (-.070, .072)], lift=.106, back=-.012, up=-.034, off=.034); V, F, *r = s.P["sack"]; q = np.asarray(V, float)[:, 2] - s.J2["Head"][2]; s.P["sack"] = (V, [t for t in F if q[list(t)].max() < .118], *r); s.tuck("ptrousers", "coat"); s.inside("body"); s.inside("pshirt", low=9); s.hide("pshirt", ["coat"], .035, .05); s.hide("body", ["coat", "ptrousers"], .035); s.hide("ptrousers", ["coat"], .05)


_b = Pe.SPEC["npc_townsfolk_male"]; _w = __import__("woman").SPEC["npc_townsfolk_female"]; _big = {**_b["prop"], "Spine": (1.18, 1, 1.26), "Hips": (1.12, 1, 1.18), "Neck": (1.16, 1, 1.16), "Head": (1.06, 1.0, 1.04), "UpperArm": (1.14, 1.03, 1.14), "LowerArm": (1.14, 1.05, 1.14), "Hand": (1.14, 1.06, 1.14)}
_j = dict(_b, dress=orchard, height=2.20, skin="#a08a74", stubble=.8, hair="#6b655a", prop=_big, face=[((0, -.128, .028), .018, .005, (1.2, 1, .9)), ((.050, -.075, -.020), .032, .007, (1, 1, 1)), ((0, -.105, -.062), .028, .006, (1.3, 1, .8)), ((.034, -.104, .040), .013, .003, (1.3, 1, .5))])
# height counts everything up to the highest point: branches and the post on the back too
SPEC = dict(
    enemy_mini_orchard_father=(Jonas, dict(_j, hands={"Right": grip, "Left": grip}, fixed=fix("Right", "Left"))),
    enemy_mini_orchard_father_p2=(Jonas, dict(_j, dress=orchard2, height=3.15, hands={"Right": loose, "Left": loose})),
    enemy_brine_spitter=(Spitter, dict(_w, dress=spitter, height=1.70, hair="#3a342c", mix=(.0, .0, .0), prop={"Head": (1.04, 1.0, 1.04), "Neck": (1.20, 1, 1.20), "Spine": (1.26, 1, 1.30), "Hips": (1.24, 1, 1.26), "UpperArm": (1.18, .98, 1.18), "LowerArm": (1.14, .98, 1.14), "Hand": (1.08, 1, 1.08)}, face=[((.050, -.070, -.020), .034, .010, (1, 1, 1)), ((0, -.095, -.062), .030, .008, (1.4, 1, .8)), ((.034, -.104, .040), .014, .004, (1.3, 1, .6))])),
    enemy_hue_scarecrow=(Scarecrow, dict(_b, dress=scarecrow, height=2.58, stubble=0, hands={"Right": grip, "Left": (12, 20, 26, 34, 10)}, fixed=fix("Right"), prop={**_b["prop"], "Spine": (.86, 1, .80), "Hips": (.86, 1, .82), "Neck": (.92, 1, .92), "UpperArm": (.80, 1.10, .80), "LowerArm": (.84, 1.12, .84), "Hand": (1.04, 1.18, 1.0), "UpperLeg": (.82, 1, .82), "LowerLeg": (.84, 1, .84)})))
for i, (c, sp) in SPEC.items(): sp["id"] = i
