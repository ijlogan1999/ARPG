"""Human-shaped enemies: ordinary clothes first, then the one or two things that are wrong.

python person.py enemy_grey_husk   (recipes at the end)"""
import numpy as np
import person as Pe
from person import *
from man import Fellow
from woman import Woman
from drowned import Drowned, bump, closed_rings

FINGERS = [a + b for a in ("Thumb", "Index", "Middle", "Ring", "Little") for b in ("Proximal", "Intermediate", "Distal")]


def mix(a, col, w): return a * (1 - w[:, None]) + hexc(col) * w[:, None]


def block(c, a, b, d, la, lb, ld, bev=.12):
    """A box with broken edges round c: half lengths la, lb, ld along the axes a, b, d."""
    R = []; o = [(1, 1), (-1, 1), (-1, -1), (1, -1)]; k = [(sx * (1 - bev * i), sy * (1 - bev * (1 - i))) for n, (sx, sy) in enumerate(o) for i in ((0, 1) if n % 2 == 0 else (1, 0))]
    for t, s in ((-1, .0), (-1, 1 - bev), (-1 + bev, 1), (1 - bev, 1), (1, 1 - bev), (1, .0)): R.append(np.array([c + a * la * t + b * lb * x * s + d * ld * y * s for x, y in k]))
    R = np.array(R); return R.reshape(-1, 3), closed_rings(*R.shape[:2])


class Foe(Fellow):
    LONG = ()  # parts that hang below the hips as one bell
    bell = Woman.bell

    def cloth_weights(s, k, V, F, W, B, names):
        """What lies on a coat or on trousers moves exactly as they do under it."""
        out = super().cloth_weights(k, V, F, W, B, names); V = np.asarray(V, float); done = s.__dict__.setdefault("done", {})
        def under(q, n=6): X, w = done[q]; d, i = T.cKDTree(X).query(V, k=n); a = 1 / (d + .004) ** 2; return (w[i] * (a / a.sum(1, keepdims=True))[..., None]).sum(1)
        if k in ("stole", "bib", "tag") and "coat" in done: return under("coat")
        if k == "apron" and "coat" in done: t = smoothstep((1.03 - V[:, 2]) / .10)[:, None]; return under("coat") * (1 - t) + under("ptrousers") * t
        if k in s.LONG: out = s.bell(out, V, names, .90, .14)
        done[k] = (V, out); return out

    def cut_legs(s, z):
        """Under a closed coat the trousers begin a little above its hem; what nobody sees cannot come through."""
        V, F, *r = s.P["ptrousers"]; V = np.asarray(V, float); s.P["ptrousers"] = (V, [t for t in F if V[list(t), 2].max() < z], *r)

    def fist(s, S="Right", r=.014):
        """Centre and axes of a closed hand: along the fingers' knuckles (to the thumb side), out of the palm, along the forearm."""
        J = s.J2; H, kn = J[S + "Hand"], {k: J[S + k + "Proximal"] for k in ("Index", "Middle", "Ring", "Little")}; d = kn["Middle"] - H; d /= np.linalg.norm(d); ax = kn["Index"] - kn["Little"]; ax -= d * (ax @ d); ax /= np.linalg.norm(ax); pal = np.cross(d, ax); tip = J[S + "MiddleDistal"] - kn["Middle"]; pal *= np.sign(pal @ (tip - d * (tip @ d))) or 1; return kn["Middle"] - d * .002 + pal * (r + .014), ax, pal, d

    def strip(s, name, col, a0, a1, z0, z1, h=.007, thick=.0022, side=("Left", "Right")):
        """A band down each front of the coat, a0 to a1 from its edge."""
        L = []
        for S in side:
            X, N = s.panel(S + "Front"); zs = s.g.panels[S + "Front"]["X"][:, 0, 2]; Z = np.linspace(z0, z1, 60); G = np.array([[s.on(X, N, np.interp(-z, -zs, np.arange(len(zs))), a0 + (a1 - a0) * u, h) for u in np.linspace(0, 1, 7)] for z in Z])
            for _ in range(4): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]
            F = T.grid_faces(60, 7); q = G.reshape(-1, 3)[F[:, :3]]; F = F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; L.append((G.reshape(-1, 3), F))
        v, F = f.join(L); s.P.put(name, v, F, col, thick, 1, .85); return v, F

    def over(s, x, z0, w, h=.007, n=130, m=9, parts=("coat", "ccollar"), meet=.012):
        """Bands that hang from the back of the neck, over both shoulders and down the front to z0; x is their distance from the middle in front."""
        X = np.concatenate([np.asarray(s.P[k][0], float) for k in parts if k in s.P]); X = X[(np.abs(X[:, 0]) < .26) & (X[:, 2] > z0 - .05)]; top = X[(np.abs(X[:, 0]) < .11) & (X[:, 2] > 1.30)]; c = np.array([(top[:, 1].min() + top[:, 1].max()) / 2, 1.36]); L = []
        for sx in (1, -1):
            down = np.linspace(z0, c[1], int(n * .7)); up = np.linspace(0, np.radians(112), n - len(down) + 1)[1:]; G = []
            for i in range(n):
                front = i < len(down); u = 0 if front else up[i - len(down)] / up[-1]; mid = x * (1 - smoothstep(u)) + meet * smoothstep(u) + (.022 * np.sin(np.pi * u) if not front else 0); row = []
                for k in np.linspace(-.5, .5, m):
                    a = sx * max(mid + k * w, .002)
                    if front: q = X[(np.abs(X[:, 0] - a) < .014) & (np.abs(X[:, 2] - down[i]) < .014)]; y = q[:, 1].min() if len(q) else np.nan; row.append([a, y - h, down[i]])
                    else: q = X[np.abs(X[:, 0] - a) < .016][:, 1:] - c; d = np.array([-np.cos(up[i - len(down)]), np.sin(up[i - len(down)])]); t = q @ d; near = (np.abs(q @ [d[1], -d[0]]) < .016) & (t > 0); e = t[near].max() + h if near.any() else np.nan; row.append([a, *(c + d * e)])
                G.append(row)
            G = np.array(G)
            for j in range(m):
                for k in (1, 2): ok = np.isfinite(G[:, j, k]); G[:, j, k] = np.interp(np.arange(n), np.nonzero(ok)[0], G[ok, j, k])
            for _ in range(10): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]; G[:, 1:-1] = .25 * G[:, :-2] + .5 * G[:, 1:-1] + .25 * G[:, 2:]
            F = T.grid_faces(n, m); q = G.reshape(-1, 3)[F[:, :3]]; q = q[:len(q) // 2]; F = F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; L.append((G.reshape(-1, 3), F))
        return f.join(L)

    def stole(s, x=.074, h=.007):
        """The Congregation's: green of old weed, a knot worked into both ends."""
        v, F = s.over(x, .70, .066, h, meet=.034); s.P.put("stole", v, F, "#33392f", .0022, 1, .85); n = noise(v, .05, 9); z = v[:, 2]; e = np.exp(-((z - .765) / .004) ** 2) + np.exp(-((z - .845) / .004) ** 2) + np.exp(-((np.abs(z - .805) - .020 * np.abs(np.sin((np.abs(v[:, 0]) - x) * 95))) / .004) ** 2) * (np.abs(z - .805) < .026); s.P.paint("stole", np.clip(mix(np.tile(hexc("#33392f"), (len(v), 1)) * (1 + .12 * n)[:, None], "#8f8468", np.clip(e, 0, 1) * .75), 0, 1))

    def dirt(s, k, col, z0, z1, amt=.6, seed=3):
        V = np.asarray(s.P[k][0], float); vc = s.P.vc.get(k); base = vc[0] if vc and vc[0] is not None else np.tile(hexc(s.P[k][2]), (len(V), 1)); n = noise(V, .12, seed) + .5 * noise(V, .03, seed + 1); s.P.paint(k, np.clip(mix(base, col, amt * smoothstep((z1 + .12 * n - V[:, 2]) / (z1 - z0))), 0, 1))

    def tear(s, k, z, deep=.10, seed=5):
        """The hem frays away in uneven teeth."""
        V, F, *r = s.P[k]; V = np.asarray(V, float).copy(); lo = V[:, 2].min(); t = np.clip((lo + .22 - V[:, 2]) / .22, 0, 1); trunk = (np.abs(V[:, 0]) < .30) | (V[:, 2] < z); g = np.random.default_rng(seed); a = np.arctan2(V[:, 0], -V[:, 1] + .02); A = np.zeros(len(V))
        for c, w, h in zip(g.uniform(-np.pi, np.pi, 9), g.uniform(.05, .16, 9), g.uniform(.2, 1, 9) * deep): A = np.maximum(A, h * np.clip(1 - np.abs(np.angle(np.exp(1j * (a - c)))) / w, 0, 1) ** .8)
        V[:, 2] += np.where(trunk, t ** 2.2 * (A + deep * .07 * noise(V * [1, 1, 0], .03, seed)), 0); s.P[k] = (V.astype(np.float32), F, *r)


class Husk(Foe):
    """Drained by the Colour: everything about him is one grey."""
    def mark(s, V, rgb, glow, rough):
        J, b = s.J, s.b; q = V - J["Head"]; hd = b.bone(("Head", "Jaw", "Neck")) > .4; n = noise(V, .04, 3); m = rgb.mean(1, keepdims=True) / rgb.mean(); rgb = hexc("#8b8a86") * (.55 + .45 * m) * (1 + .14 * n)[:, None]; crack = np.exp(-(noise(V, .034, 27) / .035) ** 2) * smoothstep((noise(V, .13, 5) + .25) / .4); V = V - b.N * (crack * .0016)[:, None]; rgb = mix(rgb, "#3c3b3a", .75 * crack); glow = np.maximum(glow, .035 * crack * smoothstep((noise(V, .10, 6) - .30) / .2))
        for sx in (1, -1): d = bump(q, [sx * .0335, -.10, .055], [.019, .04, .014]) * hd; rgb = mix(rgb, "#141314", np.clip(d * 1.3, 0, 1))
        m_ = bump(q, [0, -.125, -.020], [.022, .03, .008]) * hd; rgb = mix(rgb, "#1f1e1e", .8 * m_); return V, np.clip(rgb, 0, 1), glow, np.full(len(V), .92)

    def eyes(s):
        """Holes. Deep inside a point of light."""
        super().eyes()
        for S in ("Left", "Right"): V, F, *r = s.P["eye" + S]; V = np.asarray(V, float); c = V.mean(0); fw = s.M["Head"][0] @ np.array([0, -1.0, 0]); k = np.degrees(np.arccos(np.clip((V - c) @ fw / .0116, -1, 1))); s.P["eye" + S] = ((V - fw * .0055).astype(np.float32), F, *r); s.P.paint("eye" + S, np.tile(hexc("#0f0e10"), (len(V), 1)), np.exp(-(k / 13) ** 2) * .5)


def husk(s):
    s.base("#6b6b69", "#8c8a85"); s.vest("#666664", buttons=(1.27,), hem=.93, waist=.026); s.P.pop("buttons"); s.short("#6e6d6a", seed=15, n=420); s.tear("ptrousers", 1.0, .11, 4); s.tear("coat", 1.0, .022, 9); s.finish(True)
    for k in ("pshirt", "ptrousers", "coat", "scollar"): V = np.asarray(s.P[k][0], float); n1, n2 = noise(V, .15, 31), noise(V, .03, 32); s.P.paint(k, np.clip(mix(np.tile(hexc(s.P[k][2]), (len(V), 1)) * (1 + .07 * n1 + .05 * n2)[:, None], "#8f8d88", .22 * smoothstep((n1 + .5 * n2 + .2) / 1.0)), 0, 1))
    for k in ("LeftBoot", "RightBoot"): V, F, _c, *r = s.P[k]; s.P[k] = (V, F, "#5a5957", *r)


def tommy(s):
    """The gun of the cannery men: ribbed barrel, drum, two grips; the stock is sawn off so that it goes under a coat."""
    c, ax, pal, d = s.fist("Right", .016); fw, up = d, ax; side = np.cross(fw, up); o = c + up * .066; L = [block(o + fw * .035, fw, up, side, .150, .024, .017), block(o - fw * .010 + up * -.052, up, fw, side, .044, .015, .013)]; tube = lambda a, b, r, n=14: f.tube(np.array([a, b]), r, n)
    L += [tube(o + fw * .18, o + fw * .43, .0085), tube(o + fw * .43, o + fw * .475, .0135)] + [tube(o + fw * (.195 + .012 * i), o + fw * (.200 + .012 * i), .0140) for i in range(13)] + [block(o + fw * .455 + up * .018, up, fw, side, .009, .004, .002), block(o + up * .034 + fw * -.07, up, fw, side, .012, .004, .010)]; s.P.put("gun_R", *f.join(L), "#2b2b2d", 0, 0, .42, .8)
    q = o + fw * .115 - up * .052; R = [q + side * k * .024 for k in (-1, 1)]; s.P.put("drum_R", *f.join([f.tube(np.array([R[0], R[1]]), .050, 28), f.tube(np.array([R[0] - side * .004, R[1] + side * .004]), .036, 24), f.tube(np.array([R[0] - side * .007, R[1] + side * .007]), .010, 10)]), "#303033", 0, 0, .4, .8)
    s.P.put("wood_R", *f.join([block(o + fw * .250 - up * .040, up + fw * .12, fw, side, .040, .015, .013, .3), block(o - fw * .008 - up * .058, up, fw, side, .046, .018, .0155, .3)]), "#4a2f1f", 0, 0, .55)


def mask(s):
    """Fish skin over the face, cut and sewn in the cannery: two holes to see through, slits where the cheeks breathe."""
    b, J = s.b, s.J; q = b.V - J["Head"]; hd = b.bone(("Head", "Jaw")) > .5; e = np.minimum(*[(((q[:, [0, 2]] - [sx * .0335, .055]) / [.0165, .0085]) ** 2).sum(1) for sx in (1, -1)]); r = ((q[:, 0] / .074) ** 4 + ((q[:, 2] - .020) / .088) ** 4); on = hd & (q[:, 1] < -.045) & (r < 1) & (e > 1); F = b.F[on[b.F].all(1)]; u = np.unique(F); m = np.full(len(on), -1); m[u] = np.arange(len(u)); V = b.V[u]; N = b.N[u]; p = q[u]
    row = p[:, 2] / .0075; i = np.floor(row); x = p[:, 0] / .0095 + .5 * (i % 2); fx = np.abs(x - np.round(x)) * 2; edge = np.clip((row - i) - .75 * fx ** 2, 0, 1); V = V + N * (.0062 + .0011 * edge + .003 * smoothstep((r[u] - .75) / .25) * 0)[:, None]; slit = sum(np.exp(-((p[:, 2] + .012 + .011 * k - .25 * (np.abs(p[:, 0]) - .045)) / .0020) ** 2) * np.exp(-((np.abs(p[:, 0]) - .047) / .012) ** 4) for k in range(3)); V = V - N * (.004 * slit)[:, None]
    s.P.put("mask", s.head(V), m[F], "#a8a596", .0012, 0, .35); rgb = np.tile(hexc("#a8a596"), (len(u), 1)) * (.62 + .45 * edge + .10 * noise(V, .03, 4))[:, None]; rgb = mix(rgb, "#6d6f68", .5 * smoothstep((r[u] - .55) / .4)); s.P.paint("mask", np.clip(mix(rgb, "#5a2f3c", .85 * np.clip(slit, 0, 1)), 0, 1), None, np.full(len(u), .34))


def gunman(s):
    s.base("#2b2c2e", "#9d927a"); s.tie("#1f2320"); s.coat_over("#3b3a30", "#24231f", throat=1.31, hem=.50, last=-.42, flare=(lambda a: 0 * a + .06,) * 2, ease_above=.028, ease_waist=.036, d=.014); s.stole(); s.dirt("coat", "#22211c", .5, .95); mask(s); s.short("#2a221c", seed=9, n=560)
    s.hat_("#2b2a28", [(.052, -.010), (.036, -.013), (.016, -.009), (.004, -.003), (.0015, .006), (.0015, .030), (-.002, .056), (-.008, .078), (-.020, .092), (-.040, .094), (-.070, .086)], lift=.085, back=.006, up=.004); tommy(s); s.LONG = ("coat",); s.finish(); s.cut_legs(.64)


class Hearer(Foe):
    """Pearl-pale, wet, the mouth sewn shut. The song comes out of the chest."""
    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); J, b = s.J, s.b; q = V - J["Head"]; hd = b.bone(("Head", "Jaw", "Neck")) > .4; n = noise(V, .045, 11); rgb = rgb * .35 + hexc("#a9aaa4") * .65 * (1 + .08 * n)[:, None]
        for sx in (1, -1): rgb = mix(rgb, "#4d4350", .55 * bump(q, [sx * .033, -.10, .045], .016) * hd)
        rgb = mix(rgb, "#4b3540", .65 * bump(q, [0, -.125, -.0185], [.026, .03, .005]) * hd)
        for S in ("Left", "Right"): rgb = mix(rgb, "#5d6068", .4 * b.bone(tuple(S + k for k in ("Thumb", "Index", "Middle", "Ring", "Little"))))
        return V, np.clip(rgb, 0, 1), glow, np.full(len(V), .38)

    def stitches(s):
        """Fishing line, eight crossings, pulled tight by an unsteady hand; the ends hang."""
        b, J = s.b, s.J; H = J["Head"]; V = b.V[(b.bone(("Head", "Jaw")) > .4) & (b.V[:, 1] < H[1] - .08)] - H; g = np.random.default_rng(4); L = []
        def at(x, z, h=.0012): d = np.hypot(V[:, 0] - x, V[:, 2] - z); k = d < .005; k = k if k.any() else d == d.min(); return H + [x, V[k][:, 1].min() - h, z]
        for i, x in enumerate(np.linspace(-.024, .024, 8)): t = g.uniform(-.003, .003); L.append(f.tube(np.array([at(x + t * k, -.0185 + .010 * k, h) for k, h in ((-1, -.001), (-.7, .0012), (0, .0024), (.7, .0012), (1, -.001))]), .00085, 5))
        e = at(-.024, -.0285); L += [f.tube(np.array([e, e + [-.003, -.003, -.018], e + [-.001, -.002, -.045]]), .0007, 5), f.tube(np.array([e, e + [.004, -.004, -.012], e + [.006, -.002, -.030]]), .0007, 5)]; v, F = f.join(L); s.P.put("stitches", s.head(v), F, "#26231f", 0, 0, .5)


def hearer(s):
    s.base("#33342f", "#7f7a69"); s.coat_over("#a9a491", "#6f6b5e", hem=.40, last=-.62, flare=(lambda a: 0 * a + .11,) * 2, folds=(8, .003, .030), sleeve=(1.0, 1.0), sleeve_ease=.034, cuff_ease=.060, ease_above=.034, ease_waist=.046, d=.014, cloth=dict(bend=.3, gsm=.45, bdamp=1.0, frames=60), collar=False); s.P.pop("scollar", None); s.stole(h=.016)
    V = np.asarray(s.P["coat"][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = s.P.vc["coat"][0]; wet = smoothstep((.70 + .14 * n1 - V[:, 2]) / .22); rgb = mix(rgb, "#5a5a4b", .72 * wet)
    for zt in (.74, .90): rgb = mix(rgb, "#d0c8b2", .6 * np.exp(-((V[:, 2] - zt - .040 * n1 - .008 * n2) / .007) ** 2))
    s.P.paint("coat", np.clip(rgb, 0, 1), None, np.clip(.88 - .35 * wet, .3, 1)); s.tear("coat", .9, .08, 7); s.short("#2d2a26", seed=22, n=620); s.stitches(); s.LONG = ("coat",); s.finish(); s.cut_legs(.58)


class Gutter(Drowned, Foe):
    """A cannery hand with the sea already in the throat."""
    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = Drowned.mark(s, V, rgb, glow, rough); b = s.b
        for S in ("Left", "Right"):  # long rubber gloves
            u = b.bone(tuple([S + "LowerArm", S + "Hand"] + [S + k for k in ("Thumb", "Index", "Middle", "Ring", "Little")])); H, E = s.J[S + "Hand"], s.J[S + "LowerArm"]; t = (V - H) @ (E - H) / ((E - H) @ (E - H)); w = smoothstep((.80 - t) / .02) * (u > .5); V = V + b.N * (.0022 * w + .0024 * np.exp(-((t - .785) / .018) ** 2) * (u > .5))[:, None]; n = noise(V, .03, 8); rgb = rgb * (1 - w[:, None]) + (hexc("#3b2923") * (1 + .18 * n)[:, None]) * w[:, None]; rough = rough * (1 - w) + .40 * w; glow = glow * (1 - w)
        return V, np.clip(rgb, 0, 1), glow, rough


def knives(s):
    for S, l in (("Right", .20), ("Left", .17)):
        c, ax, pal, d = s.fist(S, .010); ax = ax if S == "Right" else ax; k = "_" + S[0]; s.P.put("haft" + k, *block(c, ax, d, pal, .058, .011, .008, .3), "#6b5236", 0, 0, .7); t = np.linspace(0, 1, 16); w = .0105 * np.interp(t, [0, .1, .7, 1], [.8, 1, .75, .04]); e = np.array([c + ax * (.056 + l * a) + d * (.004 * np.sin(a * 2.4)) for a in t]); R = np.stack([e + d * w[:, None], e + pal * .0012, e - d * w[:, None], e - pal * .0012], 1); s.P.put("blade" + k, R.reshape(-1, 3), closed_rings(16, 4), "#8b8c88", 0, 0, .32, .9)


def gutter(s):
    s.TR = (.95, .058); s.base("#2c3034", "#6a6f6c", collar=False); s.coat_over("#565b58", "#33363a", hem=.88, last=-.30, sleeve=(.44, .44), collar=False, ease_above=.014, ease_waist=.018); s.P.pop("pshirt")
    X = np.concatenate([np.asarray(s.P[k][0], float) for k in ("coat", "ptrousers")]); hi, lo, n, m = 1.335, .46, 150, 61; G = []
    for z in np.linspace(hi, lo, n):
        w = np.interp(z, [lo, .95, 1.07, 1.16, hi], [.205, .190, .172, .120, .098]); x = np.linspace(-w, w, m); q = X[(np.abs(X[:, 2] - z) < .012) & (np.abs(X[:, 0]) < .24)]; y = np.array([q[np.abs(q[:, 0] - a) < .016][:, 1].min() if (np.abs(q[:, 0] - a) < .016).any() else np.nan for a in x]); ok = np.isfinite(y); y = np.interp(x, x[ok], y[ok])
        if z < .96: k = smoothstep((.96 - z) / .12); y = y * (1 - k) + np.minimum(y, y[m // 4:-(m // 4)].min() + .5 * x ** 2) * k
        G.append(np.stack([x, y - .010 - .055 * max(0, .95 - z), np.full(m, z)], 1))
    G = np.array(G)
    for _ in range(40): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]; G[:, 1:-1] = .25 * G[:, :-2] + .5 * G[:, 1:-1] + .25 * G[:, 2:]
    Fg = T.grid_faces(n, m); q = G.reshape(-1, 3)[Fg[:, :3]]; Fg = Fg if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else Fg[:, ::-1]; q = G.reshape(-1, 3)[Fg]; Fg = Fg[~((q[..., 2].max(1) < .80) & (np.abs(q[..., 0].mean(1)) < .0035 + .012 * np.clip(.80 - q[..., 2].mean(1), 0, 1)))]  # split between the legs, as the gutting crews wear it
    V, F, *r = s.P["coat"]; V = np.asarray(V, float); mid = V[np.abs(V[:, 2] - 1.0) < .03][:, 1].mean(); s.P["coat"] = (V, [t for t in F if not (V[list(t), 2].max() < 1.055 and np.abs(V[list(t), 0]).max() < .165 and V[list(t), 1].mean() < mid)], *r)
    s.P.put("apron", G.reshape(-1, 3), Fg, "#3a3b35", .0030, 1, .42); s.band("aband", 1.075, "#2c2a24", h=.016)
    v, F = s.over(.082, 1.315, .020, .008, 90, 4, ("coat",), meet=.010); s.P.put("bib", v, F, "#2c2a24", .0024, 1, .5)
    k = np.array([[G[i, j] + [0, -.0045, 0] for j in np.linspace(40, 50, 5).astype(int)] for i in np.linspace(14, 21, 4).astype(int)]); Ft = T.grid_faces(4, 5); q = k.reshape(-1, 3)[Ft[:, :3]]; Ft = Ft if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else Ft[:, ::-1]; s.P.put("tag", k.reshape(-1, 3), Ft, "#a39a80", .0014, 1, .7)
    V = np.asarray(s.P["apron"][0], float); n1, n2, n3 = noise(V, .11, 13), noise(V, .016, 14), noise(V, .05, 15); lap = np.exp(-((V[:, 2] - .90) / .20) ** 2); rgb = np.tile(hexc("#3a3b35"), (len(V), 1)) * (1 + .10 * n1)[:, None]; rgb = mix(rgb, "#3f2823", .55 * smoothstep((n1 + .4 * n3 + .5 * lap - .35) / .5)); s.P.paint("apron", np.clip(mix(rgb, "#8b8d86", .40 * smoothstep((n2 + .30 * lap - .80) / .14)), 0, 1), None, np.full(len(V), .40))
    s.short("#24231f", seed=15, n=420); knives(s); s.tuck("ptrousers", "coat"); s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .05)


_b = Pe.SPEC["npc_townsfolk_male"]; grip = (96, 98, 100, 102, 44); loose = (24, 32, 38, 46, 14); fix = lambda *S: [a + k for a in S for k in FINGERS]
SPEC = dict(
    enemy_grey_husk=(Husk, dict(_b, dress=husk, height=1.70, skin="#8b8a86", stubble=0, hair="#6e6d6a", prop={**_b["prop"], "Spine": (.95, 1, .92), "UpperArm": (.88, 1.06, .88), "LowerArm": (.90, 1.05, .90)}, face=[((.046, -.078, -.018), .028, -.007, (1, 1, 1.2)), ((.050, -.090, .018), .016, .004, (1, 1, .8)), ((.036, -.102, .070), .016, .004, (1.4, 1, .6))])),
    enemy_congregation_gunman=(Foe, dict(_b, dress=gunman, height=1.80, hair="#2a221c", hands={"Right": (86, 90, 96, 100, 40), "Left": (52, 56, 60, 64, 26)}, fixed=fix("Right"))),
    enemy_hearer=(Hearer, dict(_b, dress=hearer, height=1.70, stubble=.3, hair="#2d2a26", prop={**_b["prop"], "Spine": (.98, 1, 1.0)}, face=[((.046, -.078, -.018), .026, -.005, (1, 1, 1.2)), ((.050, -.090, .018), .016, .003, (1, 1, .8))])),
    enemy_gill_gutter=(Gutter, dict(_b, dress=gutter, height=1.60, skin="#9a9c86", stubble=0, hands={"Right": grip, "Left": grip}, fixed=fix("Right", "Left"), prop={**_b["prop"], "Spine": (.90, 1, .90), "Hips": (.94, 1, .92), "UpperArm": (.86, 1.10, .86), "LowerArm": (.92, 1.10, .92), "UpperLeg": (.86, 1.04, .88)}, face=[((.046, -.078, -.018), .028, -.007, (1, 1, 1.2)), ((.050, -.090, .018), .018, .004, (1, 1, .8)), ((.0, -.100, -.066), .024, -.004, (1.2, 1, .8))])))
for i, (c, sp) in SPEC.items(): sp["id"] = i
