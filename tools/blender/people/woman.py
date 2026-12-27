"""Women of the town. The dress is the coat pattern sewn shut and cut to the ankle; apron, shawl and headscarf lie over it as they are worn.

python person.py npc_townsfolk_female   (recipes at the end)"""
import numpy as np
from person import *
from person import head_ring
from drowned import closed_rings


def strands(ph, n, seed):
    """Uneven strands round a circle: smooth random values, about n of them, -1 to 1."""
    t = np.random.default_rng(seed).uniform(-1, 1, n); x = (np.asarray(ph) / (2 * np.pi) % 1) * n; i = np.floor(x).astype(int) % n; k = smoothstep(x - np.floor(x)); return t[i] * (1 - k) + t[(i + 1) % n] * k


def brows(s, rgb, k=.62, thick=1.0):
    J, b = s.J, s.b; q = b.V - J["Head"]; front = (b.bone(("Head", "Jaw", "Neck")) > .4) & (q[:, 1] < -.075); x = np.abs(q[:, 0]); t = np.clip((x - .010) / .040, 0, 1); bz = J["LeftEye"][2] - J["Head"][2] + .0155 + .0055 * np.sin(t * 2.3) - .001 * noise(q, .004, 5)
    w = k * smoothstep((.0034 * thick - .0016 * t - np.abs(q[:, 2] - bz)) / .0022) * smoothstep((x - .009) / .004) * smoothstep((.050 - x) / .008) * front; return rgb * (1 - w[:, None]) + hexc(s.spec.get("hair", "#4a3a2c")) * .8 * w[:, None]


class Woman(Person):
    SKIRT = 80  # rounds of evening out round the armholes

    def cloth_weights(s, k, V, F, W, B, names):
        """Below the hips a long skirt is one bell: each side goes with its leg, evenly from one to the other, and all that lies on it does the same."""
        out = super().cloth_weights(k, V, F, W, B, names)
        if k.split("|")[0] == "shawl":  # over the shoulders it lies on the arms and comes down with them
            X = np.asarray(V, float); g = .92 * smoothstep((np.abs(X[:, 0]) - .125) / .115); a = np.zeros_like(out)
            for S, q in (("Left", X[:, 0] > 0), ("Right", X[:, 0] <= 0)): a[q, names.index(S + "UpperArm")] = 1
            arm = [i for i, q in enumerate(names) if "Arm" in q]; body_ = out.copy(); body_[:, arm] = 0; body_ /= np.maximum(body_.sum(1, keepdims=True), 1e-6); return body_ * (1 - g[:, None]) + a * g[:, None]
        if k.split("|")[0] not in ("coat", "skirt", "apron", "aband", "belt", "buckle", "keys"): return out
        return s.bell(out, V, names)

    def bell(s, out, V, names, share=.84, half=.16):
        """share: how much of the leg's swing the cloth takes; half: how far from the middle it belongs to one leg alone."""
        V = np.asarray(V, float); J = s.J2; n = names.index; hip = J["LeftUpperLeg"][2]; knee = J["LeftLowerLeg"][2]; arm = out[:, [i for i, q in enumerate(names) if any(a in q for a in ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]].sum(1); t = smoothstep((hip + .14 - V[:, 2]) / .10) * (arm < .25)
        go = share * smoothstep((hip + .06 - V[:, 2]) / .30); l = smoothstep((V[:, 0] + half) / (2 * half)); low = .42 * smoothstep((knee + .10 - V[:, 2]) / .40); w = np.zeros_like(out); w[:, n("Hips")] = 1 - go
        for S, q in (("Left", l), ("Right", 1 - l)): w[:, n(S + "UpperLeg")] = go * q * (1 - low); w[:, n(S + "LowerLeg")] = go * q * low
        return out * (1 - t[:, None]) + w * t[:, None]


    def dress_(s, col, inside, hem=.150, flare=.150, folds=(8, .0035, .034), sleeve=1.03, waist=.012, hip=.034, collar=True, buttons=None, **kw):
        """Bodice to the throat, taken in at the waist, the skirt in soft pleats down to the shoe."""
        s.shirt(); s.jacket(col, inside, hem=hem, last=-9, collar=collar, flare=two(flat(flare), flat(flare)), folds=folds, belt=True, vent=.01, nl=78, sleeve=(sleeve, sleeve), sleeve_ease=.014, cuff_ease=.018, ease_waist=waist, ease_above=.014, ease_hip=hip, pad=.0015, d=.008,
                 cloth=dict(bend=.25, gsm=.45, bdamp=1.0, frames=60), **kw); s.P.pop("pshirt", None); s.P.pop("scollar", None)
        if buttons: s.coatbuttons(buttons, r=.0075, loose=-1)
        s.stockings(top=hem + .08)

    def stockings(s, col="#26231f", top=.36):
        b = s.b; leg = b.bone(("LowerLeg", "Foot")) > .4; F = b.F[(leg & (b.V[:, 2] < top))[b.F].all(1)]; u = np.unique(F); m = np.full(len(b.V), -1); m[u] = np.arange(len(u)); s.P.put("stockings", rig.skin(b.V, b.W, s.M, b.names)[u], m[F], col, 0, 0, .85)

    def apron(s, col="#a89d86", top=1.120, drop=.30, wide=17):
        """Lies on the skirt from the waist down, its sides follow the pleats under it."""
        P = {k: s.V[s.g.panels[k + "Front"]["id"]][:, :wide] for k in ("Left", "Right")}; X = np.concatenate([P["Right"][:, :0:-1], P["Left"]], 1); z = X[:, wide - 1, 2]; lo = z.min() + drop; X = X[(z < top) & (z > lo)]
        k = np.arange(X.shape[1]); h = np.exp(-.5 * ((k[:, None] - k[None]) / 4.0) ** 2); h /= h.sum(1, keepdims=True); Y = np.einsum("ab,cbd->cad", h, X); Y[:, [0, -1]] = X[:, [0, -1]]
        du, dv = np.gradient(Y, axis=1), np.gradient(Y, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=2)[..., None]; n = n if (n[..., 1]).mean() < 0 else -n; out = np.maximum(((X - Y) * n).sum(2), 0); out = np.max([np.roll(out, q, 1) for q in range(-3, 4)], 0); out = np.einsum("ab,cb->ca", h, out); Y = Y + n * (.0095 + 1.25 * out)[..., None]; Y[-3:] += n[-3:] * .002
        F = T.grid_faces(*Y.shape[:2]); a = Y.reshape(-1, 3)[F[:, :3]]; F = F if np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; V = Y.reshape(-1, 3); s.apw = Y.shape[1]; s.P.put("apron", V, F, col, .0020, 1, .92)
        n1, n2 = noise(V, .13, 61), noise(V, .06, 62); dirt = smoothstep((n1 + .5 * n2 + .1) / .9) * smoothstep((1.02 - V[:, 2]) / .25); s.P.paint("apron", np.clip(np.tile(hexc(col), (len(V), 1)) * (1 + .05 * n1)[:, None] * (1 - .20 * dirt[:, None] * np.array([.8, 1, 1.2])), 0, 1)); s.band("aband", top, col)

    def under_apron(s, margin=.065, foot=.10):
        """The skirt under the apron goes, up to the waistband; near the sides and the lower hem it stays."""
        V, F, *r = s.P["coat"]; V = np.asarray(V, float); A = np.asarray(s.P["apron"][0], float); w = s.apw; A = A.reshape(-1, w, 3); z = V[:, 2]; o = np.argsort(A[:, 0, 2]); x0, x1 = (np.interp(z, A[o, k, 2], A[o, k, 0]) for k in (0, -1)); lo, hi = np.minimum(x0, x1), np.maximum(x0, x1); gone = (z > A[..., 2].min() + foot) & (z < A[..., 2].max() - .002) & (V[:, 0] > lo + margin) & (V[:, 0] < hi - margin) & (V[:, 1] < A[..., 1].mean() + .12) & (T.cKDTree(A.reshape(-1, 3)).query(V)[0] < .10)
        F = [t for t in F if not gone[list(t)].any()]; u = np.unique(np.concatenate([np.asarray(t) for t in F])); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.P["coat"] = (V[u].astype(np.float32), [tuple(int(a) for a in m[list(t)]) for t in F], *r); vc = s.P.vc; vc["coat"] = tuple(None if a is None else np.asarray(a)[u] for a in vc["coat"])

    def band(s, name, z, col, h=.013, bow=True):
        """The string of the apron, tied behind."""
        X = s.V; own = s.g.panels if hasattr(s, "g") and sum(p["id"].size for p in s.g.panels.values()) == len(X) else {}; X = np.concatenate([X[p["id"].ravel()] for k, p in own.items() if "Sleeve" not in k]) if own else X; q = X[np.abs(X[:, 2] - z) < .02]; half = np.abs(np.asarray(s.P['apron'][0], float)[np.asarray(s.P['apron'][0])[:, 2] > z - .03, 0]).max() + .02 if 'apron' in s.P else 0; q = q[np.abs(q[:, 0]) < (9 if half > .24 and own else s.__dict__.get('girth', .19))]; c = np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2]); th = np.asarray(T.TH)[::3]; Y = np.concatenate([np.asarray(s.P[k][0], float) for k in ('coat', 'skirt') if k in s.P] or [X]); Y = Y[(np.abs(Y[:, 2] - z) < .016) & (np.abs(Y[:, 0]) < q[:, 0].max() + .004)]; ang = np.arctan2(Y[:, 0] - c[0], c[1] - Y[:, 1]); rad = np.linalg.norm(Y[:, :2] - c, axis=1); near = np.abs(np.angle(np.exp(1j * (ang[None] - th[:, None])))) < .16; hull = T.hull_radius(q[:, :2] - c, np.zeros(2))[::3]; r = np.array([np.minimum(rad[m].max(), h0) if m.any() else h0 for m, h0 in zip(near, hull)])
        for _i in range(3): r = np.maximum(r, .25 * np.roll(r, 1) + .5 * r + .25 * np.roll(r, -1)); r = .25 * np.roll(r, 1) + .5 * r + .25 * np.roll(r, -1)
        r = r + .0055; ring = lambda d, zz: np.stack([c[0] + (r + d) * np.sin(th), c[1] - (r + d) * np.cos(th), zz - .007 * np.cos(th) + .0025 * np.sin(3 * th + 1)], 1)
        R = np.array([ring(-.004, z - h), ring(0, z - h), ring(.0012, z), ring(0, z + h), ring(-.004, z + h)]); L = [(R.reshape(-1, 3), np.asarray(closed_rings(*R.shape[:2])))]
        if bow:
            p = ring(0, z)[np.argmin(np.cos(th))]; tail = lambda sx, dx, l: f.tube(T.resample(spline([p + [0, .004, 0], p + [sx * .02, .016, -.01], p + [sx * (.02 + dx), .026, -l * .5], p + [sx * (.02 + 1.4 * dx), .030, -l]], 24), 24), .0065, 6); loop = lambda sx: f.tube(T.resample(spline([p + [0, .006, 0], p + [sx * .035, .020, .022], p + [sx * .062, .022, -.002], p + [sx * .035, .018, -.016], p + [0, .008, -.002]], 24), 24), .0060, 6); L += [loop(1), loop(-1), tail(1, .012, .20), tail(-1, .022, .15)]
        v, F = f.join(L); s.P.put(name, v, F, col, 0, 0, .9)

    def shawl(s, col="#4c4a52", front=.34, side=.31, back=.50, gap=1.5, even=False):
        """A knitted square folded to a triangle, laid round the shoulders and hanging as it falls."""
        n, m = 84, 30; th = np.radians(np.linspace(gap, 360 - gap, n + 1)); a = np.abs(np.degrees(th) - 180); L = np.interp(a, [0, 40, 95, 150, 171], [back, back * .86, side, front * .92, front]); r0 = .092; u = np.linspace(0, 1, m + 1)[:, None]; J = s.J2; c = J["Neck"] + [0, -.006, .0]; rr = r0 + L[None] * u
        # flat over the shoulders, then down: along the arms at the sides, steep in front and behind
        zt = np.asarray(s.V)[np.abs(s.V[:, 0]) < .16][:, 2].max(); l = rr - r0; f1 = np.minimum(l, .085); f2 = l - f1; ph = np.radians(76 - 36 * np.abs(np.sin(th)) ** 1.5); q_ = r0 + f1 * np.cos(.35) + f2 * np.cos(ph); X = np.stack([c[0] + q_ * np.sin(th), c[1] - q_ * np.cos(th), zt + .024 - f1 * np.sin(.35) - f2 * np.sin(ph)], -1); g = T.Garment("shawl"); i = g.add("v", X); g.pin["t"] = (i[:2].ravel(), .8); gap < 5 and g.sew(i[2:13, 0], i[2:13, -1]); W, F = np.asarray(s.P["coat"][0]), np.asarray(s.P["coat"][1])
        D, V = f.drape("p_shawl_" + s.tag, g, None, [(W, F)], frames=240, quality=7, bend=.02, gsm=.60, flat=g.pack()["R"])
        if even:  # it slips off one shoulder: the side that lies well is given to both
            V = np.asarray(V, float).copy(); G = V[i]; h_ = n // 2; w_ = np.exp(-((np.arange(n + 1) - h_) / 13.0) ** 2)[None, :, None]; ax_ = c[0]; G = G - np.stack([G[:, h_, 0] - ax_, 0 * G[:, h_, 0], 0 * G[:, h_, 0]], -1)[:, None] * w_; k_ = np.arange(h_ + 1); src = G[:, k_ if even < 0 else n - k_] * [1, 1, 1]; o_ = src.copy(); o_[..., 0] = 2 * ax_ - o_[..., 0]; o_[..., 2] += .006 * np.sin(np.arange(h_ + 1) * .35)[None] * np.linspace(0, 1, m + 1)[:, None]; G[:, n - k_ if even < 0 else k_] = o_; G[:, k_ if even < 0 else n - k_] = src; r_ = slice(2, 15); mid_ = (G[r_, 0] + G[r_, -1]) / 2; G[r_, 0] = mid_; G[r_, -1] = mid_; V[i] = G
        W2, F2 = f.weld(D, V); W2 = np.asarray(W2, float).copy(); u_ = s.J2["LeftUpperArm"]; x0_ = abs(u_[0]) - .035; e_ = np.clip(np.abs(W2[:, 0]) - x0_, 0, None); back_ = (not even) * smoothstep((W2[:, 1] - u_[1] - .005) / .035); W2[:, 0] = np.sign(W2[:, 0]) * (np.abs(W2[:, 0]) - e_ * .82 * back_); W2[:, 1] -= .30 * e_ * back_; s.P.put("shawl", W2, F2, col, .0045, 1, .95)
        n1, n2 = noise(W2, .09, 71), noise(W2, .012, 72); s.P.paint("shawl", np.clip(np.tile(hexc(col), (len(W2), 1)) * (1 + .05 * n1 + .10 * n2)[:, None], 0, 1))

    def muffler(s, col="#5a4a3c", stripe="#8b8168"):
        """A long knitted scarf: twice round the neck, one end down the front of the coat. No cloth simulation; the folds are modelled."""
        J = s.J2; X = np.asarray(s.P["coat"][0], float); A = np.linspace(-np.pi, np.pi, 145)[:-1]; b_ = np.linspace(0, 2 * np.pi, 21)[:-1]; L, C = [], []; base = np.asarray(s.V)[np.abs(s.V[:, 0]) < .10][:, 2].max()
        for q, (zc, R0, h, t, tilt, turn) in enumerate(((base + .006, .099, .034, .021, .016, .4), (base + .040, .086, .032, .019, -.012, 2.6))):
            a, b = np.meshgrid(A, b_, indexing="ij"); fold = 1 + .16 * np.sin(b * 3 + 2.2 * np.sin(a + turn) + q) + .07 * np.sin(b * 5 - a * 3 + q); rr = R0 + .010 * np.cos(a + turn) + t * np.cos(b) * fold; zz = zc + h * np.sin(b) * fold + tilt * np.cos(a) + .006 * np.sin(2 * a + turn) - .010 * np.cos(a)
            G = np.stack([J["Neck"][0] + rr * np.sin(a) * 1.02, J["Neck"][1] - .006 - rr * np.cos(a) * 1.06, zz], -1); F = [(i * 20 + j, ((i + 1) % 144) * 20 + j, ((i + 1) % 144) * 20 + (j + 1) % 20, i * 20 + (j + 1) % 20) for i in range(144) for j in range(20)]; V = G.reshape(-1, 3); t_ = V[list(F[0])]; mid = G[0].mean(0); F = F if np.cross(t_[1] - t_[0], t_[2] - t_[0]) @ (t_.mean(0) - mid) > 0 else [f_[::-1] for f_ in F]; L.append((V, F)); C.append(np.full(len(V), 9.0))
        n, m = 60, 15; u = np.linspace(0, 1, n); x = np.linspace(-1, 1, m); wide = .036 + .010 * u; cx = .030 + .016 * u + .004 * np.sin(u * 7); z = base + .004 - .295 * u; P = np.stack([cx[:, None] + wide[:, None] * x[None], np.zeros((n, m)), np.repeat(z[:, None], m, 1) - .006 * x[None]], -1); ply = .006 + .0045 * np.abs(np.sin(x * 3.2 + .5))[None] + .014 * np.exp(-(u[:, None] / .10) ** 2) + .002 * np.sin(u[:, None] * 19 + x[None] * 2)
        Xf = X[(X[:, 1] < J["Neck"][1]) & (np.abs(X[:, 0]) < .2)]; at = lambda x_, z_: (lambda q: q[:, 1].min() if len(q) else np.nan)(Xf[(np.abs(Xf[:, 0] - x_) < .014) & (np.abs(Xf[:, 2] - z_) < .014)])
        y_ = np.array([[at(*P[i, j, [0, 2]]) for j in range(m)] for i in range(n)]); y_ = np.where(np.isfinite(y_), y_, np.nanmin(y_)); y0_ = J["Neck"][1] - .006 - .119 * 1.06; w_ = np.clip(1 - u / .16, 0, 1)[:, None] ** 1.5; y_ = np.minimum(y_, y_ * (1 - w_) + y0_ * w_)  # it hangs from the wound part and lies on the coat
        for _ in range(8): y_[1:-1] = .25 * y_[:-2] + .5 * y_[1:-1] + .25 * y_[2:]; y_[:, 1:-1] = .25 * y_[:, :-2] + .5 * y_[:, 1:-1] + .25 * y_[:, 2:]
        T1 = P.copy(); T1[..., 1] = y_ - .004 - ply; T0 = P.copy(); T0[..., 1] = y_ - .001; Fa = np.asarray(T.grid_faces(n, m)); q_ = T1.reshape(-1, 3)[Fa[:, :3]]; Fa = Fa if np.cross(q_[:, 1] - q_[:, 0], q_[:, 2] - q_[:, 0])[:, 1].mean() < 0 else Fa[:, ::-1]; k = n * m; rim = [i * m for i in range(n)] + [(n - 1) * m + j for j in range(1, m)] + [i * m + m - 1 for i in range(n - 2, -1, -1)]; side = [(a, b, b + k, a + k) for a, b in zip(rim[:-1], rim[1:])]; V = np.concatenate([T1.reshape(-1, 3), T0.reshape(-1, 3)]); t_ = V[list(side[5])]; side = side if np.cross(t_[1] - t_[0], t_[2] - t_[0]) @ (t_.mean(0) - V[5 * m + m // 2]) > 0 else [f_[::-1] for f_ in side]; L.append((V, [tuple(int(a) for a in t) for t in Fa] + [tuple(int(a) + k for a in t[::-1]) for t in Fa] + side)); C.append(np.tile(np.repeat(1 - u, m), 2))
        rng = np.random.default_rng(3)
        for j in np.linspace(0, m - 1, 11): e = T1[-1, int(round(j))] - [0, -.002, 0]; l = rng.uniform(.022, .034); L.append(f.tube(np.array([e + [0, 0, .004], e + [rng.uniform(-.003, .003), -.001, -l * .5], e + [rng.uniform(-.005, .005), 0, -l]]), np.array([.0026, .0030, .0014]), 5)); C.append(np.full(len(L[-1][0]), -1.0))
        V, F = f.join(L); C = np.concatenate(C); V = np.asarray(V, float); rgb = np.tile(hexc(col), (len(V), 1)) * (1 + .07 * noise(V, .05, 71) + .12 * noise(V, .010, 72))[:, None]; w = np.maximum(np.exp(-((C - .10) / .022) ** 4), np.exp(-((C - .20) / .022) ** 4))[:, None]; s.P.put("shawl", V, F, col, 0, 0, .95); s.P.paint("shawl", np.clip(rgb * (1 - w) + hexc(stripe) * w, 0, 1))

    def mark(s, V, rgb, glow, rough):
        """No shadow of a beard; brows, and lips a little darker than the skin."""
        J, b = s.J, s.b; q = V - J["Head"]; face = b.bone(("Head", "Jaw", "Neck")) > .4; beard = .30 * (smoothstep((.020 - q[:, 2]) / .02) * smoothstep((q[:, 2] + .085) / .02) * smoothstep((.02 - q[:, 1]) / .03) * face)[:, None]; rgb = (rgb - hexc("#4d463f") * beard) / (1 - beard)
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); q = b.V - J["Head"]; front = face & (q[:, 1] < -.075); x = np.abs(q[:, 0]); rgb = brows(s, rgb)
        lip = smoothstep((.0095 * np.sqrt(np.clip(1 - (x / .025) ** 2, 0, 1)) - np.abs(q[:, 2] + .0195)) / .003) * front; rgb = rgb * (1 - .55 * lip[:, None]) + rgb * np.array([.80, .50, .48]) * .55 * lip[:, None]; return V, np.clip(rgb, 0, 1), glow, rough

    def cowl(s, edge, off, zs, n=73, bulge=None):
        """A sheet round the skull, open in front: edge gives the angle of its front border over the height. Rows of points (rest pose), angles in degrees."""
        J, b = s.J, s.b; H = J["Head"]; hd = b.bone(("Head", "Jaw", "Neck")) > .5; u = np.linspace(-1, 1, n); R, A = [], []
        for z in zs:
            V = b.V[hd & (np.abs(b.V[:, 2] - H[2] - z) < .007)]; V = V[np.abs(V[:, 0]) < .082 * max(s.spec["prop"].get("Head", (1,))[0] / 1.02, 1)]; m = V[:, :2].mean(0); r = T.hull_radius(V[:, :2] - m, np.zeros(2)); e = float(edge(z)); a = np.where(u < 0, -1, 1) * (180 - (180 - e) * np.abs(u)); th = np.radians(a); rr = np.interp(np.angle(np.exp(1j * th)), np.append(T.TH, np.pi), np.append(r, r[0])) + off + (bulge(np.abs(a), z, e, th) if bulge else 0)
            R.append(np.stack([m[0] + rr * np.sin(th), m[1] - rr * np.cos(th), np.full(n, H[2] + z)], 1)); A.append(a)
        R = np.array(R)
        for _ in range(3): R[1:-1] = .25 * R[:-2] + .5 * R[1:-1] + .25 * R[2:]
        return R, np.array(A)

    def crown(s, name, R, top, col, thick, rough):
        """Closes the sheet over the crown and puts it on the head."""
        b = s.b; n = R.shape[1]; X = np.concatenate([R.reshape(-1, 3), [R[-1].mean(0) + [0, 0, top]]]); i = np.arange(len(R) * n).reshape(len(R), n); i[:, -1] = np.where(np.linalg.norm(R[:, 0] - R[:, -1], axis=1) < .0015, i[:, 0], i[:, -1]); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); tp = [(i[-1, k], i[-1, k + 1], len(X) - 1) for k in range(n - 1)]; a_ = X[F[:, :3]]; nn = np.cross(a_[:, 1] - a_[:, 0], a_[:, 2] - a_[:, 0]); o = a_.mean(1) - X.mean(0)
        if (nn * o).sum() < 0: F = F[:, ::-1]; tp = [t[::-1] for t in tp]
        s.P.put(name, s.head(X), [*map(tuple, F), *tp], col, thick, 1 if thick else 0, rough); return X

    def head(s, x): b = s.b; return rig.skin(np.asarray(x, float), np.tile(np.eye(len(b.names))[b.names.index("Head")], (len(x), 1)), s.M, b.names)

    def topz(s): b = s.b; return b.V[b.bone(("Head", "Jaw", "Neck")) > .5][:, 2].max() - s.J["Head"][2]

    def shape(s, m, J):
        """A woman's chest under the cloth; how much of it is hers."""
        V = super().shape(m, J); full = s.spec.get("bust", .020)
        if full:
            z = J["UpperChest"][2] - .045
            for sx in (1, -1): x = J["UpperChest"][0] + sx * .078; q = m.V[(np.abs(m.V[:, 2] - z) < .015) & (np.abs(m.V[:, 0] - x) < .015)]; m.inflate(np.array([x, q[:, 1].min() + .012, z]), .085, full, (1, 1, 1))
        return m.V

    def headscarf(s, col="#47525c", off=.0108):
        """A kerchief from the hairline down the cheeks, tied under the chin; it stands off a little at the nape."""
        zt = s.topz(); zs = np.concatenate([np.linspace(-.088, 0, 14)[:-1], np.linspace(0, .052, 9), .092 * (1 - np.linspace(.97, 0, 18) ** 2) ** .2, np.linspace(.092, zt, 12)[1:]]); edge = lambda z: np.interp(z, [-.088, -.060], [20, 46]) if z < -.06 else 72 * np.sqrt(max(1 - max(z / .086, 0) ** 5, 0)) if z > 0 else np.interp(z, [-.06, 0], [46, 72])
        def bulge(d, z, e, th): low = smoothstep((.02 - z) / .09); rim = np.exp(-((d - e) / 9) ** 2) * (z < .10); return .009 * np.exp(-((d - 92) / 24) ** 2 - ((z - .018) / .040) ** 2) + .009 * low * smoothstep((d - 90) / 60) - .0040 * (1 - np.abs(np.sin(np.radians(d) * 5 + (z - .02) * 34))) ** 3 * smoothstep((.09 - z) / .06) - .011 * rim + (.0042 * np.sin(np.radians(d) * 9 + z * 60) + .002 * np.sin(np.radians(d) * 17 + 2)) * (.25 + .75 * low) * (1 - rim) * (z < .11)
        R, _a = s.cowl(edge, off, zs, bulge=bulge); H = s.J["Head"]; k = smoothstep((np.abs(_a) - 105) / 55) * smoothstep(-(R[..., 2] - H[2]) / .085); R[..., 2] -= .022 * k; R[..., 1] += .016 * k  # its point hangs down the nape
        V, F, *r_ = s.P["body"]; q = np.asarray(V, float) - s.J2["Head"]; ear = (np.abs(q[:, 0]) > .0775) & (q[:, 2] > -.05) & (q[:, 2] < .07) & (q[:, 1] > -.05); s.P["body"] = (V, [t for t in F if not ear[list(t)].any()], *r_)  # the ears lie flat under it
        s.crown("scarf", R, .005, col, .0022, .92)
        E = np.concatenate([R[2:-9, 0], R[2:-9, -1][::-1]]); E = T.resample(E, 90); [E.__setitem__(slice(1, -1), .25 * E[:-2] + .5 * E[1:-1] + .25 * E[2:]) for _ in range(6)]; E = E + [0, -.003, 0]; k_ = np.linspace(0, 1, 90); s.P.put("ribbon", s.head(f.tube(E, .0034 + .0009 * np.sin(k_ * 41) + .0006 * np.sin(k_ * 17), 8)[0]), f.tube(E, .0062, 8)[1], "#%02x%02x%02x" % tuple(int(.86 * int(col[k:k + 2], 16)) for k in (1, 3, 5)), 0, 0, .92)  # the edge is folded over
        n = np.asarray(R).shape[1]; v = np.asarray(s.P["scarf"][0], float); c = np.minimum(np.arange(len(v)) % n, n - 1 - np.arange(len(v)) % n); hem = np.where(np.arange(len(v)) < R.shape[0] * n, c, 99); rgb = np.tile(hexc(col), (len(v), 1)) * (1 + .12 * noise(v, .03, 5) + .08 * noise(v, .010, 6))[:, None]; b = (np.exp(-((hem - 5) / 1.6) ** 2) * .28)[:, None]; s.P.paint("scarf", np.clip(rgb * (1 - b) + hexc("#8f8672") * b, 0, 1))  # a pale stripe along the edge, or scarf and face run into one shape
        p = (R[0][0] + R[0][-1]) / 2; p = p + [0, -.006, -.004]; k, Fk = uvsphere(.011); L = [(k * [1.25, .9, .9] + p, np.asarray(Fk))]
        L += [f.tube(T.resample(spline([p, p + [sx * .016, -.010, -.010], p + [sx * .028, -.012, -.040], p + [sx * .036, -.006, -l]], 20), 20), np.linspace(.0050, .0150, 20), 10) for sx, l in ((1, .085), (-1, .064))]; v, Fv = f.join(L); v = np.asarray(v, float); v[:, 1] = p[1] - .006 + (v[:, 1] - p[1] + .006) * .22 - .034 * np.clip((p[2] - v[:, 2]) / .030, 0, 1.3); s.P.put("knot", s.head(v), Fv, col, 0, 0, .92)

    def kerchief_hair(s):
        """Under a kerchief only the hair at the forehead and the temples is there."""
        V, F, *r = s.P["hair"]; q = np.asarray(V) - s.J2["Head"]; keep = (q[:, 1] < -.045) & (q[:, 2] < .088); s.P["hair"] = (V, [t for t in F if keep[list(t)].all()], *r)

    def dome(s, R):
        """A head of hair is round on top and narrower above the temples, not a pot."""
        H = s.J["Head"]; c = R[-1].mean(0); last = R[-1]; R = np.concatenate([R, *[(c + (last - c) * [t, t, 0] + [0, 0, .0045 * (1 - t * t)])[None] for t in (.82, .62, .42, .22, .08)]]); r = np.hypot((R[..., 0] - c[0]) / .072, (R[..., 1] - c[1]) / .088); z = R[..., 2] - H[2]; top = smoothstep((z - .075) / .035); R[..., 2] += getattr(s, "DOME", .013) * np.clip(1 - r ** 2, 0, 1) * top; R[..., 0] = H[0] + (R[..., 0] - H[0]) * (1 - .045 * smoothstep((z - .045) / .05)); return R

    def root(s, R, A):
        """Shadow where the hair leaves the skin."""
        d = np.minimum(np.abs(R - R[:, :1]).sum(-1), np.abs(R - R[:, -1:]).sum(-1)); return (.88 + .12 * smoothstep(d / .022)).ravel()

    def wisps(s, R, c, col, seed, tied, n=9):
        """A few locks that have come loose at the temples and the nape. Each is a flat, tapering lock of its own, whole in the light model too; many thin ones turn into a ragged edge there."""
        rng = np.random.default_rng(seed + 40); cen = R.mean((0, 1)); L = []; m, w = R.shape[:2]
        for i in range(n):
            sg = 1 if i % 2 else -1; r = int(m * rng.uniform(.12, .46)); at = rng.integers(2, 9); p = R[r, at]; p = p if np.sign(p[0] - cen[0]) == sg else R[r, w - 1 - at]; l = rng.uniform(.030, .060) * (1 if tied else .7); k = np.linspace(0, 1, 9)[:, None]; bend = rng.uniform(-.012, .004)
            L.append(f.tube(p + k * [sg * .002, bend, -l] + np.sin(np.pi * k) * [sg * rng.uniform(.002, .006), 0, 0] + np.sin(2.4 * np.pi * k) * [0, rng.uniform(.001, .003), 0], rng.uniform(.0012, .0020) * (1.04 - k[:, 0] ** 1.5), 4))
        V, F = f.join(L); s.P.put("wisps", s.head(V), F, col, 0, 1, .55); s.P.paint("wisps", np.clip(np.tile(hexc(col), (len(V), 1)) * (.92 + .10 * noise(V, .012, seed))[:, None], 0, 1))

    knot_z = .010

    def underlay(s, X, shape, col, cen):
        G = X.reshape(shape); d = np.minimum(np.linalg.norm(G - G[:, :1], axis=-1), np.linalg.norm(G - G[:, -1:], axis=-1)).ravel(); o = (X - cen) * [1, 1, .6]; o /= np.linalg.norm(o, axis=1)[:, None]; Y = X - o * (.0014 + .0060 * np.exp(-d / .006))[:, None]
        V, F, *r = s.P["hair"]; q = s.head(Y); V = np.asarray(V, float).copy(); V[:len(q)] = q; s.P["hair"] = (V.astype(np.float32), F, *r); s.P.paint("hair", np.clip(np.asarray(s.P.vc["hair"][0]) * .80, 0, 1))

    def locks(s, X, shape, col, grey, seed, tied, c, part, low):
        """The hair itself: flat, overlapping locks over a dark underlayer, each growing thin out of the skin, swelling and running out. Tied: from the hairline and the parting round the head to the knot. Loose: from the parting down to the hem, no two the same length."""
        s.few = []; rng = np.random.default_rng(seed + 90); m, w = shape[:2]; G = X.reshape(shape); H = s.J["Head"]; cen = H + [0, .012, .035]; Q = X - cen; R_ = np.linalg.norm(Q, axis=1); t = T.cKDTree(Q / R_[:, None]); L, C = [], []
        def lay(D):  # directions from the middle of the head -> points on the hair
            D = D / np.linalg.norm(D, axis=1)[:, None]; d, i = t.query(D, k=6); k = 1 / (d + .01) ** 2; return cen + D * ((R_[i] * k).sum(1) / k.sum(1))[:, None], D
        def lock(P, N, width, lift, tone, tip=.12, root=.10):
            n = len(P); u = np.linspace(0, 1, n); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; b = np.cross(d, N); b /= np.linalg.norm(b, axis=1)[:, None]; N = np.cross(b, d); a = np.linspace(-1, 1, 13); sh = np.minimum(smoothstep(u / root) * .8 + .2, smoothstep((1 - u) / tip) * .92 + .08); hw = width * .5 * sh
            ph = rng.uniform(0, 6.3, 3); fib = .00028 * np.sin(a[None] * 15 + ph[0] + 1.5 * np.sin(u * 5 + ph[1])[:, None]); rise = np.minimum(smoothstep(u / .10), smoothstep((1 - u) / .10) * .8 + .2)
            V = P[:, None] + b[:, None] * (a[None] * hw[:, None])[..., None] + N[:, None] * ((lift * rise)[:, None] + (1 - a[None] ** 2) * .30 * hw[:, None] * .75 - .0014 + fib)[..., None]
            F = T.grid_faces(n, 13); q = V.reshape(-1, 3)[F[:, :3]]; o = np.repeat(N, 13, 0)[F[:, 0]]; turn = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * o).sum() < 0; F = F[:, ::-1] if turn else F
            e = np.unique(np.linspace(0, n - 1, 8 if tied else 10).round().astype(int)); f_ = T.grid_faces(len(e), 3); s.few.append((V[e][:, [0, 6, 12]].reshape(-1, 3), f_[:, ::-1] if turn else f_))
            g = tone * (.90 + .10 * np.sin(a[None] * 15 + ph[0] + 1.5 * np.sin(u * 5 + ph[1])[:, None]) - .16 * a[None] ** 4) * (.86 + .14 * smoothstep(u / .15))[:, None]; L.append((V.reshape(-1, 3), F)); C.append(np.stack([g.ravel(), np.full(g.size, grey * rng.uniform(.35, 1.05))], 1))
        full = tied and getattr(s, "FULL", False); tone = lambda: rng.uniform(.74, 1.20) if full else rng.uniform(.90, 1.10); u = np.linspace(0, 1, 26)[:, None]
        if tied:
            d1 = c - cen; d1 = d1 / np.linalg.norm(d1); S = []
            for side in (0, w - 1):  # along the hairline, one every few millimetres
                E = G[:, side]; l = np.append(0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))); keep = E[:, 2] - H[2] < (.119 if full else .062); l = l[keep]; E = E[keep]
                for q in np.arange(.004, l[-1], .0055 if full else .0090): S.append((np.array([np.interp(q + rng.uniform(-.002, .002), l, E[:, k]) for k in range(3)]), 0))
            for y in np.concatenate([np.linspace(-.104, -.040, 26 if full else 17), np.linspace(-.033, .055, 20 if full else 12)]):  # and along the parting, to both sides of it
                for sx in (1, -1): S.append((lay(np.array([[H[0] + part + sx * .0026, H[1] + y, H[2] + .125]]) - cen)[0][0], sx))
            for p, sx in S:
                d0 = (p - cen) / np.linalg.norm(p - cen); sg = sx or (1 if p[0] > H[0] + part * (d0[2] > .5) else -1); front = smoothstep((.25 - d0 @ d1) / .9); mid = np.array([sg * .95, .10 + .35 * (d0[1] > -.2), np.clip(d0[2] * .62 + .08, -.45, .70)]); mid = mid * front + (d0 + d1) * .5 * (1 - front) + [sg * .12 * (1 - front), 0, 0]; k_ = np.clip((-.030 - (p[1] - H[1])) / .074, 0, 1) if sx else 0; k_ = k_ * (.30 if full else 1); mid = mid if not sx else np.array([sg * (1.0 + .15 * k_), .25 - 1.05 * k_, .46 - .10 * k_])  # from the parting the hair falls over the temple first and goes back from there
                D = d0 * (1 - u) ** 2 + 2 * mid * u * (1 - u) * 1.0 + d1 * u ** 2; P, N = lay(D); P[0] = p; hz = P[:, 2] - H[2]; P = P + N * ((.0042 if full else .0016) * np.sin(2 * np.pi * u[:, 0] * 3.2 + d0[2] * 4) * smoothstep(u[:, 0] / .2) * smoothstep((1 - u[:, 0]) / .2))[:, None]
                if full:
                    E_ = np.concatenate([G[:, 0], G[:, w - 1]]); near = np.exp(-(T.cKDTree(E_[E_[:, 2] - H[2] > .03]).query(P)[0] / .016) ** 2); wv = (.0042 * np.sin(2 * np.pi * u[:, 0] * 3.2 + d0[2] * 4) * smoothstep(u[:, 0] / .2) * smoothstep((1 - u[:, 0]) / .2)); P = P - N * ((wv + .0030) * near)[:, None]
                lock(P, N, rng.uniform(.0055, .0135) if full else rng.uniform(.010, .021), rng.uniform(.0002, .0026 if full else .0020), tone(), tip=.18, root=.05 if sx else .20 if full else .12)
        else:
            for layer, step in ((0, 4), (1, 5)):
                for j0 in range(0, w, step):
                    j = float(np.clip(j0 + rng.uniform(-2, 2), 0, w - 1)); a0 = m - 1; a1 = rng.uniform(0, 3) if layer == 0 else rng.uniform(1, 13); r_ = a0 + (a1 - a0) * u[:, 0]; jj = np.clip(j + 2.5 * np.sin(u[:, 0] * 5 + j) * u[:, 0], 0, w - 1); i0 = np.floor(r_).astype(int); k0 = np.floor(jj).astype(int); i1 = np.minimum(i0 + 1, m - 1); k1 = np.minimum(k0 + 1, w - 1); fr, fj = (r_ - i0)[:, None], (jj - k0)[:, None]
                    P = (G[i0, k0] * (1 - fj) + G[i0, k1] * fj) * (1 - fr) + (G[i1, k0] * (1 - fj) + G[i1, k1] * fj) * fr; top = H + [part, -.01, 0]; P[0] = P[0] * .35 + np.array([top[0], P[0][1], P[0][2]]) * .65
                    for _ in range(2): P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
                    N = (P - cen) * [1, 1, .4]; N /= np.linalg.norm(N, axis=1)[:, None]; P = np.concatenate([P, P[-1:] + (P[-1] - P[-2]) / max(np.linalg.norm(P[-1] - P[-2]), 1e-6) * rng.uniform(.003, .012) - N[-1:] * .004]); N = np.concatenate([N, N[-1:]])
                    lock(P, N, rng.uniform(.0065, .0125), .0004 + layer * .0018 + rng.uniform(0, .0022), rng.uniform(.74, 1.20), tip=.26, root=.10)
        V, F = f.join(L); C = np.concatenate(C); rgb = hexc(col) * C[:, :1]; g_ = np.clip(C[:, 1:], 0, .85); return V, F, np.clip(rgb * (1 - g_) + hexc("#8b867d") * g_, 0, 1)

    def updo(s, col="#4a3a2c", grey=.15, bun=.034, at=(.012, .010), off=.006, part=.020, seed=3, ear=0, low=-.046, ang=(150, 143, 131, 116, 103, 91, 76, 58, 42)):
        """Hair parted at one side and drawn back into a knot low on the back of the head. at: (how far behind the skull, height over the head joint). No bun: a man's hair, combed with water."""
        s.FULL = bool(bun) or getattr(s, "FINE", False); off = off + .0035 * s.FULL; s.knot_z = at[1]; hk = s.spec["prop"].get("Head", (1, 1, 1))[1]; X = s.bob(col, grey, off, low * hk, part, seed, tied=True, border=lambda z: np.interp(z / hk, [low, -.030, .0, .030, .046, .062, .085, .104, .116], ang) * smoothstep((.1285 - z / hk) / .010))
        if not bun: return
        c = np.array([s.J["Head"][0] + part * .2, X[:, 1].max() + at[0], s.J["Head"][2] + at[1]]); k, Fk = uvsphere(1.0); th = np.arctan2(k[:, 0], k[:, 2]); rad = np.hypot(k[:, 0], k[:, 2]); sw = th * 3 + rad * 9; B = k * [bun, bun * .72, bun * .92] * (1 + .06 * np.sin(sw * 2) + .025 * np.sin(sw * 7))[:, None] + c
        s.P.put("bun", s.head(B), Fk, col, 0, 0, .5); s.P.paint("bun", np.clip(hexc(col) * (.88 + .16 * np.sin(sw * 7))[:, None] * (1 - grey * .4) + hexc("#8b867d") * grey * .4, 0, 1))

    def bob(s, col="#2e2520", grey=0, off=.012, low=-.070, part=.022, seed=4, tied=False, border=None, wisps=True):
        """Cut to the jaw, parted at one side."""
        flow = 0 if tied else 1; zt = s.topz(); zs = np.concatenate([np.linspace(low, .102, 60), np.linspace(.102, zt - .0005, 26)[1:]]); edge = (lambda z: border(z) + (2.6 * np.sin(z * 210 + seed) + 1.6 * np.sin(z * 97 + 2 * seed)) * (z < .118)) if border else (lambda z: np.interp(z, [-.075, -.040, .0, .040, .070, .092, .106, .116], [112, 110, 102, 88, 72, 56, 44, 30]) * smoothstep((.1285 - z) / .010))
        R, A = s.cowl(edge, off, zs, n=201, bulge=lambda d, z, e, th: -(max(off - .0012, .004) if tied else .007) * np.exp(-((d - e) / ((24 if getattr(s, "FULL", False) else 11) if tied else 6)) ** 2) * (z < .118) + flow * (.010 * np.exp(-((d - 92) / 26) ** 2 - ((z - .012) / .05) ** 2) + .010 * smoothstep((.0 - z) / .07) * smoothstep((d - 100) / 50) - .012 * smoothstep((-.050 - z) / .02)))
        R = s.dome(R); root = np.append(s.root(R, A), 1); X = R.reshape(-1, 3); cen = R.mean((0, 1)); top = s.J["Head"] + [part, -.01, zt]; q = X - top; ph = np.arctan2(q[:, 0], -q[:, 1]) if not tied else 1.35 * np.arctan2(X[:, 0] - s.J["Head"][0] - part * .2, X[:, 2] - s.J["Head"][2] - .012); wob = noise(X, .05, seed) * .12; out = (X - cen) * [1, 1, .4]; out /= np.linalg.norm(out, axis=1)[:, None]; far = smoothstep((np.linalg.norm(q[:, :2], axis=1) - .008) / .03); lz = X[:, 2] - s.J["Head"][2]; side = smoothstep((.085 - lz) / .05); g = strands(ph + wob * .5, 110, seed) * .0005 + strands(ph + wob * .3, 19, seed + 1) * .0013 + (.0026 if tied else .0036) * side * np.sin(2 * np.pi * lz / .034 + 2.2 * np.sin(ph) + seed);  # combed into soft waves at the sides
        X = X + out * (g * far)[:, None]; s.crown("hair", X.reshape(R.shape), .0003, col, 0, .5); ph = np.append(ph, 0)
        g_ = grey * smoothstep((strands(ph, 70, seed + 4) + .5) / 1.2)[:, None]; s.P.paint("hair", np.clip(np.tile(hexc(col), (len(ph), 1)) * (.92 + .11 * strands(ph + np.append(wob, 0), 190, seed + 2) + .08 * strands(ph, 31, seed + 3) - .16 * np.exp(-(np.append(np.linalg.norm(q[:, :2] * [1, .12], axis=1), 0) / .0022) ** 2))[:, None] * (1 - g_) + hexc("#8b867d") * g_, 0, 1) * root[:, None])
        if wisps:  # what was the whole of the hair is the underlayer now: a little smaller, darker, and gone before the hairline
            s.underlay(X, R.shape, col, cen)
            V, F, rgb = s.locks(X, R.shape, col, grey, seed, tied, np.array([s.J["Head"][0] + part * .2, X[:, 1].max() + .004, s.J["Head"][2] + s.knot_z]) if tied else None, part, low); V0, F0, *r_ = s.P["hair"]; n0 = len(V0); c0 = np.asarray(s.P.vc["hair"][0]).copy(); pl = np.append(np.exp(-((X[:, 0] - s.J["Head"][0] - part) / .0024) ** 2) * (X[:, 2] - s.J["Head"][2] > .100) * smoothstep((s.J["Head"][1] + .050 - X[:, 1]) / .02), 0)[:, None] * (.75 if tied else 0); c0 = c0 * (1 - pl) + hexc(s.spec["skin"]) * .62 * pl; s.P["hair"] = (np.concatenate([V0, s.head(V)]).astype(np.float32), [tuple(int(a) for a in t) for t in F0] + [tuple(int(a) + n0 for a in t) for t in F], *r_); s.P.paint("hair", np.concatenate([c0, rgb]))
            G = np.asarray(V0, float)[:-1].reshape(R.shape); a = np.unique(np.linspace(0, G.shape[0] - 1, 17).round().astype(int)); b_ = np.unique(np.linspace(0, G.shape[1] - 1, 25).round().astype(int)); g = G[a][:, b_]; n = len(b_); q = np.concatenate([g.reshape(-1, 3), np.asarray(V0, float)[-1:]]); fs = [*map(tuple, T.grid_faces(*g.shape[:2]))] + [(len(q) - 1 - n + k, len(q) - n + k, len(q) - 1) for k in range(n - 1)]; mid = q.mean(0)
            fs = [t if np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]]) @ (q[list(t)].mean(0) - mid) > 0 else t[::-1] for t in fs]; V_, F_ = f.join(s.few); s.__dict__.setdefault("light", {})["hair"] = (np.concatenate([q, s.head(V_)]), fs + [tuple(int(i) + len(q) for i in t) for t in F_])
            0 and s.wisps(X.reshape(R.shape), np.array([s.J["Head"][0], X[:, 1].max(), s.J["Head"][2] + low]), col, seed, tied)
        return X

    def suit(s, col, inside, skirt, hem=.84, below=.26, closed=True, last=-.10, flare=.10, folds=(6, .002, .020), jflare=.10, buttons=None, blouse="#8d8468", collar=True, waist=.014, keepcollar=False, **kw):
        """A jacket, a cardigan or a coat over a skirt. The skirt is the lower half of the dress; what the jacket covers goes in under it."""
        s.dress_(skirt, "#2a241d", hem=below, flare=flare, folds=folds, collar=False, hip=.024); V, F, _c, *r = s.P["coat"]; V = np.asarray(V, float); vc = s.P.vc["coat"]; k = (V[:, 2] < 1.06) & ((np.abs(V[:, 0]) < .27) | (V[:, 2] < .80)); s.P["skirt"] = (V.astype(np.float32), [tuple(int(a) for a in t) for t in F if k[list(t)].all()], skirt, *r); u = np.unique(np.concatenate([np.asarray(t) for t in s.P["skirt"][1]])); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.P["skirt"] = (V[u].astype(np.float32), [tuple(int(a) for a in m[list(t)]) for t in s.P["skirt"][1]], skirt, *r); s.P.vc["skirt"] = tuple(None if a is None else np.asarray(a)[u] for a in vc)
        s.shirt(); s.jacket(col, inside, hem=hem, closed=closed, last=last, collar=collar, flare=two(flat(jflare), flat(jflare)), belt=True, sleeve=(1.03, 1.03), sleeve_ease=.010, cuff_ease=.012, ease_waist=waist, ease_above=.016, ease_hip=.046, pad=.0015, d=.011, cloth=dict(bend=.5, gsm=.6, bdamp=1.0, frames=50), **kw)
        s.P["pshirt"] = (*s.P["pshirt"][:2], blouse, *s.P["pshirt"][3:]); keepcollar or s.P.pop("scollar", None)
        if "scollar" in s.P: s.P["scollar"] = (*s.P["scollar"][:2], blouse, *s.P["scollar"][3:]); s.P.vc.pop("scollar", None)  # collar and front are one blouse
        s.tuck("skirt", "coat", .040, .034); s.hide("skirt", ["coat"], .075, .09)
        if buttons: s.coatbuttons(buttons, r=.0095, loose=-1)

    def on_cloth(s, P, off, k=14, r=.010, front=False):
        """Points laid down on the coat: each goes to the cloth nearest to it and stands off it by off."""
        V, F, *_ = s.P["coat"]; V = np.asarray(V, float); quads = np.array([t if len(t) == 4 else (*t, t[-1]) for t in F]); N = np.asarray(T.Body(V, quads).N, float); trunk = np.abs(V[:, 0]) < .21; V, N = V[trunk], N[trunk]; c = np.array([0, V[:, 1].mean(), 1.20]); N = N * np.where(((V - c) * N).sum(1) < 0, -1, 1)[:, None]; P = np.asarray(P, float); q = P.reshape(-1, 3)
        if front: m = (N[:, 1] < -.25) & (V[:, 1] < c[1]); V, N = V[m], N[m]; d, i = T.cKDTree(V[:, [0, 2]]).query(q[:, [0, 2]], k=k)
        else: d, i = T.cKDTree(V).query(q, k=k)
        w = np.exp(-(d / r) ** 2) + 1e-6; w /= w.sum(1, keepdims=True); A = (V[i] * w[..., None]).sum(1); B = (N[i] * w[..., None]).sum(1); B /= np.linalg.norm(B, axis=1)[:, None]
        if front: A[:, [0, 2]] = q[:, [0, 2]]
        return (A + B * np.asarray(off).reshape(-1, 1)).reshape(P.shape)

    def strip(s, name, X, col, thick=.0030, rough=.92, tone=.05):
        F = T.grid_faces(*X.shape[:2]); V = X.reshape(-1, 3); a = V[F[:, :3]]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); o = a.mean(1) - [0, s.J2["Neck"][1], 0]; F = F[:, ::-1] if (n * o * [1, 1, 0]).sum() < 0 else F; s.P.put(name, V, F, col, thick, 1, rough); s.P.paint(name, np.clip(np.tile(hexc(col), (len(V), 1)) * (1 + tone * noise(V, .05, 31))[:, None], 0, 1))

    def revers(s, low, wide, col, x0=.004, back=.050, notch=None, off=.0065, name="collar", zn=None, n=9):
        """The turned-back edge of a coat: from the lowest button up over the chest, round the neck and down again, in one piece. wide: its breadth on the chest; notch: (height, depth) of the cut in its edge."""
        J = s.J2; y0 = J["Neck"][1]; zn = zn or J["Neck"][2] - .058; t = np.linspace(0, 1, 40); L = []; zf = zn - .050
        for sg in (1, -1):
            z = low + (zf - low) * t; xi = x0 + (.058 - x0) * t ** 1.15; xo = xi + wide * np.sin(np.pi * np.clip(t * .56 + .02, 0, 1)) ** .8
            if notch: xo = xo - notch[1] * np.clip(1 - np.abs(z - notch[0]) / .012, 0, 1)
            G = s.on_cloth(np.stack([xi + (xo - xi) * u for u in np.linspace(0, 1, n)], 1)[..., None] * [sg, 0, 0] + np.stack([z * 0, z * 0, z], 1)[:, None], np.full(40 * n, off) + np.tile(.0035 * np.sin(np.pi * np.linspace(0, 1, n)), 40), front=True); L.append(G)
        a = np.radians(np.linspace(52, 308, 41)); u = np.linspace(0, 1, n); e0, e1 = L[0][-1], L[1][-1]; ri = np.interp(np.degrees(a), [52, 90, 180, 270, 308], [.074, .072, .068, .072, .074]); ro = ri + np.interp(np.degrees(a), [52, 180, 308], [wide * .85, back, wide * .85]); B = np.stack([np.stack([np.sin(a) * (ri + (ro - ri) * k), y0 - np.cos(a) * (ri + (ro - ri) * k), np.full(41, zn + .045 - .045 * k)], 1) for k in u], 1); B = s.on_cloth(B, np.full(41 * n, off) + np.tile(.0035 * np.sin(np.pi * u), 41))
        for k in range(8): w = smoothstep((8 - k) / 8); B[k] = B[k] * (1 - w) + (e0 + (B[8] - B[0]) * k / 8) * w; B[-1 - k] = B[-1 - k] * (1 - w) + (e1 + (B[-9] - B[-1]) * k / 8) * w
        X = np.concatenate([L[0], B[1:-1], L[1][::-1]]); 
        for _ in range(2): X[1:-1] = .25 * X[:-2] + .5 * X[1:-1] + .25 * X[2:]
        X = s.on_cloth(X, np.full(X.shape[0] * n, off) + np.tile(.0060 * np.sin(np.pi * u ** .6), len(X)), r=.014)
        for _ in range(6): X[1:-1] = .25 * X[:-2] + .5 * X[1:-1] + .25 * X[2:]
        X = s.on_cloth(X, np.full(X.shape[0] * n, off) + np.tile(.0060 * np.sin(np.pi * u ** .6), len(X)), r=.007); X[1:-1] = .25 * X[:-2] + .5 * X[1:-1] + .25 * X[2:]; s.strip(name, X, col, thick=.0050); V = np.asarray(s.P[name][0], float); m_ = np.zeros(X.shape[:2]); m_[:, -2] = 1; m_ = m_.ravel(); vc = s.P.vc[name][0]; m_ = m_ if len(m_) == len(vc) else np.zeros(len(vc)); s.P.paint(name, vc * (1 - .38 * m_[:, None]))  # the seam along its edge

    def vee(s, low, top, half, col="#b3a88f", off=.0050):
        """The blouse that shows between the turned-back edges."""
        C_ = np.asarray(s.P["coat"][0], float); n_ = s.J2["Neck"]; on_ = (C_[:, 1] < n_[1] + .02) * smoothstep((C_[:, 2] - top + .055) / .012) * smoothstep((.092 - np.hypot(C_[:, 0], C_[:, 1] - n_[1])) / .006); vc_ = s.P.vc.get("coat"); rest_ = [] if vc_ is None else list(vc_[1:]); base_ = np.tile(hexc(s.P["coat"][2]), (len(C_), 1)) if vc_ is None or vc_[0] is None else np.asarray(vc_[0], float); s.P.paint("coat", base_ * (1 - on_[:, None]) + hexc(col) * on_[:, None], *rest_)  # what is left of the coat beside the collar counts as blouse
        top += .016; n, m = 60, 45; t = np.linspace(0, 1, n); z = low + (top - low) * t; x = np.linspace(-1, 1, m); zf = s.J2["Neck"][2] - .108; half_ = .016 + .058 * np.clip((z - low) / (zf - low), 0, 1.45) ** 1.15; half_ = half_ * (1 - .10 * smoothstep((z - top + .030) / .030)); G = np.stack([np.stack([half_ * u, z * 0, z], 1) for u in x], 1)
        X = np.abs(G[..., 0]); up = smoothstep((z - top + .030) / .030)[:, None]; band = smoothstep((.0118 - X) / .0015); wob = noise(G.reshape(-1, 3), .06, 23).reshape(n, m); side = np.sign(G[..., 0]) + .13
        fold = (1 - np.abs(np.sin(G[..., 0] * 95 + side * (top - z)[:, None] * 5.5 + 1.1 * wob))) ** 1.6 * smoothstep((X - .014) / .010) * (1 - .8 * up)  # gathered at the collar, drawn toward the lowest button
        s.strip("bib", s.on_cloth(G, (off * (1 - .60 * up) + .0016 * band * (1 - .6 * up) + .0030 * fold).ravel(), front=True), col, .0, .9); vc = s.P.vc.get("bib"); k_ = len(np.asarray(s.P["bib"][0])) // (n * m); seam = np.exp(-((X - .0105) / .0011) ** 2)
        shade = 1 + (-.34 * seam - .16 * (1 - fold) * smoothstep((X - .014) / .010) + .05 * wob) * (1 - smoothstep((z - top + .075) / .070))[:, None]; rest = [] if vc is None else list(vc[1:]); c0 = np.tile(hexc(col), (len(np.asarray(s.P["bib"][0])), 1)); S_ = np.ones(len(c0)); S_[:k_ * n * m] = np.tile(shade.ravel(), k_); s.P.paint("bib", np.clip(c0 * S_[:, None], 0, 1), *rest)
        zs = np.arange(top - .050, low + .030, -.052); A = s.on_cloth(np.array([[0, 0, q] for q in zs]), np.full(len(zs), off + .0030), front=True); B = s.on_cloth(np.array([[0, 0, q] for q in zs]), np.full(len(zs), off + .0130), front=True); L = [button(a, (b - a) / np.linalg.norm(b - a), .0055) for a, b in zip(A, B)]; v, Fb = f.join(L); s.P.put("vbuttons", v, Fb, "#6f6552", 0, 0, .4); s.__dict__.setdefault("stuck", {})["vbuttons"] = ("bib", np.concatenate([np.tile(a, (len(q[0]), 1)) for a, q in zip(A, L)]))

    def buttonrows(s, zs, xs, r=.010, col="#1a1714", off=.004):
        P = np.array([[x, 0, z] for z in zs for x in xs]); A = s.on_cloth(P, np.full(len(P), off), front=True); B = s.on_cloth(P, np.full(len(P), off + .01), front=True); L = [button(a, (b - a) / np.linalg.norm(b - a), r) for a, b in zip(A, B)]; s.P.put("buttons", *f.join(L), col, 0, 0, .35)

    def pulls(s, by=.015):
        """What a body does to a fitted bodice: folds run from the armhole towards the bust, and the cloth is pushed together at the waist."""
        V, F, *r = s.P["coat"]; V = np.asarray(V, float).copy(); quads = np.array([t if len(t) == 4 else (*t, t[-1]) for t in F]); N = T.Body(V, quads).N; J = s.J2; ridge = lambda x: (1 - np.abs(np.sin(x))) ** 1.5 - .42; wob = noise(V, .07, 17); h = np.zeros(len(V)); y = J["Spine"][1]; trunk = 1 - smoothstep((np.abs(V[:, 0]) - .165) / .02)
        for sg, k in ((1, 1.0), (-1, .8)):
            q = V - [sg * (abs(J["LeftUpperArm"][0]) - .012), 0, J["UpperChest"][2] - .045]; d = np.hypot(q[:, 0], q[:, 2]); a = np.arctan2(q[:, 2], -sg * q[:, 0]); h += k * ridge(a * 4.2 + 1.2 * wob + sg) * np.exp(-(d / .085) ** 2) * smoothstep((d - .008) / .02) * smoothstep((q[:, 0] * -sg + .01) / .02)
        zw = J["Spine"][2] + .012; w = V[:, 2] - zw; h += .95 * np.exp(-(w / .040) ** 2) * ridge(w / .0135 + 9 * np.abs(V[:, 0]) + 1.7 * wob) * smoothstep((np.abs(V[:, 0]) - .02) / .04); V += N * (by * h * trunk)[:, None]; s.P["coat"] = (V.astype(np.float32), F, *r)

    def finish(s, low=1.30, open_=False, neck=.075):
        s.scalp(.008, "#%02x%02x%02x" % tuple(int(.62 * int(s.spec["hair"][k:k + 2], 16)) for k in (1, 3, 5)))
        s.inside("body", low=low, neck=neck); s.hide("body", ["coat"], .030)
        if "pshirt" in s.P: s.inside("pshirt", low=9 if open_ else 1.02); s.hide("pshirt", ["coat"], .035, .06)

    def brooch(s, z, x=.0, r=.011, col="#8a7440"):
        """A small oval set at the throat."""
        X = np.concatenate([np.asarray(s.P[k][0], float) for k in ("pshirt", "scollar", "coat") if k in s.P]); q = X[(np.abs(X[:, 0] - x) < .012) & (np.abs(X[:, 2] - z) < .012)]; c = np.array([x, q[:, 1].min() - .002, z]); V, F = uvsphere(1.0); s.P.put("brooch", V * [r, .0045, r * 1.25] + c, np.asarray(F), col, 0, 0, .4, 1.0)

    def belt(s, z, col="#2b211a", buckle=True):
        s.band("belt", z, col, h=.015, bow=False); V = np.asarray(s.P["belt"][0], float); q = V[np.abs(V[:, 0]) < .02]; y = q[:, 1].min() - .003
        if buckle: s.P.put("buckle", *f.tube(np.array([[-.019, y, z - .017], [.019, y, z - .017], [.019, y, z + .017], [-.019, y, z + .017], [-.019, y, z - .017]]), .0032, 6), "#8a7440", 0, 0, .45, 1.0)

    def keys(s, z, th=38, col="#6d6048"):
        """The keys of the house on a ring at the belt: three, no two alike."""
        V = np.asarray(s.P["belt"][0], float); a = np.radians(th); c = np.array([0, (V[:, 1].min() + V[:, 1].max()) / 2]); d = np.array([np.sin(a), -np.cos(a)]); k = np.argmax((V[:, :2] - c) @ d - 9 * np.abs((V[:, :2] - c) @ [d[1], -d[0]])); o = np.array([*d, 0]); e = np.array([-d[1], d[0], 0]); P = V[k] * [1, 1, 0] + [0, 0, z - .018] + o * .010; t = np.linspace(0, 2 * np.pi, 25); L = [f.tube(np.array([P + e * .020 * np.sin(q) + [0, 0, .020 * np.cos(q) - .012] for q in t]), .0032, 6)]
        for q, l in zip((-.7, .0, .75), (.070, .090, .076)):
            h = P + e * .020 * np.sin(q) + [0, 0, -.012 - .020 * np.cos(q)] + o * .004 * np.cos(9 * q); w = e * np.sin(q * .35) + [0, 0, -np.cos(q * .35)]; u = np.cross(w, o); L += [f.tube(np.array([h + w * .008 + (w * np.cos(b) + u * np.sin(b)) * .010 for b in t[::2]]), .0032, 6), f.tube(np.array([h + w * .017, h + w * l]), .0040, 7), f.tube(np.array([h + w * (l - .004), h + w * (l - .004) + u * .016]), .0044, 5), f.tube(np.array([h + w * (l - .013), h + w * (l - .013) + u * .013]), .0040, 5)]
        v, F = f.join(L); s.P.put("keys", v, F, col, 0, 0, .45, 1.0)

    def cloche(s, col="#4b3538"):
        """A felt hat pulled down to the brows, its brim turned up a little on one side."""
        z = np.array([.004, .016, .030, .044, .058, .071, .082, .091, .098, .1025]); s.hat_(col, [(.016, -.024), (.010, -.015), (.004, -.006), *((-.090 * (1 - np.sqrt(1 - (q / .107) ** 2)), q) for q in z)], .092, -.030, .0, .015)
        V = np.asarray(s.P["hat"][0], float); H = s.J2["Head"]; q = V[(np.abs(V[:, 2] - H[2] - .112) < .012) & (V[:, 1] > H[1] - .03) & (V[:, 1] < H[1] + .03)]; p = q[np.argmax(q[:, 0])] + [.004, 0, 0]  # a flat bow over one ear
        L = [f.tube(T.resample(spline([p, p + [.005, sy * .016, .012], p + [.004, sy * .036, .004], p + [.004, sy * .020, -.008], p], 20), 20), np.full(20, .0042), 6) for sy in (1, -1)]; v, Fv = f.join(L); s.P.put("knot", v, Fv, "#2a2022", 0, 0, .7)

    def hat_(s, col, prof, lift, back, up, off=.012):
        """prof: brim to crown as (distance from the head, height). back: how much lower the brim is behind; up: how far one side is turned up."""
        H = s.J["Head"]; th = np.linspace(-np.pi, np.pi, 73); hd = s.b.bone(("Head",)) > .5; W = s.b.V[hd]; q = W[np.abs(W[:, 2] - H[2] - .060) < .007]; q = q[np.abs(q[:, 0]) < .082]; m = q[:, :2].mean(0); r = T.hull_radius(q[:, :2] - m, np.zeros(2)); r = np.interp(th, np.append(T.TH, np.pi), np.append(r, r[0])) + off; back = back * smoothstep((np.abs(th) - 1.2) / 1.6); up = up * np.exp(-((th - 1.1) / .5) ** 2)
        ring = lambda a, z, k=0: np.stack([m[0] + (r + a) * np.sin(th), m[1] - (r + a) * np.cos(th), H[2] + lift + z + k], 1); R = np.array([ring(a, z, (back + up * (z < 0)) * (z < .012) + .5 * back * (.012 <= z < .05)) for a, z in prof]); s.crown("hat", R, .0055, col, .0030, .9)
        rib = np.array([ring(a, z, back * .75) for a, z in ((.0010, .004), (.0034, .006), (.0022, .030), (-.0010, .032))]); n = len(th); i = np.arange(4 * n).reshape(4, n); s.P.put("ribbon", s.head(rib.reshape(-1, 3)), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), "#1c1a19", 0, 0, .6)
        if "hair" not in s.P: return
        V, F, *q = s.P["hair"]; h0 = s.head(np.array([H + [0, 0, lift - .010]]))[0]; keep = np.asarray(V)[:, 2] < h0[2]; s.P["hair"] = (V, [t for t in F if keep[list(t)].all()], *q)


def braids(s, col, seed=6):
    """Combed back from a middle parting into two braids that lie on the chest."""
    s.updo(col, 0, bun=.012, at=(-.012, -.030), part=0, seed=seed, ear=.022); V0, F0, *r = s.P["hair"]; rgb0 = s.P.vc["hair"][0]; H = s.J["Head"]; L = []; X = s.V
    for sx in (1, -1):
        path = [H + [sx * .070, .030, -.030], H + [sx * .082, .012, -.080], H + [sx * .088, -.030, -.125]]
        for z in np.linspace(1.42, 1.27, 5): q = X[(np.abs(X[:, 2] - z) < .02) & (np.abs(X[:, 0] - sx * .085) < .02)]; path.append(np.array([sx * .085, q[:, 1].min() - .016, z]))
        c = T.resample(spline(np.array(path), 90), 90); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; a = np.cross(d, [0, 1.0, 0]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(d, a); t = np.linspace(0, 1, 90); w = np.interp(t, [0, .1, .9, 1], [.6, 1, .8, .5])[:, None]
        for k in range(3): p = 2 * np.pi * (t * 8 + k / 3); L.append(f.tube(c + a * (np.sin(p) * .0085)[:, None] * w + b * (np.sin(2 * p) * .0042)[:, None] * w, .0068 * w[:, 0], 7))
        L.append(f.tube(np.array([c[-1] + d[-1] * u + b[-1] * .002 for u in np.linspace(-.004, .040, 6)]), np.array([.005, .008, .009, .008, .005, .001]), 8))
        s.P.put("ribbonL" if sx > 0 else "ribbonR", *f.tube(np.array([c[-3], c[-1], c[-1] + d[-1] * .006]), .0095, 9), "#3c4a52", 0, 0, .8)
    v, F = f.join(L); n = len(V0); s.P["hair"] = (V0, F0, *r); g = np.repeat(np.random.default_rng(seed).uniform(.8, 1.15, len(v) // 7 + 1), 7)[:len(v)]; s.P.put("braids", v, F, col, 0, 0, .55); s.P.paint("braids", np.clip(hexc(col) * [.74, .78, .84] * g[:, None], 0, 1))


def satchel(s, col="#4a3322"):
    """Her school bag: across from the left shoulder to the right hip."""
    X = np.asarray(s.V, float); X = X[(np.abs(X[:, 0]) < .23) & (X[:, 2] > .84)]; u = np.array([.150 + .175, 0, 1.50 - .93]); u /= np.linalg.norm(u); o = np.array([-.012, X[:, 1].mean(), 1.215]); n = np.array([-u[2], 0, u[0]]); q = X[np.abs((X - o) @ n) < .022] - o; P = np.stack([q @ u, q[:, 1]], 1); r = np.asarray(T.hull_radius(P, np.zeros(2))) + .007; th = np.asarray(T.TH); th = th[::2]; r = r[::2]; ring = lambda k, h: o + u * ((r + h) * np.sin(th))[:, None] + np.array([0, -1, 0]) * ((r + h) * np.cos(th))[:, None] + n * k; R = np.array([ring(-.014, -.002), ring(-.014, .002), ring(.014, .002), ring(.014, -.002)]); s.P.put("strap", R.reshape(-1, 3), np.asarray(closed_rings(*R.shape[:2])), col, 0, 0, .6)
    c = np.array([-.215, -.02, .90]); q = X[np.abs(X[:, 2] - .92) < .03]; c[0] = q[:, 0].min() - .030; v, F = f.box((.050, .215, .165)) if False else (None, None); y, z = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 13)); L = []
    for sx in (1, -1): e = (1 - y ** 6) * (1 - z ** 6); G = np.stack([c[0] + sx * (.012 + .014 * e), c[1] + y * .108, c[2] + z * .080], -1); Fg = T.grid_faces(13, 15); L.append((G.reshape(-1, 3), Fg if sx < 0 else Fg[:, ::-1]))
    m = np.concatenate([[(0, k) for k in range(15)], [(k, 14) for k in range(1, 13)], [(12, k) for k in range(13, -1, -1)], [(k, 0) for k in range(11, 0, -1)]]); A, B = (L[k][0].reshape(13, 15, 3)[m[:, 0], m[:, 1]] for k in (0, 1)); E = np.concatenate([A, B]); k = len(m); i = np.arange(k); L.append((E, np.stack([i, (i + 1) % k, (i + 1) % k + k, i + k], 1)))
    y, z = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(0, 1, 8)); G = np.stack([c[0] - .0295 - .003 * np.sin(np.pi * z), c[1] + y * .110, c[2] + .084 - z * (.100 + .012 * (1 - y ** 2))], -1); L.append((G.reshape(-1, 3), T.grid_faces(8, 15))); v, F = f.join(L); s.P.put("satchel", v, F, col, 0, 0, .6)
    L = [f.tube(np.array([[c[0] - .034, c[1] + y0, c[2] + .080], [c[0] - .036, c[1] + y0, c[2] + .02], [c[0] - .034, c[1] + y0, c[2] - .035]]), .0052, 6) for y0 in (-.055, .055)]; v, F = f.join(L); s.P.put("satchelstraps", v, F, "#33231a", 0, 0, .6)


def ada(s): s.skin(); s.eyes(); s.boots(); s.dress_("#56616a", "#363d43", hem=.44, flare=.085, folds=(7, .002, .018), waist=.026, hip=.036); s.apron("#8f8570", drop=.10); s.under_apron(); V, F, _c, *r = s.P["ccollar"]; s.P["ccollar"] = (V, F, "#a39a84", *r); braids(s, s.spec["hair"]); satchel(s); s.finish()


def delphine(s): s.skin(); s.eyes(); s.boots(); s.dress_("#2f2c2b", "#1f1c1a", buttons=(1.42, 1.37, 1.32, 1.27, 1.22, 1.17)); s.pulls(); s.belt(1.105); s.keys(1.105); s.brooch(1.468); s.updo("#8f8a82", .70, bun=.036); s.finish()
def constance(s): s.skin(); s.eyes(); s.boots(); s.suit("#35463f", "#2a332f", "#292f2c", hem=.86, buttons=None, blouse="#a79c86", keepcollar=True, collar=False, waist=.006); s.pulls(); s.vee(1.215, 1.497, .056, "#a79c86"); s.revers(1.215, .058, "#27352f", notch=(1.375, .022)); s.buttonrows((1.195, 1.135), (.012,), .0115); s.brooch(1.455); s.updo("#4c3a2c", .30, bun=.030, at=(.010, .035)); s.finish()
def winifred(s): s.skin(); s.eyes(); s.boots(); s.suit("#5c4435", "#3d2f25", "#63584a", hem=.90, below=.24, buttons=None, waist=.020, collar=False, keepcollar=True, blouse="#a3957c"); s.vee(1.155, 1.497, .050, "#a3957c"); s.revers(1.155, .040, "#7a5f49", back=.040, off=.0085); s.buttonrows((1.13, 1.06, .99), (.012,), .0105, "#2a1d14"); s.bob("#472a1d"); s.finish()
def adelaide(s): s.skin(); s.eyes(); s.boots(); s.suit("#4c4236", "#372f27", "#665a47", hem=.80, below=.30, buttons=None, waist=.014, blouse="#86796a", keepcollar=True, collar=False); s.pulls(); s.vee(1.262, 1.497, .056, "#86796a"); s.revers(1.262, .078, "#41372e", notch=(1.385, .026)); s.buttonrows((1.225, 1.150, 1.030), (-.052, .062), .0125); s.belt(1.105); s.pocket("pocketL", "Left", 1.02, .075, .150, .120, "#4b4135"); s.pocket("pocketR", "Right", 1.02, .078, .150, .120, "#4d4337", -.004); s.updo("#6b4a30", .06, bun=.027, at=(.008, -.010)); s.finish()
def ruth(s): s.skin(); s.eyes(); s.boots(); s.suit("#3f474c", "#2c3236", "#2c2e30", hem=.46, below=.30, last=-.60, jflare=.12, buttons=(1.25, 1.14, 1.03), waist=.018); s.muffler(); V, F, _c, *r = s.P["ccollar"]; s.P["ccollar"] = (V, F, "#23211f", *r); s.bob("#2b2320"); s.cloche(); s.finish()


def townswoman(s):
    s.skin(); s.eyes(); s.boots(); s.dress_("#5b4b3a", "#352c22", collar=False, buttons=(1.42, 1.36, 1.30, 1.24, 1.18)); s.pulls(); s.apron(); s.updo(s.spec["hair"], .25, bun=0); s.headscarf(); s.kerchief_hair(); s.inside("body", low=1.30); s.hide("body", ["coat"], .030); s.hide("hair", ["scarf"], .010, .08); s.under_apron()


W_CUT = dict(ST=(.163, .012, 1.482), OPEN=0, DEEP=True, SH=dict(Pl.Plain.SH, st=(.157, .012, 1.478), neck=(.060, .012, 1.526), throat=1.490, ease_above=.016))
NARROW = {"Shoulder": (.90, .88, .92), "UpperChest": (.90, 1, .95), "Hand": (1.0, 1.0, 1.0)}  # her own shoulders, not a man's
SPEC = dict(
    npc_townsfolk_female=dict(id="npc_townsfolk_female", height=1.63, skin="#b08d78", hair="#4a3826", mix=(.10, .10, .02), prop={"Head": (1.02, 1.0, 1.02), "Spine": (1.04, 1, 1.05), "Hips": (1.07, 1, 1.06), **NARROW}, len={"UpperLeg": .95, "LowerLeg": .95, "Spine": .97, "Chest": .97, "Neck": .86}, cut=W_CUT,
        face=[((.046, -.080, -.012), .028, .003, (1, 1, 1)), ((.0, -.100, -.066), .026, .002, (1.3, 1, .8)), ((.034, -.104, .066), .015, .002, (1.4, 1, .6))], dress=townswoman))
_f = SPEC["npc_townsfolk_female"]
for i, fn, h, sk, hr, mix, face, more in (
        ("npc_delphine_rook", delphine, 1.64, "#a98a78", "#8f8a82", (.05, .15, .05), [((.044, -.080, -.012), .026, -.004, (1, 1, 1)), ((.0, -.100, -.066), .026, .003, (1.2, 1, .8)), ((.036, -.100, -.034), .016, -.002, (1, 1, 1.4))], {"Hips": (1.17, 1, 1.15), "Spine": (1.10, 1, 1.12), "UpperChest": (.97, 1, 1.05), "bust": .034}),
        ("npc_constance_wainwright", constance, 1.69, "#b0937f", "#5a463a", (.0, .0, .0), [((.044, -.082, -.010), .026, -.005, (1, 1, 1.2)), ((.050, -.080, .018), .016, .003, (1, 1, .8)), ((.0, -.130, .012), .012, .002, (.8, 1, 1.6))], {"Spine": (.86, 1, .88), "Hips": (.98, 1, .98), "Shoulder": (.86, .88, .90), "bust": .010}),
        ("npc_winifred_oakes", winifred, 1.60, "#b8947e", "#54301f", (.0, .0, .0), [((.046, -.080, -.012), .028, .005, (1, 1, 1)), ((.0, -.100, -.066), .024, -.002, (1.3, 1, .8))], {"Hips": (1.13, 1, 1.10), "Spine": (.85, 1, .91), "Head": (1.03, 1.0, 1.0), "bust": .030}),
        ("npc_adelaide_voss", adelaide, 1.68, "#a88873", "#6b4a30", (.15, .15, .05), [((.044, -.082, -.012), .026, -.004, (1, 1, 1.1)), ((.0, -.100, -.066), .026, .004, (1.4, 1, .8)), ((.034, -.104, .066), .015, .003, (1.4, 1, .6))], {"Hips": (1.08, 1, 1.06), "Spine": (.86, 1, .92), "Shoulder": (.98, .92, .96), "bust": .022}),
        ("npc_ruth_ingersoll", ruth, 1.70, "#b3917c", "#2b2320", (.05, .05, .0), [((.046, -.080, -.012), .026, -.002, (1, 1, 1)), ((.0, -.104, -.060), .020, .002, (1.0, 1, .8))], {"Spine": (.84, 1, .90), "Hips": (1.06, 1, 1.05), "bust": .022})):
    SPEC[i] = dict(_f, id=i, dress=fn, height=h, skin=sk, hair=hr, mix=mix, face=face, bust=more.pop("bust", .02), prop={"Head": (1.02, 1.0, 1.02), **NARROW, **more})
SPEC["npc_ada_thessaly"] = dict(_f, id="npc_ada_thessaly", bust=0, dress=ada, height=1.40, skin="#b8967f", hair="#6b5136", mix=(.0, .0, .55), prop={"Head": (1.13, 1.12, 1.15), "Neck": (.78, 1, .82), "Spine": (.90, 1, .92), "Hips": (.86, 1, .90), "Chest": (.88, 1, .92), "UpperChest": (.84, 1, .90), "Shoulder": (.84, .84, .84), "UpperArm": (.70, 1.0, .70), "LowerArm": (.74, 1.0, .74), "Hand": (.78, .78, .78), "UpperLeg": (.80, 1, .82), "LowerLeg": (.88, 1, .88)},
    face=[((.044, -.082, -.020), .030, .006, (1, 1, 1)), ((.0, -.100, -.066), .026, -.003, (1.2, 1, .8)), ((0, -.130, .024), .014, -.004, (1.0, 1, 1.0))])
