"""The five of the town the player meets once: the stationmaster, the fisherman, the keeper of the light, the sexton and his wife.

python person.py npc_hollis_marsh   (recipes at the end)"""
import numpy as np
import person as Pe
from person import *
from man import Fellow
from woman import Woman, SPEC as WS, NARROW
from drowned import Drowned, bump
from foes import Foe, Captain, mix, pearl
from farm import Jonas, shade, frame

FLAT = ((-.004, .0), (.0, .0025), (.020, .0025), (.040, .003), (.060, .005), (.074, .006), (.081, .003), (.085, -.006), (.086, -.030), (.086, -.052))  # an official's cap: stiff, straight sided, flat on top
NAVY = "#232a34"


def badge(s, z0, col="#8a7440"):
    """A brass plate on the front of the cap."""
    V = np.asarray(s.P["cap"][0], float); H = s.J2["Head"]; q = V[(np.abs(V[:, 0] - H[0]) < .02)]; q = q[q[:, 1] < H[1]]; lo = q[:, 2].min(); q = q[np.abs(q[:, 2] - lo - z0) < .016]; c = np.array([H[0], q[:, 1].min() - .001, lo + z0]); K, F = uvsphere(1.0); s.P.put("badge", K * [.017, .0040, .011] + c, np.asarray(F), col, 0, 0, .4, 1.0); s.__dict__.setdefault("rigid", {})["badge"] = "Head"


def chain(s, z, xs=(-.105, .012), sag=.022, col="#8a7440"):
    """A watch chain from the pocket to the button."""
    X = np.asarray(s.P["coat"][0], float); P = []
    for u in np.linspace(0, 1, 34): x = xs[0] + (xs[1] - xs[0]) * u; zz = z + .012 * u - sag * 4 * u * (1 - u); q = X[(np.abs(X[:, 0] - x) < .014) & (np.abs(X[:, 2] - zz) < .014)]; P.append([x, q[:, 1].min() - .004, zz])
    P = np.array(P); P[2:-2, 1] = np.convolve(P[:, 1], np.ones(5) / 5, "valid"); s.P.put("chain", *f.tube(T.resample(P, 80), .0022 * (1 + .45 * np.cos(np.arange(80) * np.pi)), 6), col, 0, 0, .35, .9)


def braces(s, col):
    """The straps of the oilskins behind: from the shoulders, crossed once, down to the waist."""
    X = np.asarray(s.P["pshirt"][0], float); X = X[(np.abs(X[:, 0]) < .2) & (X[:, 1] > s.J2["Spine"][1])]; L = []
    for sx in (1, -1):
        Z = np.linspace(1.545, 1.085, 48); u = np.linspace(0, 1, 48); cx = sx * (.085 - .165 * smoothstep(u)); y = np.array([X[(np.abs(X[:, 0] - a) < .035) & (np.abs(X[:, 2] - z) < .035)][:, 1].max(initial=-9) for a, z in zip(cx, Z)]); ok = y > -8; y = np.interp(u, u[ok], y[ok]); y = np.convolve(np.pad(y, 3, "edge"), np.ones(7) / 7, "valid") + .006 + (.004 if sx > 0 else 0); C = np.stack([cx, y, Z], 1); d, i = T.cKDTree(X).query(C); far = (smoothstep((d - .012) / .010) * smoothstep((Z - 1.47) / .03))[:, None]; C = C * (1 - far) + (X[i] + [0, .005, .003]) * far; C[1:-1] = (C[:-2] + C[1:-1] + C[2:]) / 3
        G = np.array([[[a + b * .016, c - .002 * b * b, z] for b in np.linspace(-1, 1, 5)] for a, c, z in C]); F = T.grid_faces(48, 5); q = G.reshape(-1, 3)[F[:, :3]]; F = F if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 1].mean() > 0 else F[:, ::-1]; L.append((G.reshape(-1, 3), F))
    v, F = f.join(L); s.P.put("strap", v, F, col, .0026, 1, .6); s.P.paint("strap", np.tile(hexc(col), (len(v), 1)) * (1 + .1 * noise(v, .04, 3))[:, None])


def bare(s, up):
    """No skull under a stiff cap: in the light model it would come through the flat crown."""
    top = s.J2["Head"][2] + up
    for k in ("body", "hair"): V, F, *r = s.P[k]; V = np.asarray(V, float); high = V[:, 2] > top; s.P[k] = (V.astype(np.float32), [t for t in F if not high[list(t)].all()], *r)


def oversleeves(s, col="#1d1e20", at=.10):
    """Black sateen over the cuffs, as clerks wear it: held by elastic under the elbow."""
    J = s.J2; tone = []
    for S in ("Left", "Right"):
        a, h = J[S + "LowerArm"], J[S + "Hand"]; l = np.linalg.norm(h - a); u = (h - a) / l; tone.append((a, u, l, 1 if S == "Left" else -1))
    def w(V):
        o = np.zeros(len(V))
        for a, u, l, sd in tone: t = (V - a) @ u / l; rad = np.linalg.norm(V - a - ((V - a) @ u)[:, None] * u, axis=1); o = np.maximum(o, (t > at) * (rad < .13) * (V[:, 0] * sd > .1))
        return o
    shade(s, "pshirt", (col, w))


def tide(s, k, lines, col="#a9a48f", wet="#17191a", top=.9, amt=.6):
    """Wet to a height, and a line of salt for every tide."""
    V = np.asarray(s.P[k][0], float); vc = s.P.vc.get(k); base = vc[0] if vc and vc[0] is not None else np.tile(hexc(s.P[k][2]), (len(V), 1)); n1, n2 = noise(V, .16, 51), noise(V, .035, 52); w = smoothstep((top + .10 * n1 - V[:, 2]) / .25); rgb = mix(base, wet, amt * w)
    for zt in lines: rgb = mix(rgb, col, .5 * np.exp(-((V[:, 2] - zt - .030 * n1 - .007 * n2) / .010) ** 2) * np.clip(.85 + .4 * n2, 0, 1))
    s.P.paint(k, np.clip(rgb, 0, 1), None, np.clip(.86 - .30 * w + .10 * n2, .4, .95))


class Tom(Jonas):
    seaboots = Drowned.seaboots

    """He is changing and polite about it: the skin of something from deep water, and eyes that give the lamplight back."""
    def shape(s, m, J): return Pe.Person.shape(s, m, J)

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = Fellow.mark(s, V, rgb, glow, rough); p, r = pearl(s, V, rgb, rough); rgb = rgb * .42 + p * .58; J, b = s.J, s.b; q = V - J["Head"]; side = b.bone(("Neck", "Head", "Jaw", "Shoulder", "UpperChest")) > .4
        vein = np.exp(-(noise(V, .026, 17) / .07) ** 2) * side * smoothstep((.01 - q[:, 2]) / .06); return V, np.clip(mix(rgb, "#5c6670", .30 * vein), 0, 1), glow, np.full(len(V), .40)

    def eyes(s):
        """An eye like a dog's in the lamplight: the pupil shines."""
        super().eyes()
        for S in ("Left", "Right"): V = np.asarray(s.P["eye" + S][0], float); c = V.mean(0); fw = s.M["Head"][0] @ np.array([0, -1.0, 0]); k = np.degrees(np.arccos(np.clip((V - c) @ fw / .0116, -1, 1))); s.P.paint("eye" + S, mix(mix(np.tile(hexc("#9b9a90"), (len(V), 1)), "#55605c", smoothstep((27 - k) / 3)), "#c4cdb8", smoothstep((14 - k) / 4)), .16 * smoothstep((14 - k) / 5))


class Keeper(Foe):
    """He stood beside the lens for ten weeks. The side that was turned to it is no longer his."""
    beard = Captain.beard

    def mark(s, V, rgb, glow, rough):
        V, rgb, glow, rough = super().mark(V, rgb, glow, rough); J, b = s.J, s.b; q = V - J["Head"]; on = b.bone(("Head", "Jaw", "Neck", "UpperChest", "Shoulder", "Hand", "LowerArm", "Thumb", "Index", "Middle", "Ring", "Little")) > .4; n = noise(V, .05, 9)
        w = on * smoothstep((-V[:, 0] + .012 * n - .004) / .030); rgb = mix(rgb, "#a7a6a4", .62 * w); vein = np.exp(-(noise(V, .024, 21) / .060) ** 2) * w * smoothstep((noise(V, .09, 22) + .35) / .4); rgb = mix(rgb, "#5b4668", .60 * vein); glow = np.maximum(glow, .13 * vein)
        return V, np.clip(rgb, 0, 1), glow, rough * (1 - w) + .42 * w

    def eyes(s):
        super().eyes(); V = np.asarray(s.P["eyeRight"][0], float); c = V.mean(0); fw = s.M["Head"][0] @ np.array([0, -1.0, 0]); k = np.degrees(np.arccos(np.clip((V - c) @ fw / .0116, -1, 1))); s.P.paint("eyeRight", mix(np.tile(hexc("#a3a39c"), (len(V), 1)), "#8b8f95", smoothstep((26 - k) / 6)), .20 * np.exp(-((k - 19) / 6) ** 2))


class Sexton(Drowned, Foe):
    """He sat down in the front pew and the water came. He has not got up."""


def hollis(s):
    s.base("#26292e", "#a39a86"); s.tie("#1f2023"); s.vest(NAVY, buttons=(1.29, 1.235, 1.18, 1.125, 1.07), hem=.985); V, F, _c, *r = s.P["buttons"]; s.P["buttons"] = (V, F, "#8a7440", *r); s.pocket("pocketL", "Left", 1.150, .060, .125, .022, "#2a323d", .003); s.pocket("pocketR", "Right", 1.148, .062, .125, .022, "#28303b", -.002); chain(s, 1.145)
    at = np.array([.045, 1.085]); d = lambda V: np.exp(-(((V[:, 0] - at[0]) / .085) ** 2 + ((V[:, 2] - at[1] + .02) / .085) ** 2)) * (V[:, 1] < s.J2["Spine"][1] + .02) * np.clip(1 + .7 * noise(V, .035, 6), 0, 2); wet = lambda V: np.clip(1.6 * d(V) - .25, 0, .92)
    for k in ("coat", "ptrousers"): shade(s, k, ("#1c0f0e", wet))
    s.dirt("ptrousers", "#4a4336", .08, .34, .55); s.cap(NAVY, tilt=2, z0=.081, prof=FLAT, soft=.12); badge(s, .046); s.short("#8d887e", seed=9, cap=5); s.moustache("#8a857b", n=60, droop=.017); s.finish(True); oversleeves(s); bare(s, .081 + .030)


def tom(s):
    s.rigid = {}; s.TR = (.80, .058); s.base("#6b5733", "#6f6f68", collar=False); s.seaboots(top=.36); s.tuck("pshirt", "ptrousers", .030, .020); s.bib("#6b5733", lo=1.098); braces(s, "#6b5733"); s.short("#3a2a1e", seed=23, n=760, fat=.9);
    shade(s, "pshirt", ("#4c4d49", lambda V: .30 * smoothstep((noise(V, .10, 21) - .05) / .5)))
    for k in ("apron", "bib", "aband", "ptrousers", "strap"): V = np.asarray(s.P[k][0], float); c = s.P.vc[k][0]; n = noise(V, .05, 33); s.P.paint(k, c, None, np.clip(.50 + .12 * n, .35, .8))
    s.hide("pshirt", ["ptrousers", "apron"], .035, .085); s.hide("body", ["ptrousers", "pshirt"], .035)


def abijah(s):
    s.base("#23272e", "#9d9684"); s.coat_over("#252c37", "#1d2026", hem=.56, last=-.46, ease_waist=.026); s.P.pop("scollar"); s.coatbuttons((1.40, 1.31, 1.22), r=.0115, col="#8a7440", loose=3); s.girth = .26; s.apron("#a59d8a", top=1.150, drop=.06, wide=21); s.band("aband", 1.128, "#a59d8a"); s.short("#b9b4a8", seed=31, n=800, fat=1.0); s.beard("#b4afa3", "#a39e93", n=520, seed=6); s.moustache("#b9b4a8", n=60, droop=.016); s.LONG = ("coat",); s.finish(); s.cut_legs(.74)


def eben(s):
    s.base("#232427", "#8f8a7a"); s.tie("#1b1b1d"); s.coat_over("#29292b", "#1c1c1e", hem=.74, throat=1.33, ease_waist=.028); s.coatbuttons((1.26, 1.17, 1.08), r=.010, loose=1); tide(s, "coat", (1.02, .88), top=1.0); tide(s, "ptrousers", (.52, .36), top=.9, amt=.45); s.girth = .26; s.belt(1.105, "#1a1715"); s.keys(1.105, th=36, col="#75653f"); skin = s.P.vc["body"]; s.short("#6f6e66", seed=5, n=620, fat=.8); s.P.vc["body"] = skin
    V, F, *r = s.P["hair"]; V = np.asarray(V, float); H = s.J2["Head"]; bald = lambda p: (p[2] > H[2] + .105) & (p[1] < H[1] + .055); F = [t for t in F if not bald(V[list(t)].mean(0))]; u = np.unique(np.concatenate([np.asarray(t) for t in F])); m = np.full(len(V), -1); m[u] = np.arange(len(u)); s.P.vc["hair"] = tuple(None if a is None else np.asarray(a)[u] for a in s.P.vc["hair"]); s.P["hair"] = (V[u].astype(np.float32), [tuple(int(k) for k in m[list(t)]) for t in F], *r); s.scalp(.010, "#4d4c46"); s.finish()


def miriam(s):
    s.skin(); s.eyes(); s.boots(); s.dress_("#37333a", "#242126", buttons=(1.42, 1.37, 1.32, 1.27, 1.22, 1.17)); s.pulls(); s.apron("#a39a86", drop=.16); s.shawl("#5b4c3e", front=.38, side=.16, back=.54, even=1); s.updo("#a39e95", .85, bun=.034, at=(.006, -.004), part=.0); s.finish(); s.under_apron()


_b, _w = Pe.SPEC["npc_townsfolk_male"], WS["npc_townsfolk_female"]
SPEC = dict(
    npc_hollis_marsh=(Foe, dict(_b, dress=hollis, height=1.79, skin="#ab9483", hair="#8d887e", stubble=.4, prop={**_b["prop"], "Spine": (.94, 1, .98), "Hips": (.96, 1, .97), "UpperArm": (.90, 1.06, .90)}, face=[((0, -.128, .026), .015, .004, (.9, 1, 1.3)), ((.046, -.080, -.014), .026, -.005, (1, 1, 1.2)), ((.036, -.100, -.034), .016, -.002, (1, 1, 1.4))])),
    npc_tom_greeley=(Tom, dict(_b, dress=tom, height=1.82, skin="#a9927f", hair="#3a2a1e", stubble=.8, prop={**_b["prop"], "Spine": (1.02, 1, 1.03), "UpperArm": (1.04, 1.06, 1.04), "Shoulder": (1.03, 1, 1.03)}, face=[((.050, -.075, -.026), .024, .002, (1, 1, 1)), ((.0, -.105, -.064), .024, .003, (1.3, 1, .8))], cut={**_b["cut"], "TR": (.80, .058)})),
    npc_abijah_lowe=(Keeper, dict(_b, dress=abijah, height=1.77, skin="#a58d7c", hair="#b9b4a8", stubble=.1, prop={**_b["prop"], "Spine": (.95, 1, .98), "Hips": (.95, 1, .95), "UpperArm": (.88, 1.06, .88), "LowerArm": (.92, 1.05, .92), "Neck": (.92, 1, .92)}, face=[((0, -.130, .020), .015, .005, (.9, 1, 1.4)), ((.046, -.080, -.014), .028, -.006, (1, 1, 1.2)), ((.036, -.102, .070), .016, .004, (1.4, 1, .6))])),
    npc_eben_coffin=(Sexton, dict(_b, dress=eben, height=1.71, skin="#9a9c8c", hair="#6f6e66", stubble=.4, prop={**_b["prop"], "Spine": (1.10, 1, 1.20), "Hips": (1.06, 1, 1.10)}, face=[((0, -.128, .028), .018, .005, (1.2, 1, .9)), ((.050, -.075, -.022), .028, .003, (1, 1, 1))])),
    npc_miriam_coffin=(Woman, dict(_w, dress=miriam, height=1.61, skin="#ae907c", hair="#a39e95", mix=(.05, .15, .05), bust=.030, prop={"Head": (1.02, 1.0, 1.02), **NARROW, "Hips": (1.12, 1, 1.12), "Spine": (1.05, 1, 1.08)}, face=[((.044, -.080, -.012), .026, -.003, (1, 1, 1)), ((.0, -.100, -.066), .026, .004, (1.3, 1, .8)), ((.036, -.100, -.034), .016, -.002, (1, 1, 1.4))])))
for i, (c, sp) in SPEC.items(): sp["id"] = i
