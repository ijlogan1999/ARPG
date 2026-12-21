"""Gill-Touched Gutter (enemy_gill_gutter) - 1.6 m, humanoid rig.

Silhouette: thin, hunched cannery worker, rubber apron, long gloves, two fillet knives, moves low.
Wrong: ruffled gill slits from jaw to collarbone (Hue-lit inside, open out of rhythm -> shape keys
gills_open_l / gills_open_r driven separately), wide-set unblinking eyes, cannery number tag.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, humanoid as H, pipeline, shapes
from crlib.humanoid import P

EID = "enemy_gill_gutter"


def build():
    core.reset_scene()
    sk = H.Skel(height=1.60, shoulder=0.92, hips=0.9, girth=0.82, arm=1.08, hand=1.1, neck=1.25)
    s = sk.s
    extra = []
    for c, sx in (("l", 1), ("r", -1)):
        for i in range(1, 4):
            a = sk["Neck"] + P(0.05 * sx, -0.035, 0.07 - 0.045 * i) * s
            extra.append(H.BoneSpec(f"gill_{c}_{i:02d}", a, a + P(0.015 * sx, -0.012, 0) * s, "Neck", True, (0, 0, 1)))
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    skin = b.group("skin", "SkinDrowned", voxel=0.008, disp=0.003, disp_scale=0.05, budget=3400)
    H.head(skin, sk, jaw=0.95, cranium=0.95, brow=0.6)
    for side in ("Left", "Right"):  # bare upper arms (rolled sleeves)
        H.arm(skin, sk, side, inflate=0.0, r=(0.05, 0.038, 0.034, 0.026), to="Elbow")
    # ruffled gill flaps jaw -> collarbone, 5 each side
    gills = b.group("gills", "SkinDrowned", voxel=0.005, budget=1400)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    for sx in (1, -1):
        for i in range(5):
            t = i / 4
            c = sk["Head"] + P(0.055 * sx, -0.03 + 0.02 * t, 0.02 - 0.13 * t) * s
            core.ellipsoid(gills, c, (0.012 * s, 0.03 * s, 0.006 * s), rot=(0, 20 * sx, 25 * sx), segs=10, rings=6)
            core.ellipsoid(hue, c + P(0.004 * sx, -0.002, -0.006) * s, (0.004 * s, 0.024 * s, 0.003 * s),
                           rot=(0, 20 * sx, 25 * sx), segs=6, rings=4)
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0)
    H.eyes(eyes, sk, r=0.016, spread=1.45, yoff=0.012)
    shirt = b.group("shirt", "WoolBrown", voxel=0.012, disp=0.006, budget=2400)
    H.torso(shirt, sk, inflate=0.012, w=0.95, d=0.9, chest=0.9)
    for side in ("Left", "Right"):
        H.arm(shirt, sk, side, inflate=0.008, r=(0.05, 0.038, 0.034, 0.026), to="Elbow")
    gloves = b.group("gloves", "Rubber", voxel=0.007, disp=0.0, budget=2600)
    for side in ("Left", "Right"):
        j = sk.j
        el = j[side + "LowerArm"]; wr = j[side + "Hand"]
        core.tube(gloves, [el + (j[side + "UpperArm"] - el) * 0.12, el, wr], [0.046 * s, 0.04 * s, 0.03 * s], sides=10, smooth=2)
        H.hand(gloves, sk, side, scale=1.05, finger_r=0.011)
    apron = b.group("apron", "RubberApron", voxel=0.01, disp=0.008, disp_scale=0.2, budget=1800)
    hz = sk.z("Hips")
    # apron: thick curved slab from chest to below the knee, wraps slightly
    rows = []
    for zi, z in enumerate(np.linspace(sk.z("UpperChest") + 0.06 * s, 0.38 * s, 9)):
        row = []
        wid = 0.15 if z > hz else 0.22
        for xi, x in enumerate(np.linspace(-wid, wid, 7)):
            yb = -(0.13 if z > hz + 0.1 * s else 0.16) * s - 0.06 * (x / 0.22) ** 2 * -1
            row.append((x * s, yb, z))
        rows.append(row)
    core.sheet(apron, rows)
    b.groups["apron"]["solidify"] = 0.012
    # strap round the neck
    core.tube(apron, [P(-0.12, -0.1, sk.z("UpperChest") + 0.06) * np.array([s, s, 1]),
                      P(0, 0.06, sk.z("Neck") + 0.02) * np.array([s, s, 1]),
                      P(0.12, -0.1, sk.z("UpperChest") + 0.06) * np.array([s, s, 1])], [0.008, 0.008, 0.008], sides=6)
    scales = b.group("scales", "Scales", voxel=0.006, budget=600)
    for (x, z, r) in ((0.05, 0.95, 0.05), (-0.08, 0.82, 0.04), (0.1, 0.7, 0.035)):
        core.ellipsoid(scales, P(x * s, -0.175 * s, z * s), (r * s, 0.008, r * 0.8 * s), segs=10, rings=6)
    tag = b.group("tag", "Brass", remesh=False, budget=0)
    core.box(tag, P(0.08 * s, -0.125 * s, sk.z("UpperChest") + 0.01 * s), (0.045 * s, 0.006, 0.03 * s))
    trousers = b.group("trousers", "WoolNavy", voxel=0.012, disp=0.006, budget=1600)
    for side in ("Left", "Right"):
        H.leg(trousers, sk, side, inflate=0.01, r=(0.08, 0.066, 0.048, 0.05, 0.032))
    boots = b.group("boots", "Rubber", voxel=0.01, budget=900)
    for side in ("Left", "Right"):
        H.foot(boots, sk, side, scale=1.05, boot_h=0.3, inflate=0.006)
    knives = b.group("knives", "Iron", remesh=False, budget=0)
    handles = b.group("handles", "Wood", remesh=False, budget=0)
    for side, sx in (("Left", 1), ("Right", -1)):
        g = sk[side + "Hand"] + P(0.05 * sx, -0.01, -0.01) * s
        core.tube(handles, [g + P(0, 0.05, 0), g + P(0, -0.06, 0)], [0.013, 0.012], sides=6, smooth=1)
        blade = [g + P(0, -0.06, 0), g + P(0, -0.14, 0.004), g + P(0, -0.24, 0.012), g + P(0, -0.27, 0.02)]
        core.tube(knives, blade, [(0.003, 0.014), (0.003, 0.013), (0.002, 0.009), (0.001, 0.002)], sides=4, smooth=2,
                  xref=(1, 0, 0))
    gb = {
        "shirt": H.TORSO + ["Neck"] + H.ARMS,
        "gloves": H.ARMS + H.bones_matching(arm, "Hand", "Thumb", "Index", "Middle", "Ring", "Little"),
        "apron": H.TORSO + H.THIGHS,
        "scales": H.TORSO + H.THIGHS,
        "tag": ["UpperChest"],
        "trousers": ["Hips"] + H.LEGS,
        "boots": H.LEGS,
        "knives": [], "handles": [],
        "hue": ["Neck", "Head"] + [f"gill_{c}_{i:02d}" for c in "lr" for i in (1, 2, 3)],
        "gills": ["Neck", "Head"] + [f"gill_{c}_{i:02d}" for c in "lr" for i in (1, 2, 3)],
        "eyes": ["Head"],
    }
    gb["knives"] = ["LeftHand", "RightHand"]
    gb["handles"] = ["LeftHand", "RightHand"]
    pose = H.std_pose(arms_down=55, elbow=60, fwd=35, extra=[
        ("Spine", (1, 0, 0), 22), ("Chest", (1, 0, 0), 18), ("UpperChest", (1, 0, 0), 10),
        ("Neck", (-1, 0, 0), 25), ("Head", (-1, 0, 0), 20),
        ("Hips", (1, 0, 0), 10),
        ("LeftUpperLeg", (1, 0, 0), -45), ("LeftLowerLeg", (1, 0, 0), 70), ("LeftFoot", (1, 0, 0), -20),
        ("RightUpperLeg", (1, 0, 0), -20), ("RightLowerLeg", (1, 0, 0), 55), ("RightFoot", (1, 0, 0), -25),
    ])

    def shape_fn(o):
        return shapes.gill_keys(o, arm, sk)
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("knives", "handles", "tag", "eyes"), pose=pose, shape_fn=shape_fn,
        notes="Rest T-pose; preview shows the low run crouch. Gill flaps have Hue-lit insides (M_Hue) and bones "
              "gill_l/r_01..03 + shape keys gills_open_l/r so they open out of rhythm. Eyes wide-set, never blink.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
