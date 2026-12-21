"""Lath-Crawler (enemy_lath_crawler) - 2.4 m long, 0.6 m high crawling, 1.9 m reared. Custom multi-limb rig.

Silhouette: long, flat, ladder-like body; limbs with extra elbows; scuttles on walls and ceilings.
Wrong: its face is on its UNDERSIDE - when it rears to attack, the face looks up at you from its belly.
Plaster and horsehair stuck in its joints; grey-white bone with lath strips fused into its ribs.
Undercroft variant (pinker, gnawed) = material swap M_Cr_BonePlaster -> M_Cr_BoneGnawed.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, rig, pipeline
from crlib.rig import BoneSpec
from crlib.quad import P

EID = "enemy_lath_crawler"
LIMB_Y = (-0.75, -0.05, 0.62)


def limb_pts(sx, y):
    return [P(0.17 * sx, y, 0.3), P(0.42 * sx, y - 0.02, 0.56), P(0.66 * sx, y - 0.06, 0.42), P(0.8 * sx, y - 0.1, 0.16),
            P(0.86 * sx, y - 0.16, 0.0)]


def build():
    core.reset_scene()
    spine_pts = [P(0, 1.1 - k * 0.38, 0.3 + (0.02 if k == 5 else 0)) for k in range(7)]  # rear -> front (y 1.1 .. -1.18)
    B = [BoneSpec("root", (0, 0, 0), (0, -0.3, 0), None, False, (0, 0, 1))]
    B += rig.chain("spine", spine_pts, "root", zaxis=(0, 0, 1))
    front = spine_pts[-2]
    B.append(BoneSpec("face", front + P(0, -0.05, -0.08), front + P(0, -0.05, -0.2), "spine_06", True, (0, -1, 0)))
    B.append(BoneSpec("jaw", front + P(0, 0.05, -0.08), front + P(0, 0.12, -0.16), "face", True, (0, -1, 0)))
    limb_names = []
    for li, y in enumerate(LIMB_Y):
        sp_i = min(range(len(spine_pts) - 1), key=lambda k: abs((spine_pts[k][1] + spine_pts[k + 1][1]) / 2 - y))
        for side, sx in (("l", 1), ("r", -1)):
            pts = limb_pts(sx, y)
            nm = f"limb{'ABC'[li]}_{side}"
            B += rig.chain(nm, pts, f"spine_{sp_i + 1:02d}", zaxis=(0, 0, 1))
            limb_names.append(nm)
    arm = rig.make_armature(B)
    b = core.Builder()
    bone = b.group("bone", "BonePlaster", voxel=0.012, disp=0.006, disp_scale=0.08, budget=7000)
    # flat body: two rails + rib arcs + blunt head end
    for sx in (1, -1):
        core.tube(bone, [P(0.13 * sx, 1.2, 0.27), P(0.15 * sx, 0.6, 0.3), P(0.15 * sx, 0.0, 0.31), P(0.15 * sx, -0.6, 0.31),
                         P(0.13 * sx, -1.05, 0.3)], [0.045, 0.055, 0.055, 0.055, 0.045], sides=10, smooth=2)
    core.tube(bone, [P(0, 1.25, 0.27), P(0, 0.0, 0.33), P(0, -1.15, 0.32)], [(0.12, 0.05), (0.14, 0.06), (0.12, 0.06)],
              sides=12, smooth=3)
    core.ellipsoid(bone, P(0, -1.12, 0.3), (0.17, 0.14, 0.1), segs=14, rings=8)
    for k in range(15):  # ribs arching over the top
        y = 1.05 - k * 0.15
        core.tube(bone, [P(0.15, y, 0.3), P(0.08, y, 0.4), P(-0.08, y, 0.4), P(-0.15, y, 0.3)], [0.018] * 4, sides=6, smooth=2)
    for li, y in enumerate(LIMB_Y):
        for sx in (1, -1):
            pts = limb_pts(sx, y)
            core.tube(bone, [pts[0] + P(-0.05 * sx, 0, 0)] + pts, [0.05, 0.045, 0.035, 0.03, 0.022, 0.006], sides=8, smooth=2)
            for j in (1, 2, 3):  # knobby joints (the extra elbows)
                core.ellipsoid(bone, pts[j], (0.045, 0.045, 0.04), segs=8, rings=6)
            for f in range(3):  # long fingers
                a = math.radians(-35 + 35 * f)
                d = P(math.sin(a) * sx * 0.6 + 0.2 * sx, -math.cos(a), -0.15)
                core.tube(bone, [pts[3], pts[3] + d * 0.12, pts[3] + d * 0.2 + P(0, 0, -0.04)], [0.012, 0.009, 0.003],
                          sides=5, smooth=2)
    lath = b.group("lath", "Wood", remesh=False, budget=0, flat=True)
    rng = np.random.default_rng(9)
    for k in range(11):  # lath strips fused across the back (ladder read)
        y = 0.98 - k * 0.2 + rng.uniform(-0.03, 0.03)
        core.box(lath, P(rng.uniform(-0.02, 0.02), y, 0.405), (0.36 + rng.uniform(0, 0.12), 0.04, 0.012),
                 rot=(0, rng.uniform(-6, 6), rng.uniform(-8, 8)))
    plaster = b.group("plaster", "BonePlaster", voxel=0.008, disp=0.01, disp_scale=0.04, budget=1200)
    hair = b.group("horsehair", "Hair", remesh=False, budget=0)
    for li, y in enumerate(LIMB_Y):
        for sx in (1, -1):
            pts = limb_pts(sx, y)
            for j in (1, 2):
                core.ellipsoid(plaster, pts[j] + P(0, 0.02, 0.03), (0.06, 0.05, 0.035), rot=(0, 30 * sx, 0), segs=8, rings=5)
                for h in range(4):
                    c = pts[j] + P(rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0.02)
                    core.tube(hair, [c, c + P(rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), -0.08)], [0.003, 0.001],
                              sides=3, smooth=1)
    # the face, on the underside at the front, looking DOWN
    face = b.group("face", "SkinPallid", voxel=0.007, disp=0.002, budget=2200)
    fc = P(0, -0.92, 0.2)
    F = 1.45  # face scale: must read from the isometric camera when it rears
    core.ellipsoid(face, fc, (0.1 * F, 0.13 * F, 0.06 * F), segs=16, rings=10)                     # face mask, flat to belly
    core.ellipsoid(face, fc + P(0, -0.02, -0.05) * F, (0.016 * F, 0.03 * F, 0.022 * F), segs=8, rings=6)  # nose (points down)
    core.ellipsoid(face, fc + P(0, 0.065, -0.035) * F, (0.05 * F, 0.03 * F, 0.02 * F), segs=10, rings=6)  # lips/chin
    for sx in (1, -1):
        core.ellipsoid(face, fc + P(0.042 * sx, -0.045, -0.035) * F, (0.03 * F, 0.012 * F, 0.012 * F), segs=8, rings=4)  # brows
    eyes = b.group("eyes", "EyeDark", remesh=False, budget=0)
    for sx in (1, -1):
        core.ellipsoid(eyes, fc + P(0.04 * sx, -0.025, -0.04) * F, (0.017 * F, 0.013 * F, 0.01 * F), segs=8, rings=4)
    teeth = b.group("teeth", "Teeth", remesh=False, budget=0)
    for k in range(7):
        core.box(teeth, fc + P(-0.03 + 0.01 * k, 0.05, -0.05) * F, (0.008, 0.006, 0.01))
    spine_b = [f"spine_{k:02d}" for k in range(1, 7)]
    limb_b = [bn.name for bn in arm.data.bones if bn.name.startswith("limb")]
    gb = {"bone": spine_b + limb_b, "lath": spine_b, "plaster": limb_b, "horsehair": limb_b,
          "face": ["face", "jaw", "spine_05", "spine_06"], "eyes": ["face"], "teeth": ["jaw"]}
    crawl = [("limbA_l_01", (0, 1, 0), 0), ("limbB_l_02", (1, 0, 0), 15), ("limbB_r_02", (1, 0, 0), -15),
             ("spine_04", (0, 0, 1), 8), ("spine_05", (0, 0, 1), -8)]
    rear = [("spine_04", (-1, 0, 0), 38), ("spine_05", (-1, 0, 0), 32), ("spine_06", (-1, 0, 0), 12),
            ("limbA_l_01", (0, 1, 0), -40), ("limbA_r_01", (0, 1, 0), 40),
            ("limbA_l_02", (1, 0, 0), -40), ("limbA_r_02", (1, 0, 0), -40),
            ("limbB_l_01", (0, 1, 0), 20), ("limbB_r_01", (0, 1, 0), -20)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("lath", "eyes", "teeth", "horsehair"), pose=crawl,
        view_poses={"iso": crawl, "side": rear, "front": rear}, preview_views=("iso", "side", "front"),
        rig_type="custom_multilimb", weight_power=5.0,
        notes="Custom rig: root, spine_01..06 (rear->front), face + jaw on the underside, six limbs "
              "limb{A,B,C}_{l,r}_01..04 (each with an extra elbow). Rest pose = crawl (0.6 m). Side/front previews "
              "show the rear-up (~1.9 m) where the belly face looks at the player. Wall/ceiling crawl = rotate root. "
              "Undercroft variant: swap M_Cr_BonePlaster -> M_Cr_BoneGnawed (pinker).")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
