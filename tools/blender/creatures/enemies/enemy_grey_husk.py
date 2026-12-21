"""Grey Husk (enemy_grey_husk) - 1.7 m, humanoid rig.

Silhouette: farmhand in overalls, slack, head tilted back, a hoe it has forgotten how to use.
Wrong: completely grey like ash/old newsprint (skin AND clothes), crumbling (cracked SkinAsh,
chunks missing at the shoulder), eyes are holes with faint Hue deep inside. Dust trails = VFX.
Variant `_wife`: farm wife in a greyed print dress (same rig, same clips).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from crlib import core, humanoid as H, pipeline
from crlib.humanoid import P

EID = "enemy_grey_husk"


def husk(variant):
    core.reset_scene()
    wife = variant == "wife"
    sk = H.Skel(height=1.70 if not wife else 1.62, girth=0.92 if not wife else 0.86,
                shoulder=1.0 if not wife else 0.88, hips=1.0 if not wife else 1.1)
    s = sk.s
    arm = H.build_armature(sk)
    b = core.Builder()
    skin = b.group("skin", "SkinAsh", voxel=0.008, disp=0.008, disp_scale=0.03, budget=3200)
    H.head(skin, sk, jaw=0.95, brow=0.6)
    for side in ("Left", "Right"):
        H.hand(skin, sk, side)
        j = sk.j
        core.tube(skin, [j[side + "LowerArm"], j[side + "Hand"]], [0.04 * s, 0.03 * s], sides=10, smooth=1)
        if wife:
            core.tube(skin, [j[side + "LowerLeg"], j[side + "Foot"]], [0.045 * s, 0.03 * s], sides=10, smooth=1)
    # eye holes: dark recessed sockets with a faint Hue point deep inside
    holes = b.group("holes", "EyeDark", remesh=False, budget=0)
    H.eyes(holes, sk, r=0.017, yoff=0.004)
    hue = b.group("hue", "Hue", remesh=False, budget=0)
    H.eyes(hue, sk, r=0.004, yoff=0.0)
    cloth = b.group("clothes", "AshCloth", voxel=0.012, disp=0.008, disp_scale=0.12, budget=3400)
    H.torso(cloth, sk, inflate=0.012, chest=0.95)
    for side in ("Left", "Right"):
        H.arm(cloth, sk, side, inflate=0.01, to="Elbow")  # rolled sleeves
    hz = sk.z("Hips")
    if wife:
        H.skirt(cloth, sk, hz + 0.08 * s, 0.3 * s, (0.19 * s, 0.15 * s), (0.25 * s, 0.22 * s), flare_back=0.02)
        apron = b.group("apron", "ClothRotten", voxel=0.01, disp=0.006, budget=900)
        core.box(apron, P(0, -0.17 * s, hz - 0.1 * s), (0.3 * s, 0.03 * s, 0.55 * s))
    else:
        ov = b.group("overalls", "ClothOveralls", voxel=0.012, disp=0.006, budget=2400)
        H.torso(ov, sk, inflate=0.024, z1=sk.z("Chest") + 0.02 * s)
        core.box(ov, P(0, -0.13 * s, sk.z("Chest") + 0.06 * s), (0.22 * s, 0.03 * s, 0.18 * s))  # bib
        for sx in (1, -1):
            core.tube(ov, [P(0.08 * sx * s, -0.13 * s, sk.z("Chest") + 0.14 * s), P(0.1 * sx * s, -0.02 * s, sk.z("Neck") - 0.02 * s),
                           P(0.08 * sx * s, 0.12 * s, sk.z("Chest"))], [0.012 * s] * 3, sides=6, smooth=2)
        for side in ("Left", "Right"):
            H.leg(ov, sk, side, inflate=0.02)
    shoes = b.group("shoes", "AshCloth", voxel=0.009, budget=700)
    for side in ("Left", "Right"):
        H.foot(shoes, sk, side, scale=0.95 if wife else 1.0, boot_h=0.0 if wife else 0.1)
    tool = b.group("tool", "Wood", remesh=False, budget=0)
    blade = b.group("tool_iron", "Iron", remesh=False, budget=0)
    g = sk["LeftHand"] + P(0.05, 0, -0.01) * s
    if wife:  # a carpet beater / ladle she has forgotten
        core.cylinder(tool, g + P(0, 0.06, 0), g + P(0, -0.32, 0), 0.012 * s, segs=6)
        core.ellipsoid(tool, g + P(0, -0.38, 0), (0.035 * s, 0.05 * s, 0.015 * s), segs=8, rings=4)
    else:  # hoe dragged by the end of the handle
        core.cylinder(tool, g + P(0, 0.1, 0), g + P(0, -1.25, 0) * s, 0.016 * s, segs=8)
        core.box(blade, g + P(0, -1.25 * s, -0.08 * s), (0.16 * s, 0.012 * s, 0.12 * s))
    gb = {"clothes": H.TORSO + ["Neck"] + H.ARMS + H.LEGS, "overalls": H.TORSO + H.LEGS, "apron": H.TORSO + H.THIGHS,
          "shoes": H.LEGS, "holes": ["Head"], "hue": ["Head"], "tool": ["LeftHand"], "tool_iron": ["LeftHand"]}
    pose = H.std_pose(arms_down=80, elbow=8, fwd=4, extra=[
        ("Neck", (-1, 0, 0), 25), ("Head", (-1, 0, 0), 28), ("Head", (0, 1, 0), 8),
        ("UpperChest", (1, 0, 0), 8), ("LeftShoulder", (0, 1, 0), 6), ("RightShoulder", (0, 1, 0), -10),
        ("LeftUpperArm", (0, 0, 1), -10)])
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("holes", "hue", "tool", "tool_iron"), pose=pose,
        file_tag="" if not wife else "_wife",
        notes="Everything grey (SkinAsh + AshCloth); MaskMap B of SkinAsh = crack mask for faint Hue leaks. "
              "Eye holes M_Cr_EyeDark with a tiny M_Hue point deep inside. Crumbling/dust trail and Ash Burst "
              "on death are VFX. " + ("Farm-wife variant (print dress, apron)." if wife else "Farmhand (overalls, hoe)."))
    return frag


def build():
    frags = [husk("hand"), husk("wife")]
    pipeline.save_fragments(EID, frags)
    return frags


if __name__ == "__main__":
    print(build())
