"""Congregation Gunman (enemy_congregation_gunman) - 1.8 m, humanoid rig.

Silhouette: normal man; three-piece suit under a black oilskin coat, fedora, Thompson with drum.
Wrong: a pale fish-scale mask made in the cannery whose gill-slits flutter (shape key mask_gills),
seaweed-green Congregation stole over the suit. Breathing in sync is animation. Wedding ring.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, humanoid as H, pipeline, shapes
from crlib.humanoid import P

EID = "enemy_congregation_gunman"


def thompson(b, grip, s=1.0):
    """Thompson M1928 with 50-round drum. Built barrel along -Y, then turned so the barrel runs along the
    right forearm line (-X in T-pose): any arm pose that points the forearm also aims the gun."""
    import bmesh
    from mathutils import Matrix
    met0 = bmesh.new(); wood0 = bmesh.new()
    _thompson(met0, wood0, grip)
    R = Matrix.Translation(grip) @ Matrix.Rotation(-1.5708, 4, "Z") @ Matrix.Translation(-np.asarray(grip))
    for src, gname, mkey in ((met0, "gun_metal", "IronDark"), (wood0, "gun_wood", "Wood")):
        core.transform_bm(src, R)
        dst = b.group(gname, mkey, remesh=False, budget=0)
        me = __import__("bpy").data.meshes.new("tmp"); src.to_mesh(me); src.free(); dst.from_mesh(me)


def _thompson(met, wood, grip):
    g = np.asarray(grip, float)
    core.box(met, g + P(0, -0.12, 0.06), (0.04, 0.30, 0.06))           # receiver
    core.cylinder(met, g + P(0, -0.27, 0.07), g + P(0, -0.58, 0.07), 0.016, segs=8)  # barrel
    for k in range(6):  # Cutts comp / cooling fins
        y = -0.29 - 0.035 * k
        core.cylinder(met, g + P(0, y, 0.07), g + P(0, y - 0.012, 0.07), 0.022, segs=8)
    core.cylinder(met, g + P(0.0, -0.12, -0.03), g + P(0.0, -0.12, 0.03), 0.075, segs=16)  # drum (axis z)
    core.box(wood, g + P(0, 0.0, -0.04), (0.03, 0.04, 0.1), rot=(-15, 0, 0))   # pistol grip
    core.box(wood, g + P(0, -0.3, 0.0), (0.035, 0.05, 0.08), rot=(10, 0, 0))   # fore grip
    core.box(wood, g + P(0, 0.17, 0.03), (0.035, 0.26, 0.07), rot=(-8, 0, 0))  # stock


def build():
    core.reset_scene()
    sk = H.Skel(height=1.76, shoulder=1.0, girth=1.0)
    s = sk.s
    arm = H.build_armature(sk)
    b = core.Builder()
    skin = b.group("skin", "SkinPallid", voxel=0.008, disp=0.002, budget=2600)
    H.head(skin, sk, jaw=1.0)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side)
    mask = b.group("mask", "Scales", voxel=0.006, budget=1600)
    hb = sk["Head"]
    core.ellipsoid(mask, hb + P(0, -0.062, 0.085) * s, (0.07 * s, 0.045 * s, 0.085 * s), segs=16, rings=10)
    slits = b.group("mask_slits", "EyeDark", remesh=False, budget=0)
    for sx in (1, -1):
        for i in range(3):
            core.ellipsoid(slits, hb + P(0.045 * sx, -0.093 + 0.012 * i, 0.03 + 0.02 * i) * s,
                           (0.003 * s, 0.006 * s, 0.014 * s), rot=(0, 0, 35 * sx), segs=6, rings=4)
        core.ellipsoid(slits, hb + P(0.03 * sx, -0.108, 0.115) * s, (0.012 * s, 0.006 * s, 0.008 * s), segs=8, rings=4)
    suit = b.group("suit", "WoolCharcoal", voxel=0.012, disp=0.004, budget=2600)
    H.torso(suit, sk, inflate=0.015)
    for side in ("Left", "Right"):
        H.leg(suit, sk, side, inflate=0.014)
    coat = b.group("coat", "OilskinBlack", voxel=0.013, disp=0.008, disp_scale=0.25, budget=4200)
    H.torso(coat, sk, inflate=0.032, z1=sk.z("Neck") + 0.02 * s)
    for side in ("Left", "Right"):
        H.arm(coat, sk, side, inflate=0.024, cuff=0.008)
    hz = sk.z("Hips")
    H.skirt(coat, sk, hz + 0.04 * s, 0.42 * s, (0.21 * s, 0.16 * s), (0.25 * s, 0.21 * s), flare_back=0.04)
    # collar turned up
    core.tube(coat, [sk["Neck"] + P(0, 0.01, -0.04) * s, sk["Neck"] + P(0, 0.015, 0.07) * s],
              [(0.08 * s, 0.075 * s), (0.085 * s, 0.08 * s)], sides=14, smooth=1, cap0=False, cap1=False)
    b.groups["coat"]["solidify"] = 0.0
    stole = b.group("stole", "ClothStole", voxel=0.008, disp=0.004, budget=900)
    for sx in (1, -1):
        core.tube(stole, [sk["Neck"] + P(0.07 * sx, 0.04, -0.03) * s, sk["Neck"] + P(0.09 * sx, -0.08, -0.08) * s,
                          P(0.08 * sx * s, -0.17 * s, sk.z("Chest")), P(0.075 * sx * s, -0.2 * s, hz - 0.05 * s)],
                  [(0.035 * s, 0.008), (0.04 * s, 0.008), (0.042 * s, 0.008), (0.045 * s, 0.008)], sides=8, xref=(1, 0, 0))
    hat = b.group("hat", "WoolBlack", voxel=0.007, budget=900)
    H.hat_fedora(hat, sk)
    shoes = b.group("shoes", "LeatherBlack", voxel=0.009, budget=700)
    for side in ("Left", "Right"):
        H.foot(shoes, sk, side)
    ring = b.group("ring", "Gold", remesh=False, budget=0)
    rf = sk["LeftRing"]
    core.tube(ring, [rf[0] + (rf[1] - rf[0]) * 0.4, rf[0] + (rf[1] - rf[0]) * 0.6], [0.011 * s, 0.011 * s], sides=8, smooth=1)
    grip = sk["RightHand"] + P(-0.05, 0, -0.02) * s
    thompson(b, grip, s)
    gb = {"suit": H.TORSO + H.LEGS, "coat": H.TORSO + ["Neck"] + H.ARMS + H.THIGHS, "stole": H.TORSO + ["Neck"],
          "hat": ["Head"], "mask": ["Head"], "mask_slits": ["Head"], "shoes": H.LEGS, "ring": ["LeftRingProximal"],
          "gun_metal": ["RightHand"], "gun_wood": ["RightHand"]}
    pose = [("RightUpperArm", (0, 1, 0), -72), ("RightUpperArm", (0, 0, 1), 30), ("RightLowerArm", (1, 0, 0), -80),
            ("LeftUpperArm", (0, 1, 0), 55), ("LeftUpperArm", (0, 0, 1), -55), ("LeftLowerArm", (1, 0, 0), -60),
            ("LeftLowerArm", (0, 0, 1), -30),
            ("Spine", (0, 0, 1), -12), ("LeftUpperLeg", (1, 0, 0), -8), ("RightUpperLeg", (1, 0, 0), 8)]

    def shape_fn(o):
        w = shapes.gmask(o, "mask_slits").astype(float)
        return [shapes.push(o, "mask_gills", w, 0.004 * s)]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("hat", "mask", "mask_slits", "gun_metal", "gun_wood", "ring"),
        pose=pose, shape_fn=shape_fn,
        notes="Thompson is baked into the mesh rigid to RightHand (muzzle ~0.58 m along hand -Y; use prop_r for "
              "muzzle-flash VFX offset). Mask is Scales material; slits shape key mask_gills flutters when idle. "
              "Bottle bomb (z04+) is a separate prop owned by Props.")
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
