"""Hearer of the Congregation (enemy_hearer) - 1.7 m, humanoid rig.

Silhouette: townsperson in a salt-stiffened surplice over everyday clothes, wet hair, hands open.
Wrong: mouth sewn shut with fishing line yet they sing - the voice comes from the chest (a faint
Hue glow behind the sternum). Pearly cold skin, hymnal, green stole. Victims, not villains.
`build_hearer_parts` is shared with Nell Greeley.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, humanoid as H, pipeline, shapes
from crlib.humanoid import P

EID = "enemy_hearer"


def bell_sleeve(bm, sk, side, inflate, flare):
    j = sk.j
    s = sk.s
    sh = j[side + "UpperArm"]; el = j[side + "LowerArm"]; wr = j[side + "Hand"]
    pts = [j[side + "Shoulder"] + (sh - j[side + "Shoulder"]) * 0.5, sh, el, el + (wr - el) * 0.6]
    rr = [0.07 * s + inflate, 0.065 * s + inflate, 0.07 * s + inflate, 0.07 * s + inflate + flare]
    core.tube(bm, pts, rr, sides=12, xref=(0, 0, 1), smooth=2, cap1=False)


def sewn_mouth(bm, sk, n=5):
    s = sk.s * sk.head_scale
    hb = sk["Head"]
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.008
        core.tube(bm, [hb + P(x, -0.086, 0.068) * s, hb + P(x * 1.05, -0.087, 0.050) * s], [0.0015 * s * 1.5] * 2,
                  sides=4, smooth=1)
    core.tube(bm, [hb + P(-0.022, -0.083, 0.059) * s, hb + P(0, -0.088, 0.059) * s, hb + P(0.022, -0.083, 0.059) * s],
              [0.0018 * s] * 3, sides=4, smooth=2)


def build_hearer_parts(b, sk, female=False, surplice=True, stole=True, hymnal=True, smock=False):
    s = sk.s
    skin = b.group("skin", "SkinDrownedPale", voxel=0.008, disp=0.002, budget=3000)
    H.head(skin, sk, jaw=0.9 if female else 1.0, brow=0.3 if female else 0.8, nose=True)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side)
        j = sk.j
        core.tube(skin, [j[side + "LowerArm"] + (j[side + "Hand"] - j[side + "LowerArm"]) * 0.4, j[side + "Hand"]],
                  [0.036 * s, 0.03 * s], sides=10, smooth=1)
    hair = b.group("hair", "Hair", voxel=0.007, disp=0.004, disp_scale=0.04, budget=1200)
    hb = sk["Head"]
    hs = s * sk.head_scale
    # wet hair, plastered down; female: long strands down the back + bun
    core.ellipsoid(hair, hb + P(0, 0.005, 0.12) * hs, (0.079 * hs, 0.095 * hs, 0.1 * hs), segs=16, rings=10)
    if female:
        for k, x in enumerate((-0.05, -0.02, 0.02, 0.05)):
            core.tube(hair, [hb + P(x, 0.06, 0.15) * hs, hb + P(x * 1.2, 0.1, 0.02) * hs, hb + P(x * 1.1, 0.09, -0.12 - 0.02 * k) * hs],
                      [0.025 * hs, 0.02 * hs, 0.01 * hs], sides=6, smooth=2)
    stitches = b.group("stitches", "EyeDark", remesh=False, budget=0)
    sewn_mouth(stitches, sk)
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0)
    H.eyes(eyes, sk, r=0.011)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    core.ellipsoid(hue, sk["UpperChest"] + P(0, -0.135, -0.03) * s, (0.018 * s, 0.006 * s, 0.05 * s), segs=8, rings=6)
    clothes = b.group("clothes", "WoolBrown" if not female else "ClothDress", voxel=0.012, disp=0.004, budget=2400)
    H.torso(clothes, sk, inflate=0.012, chest=0.95 if female else 1.0)
    for side in ("Left", "Right"):
        H.arm(clothes, sk, side, inflate=0.01)
        if not female:
            H.leg(clothes, sk, side, inflate=0.012)
    hz = sk.z("Hips")
    if female:
        H.skirt(clothes, sk, hz + 0.08 * s, 0.12 * s, (0.19 * s, 0.15 * s), (0.27 * s, 0.24 * s), flare_back=0.02)
    if surplice:
        sp = b.group("surplice", "ClothSurplice" if not smock else "ClothSmock", voxel=0.012, disp=0.012,
                     disp_scale=0.18, budget=3200)
        H.torso(sp, sk, inflate=0.028, z1=sk.z("Neck") + 0.0 * s, belly=0.02)
        H.skirt(sp, sk, hz + 0.05 * s, (0.5 if not smock else 0.35) * s, (0.2 * s, 0.16 * s), (0.29 * s, 0.25 * s),
                flare_back=0.03)
        for side in ("Left", "Right"):
            bell_sleeve(sp, sk, side, 0.012, 0.035 if not smock else 0.0)
    if stole:
        st = b.group("stole", "ClothStole", voxel=0.008, disp=0.004, budget=800)
        for sx in (1, -1):
            core.tube(st, [sk["Neck"] + P(0.07 * sx, 0.05, -0.03) * s, sk["Neck"] + P(0.09 * sx, -0.09, -0.09) * s,
                           P(0.075 * sx * s, -0.19 * s, sk.z("Chest")), P(0.07 * sx * s, -0.24 * s, hz - 0.15 * s)],
                      [(0.032 * s, 0.008)] * 4, sides=8, xref=(1, 0, 0))
    shoes = b.group("shoes", "LeatherBlack", voxel=0.009, budget=700)
    for side in ("Left", "Right"):
        H.foot(shoes, sk, side, scale=0.95 if female else 1.0)
        if female:
            j = sk.j
            core.tube(skin, [j[side + "LowerLeg"], j[side + "Foot"]], [0.045 * s, 0.03 * s], sides=10, smooth=1)
    if hymnal:
        bk = b.group("hymnal", "Leather", remesh=False, budget=0)
        c = sk["LeftHand"] + P(0.05, 0, -0.045) * s
        core.box(bk, c, (0.14 * s, 0.1 * s, 0.03 * s))
    gb = {"clothes": H.TORSO + ["Neck"] + H.ARMS + H.LEGS, "surplice": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS,
          "stole": H.TORSO + ["Neck"], "hair": ["Head", "Neck"], "stitches": ["Head", "Jaw"], "eyes": ["Head"],
          "hue": ["UpperChest"], "shoes": H.LEGS, "hymnal": ["LeftHand"]}
    return gb


def build():
    core.reset_scene()
    sk = H.Skel(height=1.70, girth=0.95)
    arm = H.build_armature(sk)
    b = core.Builder()
    gb = build_hearer_parts(b, sk)
    pose = H.std_pose(arms_down=55, elbow=40, fwd=30, extra=[
        ("RightLowerArm", (0, 1, 0), -40), ("Neck", (-1, 0, 0), 12), ("Head", (-1, 0, 0), 10)])

    def shape_fn(o):
        return [shapes.jaw_open(o, sk, deg=4, name="hum_strain")]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("stitches", "eyes", "hymnal", "hue"), pose=pose, shape_fn=shape_fn,
        notes="Mouth sewn shut (stitches, M_Cr_EyeDark); faint Hue glow behind the sternum = the voice. "
              "Hymnal rigid to LeftHand (prop_l). Kneeling clips (kneel_sing_loop) need no extra geometry. "
              "Female variant = Nell Greeley kit (same rig).")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
