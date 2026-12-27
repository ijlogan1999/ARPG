"""The two other bodies a player can have so far, each in the outfit of its concept sheet: the wedge (gunfighter) and the block (zealot).

python person.py gunfighter"""
import numpy as np
import foes as Fo
from foes import *
from farm import shade, out_, ring, lathe, frame
from classes import blades, flat, two

K = Pe.K


class Body(Foe):
    """A player's body. What is sewn to a coat or a waistcoat moves as it does."""
    ON = dict(collar="coat", lapelLeft="coat", lapelRight="coat", buttons="coat", vbuttons="waistcoat", lace="waistcoat", rounds="belt", buckle="belt")

    def cloth_weights(s, k, V, F, W, B, names):
        done = s.__dict__.setdefault("done", {}); q = s.ON.get(k)
        if q not in done: return super().cloth_weights(k, V, F, W, B, names)
        X, w = done[q]; d, i = T.cKDTree(X).query(np.asarray(V, float), k=6); a = 1 / (d + .004) ** 2; return (w[i] * (a / a.sum(1, keepdims=True))[..., None]).sum(1)


class Wedge(Body):
    """Tall, flat shoulders, no hips. The blast took the brim, the ear and the cheek on one side; the iron went into his flank."""
    LONG = ("coat",); BELL = (.80, .03)

    def shape(s, m, J): super().shape(m, J); return K.Gun.shape(m, J)

    def mark(s, V, rgb, glow, rough): V, rgb, glow, rough = super().mark(V, rgb, glow, rough); return K.Gun.mark(s, V, rgb, glow, rough)

    def flank(s, at=(.118, 1.235)):
        """The waistcoat is cut open over the wound and laced across it."""
        V = np.asarray(s.P["waistcoat"][0], float); front = V[:, 1] < s.J2["Spine"][1] + .02; dx, dz = V[:, 0] - at[0] - .35 * (V[:, 2] - at[1]), V[:, 2] - at[1]; gash = np.exp(-(dx / .0085) ** 2) * np.clip(1 - (dz / .062) ** 2, 0, 1) ** .5 * front; stain = np.exp(-((dx / .045) ** 2 + (dz / .090) ** 2)) * front
        base = np.tile(hexc(s.P["waistcoat"][2]), (len(V), 1)) * (1 + .10 * noise(V, .05, 3))[:, None]; s.P.paint("waistcoat", np.clip(mix(mix(base, "#17100e", .8 * np.clip(stain * 1.2, 0, 1)), "#3a1a1c", gash), 0, 1), .34 * gash * np.clip(.7 + .6 * noise(V, .012, 4), 0, 1)); L = []; q = V[front]
        on = lambda x, z, h: np.array([x, q[np.hypot(q[:, 0] - x, q[:, 2] - z) < .012][:, 1].min() - h, z])
        for i, z in enumerate(np.linspace(at[1] - .048, at[1] + .048, 6)): x = at[0] + .35 * (z - at[1]); L.append(f.tube(np.array([on(x - .017, z - .004, .001), on(x - .006, z - .001, .004), on(x + .006, z + .002, .004), on(x + .017, z + .005, .001)]), .0016, 5))
        s.P.put("lace", *f.join(L), "#2b2019", 0, 0, .8)

    def front(s, k, back=.03, low=0):
        """The long coat never opens behind: what it covers there goes."""
        V, F, *r = s.P[k]; V = np.asarray(V, float); gone = (V[:, 1] > s.J2["Spine"][1] + back) & (V[:, 2] > low); vc = s.P.vc.get(k); s.P[k] = (V, [t for t in F if not gone[list(t)].all()], *r)

    def gunbelt(s, z=1.03):
        """Nine rounds and no holster: it would rub on the wound."""
        s.V = np.concatenate([np.asarray(s.P[k][0], float) for k in ("ptrousers", "waistcoat")]); s.band("belt", z, "#33231a", h=.022, bow=False); B = np.asarray(s.P["belt"][0], float); c = np.array([B[:, 0].mean(), (B[:, 1].min() + B[:, 1].max()) / 2]); at = lambda a, h=.0, zz=z: (lambda d: np.array([*(c + d * (((B[:, :2] - c) @ d).max() + h)), zz]))(np.array([np.sin(a), -np.cos(a)])); L = []
        for i in range(9): o = at(np.radians(24 + i * 9.5), .004); L.append(f.tube(np.array([o - [0, 0, .026], o + [0, 0, .010], o + [0, 0, .012], o + [0, 0, .022]]), np.array([.0058, .0058, .0048, .0024]), 9))
        s.P.put("rounds", *f.join(L), "#8a7440", 0, 0, .38, .95); o = at(0, .003); s.P.put("buckle", *f.tube(np.array([o + [x, 0, y] for x, y in ((-.021, -.022), (.021, -.022), (.021, .022), (-.021, .022), (-.021, -.022))]), .0036, 7), "#6f5c34", 0, 0, .45, .95)


def gunfighter(s):
    s.rigid = {}; s.base("#2f3032", "#a59a82"); s.vest("#33353a", waist=.012, buttons=(1.27, 1.21, 1.15, 1.09), hem=.985); btn = s.P.pop("buttons"); V, F, *r = s.P.pop("coat"); s.P["waistcoat"] = (V, F, *r); s.P["vbuttons"] = btn; s.flank(); s.gunbelt()
    keep = {k: s.P[k] for k in ("pshirt",)}
    s.jacket("#54402b", "#2b2620", hem=K.Gun.COAT["hem"], closed=False, d=.0095, cloth=dict(bend=.45, gsm=.6, bdamp=1.0, frames=60), **{k: v for k, v in dict(K.Gun.COAT, sleeve=(1.0, 1.0), overlap=(-.050, -.045), st=(.190, .012, 1.492), ease_above=.028, ease_waist=.036, ease_hip=.048, ease_free=.036, sleeve_ease=.021, folds=(6.5, .004, .022)).items() if k not in ("d", "hem")})
    s.P["pshirt"] = keep["pshirt"]; [s.P.pop(k, None) for k in ("lapelLeft", "lapelRight")]; K.DS.ring_collar(s.P, s.D, s.V, s.g, .066, .046, "#4d3a28"); s.rumple("collar", .0016); shade(s, "collar", ("#8a7450", lambda V: .30 * np.clip(.7 + noise(V, .035, 6), 0, 1)), ("#2c2118", lambda V: .45 * smoothstep(noise(V, .05, 14) / .7))); s.front("waistcoat"); s.front("belt", .05); s.front("ptrousers", .02, 1.03)
    shade(s, "coat", ("#8a7450", lambda V: .34 * smoothstep((V[:, 2] - 1.36) / .10) * np.clip(.8 + noise(V, .05, 6), 0, 1)), ("#2c2118", lambda V: .5 * smoothstep((.62 + .14 * noise(V, .15, 9) - V[:, 2]) / .30)), ("#6b5638", lambda V: .15 * smoothstep(noise(V, .11, 14) / .7)))
    V, F, *r = s.P["coat"]; X = np.asarray(V, float).copy(); c = s.J2["Hips"][:2]; d = X[:, :2] - c; q = np.linalg.norm(d, axis=1); a = np.arctan2(d[:, 0], -d[:, 1]); t = smoothstep((1.02 - X[:, 2]) / .55) * (np.abs(d[:, 0]) < .34) * (q > .08); edge = .15 + .85 * smoothstep((np.abs(a) - .55) / .45); X[:, :2] += d / np.maximum(q, .05)[:, None] * (t * edge * (.017 * np.sin(a * 8 + 1.3 * np.sin(X[:, 2] * 4) + .6) + .008 * np.sin(a * 15 + 2)) - .020 * t * smoothstep((.75 - np.abs(a)) / .3))[:, None]; s.P["coat"] = (X.astype(np.float32), F, *r)  # the tails hang in folds and their front edges fall inwards by their weight
    s.short("#2e2620", seed=5, n=620); K.Gun.hat(s); s.rigid.update(hat="Head", hatband="Head"); V, F, *q = s.P["hair"]; top = np.asarray(s.P["hat"][0], float); keepz = s.J2["Head"][2] + .085; X = np.asarray(V); s.P["hair"] = (V, [t for t in F if X[list(t), 2].min() < keepz], *q)
    V, F, *r = s.P["waistcoat"]; X = np.asarray(V, float); off = (X[:, 2] > 1.27) & (np.abs(X[:, 0]) > .125); s.P["waistcoat"] = (V, [t for t in F if not off[list(t)].any()], *r)  # nobody sees its armholes
    s.tuck("waistcoat", "coat", .034, .020); s.beneath("waistcoat", "coat", .006, .045); s.tuck("pshirt", "waistcoat", .026, .014); s.tuck("ptrousers", "coat", gap=.045, by=.024); s.inside("body", low=1.0); s.inside("pshirt", low=9); s.hide("pshirt", ["waistcoat"], .055, .02); s.P.pop("lace", None); s.hide("body", ["waistcoat", "coat"], .035); s.hide("ptrousers", ["waistcoat"], .05)


class Block(Body):
    """As wide as a door. He gave the collar back; the sea gave him another way to breathe."""
    def shape(s, m, J): super().shape(m, J); K.Zealot.shape(m, J); q = m.V - J["Head"]; w = np.exp(-(q[:, 0] / .017) ** 2 - ((q[:, 2] - .026) / .017) ** 2) * smoothstep((-.108 - q[:, 1]) / .014); m.V[:, 0] += .0062 * w - .0035 * np.exp(-((q[:, 2] - .050) / .010) ** 2) * np.exp(-(q[:, 0] / .012) ** 2) * smoothstep((-.100 - q[:, 1]) / .010); return m.V  # the nose was broken once and set by himself

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough)
        crop = K.H.scalp; K.H.scalp = lambda *a, **k: crop(*a, **k) * (.30 + .10 * noise(a[0].V, .02, 3))  # shaved a few days ago: a shadow without an edge
        q = V - s.J["Head"]; hd = (s.b.bone(("Head", "Jaw")) > .4) * (q[:, 1] < -.03)
        for P, w_, d_ in (([(.021, .083), (.029, .070), (.033, .058)], .0022, .0011), ([(-.052, .022), (-.044, .004), (-.041, -.014)], .0020, .0009), ([(.012, -.006), (.015, -.018), (.014, -.027)], .0016, .0007)):  # brow, cheek, lip: old cuts, closed without a doctor
            L_ = spline([np.array([x, 0, z]) for x, z in P], 80)[:, [0, 2]]; g_ = T.cKDTree(L_).query(q[:, [0, 2]])[0]; c_ = np.exp(-(g_ / w_) ** 2) * hd; V = V - s.b.N * (d_ * c_)[:, None]; rgb = mix(rgb, "#c9a596", .75 * c_); rgb = mix(rgb, "#7a4a40", .35 * np.exp(-((g_ - 2 * w_) / w_) ** 2) * hd)
        sore = (np.exp(-(((q - [.002, -.128, .022]) / [.018, .03, .015]) ** 2).sum(1)) + .7 * np.exp(-(((q - [.036, -.095, .030]) / [.018, .03, .012]) ** 2).sum(1))) * hd; rgb = mix(rgb, "#8a4238", .38 * np.clip(sore, 0, 1))
        try: return K.Zealot.mark(s, V, rgb, glow, rough)
        finally: K.H.scalp = crop

    def skin(s): super().skin(fore=("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))

    def bare(s):
        """Skin only where it shows: head, neck and the arms from under the sleeve down."""
        V, F, *r = s.P["body"]; V = np.asarray(V, float); J = s.J2; arm = np.full(len(V), -1.0)
        for S, sg in (("Left", 1), ("Right", -1)): A, E = J[S + "UpperArm"], J[S + "LowerArm"]; L = np.linalg.norm(E - A); t = (V - A) @ (E - A) / L ** 2; arm = np.where((V[:, 0] * sg > .17), t, arm)
        keep = (V[:, 2] > J["Neck"][2] - .075) & (np.abs(V[:, 0]) < .13) | (arm > .22); s.P["body"] = (V.astype(np.float32), [t for t in F if keep[list(t)].all()], *r)

    front = Wedge.front

    def cloth_weights(s, k, V, F, W, B, names):
        """Below the short sleeves nothing of the coat follows the arms."""
        out = super().cloth_weights(k, V, F, W, B, names)
        if k == "coat":
            arm = [i for i, n in enumerate(names) if "UpperArm" in n or "LowerArm" in n]; t = np.maximum(smoothstep((np.asarray(V, float)[:, 2] - 1.15) / .09), smoothstep((np.abs(np.asarray(V, float)[:, 0]) - abs(s.J2["LeftUpperArm"][0]) - .035) / .03)); z = np.asarray(V, float)[:, 2]; lost = out[:, arm].sum(1) * (1 - t); out[:, arm] *= t[:, None]
            up = smoothstep((z - 1.06) / .12); out[:, names.index("Chest")] += lost * up; out[:, names.index("Spine")] += lost * (1 - up); s.done[k] = (np.asarray(V, float), out)
        return out

    def linen(s):
        """The altar linen, the lace hem and the chain of the sanctuary lamp, as on the concept sheet."""
        keep = f.posed; f.posed = lambda *a, **k: (s.body, s.J2)
        try: K.Zealot.gear(s)
        finally: f.posed = keep
        V, F, *r = s.P["fistchain"]; X = np.asarray(V, float); low = s.J2["LeftHand"][2] - .20; s.P["fistchain"] = (V, [t for t in F if X[list(t), 2].min() > low], *r)  # a short end, clear of the leg
        [s.P.pop(k, None) for k in ("cuffLeft", "cuffRight", "buttons")]; s.rigid.update(fistchain="LeftHand"); s.P.pop("lacehem", None)
        for S in ("Left", "Right"):  # strips of linen wound up the arm and down again, each turn over the edge of the last
            V, F, *r = s.P["wrap" + S]; V = np.asarray(V, float); a, h = s.J2[S + "LowerArm"], s.J2[S + "Hand"]; l = np.linalg.norm(h - a); u = (h - a) / l; e = np.cross(u, [0, 1.0, 0]); e /= np.linalg.norm(e); g = np.cross(u, e); tw = (V - a) @ u / l; t0, t1 = np.quantile(tw, .01), np.quantile(tw, .99)
            B = np.asarray(s.P["body"][0], float) - a; bt = B @ u / l; q2 = np.stack([B @ e, B @ g], 1); rad = np.linalg.norm(q2, axis=1); m = (rad < .11) & (bt > t0 - .1) & (bt < t1 + .1); bt, rad, an = bt[m], rad[m], np.arctan2(q2[m, 1], q2[m, 0]); tr = T.cKDTree(np.stack([bt * l, np.cos(an) * .05, np.sin(an) * .05], 1))
            T_ = np.linspace(t0, t1, 230); A = np.linspace(-np.pi, np.pi, 97)[:-1]; tt, aa = np.meshgrid(T_, A, indexing="ij"); d, i = tr.query(np.stack([tt.ravel() * l, np.cos(aa.ravel()) * .05, np.sin(aa.ravel()) * .05], 1), k=6); w = 1 / (d + .003) ** 2; R = ((rad[i] * w).sum(1) / w.sum(1)).reshape(tt.shape)
            for _ in range(10): R = (R + np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 3; R[1:-1] = (R[:-2] + R[1:-1] + R[2:]) / 3
            sg = 1 if S == "Left" else -1; wob = lambda k: .16 * noise(np.stack([tt.ravel() * .3, np.cos(aa.ravel()) * .05, np.sin(aa.ravel()) * .05 + k], 1), .05, 31 + k).reshape(tt.shape); saw = lambda p: (lambda x: np.minimum(x, 1) * smoothstep((1 - x) / .06))(p - np.floor(p))
            p1 = sg * aa / (2 * np.pi) + (tt - t0) * 5.0 + 1.1 * wob(1) + .22 * np.sin(aa + 1); p2 = -sg * aa / (2 * np.pi) + (tt - t0) * 3.0 + 1.1 * wob(2) + .25 * np.sin(aa + 2.4); on = (p2 - np.floor(p2)) < .46; lay = .0030 + .0030 * saw(p1) + np.where(on, .0024 + .0010 * saw((p2 - np.floor(p2)) / .46), 0); lay += .0006 * np.sin(p1 * 2 * np.pi * 4)  # creases along the strip
            end = smoothstep((tt - t0) / .02) * smoothstep((t1 - tt) / .02); R = R + lay * end - .004 * (1 - end); P = a + u * (tt * l)[..., None] + e * (np.cos(aa) * R)[..., None] + g * (np.sin(aa) * R)[..., None]; n, k_ = tt.shape
            Fq = [(x * k_ + y, x * k_ + (y + 1) % k_, (x + 1) * k_ + (y + 1) % k_, (x + 1) * k_ + y) for x in range(n - 1) for y in range(k_)]; X = P.reshape(-1, 3); q = X[np.array(Fq)[:, :3]]; o = q.mean(1) - a; o -= (o @ u)[:, None] * u; Fq = Fq if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * o).sum() > 0 else [t[::-1] for t in Fq]
            col = r[0]; s.P["wrap" + S] = (X.astype(np.float32), Fq, *r); s.P.vc.pop("wrap" + S, None); n3 = noise(X, .05, 12); s.P.paint("wrap" + S, np.clip(hexc("#a2967c") * (.80 + .22 * saw(p1).ravel() * np.where(on.ravel(), .6, 1) + .10 * n3)[:, None] * (1 - .55 * smoothstep((((tt - t0) / (t1 - t0)).ravel() + .25 * n3 - .78) / .15))[:, None] + hexc("#4a2a20") * (.22 * smoothstep((((tt - t0) / (t1 - t0)).ravel() + .25 * n3 - .78) / .15))[:, None], 0, 1))


def neckband(s):
    """A knitted undershirt: a raised band round the neck, a short opening with two buttons. Without them it reads as a bare, blank chest."""
    V, F, *r = s.P["pshirt"]; V = np.asarray(V, float).copy(); e, n = np.unique(np.sort(np.concatenate([np.stack([np.asarray(t), np.roll(t, -1)], 1) for t in F]), 1), axis=0, return_counts=True); rim = np.unique(e[n == 1]); J = s.J2
    rim = rim[(V[rim, 2] > J["UpperChest"][2]) & (np.hypot(V[rim, 0], V[rim, 1] - J["Neck"][1]) < .13)]; assert len(rim) > 20, len(rim)
    d = T.cKDTree(V[rim]).query(V)[0]; N = np.asarray(T.Body(V, np.array([t if len(t) == 4 else (*t, t[-1]) for t in F])).N, float); out = V - [0, J["Neck"][1], 0]; N = N * np.where((N[:, :2] * out[:, :2]).sum(1) < 0, -1, 1)[:, None]
    front = V[:, 1] < J["Neck"][1]; top = V[rim][np.abs(V[rim, 0]) < .02]; top = top[top[:, 1] < J["Neck"][1]][:, 2].mean(); fly = front * smoothstep((.0155 - np.abs(V[:, 0] - .004)) / .003) * (V[:, 2] < top) * smoothstep((V[:, 2] - top + .125) / .006)
    band = smoothstep((.021 - d) / .004); V = V + N * (.0030 * np.maximum(band, .75 * fly))[:, None]; s.P["pshirt"] = (V.astype(np.float32), F, *r)
    rgb = np.asarray(s.P.vc["pshirt"][0], float) * (1 + .10 * np.sin(V[:, 0] * 900) * (1 - band))[:, None]; seam = np.maximum(np.exp(-((d - .0225) / .0022) ** 2), front * (V[:, 2] < top) * (V[:, 2] > top - .125) * np.exp(-((np.abs(V[:, 0] - .004) - .0165) / .0018) ** 2)); rgb = rgb * (1 + .16 * band)[:, None]; s.P.paint("pshirt", np.clip(rgb * (1 - .80 * seam)[:, None], 0, 1))
    L = []; f_ = V[front]; Nf = N[front]
    for z in (top - .034, top - .072): j = np.argmin(np.hypot(f_[:, 0] - .004, f_[:, 2] - z)); L.append(button(f_[j] + Nf[j] * .001, Nf[j] / np.linalg.norm(Nf[j]), .0065))
    s.P.put("vbuttons", *f.join(L), "#2a2622", 0, 0, .5)


def zealot(s):
    s.rigid = {}; s.base("#3a3732", "#5b5a54", collar=False); 
    s.jacket("#2f3841", "#1f2327", hem=.88, closed=True, last=-.03, collar=False, throat=1.27, sleeve=(.44, .44), cloth=dict(bend=.5, gsm=.6, bdamp=1.0, frames=55), d=.012, pad=.0015, ease_above=.018, ease_waist=.028, ease_hip=.034, sleeve_ease=.014, cuff_ease=.024, flare=two(flat(.02), flat(.02))); K.DS.ring_collar(s.P, s.D, s.V, s.g, .024, .036, "#2a323a"); s.rumple("collar", .0016); shade(s, "collar", ("#59646c", lambda V: .25 * smoothstep(noise(V, .05, 14) / .7))); s.linen(); shade(s, "pshirt", ("#5f5744", lambda V: .60 * np.exp(-((V[:, 2] - V[np.abs(V[:, 0]) < .05][:, 2].max() + .022) / .006) ** 2)), ("#6b6350", lambda V: .40 * smoothstep(noise(V, .06, 9) / .6))); s.coatbuttons((1.22, 1.13, 1.04), r=.013, loose=-1); V, F, *r = s.P["pshirt"]; J = s.J2; X = np.asarray(V, float); arm = np.maximum(*[(X - J[S + "UpperArm"]) @ ((J[S + "LowerArm"] - J[S + "UpperArm"]) / np.linalg.norm(J[S + "LowerArm"] - J[S + "UpperArm"])) * (X[:, 0] * sg > .15) for S, sg in (("Left", 1), ("Right", -1))]); s.P["pshirt"] = (V, [t for t in F if not (arm[list(t)] > .06).any()], *r)
    shade(s, "coat", ("#59646c", lambda V: .12 * smoothstep(noise(V, .11, 14) / .7)), ("#8f8d80", lambda V: .14 * np.exp(-((V[:, 2] - .99 - .03 * noise(V, .16, 5)) / .016) ** 2)), ("#1d2226", lambda V: .5 * smoothstep((1.02 + .04 * noise(V, .1, 5) - V[:, 2]) / .08))); shade(s, "ptrousers", ("#24221f", lambda V: .5 * smoothstep((.62 + .10 * noise(V, .1, 7) - V[:, 2]) / .10)), ("#8f8d80", lambda V: .12 * np.exp(-((V[:, 2] - .64 - .06 * noise(V, .2, 7)) / .016) ** 2)))
    s.part_legs(); s.front("ptrousers", 0, .96); s.tuck("ptrousers", "coat"); s.tuck("pshirt", "coat"); s.front("pshirt", -.02, 0); neckband(s); s.bare(); s.hide("ptrousers", ["coat"], .05)


_b = Pe.SPEC["npc_townsfolk_male"]; SPEC = dict(
    gunfighter=(Wedge, dict(_b, dress=gunfighter, height=2.00, skin="#9c7f6b", stubble=.9, hair="#2e2620", hands={"Right": (62, 70, 76, 80, 30), "Left": (24, 28, 34, 40, 10)}, prop={**_b["prop"], "Hips": (.92, 1, .93), "Spine": (.92, 1, .90), "Chest": (1.02, 1, .98), "UpperChest": (1.12, 1, 1.02), "UpperArm": (.90, 1.10, .90), "LowerArm": (.90, 1.12, .90), "UpperLeg": (.86, 1.06, .88), "LowerLeg": (.88, 1, .88)}, face=[((.050, -.075, -.018), .030, -.004, (1, 1, 1)), ((.034, -.104, .068), .016, .005, (1.4, 1, .6))])),
    zealot=(Block, dict(_b, cut=dict(_b["cut"], TR=(.90, .066)), dress=zealot, height=1.72, skin="#a08370", stubble=1.0, fixed=[S + a + b for S in ("Left", "Right") for a in ("Thumb", "Index", "Middle", "Ring", "Little") for b in ("Proximal", "Intermediate", "Distal")], hands={"Right": (105, 107, 109, 110, 52), "Left": (105, 107, 109, 110, 52)}, prop={**_b["prop"], "Hips": (1.14, 1, 1.18), "Spine": (1.24, 1, 1.32), "Chest": (1.35, 1, 1.42), "UpperChest": (1.36, 1, 1.40), "Neck": (1.52, 1, 1.52), "Head": (1.06, 1.0, 1.05), "Shoulder": (1.1, 1.08, 1.1), "UpperArm": (1.36, 1.04, 1.36), "LowerArm": (1.46, 1.04, 1.46), "Hand": (1.24, 1.08, 1.24), "UpperLeg": (1.20, 1.04, 1.20), "LowerLeg": (1.10, 1, 1.10)}, face=[((.050, -.075, -.018), .030, .004, (1, 1, 1))])))
for i, (c, sp) in SPEC.items(): sp["id"] = i
