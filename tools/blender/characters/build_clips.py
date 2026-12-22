"""build_clips.py - bakes clips.py to Assets/Art/Animations/Shared and lists the clips in character_manifest.json.

  blender -b --factory-startup -P tools/blender/characters/build_clips.py -- [--sheet out.png] [--only a,b] [--no-export]
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402

import anatomy  # noqa: E402
import bl  # noqa: E402
import bodyik  # noqa: E402
import charbuild  # noqa: E402
import clips  # noqa: E402
import rig  # noqa: E402

FPS = 30
MANIFEST = os.path.join(bl.REPO, "Assets/Art/Characters/character_manifest.json")
FOLDER = "Assets/Art/Animations/Shared"


def clip_list():
    out = {}
    for n, keys in clips.ACTIONS.items():
        out[n] = (1.0, False, lambda t, k=keys: clips.sample(k, t))
    for n, (length, fn) in clips.LOOPS.items():
        out[n] = (length, True, fn)
    return out


def bake(arm, body, name, length, fn):
    frames = max(6, round(length * FPS))
    arm.animation_data_create()
    act = bpy.data.actions.new("A_" + name)
    arm.animation_data.action = act
    last = {}
    for i in range(frames + 1):
        # Clips whose length is no whole number of frames keep their exact length: frames may be fractional.
        body.key(fn(i / frames), i * length * FPS / frames, last)
    return act, length * FPS


def check(body, name, fn, frames=20):
    """Feet must stay above the floor in every upright pose."""
    worst = 1.0
    for i in range(frames + 1):
        p = fn(i / frames)
        if p["body_p"] or p["body_r"] or p["body_u"]:
            continue
        M = body.solve(p)
        for s in ("Left", "Right"):
            toe = M[s + "Toes"].to_translation().z
            worst = min(worst, toe)
    return worst


def sheet(path, names, all_clips, columns=6, cell=(190, 230), model="Assets/Art/Characters/gunfighter/gunfighter.fbx"):
    """Contact sheet: one row per clip, `columns` moments, seen from the game camera's side."""
    import preview
    import numpy as np
    bl.reset_scene()
    bpy.ops.import_scene.fbx(filepath=os.path.join(bl.REPO, model))
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and "_LOD1" in o.name:
            o.hide_render = True
    body = bodyik.Body(arm)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.show_cavity = True
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = cell
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    from mathutils import Vector
    tgt = Vector((0, 0, 0.92))
    cam = preview._camera("C", tgt + Vector((-4.2, -3.6, 2.6)), tgt, ortho=2.5)
    sc.camera = cam
    rows = []
    tmp = path + ".cell.png"
    for n in names:
        length, loop, fn = all_clips[n]
        row = []
        for c in range(columns):
            t = c / columns if loop else (0.18, 0.36, 0.5, 0.6, 0.75, 1.0)[c]
            body.key(fn(t), 1, {})
            bpy.context.view_layer.update()
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            row.append(preview._load_px(tmp))
        rows.append(np.concatenate(row, axis=1))
    preview.save_png(np.concatenate(rows[::-1], axis=0), path)
    os.remove(tmp)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    all_clips = clip_list()
    names = opt("--only").split(",") if opt("--only") else list(all_clips)
    if "--no-export" not in args:
        bl.reset_scene()
        arm = rig.build_armature(anatomy.Landmarks("male", 1.80))
        body = bodyik.Body(arm)
        sc = bpy.context.scene
        sc.render.fps = FPS
        with open(MANIFEST, encoding="utf-8") as f:
            manifest = json.load(f)
        kept = [a for a in manifest["animations"] if a["id"][2:] not in names]
        for n in names:
            length, loop, fn = all_clips[n]
            low = check(body, n, fn)
            act, end = bake(arm, body, n, length, fn)
            sc.frame_start, sc.frame_end = 0, max(1, math.ceil(end))
            sc.render.fps_base = 1.0
            path = f"{FOLDER}/A_{n}.fbx"
            charbuild.export_fbx(os.path.join(bl.REPO, path), [], arm, bake_anim=True)
            kept.append(dict(id="A_" + n, file=path, length_s=round(sc.frame_end / FPS, 4), clip_s=round(length, 4), fps=FPS, loop=loop,
                             root_motion=False, events=[], hit_at=None if loop else clips.HIT, speed_mps=clips.SPEEDS.get(n),
                             unity_import="Rig: Humanoid, Avatar: Copy From Other Avatar (humanoid_base)"))
            print(f"[clips] {n} {length:.2f}s lowest toe {low:.3f}")
        manifest["animations"] = sorted(kept, key=lambda a: a["id"])
        with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, indent=1)
            f.write("\n")
    if opt("--sheet"):
        sheet(opt("--sheet"), names, all_clips)


main()
