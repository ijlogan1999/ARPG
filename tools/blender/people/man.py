"""Men of the town who have a name. Shirt, waistcoat, jacket and hat over the same patterns as the townsman.

python person.py npc_amos_tilley   (recipes at the end)"""
import numpy as np
import person as Pe
from person import *
from woman import Woman, brows


class Fellow(Person):
    band, belt, crown, head, topz, hat_, keys, brooch, under_apron, apron = (Woman.__dict__[k] for k in ("band", "belt", "crown", "head", "topz", "hat_", "keys", "brooch", "under_apron", "apron"))
    cowl, dome, root, wisps, bob, underlay, locks = (Woman.__dict__[k] for k in ("cowl", "dome", "root", "wisps", "bob", "underlay", "locks"))

    def slick(s, col, grey=0, seed=5):
        """Combed back with water, as a man of 1928 wears it: ears free, short at the nape."""
        Woman.updo(s, col, grey, bun=0, off=.0060, part=.030, seed=seed, low=-.036, ang=(152, 146, 130, 114, 104, 92, 73, 52, 30)); s.P.pop("wisps", None); s.scalp(col="#%02x%02x%02x" % tuple(int(.5 * int(col[k:k + 2], 16)) for k in (1, 3, 5)))

    def mark(s, V, rgb, glow, rough): V, rgb, glow, rough = super().mark(V, rgb, glow, rough); return V, np.clip(brows(s, rgb, .75, 1.35), 0, 1), glow, rough

    def base(s, trousers, shirt, collar=True):
        s.skin(); s.eyes(); s.boots(); s.shirt(); s.trousers(); s.on_shin(); V, F, _c, *r = s.P["ptrousers"]; s.P["ptrousers"] = (V, F, trousers, *r)
        for k in ("pshirt", "scollar"): V, F, _c, *r = s.P[k]; s.P[k] = (V, F, shirt, *r); s.P.vc.pop(k, None)
        collar or s.P.pop("scollar")

    def coat_over(s, col, inside, last=-.215, **kw): s.jacket(col, inside, last=last, **{**dict(cloth=dict(bend=.5, gsm=.6, bdamp=1.0, frames=50), d=.012, pad=.0015, ease_above=.020, ease_waist=.026, sleeve_ease=.009, sleeve=(1.03, 1.03)), **kw})

    def vest(s, col, buttons=(1.28, 1.23, 1.18, 1.13), hem=.985, waist=.018):
        """A waistcoat: no sleeves, cut low at the neck, buttoned to the waist."""
        s.jacket(col, "#2a2521", hem=hem, last=-.02, collar=False, throat=1.33, sleeves=False, cloth=dict(bend=.5, gsm=.6, bdamp=1.0, frames=50), d=.010, pad=.001, ease_above=.014, ease_waist=waist, ease_hip=.020, flare=two(flat(.02), flat(.02))); s.coatbuttons(buttons, r=.0075, loose=-1)

    def tie(s, col, low=1.18):
        """Hangs on the shirt from the collar down into the waistcoat or the jacket."""
        X = np.asarray(s.P["pshirt"][0], float); X = X[np.abs(X[:, 0]) < .03]; top = s.J2["Neck"][2] - .012; Z = np.linspace(top, low, 24); y = np.array([X[np.abs(X[:, 2] - z) < .02][:, 1].min() for z in Z]); y = np.convolve(np.pad(y, 3, "edge"), np.ones(7) / 7, "valid") - .006; w = np.interp(Z, [low, top - .035, top - .022, top], [.030, .013, .012, .007]); lift = .005 * smoothstep((Z - top + .034) / .008); u = np.linspace(-1, 1, 7); P = np.array([[[a * b, c - d - .003 * (1 - b * b), z] for b in u] for a, c, d, z in zip(w, y, lift, Z)]); F = T.grid_faces(*P.shape[:2]); q = P.reshape(-1, 3)[F[:, :3]]; F = F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() < 0 else F[:, ::-1]; m = np.array([0, y[2] - .009, top - .020]); k, Fk = uvsphere(1.0); K_ = k * np.stack([.0125 + .004 * k[:, 2], np.full(len(k), .0075), np.full(len(k), .0135)], 1) + m; n0 = len(P.reshape(-1, 3)); s.P.put("tie", np.concatenate([P.reshape(-1, 3), K_]), [tuple(int(a) for a in t) for t in F] + [tuple(int(a) + n0 for a in t) for t in Fk], col, .0022, 1, .7)  # with a knot

    def moustache(s, col, n=30, droop=.010, seed=2):
        b, J = s.b, s.J; H = J["Head"]; r = np.random.default_rng(seed); V = b.V[(b.bone(("Head", "Jaw")) > .4) & (b.V[:, 1] < H[1] - .08)] - H; L = []
        def on(x, z, h): d = np.hypot(V[:, 0] - x, V[:, 2] - z); k = d < .006; k = k if k.any() else d == d.min(); return H + [x, V[k][:, 1].min() - h, z]
        for sx in (1, -1):
            for i in range(n): t = r.uniform(0, 1); x0 = .001 + .016 * t; z0 = -.0085 + r.uniform(-.0015, .002); q = np.linspace(0, 1, 6); l = .016 + r.uniform(0, .004); L.append(f.tube(np.array([on(sx * (x0 + l * a), z0 - droop * (.35 * a + .65 * a * a) - .003 * a * t, .0022 + .0022 * np.sin(np.pi * a)) for a in q]), np.interp(q, [0, .3, 1], [.0006, .0013, .0002]), 5))
        v, F = f.join(L); s.P.put("moustache", s.head(v), F, col, 0, 0, .6)

    def short(s, col, seed=8, n=520, cap=None, fat=.66):
        """Short hair; under a cap only what shows below the band."""
        if cap is not None:
            s.slick(col, .10, seed); V, F, *r = s.P["hair"]; top = s.J2["Head"][2] + .092; keep = np.asarray(V)[:, 2] < top; s.P["hair"] = (V, [t for t in F if keep[list(t)].all()], *r); return
        s.hair(n=int(n * 1.7), seed=seed); V, F, _c, *r = s.P["hair"]; R_ = np.asarray(V, float).reshape(-1, 5, 3); m_ = R_.mean(1, keepdims=True); o_ = (R_ - m_) * fat; n_ = m_ - s.head(np.array([s.J["Head"] + [0, .01, .05]]))[0]; n_ = n_ / np.maximum(np.linalg.norm(n_, axis=2, keepdims=True), 1e-6); h_ = (o_ * n_).sum(2, keepdims=True); o_ = (o_ - h_ * n_) * 1.45 + h_ * n_ * .55; V = (m_ + o_).reshape(-1, 3).astype(np.float32); s.P["hair"] = (V, F, col, *r); vc = s.P.vc["hair"][0]; g = vc.mean(1, keepdims=True) / vc.mean(); s.P.paint("hair", np.clip(hexc(col) * (.86 + .14 * g), 0, 1))
        s.scalp(col="#%02x%02x%02x" % tuple(int(.5 * int(col[k:k + 2], 16)) for k in (1, 3, 5)))

    def finish(s, sleeves=False):
        """sleeves: the shirt is what one sees on the arms."""
        s.tuck("ptrousers", "coat"); sleeves and (s.tuck("pshirt", "coat", .024, .012), s.beneath("pshirt", "coat")); s.inside("body", low=1.0)
        if not sleeves:  # nobody sees the shirt but in the neck of the coat
            s.inside("pshirt", low=9); V, F, *r = s.P["pshirt"]; V = np.asarray(V); seen = (V[:, 2] > 1.36) | ((np.abs(V[:, 0]) < .11) & (V[:, 1] < s.J2["Neck"][1]) & (V[:, 2] > 1.05)); s.P["pshirt"] = (V, [t for t in F if seen[list(t)].all()], *r)
        V, F, *r = s.P["pshirt"]; V = np.asarray(V); out = (np.abs(V[:, 0]) > abs(s.J2["LeftUpperArm"][0]) - .015) | ((np.abs(V[:, 0]) < .115) & (V[:, 1] < s.J2["Neck"][1]) & (V[:, 2] > 1.27)); arm = [t for t in F if sleeves and out[list(t)].all()]; s.P["pshirt"] = (V, [t for t in F if not (sleeves and out[list(t)].all())], *r); s.hide("pshirt", ["coat"], .035, .05)
        if arm:  # what lies close to the armhole or in the neck of the waistcoat is seen as soon as the arm moves, so the sleeve stays whole
            u = np.unique(np.concatenate([np.asarray(t) for t in arm])); at = np.zeros(len(V), int); V1, F1, *r = s.P["pshirt"]; at[u] = np.arange(len(u)) + len(V1); s.P["pshirt"] = (np.concatenate([np.asarray(V1), V[u]]).astype(np.float32), [*F1, *[tuple(int(k) for k in at[list(t)]) for t in arm]], *r); s.P.vc.pop("pshirt", None)
        s.hide("body", ["coat"], .035); s.hide("ptrousers", ["coat"], .05)


def amos(s): s.base("#23282f", "#9d927a"); s.tie("#1c1d20"); s.coat_over("#2a323d", "#23262b", ease_waist=.022); s.P.pop("scollar"); s.P.pop("tie"); s.coatbuttons((1.40, 1.31, 1.22, 1.15), r=.010, col="#8a7440", loose=2); s.belt(1.105, "#1e1a17"); s.keys(1.105, th=-42); s.pocket("pocketL", "Left", 1.37, .070, .150, .095, "#2d3541"); s.cap("#232a33", tilt=3, z0=.088); s.short("#77726a", cap=5); s.moustache("#7d776e"); s.finish()
def silas(s): s.base("#37332d", "#968b74"); s.tie("#6d5a33"); s.vest("#33211f"); s.pocket("pocketL", "Left", 1.150, .060, .125, .022, "#3d2926", .003); s.pocket("pocketR", "Right", 1.148, .062, .125, .022, "#3a2725", -.002); s.short("#3a2c21", seed=14, n=900, fat=1.12); s.scalp(.021, "#1f1711"); s.moustache("#57442f", n=40, droop=.006); s.finish(True)
def ozias(s): s.base("#37332d", "#a89c84"); s.vest("#4f4234", waist=.022, hem=1.0); s.pocket("pocketL", "Left", 1.155, .062, .135, .024, "#5a4c3d", .004); s.pocket("pocketR", "Right", 1.150, .064, .135, .024, "#55483a", -.003); s.short("#43362a", seed=11, cap=6); s.cap("#574536", tilt=2, z0=.094); s.moustache("#66523c", n=46, droop=.013); s.finish(True)
def dutch(s): s.base("#26272a", "#a79c86"); s.tie("#4a2419"); s.coat_over("#2a2b2e", "#1f1f21", throat=1.31, hem=.78); s.coatbuttons((1.24, 1.15), r=.010, loose=-1); s.pocket("pocketL", "Left", 1.035, .080, .185, .050, "#323337", .003); s.pocket("pocketR", "Right", 1.030, .082, .185, .050, "#303135", -.004); s.slick("#2e2620", .15, seed=6); s.hat_("#312f2d", [(.058, -.006), (.040, -.010), (.018, -.008), (.004, -.003), (.0015, .006), (.0015, .030), (-.002, .058), (-.008, .082), (-.020, .096), (-.040, .098), (-.070, .090)], lift=.085, back=.006, up=.004); s.finish()


_b = Pe.SPEC["npc_townsfolk_male"]; SPEC = {}
for i, fn, h, sk, stub, prop, face, cut in (
        ("npc_amos_tilley", amos, 1.74, "#a88874", .6, {"Spine": (1.08, 1, 1.18), "Hips": (1.04, 1, 1.08)}, [((0, -.128, .028), .016, .003, (1.2, 1, .9)), ((.046, -.078, -.018), .028, -.003, (1, 1, 1)), ((.0, -.105, -.060), .024, .002, (1.2, 1, .8)), ((.036, -.100, -.034), .016, -.002, (1, 1, 1.4))], {}),
        ("npc_silas_penhallow", silas, 1.80, "#ab8d78", .5, {"Spine": (.97, 1, 1.0), "Hips": (.98, 1, .98)}, [((0, -.130, .020), .014, .004, (.8, 1, 1.5)), ((.046, -.080, -.014), .026, -.005, (1, 1, 1.2)), ((.0, -.105, -.064), .020, .004, (.9, 1, .9))], {}),
        ("npc_ozias_pell", ozias, 1.72, "#b08c77", .7, {"Spine": (1.16, 1, 1.36), "Hips": (1.10, 1, 1.24), "Head": (1.05, 1.0, 1.03), "UpperArm": (1.04, 1.06, 1.04)}, [((.048, -.080, -.020), .032, .008, (1, 1, 1)), ((.0, -.098, -.066), .030, .005, (1.4, 1, .8)), ((0, -.130, .024), .014, .003, (1.2, 1, .8))], {"TR": (1.12, .084)}),
        ("npc_dutch_calloway", dutch, 1.83, "#a07e69", 1.0, {"Spine": (1.05, 1, 1.08), "Hips": (1.02, 1, 1.02)}, [((0, -.128, .030), .015, -.003, (1.0, 1, .9)), ((.050, -.075, -.026), .026, .003, (1, 1, 1)), ((.0, -.105, -.064), .026, .005, (1.4, 1, .8)), ((.034, -.104, .068), .016, .004, (1.4, 1, .6))], {})):
    SPEC[i] = dict(_b, id=i, hair={'npc_amos_tilley': '#6a655d', 'npc_silas_penhallow': '#33261c', 'npc_ozias_pell': '#43362a', 'npc_dutch_calloway': '#2a221c'}[i], dress=fn, height=h, skin=sk, stubble=stub, prop={**_b["prop"], **prop}, face=face, cut={**_b["cut"], **cut})
