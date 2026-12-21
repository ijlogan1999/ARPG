"""The Wreck-Captain, Skipper Amos Teague (enemy_elite_wreck_captain) - 2.5 m, humanoid rig (elite).

Silhouette: huge drowned skipper in an oilskin and cork life-vest, a boat gaff, a kedge anchor on a
chain over his shoulder, a whisky-crate lid nailed to his back as armour.
Wrong: his crew is inside him - when he opens his mouth to foghorn you see several faces in his
throat singing in harmony (faces live inside the head volume; shape key `foghorn_open` reveals them).
Seaweed in his beard.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import math
import numpy as np
from crlib import core, humanoid as H, pipeline, shapes, rig
from crlib.humanoid import P

EID = "enemy_elite_wreck_captain"


def build():
    core.reset_scene()
    sk = H.Skel(height=2.38, shoulder=1.25, hips=1.15, girth=1.4, arm=1.05, hand=1.25, head=1.05)
    s = sk.s
    hb = sk["Head"]; hs = s * sk.head_scale
    anchor_top = sk["UpperChest"] + P(0.1, 0.3, 0.05) * s
    extra = rig.chain("anchor", [anchor_top, anchor_top + P(0, 0.05, -0.55) * s], "UpperChest", zaxis=(0, -1, 0))
    arm = H.build_armature(sk, extra=extra)
    b = core.Builder()
    skin = b.group("skin", "SkinDrowned", voxel=0.011, disp=0.005, disp_scale=0.05, budget=4800)
    H.head(skin, sk, jaw=1.2, brow=1.2, cranium=1.0)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side, scale=1.25, finger_r=0.011)
    beard = b.group("beard", "Hair", voxel=0.01, disp=0.01, disp_scale=0.04, budget=1600)
    core.ellipsoid(beard, hb + P(0, -0.06, 0.02) * hs, (0.075 * hs, 0.06 * hs, 0.08 * hs), segs=14, rings=10)
    core.ellipsoid(beard, hb + P(0, -0.07, -0.05) * hs, (0.06 * hs, 0.05 * hs, 0.07 * hs), segs=12, rings=8)
    kelp = b.group("kelp", "Seaweed", remesh=False, budget=0)
    rng = np.random.default_rng(12)
    for k in range(9):
        c = hb + P(rng.uniform(-0.06, 0.06), -0.09, rng.uniform(-0.08, 0.04)) * hs
        core.tube(kelp, [c, c + P(rng.uniform(-0.03, 0.03), -0.02, -0.1) * hs, c + P(rng.uniform(-0.05, 0.05), -0.01, -0.22) * hs],
                  [(0.012 * hs, 0.003), (0.014 * hs, 0.003), (0.004, 0.002)], sides=4, smooth=2, xref=(1, 0, 0))
    # the crew: faces packed inside his throat/mouth (hidden until the jaw opens)
    crew = b.group("crew", "SkinDrownedPale", remesh=False, budget=0)
    crew_eyes = b.group("crew_eyes", "EyeDark", remesh=False, budget=0)
    for k, (x, y, z) in enumerate(((0.0, -0.045, 0.045), (-0.03, -0.02, 0.035), (0.03, -0.02, 0.04), (0.0, 0.0, 0.02),
                                   (-0.015, 0.02, 0.0))):
        c = hb + P(x, y, z) * hs
        core.ellipsoid(crew, c, (0.018 * hs, 0.012 * hs, 0.022 * hs), segs=10, rings=6)
        for sx in (1, -1):
            core.ellipsoid(crew_eyes, c + P(0.007 * sx, -0.011, 0.006) * hs, (0.003 * hs,) * 3, segs=5, rings=3)
        core.ellipsoid(crew_eyes, c + P(0, -0.011, -0.008) * hs, (0.005 * hs, 0.003 * hs, 0.006 * hs), segs=6, rings=3)
    cap = b.group("cap", "WoolNavy", voxel=0.008, budget=1000)
    core.tube(cap, [hb + P(0, 0.0, 0.16) * hs, hb + P(0, 0.0, 0.24) * hs], [(0.085 * hs, 0.1 * hs), (0.095 * hs, 0.11 * hs)],
              sides=16, smooth=1)
    core.ellipsoid(cap, hb + P(0, -0.1, 0.165) * hs, (0.07 * hs, 0.06 * hs, 0.01 * hs), rot=(12, 0, 0), segs=12, rings=4)
    coat = b.group("coat", "OilskinGreen", voxel=0.016, disp=0.014, disp_scale=0.3, budget=7000)
    H.torso(coat, sk, inflate=0.035, belly=0.06, chest=1.1, z1=sk.z("Neck") + 0.02 * s)
    for side in ("Left", "Right"):
        H.arm(coat, sk, side, inflate=0.028, cuff=0.012, swell=0.006)
    hz = sk.z("Hips")
    H.skirt(coat, sk, hz + 0.05 * s, 0.44 * s, (0.25 * s, 0.19 * s), (0.29 * s, 0.24 * s), flare_back=0.06)
    trousers = b.group("trousers", "WoolBrown", voxel=0.014, budget=1600)
    for side in ("Left", "Right"):
        H.leg(trousers, sk, side, inflate=0.015)
    boots = b.group("boots", "Rubber", voxel=0.012, budget=1200)
    for side in ("Left", "Right"):
        H.foot(boots, sk, side, scale=1.15, boot_h=0.32, inflate=0.008)
    cork = b.group("cork", "Cork", voxel=0.01, disp=0.004, budget=3000)
    for row, z in enumerate((sk.z("Chest") + 0.02 * s, sk.z("UpperChest") + 0.0 * s)):
        for k in range(10):
            a = math.radians(-70 + 140 * k / 9) - math.pi / 2
            core.box(cork, P(0.3 * math.cos(a) * s, 0.235 * math.sin(a) * s, z), (0.11 * s, 0.07 * s, 0.11 * s),
                     rot=(0, 0, math.degrees(a) + 90))
    crate = b.group("crate_lid", "Wood", remesh=False, budget=0, flat=True)
    for k in range(4):
        core.box(crate, P(0, 0.29 * s, sk.z("Chest") + (k - 1.5) * 0.11 * s), (0.5 * s, 0.03 * s, 0.1 * s), rot=(-8, 0, (k - 1.5) * 2))
    core.box(crate, P(0.16 * s, 0.31 * s, sk.z("Chest")), (0.06 * s, 0.025 * s, 0.46 * s))
    core.box(crate, P(-0.16 * s, 0.31 * s, sk.z("Chest")), (0.06 * s, 0.025 * s, 0.46 * s))
    iron = b.group("iron", "Iron", remesh=False, budget=0)
    for x in (0.16, -0.16):
        for zz in (-0.18, 0.0, 0.18):
            core.ellipsoid(iron, P(x * s, 0.33 * s, sk.z("Chest") + zz * s), (0.012 * s,) * 3, segs=5, rings=3)
    # kedge anchor hanging on the back, chain over the left shoulder down to the belt
    an = b.group("anchor", "Iron", remesh=False, budget=0)
    a0 = anchor_top + P(0, 0.06, 0) * s
    core.cylinder(an, a0, a0 + P(0, 0, -0.85) * s, 0.03 * s, segs=8)                       # shank
    core.tube(an, [a0 + P(0, 0, 0.05) * s + P(0.07 * math.cos(t), 0.0, 0.07 * math.sin(t)) * s for t in np.linspace(0, 6.28, 11)],
              [0.015 * s] * 11, sides=6, smooth=1, cap0=False, cap1=False)                 # ring
    core.cylinder(an, a0 + P(-0.22, 0, -0.1) * s, a0 + P(0.22, 0, -0.1) * s, 0.022 * s, segs=6)  # stock
    crown = a0 + P(0, 0, -0.85) * s
    for sx in (1, -1):
        core.tube(an, [crown, crown + P(0.18 * sx, 0, 0.05) * s, crown + P(0.28 * sx, 0, 0.22) * s],
                  [0.03 * s, 0.028 * s, 0.01 * s], sides=6, smooth=2)
        core.ellipsoid(an, crown + P(0.27 * sx, 0, 0.16) * s, (0.06 * s, 0.015 * s, 0.08 * s), rot=(0, -30 * sx, 0), segs=8, rings=4)
    chain = b.group("chain", "IronDark", remesh=False, budget=0)
    cpts = core.catmull([a0 + P(0, 0, 0.05) * s, sk["LeftUpperArm"] + P(-0.05, 0.12, 0.14) * s,
                         sk["LeftUpperArm"] + P(-0.06, -0.16, 0.1) * s, P(0.15 * s, -0.3 * s, hz + 0.05 * s)], 5)
    for k in range(len(cpts) - 1):
        c = (cpts[k] + cpts[k + 1]) / 2
        d = cpts[k + 1] - cpts[k]
        rot = (0, 0, 0) if k % 2 else (0, 90, 0)
        core.ellipsoid(chain, c, (0.03 * s, 0.03 * s, 0.03 * s), rot=rot, segs=6, rings=4)
    # boat gaff (long pole, fist grip along Y)
    g = sk["RightHand"] + P(-0.06, 0, -0.01) * s
    pole = b.group("gaff_pole", "Wood", remesh=False, budget=0)
    core.cylinder(pole, g + P(0, 0.8, 0) * s, g + P(0, -1.3, 0) * s, 0.022 * s, segs=8)
    hook = b.group("gaff_hook", "Iron", remesh=False, budget=0)
    H.gaff_hook(hook, g + P(0, -1.3, 0) * s, (0, -1, 0), length=0.18 * s, hook_r=0.13 * s, r=0.022 * s)
    eyes = b.group("eyes", "Hue", remesh=False, budget=0)
    H.eyes(eyes, sk, r=0.012, spread=1.05)
    gb = {"coat": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS, "trousers": ["Hips"] + H.LEGS, "boots": H.LEGS,
          "cork": H.TORSO, "crate_lid": ["UpperChest", "Chest"], "iron": ["Chest", "UpperChest"],
          "anchor": ["anchor_01"], "chain": H.TORSO + ["LeftShoulder", "LeftUpperArm"], "beard": ["Head", "Jaw"],
          "kelp": ["Jaw"], "crew": ["Head"], "crew_eyes": ["Head"], "cap": ["Head"], "eyes": ["Head"],
          "gaff_pole": ["RightHand"], "gaff_hook": ["RightHand"]}
    rigid = ("crate_lid", "iron", "anchor", "cap", "eyes", "gaff_pole", "gaff_hook", "crew", "crew_eyes", "kelp")
    pose = H.std_pose(arms_down=66, elbow=40, fwd=12, extra=[("Neck", (1, 0, 0), 8), ("Spine", (1, 0, 0), 6),
                                                              ("LeftUpperLeg", (1, 0, 0), -8)])

    def shape_fn(o):
        k = shapes.jaw_open(o, sk, deg=42, name="foghorn_open", extra_drop=0.03 * s)
        return [k]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=rigid, pose=pose, shape_fn=shape_fn, bone_radius={"Head": 0.06},
        notes="Elite on the shared humanoid rig at ~1.32x scale (+ non-mapped anchor_01 bone for the hanging kedge "
              "anchor; anchor_throw uses it). Crew faces sit inside the head volume and are revealed by the jaw: use "
              "shape key foghorn_open (and Jaw bone). Crate lid nailed to the back is rigid to the chest.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
