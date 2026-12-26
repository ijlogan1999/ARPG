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
    if re.search(r"_[PTCB]$", z) and not z.endswith("Body_P"): return "Fitted"
    return next((c for c, p in SHOWN.items() if z.startswith(p)), "Fitted")


def actions(rig, folder):
    """Every clip as an action of the rig, with everything that hangs (hem, collar, chain, book, hair) as the springs of the game move it, for the set she wears here."""
    import export_clips as C, posed
    B = [dict(name=b.name, parent=b.parent.name if b.parent else None, head=np.array(b.head_local, float), frame=np.array(b.matrix_local, float)[:3, :3]) for b in rig.data.bones]; rig.animation_data_create(); names = []; st = posed.Stage(look="a"); keys = sorted({k for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys for k in o.data.shape_keys.key_blocks.keys()[1:]})
    for f in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        name = os.path.basename(f)[:-4]; n = len(np.load(f)["R"]); Q = st.play(name, [i / 30 for i in range(n)]); t = np.arange(n, dtype=np.float32); one = np.repeat(np.eye(3)[None], n, 0); w = np.array([[posed.drive(q).get(k, 0.0) for k in keys] for q in Q]); W = {}
        act = bpy.data.actions.new(name); act.use_fake_user = True; act.use_cyclic = name in ("idle", "walk", "run"); slot = act.slots.new("OBJECT", rig.name); bag = act.layers.new("Layer").strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
        def curve(path, i, v): c = bag.fcurves.new(path, index=i); c.keyframe_points.add(n); c.keyframe_points.foreach_set("co", np.column_stack([t, v]).astype(np.float32).ravel()); c.update()
        for b in B:  # a matrix (R, t) moves points of the bind pose: x -> R x + t
            k, p, F, h = b["name"], b["parent"], b["frame"], b["head"]; up = W[p] if p else (one, np.zeros((n, 3)), np.ones(n))
            if k in Q[0]: R, o = np.array([q[k][0] for q in Q]), np.array([q[k][1] for q in Q]); z = np.cbrt(np.linalg.det(R)); W[k] = (R / z[:, None, None], o, z)
            else: W[k] = up
            R, o, z = W[k]; q = C.quats(np.einsum("ji,fkj,fkl,lm->fim", F, up[0], R, F)); at = np.einsum("fkj,fk->fj", up[0], (R * z[:, None, None]) @ h + o - up[1]) / up[2][:, None]; at = (at - h) @ F; pb = rig.pose.bones[k]; pb.rotation_mode = "QUATERNION"; path = 'pose.bones["%s"].' % k
            if np.abs(q - [1, 0, 0, 0]).max() > 1e-5: [curve(path + "rotation_quaternion", i, q[:, i]) for i in range(4)]
            if np.abs(at).max() > 1e-4: [curve(path + "location", i, at[:, i]) for i in range(3)]
            if np.abs(z / up[2] - 1).max() > 1e-3: [curve(path + "scale", i, z / up[2]) for i in range(3)]
        for i, k in enumerate(keys):
            if not k.startswith("Blink"): curve('["%s"]' % k, 0, w[:, i])
        names.append(name)
    for k in keys:
        rig[k] = 0.0; rig.id_properties_ui(k).update(min=0.0, max=1.0, description="share of the correcting shape %s: set by the clips, from the direction of the bone" % k)
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.data.shape_keys: continue
        for q in o.data.shape_keys.key_blocks[1:]: d = q.driver_add("value").driver; d.type = "SUM"; v = d.variables.new(); v.name = "v"; v.targets[0].id = rig; v.targets[0].data_path = '["%s"]' % q.name
    bpy.context.scene.render.fps = 30; rig.animation_data.action = bpy.data.actions["idle"]; rig.animation_data.action_slot = bpy.data.actions["idle"].slots[0]; bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, 216; return names


def hairlook(folder):
    """Hair and eyes with the materials of the review pictures."""
    import importlib.util
    a, sys.argv = sys.argv, ["x", "--"]; sp = importlib.util.spec_from_file_location("hairlook", os.path.join(os.path.dirname(HERE), "hair", "look.py")); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H); sys.argv = a; H.TEX = folder
    def shade():  # the soft shadow of the lids on the eye: in the game a picture, not colours of points
        m = H.shade_material(); nt, b = H.nodes(m); t = H.tex(nt, "T_Eye_Shadow.png", False); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"]); return m
    for n, f in dict(Hair_Hair=H.hair_material, Eyes_Eye=H.eye_material, Eyes_Cornea=lambda: H.clear("Eyes_Cornea", .012), Eyes_Tear=lambda: H.clear("Eyes_Tear", .03, 1.34), Eyes_Shadow=shade).items():
        old = bpy.data.materials.get(n)
        if not old: continue
        old.name = n + "_old"; new = f(); old.user_remap(new); bpy.data.materials.remove(old); new.name = n; new.use_fake_user = True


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
        z, k = re.match(r"(.+)_LOD(\d)\.npz", os.path.basename(f)).groups(); D = {q: v for q, v in np.load(f).items() if not q.startswith("nshape_")}; o = X.mesh("%s_LOD%s" % (z, k), D, rig, mats); o.data.uv_layers["UV0"].name = "UVMap"; o.data.uv_layers["UV1"].name = "Metres"; move(o, coll(where(z) if k == "0" else "LOD" + k)); n[k] = n.get(k, 0) + len(D["F"])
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
    hairlook(T); names = actions(rig, arg("--clips")) if arg("--clips") else []
    vl = bpy.context.view_layer
    for c in ("Fitted", "LOD1", "LOD2", "LOD3", "Tweed set", "Plain"):
        if c in col: vl.layer_collection.children[c].hide_viewport = True; col[c].hide_render = True
    import zones as Zs; worn = {q + "_LOD0" for q in list(Zs.LOOKS["a"]) + ["Body_Hair", "Body_Eyes"]}
    for o in list(col["Body"].objects) + list(col["Bound set"].objects): o.hide_render = o.name not in worn; o.hide_set(o.name not in worn)  # the hand inside the glove, the strap that is only needed without the belt
    out = os.path.abspath(arg("--out")); os.makedirs(os.path.dirname(out), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
    print("SOURCE", out, "%.1f MB" % (os.path.getsize(out) / 1e6), "triangles per level", n, "clips", names, flush=True)


main()
