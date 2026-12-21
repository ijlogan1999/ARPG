"""Hue-Touched Scarecrow (enemy_hue_scarecrow) - 2.3 m, humanoid rig (stilt-scaled proportions).

Silhouette: too-tall scarecrow, burlap head, coat hung on a crossbar, sickle, long pole on its back.
Wrong: its stuffing is grey crop that glows the Hue (tufts at cuffs/neck/tears in M_Hue); the
painted face changes every time it comes back on screen (texture swap on the `face` slot, model
gives the slot); straw hands with real human fingernails pushed through.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, humanoid as H, pipeline
from crlib.humanoid import P

EID = "enemy_hue_scarecrow"


def tufts(bm, center, direction, n, length, spread, rng, r=0.012):
    d0 = np.asarray(direction, float); d0 /= np.linalg.norm(d0)
    for i in range(n):
        d = d0 + (rng.random(3) - 0.5) * spread
        d /= np.linalg.norm(d)
        c = np.asarray(center) + (rng.random(3) - 0.5) * 0.04
        L = length * (0.6 + 0.6 * rng.random())
        core.tube(bm, [c, c + d * L * 0.5, c + d * L], [r, r * 0.6, r * 0.1], sides=4, smooth=1)


def build():
    core.reset_scene()
    rng = np.random.default_rng(23)
    sk = H.Skel(height=2.30, shoulder=1.05, hips=0.85, girth=0.68, arm=1.14, leg=1.22, neck=1.1, hand=1.15, head=1.08)
    s = sk.s
    arm = H.build_armature(sk)
    b = core.Builder()
    head = b.group("burlap", "Burlap", voxel=0.012, disp=0.012, disp_scale=0.08, budget=1600)
    hb = sk["Head"]
    hs = s * sk.head_scale
    core.ellipsoid(head, hb + P(0, -0.005, 0.11) * hs, (0.095 * hs, 0.1 * hs, 0.125 * hs), segs=16, rings=12)
    core.tube(head, [hb + P(0, 0, -0.08) * hs, hb + P(0, 0, 0.02) * hs], [0.05 * hs, 0.06 * hs], sides=10, smooth=1)  # gathered neck
    face = b.group("face", "EyeDark", remesh=False, budget=0)
    core.ellipsoid(face, hb + P(0.038, -0.098, 0.135) * hs, (0.02 * hs, 0.006 * hs, 0.014 * hs), rot=(0, 10, 0), segs=8, rings=4)
    core.ellipsoid(face, hb + P(-0.04, -0.096, 0.125) * hs, (0.014 * hs, 0.006 * hs, 0.02 * hs), rot=(0, -20, 0), segs=8, rings=4)
    mouth = [hb + P(x, -0.1 + 0.02 * x * x * 40, 0.06 + 0.02 * math.sin(x * 60)) * hs for x in np.linspace(-0.045, 0.045, 6)]
    core.tube(face, mouth, [0.004 * hs] * 6, sides=4, smooth=2)
    rope = b.group("rope", "Rope", remesh=False, budget=0)
    core.tube(rope, [hb + P(0.06 * math.cos(a), 0.06 * math.sin(a), -0.04) * hs for a in np.linspace(0, 2 * math.pi, 13)],
              [0.009 * hs] * 13, sides=5, smooth=1, cap0=False, cap1=False)
    coat = b.group("coat", "ClothCoatFarm", voxel=0.014, disp=0.018, disp_scale=0.2, budget=4200)
    H.torso(coat, sk, inflate=0.05, w=1.25, d=1.1, z1=sk.z("Neck"))
    for side in ("Left", "Right"):
        H.arm(coat, sk, side, inflate=0.03, r=(0.06, 0.05, 0.05, 0.05), cuff=0.02)
    hz = sk.z("Hips")
    H.skirt(coat, sk, hz + 0.05 * s, 0.62 * s, (0.2 * s, 0.15 * s), (0.27 * s, 0.22 * s), flare_back=0.05)
    trousers = b.group("trousers", "AshCloth", voxel=0.012, disp=0.01, budget=1800)
    for side in ("Left", "Right"):
        H.leg(trousers, sk, side, inflate=0.012, r=(0.075, 0.06, 0.048, 0.05, 0.04))
    boots = b.group("boots", "Leather", voxel=0.01, budget=700)
    for side in ("Left", "Right"):
        H.foot(boots, sk, side, scale=0.95, boot_h=0.12)
    straw = b.group("straw", "Straw", remesh=False, budget=0)
    hue = b.group("hue_straw", "Hue", remesh=False, budget=0)
    for side, sx in (("Left", 1), ("Right", -1)):
        H.hand(straw, sk, side, scale=1.1, finger_r=0.012, extra_joint=True)
        tufts(straw, sk[side + "Hand"] + P(-0.03 * sx, 0, 0) * s, (sx, 0, 0), 8, 0.07 * s, 0.8, rng)
        tufts(hue, sk[side + "Hand"] + P(-0.04 * sx, 0, 0.01) * s, (sx, 0, 0.3), 3, 0.06 * s, 0.6, rng, r=0.008)
        tufts(straw, sk[side + "Foot"] + P(0, 0, 0.12) * s, (0, 0, 1), 5, 0.08 * s, 1.2, rng)
    tufts(straw, sk["Neck"], (0, 0, 1), 10, 0.1 * s, 1.4, rng)
    tufts(hue, sk["Neck"] + P(0, -0.03, 0) * s, (0, -0.4, 1), 5, 0.09 * s, 1.0, rng, r=0.009)
    # tear in the chest with glowing stuffing
    tufts(hue, sk["Chest"] + P(0.06, -0.16, 0.05) * s, (0.2, -1, 0.2), 9, 0.08 * s, 1.0, rng, r=0.012)
    tufts(straw, sk["Chest"] + P(0.06, -0.16, 0.05) * s, (0.2, -1, -0.2), 6, 0.07 * s, 1.0, rng)
    for x in np.linspace(-0.2, 0.2, 7):  # hem
        tufts(straw, P(x * s, -0.05 * s, 0.6 * s), (0, 0, -1), 2, 0.09 * s, 0.8, rng)
    nails = b.group("nails", "Teeth", remesh=False, budget=0)
    for side in ("Left", "Right"):
        for f in ("Index", "Middle", "Ring", "Little", "Thumb"):
            pts = sk[side + f]
            tip = pts[-1]
            core.ellipsoid(nails, tip + P(0, 0, 0.008) * s, (0.009 * s, 0.007 * s, 0.002 * s), segs=6, rings=4)
    wood = b.group("wood", "Wood", remesh=False, budget=0)
    uc = sk["UpperChest"]
    core.cylinder(wood, uc + P(-0.62, 0.06, 0.02) * s, uc + P(0.62, 0.06, 0.02) * s, 0.028 * s, segs=8)   # crossbar
    core.cylinder(wood, P(0, 0.16 * s, 0.75 * s), uc + P(0, 0.12, 0.5) * s, 0.04 * s, segs=8)            # long pole on back
    # sickle in right hand (handle through the fist, blade curving forward/out)
    g = sk["RightHand"] + P(-0.05, 0, -0.01) * s
    core.cylinder(wood, g + P(0, 0.1, 0), g + P(0, -0.18, 0), 0.016 * s, segs=8)
    blade = b.group("sickle", "Iron", remesh=False, budget=0)
    c = g + P(0, -0.18, 0) * s
    pts = [c + P(-0.22 * math.sin(a) * s, -0.2 * (1 - math.cos(a)) * s - 0.01, 0) for a in np.linspace(0, 2.4, 9)]
    core.tube(blade, pts, [(0.004, 0.022 * (1 - 0.08 * k)) for k in range(9)], sides=4, smooth=2, xref=(0, 0, 1))
    gb = {"burlap": ["Head", "Neck"], "face": ["Head"], "rope": ["Head", "Neck"],
          "coat": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS, "trousers": ["Hips"] + H.LEGS, "boots": H.LEGS,
          "nails": H.bones_matching(arm, "Distal"), "wood": [], "sickle": ["RightHand"]}
    rigid = ("face", "wood", "sickle", "nails")
    pose = H.std_pose(arms_down=58, elbow=15, fwd=10, extra=[
        ("Neck", (0, 1, 0), -24), ("Head", (0, 1, 0), -18), ("Head", (0, 0, 1), 25),
        ("RightLowerArm", (1, 0, 0), -25)])

    # crossbar + back pole ride the UpperChest; sickle handle (same group) goes with the hand -> split by position
    def wood_bones():
        return ["UpperChest", "RightHand"]
    gb["wood"] = wood_bones()
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=rigid, pose=pose,
        notes="Stilt-scaled humanoid (legs x1.22, arms x1.14) so the shared clips retarget. Crossbar and back pole "
              "rigid to UpperChest, sickle to RightHand. Face is painted on M_Cr_EyeDark marks over burlap: in Unity "
              "use a face-decal texture array and swap index while off-camera (ART: different expression each time). "
              "Glowing stuffing = M_Hue tufts; fingers have one extra joint and human fingernails.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
