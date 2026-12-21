"""build_all.py - rebuild every human character asset deterministically.

Run (cloud bpy module):   /opt/bpyenv/bin/python tools/blender/characters/build_all.py
Run (desktop Blender 4.2+/5.x):  blender -b -P tools/blender/characters/build_all.py --
Options (after `--` for desktop Blender):
  --only id[,id...]     build only these characters (ids from characters.py)
  --skip-textures       reuse the PNGs already in Assets/Art/Textures/Characters
  --no-preview          skip Cycles preview renders
  --samples N           preview samples (default 24)

Outputs:
  Assets/Art/Textures/Characters/T_Char_<Family>_{BaseColor,Normal,MaskMap}.png
  Assets/Art/Characters/Shared/humanoid_base(.fbx|_female.fbx)
  Assets/Art/Characters/<id>/<id>.fbx           (mesh parts _LOD0/_LOD1 + Armature, T-pose)
  Assets/Art/Weapons/WP_<Name>.fbx
  Assets/Art/Animations/Shared/A_Shared_{Idle_Breathe,Walk}.fbx
  Assets/Art/Characters/character_manifest.json
  docs/art_previews/characters/*.png
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import anatomy  # noqa: E402
import anims  # noqa: E402
import bl  # noqa: E402
import charbuild  # noqa: E402
import characters  # noqa: E402
import materials  # noqa: E402
import preview  # noqa: E402
import rig  # noqa: E402
import texgen  # noqa: E402
import weapons  # noqa: E402

REPO = bl.REPO
TEX_DIR = os.path.join(REPO, "Assets/Art/Textures/Characters")
PREV_DIR = os.path.join(REPO, "docs/art_previews/characters")
MANIFEST = os.path.join(REPO, "Assets/Art/Characters/character_manifest.json")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    opts = dict(only=None, skip_textures=False, preview=True, samples=24)
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--only":
            opts["only"] = set(argv[i + 1].split(","))
            i += 1
        elif a == "--skip-textures":
            opts["skip_textures"] = True
        elif a == "--no-preview":
            opts["preview"] = False
        elif a == "--samples":
            opts["samples"] = int(argv[i + 1])
            i += 1
        i += 1
    return opts


def build_textures(skip):
    os.makedirs(TEX_DIR, exist_ok=True)
    out = []
    for fam in texgen.FAMILIES:
        if skip and os.path.exists(os.path.join(TEX_DIR, f"T_Char_{fam}_BaseColor.png")):
            col = texgen.FAMILIES[fam]()[0]
            mean = texgen.mean_linear(np.clip(col, 0, 1))
        else:
            _, mean = texgen.build_family(fam, TEX_DIR, preview.save_png)
        materials.FAMILY_MEAN[fam] = tuple(float(m) for m in mean)
        out.append(dict(family=fam, mean_linear=[round(float(m), 4) for m in mean],
                        files=[f"Assets/Art/Textures/Characters/T_Char_{fam}_{s}.png" for s in ("BaseColor", "Normal", "MaskMap")]))
        charbuild.log("texture", fam)
    return out


def rig_description(arm):
    def walk(b, depth, out):
        out.append(dict(name=b.name, parent=b.parent.name if b.parent else None, deform=b.use_deform,
                        humanoid=(b.name in rig.HUMANOID_MAPPED)))
        for c in b.children:
            walk(c, depth + 1, out)
    out = []
    for b in arm.data.bones:
        if b.parent is None:
            walk(b, 0, out)
    return out


def build_weapons(do_preview, samples):
    bl.reset_scene()
    materials._cache.clear()
    materials.SPECS.clear()
    info = []
    objs = []
    for name, (fn, socket, desc) in weapons.WEAPONS.items():
        o = fn()
        o.name = name
        o.data.name = name
        bl.uv_world_scale(o)
        path = os.path.join(REPO, "Assets/Art/Weapons", f"{name}.fbx")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for x in bpy.context.scene.objects:
            x.select_set(False)
        o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                                 apply_scale_options="FBX_SCALE_ALL", apply_unit_scale=False, axis_forward="-Z", axis_up="Y",
                                 use_space_transform=True, mesh_smooth_type="FACE", path_mode="STRIP", use_tspace=False)
        lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]
        hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]
        info.append(dict(id=name, file=f"Assets/Art/Weapons/{name}.fbx", socket=socket, description=desc,
                         tris=bl.tri_count(o), bounds_min=[round(x, 3) for x in lo], bounds_max=[round(x, 3) for x in hi],
                         materials=[m.name for m in o.data.materials],
                         pivot="grip centre = socket origin; +Y forward (barrel/blade), +Z thumb side (Blender axes)"))
        objs.append(o)
        charbuild.log(f"weapon {name}: {bl.tri_count(o)} tris")
    mats = list(materials.SPECS.values())
    if do_preview:
        materials.preview_mode(True)
        preview.render_object_grid(objs, os.path.join(PREV_DIR, "weapons.png"), cols=3, samples=samples)
    return info, mats


def socket_test(do_preview, samples):
    """Base body with weapons parented to the hand sockets (pivot check)."""
    if not do_preview:
        return
    spec = characters.BASES[0]
    bl.reset_scene()
    materials._cache.clear()
    lm = anatomy.Landmarks("male", 1.80)
    body, _ = charbuild.build_body(lm, 12000)
    body.data.materials.append(materials.make("M_test_Skin", "Skin", "#9A9088"))
    arm = rig.build_armature(lm)
    rig.skin_auto(body, arm)
    rev = weapons.revolver()
    tome = weapons.tome()
    for o, bone in ((rev, "prop_r"), (tome, "prop_l")):
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = bone
        # bone-parented children sit at the bone TAIL; shift back to the head
        L = arm.data.bones[bone].length
        o.matrix_parent_inverse = Matrix.Translation((0, -L, 0))
        o.location = (0, 0, 0)
    rig.reset_pose(arm)
    # aim pose: right arm forward, left arm forward-down holding the book
    rig.rotate_world(arm, "RightUpperArm", (0, 0, 1), 80)
    rig.rotate_world(arm, "RightLowerArm", (1, 0, 0), 0)
    rig.rotate_world(arm, "RightHand", (0, 1, 0), 90)
    rig.rotate_world(arm, "LeftUpperArm", (0, 1, 0), 55)
    rig.rotate_world(arm, "LeftUpperArm", (0, 0, 1), -40)
    for side in ("Left", "Right"):
        for f in ("Index", "Middle", "Ring", "Little"):
            for g in rig.SEGS:
                b = arm.pose.bones[f"{side}{f}{g}"]
                ax = (b.matrix.to_3x3() @ Vector((1, 0, 0))).normalized()
                rig.rotate_world(arm, b.name, ax, rig.finger_sign(arm, side) * (70 if g == "Proximal" else 60))
    materials.preview_mode(True)
    preview.render_turnaround([body, rev, tome], os.path.join(PREV_DIR, "socket_test.png"), samples=samples)


def build_anims(do_preview, samples, walk_chars):
    bl.reset_scene()
    materials._cache.clear()
    lm = anatomy.Landmarks("male", 1.80)
    arm = rig.build_armature(lm)
    anims.setup_scene()
    out = []
    for fn in (anims.idle, anims.walk):
        act = fn(arm)
        path = os.path.join(REPO, "Assets/Art/Animations/Shared", f"{act.name}.fbx")
        rig.reset_pose(arm)
        arm.animation_data.action = act
        charbuild.export_fbx(path, [], arm, bake_anim=True)
        out.append(dict(id=act.name, file=f"Assets/Art/Animations/Shared/{act.name}.fbx", length_s=1.0, fps=anims.FPS,
                        loop=True, root_motion=False, events=anims.EVENTS[act.name],
                        unity_import="Rig: Humanoid, Avatar: Copy From Other Avatar (humanoid_base), Loop Time on"))
        charbuild.log("anim", act.name)
    return out


def walk_strip(spec, samples):
    """Render 4 walk frames of a built character (deformation check)."""
    info, arm, objs = charbuild.build_character(dict(spec), REPO, PREV_DIR, do_preview=False)
    anims.setup_scene()
    materials.preview_mode(True)
    anims.walk(arm)
    sc = bpy.context.scene
    lod1 = [o for o in sc.objects if o.name.endswith("_LOD1")]
    for o in lod1:
        o.hide_render = True
    shown = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
    panels = []
    import tempfile
    tmp = tempfile.mkdtemp()
    for k, f in enumerate((0, 7.5, 15, 22.5)):
        sc.frame_set(int(f), subframe=f - int(f))
        p = os.path.join(tmp, f"w{k}.png")
        preview.render_turnaround(shown, p, height=info["height_m"], panel=(240, 420), samples=max(8, samples // 2),
                                  views_only=("iso3q",))
        panels.append(preview._load_px(p))
    preview.save_png(np.concatenate(panels, axis=1), os.path.join(PREV_DIR, f"walk_{spec['id']}.png"))


def lineup(ids, samples, mat_specs=None):
    """Re-import the exported FBX files (export round-trip check), pose them and
    render a colour line-up plus the 64-px black-silhouette readability test."""
    bl.reset_scene()
    materials._cache.clear()
    arms = []
    x = 0.0
    for cid in ids:
        spec = next(s for s in characters.BASES + characters.SPECS if s["id"] == cid)
        path = os.path.join(REPO, f"Assets/Art/Characters/{spec.get('folder', cid)}/{cid}.fbx")
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.fbx(filepath=path, primary_bone_axis="Y", secondary_bone_axis="X", automatic_bone_orientation=False)
        new = [o for o in bpy.context.scene.objects if o not in before]
        arm = next(o for o in new if o.type == "ARMATURE")
        for o in new:
            if o.name.endswith("_LOD1") or ".LOD1" in o.name:
                o.hide_render = True
        root = arm
        while root.parent:
            root = root.parent
        root.location.x += x
        x += 0.95
        arms.append((cid, arm, new))
    bpy.context.view_layer.update()
    for img in bpy.data.images:
        if img.filepath and not os.path.exists(bpy.path.abspath(img.filepath)):
            cand = os.path.join(TEX_DIR, os.path.basename(img.filepath))
            if os.path.exists(cand):
                img.filepath = cand
                img.reload()
    # imported materials lose the tint (FBX carries the texture only): rebuild from the manifest specs
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            if slot.material is None:
                continue
            nm = slot.material.name.split(".")[0].replace("_imported", "")
            sp = (mat_specs or {}).get(nm)
            if sp:
                if nm in bpy.data.materials and "BaseColorTex" not in (bpy.data.materials[nm].node_tree.nodes if bpy.data.materials[nm].node_tree else []):
                    bpy.data.materials[nm].name = nm + "_imported"
                slot.material = materials.make(nm, sp["family"], sp["palette_hex"], smoothness=sp.get("smoothness_override"),
                                               metallic=sp.get("metallic_override"), emission_hex=sp.get("emission_hex"),
                                               emission_strength=6.0 if sp.get("emission_hex") else 0.0)
    for cid, arm, new in arms:
        try:
            rig.pose_relaxed(arm)
        except Exception as e:  # pragma: no cover
            charbuild.log("pose failed", cid, e)
    shown = [o for _, _, new in arms for o in new if o.type == "MESH" and not o.hide_render]
    materials.preview_mode(True)
    preview.render_turnaround(shown, os.path.join(PREV_DIR, "lineup.png"), height=1.85, panel=(1600, 420),
                              samples=samples, views_only=("iso3q",))
    # silhouette: black on white, characters ~64 px tall
    sc = bpy.context.scene
    black = bpy.data.materials.new("SIL")
    black.use_nodes = True
    bsdf = black.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    bpy.context.view_layer.material_override = black
    w = int(x / 1.9 * 64 * 1.15)
    preview.render_turnaround(shown, os.path.join(PREV_DIR, "silhouettes_64px.png"), height=1.85, panel=(w, 80),
                              samples=4, views_only=("front", "iso3q"), silhouette=True)
    bpy.context.view_layer.material_override = None


def main():
    opts = parse_args()
    t0 = time.time()
    os.makedirs(PREV_DIR, exist_ok=True)
    manifest = dict(
        generated_by="tools/blender/characters/build_all.py",
        units="metres; Blender Z-up, faces -Y; FBX exported forward -Z, up Y (faces +Z in Unity)",
        texel_density="UVs are world-scaled: 1 UV unit = 1 m; 1024 px textures = 10.24 px/cm (tiling material sets)",
        material_model="HDRP Lit/Fabric: BaseColor = texture * tint_linear; MaskMap R metallic G AO B detail A smoothness; Normal OpenGL Y+",
        lods="Unity auto-LODGroup from _LOD0/_LOD1 suffixes (LOD1 = 50% collapse decimate)",
        characters=[], bases=[], weapons=[], animations=[], textures=[], rig={},
    )
    if os.path.exists(MANIFEST) and opts["only"]:
        with open(MANIFEST) as f:
            manifest = json.load(f)
    if not opts["only"] or "textures" in opts["only"]:
        manifest["textures"] = build_textures(opts["skip_textures"])
    else:
        build_textures(True)
    todo = characters.BASES + characters.SPECS
    for spec in todo:
        if opts["only"] and spec["id"] not in opts["only"]:
            continue
        info, arm, objs = charbuild.build_character(spec, REPO, PREV_DIR, opts["preview"], opts["samples"])
        key = "bases" if spec["kind"] == "base" else "characters"
        manifest[key] = [c for c in manifest.get(key, []) if c["id"] != spec["id"]] + [info]
        if spec["id"] == "humanoid_base":
            manifest["rig"] = dict(
                file=info["file"], bone_count=len(arm.data.bones), deform_bone_count=info["deform_bones"],
                rest_pose="T-pose, arms horizontal, palms down, thumbs 45 deg forward",
                bones=rig_description(arm), humanoid_mapped=rig.HUMANOID_MAPPED,
                socket_frames=rig.__doc__.split("Socket frames")[1].strip(),
                note="FBX exported with use_armature_deform_only=False so the non-deforming sockets (prop_r, prop_l, hip_socket_*, spine_socket_back, HeadTop_End, ik_*) are kept in the hierarchy.")
    if not opts["only"] or "weapons" in opts["only"]:
        winfo, wmats = build_weapons(opts["preview"], opts["samples"])
        manifest["weapons"] = winfo
        manifest["weapon_materials"] = wmats
        socket_test(opts["preview"], opts["samples"])
    if not opts["only"] or "anims" in opts["only"]:
        manifest["animations"] = build_anims(opts["preview"], opts["samples"], [])
        if opts["preview"]:
            for cid in ("humanoid_base", "occult_scholar", "gunfighter"):
                spec = next(s for s in characters.BASES + characters.SPECS if s["id"] == cid)
                walk_strip(spec, opts["samples"])
    if opts["preview"] and (not opts["only"] or "lineup" in opts["only"]):
        specs = {m["name"]: m for c in manifest["characters"] + manifest["bases"] for m in c["materials"]}
        lineup([s["id"] for s in characters.SPECS] + ["humanoid_base"], opts["samples"], specs)
    for c in manifest["characters"] + manifest["bases"]:
        c["preview"] = f"docs/art_previews/characters/{c['id']}.png"
    order = [s["id"] for s in characters.SPECS]
    manifest["characters"].sort(key=lambda c: order.index(c["id"]) if c["id"] in order else 99)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w") as f:
        json.dump(manifest, f, indent=1)
    charbuild.log(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
