"""The Pale Usher (enemy_unseen_usher) - 2.6 m, humanoid rig (Unseen).

Silhouette: very tall, thin funeral usher in a morning coat, holding a closed hymnal.
Wrong: no face - just smooth porcelain skin (rules 8/7); black gloves; white carnation gone grey;
moves without bobbing (animation). Screen-edge visibility is a shader (VFX).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, humanoid as H, pipeline
from crlib.humanoid import P

EID = "enemy_unseen_usher"


def build():
    core.reset_scene()
    sk = H.Skel(height=2.6, shoulder=0.95, hips=0.85, girth=0.74, arm=1.12, leg=1.1, neck=1.35, hand=1.2, torso=1.05)
    s = sk.s
    arm = H.build_armature(sk)
    b = core.Builder()
    skin = b.group("skin", "SkinFaceless", voxel=0.009, disp=0.0, budget=1600)
    H.head(skin, sk, faceless=True, ears=False, jaw=0.85, cranium=1.02)
    coat = b.group("coat", "WoolBlack", voxel=0.014, disp=0.004, budget=4200)
    H.torso(coat, sk, inflate=0.025, z0=sk.z("Hips") - 0.05 * s, z1=sk.z("Neck"))
    for side in ("Left", "Right"):
        H.arm(coat, sk, side, inflate=0.02, r=(0.055, 0.044, 0.04, 0.032), cuff=0.006)
    # tails: two long panels at the back from the waist to below the knee
    hz = sk.z("Hips")
    for sx in (1, -1):
        core.tube(coat, [P(0.07 * sx * s, 0.1 * s, hz + 0.06 * s), P(0.09 * sx * s, 0.14 * s, hz - 0.2 * s),
                         P(0.08 * sx * s, 0.15 * s, 0.45 * s)],
                  [(0.07 * s, 0.015 * s), (0.08 * s, 0.015 * s), (0.05 * s, 0.012 * s)], sides=8, xref=(1, 0, 0))
    # lapels
    for sx in (1, -1):
        core.box(coat, P(0.06 * sx * s, -0.125 * s, sk.z("UpperChest") + 0.0 * s), (0.05 * s, 0.015 * s, 0.22 * s),
                 rot=(0, 18 * sx, 0))
    shirt = b.group("shirt", "ClothSurplice", voxel=0.008, budget=700)
    core.tube(shirt, [sk["Neck"] + P(0, 0.0, -0.04) * s, sk["Neck"] + P(0, 0.0, 0.06) * s], [0.062 * s, 0.058 * s],
              sides=12, smooth=1)
    core.box(shirt, P(0, -0.112 * s, sk.z("UpperChest") + 0.02 * s), (0.07 * s, 0.01 * s, 0.2 * s))
    cravat = b.group("cravat", "WoolCharcoal", remesh=False, budget=0)
    core.ellipsoid(cravat, P(0, -0.125 * s, sk.z("Neck") - 0.02 * s), (0.03 * s, 0.015 * s, 0.05 * s), segs=8, rings=6)
    trousers = b.group("trousers", "WoolCharcoal", voxel=0.012, budget=1800)
    for side in ("Left", "Right"):
        H.leg(trousers, sk, side, inflate=0.01, r=(0.08, 0.062, 0.046, 0.048, 0.034))
    shoes = b.group("shoes", "LeatherBlack", voxel=0.009, budget=700)
    for side in ("Left", "Right"):
        H.foot(shoes, sk, side, scale=0.95)
    gloves = b.group("gloves", "LeatherBlack", voxel=0.006, budget=2200)
    for side in ("Left", "Right"):
        H.hand(gloves, sk, side, scale=1.05)
    flower = b.group("carnation", "Carnation", voxel=0.004, budget=300)
    c = P(0.095 * s, -0.135 * s, sk.z("UpperChest") + 0.06 * s)
    for k in range(7):
        a = k * 0.9
        core.ellipsoid(flower, c + P(0.012 * np.cos(a), -0.004, 0.012 * np.sin(a)) * s, (0.013 * s,) * 3, segs=6, rings=4)
    book = b.group("hymnal", "Leather", remesh=False, budget=0)
    core.box(book, sk["LeftHand"] + P(0.05, 0, -0.045) * s, (0.15 * s, 0.11 * s, 0.035 * s))
    gb = {"coat": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS, "shirt": ["Neck", "UpperChest"], "cravat": ["UpperChest"],
          "trousers": ["Hips"] + H.LEGS, "shoes": H.LEGS, "carnation": ["UpperChest"], "hymnal": ["LeftHand"]}
    gb["gloves"] = H.ARMS + H.bones_matching(arm, "Hand", "Thumb", "Index", "Middle", "Ring", "Little")
    pose = H.std_pose(arms_down=82, elbow=4, fwd=0, extra=[
        ("LeftUpperArm", (1, 0, 0), -10), ("LeftLowerArm", (1, 0, 0), -80), ("LeftUpperArm", (0, 0, 1), -10)])
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("cravat", "carnation", "hymnal"), pose=pose,
        notes="Faceless head (no eyes/nose/mouth, SkinFaceless porcelain). Unseen: rendered by the sanity custom "
              "pass with screen-edge alpha (VFX). Scaled humanoid (2.6 m) so shared clips retarget; walk_glide "
              "removes vertical bob.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
