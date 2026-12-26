"""The Colour That Walks (enemy_unseen_colour_that_walks) - 3.0 m, custom rig (Unseen).

A tall starved figure: six arms, no feet, and the face of whoever it was, asleep. Below the ribs it runs out into
strands that never touch the ground. It has been opened from the breastbone to the belly, and the light is at the bottom of that
one wound; everything else is dark.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, flesh
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_unseen_colour_that_walks"


def wx(z): return .012 * np.sin((np.asarray(z) - 1.5) * 9)  # the wound wanders


def front(z): return np.interp(z, [1.16, 1.34, 1.55, 1.80, 2.05, 2.24, 2.36], [.045, .062, .080, .092, .097, .072, .044])


def deep(V):
    """1 at the bottom of the wound, 0 on the skin."""
    z = V[:, 2]; return np.clip((V[:, 1] + front(z) - .018) / .022, 0, 1) * (V[:, 1] < .02) * np.clip((.040 - np.abs(V[:, 0] - wx(z))) / .010, 0, 1) * np.clip((z - 1.44) / .05, 0, 1) * np.clip((2.20 - z) / .04, 0, 1)


def figure(arms):
    b = flesh.Vol((-1.06, -.46, .02), (1.06, .34, 2.92), .0095)
    b.tube([P(0, .01, 1.16), P(0, 0, 1.34), P(0, -.01, 1.55), P(0, 0, 1.80), P(0, .01, 2.05), P(0, .01, 2.24), P(0, 0, 2.36)], [(.060, .055), (.078, .062), (.088, .070), (.122, .092), (.140, .098), (.112, .072), (.044, .044)], k=.04)
    b.tube([P(0, .01, 2.28), P(0, -.005, 2.44), P(0, -.02, 2.52)], [(.042, .044), (.034, .036), (.040, .042)], k=.03); b.ball(P(0, .026, 2.668), (.074, .086, .116), .03); b.ball(P(.082, .010, 2.625), (.009, .020, .032), .008); b.ball(P(.090, .004, 2.627), (.006, .010, .018), .005, cut=True)  # one ear is left
    b.ridge([P(0, .10, 1.3), P(0, .10, 1.7), P(0, .105, 2.1), P(0, .06, 2.32)], .016, .014)
    for s in (1, -1):
        for k in range(8): z = 2.10 - k * .072; b.ridge([P(.01 * s, .10, z + .03), P(.115 * s, .05, z + .01), P(.120 * s, -.045, z - .03), P(.030 * s, -.098, z - .012 - .01 * k)], .014, .013)
        b.ridge([P(.01 * s, -.075, 2.245), P(.12 * s, -.045, 2.27)], .018, .018)
    r = np.random.default_rng(8)
    for k in range(30):  # what should have been legs
        a = k * 2.4; q = .055 * math.sqrt((k + .5) / 30) + .006; z1 = r.uniform(.05, .55); w = r.uniform(.05, .30); b.tube([P(q * math.cos(a), q * math.sin(a), 1.30), P(q * 1.4 * math.cos(a), q * 1.4 * math.sin(a), 1.02), P((q + w * .5) * math.cos(a + .5), (q + w * .5) * math.sin(a + .5), .75), P((q + w) * math.cos(a + 1.0), (q + w) * math.sin(a + 1.0), .5 + z1 * .3), P((q + w * .8) * math.cos(a + 1.5), (q + w * .8) * math.sin(a + 1.5), z1)], [.032, .026, .019, .014, .0075], k=.018)
    fat = {"armA_l": 1.75, "armA_r": .85, "armB_l": .70, "armB_r": 1.30, "armC_l": 1.05, "armC_r": .62}
    for n, p in arms.items():
        q = fat[n]; s = 1 if n.endswith("l") else -1; b.ball(p[0] + P(.02 * s, 0, 0), np.array((.055, .046, .048)) * q ** .7, .05); b.tube([p[0], (p[0] + p[1]) / 2, p[1]], [.038 * q, .031 * q, .023 * q], k=.02); b.ball(p[1], .028 * q, .02); b.tube([p[1], (p[1] * 2 + p[2]) / 3, p[2]], [.024 * q, .030 * q, .017 * q ** .6], k=.014); b.ball(p[2], .021 * q ** .6, .014); d = p[3] - p[2]; L = np.linalg.norm(d); d = d / L; palm = p[2] + d * L * .34; b.tube([p[2], palm], [(.016, .013), (.020, .030)], k=.012); u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
        for f in range({"armA_l": 7, "armC_r": 3, "armB_l": 4}.get(n, 5)):
            t = (f - 2) * (.36 if n == "armA_l" else .5); sp = v * t * .034 + (u * .02 if f == 0 else 0); l = L * (.62 - .07 * abs(f - 2.4)) * {"armA_l": 1.35, "armC_r": .6, "armB_r": 1.15}.get(n, 1); e = palm + sp * .55; b.tube([e, e + d * l * .36 + sp * 1.1 + u * .010, e + d * l * .74 + sp * 1.7 - u * .004, e + d * l + sp * 1.8 - u * .035], [.0125, .0108, .0100, .0045], k=.007)
    # shoulders for every pair: blade, collar bone and the skin pulled tight between arm and body
    for n, p in arms.items():
        s = 1 if n.endswith("l") else -1; a = p[0]; q = fat[n] ** .5; z = a[2]
        b.tube([P(.050 * s, .085, z + .085), P(.088 * s, .090, z + .010), P(.066 * s, .086, z - .105)], [(.030 * q, .012), (.036 * q, .016), (.010, .008)], k=.020); b.ridge([P(.030 * s, .095, z + .045), P(.085 * s, .085, z + .055), a + P(.050 * s, .020, .036)], .012, .016)
        for u, v, h in ((.09, -.070, .012), (-.02, -.085, .014), (-.10, -.075, .012), (-.16, -.06, .009)): b.ridge([P(.030 * s, -front(z + u) - v * .1, z + u), P(.085 * s, -front(z + u) * .72, z + u * .55), a + (p[1] - a) * .55 + P(0, -.020, .004)], .010, h)
        b.tube([a - P(.03 * s, 0, 0), a + P(.045 * s, -.004, .010), a + (p[1] - a) * .42], [.050 * q, .047 * q, .030 * fat[n]], k=.045); m = a + (p[1] - a) * .62; b.lump(m + P(0, -.018, .010), (.07, .03, .03), .010 * q)
    zz = np.linspace(2.19, 1.46, 9); b.tube([P(float(wx(z)), -float(front(z)) - .004, z) for z in zz], [(.003, .02), (.016, .045), (.023, .052), (.020, .054), (.027, .054), (.022, .050), (.025, .046), (.014, .040), (.003, .02)], k=.008, cut=True, n=33)
    for s in (1, -1): b.ridge([P(float(wx(z)) + s * w, -float(front(z)) * .97, z) for z, w in zip(zz, (.010, .030, .040, .037, .045, .040, .042, .030, .010))], .012, .017, n=40)  # its edges have thickened and curled out
    for k in range(6): z = 2.10 - k * .105; b.tube([P(-.05, -.030, z), P(float(wx(z)), -float(front(z)) + .021 + .006 * (k % 2), z - .015), P(.05, -.030, z - .005)], [.008, .0065, .008], k=.006)  # ribs across it
    return b.mesh()


def visage(arms_dark=True):
    """The face, asleep, half drawn back into the head."""
    V, F, e, E = flesh.face("npc_townsfolk_female"); O = P(0, -.108, 2.655); k = np.clip((e - .58) / .42, 0, 1); S = (.96, 1., 1.22); X = V * S + O; X[:, 1] += .095 * k ** 2; gone = np.clip((-X[:, 0] - .012 + .03 * (flesh.noise(X, 14, 3) - .5)) / .045, 0, 1); X[:, 1] = X[:, 1] * (1 - .55 * gone) + (-.060 + 6 * X[:, 0] ** 2) * .55 * gone; return X, F, E * S + O


def light(V, N, cav):
    n = len(V); z = V[:, 2] / 3; w = z * 1.15 + .42 * (flesh.noise(V, 1.7, 3) - .5) + .07 * np.arctan2(V[:, 0], -V[:, 1]); t = .5 + .5 * np.sin(w * 8.4 - 1.6); g = flesh.mix(np.repeat(flesh.hexc("#B8FF2E")[None], n, 0), flesh.hexc("#7B3CFF"), np.clip(t * 1.5 - .1, 0, 1)); g = flesh.mix(g, flesh.hexc("#E040FF"), np.clip(t * 3 - 2.1, 0, 1))
    d = deep(V); lip = np.exp(-((np.abs(V[:, 0] - wx(V[:, 2])) - .036) / .012) ** 2) * (V[:, 1] < -.03) * np.clip((V[:, 2] - 1.42) / .05, 0, 1) * np.clip((2.24 - V[:, 2]) / .05, 0, 1) * (1 - d)
    vein = np.exp(-(np.abs(flesh.noise(V * (1, 1, .42), 9, 5, 3) - .5) / .010) ** 2) * np.exp(-((V[:, 0] - wx(V[:, 2])) / .075) ** 2) * (V[:, 1] < 0) * np.clip((V[:, 2] - 1.35) / .1, 0, 1) * np.clip((2.32 - V[:, 2]) / .1, 0, 1); ends = np.clip((.62 - V[:, 2]) / .45, 0, 1) * np.clip((flesh.noise(V * (1, 1, .3), 14, 7) - .45) * 4, 0, 1)
    k = np.clip(d ** 2 * np.clip((.034 - np.abs(V[:, 0] - wx(V[:, 2]))) / .026, 0, 1) * (.12 + 1.5 * np.clip(flesh.noise(V * (1, 1, .5), 30, 8) - .28, 0, 1) * np.exp(-((V[:, 2] - 1.86) / .26) ** 2) + .25 * np.clip(1 - cav, 0, 1) * .4), 0, 1); far = np.clip(np.abs(V[:, 2] - 1.86) / .20 - .35, 0, 1) * (V[:, 2] > 1.3); g = flesh.mix(np.repeat(flesh.hexc('#B8FF2E')[None], n, 0), flesh.hexc('#8A3CFF'), np.maximum(far, V[:, 2] < 1.3)); k = k + .10 * vein * (1 - d) + .16 * ends
    base = flesh.mix(np.repeat(flesh.hexc("#2A272C")[None], n, 0), flesh.hexc("#4A4048"), flesh.noise(V, 8, 11)); base = flesh.mix(base, flesh.hexc("#5A4A4C"), .5 * np.clip((flesh.noise(V, 3.5, 14) - .5) * 5, 0, 1)); base = flesh.mix(base, flesh.hexc("#3E2A33"), .8 * lip); base = base * np.clip(1 + .14 * cav, .55, 1.35)[:, None]
    return np.clip(flesh.mix(base, g, np.clip(.6 * k, 0, .6)), .09, .85), .40 + .30 * flesh.noise(V, 12, 13) - .15 * lip, np.zeros(n), g * np.clip(k, 0, 1)[:, None]


def pores(V, N): return (.0030 * (flesh.noise(V * (1, 1, .5), 34, 5) - .5) - .0016 * np.exp(-(flesh.cells(V * (1, 1, .6), 30., 3) / .09) ** 2)) * (1 - deep(V))


def build():
    core.reset_scene(); sp = [P(0, 0, 0.35), P(0, 0, 1.0), P(0, 0, 1.55), P(0, 0, 2.05), P(0, 0, 2.4)]
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1)), BoneSpec("column", (0, 0, 0.05), (0, 0, 1.5), "root", True, (0, -1, 0))]
    B += rig.chain("spine", sp, "root", zaxis=(0, -1, 0)); B.append(BoneSpec("head", sp[-1], sp[-1] + P(0, 0, 0.35), "spine_04", True, (0, -1, 0))); arms = {}
    for li, (z, reach, droop) in enumerate(((2.25, 0.95, -0.5), (1.85, 0.85, -0.25), (1.45, 0.75, 0.15))):
        for side, sx in (("l", 1), ("r", -1)):
            pts = [P(0.08 * sx, 0, z), P(0.35 * sx, -0.05, z + 0.05 * droop), P(0.62 * sx, -0.12, z + 0.35 * droop), P(reach * sx, -0.2, z + 0.8 * droop)]; nm = f"arm{'ABC'[li]}_{side}"; B += rig.chain(nm, pts, "spine_04" if li == 0 else "spine_03" if li == 1 else "spine_02", zaxis=(0, -1, 0)); arms[nm] = pts
    arm = rig.make_armature(B); parts = [flesh.part("figure", *figure(arms), light, 13000, pores)]; Vf, Ff, eyes = visage()
    near = np.min([np.linalg.norm((Vf - x) * (.75, .8, 1.5), axis=1) for x in eyes], 0)
    def fc(V, N, cav): c, ro, m, g = light(V, N, cav); c = flesh.mix(c, flesh.hexc("#1F1A1F"), .7 * np.exp(-(near / .017) ** 2)); lip = np.exp(-((V[:, 2] - 2.655 + .052) / .009) ** 2 - (V[:, 0] / .024) ** 2); return flesh.mix(c, flesh.hexc("#5A3A42"), .6 * lip), ro, m, g
    parts.append(flesh.part("visage", Vf, Ff, fc, 2200, lambda V, N: .0010 * (flesh.noise(V, 80, 5) - .5), share=1.6)); x = eyes[np.argmax(eyes[:, 0])]
    b = flesh.Vol(x - .04, x + .04, .0018); b.ball(x + P(0, .001, 0), (.0155, .0135, .0150), .002); b.ridge([x + P(-.014, -.009, -.005), x + P(0, -.013, -.008), x + P(.014, -.009, -.004)], .0022, -.003); parts.append(flesh.part("lid", *b.mesh(), lambda V, N, cav: (np.clip(np.repeat(flesh.hexc("#4E434A")[None], len(V), 0) * np.clip(1 + .22 * cav, .45, 1.2)[:, None], .09, .85), np.full(len(V), .45), np.zeros(len(V)), np.zeros((len(V), 3))), 220))
    gb = {"visage": ["head"], "lid": ["head"], "figure": ["spine_01", "spine_02", "spine_03", "spine_04", "head"] + [x.name for x in arm.data.bones if x.name.startswith("arm")]}
    pose = [("armA_l_01", (0, 1, 0), 15), ("armB_r_01", (0, 1, 0), 10), ("armC_l_02", (1, 0, 0), -30), ("head", (0, 1, 0), 12)]
    f = flesh.finish(EID, parts, arm, "Colour", group_bones=gb, rigid=("visage", "lid"), rig_type="custom", power=5., smooth=3, pose=pose, cage=.008, views=((45, 50), (0, 5), (25, 10, (0, 0, 2.2), 3.0), (150, 20)),
        notes="Custom rig: root, column (no longer used), spine_01..04, head, six arms arm{A,B,C}_{l,r}_01..03. The figure carries its light in its own sheet.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
