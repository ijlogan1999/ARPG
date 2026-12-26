"""The Colour That Walks (enemy_unseen_colour_that_walks) - 3.0 m, custom rig (Unseen).

A tall starved figure that something has poured out of light: six arms, no face, no feet. Below the ribs it runs out into
strands that never touch the ground. The light moves through it from green to violet; where it is thickest it is dark.
It has no curtain round it: the light is in it.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, flesh
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_unseen_colour_that_walks"


def figure(arms):
    b = flesh.Vol((-1.06, -.46, .02), (1.06, .34, 2.92), .0095)
    b.tube([P(0, .01, 1.16), P(0, 0, 1.34), P(0, -.01, 1.55), P(0, 0, 1.80), P(0, .01, 2.05), P(0, .01, 2.24), P(0, 0, 2.36)], [(.060, .055), (.078, .062), (.088, .070), (.122, .092), (.140, .098), (.112, .072), (.044, .044)], k=.04)
    b.tube([P(0, .01, 2.28), P(0, -.005, 2.44), P(0, -.02, 2.52)], [(.042, .044), (.034, .036), (.040, .042)], k=.03); b.ball(P(0, -.015, 2.655), (.074, .098, .140), .03); b.ball(P(0, -.125, 2.625), (.050, .060, .098), .030, cut=True)  # where a face would be: a hollow
    b.ridge([P(0, .10, 1.3), P(0, .10, 1.7), P(0, .105, 2.1), P(0, .06, 2.32)], .016, .014)
    for s in (1, -1):
        for k in range(8): z = 2.10 - k * .072; b.ridge([P(.01 * s, .10, z + .03), P(.115 * s, .05, z + .01), P(.120 * s, -.045, z - .03), P(.030 * s, -.098, z - .012 - .01 * k)], .014, .013)
        b.ridge([P(.01 * s, -.075, 2.245), P(.12 * s, -.045, 2.27)], .018, .018)
    r = np.random.default_rng(8)
    for k in range(30):  # what should have been legs
        a = k * 2.4; q = .055 * math.sqrt((k + .5) / 30) + .006; z1 = r.uniform(.05, .55); w = r.uniform(.05, .30); b.tube([P(q * math.cos(a), q * math.sin(a), 1.30), P(q * 1.4 * math.cos(a), q * 1.4 * math.sin(a), 1.02), P((q + w * .5) * math.cos(a + .5), (q + w * .5) * math.sin(a + .5), .75), P((q + w) * math.cos(a + 1.0), (q + w) * math.sin(a + 1.0), .5 + z1 * .3), P((q + w * .8) * math.cos(a + 1.5), (q + w * .8) * math.sin(a + 1.5), z1)], [.032, .026, .019, .014, .0075], k=.018)
    for n, p in arms.items():
        s = 1 if n.endswith("l") else -1; b.ball(p[0] + P(.02 * s, 0, 0), (.055, .046, .048), .04); b.tube([p[0], (p[0] + p[1]) / 2, p[1]], [.038, .031, .023], k=.02); b.ball(p[1], (.028, .028, .028), .02); b.tube([p[1], (p[1] * 2 + p[2]) / 3, p[2]], [.024, .028, .017], k=.014); b.ball(p[2], (.021, .021, .021), .014); d = p[3] - p[2]; L = np.linalg.norm(d); d = d / L; palm = p[2] + d * L * .34; b.tube([p[2], palm], [(.016, .013), (.020, .030)], k=.012); u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(d, u)
        for f in range(5):
            t = (f - 2) * .5; sp = v * t * .034 + (u * .02 if f == 0 else 0); l = L * (.62 - .07 * abs(f - 2.4)); e = palm + sp * .55; b.tube([e, e + d * l * .36 + sp * 1.1 + u * .010, e + d * l * .74 + sp * 1.7 - u * .004, e + d * l + sp * 1.8 - u * .035], [.0125, .0108, .0100, .0045], k=.007)
    return b.mesh()


def light(V, N, cav):
    n = len(V); z = V[:, 2] / 3; w = z * 1.15 + .42 * (flesh.noise(V, 1.7, 3) - .5) + .07 * np.arctan2(V[:, 0], -V[:, 1]); t = .5 + .5 * np.sin(w * 8.4 - 1.6); g = flesh.mix(np.repeat(flesh.hexc("#B8FF2E")[None], n, 0), flesh.hexc("#7B3CFF"), np.clip(t * 1.5 - .1, 0, 1)); g = flesh.mix(g, flesh.hexc("#E040FF"), np.clip(t * 3 - 2.1, 0, 1))
    vein = np.exp(-(flesh.cells(V * (1, 1, .55), 13, 5) / .10) ** 2); flow = np.clip((flesh.noise(V * (1, 1, .30), 15, 6) - .40) * 3.2, 0, 1); k = np.clip(.42 + .55 * flow - .40 * vein + .22 * np.clip(cav * .5, 0, 1), .04, 1); hollow = np.exp(-(np.linalg.norm((V - P(0, -.085, 2.625)) / (.055, .05, .10), axis=1) / .95) ** 4); k = k * (1 - .97 * hollow) * np.clip(1 + .45 * cav, .12, 1.4)
    return flesh.mix(np.repeat(flesh.hexc("#25242B")[None], n, 0), g, .35 * k), np.full(n, .85), np.zeros(n), g * (.80 * np.sqrt(k))[:, None]


def build():
    core.reset_scene(); sp = [P(0, 0, 0.35), P(0, 0, 1.0), P(0, 0, 1.55), P(0, 0, 2.05), P(0, 0, 2.4)]
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1)), BoneSpec("column", (0, 0, 0.05), (0, 0, 1.5), "root", True, (0, -1, 0))]
    B += rig.chain("spine", sp, "root", zaxis=(0, -1, 0)); B.append(BoneSpec("head", sp[-1], sp[-1] + P(0, 0, 0.35), "spine_04", True, (0, -1, 0))); arms = {}
    for li, (z, reach, droop) in enumerate(((2.25, 0.95, -0.5), (1.85, 0.85, -0.25), (1.45, 0.75, 0.15))):
        for side, sx in (("l", 1), ("r", -1)):
            pts = [P(0.08 * sx, 0, z), P(0.35 * sx, -0.05, z + 0.05 * droop), P(0.62 * sx, -0.12, z + 0.35 * droop), P(reach * sx, -0.2, z + 0.8 * droop)]; nm = f"arm{'ABC'[li]}_{side}"; B += rig.chain(nm, pts, "spine_04" if li == 0 else "spine_03" if li == 1 else "spine_02", zaxis=(0, -1, 0)); arms[nm] = pts
    arm = rig.make_armature(B); parts = [flesh.part("figure", *figure(arms), light, 13000)]
    gb = {"figure": ["spine_01", "spine_02", "spine_03", "spine_04", "head"] + [x.name for x in arm.data.bones if x.name.startswith("arm")]}
    pose = [("armA_l_01", (0, 1, 0), 15), ("armB_r_01", (0, 1, 0), 10), ("armC_l_02", (1, 0, 0), -30), ("head", (0, 1, 0), 12)]
    f = flesh.finish(EID, parts, arm, "Colour", group_bones=gb, rig_type="custom", power=5., smooth=3, pose=pose, cage=.008, views=((45, 50), (0, 5), (25, 10, (0, 0, 2.2), 3.0), (150, 20)),
        notes="Custom rig: root, column (no longer used), spine_01..04, head, six arms arm{A,B,C}_{l,r}_01..03. The figure carries its light in its own sheet.")
    flesh.save(EID, [f])


if __name__ == "__main__": build()
