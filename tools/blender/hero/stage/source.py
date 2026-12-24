"""The Blender file for /hero: rig, every piece in four levels, painted materials, hair, eyes and all clips as actions.

blender -b --factory-startup -noaudio -P source.py -- --zones DIR --skeleton skeleton.json --bones chains.json --bones hair_bones.json --textures DIR --out occult_scholar.blend
--textures  folder next to the .blend with T_Hero_<Sheet>_{BaseColor,Normal,MaskMap,Extra}, T_Detail_<Weave> and the hair maps, as they are delivered to the game (png or jpg)
Collections: Rig, Body, Plain, Bound set, Tweed set, Fitted (belt and bag pieces for other layers, hidden), LOD1, LOD2, LOD3 (hidden).
"""
import sys, os, glob, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy, numpy as np
import export_model as X
A = sys.argv[sys.argv.index("--") + 1:]
arg = lambda k, d=None: A[A.index(k) + 1] if k in A else d
SHOWN = dict(Body="Body_", Plain="Plain_", **{"Bound set": "Bound_", "Tweed set": "Tweed_"})


def where(z):
    if re.search(r"_[PTC]$", z) and not z.endswith("Body_P"): return "Fitted"
    return next((c for c, p in SHOWN.items() if z.startswith(p)), "Fitted")


def actions(rig, folder):
    """Every clip as an action of the rig. What hangs (hem, covers, chain, hair) is moved by springs in the game and only follows its parent here."""
    import export_clips as C
    B = [dict(name=b.name, parent=b.parent.name if b.parent else None, head=np.array(b.head_local, float), frame=np.array(b.matrix_local, float)[:3, :3]) for b in rig.data.bones]; rig.animation_data_create(); names = []
    for f in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        D = np.load(f); name = os.path.basename(f)[:-4]; ix = {str(b): i for i, b in enumerate(D["bones"])}; R, hips, root = D["R"].astype(float), D["hips"].astype(float), D["root"].astype(float); n = len(R); t = np.arange(n, dtype=np.float32); W = {}; a = bpy.data.actions.new(name); a.use_fake_user = True; slot = a.slots.new("OBJECT", rig.name); bag = a.layers.new("L").strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
        def curve(path, i, v): c = bag.fcurves.new(path, index=i); c.keyframe_points.add(n); c.keyframe_points.foreach_set("co", np.column_stack([t, v]).astype(np.float32).ravel()); c.update()
        for b in B:
            k, p, F = b["name"], b["parent"], b["frame"]; W[k] = R[:, ix[k]] if k in ix else W[p] if p else np.repeat(np.eye(3)[None], n, 0); P = W[p] if p else np.repeat(np.eye(3)[None], n, 0); rig.pose.bones[k].rotation_mode = "QUATERNION"
            if k not in ix and k != "Root": continue
            q = C.quats(np.einsum("ji,fkj,fkl,lm->fim", F, P, W[k], F))
            for i in range(4): curve('pose.bones["%s"].rotation_quaternion' % k, i, q[:, i])
            if k == "Hips": h = hips + np.column_stack([root - root[0], np.zeros(n)]); [curve('pose.bones["Hips"].location', i, v) for i, v in enumerate(((h - b["head"]) @ F).T)]
        names.append(name)
    bpy.context.scene.render.fps = 30; return names


def main():
    X.fresh(); rig, B = X.armature([arg("--skeleton")] + [A[i + 1] for i, a in enumerate(A) if a == "--bones"]); rig.name = rig.data.name = "OccultScholar_Rig"; rig.show_in_front = True; rig.data.display_type = "STICK"
    root = bpy.context.scene.collection; col = {}
    def coll(n):
        if n not in col: col[n] = bpy.data.collections.new(n); root.children.link(col[n])
        return col[n]
    def move(o, c):
        for q in list(o.users_collection): q.objects.unlink(o)
        c.objects.link(o)
    move(rig, coll("Rig")); mats = {}; n = {}
    for f in sorted(glob.glob(os.path.join(arg("--zones"), "*_LOD*.npz"))):
        z, k = re.match(r"(.+)_LOD(\d)\.npz", os.path.basename(f)).groups(); D = dict(np.load(f)); o = X.mesh("%s_LOD%s" % (z, k), D, rig, mats); o.data.uv_layers["UV0"].name = "UVMap"; o.data.uv_layers["UV1"].name = "Metres"; move(o, coll(where(z) if k == "0" else "LOD" + k)); n[k] = n.get(k, 0) + len(D["F"])
    T = arg("--textures"); files = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(T, "*.*")) if p.lower().endswith((".png", ".jpg"))}
    import assemble as M  # the same materials the review pictures were made with
    black = bpy.data.images.new("Nothing", 4, 4); black.pixels = [0, 0, 0, 1] * 16; black.pack()
    def picture(name, colour):
        s = name[:-4]; g = re.match(r"(\w+)_([CNME])$", s); t = "T_Detail_" + s[2:] if s.startswith("D_") else "T_Hero_%s_%s" % (g[1], dict(C="BaseColor", N="Normal", M="MaskMap", E="Extra")[g[2]])
        if t not in files: assert t.endswith("Extra"), "no picture " + t; return black
        im = bpy.data.images.load(files[t], check_existing=True); im.name = t; im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; return im
    M.picture = picture; done = 0
    for s, old in list(mats.items()):
        g = s.split("_"); new = None
        if len(g) == 2 and g[0] in ("Skin", "Arm", "Coat", "Kit", "Book", "Plain", "Tweed"): new = M.painted(s)
        if new: old.user_remap(new); bpy.data.materials.remove(old); new.name = s; new.use_fake_user = True; done += 1
    print("materials painted", done, "of", len(mats), "left plain:", sorted(m.name for m in bpy.data.materials if not m.name.split("_")[0] in ("Skin", "Arm", "Coat", "Kit", "Book", "Plain", "Tweed")))
    names = actions(rig, arg("--clips")) if arg("--clips") else []
    vl = bpy.context.view_layer
    for c in ("Fitted", "LOD1", "LOD2", "LOD3", "Tweed set"):
        if c in col: vl.layer_collection.children[c].hide_viewport = True; col[c].hide_render = True
    out = os.path.abspath(arg("--out")); os.makedirs(os.path.dirname(out), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
    print("SOURCE", out, "%.1f MB" % (os.path.getsize(out) / 1e6), "triangles per level", n, "clips", names, flush=True)


main()
