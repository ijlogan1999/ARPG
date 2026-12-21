"""Jonas Thessaly, the Orchard-Father (enemy_mini_orchard_father) - mini-boss, humanoid rig. ~2.2 m.

Silhouette: big farmer in overalls, bloated like a drowned man, well bucket + pitchfork, straw hat.
P2: rooted to the well, branches growing from his back like an apple tree (separate FBX `_p2`,
same humanoid bones + branch/root chains).
Wrong: glowing from inside like a lamp with a body around it (Hue seams + SkinBloated, emissive
mask in Unity); apples grow from his shoulders and ripen in seconds (shape key apples_ripen);
kind, tired face; a child's ribbon on his wrist (Ada's quest).
ENEMIES.md gives no height: 2.2 m chosen (big farmer, ~1.22x humanoid).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, humanoid as H, pipeline, rig, shapes
from crlib.humanoid import P

EID = "enemy_mini_orchard_father"


def branch(bm, start, direction, length, r0, depth, rng, apples, blossoms, apple_r=0.045):
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    pts = [start]
    for k in range(1, 5):
        jitter = (rng.random(3) - 0.5) * 0.25
        dd = d + jitter; dd /= np.linalg.norm(dd)
        pts.append(pts[-1] + dd * length / 4)
    core.tube(bm, pts, [r0 * (1 - 0.2 * k) for k in range(5)], sides=7, smooth=2)
    if depth > 0:
        for k in (2, 3, 4):
            nd = d + (rng.random(3) - 0.5) * 1.4
            nd[2] = abs(nd[2]) * 0.6 + 0.2
            branch(bm, pts[k], nd, length * 0.5, r0 * 0.45, depth - 1, rng, apples, blossoms, apple_r)
    else:
        apples.append(pts[-1] + P(0, 0, -apple_r * 1.4))
        blossoms.append(pts[-2])
    return pts


def build_phase(phase):
    core.reset_scene()
    rng = np.random.default_rng(57)
    sk = H.Skel(height=2.08, shoulder=1.18, hips=1.2, girth=1.55, arm=1.0, hand=1.2, head=1.06)
    s = sk.s
    hb = sk["Head"]; hs = s * sk.head_scale
    extra = []
    branch_starts = []
    if phase == 2:
        uc = sk["UpperChest"]
        for k, (dx, dz) in enumerate(((0.6, 0.9), (-0.6, 0.95), (0.25, 1.2), (-0.2, 1.1))):
            st = uc + P(0.12 * np.sign(dx), 0.2, 0.0) * s
            d = P(dx, 0.35, dz)
            nm = f"branch{'ABCD'[k]}_{'l' if dx > 0 else 'r'}"
            pts = [st + d / np.linalg.norm(d) * 0.45 * s * i for i in range(4)]
            extra += rig.chain(nm, pts, "UpperChest", zaxis=(0, -1, 0))
            branch_starts.append((st, d))
        for k in range(8):
            a = 2 * math.pi * (k + 0.3) / 8
            pts = [P(0.15 * math.cos(a), 0.15 * math.sin(a), 0.3) * np.array([s, s, s]),
                   P(0.9 * math.cos(a), 0.9 * math.sin(a), 0.03)]  # one bone per root keeps <= 80 deform bones
            extra += rig.chain(f"root{'ABCDEFGH'[k]}", pts, "Hips", zaxis=(0, 0, 1))
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    skin = b.group("skin", "SkinBloated", voxel=0.011, disp=0.004, budget=5200 if phase == 1 else 4200)
    H.head(skin, sk, jaw=1.3, brow=0.8, cranium=1.0)
    for sx in (1, -1):  # heavy, bloated cheeks/jowls
        core.ellipsoid(skin, hb + P(0.05 * sx, -0.045, 0.05) * hs, (0.045 * hs, 0.04 * hs, 0.045 * hs), segs=10, rings=6)
    core.ellipsoid(skin, sk["Neck"] + P(0, -0.03, 0.0) * s, (0.08 * s, 0.07 * s, 0.06 * s), segs=10, rings=6)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side, scale=1.3, finger_r=0.012)
        H.arm(skin, sk, side, r=(0.06, 0.06, 0.056, 0.042), swell=0.01)
    shirt = b.group("shirt", "WoolBrown", voxel=0.014, disp=0.006, budget=3200)
    H.torso(shirt, sk, inflate=0.012, belly=0.1, chest=1.1)
    for side in ("Left", "Right"):
        H.arm(shirt, sk, side, inflate=0.014, r=(0.06, 0.06, 0.056, 0.042), to="Elbow")
    ov = b.group("overalls", "ClothOveralls", voxel=0.014, disp=0.008, disp_scale=0.2, budget=4200)
    H.torso(ov, sk, inflate=0.028, belly=0.1, z1=sk.z("Chest"))
    core.box(ov, P(0, -0.27 * s, sk.z("Chest") + 0.05 * s), (0.28 * s, 0.05 * s, 0.24 * s), rot=(-6, 0, 0))
    for sx in (1, -1):
        core.tube(ov, [P(0.11 * sx * s, -0.26 * s, sk.z("Chest") + 0.15 * s), P(0.13 * sx * s, -0.02 * s, sk.z("Neck") - 0.01 * s),
                       P(0.1 * sx * s, 0.2 * s, sk.z("Chest") + 0.02 * s)], [0.015 * s] * 3, sides=6, smooth=2)
    if phase == 1:
        for side in ("Left", "Right"):
            H.leg(ov, sk, side, inflate=0.025)
        boots = b.group("boots", "Leather", voxel=0.012, budget=1000)
        for side in ("Left", "Right"):
            H.foot(boots, sk, side, scale=1.2, boot_h=0.16, inflate=0.01)
    else:
        for side in ("Left", "Right"):
            H.leg(ov, sk, side, inflate=0.025, to="Knee")
    hat = b.group("hat", "Straw", voxel=0.008, disp=0.004, budget=1400)
    core.tube(hat, [hb + P(0, 0.005, 0.16) * hs, hb + P(0, 0.005, 0.27) * hs], [(0.09 * hs, 0.1 * hs), (0.08 * hs, 0.09 * hs)],
              sides=16, smooth=1)
    core.ellipsoid(hat, hb + P(0, 0.0, 0.165) * hs, (0.24 * hs, 0.25 * hs, 0.014 * hs), rot=(-4, 3, 0), segs=20, rings=6)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    H.eyes(hue, sk, r=0.011)
    for k in range(7):  # light leaking from seams/tears in the shirt (he is a lamp with a body around it)
        c = sk["Chest"] + P(rng.uniform(-0.12, 0.12), -0.255, rng.uniform(-0.05, 0.2)) * s
        core.tube(hue, [c, c + P(rng.uniform(-0.05, 0.05), -0.01, rng.uniform(0.04, 0.09)) * s,
                        c + P(rng.uniform(-0.08, 0.08), -0.005, rng.uniform(0.1, 0.16)) * s], [0.006 * s, 0.005 * s, 0.002 * s],
                  sides=5, smooth=2)
    for sx in (1, -1):
        c = sk["Neck"] + P(0.05 * sx, -0.05, 0.0) * s
        core.tube(hue, [c, c + P(0.01 * sx, -0.01, 0.06) * s], [0.005 * s, 0.002 * s], sides=5, smooth=1)
    apples = b.group("apples", "Apple", remesh=False, budget=0)
    twigs = b.group("twigs", "Bark", remesh=False, budget=0)
    for side, sx in (("Left", 1), ("Right", -1)):  # apples growing out of the shoulders
        base = sk[side + "UpperArm"] + P(-0.04 * sx, 0.02, 0.08) * s
        for k in range(4):
            d = P(rng.uniform(0.1, 0.5) * sx, rng.uniform(-0.3, 0.3), 1.0)
            tip = base + d / np.linalg.norm(d) * 0.13 * s + P(0.03 * k * sx, 0.02 * (k - 1.5), 0) * s
            core.tube(twigs, [base + P(0.03 * k * sx, 0.02 * (k - 1.5), 0) * s, tip], [0.008 * s, 0.004 * s], sides=5, smooth=1)
            core.ellipsoid(apples, tip + P(0, 0, -0.02) * s, (0.038 * s, 0.038 * s, 0.035 * s), segs=10, rings=6)
    ribbon = b.group("ribbon", "Ribbon", remesh=False, budget=0)
    w = sk["LeftHand"] + P(-0.03, 0, 0) * s
    core.tube(ribbon, [w + P(0, 0.05 * math.cos(t), 0.05 * math.sin(t)) * s * 1.1 for t in np.linspace(0, 6.28, 11)],
              [(0.004 * s, 0.012 * s)] * 11, sides=4, smooth=1, cap0=False, cap1=False, xref=(1, 0, 0))
    core.tube(ribbon, [w + P(0, -0.04, -0.04) * s, w + P(0.03, -0.06, -0.14) * s], [(0.004 * s, 0.012 * s)] * 2, sides=4, smooth=1)
    groups_rigid = ["hat", "apples", "twigs", "ribbon", "hue"]
    gb = {"shirt": H.TORSO + ["Neck"] + H.ARMS, "overalls": H.TORSO + H.LEGS, "boots": H.LEGS, "hat": ["Head"],
          "hue": ["Head", "Chest", "UpperChest", "Neck"], "apples": ["LeftShoulder", "RightShoulder", "LeftUpperArm", "RightUpperArm"],
          "twigs": ["LeftShoulder", "RightShoulder", "LeftUpperArm", "RightUpperArm"], "ribbon": ["LeftLowerArm", "LeftHand"]}
    # well bucket (left) + pitchfork (right)
    wood = b.group("tools_wood", "Wood", remesh=False, budget=0)
    iron = b.group("tools_iron", "Iron", remesh=False, budget=0)
    g = sk["RightHand"] + P(-0.06, 0, -0.01) * s
    core.cylinder(wood, g + P(0, 0.7, 0) * s, g + P(0, -0.85, 0) * s, 0.02 * s, segs=8)
    head_c = g + P(0, -0.88, 0) * s
    core.cylinder(iron, head_c + P(-0.1, 0, 0) * s, head_c + P(0.1, 0, 0) * s, 0.012 * s, segs=6)
    for k in range(4):
        x = -0.09 + 0.06 * k
        core.tube(iron, [head_c + P(x, 0, 0) * s, head_c + P(x, -0.15, 0.01) * s, head_c + P(x * 1.1, -0.32, 0.04) * s],
                  [0.008 * s, 0.007 * s, 0.002 * s], sides=5, smooth=2)
    if phase == 1:
        bc = sk["LeftHand"] + P(0.05, 0, -0.32) * s
        core.tube(wood, [bc + P(0, 0, -0.16) * s, bc + P(0, 0, 0.12) * s], [0.13 * s, 0.15 * s], sides=16, smooth=1)
        for z in (-0.12, 0.08):
            core.tube(iron, [bc + P(0, 0, z) * s, bc + P(0, 0, z + 0.025) * s], [0.14 * s + 0.004, 0.15 * s + 0.004], sides=16, smooth=1)
        core.tube(iron, [bc + P(0.145 * math.cos(t), 0, 0.12 + 0.17 * math.sin(t)) * s for t in np.linspace(0, math.pi, 9)],
                  [0.006 * s] * 9, sides=5, smooth=1)
        gb["tools_wood"] = ["LeftHand", "RightHand"]; gb["tools_iron"] = ["LeftHand", "RightHand"]
    else:
        gb["tools_wood"] = ["RightHand"]; gb["tools_iron"] = ["RightHand"]
    groups_rigid += ["tools_wood", "tools_iron"]
    if phase == 2:
        bark = b.group("bark", "Bark", voxel=0.014, disp=0.01, disp_scale=0.1, budget=7000)
        apples2, blossoms = [], []
        for st, d in branch_starts:
            branch(bark, st, d, 1.4 * s, 0.07 * s, 1, rng, apples2, blossoms)
        for k in range(8):  # roots spreading from the knees into the ground
            a = 2 * math.pi * (k + 0.3) / 8
            pts = [P(0.1 * math.cos(a), 0.1 * math.sin(a), 0.65), P(0.3 * math.cos(a), 0.3 * math.sin(a), 0.25),
                   P(0.75 * math.cos(a), 0.75 * math.sin(a), 0.05), P(1.3 * math.cos(a), 1.3 * math.sin(a), 0.0)]
            core.tube(bark, pts, [0.12, 0.09, 0.05, 0.015], sides=8, smooth=3)
        core.ellipsoid(bark, P(0, 0, 0.35), (0.35, 0.32, 0.4), segs=14, rings=10)
        for a in apples2:
            core.ellipsoid(apples, a, (0.04 * s,) * 3, segs=10, rings=6)
        for bl in blossoms:
            core.ellipsoid(hue, bl, (0.03 * s, 0.03 * s, 0.02 * s), segs=6, rings=4)
        branch_b = [x.name for x in extra if x.name.startswith("branch")]
        root_b = [x.name for x in extra if x.name.startswith("root")]
        gb["bark"] = branch_b + root_b + ["Hips", "UpperChest"]
        gb["apples"] = gb["apples"] + branch_b
        gb["hue"] = gb["hue"] + branch_b
        gb["overalls"] = H.TORSO + H.LEGS + root_b
        groups_rigid = [g for g in groups_rigid if g not in ("apples",)]
    pose = H.std_pose(arms_down=64, elbow=30, fwd=12, extra=[("Neck", (1, 0, 0), 10), ("Head", (1, 0, 0), 6)])
    if phase == 2:
        pose = H.std_pose(arms_down=40, elbow=20, fwd=25, extra=[("Neck", (1, 0, 0), 18), ("Spine", (1, 0, 0), 10)])

    def shape_fn(o):
        m = shapes.gmask(o, "apples").astype(float)
        return [shapes.push(o, "apples_bud", m, -0.025 * s)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=tuple(groups_rigid), pose=pose, shape_fn=shape_fn,
        file_tag="" if phase == 1 else "_p2", lod_ratio=0.5, bone_radius={"Spine": 0.08, "Chest": 0.08},
        notes=("P1: humanoid at ~1.2x. " if phase == 1 else
               "P2 rooted form: same humanoid bones + branch{A..D}_{l,r}_01..03 (tree on his back) and "
               "root{A..H}_01 (into the ground, around the well). Swap at transition_climb_root. ") +
              "Hue: eyes, seams of light through the shirt, blossoms (P2). apples_bud shape key shrinks apples to "
              "buds (animate 1->0 = ripen in seconds). Bones-through-skin when facing the flake = shader (mask).")
    return frag


def build():
    frags = [build_phase(1), build_phase(2)]
    pipeline.save_fragments(EID, frags)
    return frags


if __name__ == "__main__":
    print(build())
