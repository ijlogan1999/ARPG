"""Deacon Absalom Hurd, the Lantern-Deacon (enemy_elite_lantern_deacon) - 2.0 m, humanoid rig (elite).

Silhouette: heavy-set man in a cannery owner's good suit under a deacon's dalmatic, a great ship's
lantern on a chain in one hand, a cannery hook in the other.
Wrong: the lantern flame is the Hue and lights everything except his face, which stays in darkness
even under direct light -> the face is its own slot M_Cr_FaceVoid (unlit near-black in HDRP).
Gold watch chain; salt stains to the knee.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, humanoid as H, pipeline, rig
from crlib.humanoid import P

EID = "enemy_elite_lantern_deacon"


def build():
    core.reset_scene()
    sk = H.Skel(height=2.0, shoulder=1.12, hips=1.12, girth=1.32, arm=1.0, hand=1.1)
    s = sk.s
    hb = sk["Head"]; hs = s
    lh = sk["LeftHand"] + P(0.05, 0, -0.04) * s
    lantern_c = lh + P(0.0, 0, -0.62) * s
    extra = rig.chain("lantern_chain", [lh, lh + P(0, 0, -0.32) * s, lantern_c + P(0, 0, 0.2) * s], "LeftHand",
                      zaxis=(0, -1, 0))
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    skin = b.group("skin", "SkinPallid", voxel=0.009, disp=0.002, budget=3600)
    H.head(skin, sk, jaw=1.2, brow=0.9, cranium=1.0)
    core.ellipsoid(skin, sk["Neck"] + P(0, -0.04, 0.02) * s, (0.075 * s, 0.06 * s, 0.05 * s), segs=10, rings=6)  # jowls
    for side in ("Left", "Right"):
        H.hand(skin, sk, side, scale=1.15, finger_r=0.011)
    face = b.group("face", "FaceVoid", voxel=0.006, budget=900)
    core.ellipsoid(face, hb + P(0, -0.062, 0.085) * hs, (0.066 * hs, 0.04 * hs, 0.09 * hs), segs=16, rings=10)
    hair = b.group("hair", "Hair", voxel=0.007, budget=900)
    core.ellipsoid(hair, hb + P(0, 0.012, 0.135) * hs, (0.078 * hs, 0.092 * hs, 0.085 * hs), segs=16, rings=10)
    suit = b.group("suit", "WoolCharcoal", voxel=0.013, disp=0.004, budget=4200)
    H.torso(suit, sk, inflate=0.016, belly=0.07, chest=1.05)
    for side in ("Left", "Right"):
        H.arm(suit, sk, side, inflate=0.014)
        H.leg(suit, sk, side, inflate=0.016)
    collar = b.group("collar", "ClothSurplice", voxel=0.007, budget=500)
    core.tube(collar, [sk["Neck"] + P(0, 0, -0.03) * s, sk["Neck"] + P(0, 0, 0.05) * s], [0.07 * s, 0.066 * s], sides=14, smooth=1)
    dal = b.group("dalmatic", "ClothDalmatic", voxel=0.014, disp=0.01, disp_scale=0.25, budget=5200)
    H.torso(dal, sk, inflate=0.04, belly=0.07, z1=sk.z("Neck"))
    hz = sk.z("Hips")
    H.skirt(dal, sk, hz + 0.08 * s, 0.5 * s, (0.26 * s, 0.21 * s), (0.31 * s, 0.25 * s), flare_back=0.03)
    for side in ("Left", "Right"):  # short wide sleeves
        j = sk.j
        sh = j[side + "UpperArm"]; el = j[side + "LowerArm"]
        core.tube(dal, [j[side + "Shoulder"] + (sh - j[side + "Shoulder"]) * 0.5, sh, sh + (el - sh) * 0.75],
                  [0.09 * s, 0.095 * s, 0.12 * s], sides=12, xref=(0, 0, 1), smooth=2, cap1=False)
    shoes = b.group("shoes", "LeatherBlack", voxel=0.01, budget=700)
    for side in ("Left", "Right"):
        H.foot(shoes, sk, side, scale=1.1)
    gold = b.group("watch_chain", "Gold", remesh=False, budget=0)
    wc = core.catmull([P(0.12 * s, -0.24 * s, hz + 0.17 * s), P(0.0, -0.27 * s, hz + 0.1 * s), P(-0.12 * s, -0.24 * s, hz + 0.16 * s)], 4)
    core.tube(gold, wc, [0.006 * s] * len(wc), sides=5, smooth=1)
    # ship's lantern on a chain (left hand), Hue flame inside
    brass = b.group("lantern", "Brass", remesh=False, budget=0)
    H.lantern(brass, lantern_c, s=1.8 * s)
    ch = b.group("chain", "IronDark", remesh=False, budget=0)
    for k in range(9):
        c = lh + (lantern_c + P(0, 0, 0.36) * s - lh) * (k + 0.5) / 9
        core.ellipsoid(ch, c, (0.016 * s, 0.006 * s, 0.03 * s), rot=(0, 0, 90 * (k % 2)), segs=6, rings=4)
    glass = b.group("lantern_glass", "LanternGlass", remesh=False, budget=0)
    core.cylinder(glass, lantern_c + P(0, 0, -0.17) * s, lantern_c + P(0, 0, 0.17) * s, 0.09 * s, segs=12)
    hue = b.group("hue_flame", "Hue", remesh=False, budget=0)
    core.ellipsoid(hue, lantern_c + P(0, 0, 0.02) * s, (0.05 * s, 0.05 * s, 0.11 * s), segs=10, rings=8)
    # cannery hook, right hand: T-handle through the fist, hook forward-down
    g = sk["RightHand"] + P(-0.05, 0, -0.01) * s
    hk = b.group("hook", "Iron", remesh=False, budget=0)
    wd = b.group("hook_handle", "Wood", remesh=False, budget=0)
    core.cylinder(wd, g + P(0, 0.07, 0) * s, g + P(0, -0.07, 0) * s, 0.02 * s, segs=8)
    core.cylinder(hk, g + P(-0.03, 0, 0) * s, g + P(-0.26, 0, 0) * s, 0.012 * s, segs=6)
    H.gaff_hook(hk, g + P(-0.26, 0, 0) * s, (-1, 0, 0), length=0.02 * s, hook_r=0.1 * s, r=0.013 * s, up=(0, 0, -1))
    lant_b = [x.name for x in extra]
    gb = {"face": ["Head"], "hair": ["Head"], "suit": H.TORSO + ["Neck"] + H.ARMS + H.LEGS, "collar": ["Neck", "UpperChest"],
          "dalmatic": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS, "shoes": H.LEGS,
          "watch_chain": ["Hips", "Spine"], "lantern": [lant_b[-1]], "lantern_glass": [lant_b[-1]], "hue_flame": [lant_b[-1]],
          "chain": lant_b, "hook": ["RightHand"], "hook_handle": ["RightHand"]}
    rigid = ("face", "hair", "watch_chain", "lantern", "lantern_glass", "hue_flame", "chain", "hook", "hook_handle")
    pose = H.std_pose(arms_down=62, elbow=30, fwd=12, extra=[("LeftUpperArm", (0, 1, 0), -12), ("LeftLowerArm", (1, 0, 0), 25),
                                                              ("lantern_chain_01", (0, 1, 0), -40), ("Neck", (1, 0, 0), 6)])
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=rigid, pose=pose,
        notes="Elite humanoid at ~1.13x scale + lantern_chain_01..02 bones (lantern swings; phase_lantern_break "
              "can hide the lantern mesh island). Hue flame in M_Hue: put the HDRP light (#7B3CFF) on the lantern "
              "bone with his face excluded (face slot M_Cr_FaceVoid = Unlit near-black, never lit).")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
