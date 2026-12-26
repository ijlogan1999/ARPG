"""The Unclassified (enemy_elite_unclassified) - the museum's centrepiece skeleton, 7.4 m with its tail, 1.7 m at the knees.

Same family as the Lath-Crawler: long, flat, too many limbs with an extra elbow. Here it is all bone: an open cage of
ribs, eight legs, a long skull with human teeth, a tail that ends in blades.
Wrong: every rib carries a museum number, and the numbers do not come from one animal.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, flesh
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_elite_unclassified"
LIMB_Y = (-1.45, -0.55, 0.4, 1.3)          # A at the front, D at the back
SPINE_Y = [1.75 - k * 0.5 for k in range(8)]  # rear -> front


def spine_z(y):
    return 1.12 + 0.16 * math.cos(y / 1.9 * math.pi / 2)


def limb_pts(sx, y):
    out = 1.0 + 0.08 * math.cos(y * 1.5)
    rake = -0.28 if y < 0 else 0.28
    return [P(0.24 * sx, y, spine_z(y) - 0.06), P(0.82 * sx * out, y + rake * 0.3, 1.68), P(1.28 * sx * out, y + rake * 0.8, 0.95),
            P(1.46 * sx * out, y + rake * 1.2, 0.32), P(1.58 * sx * out, y + rake * 1.6, 0.0)]


def bone_tone(seed):
    """Old museum bone. Every piece has its own age: it was never one animal."""
    def colour(V, N, cav, piece):
        r = np.random.default_rng(seed); n = piece.max() + 1; pick = r.choice(5, n, p=[.40, .22, .16, .12, .10])[piece]
        base = np.array([flesh.hexc(h) for h in ("#A2967A", "#8C7C5E", "#B0A78F", "#6E5C44", "#8B8778")])[pick]
        c = base * (.80 + .36 * flesh.noise(V, 7, seed) + .10 * r.uniform(-1, 1, n)[piece])[:, None]
        c = flesh.mix(c, flesh.hexc("#4A3A28"), .62 * np.clip(cav * -.55, 0, 1)); c = flesh.mix(c, flesh.hexc("#4F3F2C"), .55 * np.clip((flesh.noise(V, 3.2, seed + 3) - .54) * 6, 0, 1))
        crack = np.clip(1 - flesh.cells(V, 11, seed) / .035, 0, 1) * (flesh.noise(V, 4, seed + 5) > .50); c = flesh.mix(c, flesh.hexc("#33281D"), .60 * crack)
        c = flesh.mix(c, flesh.hexc("#C9BFA4"), .35 * np.clip(cav * .5, 0, 1)); dust = np.clip((N[:, 2] - .45) * 2, 0, 1) * (.35 + .5 * flesh.noise(V, 18, seed + 7)); c = flesh.mix(c, flesh.hexc("#8E8B82"), .55 * dust)
        return np.clip(c, .11, .82), np.clip(.50 + .38 * dust + .25 * (flesh.noise(V, 25, 4) - .5), .3, .95), np.zeros(len(V)), np.zeros((len(V), 3))
    return colour


def gather(name, vols, budget, seed, share=1.):
    """Many single bones as one part; each keeps its own number."""
    V, F, I, n = [], [], [], 0
    for q, b in enumerate(vols):
        v, f = b.mesh(); V.append(v); F.append(f + n); I.append(np.full(len(v), q)); n += len(v)
    V, F, I = np.concatenate(V), np.concatenate(F), np.concatenate(I); f = bone_tone(seed)
    return flesh.part(name, V, F, lambda V, N, cav: f(V, N, cav, I), budget, wrinkle=lambda V, N: .0022 * (flesh.noise(V, 40, seed) - .5) - .0030 * np.clip(1 - flesh.cells(V, 11, seed) / .035, 0, 1) * (flesh.noise(V, 4, seed + 5) > .50), share=share)


def around(pts, m, cell):
    X = np.array([np.asarray(p, float) for p in pts]); return flesh.Vol(X.min(0) - m, X.max(0) + m, cell)


def long_bone(a, c, r0, r1, side):
    """A shaft that bows a little, two knuckles at each end, a groove between them."""
    a, c = np.asarray(a, float), np.asarray(c, float); d = c - a; L = np.linalg.norm(d); d /= L; u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); b = around([a, c], r0 * 2.6, .0085)
    b.tube([a, a + d * L * .10, a + d * L * .28 + u * .018 * side, a + d * L * .55 + u * .026 * side, a + d * L * .84 + u * .010 * side, c], [r0 * .92, r0 * .80, r0 * .52, r1 * .62, r1 * .82, r1 * .98], k=.02)
    for e, r, s in ((a, r0, 1), (c, r1, -1)):
        for q in (1, -1): b.ball(e + w * q * r * .62 + d * s * r * .22, (r * .82, r * .82, r * .82), .018)
        b.tube([e - u * r * 1.5 - d * s * r * .1, e + u * r * 1.5 - d * s * r * .1], [r * .26, r * .26], k=.014, cut=True)
    b.ridge([a + d * L * .14 + w * r0 * .7, a + d * L * .4 + w * r0 * .55, a + d * L * .7 + w * r1 * .55], .012, .012); return b


def width(y): return .36 + .2 * math.cos(y / 1.7 * math.pi / 2)


def build():
    core.reset_scene()
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1))]
    B += rig.chain("spine", [P(0, y, spine_z(y)) for y in SPINE_Y], "root", zaxis=(0, 0, 1))      # 7 bones, y 1.75 .. -1.75
    neck = [P(0, -1.75, spine_z(1.75)), P(0, -2.1, 1.3), P(0, -2.45, 1.42)]
    B += rig.chain("neck", neck, "spine_07", zaxis=(0, 0, 1))
    B.append(BoneSpec("skull", neck[-1], neck[-1] + P(0, -0.8, -0.12), "neck_02", True, (0, 0, 1)))
    B.append(BoneSpec("jaw", neck[-1] + P(0, -0.08, -0.12), neck[-1] + P(0, -0.75, -0.24), "skull", True, (0, 0, 1)))
    tail = [P(0, 1.75, spine_z(1.75)), P(0, 2.3, 1.12), P(0, 2.85, 1.02), P(0, 3.4, 0.98), P(0, 3.95, 1.05)]
    B += rig.chain("tail", tail, "spine_01", zaxis=(0, 0, 1))
    limb_names = []
    for li, y in enumerate(LIMB_Y):
        sp = min(range(7), key=lambda k: abs((SPINE_Y[k] + SPINE_Y[k + 1]) / 2 - y))
        for side, sx in (("l", 1), ("r", -1)):
            nm = f"limb{'ABCD'[li]}_{side}"
            B += rig.chain(nm, limb_pts(sx, y), f"spine_{sp + 1:02d}", zaxis=(0, 0, 1))
            limb_names.append(nm)
    arm = rig.make_armature(B)

    rng = np.random.default_rng(113); parts = []; tz = lambda y: float(np.interp(y, [1.75, 2.3, 2.85, 3.4, 3.95], [p[2] for p in tail])); nz = lambda y: float(np.interp(-y, [1.75, 2.1, 2.45], [p[2] for p in neck]))
    # the column: every vertebra a bone of its own, threaded on the iron rod of the mount
    n = 46; step = 6.25 / (n - 1); ver = []
    for k in range(n):
        y = 3.85 - k * step; body = -1.75 <= y <= 1.75; q = max(0., (y - 1.75) / 2.2); z = spine_z(y) if body else tz(y) if y > 1.75 else nz(y); s = .088 if body else .088 - .054 * q if y > 1.75 else .080; hi = (.30 + .16 * math.cos(y * .9)) * rng.uniform(.88, 1.10) if body else (.24 - .19 * q if y > 1.75 else .15); side = s * (2.0 if body else 1.5); m = side + .05
        b = flesh.Vol((-m, y - .13, z - s - .04), (m, y + .24, z + hi + .05), .0078)
        b.tube([P(0, y - step * .44, z), P(0, y, z), P(0, y + step * .44, z)], [(s * 1.05, s * .92), (s * .80, s * .72), (s * 1.05, s * .92)], k=.012)
        b.tube([P(0, y + .005, z + s * .5), P(0, y + .045, z + hi * .55), P(0, y + .085, z + hi * .94)], [(s * .26, .046), (.010, .034), (.009, .024)], k=.016); b.ball(P(0, y + .088, z + hi * .94), (.013, .027, .012), .010)
        if s > .045:
            for sx in (1, -1): b.tube([P(s * .5 * sx, y, z + s * .3), P(side * .75 * sx, y + .02, z + s * .55), P(side * sx, y + .035, z + s * .45)], [.026, .017, .021], k=.02, x=(0, 1, 0)); b.tube([P(s * .42 * sx, y - .03, z + s * .75), P(s * .5 * sx, y - .085, z + s * 1.0)], [.022, .013], k=.015)
        ver.append(b)
    parts.append(gather("back", ver, 10000, 11))
    # tail: three pairs of blades, worn thin, one broken off
    bl = []
    for k, y in enumerate((3.30, 3.56, 3.80)):
        for sx in (1, -1):
            cut = .62 if (k, sx) == (1, -1) else 1.; e = [P(.02 * sx, y, tz(y)), P(.22 * sx, y + .12, tz(y) + .035), P((.44 - k * .05) * sx * cut, y + .40 * cut, tz(y) - .02)]; b = around(e, .09, .0065); b.tube(e, [(.020, .050), (.011, .056), (.006, .012 if cut == 1 else .040)], k=.01, x=(0, 0, 1)); b.ridge(e, .012, .007); bl.append(b)
    parts.append(gather("blades", bl, 900, 29))
    # the cage: flat ribs that hang open at the bottom like fingers; two are broken, one was replaced by a thinner one
    ribs = []; m = 15; line = {}
    for k in range(m):
        y = 1.6 - k * 3.2 / (m - 1); w = width(y); z0 = spine_z(y); drop = .62 + .18 * math.cos(y / 1.7 * math.pi / 2)
        for sx in (1, -1):
            j = rng.uniform(-.03, .03); t = rng.uniform(.80, 1.08); e = [P(.075 * sx, y, z0 + .01), P(w * .55 * sx, y + .02, z0 + .075), P(w * .92 * sx, y + .05 + j, z0 - drop * .20), P(w * 1.0 * sx, y + .04 + j, z0 - drop * .48), P(w * .80 * sx, y - .03 + j, z0 - drop * .82), P(w * .36 * sx, y - .14 + j, z0 - drop)]; R = [(.026, .026), (.020, .036), (.016, .040), (.015, .038), (.014, .034), (.010, .012)]
            if (k, sx) in ((4, 1), (10, -1)): Q = flesh.curve(e, 21)[:12 if sx > 0 else 14]; e = list(Q[::3]); R = R[:len(e) - 1] + [(.012, .030)]
            line[k, sx] = flesh.curve(e, 40); b = around(e, .07, .0072); b.tube(e, [(a * t, c * t) for a, c in R], k=.01, x=(sx, 0, .35), n=26); b.ball(e[0], .036 * t, .02); ribs.append(b)
    parts.append(gather("ribs", ribs, 7000, 17))
    limbs = []
    for li, y in enumerate(LIMB_Y):
        for sx in (1, -1):
            pts = limb_pts(sx, y)
            for i, (r0, r1) in enumerate(((.085, .070), (.072, .056), (.056, .044))): limbs.append(long_bone(pts[i], pts[i + 1], r0, r1, sx if i != 1 else -sx))
            h = np.asarray(pts[3], float); b = around([h], .10, .0075); [b.ball(h + P(*o), r, .010) for o, r in ((P(0, 0, 0), .040), (P(.03 * sx, .035, -.03), .030), (P(.03 * sx, -.035, -.03), .030), (P(.045 * sx, 0, -.035), .032))]; limbs.append(b)
            for f in range(4):  # a hand: four long fingers, three joints each, the last one a claw
                an = math.radians(-48 + 32 * f); d = P(math.cos(an) * .37 * sx, (-1 if y < 0 else 1) * .14 + math.sin(an) * .36, 0); e = [h + d * .10 + P(0, 0, -.03), h + d * .42 + P(0, 0, -.04), h + d * .74 + P(0, 0, -.15), h + d * 1.02 + P(0, 0, -.315)]; b = around(e, .05, .0062)
                for a, c, r in ((e[0], e[1], .021), (e[1], e[2], .018)): b.tube([a, a + (c - a) * .5, c], [r, r * .68, r * .9], k=.006); b.ball(c, r * 1.22, .008)
                b.tube([e[2], (e[2] + e[3]) / 2 + d * .05, e[3]], [.016, .011, .003], k=.006); limbs.append(b)
    parts.append(gather("limbs", limbs, 9000, 23))
    # skull: long, low, a horse's length with a man's teeth
    hd = np.asarray(neck[-1], float); H = lambda x, y, z: hd + P(x, y, z); b = flesh.Vol(H(-.36, -1.02, -.24), H(.36, .60, .40), .0062)
    b.ball(H(0, .00, .055), (.165, .215, .150), .03); b.tube([H(0, -.12, .06), H(0, -.34, .045), H(0, -.60, -.005), H(0, -.80, -.055), H(0, -.91, -.085)], [(.135, .115), (.095, .092), (.072, .068), (.066, .052), (.046, .034)], k=.04)
    b.ridge([H(0, .16, .20), H(0, -.02, .215), H(0, -.18, .17)], .016, .016); b.ridge([H(0, -.24, .135), H(0, -.5, .08), H(0, -.7, .03)], .012, .008)
    for sx in (1, -1):
        b.tube([H(.125 * sx, .06, -.01), H(.200 * sx, -.10, -.015), H(.185 * sx, -.26, -.015), H(.095 * sx, -.40, -.02)], [(.022, .032), (.017, .026), (.022, .032), (.026, .032)], k=.02, x=(1, 0, 0)); b.ball(H(.150 * sx, -.02, .045), (.050, .085, .070), .02, cut=True)
        b.ball(H(.135 * sx, -.205, .065), (.066, .072, .056), .014, cut=True); b.tube([H(.075 * sx, -.10, .150), H(.150 * sx, -.17, .135), H(.120 * sx, -.28, .105)], [.020, .024, .016], k=.02); b.tube([H(.09 * sx, -.13, .07), H(.03 * sx, -.02, .06)], [.045, .02], k=.02, cut=True)
        b.tube([H(.026 * sx, -.66, .055), H(.028 * sx, -.76, .020), H(.022 * sx, -.86, -.030)], [.012, .024, .016], k=.008, cut=True); b.ridge([H(.074 * sx, -.42, -.052), H(.070 * sx, -.60, -.062), H(.058 * sx, -.80, -.092)], .014, .010)
        e = [H(.085 * sx, .04, .160), H(.150 * sx, .17, .255), H(.205 * sx, .33, .300), H(.215 * sx, .33 + (.17 if sx > 0 else .06), .285)]; b.tube(e, [.046, .034, .026, .006 if sx > 0 else .020], k=.03)
    b.ball(H(0, .19, -.03), (.05, .06, .05), .02, cut=True); parts.append(gather("head", [b], 4200, 31, share=1.5))
    b = flesh.Vol(H(-.26, -.98, -.34), H(.26, .10, .06), .0062)
    for sx in (1, -1): b.tube([H(.140 * sx, -.02, -.02), H(.142 * sx, -.10, -.13), H(.112 * sx, -.28, -.215), H(.066 * sx, -.58, -.235), H(.034 * sx, -.86, -.225)], [(.014, .046), (.016, .056), (.019, .042), (.019, .032), (.022, .028)], k=.02); b.ball(H(.140 * sx, -.02, -.015), (.034, .022, .020), .012)
    b.ball(H(0, -.86, -.225), (.050, .040, .030), .02); parts.append(gather("jawbone", [b], 1500, 37, share=1.4))
    for name, low in (("teeth", 0), ("teeth_low", 1)):  # a man's: cutters in front, then broad ones, one gap, none quite straight
        T = []
        for sx in (1, -1):
            for k in range(9):
                if (k, sx, low) in ((3, 1, 0), (5, -1, 1)): continue
                q = k / 8; yy = -.90 + .46 * q; x = float(np.interp(q, [0, .25, .6, 1], [.014, .045, .058, .074])) * sx; front = q < .3; z = (-.155 + .052 * q) if not low else (-.183 - .010 * q); r = (.0105 if front else .0150, .0075 if front else .0165, .030 if front else .024); an = rng.uniform(-.12, .12); R = [(math.cos(an), 0, math.sin(an)), (0, 1, 0), (-math.sin(an), 0, math.cos(an))]; c = H(x, yy - (.012 if front and not low else 0), z + rng.uniform(-.003, .003)); b = around([c], .045, .0034); b.ball(c, r, .003, rot=R)
                if not front: b.ridge([c + P(0, -.03, (1 if low else -1) * .024), c + P(0, .03, (1 if low else -1) * .024)], .006, -.007, fade=False)
                T.append(b)
        parts.append(gather(name, T, 900, 41 + low, share=1.2))
    # what the museum added: the rod, brass wire, straps on the joints, and a number on every bone it did not know
    L = [([P(0, y, (spine_z(y) if abs(y) <= 1.75 else tz(y) if y > 0 else nz(y)) - .01) for y in np.linspace(3.7, -2.4, 40)], .016, .016)]; TV, TF = [], []
    hooks = []
    for k in range(9):
        sx = 1 if k % 2 else -1; q = line[(1, 2, 3, 5, 7, 8, 11, 12, 13)[k], sx]; i = int(rng.integers(20, 27)); t = q[i + 1] - q[i]; t /= np.linalg.norm(t); u = np.cross(t, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(t, u); top = q[i] + P(.024 * sx, 0, 0); hang = rng.uniform(.09, .20); a = rng.uniform(-.5, .5); hooks.append(([q[i] + u * .021 * math.cos(v) + w * .045 * math.sin(v) for v in np.linspace(0, 6.28, 13)], .0032, .0032)); hooks.append(([top, top + P(.022 * sx, .004, -.02), top + P(.040 * sx, .01, -hang)], .0028, .0028)); c = top + P(.040 * sx, .01, -hang - .062); u = P(math.sin(a), math.cos(a), 0) * .042; bend = P(math.cos(a), -math.sin(a), 0) * .012; o = len(TV)
        rows = [(1, .35), (.72, 1), (.24, 1), (-.24, 1), (-.72, 1), (-1, .96)]
        for v, wd in rows: TV += [c + u * wd + P(0, 0, .062 * v) + bend * v * v, c + P(0, 0, .062 * v) + bend * (v * v - .3), c - u * wd + P(0, 0, .062 * v) + bend * v * v]
        TF += [(o + 3 * r + q, o + 3 * r + q + 1, o + 3 * r + q + 4, o + 3 * r + q + 3) for r in range(5) for q in (0, 1)]
    TV = np.array(TV); TF = np.array(TF); nt = len(TV); N = flesh.normals(flesh.raw(TV, TF)); back = TF[:, ::-1] + nt; TV2 = np.r_[TV + N * .0016, TV - N * .0016]
    for li, y in enumerate(LIMB_Y):
        for sx in (1, -1):
            p = limb_pts(sx, y)
            for i in (1, 2): c, d = np.asarray(p[i], float), np.asarray(p[i + 1], float) - np.asarray(p[i], float); d /= np.linalg.norm(d); u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); r = (.072, .058)[i - 1]; L.append(([c + d * r * 1.5 + (u * math.cos(t) + w * math.sin(t)) * r * (.86, .84)[i - 1] + d * .012 * t / 6.3 for t in np.linspace(0, 12.6, 25)], .0042, .0042))
    V, F = flesh.wires(L, 5); parts.append(flesh.part("wire", V, F, flesh.plain("#4B4334", .42, .85, dirt=.7), 99999, share=.8)); V, F = flesh.wires(hooks, 4); parts.append(flesh.part("hooks", V, F, flesh.plain("#5A4B2C", .40, .85, dirt=.6), 99999, share=.7))

    def paper(V, N, cav):
        c = np.repeat(flesh.hexc("#A89A78")[None], len(V), 0) * (.75 + .45 * flesh.noise(V, 22, 6))[:, None]; return np.clip(c, .11, .82), np.full(len(V), .9), np.zeros(len(V)), np.zeros((len(V), 3))
    parts.append(flesh.part("tags", TV2, np.r_[TF, back], paper, 99999, share=1.2))

    spine_b = [f"spine_{k:02d}" for k in range(1, 8)]
    column = spine_b + ["neck_01", "neck_02"] + [f"tail_{k:02d}" for k in range(1, 5)]
    limb_b = [x.name for x in arm.data.bones if x.name.startswith("limb")]
    gb = {"back": column, "blades": column, "ribs": spine_b, "limbs": limb_b, "head": ["skull"], "jawbone": ["jaw"], "teeth": ["skull"], "teeth_low": ["jaw"],
          "tags": spine_b, "hooks": spine_b, "wire": column + limb_b}
    rear = [("spine_05", (-1, 0, 0), 14), ("spine_06", (-1, 0, 0), 16), ("spine_07", (-1, 0, 0), 14), ("neck_01", (1, 0, 0), 16), ("neck_02", (1, 0, 0), 18), ("jaw", (1, 0, 0), 24),
            ("limbA_l_01", (0, 1, 0), -34), ("limbA_r_01", (0, 1, 0), 34), ("tail_02", (-1, 0, 0), -14), ("tail_03", (-1, 0, 0), -14)]
    f = flesh.finish(EID, parts, arm, "Unclassified", group_bones=gb, rigid=("back", "blades", "ribs", "limbs", "head", "jawbone", "teeth", "teeth_low", "tags", "hooks"), rig_type="custom_multilimb", power=6., smooth=1, pose=rear, cage=.0085,
        views=((45, 50), (90, 12), (30, 15, (0, -2.4, 1.6), 3.4), (120, 20, (0, .2, 1.1), 5.), (210, 30), (15, 40, (.9, -1.2, .8), 3.4)),
        notes="Every bone sculpted on its own (crlib/flesh.py) and rigid; one sheet. Rig: root, spine_01..07 (rear->front), neck_01..02, skull + jaw, tail_01..04, eight limbs limb{A..D}_{l,r}_01..04. Rest pose = standing. The museum mount is frame 0 of the clip 'awaken'.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
