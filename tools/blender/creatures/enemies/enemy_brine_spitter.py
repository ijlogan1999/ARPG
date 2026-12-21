"""Brine Spitter (enemy_brine_spitter) - 1.7 m, humanoid rig.

Silhouette: bloated, waddling fishwife with a huge pelican-like throat sac slung low to the chest.
Wrong: translucent sac lit faint cyan from inside with small things swimming in it (empties and
refills from nowhere -> shape key sac_empty); cheeks split back toward the ears (shape key jawOpen
opens the split). Shawl stretched over a swollen body.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, humanoid as H, pipeline, shapes
from crlib.humanoid import P

EID = "enemy_brine_spitter"


def build():
    core.reset_scene()
    sk = H.Skel(height=1.70, shoulder=0.95, hips=1.25, girth=1.35, arm=0.95, leg=0.9, neck=0.8, hand=1.05)
    s = sk.s
    sac_c = sk["UpperChest"] + P(0, -0.30, -0.13) * s
    arm = H.build_armature(sk, extra=[
        H.BoneSpec("sac_01", sk["Neck"] + P(0, -0.08, 0) * s, sac_c + P(0, 0, 0.05) * s, "Neck", True, (0, 0, 1)),
        H.BoneSpec("sac_02", sac_c + P(0, 0, 0.05) * s, sac_c + P(0, -0.04, -0.14) * s, "sac_01", True, (0, 0, 1)),
    ])
    b = core.Builder()
    skin = b.group("skin", "SkinDrowned", voxel=0.009, disp=0.004, disp_scale=0.05, budget=3200)
    H.head(skin, sk, jaw=1.25, cranium=1.0, brow=0.5)
    # puffy cheeks
    for sx in (1, -1):
        core.ellipsoid(skin, sk["Head"] + P(0.05 * sx, -0.05, 0.06) * s, (0.035 * s, 0.035 * s, 0.03 * s), segs=10, rings=6)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side, scale=1.15, finger_r=0.011)
        j = sk.j
        core.tube(skin, [j[side + "LowerArm"] + (j[side + "Hand"] - j[side + "LowerArm"]) * 0.5, j[side + "Hand"]],
                  [0.04 * s, 0.033 * s], sides=10, smooth=1)
    # cheek splits (dark slits from mouth corner to ear)
    slit = b.group("slits", "EyeDark", remesh=False, budget=0)
    for sx in (1, -1):
        hb = sk["Head"]
        core.tube(slit, [hb + P(0.025 * sx, -0.083, 0.055) * s, hb + P(0.058 * sx, -0.055, 0.065) * s,
                         hb + P(0.072 * sx, -0.01, 0.08) * s], [0.006 * s, 0.006 * s, 0.003 * s], sides=5, smooth=2)
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0)
    H.eyes(eyes, sk, r=0.011, spread=1.15)
    # throat sac: membrane + glowing interior with small swimmers
    sac = b.group("sac", "SacCyan", voxel=0.01, disp=0.006, disp_scale=0.12, budget=1800)
    core.tube(sac, [sk["Head"] + P(0, -0.04, 0.03) * s, sk["Neck"] + P(0, -0.1, -0.02) * s, sac_c, sac_c + P(0, -0.02, -0.14) * s],
              [(0.05 * s, 0.04 * s), (0.09 * s, 0.08 * s), (0.2 * s, 0.17 * s), (0.1 * s, 0.08 * s)], sides=14, smooth=3)
    swim = b.group("swimmers", "EyeDark", remesh=False, budget=0)
    rng = np.random.default_rng(7)
    for i in range(7):
        c = sac_c + (rng.random(3) - 0.5) * P(0.18, 0.12, 0.2) * s
        core.ellipsoid(swim, c, (0.008 * s, 0.022 * s, 0.008 * s), rot=tuple(rng.random(3) * 180), segs=6, rings=4)
    body = b.group("jersey", "WoolNavy", voxel=0.014, disp=0.008, budget=3600)
    H.torso(body, sk, inflate=0.015, belly=0.05, chest=1.0, w=1.0, d=0.95)
    for side in ("Left", "Right"):
        H.arm(body, sk, side, inflate=0.015, r=(0.065, 0.055, 0.05, 0.04), cuff=0.01)
        j = sk.j
    shawl = b.group("shawl", "ClothRotten", voxel=0.012, disp=0.01, disp_scale=0.2, budget=1800)
    uc = sk["UpperChest"]
    core.tube(shawl, [uc + P(0, 0.02, 0.1) * s, uc + P(0, 0.03, -0.05) * s, uc + P(0, 0.06, -0.22) * s],
              [(0.30 * s, 0.2 * s), (0.36 * s, 0.25 * s), (0.30 * s, 0.22 * s)], sides=18, smooth=3, cap0=False, cap1=False)
    b.groups["shawl"]["solidify"] = 0.015
    skirt = b.group("skirt", "ClothRotten", voxel=0.014, disp=0.01, disp_scale=0.2, budget=2400)
    hz = sk.z("Hips")
    H.skirt(skirt, sk, hz + 0.12 * s, 0.06 * s, (0.26 * s, 0.22 * s), (0.36 * s, 0.32 * s), flare_back=0.05)
    boots = b.group("boots", "Rubber", voxel=0.01, budget=700)
    for side in ("Left", "Right"):
        H.foot(boots, sk, side, scale=1.1, boot_h=0.12, inflate=0.006)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    for i in range(3):  # a few Star-touched swimmers
        c = sac_c + P(0.05 * (i - 1), -0.02 * i, 0.04 * (1 - i)) * s
        core.ellipsoid(hue, c, (0.006 * s, 0.016 * s, 0.006 * s), rot=(30 * i, 60, 0), segs=6, rings=4)
    sac_b = ["sac_01", "sac_02", "Neck", "UpperChest"]
    gb = {
        "jersey": H.TORSO + ["Neck"] + H.ARMS, "shawl": H.TORSO + ["Neck"] + H.ARMS[:2] + H.ARMS[5:7],
        "skirt": ["Hips", "Spine"] + H.THIGHS, "boots": H.LEGS,
        "sac": sac_b, "swimmers": sac_b, "hue": sac_b, "slits": ["Head", "Jaw"], "eyes": ["Head"],
    }
    pose = H.std_pose(arms_down=60, elbow=30, fwd=0, extra=[
        ("Spine", (-1, 0, 0), 6), ("Neck", (1, 0, 0), 10),
        ("LeftUpperLeg", (0, 1, 0), 6), ("RightUpperLeg", (0, 1, 0), -6),
    ])

    def shape_fn(o):
        P0 = core.verts_np(o)
        m = shapes.gmask(o, "sac") | shapes.gmask(o, "swimmers") | shapes.gmask(o, "hue")
        w = m * shapes.falloff(P0, sac_c, 0.3 * s)
        k1 = shapes.scale_region(o, "sac_empty", w, sac_c + P(0, 0.08, 0.05) * s, 0.45)
        k2 = shapes.jaw_open(o, sk, deg=28, name="jawOpen")
        return [k1, k2]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("eyes",), pose=pose, shape_fn=shape_fn,
        notes="Sac material M_Cr_SacCyan should be translucent (transmission) with faint cyan emission; swimmers "
              "inside are separate shells (3 in M_Hue). Extra bones sac_01/02 for wobble; shape keys sac_empty "
              "(spit) and jawOpen (cheek split). Spit socket: Jaw bone.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
