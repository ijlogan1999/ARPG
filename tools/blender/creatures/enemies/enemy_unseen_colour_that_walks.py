"""The Colour That Walks (enemy_unseen_colour_that_walks) - 3.0 m, custom rig (Unseen).

Silhouette: a 3 m column of coloured light with a suggestion of a figure inside, too many arms.
Wrong: pure Hue; its light falls on the wrong things (VFX/lighting). Mesh = translucent veil column
(M_Cr_HueVeil, transparent additive, ignores fog) around a thin figure in M_Hue with three pairs of
arms (rule 1 wrong count) and no feet - it tapers to a point above the ground.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, pipeline
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_unseen_colour_that_walks"


def build():
    core.reset_scene()
    sp = [P(0, 0, 0.35), P(0, 0, 1.0), P(0, 0, 1.55), P(0, 0, 2.05), P(0, 0, 2.4)]
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1)),
         BoneSpec("column", (0, 0, 0.05), (0, 0, 1.5), "root", True, (0, -1, 0))]
    B += rig.chain("spine", sp, "root", zaxis=(0, -1, 0))
    B.append(BoneSpec("head", sp[-1], sp[-1] + P(0, 0, 0.35), "spine_04", True, (0, -1, 0)))
    arms = {}
    for li, (z, reach, droop) in enumerate(((2.25, 0.95, -0.5), (1.85, 0.85, -0.25), (1.45, 0.75, 0.15))):
        for side, sx in (("l", 1), ("r", -1)):
            pts = [P(0.08 * sx, 0, z), P(0.35 * sx, -0.05, z + 0.05 * droop), P(0.62 * sx, -0.12, z + 0.35 * droop),
                   P(reach * sx, -0.2, z + 0.8 * droop)]
            nm = f"arm{'ABC'[li]}_{side}"
            par = "spine_04" if li == 0 else ("spine_03" if li == 1 else "spine_02")
            B += rig.chain(nm, pts, par, zaxis=(0, -1, 0))
            arms[nm] = pts
    arm = rig.make_armature(B)
    b = core.Builder()
    veil = b.group("veil", "HueVeil", voxel=0.03, disp=0.05, disp_scale=0.5, budget=2500)
    core.tube(veil, [P(0, 0, 0.0), P(0, 0, 0.8), P(0, 0, 1.8), P(0, 0, 2.7), P(0, 0, 3.0)],
              [0.62, 0.58, 0.66, 0.55, 0.25], sides=24, smooth=3)
    fig = b.group("figure", "Hue", voxel=0.012, disp=0.008, disp_scale=0.15, budget=6000)
    core.tube(fig, [P(0, 0, 0.25), P(0, 0, 0.7), P(0, -0.01, 1.2), P(0, 0, 1.75), P(0, 0.01, 2.25), P(0, 0, 2.45)],
              [0.01, 0.06, 0.09, (0.14, 0.09), (0.15, 0.09), 0.05], sides=14, xref=(1, 0, 0), smooth=3)
    core.ellipsoid(fig, P(0, -0.01, 2.62), (0.085, 0.1, 0.15), segs=14, rings=10)
    for nm, pts in arms.items():
        core.tube(fig, [pts[0]] + pts[1:], [0.04, 0.032, 0.024, 0.01], sides=8, smooth=3)
        tip = pts[-1]; d = (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2])
        for f in range(4):  # long fingers
            a = math.radians(-30 + 20 * f)
            fd = d + P(0, math.sin(a) * 0.6, math.cos(a) * 0.3 - 0.2)
            core.tube(fig, [tip, tip + fd * 0.12, tip + fd * 0.24], [0.009, 0.006, 0.002], sides=5, smooth=2)
    spine_b = ["spine_01", "spine_02", "spine_03", "spine_04", "head"]
    arm_b = [bn.name for bn in arm.data.bones if bn.name.startswith("arm")]
    gb = {"veil": ["column", "spine_01", "spine_02"], "figure": spine_b + arm_b}
    pose = [("armA_l_01", (0, 1, 0), 15), ("armB_r_01", (0, 1, 0), 10), ("armC_l_02", (1, 0, 0), -30),
            ("head", (0, 1, 0), 12)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, pose=pose, rig_type="custom", lod_ratio=0.5,
        notes="Custom rig: root, column (veil), spine_01..04, head, arms arm{A,B,C}_{l,r}_01..03 (six arms). "
              "Veil M_Cr_HueVeil must render transparent/additive after fog; figure is M_Hue. The 'light falls on "
              "the wrong things' effect, greyed-grass decal and Reduce-flashing behaviour are VFX/lighting.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
