"""Nell Greeley, Who Sings to the Cradle (enemy_named_nell_greeley) - 1.7 m, humanoid rig.

Hearer kit, female, in a net-mender's smock, rocking an empty cradle.
Wrong: the cradle keeps rocking after she stands up -> the cradle is a separate prop FBX with its
own `cradle_rock` bone so it can animate independently.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import bmesh
import numpy as np
from crlib import core, humanoid as H, pipeline, shapes, mats, rig
from crlib.humanoid import P
from enemy_hearer import build_hearer_parts

EID = "enemy_named_nell_greeley"


def cradle(offset):
    bm = bmesh.new()
    o = np.asarray(offset, float)
    L, W, Hh = 0.9, 0.45, 0.32
    t = 0.025
    core.box(bm, o + P(0, 0, 0.14), (L, W, t))                      # floor
    for sx in (1, -1):
        core.box(bm, o + P(sx * L / 2, 0, 0.14 + Hh / 2), (t, W, Hh + (0.12 if sx > 0 else 0)))  # head/foot
        core.box(bm, o + P(0, sx * W / 2, 0.14 + Hh / 2 - 0.04), (L, t, Hh - 0.08))             # sides
    for sx in (1, -1):  # rockers
        pts = [o + P(sx * 0.33, -0.32 + 0.64 * k / 6, 0.03 + 0.06 * ((k - 3) / 3) ** 2) for k in range(7)]
        core.tube(bm, pts, [(0.012, 0.03)] * 7, sides=6, smooth=2)
        core.box(bm, o + P(sx * 0.33, 0, 0.09), (0.03, 0.04, 0.1))
    me = bpy_mesh(bm, "enemy_named_nell_greeley_cradle")
    return me


def bpy_mesh(bm, name):
    import bpy
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    core.link(ob)
    me.materials.append(mats.get("Wood"))
    core.box_uv(ob)
    return ob


def build():
    import bpy
    core.reset_scene()
    sk = H.Skel(height=1.66, shoulder=0.88, hips=1.08, girth=0.9, hand=0.92)
    s = sk.s
    arm = H.build_armature(sk)
    b = core.Builder()
    gb = build_hearer_parts(b, sk, female=True, surplice=True, stole=False, hymnal=False, smock=True)
    # headscarf knotted at the nape
    sc = b.group("scarf", "ClothRotten", voxel=0.007, disp=0.003, budget=900)
    hb = sk["Head"]; hs = s
    core.ellipsoid(sc, hb + P(0, 0.012, 0.13) * hs, (0.085 * hs, 0.1 * hs, 0.095 * hs), segs=16, rings=10)
    core.ellipsoid(sc, hb + P(0, 0.1, 0.02) * hs, (0.03 * hs, 0.025 * hs, 0.03 * hs), segs=8, rings=6)
    gb["scarf"] = ["Head"]
    # net-mending needle + scrap of net in right hand
    net = b.group("net", "Rope", remesh=False, budget=0)
    g = sk["RightHand"] + P(-0.06, -0.01, -0.03) * s
    core.box(net, g + P(0, -0.04, 0), (0.012, 0.16, 0.02))
    gb["net"] = ["RightHand"]
    cr = cradle((0.55, -0.45, 0))
    # cradle rig (one bone, rocks about the long axis)
    cr_arm = rig.make_armature([rig.BoneSpec("cradle_root", (0.55, -0.45, 0), (0.55, -0.45, 0.1), None, False),
                                rig.BoneSpec("cradle_rock", (0.55, -0.45, 0.02), (0.55, -0.45, 0.3), "cradle_root", True)],
                               name="CradleArmature")
    vg = cr.vertex_groups.new(name="cradle_rock")
    vg.add(list(range(len(cr.data.vertices))), 1.0, "REPLACE")
    rig.bind(cr, cr_arm)
    pose = H.std_pose(arms_down=62, elbow=55, fwd=40, extra=[
        ("Spine", (1, 0, 0), 12), ("Chest", (1, 0, 0), 8), ("Neck", (1, 0, 0), 15),
        ("LeftUpperArm", (0, 0, 1), -25)])

    def shape_fn(o):
        return [shapes.jaw_open(o, sk, deg=4, name="hum_strain")]
    frag, lod0, lod1 = pipeline.finish(
        EID, b, arm, group_bones=gb, rigid_groups=("stitches", "eyes", "hue", "net", "scarf"), pose=pose,
        shape_fn=shape_fn, extra_objs=[cr],
        notes="Female Hearer kit (sewn mouth, chest Hue) in a net-mender's smock + headscarf. The empty cradle is a "
              "separate prop FBX with bone cradle_rock so it keeps rocking after she stands (her wrongness).")
    path = os.path.join(pipeline.ART_DIR, EID, f"{EID}_cradle.fbx")
    pipeline.export_fbx(path, [cr_arm, cr])
    frag["props"] = [{"file": pipeline.rel(path), "tris": core.tri_count(cr), "rig": "custom (cradle_rock)",
                      "materials": ["M_Cr_Wood"]}]
    pipeline.save_fragments(EID, [frag])
    return frag


if __name__ == "__main__":
    print(build())
