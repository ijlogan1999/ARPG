"""Import every exported creature FBX (round-trip check) and render bind-pose lineups from the game camera
(50 deg pitch, 45 deg yaw) with a 1.8 m reference box. Output: docs/art_previews/creatures/_lineup_*.png
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from crlib import core, mats, pipeline

GROUPS = {
    "regulars": ["enemy_tidebound_dockhand", "enemy_gill_gutter", "enemy_brine_spitter", "enemy_congregation_gunman",
                 "enemy_hearer", "enemy_named_nell_greeley", "enemy_grey_husk", "enemy_hue_scarecrow", "enemy_drowned_diver"],
    "beasts": ["enemy_wall_rats", "enemy_lath_crawler", "enemy_blighted_heifer", "enemy_hue_moth_swarm",
               "enemy_unseen_angle_whelp"],
    "elites": ["enemy_unseen_usher", "enemy_unseen_colour_that_walks", "enemy_elite_wreck_captain",
               "enemy_elite_lantern_deacon", "enemy_mini_orchard_father", "enemy_boss_tide_bishop",
               "enemy_boss_tide_bishop_p2", "enemy_boss_tide_bishop_p3"],
}


def import_fbx(path):
    before = set(bpy.data.objects)
    for m in bpy.data.materials:  # keep imported (flat) materials from shadowing the registry ones
        if not m.get("cr_registry") and not m.name.endswith("_imp"):
            m.name = m.name + "_imp"
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    keys = {mats.mat_name(k): k for k in mats.MATS}
    for o in new:
        if o.type == "MESH":
            if o.name.endswith("_LOD1") or "_LOD1" in o.name:
                o.hide_render = True
            for slot in o.material_slots:
                if slot.material is None:
                    continue
                base = re.sub(r"(_imp)?(\.\d+)?$", "", slot.material.name)
                if base in keys:
                    slot.material = mats.get(keys[base])
    return new


def main():
    report = {}
    for gname, ids in GROUPS.items():
        core.reset_scene()
        x = 0.0
        all_objs = []
        for eid in ids:
            base_id = eid.replace("_p2", "").replace("_p3", "")
            path = os.path.join(pipeline.ART_DIR, base_id, f"{eid}.fbx")
            if not os.path.exists(path):
                report[eid] = "missing"
                continue
            objs = import_fbx(path)
            meshes = [o for o in objs if o.type == "MESH" and not o.hide_render]
            bpy.context.view_layer.update()
            pts = pipeline.eval_points(meshes)
            lo, hi = pts.min(0), pts.max(0)
            w = max(hi[0] - lo[0], hi[1] - lo[1]) * 0.85
            roots = [o for o in objs if o.parent is None]
            d = np.array([1.0, 1.0, 0.0]) / math.sqrt(2)  # screen-horizontal axis of the 45 deg iso camera
            c = (lo + hi) / 2
            for r in roots:
                r.location.x += d[0] * (x + w / 2) - c[0]
                r.location.y += d[1] * (x + w / 2) - c[1]
            x += w + 0.35
            report[eid] = {"imported_objects": len(objs), "meshes": [o.name for o in objs if o.type == "MESH"],
                           "armature_bones": sum(len(o.data.bones) for o in objs if o.type == "ARMATURE")}
            all_objs += meshes
        bpy.context.view_layer.update()
        d = np.array([1.0, 1.0, 0.0]) / math.sqrt(2)
        pipeline.render_previews(f"_lineup_{gname}", all_objs, views=("iso",), ground_snap=False,
                                 ref_pos=tuple(d * -0.6), res=(640, 400))
    with open(os.path.join(pipeline.PREVIEW_DIR, "_lineup_import_check.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=1)[:3000])


if __name__ == "__main__":
    main()
