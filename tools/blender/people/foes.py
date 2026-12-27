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
        if k in ("stole", "bib", "tag", "flower", "chain", "orphrey", "cork", "lid", "anchorchain", "lead", "chasuble", "pillar", "amice") and "coat" in done: return under("coat")
        if k == "apron" and "coat" in done and "apron" in s.LONG: out = under("coat")
        elif k == "apron" and "coat" in done: t = smoothstep((1.03 - V[:, 2]) / .10)[:, None]; return under("coat") * (1 - t) + under("ptrousers") * t
        if k == "coat":  # a cuff goes with the forearm, never with the fingers
            for S in ("Left", "Right"): c = [i for i, q in enumerate(names) if q.startswith(S) and any(a in q for a in ("Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]; out[:, names.index(S + "LowerArm")] += out[:, c].sum(1); out[:, c] = 0
        if k in s.LONG: out = s.bell(out, V, names, *getattr(s, "BELL", (.90, .14)))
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

    def stole(s, x=.074, h=.007, z0=.70):
        """The Congregation's: green of old weed, a knot worked into both ends."""
        v, F = s.over(x, z0, .066, h, meet=.034); v = np.asarray(v, float).copy(); lo = smoothstep((1.30 - v[:, 2]) / .30); sd = np.sign(v[:, 0]); front_ = v[:, 1] < 0; u_ = (np.abs(v[:, 0]) - x) / .033; v[:, 1] -= front_ * lo * (.0060 * np.sin(v[:, 2] * 15 + sd * 1.4) + .0050 * np.sin(u_ * 2.6 + v[:, 2] * 7 + sd) + .0060); v[:, 0] += front_ * lo * (.0080 * np.sin(v[:, 2] * 8.5 + sd * 2.0) + sd * .010 * lo); v[:, 2] += front_ * smoothstep((z0 + .10 - v[:, 2]) / .10) * (.012 * sd + .008 * u_)  # it hangs from the neck and has been wet: it waves, and its ends are not level
        s.P.put("stole", v, F, "#33392f", .0022, 1, .85); n = noise(v, .05, 9); z = v[:, 2] - z0 + .70; e = np.exp(-((z - .765) / .004) ** 2) + np.exp(-((z - .845) / .004) ** 2) + np.exp(-((np.abs(z - .805) - .020 * np.abs(np.sin((np.abs(v[:, 0]) - x) * 95))) / .004) ** 2) * (np.abs(z - .805) < .026); s.P.paint("stole", np.clip(mix(np.tile(hexc("#33392f"), (len(v), 1)) * (1 + .12 * n)[:, None], "#8f8468", np.clip(e, 0, 1) * .75), 0, 1))

    def baldric(s, col="#8b836f", edge="#1b1b1c", w=.074, h=.0035, n=110, m=11):
        """The broad linen sash the men at a funeral wear, from one shoulder to the other hip."""
        ids = np.concatenate([p["id"].ravel() for k, p in s.g.panels.items() if "Sleeve" not in k]); X = np.asarray(s.V)[ids[ids >= 0]]; J = s.J2; top = np.array([-.118, 0, J["UpperChest"][2] + .10]); low = np.array([.175, 0, J["Hips"][2] + .07]); c = (top + low) / 2; c[1] = X[np.abs(X[:, 2] - c[2]) < .02][:, 1].mean(); a = top - low; a /= np.linalg.norm(a); b = np.array([0, -1.0, 0]); nn = np.cross(a, b); th = np.linspace(0, 2 * np.pi, n, endpoint=False); G = np.zeros((n, m, 3)); q = X - c; off = q @ nn; al = np.arctan2(q @ b, q @ a); r = np.hypot(q @ a, q @ b)
        for k, u in enumerate(np.linspace(-.5, .5, m)):
            near = np.abs(off - u * w) < .012; R = np.array([r[near & (np.abs(np.angle(np.exp(1j * (al - t)))) < .07)].max() if (near & (np.abs(np.angle(np.exp(1j * (al - t)))) < .07)).any() else np.nan for t in th]); ok = np.isfinite(R); R = np.interp(th, th[ok], R[ok], period=2 * np.pi); G[:, k] = R[:, None]
        R = G[..., 0]
        for _ in range(8): R = .25 * np.roll(R, 1, 0) + .5 * R + .25 * np.roll(R, -1, 0); R[:, 1:-1] = .25 * R[:, :-2] + .5 * R[:, 1:-1] + .25 * R[:, 2:]
        R = R + h + .0022 * np.sin(np.linspace(0, 9, m))[None] * (1 + .5 * np.sin(th * 3))[:, None]; V = c + a * (R * np.cos(th)[:, None])[..., None] + b * (R * np.sin(th)[:, None])[..., None] + nn * (np.linspace(-.5, .5, m) * w)[None, :, None]; i = np.arange(n * m).reshape(n, m); j = np.roll(i, -1, 0); F = np.stack([i[:, :-1], i[:, 1:], j[:, 1:], j[:, :-1]], -1).reshape(-1, 4); v = V.reshape(-1, 3); e = v[F[:, :3]]; o = e.mean(1) - c; F = F if (np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]) * o).sum() > 0 else F[:, ::-1]; u = np.tile(np.abs(np.linspace(-1, 1, m)), n); s.P.put("orphrey", v, F, col, .0016, 1, .9); s.P.paint("orphrey", np.clip(mix(np.tile(hexc(col), (len(v), 1)) * (1 + .10 * noise(v, .06, 5))[:, None], edge, (u > .75) * .95), 0, 1))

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
    s.base("#56524b", "#918d84"); s.vest("#5f5449", buttons=(1.27,), hem=.93, waist=.026); s.P.pop("buttons"); s.short("#6e6d6a", seed=15, n=620); s.P.paint("hair", np.clip(hexc("#5f5e5b") + .18 * (s.P.vc["hair"][0] - hexc("#5f5e5b")), 0, 1)); s.scalp(col="#53524f"); s.tear("ptrousers", 1.0, .11, 4); s.tear("coat", 1.0, .022, 9); s.finish(True)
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
    s.base("#33342f", "#7f7a69"); s.coat_over("#8b8571", "#5e5a4d", hem=.40, last=-.62, flare=(lambda a: 0 * a + .11,) * 2, folds=(8, .003, .030), sleeve=(1.0, 1.0), sleeve_ease=.024, cuff_ease=.060, ease_above=.034, ease_waist=.046, d=.014, cloth=dict(bend=.3, gsm=.45, bdamp=1.0, frames=60), collar=False); s.P.pop("scollar", None); s.stole(h=.022)
    V = np.asarray(s.P["coat"][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = s.P.vc["coat"][0]; wet = smoothstep((.70 + .14 * n1 - V[:, 2]) / .22); rgb = mix(rgb, "#5a5a4b", .72 * wet)
    for zt in (.74, .90): rgb = mix(rgb, "#aaa28a", .6 * np.exp(-((V[:, 2] - zt - .040 * n1 - .008 * n2) / .007) ** 2))
    s.P.paint("coat", np.clip(rgb, 0, 1), None, np.clip(.95 - .16 * wet, .3, 1)); s.tear("coat", .9, .08, 7); s.short("#2d2a26", seed=22, n=620); s.stitches(); s.LONG = ("coat",); s.finish(); s.cut_legs(.58)


class Gutter(Drowned, Foe):
    """A cannery hand with the sea already in the throat."""
    LONG = ()

    def cloth_weights(s, k, V, F, W, B, names):
        """The apron hangs from the waist as one piece; where a thigh comes forward it takes the cloth with it."""
        out = super().cloth_weights(k, V, F, W, B, names)
        if k == "apron":
            V = np.asarray(V, float); X, w = s.done["coat"]; d, i = T.cKDTree(X).query(V, k=6); q = 1 / (d + .004) ** 2; up = (w[i] * (q / q.sum(1, keepdims=True))[..., None]).sum(1); leg = [names.index(n) for n in ("Hips", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")]; fr = np.nonzero((B[:, 1] < s.J2["Hips"][1]) & (W[:, leg].sum(1) > .8) & (B[:, 2] < 1.16))[0]
            d, i = T.cKDTree(B[fr][:, [0, 2]]).query(V[:, [0, 2]], k=10); q = 1 / (d + .008) ** 2; dn = (W[fr[i]] * (q / q.sum(1, keepdims=True))[..., None]).sum(1)  # it moves as the leg behind it does, so the leg cannot come through
            e = np.unique(np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in F]), 1), axis=0); n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1)[:, None]
            t = smoothstep((1.10 - V[:, 2]) / .10)[:, None]; out = up * (1 - t) + dn * t
            for _ in range(20): acc = np.zeros_like(out); [np.add.at(acc, e[:, x], out[e[:, 1 - x]]) for x in (0, 1)]; out = .5 * out + .5 * acc / n
            out /= out.sum(1, keepdims=True); s.done[k] = (V, out)
        return out

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = Drowned.mark(s, V, rgb, glow, rough); b = s.b
        for S in ("Left", "Right"):  # long rubber gloves
            u = b.bone(tuple([S + "LowerArm", S + "Hand"] + [S + k for k in ("Thumb", "Index", "Middle", "Ring", "Little")])); H, E = s.J[S + "Hand"], s.J[S + "LowerArm"]; t = (V - H) @ (E - H) / ((E - H) @ (E - H)); w = smoothstep((.80 - t) / .02) * (u > .5); V = V + b.N * (.0022 * w + .0024 * np.exp(-((t - .785) / .018) ** 2) * (u > .5))[:, None]; n = noise(V, .03, 8); rgb = rgb * (1 - w[:, None]) + (hexc(getattr(s, "GLOVE", "#3b2923")) * (1 + .18 * n)[:, None]) * w[:, None]; rough = rough * (1 - w) + .40 * w; glow = glow * (1 - w)
        return V, np.clip(rgb, 0, 1), glow, rough


def knives(s):
    for S, l in (("Right", .20), ("Left", .17)):
        c, ax, pal, d = s.fist(S, .010); ax = ax if S == "Right" else ax; k = "_" + S[0]; s.P.put("haft" + k, *block(c, ax, d, pal, .058, .011, .008, .3), "#6b5236", 0, 0, .7); t = np.linspace(0, 1, 16); w = .0105 * np.interp(t, [0, .1, .7, 1], [.8, 1, .75, .04]); e = np.array([c + ax * (.056 + l * a) + d * (.004 * np.sin(a * 2.4)) for a in t]); R = np.stack([e + d * w[:, None], e + pal * .0012, e - d * w[:, None], e - pal * .0012], 1); s.P.put("blade" + k, R.reshape(-1, 3), closed_rings(16, 4), "#8b8c88", 0, 0, .32, .9)


def gutter(s):
    s.TR = (.95, .058); s.base("#2c3034", "#6a6f6c", collar=False); s.coat_over("#565b58", "#33363a", hem=.88, last=-.30, sleeve=(.44, .44), collar=False, ease_above=.014, ease_waist=.018); s.P.pop("pshirt")
    X = np.concatenate([V[(V[:, 2] > 1.075) if k == "coat" else (V[:, 2] < 1.10)] for k in ("coat", "ptrousers") for V in [np.asarray(s.P[k][0], float)]]); hi, lo, n, m = 1.335, .46, 150, 61; G = []
    for z in np.linspace(hi, lo, n):
        w = np.interp(z, [lo, .95, 1.07, 1.16, hi], [.205, .190, .172, .120, .098]); x = np.linspace(-w, w, m); q = X[(np.abs(X[:, 2] - z) < .012) & (np.abs(X[:, 0]) < .24)]; y = np.array([q[np.abs(q[:, 0] - a) < .016][:, 1].min() if (np.abs(q[:, 0] - a) < .016).any() else np.nan for a in x]); ok = np.isfinite(y); y = np.interp(x, x[ok], y[ok])
        if z < .96: k = smoothstep((.96 - z) / .12); y = y * (1 - k) + np.minimum(y, y[m // 4:-(m // 4)].min() + .5 * x ** 2) * k
        G.append(np.stack([x, y - .013 - .010 * smoothstep((1.06 - z) / .06) - .075 * max(0, .98 - z), np.full(m, z)], 1))
    G = np.array(G)
    for _ in range(40): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]; G[:, 1:-1] = .25 * G[:, :-2] + .5 * G[:, 1:-1] + .25 * G[:, 2:]
    d = smoothstep((.98 - G[..., 2]) / .40); x = G[..., 0]  # oilcloth: few folds, deep ones, from the string down; the hem is worn uneven
    G[..., 1] -= d * (.017 * np.sin(x * 34 + .7 + 1.1 * (1 - d)) + .008 * np.sin(x * 71 + 2.0) + .030); G[..., 0] *= 1 - .05 * d * np.cos(x * 34 + .7); G[..., 2] += d ** 3 * (.012 * np.sin(x * 23 + 1) + .006 * np.sin(x * 61))
    Fg = T.grid_faces(n, m); q = G.reshape(-1, 3)[Fg[:, :3]]; Fg = Fg if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else Fg[:, ::-1]
    Gv = G.reshape(-1, 3)
    s.P.put("apron", Gv, Fg, "#3a3b35", .0030, 1, .42); s.band("aband", 1.075, "#2c2a24", h=.016)
    v, F = s.over(.082, 1.315, .020, .008, 90, 4, ("coat",), meet=.010); s.P.put("bib", v, F, "#2c2a24", .0024, 1, .5)
    V = np.asarray(s.P["apron"][0], float); n1, n2, n3 = noise(V, .11, 13), noise(V, .016, 14), noise(V, .05, 15); lap = np.exp(-((V[:, 2] - .90) / .20) ** 2); rgb = np.tile(hexc("#3a3b35"), (len(V), 1)) * (1 + .10 * n1)[:, None]; rgb = mix(rgb, "#3f2823", .55 * smoothstep((n1 + .4 * n3 + .5 * lap - .35) / .5)); s.P.paint("apron", np.clip(mix(rgb, "#8b8d86", .40 * smoothstep((n2 + .30 * lap - .80) / .14)), 0, 1), None, np.clip(.70 + .16 * n3 - .10 * smoothstep((.62 - V[:, 2]) / .15), .5, .92))
    s.short("#24231f", seed=15, n=420); knives(s); s.tuck("ptrousers", "coat"); s.tuck("ptrousers", "apron", .060, .020)
    for k, z1, gap in (("coat", 1.10, .022), ("ptrousers", 1.12, .032)):  # shirt and trousers lie flat behind the apron
        V, *r = s.P[k]; V = np.asarray(V, float).copy(); m = np.nonzero((V[:, 2] < z1) & (V[:, 2] > lo + .02) & (V[:, 1] < s.J2["Hips"][1]))[0]; d, i = T.cKDTree(Gv[:, [0, 2]]).query(V[m][:, [0, 2]]); on = d < .012; m, i = m[on], i[on]; V[m, 1] = np.maximum(V[m, 1], Gv[i, 1] + gap * smoothstep((z1 - V[m, 2]) / .03)); s.P[k] = (V.astype(np.float32), *r)
    s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .05);


def pearl(s, V, rgb, rough):
    """Cold wet skin with the mouth dark from the thread."""
    J, b = s.J, s.b; q = V - J["Head"]; hd = b.bone(("Head", "Jaw", "Neck")) > .4; n = noise(V, .045, 11); rgb = rgb * .35 + hexc("#a9aaa4") * .65 * (1 + .08 * n)[:, None]
    for sx in (1, -1): rgb = mix(rgb, "#4d4350", .55 * bump(q, [sx * .033, -.10, .045], .016) * hd)
    rgb = mix(rgb, "#4b3540", .65 * bump(q, [0, -.125, -.0185], [.026, .03, .005]) * hd); return np.clip(rgb, 0, 1), np.full(len(V), .38)


class Nell(Woman):
    stitches = Hearer.stitches

    def mark(s, V, rgb, glow, rough): V, rgb, glow, rough = super().mark(V, rgb, glow, rough); rgb, rough = pearl(s, V, rgb, rough); return V, rgb, glow, rough


def nell(s):
    s.skin(); s.eyes(); s.boots(); s.dress_("#4a5257", "#2e3336", hem=.22, flare=.11, waist=.022, buttons=(1.42, 1.37, 1.32, 1.27, 1.22)); s.apron("#7d7663"); s.bob(s.spec["hair"], .12, low=-.085, off=.010); s.stitches(); V = np.asarray(s.P["coat"][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); vc = s.P.vc.get("coat"); rgb = vc[0] if vc else np.tile(hexc("#4a5257"), (len(V), 1)); wet = smoothstep((.62 + .14 * n1 - V[:, 2]) / .25); rgb = mix(rgb, "#23292b", .65 * wet)
    for zt in (.66, .80): rgb = mix(rgb, "#a9a48f", .45 * np.exp(-((V[:, 2] - zt - .040 * n1 - .008 * n2) / .006) ** 2))
    s.P.paint("coat", np.clip(rgb, 0, 1), None, np.clip(.85 - .35 * wet, .3, 1)); s.inside("body", low=1.30); s.hide("body", ["coat"], .030); s.under_apron()


class Usher(Foe):
    """No face. Skin like glazed china, black gloves, a coat for funerals."""
    def mark(s, V, rgb, glow, rough):
        b = s.b; n = noise(V, .06, 4); rgb = np.tile(hexc("#a8a29a"), (len(V), 1)) * (1 + .04 * n)[:, None]
        for S in ("Left", "Right"): u = b.bone(tuple([S + "Hand"] + [S + k for k in ("Thumb", "Index", "Middle", "Ring", "Little")])); H, E = s.J[S + "Hand"], s.J[S + "LowerArm"]; t = (V - H) @ (E - H) / ((E - H) @ (E - H)); w = smoothstep((.16 - t) / .02) * (b.bone((S + "LowerArm",)) + u > .5); V = V + b.N * (.0012 * w)[:, None]; rgb = mix(rgb, "#1b1b1d", w); rough = rough * (1 - w) + .5 * w
        s.grid = x, z, y, r = s.smooth_face(); q = V - s.J["Head"]; far = np.hypot(q[:, 0] / .053, (q[:, 2] - .012) / .100); on = (b.bone(("Head", "Jaw")) > .4) & (q[:, 1] < -.02) & (far < .95); i = T.cKDTree(np.stack([x.ravel(), z.ravel()], 1)).query(q[on][:, [0, 2]], k=4)[1]; V = V.copy(); V[on, 1] = s.J["Head"][1] + y.ravel()[i].mean(1) + .0004; s.gone = V[on & (far < .84)]
        return V, np.clip(rgb, 0, 1), glow * 0, np.where(b.bone(("Head", "Jaw", "Neck")) > .5, .58, rough)

    def smooth_face(s):
        """The front of the head as a height map, relaxed until nothing of a face is left; its edge is the head itself."""
        b, J = s.b, s.J; V = b.V[b.bone(("Head", "Jaw")) > .4] - J["Head"]; V = V[V[:, 1] < .02]; n = 71; x, z = np.meshgrid(np.linspace(-.080, .080, n), np.linspace(-.100, .120, n)); D = T.cKDTree(V[:, [0, 2]]); y = np.array([V[q][:, 1].min() if (q := D.query_ball_point(p, .006)) else V[D.query(p)[1], 1] for p in np.stack([x.ravel(), z.ravel()], 1)]).reshape(n, n); r = np.hypot(x / .053, (z - .012) / .100); y0 = y.copy()
        for _ in range(40): q = np.pad(y, 1, "edge"); y = np.where(r < .97, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4, y0)
        core = (np.abs(x) < .03) & (np.abs(z) < .06); lack = max(0, (y[core] - y0[core]).max() * .45); y = y - lack * np.clip(1 - r ** 2, 0, 1); return x, z, y, r

    def blank(s):
        """Where a face should be the skin has been drawn shut like a curtain: folds from the brow to the chin, gathered to one crooked line. The head under it is pressed to the same shape."""
        x, z, y, r = s.grid; n = 141; x1, z1 = np.linspace(-.080, .080, 71), np.linspace(-.100, .120, 71); X_, Z_ = np.meshgrid(np.linspace(-.080, .080, n), np.linspace(-.100, .120, n)); from scipy.interpolate import RegularGridInterpolator as RG; pt = np.stack([Z_, X_], -1); y, r = (RG((z1, x1), q)(pt) for q in (y, r)); x, z = X_, Z_
        mid = .006 * np.sin(z * 34 + .6) + .003 * np.sin(z * 90); u = x - mid; wd = .30 + .70 * smoothstep(np.abs(z - .005) / .085); ph = np.sign(u) * (np.abs(u) / (.053 * wd)) ** .8 * 15 + .7 * np.sin(z * 40 + 3 * np.sign(u)); fold = np.sin(ph) * smoothstep((.98 - r) / .30) * np.exp(-(np.abs(u) / .040) ** 2); seam = np.exp(-(u / .0032) ** 2) * smoothstep((.80 - r) / .25); y = y - .0030 * fold + .0095 * seam - .0045 * np.exp(-((np.abs(u) - .0085) / .0055) ** 2) * smoothstep((.90 - r) / .3); s.fold = (fold, seam)
        G = np.stack([x, y - .0008 + .0014 * smoothstep((r - .74) / .24), z], -1); n = len(x); Fg = T.grid_faces(n, n); P = G.reshape(-1, 3); Fg = Fg[r.reshape(-1)[Fg].max(1) < 1.0]; q = P[Fg[:, :3]]; Fg = Fg if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else Fg[:, ::-1]; s.P.put("mask", s.head(s.J["Head"] + P), Fg, "#a8a29a", 0, 0, .58); fo, se = (q.ravel() for q in s.fold); c_ = np.tile(hexc("#a8a29a"), (len(P), 1)) * (1 + .04 * noise(P, .03, 4) + .10 * np.minimum(fo, 0))[:, None]; s.P.paint("mask", np.clip(mix(mix(c_, "#7c6a66", .35 * np.clip(-fo, 0, 1)), "#241a1c", .92 * se), 0, 1))
        B, F, *k = s.P["body"]; d = T.cKDTree(s.head(s.gone)).query(np.asarray(B, float))[0] < .002; s.P["body"] = (B, [t for t in F if not d[list(t)].all()], *k)

    def cutaway(s, top=1.05, front=.955, back=.40):
        """The fronts curve away from the waist into two long tails."""
        V, F, *r = s.P["coat"]; V = np.asarray(V, float).copy(); lo = V[np.abs(V[:, 0]) < .2][:, 2].min(); on = (V[:, 2] < top) & (np.abs(V[:, 0]) < np.where(V[:, 2] > .70, .205, .30)); c = V[on][:, 1].mean(); a = np.degrees(np.abs(np.arctan2(V[:, 0], -(V[:, 1] - c)))); h = front + (back - front) * smoothstep((a - 12) / 118) ** 1.2; U = np.stack([np.sin(np.radians(a)) * np.sign(V[:, 0]) * .2, -np.cos(np.radians(a)) * .2, V[:, 2]], 1); new = h[on] + (V[on, 2] - lo) * (top - h[on]) / (top - lo); near = np.abs(V[:, 0]) < np.where(V[:, 2] > .70, .205, .30); X = V[near]; d, i = T.cKDTree(U[near]).query(np.column_stack([U[on][:, :2], new]), k=5); w = 1 / (d + .003); w /= w.sum(1, keepdims=True); V[on, :2] = (X[i][..., :2] * w[..., None]).sum(1); V[on, 2] = new; s.P["coat"] = (V.astype(np.float32), F, *r)


def crape(s, col="#1a1a1c"):
    """The band of a hired mourner: black gauze tied round the hat, both ends hanging down the back."""
    H = s.J["Head"]; L = []
    for x0, x1, l in ((-.020, -.040, .34), (.018, .030, .27)):
        t = np.linspace(0, 1, 34); w = np.linspace(-1, 1, 7); G = np.array([[H + [x0 + (x1 - x0) * a + b * (.020 + .012 * a), .112 + .046 * np.sin(np.pi * min(a * 1.2, 1) / 2) + .006 * np.sin(b * 4 + a * 9), .104 - l * a - .004 * b * b] for b in w] for a in t]); Fg = T.grid_faces(34, 7); q = G.reshape(-1, 3)[Fg[:, :3]]; Fg = Fg if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() > 0 else Fg[:, ::-1]; L.append((G.reshape(-1, 3), Fg))
    v, F = f.join(L); s.P.put("crape", s.head(v), F, col, .0014, 1, .9)


def book(s, S="Left"):
    c, ax, pal, d = s.fist(S, .006); o = c + d * .030 + pal * .004; k = "_" + S[0]; s.P.put("book" + k, *f.join([block(o + pal * q, d, ax, pal, .088, .060, .0022, .3) for q in (-.0125, .0125)] + [block(o - ax * .060, d, pal, ax, .088, .0145, .0022, .3)]), "#1f1d1c", 0, 0, .6); s.P.put("pages" + k, *block(o + ax * .001, d, ax, pal, .084, .056, .0100, .05), "#8f866f", 0, 0, .9)


def usher(s):
    s.base("#33353a", "#a8a294"); s.tie("#4b4d52"); s.coat_over("#232a26", "#181b1a", throat=1.31, hem=.40, last=-.03, flare=(lambda a: 0 * a + .03,) * 2, ease_above=.016, ease_waist=.018, d=.012); s.cutaway(); s.baldric(); s.coatbuttons((1.22, 1.14), r=.009, loose=-1); s.blank(); [s.P.pop(k) for k in ("eyeLeft", "eyeRight")]; s.hat_("#1c1c1e", [(.046, -.004), (.034, -.011), (.016, -.010), (.004, -.004), (.0015, .006), (.0010, .028), (-.002, .050), (-.007, .070), (-.016, .083), (-.032, .091), (-.052, .094), (-.072, .095)], lift=.080, back=.006, up=.010); crape(s); s.rigid = dict(crape="Head"); book(s); g = np.random.default_rng(3); L = []; X, N = s.panel("LeftFront"); zs = s.g.panels["LeftFront"]["X"][:, 0, 2]; o = s.on(X, N, np.interp(-1.345, -zs, np.arange(len(zs))), .085, .012)
    for i in range(26): v = g.normal(size=3) * [1, .5, 1]; v[1] = -abs(v[1]) - .3; v /= np.linalg.norm(v); L.append(f.tube(np.array([o, o + v * .010, o + v * .018 + g.normal(0, .002, 3)]), np.array([.002, .0052, .0030]), 6))
    v, F = f.join(L); s.P.put("flower", v, F, "#8d8a84", 0, 0, .9); s.LONG = ("coat",); s.tuck("ptrousers", "coat"); keep = s.P["ptrousers"]; s.finish(); s.P["ptrousers"] = keep; s.P.vc.pop("ptrousers", None)


class Deacon(Foe):
    def mark(s, V, rgb, glow, rough):
        """Ashen; under the brim the eyes lie in a shadow that no lamp clears."""
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); q = V - s.J["Head"]; hd = s.b.bone(("Head", "Jaw")) > .4; ash = (s.b.bone(("Head", "Jaw", "Neck")) > .4) * .72; rgb = mix(rgb, "#86847c", ash); w = hd * smoothstep((-q[:, 1] + .01) / .05) * smoothstep((q[:, 2] - .008) / .040) * .80; return V, np.clip(rgb * (1 - w[:, None]) + rgb * np.array([.20, .20, .21]) * w[:, None], 0, 1), glow * (1 - w), rough * (1 - w) + .85 * w

    def eyes(s):
        super().eyes()
        for S in ("Left", "Right"): s.P.paint("eye" + S, np.tile(hexc("#1b1a19"), (len(s.P["eye" + S][0]), 1)))


def lantern(s, S="Left"):
    """A ship's lantern on three links of chain. The flame is the Hue."""
    c, ax, pal, d = s.fist(S, .010); L = []; k = "_" + S[0]; ring = lambda o, a, b, r, w, n=22: f.tube(np.array([o + a * r * np.cos(t) + b * r * np.sin(t) for t in np.linspace(0, 2 * np.pi, n)]), w, 7)
    L.append(f.tube(np.array([c - ax * .055, c + ax * .055]), .0085, 10))
    for i in range(5): L.append(ring(c + d * (.030 + .034 * i), d, pal if i % 2 else ax, .021, .0042))
    t0 = c + d * .185; a, b = ax, pal; lathe = lambda prof, n=24: (lambda R: (R.reshape(-1, 3), closed_rings(len(prof), n)))(np.array([[t0 + d * h + r_ * (a * np.cos(t) + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)] for r_, h in prof]))
    L += [ring(t0 + d * -.004, d, ax, .020, .0045), lathe([(.004, .010), (.026, .014), (.030, .030), (.036, .034), (.070, .062), (.078, .068), (.078, .076), (.060, .078)]), lathe([(.058, .232), (.078, .234), (.080, .246), (.076, .262), (.050, .268), (.004, .270)])]
    for t in np.linspace(0, 2 * np.pi, 6, endpoint=False): e = a * np.cos(t) + b * np.sin(t); L.append(f.tube(np.array([t0 + e * .072 + d * .072, t0 + e * .076 + d * .155, t0 + e * .072 + d * .238]), .0042, 6))
    L += [ring(t0 + d * h, a, b, .075, .0034, 26) for h in (.125, .185)]; s.P.put("lantern" + k, *f.join(L), "#4d4026", 0, 0, .5, .8); v, F = lathe([(.004, .080), (.030, .085), (.046, .110), (.050, .155), (.046, .200), (.030, .226), (.004, .230)]); h = (v - t0) @ d; n = noise(v, .03, 5); s.P.put("flame" + k, v, F, "#6d5a86", 0, 0, .2); s.P.paint("flame" + k, np.tile(hexc("#8a78a0"), (len(v), 1)), np.clip(.55 + .35 * np.exp(-((h - .165) / .04) ** 2) + .15 * n, 0, 1))


def canhook(s, S="Right"):
    c, ax, pal, d = s.fist(S, .012); k = "_" + S[0]; s.P.put("haft" + k, *block(c, ax, d, pal, .062, .013, .012, .35), "#4a3524", 0, 0, .6); q = T.resample(spline([c, c + d * .07, c + d * .15 + pal * .004, c + d * .205 + pal * .035, c + d * .200 + pal * .085, c + d * .155 + pal * .108, c + d * .115 + pal * .100], 60), 44); s.P.put("blade" + k, *f.tube(q, np.interp(np.linspace(0, 1, 44), [0, .7, 1], [.0125, .0115, .0022]), 10), "#8d8c86", 0, 0, .35, .9)


def deacon(s):
    s.base("#26272a", "#2a2b2e"); V, F, _c, *r = s.P["scollar"]; s.P["scollar"] = (V, F, "#9d927a", *r); arms = s.P["pshirt"]; s.coat_over("#2a2523", "#191615", hem=.50, last=-.55, throat=1.36, collar=False, sleeve=(.66, .66), sleeve_ease=.029, cuff_ease=.070, ease_above=.026, ease_waist=.030, flare=(lambda a: 0 * a + .07,) * 2, d=.012); s.P["pshirt"] = arms
    V = np.asarray(s.P["coat"][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = s.P.vc["coat"][0] if s.P.vc.get("coat") and s.P.vc["coat"][0] is not None else np.tile(hexc("#2a2523"), (len(V), 1)); z = V[:, 2]
    salt = smoothstep((.62 + .10 * n1 - z) / .10); rgb = mix(rgb, "#8b8875", .40 * salt * np.clip(.6 + n2, 0, 1)); s.P.paint("coat", np.clip(rgb, 0, 1), None, np.full(len(V), .8)); s.dirt("ptrousers", "#77756a", .38, .55, .6)
    v, F = s.over(.122, .735, .036, .005, 170, 9, meet=.122); s.P.put("orphrey", v, F, "#6f5c34", .0012, 1, .6); u = np.abs(v[:, 0]) - .122; h = v[:, 2]; g = np.exp(-((np.abs(u) - .0145) / .0018) ** 2) + np.exp(-((np.abs(u) - .008 * np.abs(np.sin(h * 75))) / .0022) ** 2); s.P.paint("orphrey", np.clip(mix(np.tile(hexc("#6f5c34"), (len(v), 1)) * (1 + .12 * noise(v, .03, 6))[:, None], "#2a2018", .8 * np.clip(g, 0, 1)), 0, 1))
    s.stole(.056, .012, .80); X = np.asarray(s.P["coat"][0], float); P = []
    for u in np.linspace(-1, 1, 40): xx = u * .125; zz = 1.055 - .040 * (1 - u * u); q = X[(np.abs(X[:, 0] - xx) < .016) & (np.abs(X[:, 2] - zz) < .016)]; P.append([xx, q[:, 1].min() - .012, zz])
    P = np.array(P); P[2:-2, 1] = np.convolve(P[:, 1], np.ones(5) / 5, "valid"); s.P.put("chain", *f.tube(T.resample(P, 90), .0032 * (1 + .45 * np.cos(np.arange(90) * np.pi)), 6), "#9a7c3a", 0, 0, .35, .9)
    s.short("#5f5b55", seed=9, n=560); s.hat_("#1f1f20", [(.050, -.006), (.036, -.010), (.016, -.008), (.004, -.003), (.0015, .006), (.0015, .034), (-.001, .070), (-.004, .100), (-.012, .114), (-.030, .119), (-.070, .118)], lift=.085, back=.006, up=.006); lantern(s); canhook(s); s.LONG = ("coat",); s.tuck("ptrousers", "coat"); s.inside("body", low=1.0); s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .05); s.cut_legs(.64); V, F, *r = s.P["pshirt"]; J = s.J2; V = np.asarray(V, float); far = (np.minimum(*[np.linalg.norm(V - J[S + "Hand"], axis=1) for S in ("Left", "Right")]) < .36) | ((V[:, 2] > 1.27) & (np.abs(V[:, 0]) < .11)); s.P["pshirt"] = (V, [t for t in F if far[list(t)].all()], *r)


def front_of(X, x, z, r=.016, back=False): q = X[(np.abs(X[:, 0] - x) < r) & (np.abs(X[:, 2] - z) < r)]; return (q[:, 1].max() if back else q[:, 1].min()) if len(q) else np.nan


def links(path, r=.017, w=.0046, step=.026):
    """A chain along a path, every second link turned."""
    path = np.asarray(path, float); n = int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / step); c = T.resample(path, n); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; L = []
    for i in range(n): a = np.cross(d[i], [.31, .87, .39]); a /= np.linalg.norm(a); b = np.cross(d[i], a); e = a if i % 2 else b; t = np.linspace(0, 2 * np.pi, 13); L.append(f.tube(np.array([c[i] + d[i] * r * 1.12 * np.cos(q) + e * r * .68 * np.sin(q) for q in t]), w, 6))
    return f.join(L)


class Captain(Drowned, Foe):
    def beard(s, col="#4b4a40", weed="#2c3322", n=420, seed=3):
        """Grey hair to the breastbone with ribbons of weed grown into it."""
        b, J = s.b, s.J; H = J["Head"]; g = np.random.default_rng(seed); q = b.V - H; ok = (b.bone(("Head", "Jaw")) > .4) & (q[:, 2] < -.022) & (q[:, 2] > -.115) & (q[:, 1] < -.015) & ~((np.abs(q[:, 0]) < .030) & (q[:, 2] > -.036)); at = np.nonzero(ok)[0]; L, C = [], []
        for k, i in enumerate(g.choice(at, n)):
            o = q[i]; N = b.N[i]; wd = k % 11 == 0; l = g.uniform(.10, .19) * (1.25 if wd else 1) * (.55 + .45 * smoothstep((-o[1] - .03) / .06)); t = np.linspace(0, 1, 8)[:, None]; wv = g.uniform(0, 6); P = o + N * (.020 * np.sqrt(t)) + np.array([-.35 * o[0], -.018, -l]) * t ** 1.15 + np.stack([.006 * np.sin(t[:, 0] * 9 + wv), .004 * np.cos(t[:, 0] * 7 + wv), 0 * t[:, 0]], 1) * t; L.append(f.tube(H + P, np.interp(t[:, 0], [0, .25, .8, 1], [.0030, .0046, .0030, .0006]) * (1.35 if wd else 1), 5)); C.append(np.tile(hexc(weed if wd else col) * g.uniform(.72, 1.2), (len(L[-1][0]), 1)))
        v, F = f.join(L); s.P.put("beard", s.head(v), F, col, 0, 0, .55); s.P.paint("beard", np.clip(np.concatenate(C), 0, 1))

    def cork(s):
        """The life-vest: two rows of cork tablets sewn into canvas; behind them the lid of a whisky crate, nailed on."""
        X = np.asarray(s.P["coat"][0], float); X = X[np.abs(X[:, 0]) < .25]; g = np.random.default_rng(8); L, C = [], []
        for z in (1.165, 1.305):
            q = X[np.abs(X[:, 2] - z) < .03]; c = np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2]); R = T.hull_radius(q[:, :2] - c, np.zeros(2)); th = np.asarray(T.TH)
            for a in np.radians([-54, -28, -2, 52]) if z < 1.2 else np.radians([-48, -24, 1, 25, 49]): e = np.array([np.sin(a), -np.cos(a), 0]); u = np.array([np.cos(a), np.sin(a), 0]); r_ = np.interp(a, np.unwrap(th) - (2 * np.pi if th.min() > 0.1 else 0), R) if th.min() < -.1 else np.interp(a % (2 * np.pi), th, R); o = np.array([*c, z]) + e * (r_ + .016) + [0, 0, g.uniform(-.006, .006)]; k_ = np.radians(g.uniform(-8, 8)); u_, w_ = u * np.cos(k_) + np.array([0, 0, np.sin(k_)]), np.array([0, 0, np.cos(k_)]) - u * np.sin(k_); L.append(block(o, u_, w_, e, .042 * g.uniform(.78, 1.08), .060 * g.uniform(.82, 1.06), .0105 * g.uniform(.8, 1.1), .12)); C.append(np.tile(hexc("#5d4d39") * g.uniform(.62, 1.15), (len(L[-1][0]), 1)))
            A = np.linspace(-np.pi, np.pi, 97)[:-1]; ra = np.interp(A % (2 * np.pi), th % (2 * np.pi), R, period=2 * np.pi); ra = np.maximum.reduce([np.roll(ra, k) for k in range(-2, 3)]); low_ = X[np.abs(X[:, 2] - 1.165) < .03]; ra = np.minimum(ra, (np.abs(low_[:, 0]).max() + .004) / np.maximum(np.abs(np.sin(A)), 1e-3)); tab = np.degrees(np.abs((A[:, None] - np.radians([-54, -28, -2, 52] if z < 1.2 else [-48, -24, 1, 25, 49]) + np.pi) % (2 * np.pi) - np.pi)).min(1) < 15  # the canvas they are sewn to goes all round him, and a strap holds them on it
            for half, r0, r1, dz, tone in ((.047, .003, .003, 0, "#6f664f"), (.0085, .006, .0285, .004, "#8b8067")):
                off = np.where(tab, r1, r0); off = (np.roll(off, 1) + 2 * off + np.roll(off, -1)) / 4; zz = z + dz * np.sin(A * 3) + (.004 * np.sin(A * 11 + z * 40) if half > .02 else 0); G = np.stack([np.stack([c[0] + np.sin(A) * (ra + off + q), c[1] - np.cos(A) * (ra + off + q), zz + h], 1) for h, q in ((-half, 0), (-half, .004), (half, .004), (half, 0))], 1); k4 = np.arange(4); Fq = [(i * 4 + j, ((i + 1) % 96) * 4 + j, ((i + 1) % 96) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for i in range(96) for j in k4]; X4 = G.reshape(-1, 3); t = X4[list(Fq[1])]; Fq = Fq if np.cross(t[1] - t[0], t[2] - t[0]) @ (t.mean(0) - [c[0], c[1], z]) > 0 else [q[::-1] for q in Fq]; L.append((X4, Fq)); C.append(np.tile(hexc(tone), (len(X4), 1)))
        for sg in (1, -1):  # over the shoulders, from the upper row to the lid behind
            x = sg * .098; zs = np.linspace(1.34, 1.40, 4); F_ = [[x, front_of(X, x, z, .02) - .012, z] for z in zs]; B_ = [[x, front_of(X, x, z, .02, True) + .012, z] for z in zs[::-1]]; tp = X[np.abs(X[:, 0] - x) < .026]; ys = np.linspace(F_[-1][1] + .022, B_[0][1] - .022, 9); W = np.array(F_ + [[x, y_, tp[np.abs(tp[:, 1] - y_) < .014][:, 2].max() + .010] for y_ in ys if (np.abs(tp[:, 1] - y_) < .014).any()] + B_); [W.__setitem__(slice(1, -1), np.maximum(W[1:-1] * [1, 1, 0], -9) * [1, 1, 0] + np.stack([0 * W[1:-1, 0], 0 * W[1:-1, 0], np.maximum(W[1:-1, 2], (W[:-2, 2] + W[2:, 2]) / 2)], 1)) for _ in range(3)]; W = spline(W, 40); d = np.gradient(W, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n_ = np.cross(d, [1.0, 0, 0]); n_ *= np.sign((n_ * (W - [x, W[:, 1].mean(), 1.30])).sum(1))[:, None]
            G = np.stack([W + np.array([h, 0, 0]) + n_ * q for h, q in ((-.020, 0), (-.020, .004), (.020, .004), (.020, 0))], 1); X4 = G.reshape(-1, 3); Fq = [(i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for i in range(39) for j in range(4)]; t = X4[list(Fq[80 + 1])]; Fq = Fq if np.cross(t[1] - t[0], t[2] - t[0]) @ n_[20] > 0 else [q[::-1] for q in Fq]; L.append((X4, Fq)); C.append(np.tile(hexc("#6f664f"), (len(X4), 1)))
        v, F = f.join(L); s.P.put("cork", v, F, "#5d4d39", 0, 0, .95); s.P.paint("cork", np.clip(np.concatenate(C) * (1 + .25 * noise(v, .008, 3))[:, None], 0, 1)); y = max(front_of(X, x, z, .03, True) for x in (-.1, 0, .1) for z in (1.15, 1.3, 1.42)) + .030; L = []
        for i, z in enumerate((1.115, 1.205, 1.295, 1.385)): L.append(block(np.array([g.uniform(-.012, .012), y + g.uniform(-.003, .003), z]), rig.rot(rig.Y, g.uniform(-2.5, 2.5)) @ np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, 1.0, 0]), .190 * g.uniform(.94, 1.0), .042, .011, .10))
        for x in (-.135, .135): L.append(block(np.array([x, y + .020, 1.25]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), .185, .026, .010, .12))
        L += [f.tube(np.array([[x, y + .026, z], [x, y + .034, z]]), .0055, 7) for x in (-.135, .135) for z in (1.115, 1.205, 1.295, 1.385)]; s.P.put("lid", *f.join(L), "#5b4a35", 0, 0, .85)

    def anchor(s):
        X = np.asarray(s.P["coat"][0], float); X = X[np.abs(X[:, 0]) < .27]; P = []
        for t in np.linspace(0, 1, 26): x = -.150 + .285 * t; z = 1.02 + .40 * t; P.append([x, np.nanmin([front_of(X, x, z, .02), .2]) - .052 * np.sin(np.pi * min(1, t * 1.02)) ** .3 - .012, z])
        top = X[(np.abs(X[:, 0] - .145) < .02) & (X[:, 2] > 1.38)]; zt = top[:, 2].max() + .007; back = front_of(X, .15, 1.30, .03, True); P += [[.140, P[-1][1] * .55 + .02 * .45, zt - .004], [.145, .025, zt + .002], [.15, back * .75, zt - .030], [.155, back + .058, 1.36], [.150, back + .075, 1.22], [.135, back + .080, 1.06]]
        P = spline(np.array(P), 160); s.P.put("anchorchain", *links(P), "#46372c", 0, 0, .6, .8); o = P[-1]; u = np.array([-.10, .05, -1.0]); u /= np.linalg.norm(u); a = np.array([1.0, 0, 0]) - u * (u @ [1.0, 0, 0]); a /= np.linalg.norm(a); n = np.cross(u, a); t = np.linspace(-1, 1, 25); arm = np.array([o + u * (.46 - .10 * k * k) + a * .165 * k for k in t]); L = [f.tube(np.array([o + u * k for k in np.linspace(0, .455, 10)]), np.linspace(.013, .018, 10), 10), f.tube(arm, .0185 * (1 - .45 * np.abs(t)), 10), f.tube(np.array([o + u * .06 + n * k for k in np.linspace(-.12, .12, 9)]), np.interp(np.linspace(-1, 1, 9), [-1, 0, 1], [.009, .013, .009]), 9)]
        for sg in (1, -1): e = o + u * .355 + a * .160 * sg; d = -u + a * .35 * sg; d /= np.linalg.norm(d); L.append(block(e - d * .008, d, np.cross(d, n), n, .046, .006, .036, .5))
        for sg in (1, -1): L.append(f.tube(np.array([o + u * .06 + n * (.115 * sg), o + u * .06 + n * (.133 * sg)]), .017, 9))
        s.P.put("anchor", *f.join(L), "#3f322a", 0, 0, .7, .8); s.__dict__.setdefault("rigid", {}).update(anchor="Chest", cork="Chest", lid="Chest")


def captain(s):
    s.TR = (.80, .060); s.skin(); s.eyes(); s.shirt(); s.trousers(); s.seaboots(); s.jacket("#2f3536", "#1e2223", hem=.50, flare=(lambda a: 0 * a + .08,) * 2, last=-.50, cloth=dict(bend=.45, gsm=.75, bdamp=1.0, frames=50), openat=5, ease_above=.040, ease_waist=.040, pad=.007, sleeve_ease=.019, d=.013); s.P["pshirt"] = (*s.P["pshirt"][:2], "#2d3336", *s.P["pshirt"][3:]); s.P.pop("scollar"); V, F, _c, *r = s.P["ptrousers"]; s.P["ptrousers"] = (V, F, "#23272b", *r)
    V = np.asarray(s.P["coat"][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = np.tile(hexc("#2f3536"), (len(V), 1)) * (1 + .12 * n1 + .08 * n2)[:, None]; wet = smoothstep((.90 + .10 * n1 - V[:, 2]) / .30); rgb = mix(rgb, "#171b1b", .6 * wet)
    for zt in (.96, .78): rgb = mix(rgb, "#a49d88", .5 * np.exp(-((V[:, 2] - zt - .024 * n1 - .006 * n2) / .0075) ** 2) * np.clip(.7 + n2, 0, 1))
    s.P.paint("coat", np.clip(rgb, 0, 1), None, np.clip(.84 - .22 * wet + .14 * n2, .5, .95)); s.tear("coat", .9, .09, 12); s.cap("#1d2226", tilt=7); s.hair(n=420, seed=21); V, F, _c, *r = s.P["hair"]; s.P["hair"] = (V, F, "#4b4a40", *r); s.P.paint("hair", np.tile(hexc("#45443b"), (len(V), 1))); s.under_cap(tilt=7); s.beard(); s.cork(); s.anchor(); s.gaff(ahead=.62, behind=.24); s.LONG = ("coat",)
    s.tuck("ptrousers", "coat"); s.inside("pshirt", low=1.34); s.inside("body", low=1.1); s.hide("pshirt", ["coat"], .035); s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .06); s.cut_legs(.62)


def tarnish(s, k, col, seed=4):
    """Brass that lay in the sea: brown in the hollows, green where water stood, bright only where something rubs."""
    V = np.asarray(s.P[k][0], float); n1, n2, n3 = noise(V, .07, seed), noise(V, .018, seed + 1), noise(V, .035, seed + 2); rgb = np.tile(hexc(col), (len(V), 1)) * (1 + .25 * n1 + .15 * n2)[:, None]; g = smoothstep((n3 + .4 * n1 - .15) / .30); rgb = mix(rgb, "#4a6258", .55 * g); rgb = mix(rgb, "#2b2318", .5 * smoothstep((-n1 - .1) / .4)); s.P.paint(k, np.clip(rgb, 0, 1), None, np.clip(.40 + .35 * g + .15 * n2, .25, .95))


class Diver(Gutter):
    GLOVE = "#38342b"

    """A salvage diver. The line goes in at the back of the neck, and something in the water behind the glass looks out."""
    def helmet(s):
        X = np.asarray(s.P["coat"][0], float); X = X[(X[:, 2] > 1.30) & (np.abs(X[:, 0]) < .26)]; c = s.J2["Neck"]; D = T.cKDTree(X[:, :2]); n = 72; th = np.linspace(-np.pi, np.pi, n, endpoint=False); rr = np.linspace(0, 1, 16); Z = np.zeros((16, n)); P = np.zeros((16, n, 3))
        for i, u in enumerate(rr):
            x, y = c[0] + (.105 + (.225 - .105) * u) * np.sin(th), c[1] - (.105 + (.172 - .105) * u) * np.cos(th); P[i] = np.stack([x, y, 0 * x], 1); h = [X[q][:, 2].max() if (q := D.query_ball_point(a, .022)) else np.nan for a in np.stack([x, y], 1)]; Z[i] = h
        Z = np.where(np.isfinite(Z), Z, 1.36); Z = np.maximum(Z, 1.36) + .014
        for _ in range(14): q = np.pad(np.concatenate([Z[:, -1:], Z, Z[:, :1]], 1), ((1, 1), (0, 0)), "edge"); Z = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4 * .5 + .5 * np.maximum(Z, 0)
        zn = max(Z[0].max(), c[2] + .01) + .012; Z[0] = zn; Z[1] = .5 * zn + .5 * Z[2]; P[..., 2] = Z; edge = P[-1] + np.array([0, 0, -.012]); R = np.concatenate([[edge], P[::-1]]); L = [(R.reshape(-1, 3), closed_rings(17, n))]
        for a in np.radians([-150, -105, -62, -22, 22, 62, 105, 150]): j = np.argmin(np.abs(np.angle(np.exp(1j * (th - a))))); o = P[-2, j]; L.append(f.tube(np.array([o - [0, 0, .004], o + [0, 0, .014]]), .0105, 6))
        L.append(f.tube(np.concatenate([edge, edge[:1]]) + [0, 0, .006], .0085, 7)); s.P.put("corselet", *f.join(L), "#57492a", 0, 0, .42, .85)
        o = np.array([c[0], c[1] - .012, zn + .155]); prof = [(.106, zn - .002), (.118, zn + .004), (.118, zn + .020), (.108, zn + .026)] + [(.160 * np.cos(np.radians(a)) + .002, o[2] + .168 * np.sin(np.radians(a))) for a in np.linspace(-46, 88, 26)]; R = np.array([np.stack([o[0] + q * np.sin(th), o[1] - q * np.cos(th), np.full(n, z)], 1) for q, z in prof]); L = [(R.reshape(-1, 3), closed_rings(len(prof), n))]; G = []
        torus = lambda m, a, b, r0, w: f.tube(np.array([m + a * r0 * np.cos(q) + b * r0 * np.sin(q) for q in np.linspace(0, 2 * np.pi, 33)]), w, 8)
        for v, r0 in (((0, -1, .02), .056), ((1, -.18, .05), .044), ((-1, -.18, .05), .044), ((0, -.52, .86), .038)):
            v = np.array(v, float); v /= np.linalg.norm(v); a = np.cross(v, [0, 0, 1.0]); a /= np.linalg.norm(a); b = np.cross(a, v); m = o + v * .164; depth = np.sqrt(max(.163 ** 2 - r0 ** 2, 0)); L += [torus(o + v * (depth + .006), a, b, r0 + .004, .0105), torus(o + v * (depth + .020), a, b, r0 + .002, .0062)]; t = np.linspace(0, 2 * np.pi, 28, endpoint=False); disc = np.array([[o + v * (depth + .016 - .004 * (1 - u) ** 2 * 0) + (a * np.cos(q) + b * np.sin(q)) * r0 * u for q in t] for u in (1.0, .7, .4, .15, .001)]); G.append((disc.reshape(-1, 3), closed_rings(5, 28)))
            if r0 < .05: L += [f.tube(np.array([o + v * (depth + .027) + b * k * r0 + a * r0 * sg * np.sqrt(1 - k * k) for sg in (-1, 1)]), .0040, 6) for k in (-.45, 0, .45)]
        for a in (150, 210): e = np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), -.1]); L.append(f.tube(np.array([o + e * .150, o + e * .190]), .017, 10))
        s.P.put("helmet", *f.join(L), "#5f5029", 0, 0, .38, .9); v, F = f.join(G); q = v - o; k = np.hypot((q[:, 0] - .017) / 1.0, q[:, 2] + .010); front = q[:, 1] < -.12; iris = front * np.exp(-((k - .0135) / .0060) ** 2); white = front * smoothstep((.026 - k) / .004); rgb = mix(np.tile(hexc("#0a1113"), (len(v), 1)), "#7d857c", .7 * white); s.P.put("glass", v, F, "#0a1113", 0, 0, .06); s.P.paint("glass", np.clip(rgb, 0, 1), np.clip(iris * .8, 0, 1)); s.neck = o, zn; s.rigid = dict(helmet="UpperChest", glass="UpperChest", corselet="UpperChest", hose="Chest", lead="Hips")

    def hose(s):
        o, zn = s.neck; X = np.asarray(s.P["coat"][0], float); y = np.nanmax([front_of(X, 0, z, .03, True) for z in (1.2, 1.3, 1.4)]); P = spline(np.array([[.01, .070, zn - .040], [.015, y + .060, zn - .010], [.03, y + .135, 1.36], [.02, y + .150, 1.10], [-.05, y + .165, .82], [-.02, y + .200, .52], [.07, y + .270, .30]]), 220); w = .0165 + .0026 * np.sin(np.arange(220) * .75) + .004 * np.sin(np.arange(220) * .11) ** 4; s.P.put("hose", *f.tube(P, w, 12), "#2a2422", 0, 0, .5)

    def weights(s):
        """Belt of lead."""
        s.belt(1.045, "#2b211a"); X = np.asarray(s.P["belt"][0], float); L = []
        for a in np.radians([-140, -100, -62, -24, 24, 62, 100, 140]): e = np.array([np.sin(a), -np.cos(a), 0]); c = X.mean(0); q = (X - c) @ e; o = c + e * (q.max() + .012); o[2] = 1.040; L.append(block(o, np.array([np.cos(a), np.sin(a), 0]), np.array([0, 0, 1.0]), e, .036, .046, .017, .2))
        s.P.put("lead", *f.join(L), "#55585a", 0, 0, .6, .5)


def wrench(s, S="Right"):
    c, ax, pal, d = s.fist(S, .017); k = "_" + S[0]; ax = -ax; P = lambda *w: np.array([c + ax * q for q in w]); e = c + ax * .46; L = [f.tube(P(-.20, -.18, .30, .44), np.array([.015, .017, .0175, .023]), 12), f.tube(P(-.215, -.200), .022, 12), block(e + ax * .02, ax, d, pal, .035, .042, .020, .25), block(e + ax * .075 + d * .032, ax, d, pal, .050, .015, .019, .25), block(e + ax * .055 - d * .040, ax, d, pal, .034, .014, .018, .25), f.tube(np.array([e - d * .030 - pal * .026, e - d * .030 + pal * .026]), .013, 12)]; s.P.put("blade" + k, *f.join(L), "#4a3d33", 0, 0, .55, .8)


def diver(s):
    s.TR = (1.45, .070); s.skin(); s.eyes(); s.shirt(); s.trousers(); s.seaboots(top=.40); [s.P.pop(k, None) for k in ("eyeLeft", "eyeRight", "scollar", "pshirt") if k != "pshirt"]; s.jacket("#6d6656", "#3d392f", hem=.88, last=-.30, flare=(lambda a: 0 * a + .02,) * 2, collar=False, cloth=dict(bend=.4, gsm=.6, bdamp=1.0, frames=50), ease_above=.060, ease_waist=.062, ease_hip=.050, sleeve_ease=.032, cuff_ease=.020, sleeve=(1.03, 1.03), d=.014, pad=.004); V, F, _c, *r = s.P["ptrousers"]; s.P["ptrousers"] = (V, F, "#6d6656", *r); s.P.pop("pshirt")
    for k in ("coat", "ptrousers"): V = np.asarray(s.P[k][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = np.tile(hexc("#6d6656"), (len(V), 1)) * (1 + .12 * n1 + .10 * n2)[:, None]; rgb = mix(rgb, "#3b3f36", .65 * smoothstep((1.0 + .25 * n1 - V[:, 2]) / .5)); rgb = mix(rgb, "#4b3422", .45 * smoothstep((n1 + .5 * n2 - .35) / .3)); s.P.paint(k, np.clip(rgb, 0, 1), None, np.full(len(V), .8))
    s.helmet(); tarnish(s, "helmet", "#5f5029"); tarnish(s, "corselet", "#57492a", 9); s.hose(); s.weights(); wrench(s); L = []
    for S in ("Left", "Right"): B = np.asarray(s.P[S + "Boot"][0], float); B = B[B[:, 2] < B[:, 2].min() + .06]; m = B[:, :2].mean(0); u = np.linalg.svd(B[:, :2] - m, full_matrices=False)[2]; q = (B[:, :2] - m) @ u.T; m = m + u.T @ ((q.max(0) + q.min(0)) / 2); h = (q.max(0) - q.min(0)) / 2; L.append(block(np.array([*m, B[:, 2].min() + .012]), np.array([*u[0], 0]), np.array([*u[1], 0]), np.array([0, 0, 1.0]), h[0] + .009, h[1] + .007, .016, .3)); s.P.put(S + "Sole2", *L[-1], "#4c4f51", 0, 0, .6, .5)
    s.tuck("ptrousers", "coat"); s.inside("body", low=1.0); B, F, *r = s.P["body"]; B = np.asarray(B, float); s.P["body"] = (B, [t for t in F if B[list(t), 2].max() < s.J2["Neck"][2] - .03], *r); s.hide("ptrousers", ["coat"], .05)


class Bishop(Foe):
    """Father Crane. A priest first: cassock, Roman chasuble, mitre; the sea has been at all of it."""
    BELL = .74, .30

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); q = V - s.J["Head"]; hd = s.b.bone(("Head", "Jaw", "Neck")) > .4; n = noise(V, .045, 11); rgb = rgb * .55 + hexc("#a39d90") * .45 * (1 + .10 * n)[:, None]
        for sx in (1, -1): rgb = mix(rgb, "#57454a", .60 * bump(q, [sx * .033, -.10, .046], .015) * hd); rgb = mix(rgb, "#7d6f6c", .45 * bump(q, [sx * .048, -.085, -.005], [.012, .04, .026]) * hd)
        band = np.exp(-((q[:, 2] - .083) / .010) ** 2) * hd * (q[:, 1] < .10); rgb = mix(rgb, "#5b4a4c", .75 * np.clip(band * (1.1 + n), 0, 1)); return V, np.clip(rgb, 0, 1), glow, np.full(len(V), .42)

    def cut_neck(s, v, F, r=.086, low=1.36):
        """Takes out what would lie on the throat."""
        c = s.J2["Neck"]; v = np.asarray(v, float); d = np.hypot(v[:, 0] - c[0], (v[:, 1] - c[1] + .010) / 1.05); inn = (d < r) & (v[:, 2] > low); return v, np.array([t for t in F if not inn[list(t)].any()])

    def panels(s, half, z0, z1, h, m=41, fiddle=.30):
        """A stiff sheet from the front hem over the shoulders to the back hem. It hangs from the highest folds and does not follow the hollows."""
        X = np.asarray(s.P["coat"][0], float); X = X[(np.abs(X[:, 0]) < .215)]; cy = s.J2["Neck"][1]; zt = 1.37; u = np.linspace(-1, 1, m); G = []; wid = lambda z, f: half * (1 - f * np.exp(-((z - 1.24) / .13) ** 2)) * (1 + .10 * smoothstep((1.05 - z) / .4))
        def flat_(z, sg, w):
            q = X[(np.abs(X[:, 2] - z) < .03) & ((X[:, 1] - cy) * sg > -.02)]; out = []
            for a in u * w: k = q[np.abs(q[:, 0] - a) < .040][:, 1] * sg; out.append(k.max() if len(k) else np.nan)
            return np.array(out)
        rows = [(z, -1) for z in np.linspace(z0, zt, 74)] + [(a, 0) for a in np.radians(np.linspace(0, 180, 40)[1:-1])] + [(z, 1) for z in np.linspace(zt, z1, 84)]
        for v, sg in rows:
            if sg: w = wid(v, fiddle if sg < 0 else .08); y = flat_(v, sg, w); G.append(np.column_stack([u * w, sg * (y + h), np.full(m, v)]))
            else:
                d = np.array([-np.cos(v), np.sin(v)]); w = wid(zt, .15); row = []
                for a in u * w: q = X[np.abs(X[:, 0] - a) < .018][:, 1:] - [cy, zt]; t = q @ d; k = t[(np.abs(q @ [d[1], -d[0]]) < .018) & (t > 0)]; e = k.max() + h + .010 * np.sin(v) if len(k) else np.nan; row.append([a, cy + d[0] * e, zt + d[1] * e])
                G.append(row)
        G = np.array(G, float); n = len(G)
        for j in range(m):
            for k in (1, 2): ok = np.isfinite(G[:, j, k]); G[:, j, k] = np.interp(np.arange(n), np.nonzero(ok)[0], G[ok, j, k])
        flat0 = G.copy()
        for _ in range(26): G[1:-1] = .25 * G[:-2] + .5 * G[1:-1] + .25 * G[2:]; G[:, 1:-1] = .25 * G[:, :-2] + .5 * G[:, 1:-1] + .25 * G[:, 2:]; G[74:-84, :, 2] = np.maximum(G[74:-84, :, 2], flat0[74:-84, :, 2]); G[:74, :, 1] = np.minimum(G[:74, :, 1], flat0[:74, :, 1] + .003); G[-84:, :, 1] = np.maximum(G[-84:, :, 1], flat0[-84:, :, 1] - .003)
        F = T.grid_faces(n, m); q = G.reshape(-1, 3)[F[:, :3]][:900]; F = F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; v = G.reshape(-1, 3); a = np.tile(np.abs(u), n); return (*s.cut_neck(v, F), a)

    def chasuble(s, z0=.58, half=.205, col="#30362b"):
        """Two stiff panels joined on the shoulders, the arms free: how a parish priest wore it in 1926."""
        v, F, across = s.panels(half, z0, z0 - .10, .009); c = s.J2["Neck"]
        v = np.asarray(v, float).copy(); o_ = v[:, :2] - s.J2["Hips"][:2]; v[:, :2] += o_ / np.maximum(np.linalg.norm(o_, axis=1), .05)[:, None] * (.024 * smoothstep((1.02 - v[:, 2]) / .30))[:, None]; s.P.put("chasuble", v, F, col, .0030, 1, .75); n1, n2 = noise(v, .13, 41), noise(v, .03, 42); rgb = np.tile(hexc(col), (len(v), 1)) * (1 + .14 * n1 + .04 * n2)[:, None]; edge = smoothstep((across - .90) / .05); rgb = mix(rgb, "#76633a", .75 * edge * np.clip(.8 + n2, 0, 1))
        wet = smoothstep((n1 + .12 * n2 - .15) / .35); rgb = mix(rgb, "#171b18", .5 * wet); line = np.exp(-((n1 + .12 * n2 - .12) / .05) ** 2); rgb = mix(rgb, "#97917c", .28 * line); s.P.paint("chasuble", np.clip(rgb, 0, 1), None, np.clip(.82 - .42 * wet, .3, .9))
        v, F, _a = s.panels(.024, z0 + .003, z0 - .097, .0145, 7, 0); v = np.asarray(v, float).copy(); o_ = v[:, :2] - s.J2["Hips"][:2]; v[:, :2] += o_ / np.maximum(np.linalg.norm(o_, axis=1), .05)[:, None] * (.024 * smoothstep((1.02 - v[:, 2]) / .30))[:, None]; s.P.put("pillar", v, F, "#7a6638", .0016, 1, .55); h = v[:, 2]; wave = np.exp(-((np.abs(v[:, 0]) - .010 - .007 * np.sin(h * 62)) / .0028) ** 2); eye = np.exp(-((np.hypot(v[:, 0], ((h % .101) - .050) * .75) - .010) / .0028) ** 2); s.P.paint("pillar", np.clip(mix(np.tile(hexc("#7a6638"), (len(v), 1)) * (1 + .18 * noise(v, .03, 6))[:, None], "#231c1a", .85 * np.clip(wave + eye, 0, 1)), 0, 1))
        X = np.asarray(s.P["chasuble"][0], float); used = np.unique(np.asarray(s.P["chasuble"][1])); X = X[used]; th = np.linspace(-np.pi, np.pi, 49); o = np.stack([c[0] + .088 * np.sin(th), c[1] - .010 - .092 * np.cos(th)], 1); d, i = T.cKDTree(X[X[:, 2] > 1.34][:, :2]).query(o, k=6); z = X[X[:, 2] > 1.34][i, 2].mean(1)
        for _ in range(6): z[1:-1] = .25 * z[:-2] + .5 * z[1:-1] + .25 * z[2:]; z[0] = z[-1] = .5 * (z[1] + z[-2])
        s.P.put("amice", *f.join([f.tube(np.column_stack([o * [1, 1], z + .006 + .013 * k]) * [1, 1, 1] - np.column_stack([o - c[:2], 0 * z]) * .10 * k, .0125 - .002 * k, 9) for k in (0, 1)]), "#8f8874", 0, 0, .8)

    def mitre(s, col="#39402f", H=.265):
        """Two stiff horns with a sunk fold between them. It no longer comes off."""
        J = s.J["Head"]; th = np.linspace(-np.pi, np.pi, 73); W = s.b.V[s.b.bone(("Head",)) > .5]; q = W[np.abs(W[:, 2] - J[2] - .078) < .007]; q = q[np.abs(q[:, 0]) < .082]; m = q[:, :2].mean(0); r = T.hull_radius(q[:, :2] - m, np.zeros(2)); r = np.interp(th, np.append(T.TH, np.pi), np.append(r, r[0])) + .006; x, y = r * np.sin(th), -r * np.cos(th); pk = np.clip(1 - (np.abs(x) / np.abs(x).max()) ** 1.5, 0, 1) ** .85; top = .045 + H * pk; g = np.random.default_rng(2); R = []
        for t in np.linspace(0, 1, 22): sw = 1 + .16 * np.sin(np.pi * min(t * 1.1, 1)); R.append(np.stack([m[0] + x * sw * (1 - .10 * t), m[1] + y * sw * (1 - .42 * t * pk) + .010 * t, J[2] + .074 + top * t + .003 * np.sin(th * 3 + 9 * t)], 1))
        for k, dz in ((.80, .004), (.45, -.07), (.10, -.15)): R.append(np.stack([m[0] + x * .90, m[1] + y * (1 - .42 * pk) * k + .010, np.maximum(J[2] + .074 + top + dz * pk, J[2] + .074 + .045)], 1))
        R = np.array(R); s.crown("mitre", R, .0, col, .0024, .75); V = np.asarray(s.P["mitre"][0], float); a = np.tile(th, len(R)); a = np.append(a, 0); t = np.append(np.repeat(np.linspace(0, 1, len(R)), 73), 1); n = noise(V, .03, 8); rgb = np.tile(hexc(col), (len(V), 1)) * (1 + .15 * noise(V, .07, 7) + .10 * n)[:, None]; xx = np.append(np.tile(x, len(R)), 0); gold = np.clip(np.exp(-((t - .055) / .055) ** 4) + (np.abs(xx) < .0125) * (t < .86), 0, 1); rgb = mix(rgb, "#7a6638", .9 * gold); rgb = mix(rgb, "#191c18", .5 * smoothstep((n + .4 * noise(V, .08, 3) - .25) / .3)); s.P.paint("mitre", np.clip(rgb, 0, 1), None, np.full(len(V), .7)); crape(s, "#34392b")

    def candles(s, n=11, seed=4):
        """His congregation: a stub of candle for each of them, pressed into his back."""
        X = np.asarray(s.P["chasuble"][0], float); X = X[(X[:, 1] > s.J2["Neck"][1])]; g = np.random.default_rng(seed); L, C, at, base = [], [], [], []
        while len(at) < n:
            p = np.array([g.uniform(-.15, .15), g.uniform(1.10, 1.40)])
            if all(np.hypot(*(p - q)) > .058 for q in at): at.append(p)
        for p in at:
            d_ = np.hypot(X[:, 0] - p[0], X[:, 2] - p[1]); o = np.array([p[0], X[d_ < .015][:, 1].max() if (d_ < .015).any() else X[d_.argmin(), 1], p[1]]); d = np.array([g.uniform(-.25, .25), .75, g.uniform(.5, .9)]); d /= np.linalg.norm(d); up = o + d * .012; l = g.uniform(.035, .105); w = g.uniform(.0095, .014); t = np.linspace(0, 1, 9); Q = np.array([o - d * .010 + (d * (1 - .25 * a) + np.array([0, 0, .30 * a])) * (l + .01) * a for a in t]); L.append(f.tube(Q, w * np.array([1.35, 1.15, 1.0, 1, 1, .98, .98, .96, .80]), 11)); C.append(np.tile(hexc("#b3a888") * g.uniform(.8, 1.05), (len(L[-1][0]), 1))); L.append(f.tube(np.array([Q[-1] - d * .002, Q[-1] + [0, .002, .011]]), .0014, 5)); C.append(np.tile(hexc("#1d1b19"), (len(L[-1][0]), 1)))
            for k in range(3): a = g.uniform(0, 6.3); e = np.cross(d, [1.0, 0, 0]) * np.cos(a) + np.array([1.0, 0, 0]) * np.sin(a); L.append(f.tube(np.array([Q[-1] - d * .004 + e * w * .85, Q[4] + e * w * 1.05, Q[1] + e * w * 1.2 - [0, 0, .004]]), np.array([.0022, .0030, .0042]), 6)); C.append(np.tile(hexc("#b3a888"), (len(L[-1][0]), 1)))
            base.append(np.tile(o, (sum(len(q[0]) for q in L) - sum(map(len, base)), 1)))
        v, F = f.join(L); s.P.put("candles", v, F, "#b3a888", 0, 0, .4); s.__dict__.setdefault("stuck", {})["candles"] = ("chasuble", np.concatenate(base)); s.P.paint("candles", np.clip(np.concatenate(C), 0, 1))

    def crozier(s, ahead=.92, behind=.66, r=.0175):
        """A ship's boathook bound to a longer pole; the smith bent the iron into a shepherd's crook."""
        c, ax, pal, d = s.fist("Right", r); w = np.linspace(-behind, ahead, 80); up = -d if d[2] < 0 else d; Q = c + ax * w[:, None] + pal * (.007 * np.sin(w * 4))[:, None]; L = [f.tube(Q, r * (1 - .10 * np.linspace(0, 1, 80)) * (1 + .03 * np.sin(np.arange(80) * 1.7)), 14)]; s.P.put("pole_R", *f.join(L), "#4a3b2b", 0, 0, .7); e = Q[-1]; t = np.linspace(0, 1, 60); a = np.radians(-90 + 300 * t); R_ = .125 - .055 * t; m = e + ax * .145 + up * .0; hk = np.concatenate([[e - ax * .06, e], m + ax * (R_ * np.sin(a))[:, None] * 1.0 + up * (-R_ * np.cos(a))[:, None]]); hk = T.resample(spline(hk[::3], 200), 90); I = [f.tube(hk, np.interp(np.linspace(0, 1, 90), [0, .15, .8, 1], [r * 1.05, .0125, .0085, .0012]), 12), f.tube(T.resample(spline([e, e + ax * .06 - up * .012, e + ax * .13 - up * .030, e + ax * .17 - up * .070, e + ax * .150 - up * .110], 40), 30), np.linspace(.0105, .0012, 30), 10)] + [f.tube(np.array([e + ax * z, e + ax * (z + .012)]), r * 1.28, 14) for z in (-.150, -.100, -.050, -.010)]; s.P.put("blade_R", *f.join(I), "#46362c", 0, 0, .55, .8)
        I = [f.tube(np.array([c + ax * z + (pal * np.cos(q) + d * np.sin(q)) * r * 1.12 for q in np.linspace(0, 2 * np.pi, 17)]), .0032, 6) for z in np.arange(.30, .42, .0068)]; s.P.put("cord_R", *f.join(I), "#6a5d45", 0, 0, .9)

    def censer(s):
        """The chain has grown round the arm; the bowl still swings."""
        J = s.J2; a, b = J["LeftLowerArm"], J["LeftHand"]; u = (b - a) / np.linalg.norm(b - a); e = np.cross(u, [0, 1.0, 0]); e /= np.linalg.norm(e); g = np.cross(u, e); X = np.asarray(s.P["coat"][0], float); P = []
        for t in np.linspace(.30, 1.02, 70): q = t * 6.2 * np.pi; o = a + (b - a) * t; dr = e * np.cos(q) + g * np.sin(q); k = X - o; z = k @ u; near = (np.abs(z) < .02) & (np.linalg.norm(k, axis=1) < .14) & ((k @ dr) > .7 * np.linalg.norm(k - z[:, None] * u, axis=1)); P.append(o + dr * ((k[near] @ dr).max() + .006 if near.any() else .055))
        P = np.array(P)
        for _ in range(3): P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
        s.P.put("armchain", *links(P, .0125, .0034, .0195), "#6b5830", 0, 0, .5, .85); c, ax, pal, d = s.fist("Left", .010); H = c + d * .02; s.P.put("chain_L", *links(np.array([P[-1], H, c + d * .16, c + d * .30]), .0125, .0034, .0195), "#6b5830", 0, 0, .5, .85); t0 = c + d * .305
        lathe = lambda prof, n=28: (lambda R: (R.reshape(-1, 3), closed_rings(len(prof), n)))(np.array([[t0 + d * h + r_ * (ax * np.cos(t) + pal * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)] for r_, h in prof])); L = [lathe([(.003, -.012), (.010, -.006), (.012, .004), (.020, .012), (.034, .030), (.045, .052), (.052, .070), (.055, .074), (.055, .080), (.052, .084), (.054, .100), (.050, .122), (.038, .142), (.022, .154), (.018, .160), (.028, .172), (.030, .178), (.004, .180)])]
        for q in np.linspace(0, 2 * np.pi, 3, endpoint=False): h = ax * np.cos(q) + pal * np.sin(q); L.append(f.tube(np.array([t0 + d * -.004 + h * .006, t0 + d * .030 + h * .050, t0 + d * .078 + h * .058]), .0024, 6))
        s.P.put("censer_L", *f.join(L), "#75602f", 0, 0, .42, .9); v = np.asarray(s.P["censer_L"][0], float); h = (v - t0) @ d; q = np.arctan2((v - t0) @ ax, (v - t0) @ pal); slot = smoothstep((np.abs(np.sin(q * 5)) - .82) / .1) * np.exp(-((h - .044) / .013) ** 4); s.P.paint("censer_L", np.clip(mix(np.tile(hexc("#66532b"), (len(v), 1)) * (1 + .25 * noise(v, .02, 3))[:, None], "#191511", .9 * slot), 0, 1))


def bishop(s):
    s.base("#1f2022", "#8f8874"); s.coat_over("#8d846d", "#3b372d", hem=.075, vent=.01, belt=True, last=-9, throat=1.47, collar=False, flare=(lambda a: 0 * a + .13,) * 2, folds=(7.4, .0045, .030), sleeve=(.98, .98), sleeve_ease=.024, cuff_ease=.045, ease_above=.018, ease_waist=.026, d=.010, cloth=dict(bend=.3, gsm=.5, bdamp=1.0, frames=60)); V = np.asarray(s.P["coat"][0], float); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); rgb = np.tile(hexc("#857c66"), (len(V), 1)) * (1 + .12 * n1 + .08 * n2)[:, None]; low = smoothstep((.62 + .16 * n1 - V[:, 2]) / .30); rgb = mix(rgb, "#2c2e28", .86 * low); rgb = mix(rgb, "#a49c86", .5 * np.exp(-((low - .10) / .08) ** 2)); s.P.paint("coat", np.clip(rgb, 0, 1), None, np.clip(.93 - .10 * low + .05 * n2, .8, 1))
    s.tear("coat", .6, .07, 6); s.chasuble(); s.stole(.052, .0085) if False else None; s.short("#77746d", seed=9, n=560); s.mitre(); s.candles(); s.crozier(); s.censer(); s.LONG = ("coat",); s.P.pop("ptrousers"); s.P.pop("scollar", None); s.P.pop("pshirt"); s.inside("body", low=1.0); s.hide("body", ["coat"], .035); s.rigid = dict(crape="Head", mitre="Head", candles="UpperChest", armchain="LeftLowerArm")


class Mouth(Bishop):
    """The second shape. The Star speaks through him: the jaw hangs, light stands in the throat, the right forearm has opened."""
    def mark(s, V, rgb, glow, rough):
        q0 = V - s.J["Head"]; V, rgb, glow, rough = super().mark(V, rgb, glow, rough); hd = s.b.bone(("Head", "Jaw")) > .4; front = smoothstep((-.035 - q0[:, 1]) / .05); x = np.abs(q0[:, 0]); lip = -.0185; wide = np.clip(1 - (x / .027) ** 2, 0, 1) ** .6; span = .027 + .050 * smoothstep((lip - q0[:, 2]) / .030); side_ = smoothstep((x - .019) / .013); open_ = (1 - side_) * np.clip(1 - .45 * (x / .027) ** 2, 0, 1) + side_ * np.clip(1 - (x / .080) ** 2, 0, 1) ** 1.2 * .62; down = (1 - side_) * smoothstep((lip + .0015 - q0[:, 2]) / .004) + side_ * smoothstep((lip + .050 - q0[:, 2]) / .080); fade = smoothstep((q0[:, 2] + .125) / .05); V = V.copy(); V[:, 2] -= .050 * down * fade * front * hd * open_; V[:, 1] += .010 * down * fade * front * hd
        q = V - s.J["Head"]; gap = np.exp(-((q0[:, 2] - lip) / .0042) ** 2) * wide * hd * (q0[:, 1] < -.07); ey = sum(bump(q0, [sx * .0335, -.10, .055], [.015, .04, .008]) for sx in (1, -1)) * hd; throat = .55 * bump(q0, [0, -.06, -.125], [.030, .06, .034]) * (s.b.bone(("Head", "Jaw", "Neck")) > .4); g = np.clip(1.0 * gap * (.75 + .5 * noise(q0, .008, 6)) + .8 * ey + throat * (.55 + .45 * noise(q0, .012, 4)), 0, 1); V = V + np.array([0, .016, 0]) * (gap * wide)[:, None]
        vein = np.exp(-(noise(q0, .040, 27) / .045) ** 2) * smoothstep((.02 - q0[:, 2]) / .08) * hd; rgb = mix(rgb, "#4b3a58", .55 * vein); return V, np.clip(rgb, 0, 1), np.maximum(glow, g), rough

    def maw(s):
        """What stands in the open mouth: light, brightest far down."""
        H = s.J["Head"]; q = s.b.V[s.b.bone(("Head", "Jaw")) > .4] - H; q = q[q[:, 1] < -.07]; at = lambda x: q[np.argsort(np.hypot(q[:, 0] - x, q[:, 2] + .0185))[:6], 1].mean(); G = []
        for a in np.linspace(-1, 1, 15): x = .0215 * a; y = at(x); hi = -.0185 + .0015 * (1 - a * a); lo = -.0195 - .043 * max(1 - a * a, 0) ** .6; G.append([[x, y - .0012 + .0045 * np.sin(np.pi * t) * (1 - a * a), hi + (lo - hi) * t] for t in np.linspace(0, 1, 11)])
        G = np.array(G); F = T.grid_faces(15, 11); v = G.reshape(-1, 3); k = v[F[:, :3]]; F = F if np.cross(k[:, 1] - k[:, 0], k[:, 2] - k[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; a = np.repeat(np.linspace(-1, 1, 15), 11); t = np.tile(np.linspace(0, 1, 11), 15); g = np.clip(np.clip(1 - (a / .9) ** 2, 0, 1) * smoothstep((t - .25) / .5) * (.10 + .75 * (1 - np.abs(np.sin(a * 7 + 1.7 * np.sin(t * 5)))) ** 3), 0, 1)  # threads of light far back, not one lump
        g = g * .42; s.P.put("maw", s.head(H + v), F, "#2a1c30", 0, 0, .3); s.P.paint("maw", mix(np.tile(hexc("#1e1c1f"), (len(v), 1)), "#6a5a72", g), g); s.rigid["maw"] = "Head"

    def slit(s, k, n, z, seed, wide=.020):
        """Splits a cloth from the hem upward into uneven strips."""
        V, Fc, *q = s.P[k]; X = np.asarray(V, float); g = np.random.default_rng(seed); c = s.J2["Hips"]; a = np.arctan2(X[:, 0] - c[0], -(X[:, 1] - c[1])); lo = X[:, 2].min(); out = np.zeros(len(X), bool); body_ = np.abs(X[:, 0]) < np.where(X[:, 2] > .86, .22, .60)
        for t in np.linspace(-np.pi, np.pi, n, endpoint=False) + g.uniform(-.12, .12, n): top = z * g.uniform(.72, 1.0) + lo * 0; w = wide * g.uniform(.6, 1.5) * np.clip((top - X[:, 2]) / (top - lo), 0, 1) ** .7; rr = np.hypot(X[:, 0] - c[0], X[:, 1] - c[1]); out |= (np.abs(np.angle(np.exp(1j * (a - t - .10 * np.sin(X[:, 2] * 9 + t * 5))))) * rr < w) & (X[:, 2] < top) & body_
        s.P[k] = (V, [t for t in Fc if not out[list(t)].all()], *q)

    def tendrils(s, length=.80):
        """Four, where the hand was. They hang on the bones of the fingers and so they reach, close and open."""
        J = s.J2; a, b = J["RightLowerArm"], J["RightHand"]; u = (b - a) / np.linalg.norm(b - a); e = np.cross(u, [0, 1.0, 0]); e /= np.linalg.norm(e); g = np.cross(u, e); o = a + (b - a) * .12; V, Fc, *q = s.P["body"]; X = np.asarray(V, float); k = X - a; al = k @ u; near = (np.linalg.norm(k - al[:, None] * u, axis=1) < .16) & (X[:, 0] < -.18); cut = near & (al > np.linalg.norm(b - a) * .22); s.P["body"] = (V, [t for t in Fc if not cut[list(t)].any()], *q)
        V, Fc, *q = s.P["coat"]; X = np.asarray(V, float); k = X - a; al = k @ u; near = (np.linalg.norm(k - al[:, None] * u, axis=1) < .20) & (X[:, 0] < -.20); ang = np.arctan2(k @ e, k @ g); cut = near & (al > .055 + .045 * np.sin(ang * 3 + 1) + .02 * np.sin(ang * 7)); s.P["coat"] = (V, [t for t in Fc if not cut[list(t)].any()], *q); s.tied = {}
        t = np.linspace(0, 1, 60); P = a + u * (-.030 + .185 * t)[:, None]; v, Fq = f.tube(P, np.interp(t, [0, .25, .55, .8, 1], [.040, .050, .055, .046, .016]) * (1 + .05 * np.sin(t * 40)), 18); j = T.cKDTree(P).query(v)[1]; tt = t[j]; th_ = np.arctan2((v - P[j]) @ g, (v - P[j]) @ e); v = P[j] + (v - P[j]) * (1 + .16 * np.cos(4 * (th_ - .35)) * smoothstep((tt - .2) / .5))[:, None]; split = smoothstep((-np.cos(4 * (th_ - .35)) - .55) / .4) * smoothstep((tt - .3) / .3)
        s.P.put("stump", v, Fq, "#8d8580", 0, 0, .5); s.P.paint("stump", np.clip(mix(mix(np.tile(hexc("#a39d90"), (len(v), 1)) * (1 + .15 * noise(v, .02, 9))[:, None], "#6a4a55", .75 * smoothstep((tt - .1) / .6)), "#38202a", .8 * split), 0, 1), .22 * split); s.tied["stump"] = {"RightLowerArm": np.ones(len(v))}  # the forearm has split along its length; the four grow out of it
        for i, (fn, th) in enumerate(zip(("Index", "Middle", "Ring", "Little"), np.radians([20, 115, 200, 290]))):
            dr = e * np.cos(th) + g * np.sin(th); ln = length * (1.0, .86, 1.12, .78)[i]; t = np.linspace(0, 1, 150); w = np.cross(u, dr); P = o + u * (ln * t)[:, None] + dr * (.022 + .10 * np.sin(np.pi * t * .9) * (1 - .4 * t) + .05 * t ** 2)[:, None] + w * (.055 * np.sin(t * 7 + i * 1.7) * t)[:, None] + np.array([0, -.10, 0]) * (t ** 2)[:, None]; rad = (.0360, .0215, .0300, .0165)[i] * (1 - t) ** (.75, .55, .95, .65)[i] + .0030; rad = rad * (1 + .045 * np.sin(t * 95) + .16 * np.sin(t * 17 + 2 * i) * t + .10 * np.sin(t * 31 + i)); v, Fq = f.tube(P, rad, 22); d, j = T.cKDTree(P).query(v); tt = t[j]; v = P[j] + (v - P[j]) * (1 + .16 * noise(v * [1, 1, .6], .016, 30 + i) - .20 * np.exp(-(noise(v, .018, 80 + i) / .10) ** 2))[:, None]; side = ((v - P[j]) @ -dr) / np.maximum(d, 1e-6); suck = np.clip(smoothstep((side - .72) / .2) * smoothstep((np.sin(tt * 95 + 1.6) - .1) / .5), 0, 1) * (tt < .93); n = "tendril" + fn; s.P.put(n, v, Fq, "#6d5f68", 0, 0, .3); s.P.paint(n, np.clip(mix(mix(np.tile(hexc("#8d8580"), (len(v), 1)) * (1 + .15 * noise(v, .03, i))[:, None], "#4a3a4c", smoothstep(tt / .75)), "#c4b9a6", .5 * suck), 0, 1) * (1 - .34 * np.clip(noise(v * [1, 1, .5], .011, 70 + i), 0, 1) - .22 * np.exp(-(noise(v, .018, 80 + i) / .10) ** 2))[:, None], .30 * suck * (.15 + .85 * tt) * smoothstep((noise(v, .06, 90 + i) + .15) / .5), np.clip(.70 + .22 * noise(v, .020, 60 + i) - .30 * smoothstep((noise(v, .07, 65 + i) - .2) / .4), .32, .95))
            K = [("RightLowerArm", -.05), ("RightHand", .10), ("Right" + fn + "Proximal", .32), ("Right" + fn + "Intermediate", .56), ("Right" + fn + "Distal", .80)]; W = np.array([np.clip(1 - np.abs(tt - c_) / .24, 0, 1) if m_ else np.clip((.12 - tt) / .14 + .3, 0, 1) for m_, (_, c_) in enumerate(K)]); W[-1] = np.where(tt > .80, 1, W[-1]); W /= W.sum(0); s.tied[n] = {k_: w_ for (k_, _), w_ in zip(K, W)}


class Roots(Mouth):
    """The third shape. The fragment has grown into him; there is a man in there and he is afraid."""
    def bared(s):
        """What the second shape still wore over the alb has burst: the chasuble is gone but for one side of it, hanging from the left shoulder; the candles are out and lost."""
        V, Fc, *q = s.P["chasuble"]; X = np.asarray(V, float); lim = .015 + .16 * (1.45 - X[:, 2]) + .036 * noise(np.stack([X[:, 2] * 0, X[:, 2] * 0, X[:, 2]], 1), .24, 31) + .003 * noise(np.stack([X[:, 2] * 0, X[:, 2] * 0, X[:, 2]], 1), .026, 8) - .035 * np.exp(-((X[:, 2] - 1.12) / .035) ** 2) + .030 * np.exp(-((X[:, 2] - .93) / .030) ** 2); keep = X[:, 0] > lim; X = X.copy(); Fc = [t for t in Fc if keep[list(t)].any()]; X[:, 0] = np.maximum(X[:, 0], np.where(np.abs(X[:, 0] - lim) < .06, lim, X[:, 0]))
        par = np.arange(len(X))  # one piece of cloth: whatever the tear has cut off entirely is gone
        def root(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for t in Fc:
            for a_ in t[1:]: par[root(int(a_))] = root(int(t[0]))
        big = np.bincount([root(int(t[0])) for t in Fc]).argmax(); Fc = [t for t in Fc if root(int(t[0])) == big]
        lift = np.exp(-np.clip(X[:, 0] - lim, 0, 1) / .020); X[:, 1] += np.where(X[:, 1] < s.J2["Neck"][1], -1, 1) * lift * (.013 + .006 * np.sin(X[:, 2] * 47)); s.P["chasuble"] = (X.astype(np.float32), Fc, *q)
        for k in ("candles", "orphrey", "pillar"): s.P.pop(k, None)

    def roots(s, seed=5):
        X = np.asarray(s.P["coat"][0], float); g = np.random.default_rng(seed); c = s.J2["Hips"]; L, C, G = [], [], []; zt = 1.02
        def add(v, Fq, tone, gl): L.append((v, Fq)); C.append(np.clip(mix(np.tile(hexc("#1d1a24"), (len(v), 1)) * (1 + .3 * noise(v, .05, 3))[:, None], "#4c4366", tone), 0, 1)); G.append(gl)
        for i in range(26):
            a = i * 2.399 + g.uniform(-.2, .2); R = g.uniform(.42, .86); h = g.uniform(.90, zt + .12); tw = g.uniform(-.9, .9); t = np.linspace(0, 1, 60); rr = .085 + (R - .085) * smoothstep((t - .12) / .88) ** 1.5 + .025 * np.sin(t * 13 + i); aa = a + tw * t; z = h * (1 - t) ** 1.25 + .05 * np.sin(np.pi * t) * g.uniform(0, 1) - .02 * t; P = np.stack([c[0] + rr * np.sin(aa), c[1] - rr * np.cos(aa) * .92, z], 1); w = g.uniform(.012, .060) * (.65 + .6 * np.sin(np.pi * np.clip(t * .9 + .05, 0, 1))) * (1 - .72 * t ** 3); v, Fq = f.tube(P, w, 14); j = T.cKDTree(P).query(v)[1]; crack = np.exp(-((noise(v, .035, 9 + i)) / .06) ** 2); v = P[j] + (v - P[j]) * (1 + .26 * noise(v * [1, 1, .4], .030, 55 + i) - .22 * crack)[:, None]; add(v, Fq, .30 * np.clip(.5 + noise(v * [1, 1, .3], .022, 33 + i), 0, 1) + .12 * crack, np.clip(.30 * crack * smoothstep((.45 - t[j]) / .4) * smoothstep((noise(v, .12, 71 + i) - .05) / .4), 0, 1))
        for i in range(17):  # shards
            a = g.uniform(-np.pi, np.pi); up = i < 6; rr = g.uniform(.20, .34) if up else g.uniform(.30, .75); a = np.pi + g.uniform(-.95, .95) if up else a; o = np.array([c[0] + rr * np.sin(a), c[1] - rr * np.cos(a), .0]); d = np.array([.42 * np.sin(a), -.42 * np.cos(a), 1.0]) if not up else np.array([.10 * np.sin(a), -.14 * np.cos(a), 1.0]); d /= np.linalg.norm(d); l = g.uniform(.85, 1.55) if up else g.uniform(.26, .60); w = l * g.uniform(.040, .058) if up else l * .085; ts = np.linspace(-.06, 1, 40); off = np.cross(d, [0, 1.0, .2]); Q = o + d * (l * ts)[:, None] + off * (w * (1.5 * np.sin(ts * 3.1 + i) + .60 * np.sin(ts * 7.3 + 2 * i)))[:, None]; rad = w * np.interp(ts, [-.06, .10, .45, .62, .64, .84, .86, 1], [1.7, 1.25, .95, .98, .62, .58, .34, .05]) * (1 + .05 * np.sin(ts * 31 + i)); v, Fq = f.tube(Q, rad, 9); jq = T.cKDTree(Q).query(v)[1]; v = Q[jq] + (v - Q[jq]) * (1 + np.clip(.42 * noise(v * [1, 1, .22], .028, 20 + i) + .22 * noise(v, .06, 90 + i), -.35, .5))[:, None]; h = (v - o) @ d / l; ck = np.exp(-(noise(v, .055, 40 + i) / .040) ** 2); add(v, Fq, .10 + .30 * h + .25 * ck, np.clip(.34 * ck * smoothstep((.80 - h) / .6), 0, 1))
        v, Fq = f.join(L); v = np.asarray(v, float); s.P.put("roots", v, Fq, "#1d1a24", 0, 0, .12); s.P.paint("roots", np.clip(mix(np.concatenate(C) * (1 + .30 * noise(v, .012, 62) + .22 * noise(v, .09, 63))[:, None], "#6a6157", .45 * smoothstep((.35 + noise(v, .06, 64) - v[:, 2]) / .5)), 0, 1), np.concatenate(G), np.clip(.93 + .10 * noise(v, .05, 61) - .10 * smoothstep((noise(v, .07, 65) - .45) / .3), .82, 1))


def Fc_col(s, k): return s.P[k][2]


def bishop2(s, rooted=False):
    keep = Bishop.crozier; s.__dict__["crozier"] = lambda: None; bishop(s); s.slit("chasuble", 5, 1.02, 3, .010); s.slit("coat", 5, .62, 5, .010); s.tear("coat", .6, .10, 8); s.tendrils(.74 if rooted else .80); s.maw(); [s.rims(k, 14, -9) for k in ("coat", "chasuble", "pillar")]
    if rooted:
        for k in ("LeftBoot", "RightBoot", *[S + "Sole%d" % i for S in ("Left", "Right") for i in range(4)]): s.P.pop(k, None)
        V, Fc, *q = s.P["body"]; X = np.asarray(V, float); s.P["body"] = (V, [t for t in Fc if X[list(t), 2].min() > .90 or abs(X[t[0], 0]) > .24], *q)
        for k, z in (("coat", .66), ("chasuble", .78), ("pillar", .80)): V, Fc, *q = s.P[k]; X = np.asarray(V, float); a = np.arctan2(X[:, 0], -X[:, 1]); lim = z + .05 * np.sin(a * 2 + 1) + .30 * np.maximum(noise(np.stack([a * .11, a * 0, a * 0], 1), .085, 17), 0) ** 1.6 + .032 * noise(np.stack([a * .11, a * 0, X[:, 2] * .2], 1), .014, 23); wet_ = smoothstep((lim + .20 + .06 * noise(X, .05, 31) - X[:, 2]) / .19); vc_ = s.P.vc.get(k); c_ = np.tile(hexc(Fc_col(s, k)), (len(X), 1)) if vc_ is None or vc_[0] is None else np.asarray(vc_[0], float); s.P.paint(k, np.clip(mix(c_, "#2c2327", .88 * wet_), 0, 1), *([] if vc_ is None else list(vc_[1:]))); inn = (X[:, 2] < lim) & (np.abs(X[:, 0]) < .60); s.P[k] = (V, [t for t in Fc if not inn[list(t)].any()], *q)
        [s.rims(k, 30, -9) for k in ("coat", "chasuble", "pillar")]; s.roots(); s.rigid["roots"] = "Hips"; s.bared()


def bishop3(s): bishop2(s, True)


_b = Pe.SPEC["npc_townsfolk_male"]; _w = __import__("woman").SPEC["npc_townsfolk_female"]; grip = (96, 98, 100, 102, 44); loose = (24, 32, 38, 46, 14); fix = lambda *S: [a + k for a in S for k in FINGERS]
SPEC = dict(
    enemy_grey_husk=(Husk, dict(_b, dress=husk, height=1.70, skin="#8b8a86", stubble=0, hair="#6e6d6a", prop={**_b["prop"], "Spine": (.95, 1, .92), "UpperArm": (.88, 1.06, .88), "LowerArm": (.90, 1.05, .90)}, face=[((.046, -.078, -.018), .028, -.007, (1, 1, 1.2)), ((.050, -.090, .018), .016, .004, (1, 1, .8)), ((.036, -.102, .070), .016, .004, (1.4, 1, .6))])),
    enemy_congregation_gunman=(Foe, dict(_b, dress=gunman, height=1.80, hair="#2a221c", hands={"Right": (86, 90, 96, 100, 40), "Left": (52, 56, 60, 64, 26)}, fixed=fix("Right"))),
    enemy_hearer=(Hearer, dict(_b, dress=hearer, height=1.70, stubble=.3, hair="#2d2a26", prop={**_b["prop"], "Spine": (.98, 1, 1.0)}, face=[((.046, -.078, -.018), .026, -.005, (1, 1, 1.2)), ((.050, -.090, .018), .016, .003, (1, 1, .8))])),
    enemy_gill_gutter=(Gutter, dict(_b, dress=gutter, height=1.60, skin="#9a9c86", stubble=0, hands={"Right": grip, "Left": grip}, fixed=fix("Right", "Left"), prop={**_b["prop"], "Spine": (.90, 1, .90), "Hips": (.94, 1, .92), "UpperArm": (.86, 1.10, .86), "LowerArm": (.92, 1.10, .92), "UpperLeg": (.86, 1.04, .88)}, face=[((.046, -.078, -.018), .028, -.007, (1, 1, 1.2)), ((.050, -.090, .018), .018, .004, (1, 1, .8)), ((.0, -.100, -.066), .024, -.004, (1.2, 1, .8))])))
SPEC.update(
    enemy_named_nell_greeley=(Nell, dict(_w, dress=nell, height=1.70, hair="#3a2c22", mix=(.0, .0, .0), prop={"Head": (1.02, 1.0, 1.02), "Spine": (.95, 1, .95)}, face=[((.046, -.080, -.012), .028, -.006, (1, 1, 1)), ((.050, -.080, .018), .016, .003, (1, 1, .8))])),
    enemy_unseen_usher=(Usher, dict(_b, dress=usher, height=2.60, stubble=0, hands={"Right": loose, "Left": (38, 42, 46, 50, 24)}, fixed=fix("Left"), prop={**_b["prop"], "Head": (.90, .92, .98), "Neck": (.92, 1, .92), "Spine": (.84, 1, .80), "Hips": (.84, 1, .82), "UpperArm": (.80, 1.12, .80), "LowerArm": (.84, 1.14, .84), "Hand": (1.02, 1.16, 1.0), "UpperLeg": (.80, 1, .80), "LowerLeg": (.84, 1, .84)})),
    enemy_elite_lantern_deacon=(Deacon, dict(_b, dress=deacon, height=2.00, stubble=0, hair="#5f5b55", hands={"Right": grip, "Left": grip}, fixed=fix("Right", "Left"), prop={**_b["prop"], "Spine": (1.20, 1, 1.42), "Hips": (1.12, 1, 1.28), "Neck": (1.14, 1, 1.14), "Head": (1.06, 1.0, 1.04), "UpperArm": (1.10, 1.02, 1.10)}, cut={**_b["cut"], "TR": (1.32, .068)})))
SPEC.update(
    enemy_elite_wreck_captain=(Captain, dict(_b, dress=captain, height=2.50, skin="#8f9180", stubble=0, hair="#45443b", bare=-.055, hands={"Right": (100, 103, 106, 108, 44), "Left": (30, 38, 44, 52, 18)}, fixed=fix("Right"), prop={**_b["prop"], "Spine": (1.14, 1, 1.24), "Hips": (1.06, 1, 1.12), "Neck": (1.12, 1, 1.12), "UpperArm": (1.14, 1.02, 1.14), "LowerArm": (1.14, 1.06, 1.14), "Hand": (1.16, 1.08, 1.16)}, face=[((0, -.128, .030), .017, .004, (1.2, 1, .9)), ((.046, -.078, -.018), .028, -.004, (1, 1, 1.1)), ((.036, -.102, .070), .016, .005, (1.4, 1, .6))])),
    enemy_drowned_diver=(Diver, dict(_b, dress=diver, height=2.10, skin="#8f9180", stubble=0, hands={"Right": grip, "Left": (52, 58, 62, 66, 26)}, fixed=fix("Right"), prop={**_b["prop"], "Spine": (1.08, 1, 1.14), "Hand": (1.12, 1.04, 1.12)})))
SPEC.update(
    enemy_boss_tide_bishop=(Bishop, dict(_b, dress=bishop, height=1.90, skin="#a39d90", stubble=0, hair="#77746d", hands={"Right": grip, "Left": grip}, fixed=fix("Right", "Left"), prop={**_b["prop"], "Spine": (.94, 1, .94), "UpperArm": (.92, 1.02, .92), "Head": (1.0, 1.0, 1.04)}, face=[((.046, -.078, -.018), .028, -.007, (1, 1, 1.2)), ((.050, -.090, .018), .016, .005, (1, 1, .8)), ((.036, -.102, .070), .016, .004, (1.4, 1, .6)), ((0, -.128, .030), .016, .006, (1, 1, 1.1))])))
_c = SPEC["enemy_boss_tide_bishop"][1]; _thin = {**_c["prop"], "Neck": (.90, 1, .90), "Spine": (.84, 1, .80), "Hips": (.86, 1, .84), "UpperArm": (.80, 1.10, .80), "LowerArm": (.84, 1.12, .84), "Hand": (1.0, 1.16, 1.0), "Head": (.92, .94, 1.02)}
SPEC.update(enemy_boss_tide_bishop_p2=(Mouth, dict(_c, dress=bishop2, height=3.20, prop=_thin, hands={"Right": loose, "Left": grip}, fixed=fix("Left"))), enemy_boss_tide_bishop_p3=(Roots, dict(_c, dress=bishop3, height=3.40, prop=_thin, hands={"Right": loose, "Left": grip}, fixed=fix("Left"))))
for i, (c, sp) in SPEC.items(): sp["id"] = i
