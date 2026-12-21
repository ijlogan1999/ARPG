"""Drowned Diver (enemy_drowned_diver) - 2.1 m, humanoid rig + hose chain.

Silhouette: hard-hat diver, brass helmet, swollen canvas suit, lead boots, giant wrench, hose trailing.
Wrong: the hose isn't attached to the helmet - it goes into the back of the neck under the suit and
pulses (Hue bands + bones hose_01..06); the porthole shows dark water and one eye, too close to the glass.
Barnacles on the boots, dented brass.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, humanoid as H, pipeline, rig
from crlib.humanoid import P

EID = "enemy_drowned_diver"


def build():
    core.reset_scene()
    sk = H.Skel(height=1.86, shoulder=1.18, hips=1.15, girth=1.5, arm=1.0, leg=0.97, hand=1.25)
    s = sk.s
    nape = sk["Neck"] + P(0, 0.16, -0.05) * s
    hose_pts = [nape, nape + P(0, 0.2, -0.25), nape + P(0.05, 0.45, -0.7), nape + P(0.12, 0.75, -1.15),
                P(0.2, 1.25, 0.12), P(0.3, 1.8, 0.06), P(0.35, 2.3, 0.05)]
    extra = rig.chain("hose", hose_pts, "UpperChest", zaxis=(1, 0, 0))
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    suit = b.group("suit", "Canvas", voxel=0.016, disp=0.014, disp_scale=0.2, budget=5200)
    H.torso(suit, sk, inflate=0.03, belly=0.04, chest=1.1, z1=sk.z("Neck"))
    for side in ("Left", "Right"):
        H.arm(suit, sk, side, inflate=0.03, r=(0.065, 0.058, 0.055, 0.042), swell=0.012)
        H.leg(suit, sk, side, inflate=0.03, r=(0.09, 0.08, 0.065, 0.07, 0.05))
    gloves = b.group("gloves", "Rubber", voxel=0.009, budget=1800)
    for side in ("Left", "Right"):
        H.hand(gloves, sk, side, scale=1.25, finger_r=0.013)
    brass = b.group("brass", "Brass", voxel=0.012, disp=0.004, disp_scale=0.06, budget=3600)
    hb = sk["Head"]
    core.ellipsoid(brass, hb + P(0, 0, 0.12) * s, (0.2 * s, 0.2 * s, 0.21 * s), segs=24, rings=16)       # helmet bonnet
    core.ellipsoid(brass, sk["Neck"] + P(0, 0, -0.02) * s, (0.31 * s, 0.25 * s, 0.11 * s), segs=24, rings=12)  # corselet
    # porthole rims (front big, two sides)
    for c, n, r in ((hb + P(0, -0.2, 0.12) * s, (0, -1, 0), 0.085), (hb + P(0.19, -0.05, 0.13) * s, (1, -0.2, 0), 0.06),
                    (hb + P(-0.19, -0.05, 0.13) * s, (-1, -0.2, 0), 0.06)):
        n = np.asarray(n, float); n /= np.linalg.norm(n)
        core.tube(brass, [c - n * 0.02, c + n * 0.03 * s], [r * s * 1.12, r * s * 1.05], sides=16, smooth=1)
    for k in range(8):  # corselet bolts / dents feel
        a = 2 * math.pi * k / 8
        core.ellipsoid(brass, sk["Neck"] + P(0.27 * math.cos(a), 0.21 * math.sin(a), 0.0) * s, (0.018 * s,) * 3, segs=6, rings=4)
    glass = b.group("glass", "Glass", remesh=False, budget=0)
    core.cylinder(glass, hb + P(0, -0.205, 0.12) * s, hb + P(0, -0.235, 0.12) * s, 0.083 * s, segs=16)
    for x in (0.19, -0.19):
        sxn = 1 if x > 0 else -1
        core.cylinder(glass, hb + P(x, -0.05, 0.13) * s, hb + P(x + 0.03 * sxn, -0.056, 0.13) * s, 0.055 * s, segs=12)
    eye = b.group("eye", "SkinDrownedPale", remesh=False, budget=0)
    core.ellipsoid(eye, hb + P(0.025, -0.236, 0.14) * s, (0.03 * s, 0.008 * s, 0.022 * s), segs=10, rings=6)
    pupil = b.group("pupil", "EyeDark", remesh=False, budget=0)
    core.ellipsoid(pupil, hb + P(0.025, -0.244, 0.14) * s, (0.011 * s, 0.003 * s, 0.011 * s), segs=8, rings=4)
    lead = b.group("lead", "Iron", voxel=0.012, budget=1600)
    for side in ("Left", "Right"):
        j = sk.j
        a = j[side + "Foot"]
        core.box(lead, P(a[0], a[1] - 0.06 * s, 0.05 * s), (0.15 * s, 0.34 * s, 0.1 * s))
        core.tube(lead, [P(a[0], a[1], 0.08 * s), P(a[0], a[1], 0.2 * s)], [0.08 * s, 0.075 * s], sides=12, smooth=1)
    hz = sk.z("Hips")
    for k in range(6):  # weight belt blocks
        a = 2 * math.pi * (k + 0.5) / 6
        core.box(lead, P(0.27 * math.cos(a) * s, 0.22 * math.sin(a) * s, hz + 0.08 * s), (0.11 * s, 0.07 * s, 0.1 * s),
                 rot=(0, 0, math.degrees(a) + 90))
    barn = b.group("barnacles", "Barnacle", voxel=0.006, budget=900)
    rng = np.random.default_rng(5)
    for side in ("Left", "Right"):
        a = sk[side + "Foot"]
        for i in range(6):
            c = P(a[0], a[1] - 0.06 * s, 0.06 * s) + (rng.random(3) - 0.5) * P(0.16, 0.34, 0.1) * s
            r = (0.02 + 0.02 * rng.random()) * s
            core.ellipsoid(barn, c, (r, r, r * 0.8), segs=8, rings=6)
    for i in range(5):
        c = sk["Neck"] + P(rng.random() * 0.4 - 0.2, rng.random() * 0.3 - 0.15, 0.04) * s
        core.ellipsoid(barn, c, (0.022 * s, 0.022 * s, 0.016 * s), segs=8, rings=6)
    hose = b.group("hose", "Rubber", voxel=0.008, budget=1400)
    core.tube(hose, hose_pts, [0.035 * s] * len(hose_pts), sides=10, smooth=4)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    pts = core.catmull(hose_pts, 4)
    for k in (3, 7, 11, 15, 19):
        p0, p1 = pts[k], pts[k + 1]
        core.tube(hue, [p0, p0 + (p1 - p0) * 0.35], [0.039 * s, 0.039 * s], sides=10, smooth=1)
    # giant wrench (monkey wrench), handle through the right fist
    wr = b.group("wrench", "Iron", remesh=False, budget=0)
    g = sk["RightHand"] + P(-0.06, 0, -0.01) * s
    core.box(wr, g + P(0, -0.35, 0) * s, (0.05 * s, 0.95 * s, 0.035 * s))
    core.box(wr, g + P(0, -0.86, 0) * s, (0.08 * s, 0.1 * s, 0.24 * s))
    core.box(wr, g + P(0, -0.86, 0.13) * s, (0.08 * s, 0.17 * s, 0.07 * s))
    core.box(wr, g + P(0, -0.86, -0.12) * s, (0.08 * s, 0.17 * s, 0.06 * s))
    hose_bones = [sp.name for sp in extra]
    gb = {"suit": H.TORSO + ["Neck"] + H.ARMS + H.LEGS, "gloves": None, "brass": ["Head", "Neck", "UpperChest"],
          "glass": ["Head"], "eye": ["Head"], "pupil": ["Head"], "lead": H.LEGS + ["Hips"],
          "barnacles": H.LEGS + ["UpperChest", "Neck"], "hose": hose_bones + ["UpperChest"], "hue": hose_bones,
          "wrench": ["RightHand"]}
    gb["gloves"] = H.ARMS + H.bones_matching(arm, "Hand", "Thumb", "Index", "Middle", "Ring", "Little")
    pose = H.std_pose(arms_down=70, elbow=30, fwd=10, extra=[
        ("RightUpperArm", (0, 0, 1), 15), ("Spine", (1, 0, 0), 6), ("LeftUpperLeg", (1, 0, 0), -12),
        ("LeftLowerLeg", (1, 0, 0), 10), ("RightUpperLeg", (1, 0, 0), 6)])
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("glass", "eye", "pupil", "wrench", "brass"),
        bone_radius={"Head": 0.08}, pose=pose,
        notes="Humanoid rig + non-mapped hose_01..06 chain from UpperChest (the hose enters the back of the neck, "
              "not the helmet; Hue bands on it pulse via M_Hue). Helmet+corselet rigid to Head (porthole glass "
              "M_Cr_Glass dark water; one pale eye pressed to the glass). Wrench rigid to RightHand. "
              "Faceplate light (alert_faceplate_light) socket: Head.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
