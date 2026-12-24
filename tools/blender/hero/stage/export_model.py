"""The hero's model file for Unity from plain arrays.

blender -b --factory-startup -noaudio -P export_model.py -- --zones DIR --skeleton skeleton.json [--bones chains.json] --out hero.fbx [--lods .5,.2,.07] [--check]

--zones   folder with <Zone>_LOD<k>.npz: V, F, N, UV0, UV1, W, bones (one name per column of W), mat (material number per face), mats (their names),
          and any shape_<name> (offset of every point) for blend shapes. Blender axes, metres, rest pose.
--bones   more bones in the format of skeleton.json (hanging things), may be given several times. Parents have to come first.
--lods    share of the triangles for every level that is not in the folder; it is made from LOD0. "none" makes nothing.
--blink   makes the shapes Blink_L and Blink_R for Body_Head (face.py), if the arrays bring none; the eyeballs are taken from Body_Eyes_LOD0.npz.
--check   reads the file back and compares bones and points with what went in.
Arms: if the skeleton has <bone>_Twist bones and the weights do not use them, the skin near the shoulder is given to UpperArm_Twist and the skin near the
wrist to LowerArm_Twist (--no-twist leaves the weights alone).
"""
import bpy, sys, os, json, glob, re, time
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return A[A.index(k) + 1] if k in A else d
def args(k): return [A[i + 1] for i, a in enumerate(A) if a == k]
SMALL = 1e-3  # weights below this are dropped; at most four stay per point (ART_DIRECTION 9.1)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = "METRIC"; s.unit_settings.scale_length = 1.0; s.render.fps = 30; return s


def armature(files, name="Armature"):
    """Armature with exactly the rest frames of the files. Returns the object and the list of bones."""
    B = [b for f in files for b in json.load(open(f))]; a = bpy.data.armatures.new(name); o = bpy.data.objects.new(name, a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); seen = {}
    for b in B:
        e = a.edit_bones.new(b["name"]); h, t = np.array(b["head"], float), np.array(b["tail"], float); m = np.array(b["frame"], float); ln = max(np.linalg.norm(t - h), .004); e.head = h; e.tail = h + m[:, 1] / np.linalg.norm(m[:, 1]) * ln; e.align_roll(Vector(m[:, 2])); e.use_connect = False; e.use_deform = b["name"] != "Root"
        if b["parent"]: e.parent = seen[b["parent"]]
        seen[b["name"]] = e
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in B: d = np.abs(np.array(a.bones[b["name"]].matrix_local)[:3, :3] - np.array(b["frame"])).max(); assert d < 2e-3, (b["name"], "frame off by", d)
    return o, B


def mesh(name, D, arm, materials):
    """One skinned mesh; points stay as they are, so normals and seams are exactly those of the arrays."""
    V, F = D["V"].astype(np.float32), D["F"].astype(np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set("material_index", D["mat"].astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for k, uv in (("UV0", "UV0"), ("UV1", "UV1")): l = me.uv_layers.new(name=k); l.data.foreach_set("uv", D[uv].astype(np.float32)[F.ravel()].ravel())
    me.uv_layers.active_index = 0; me.uv_layers[0].active_render = True
    for m in D["mats"]:
        m = str(m); materials.setdefault(m, bpy.data.materials.get(m) or bpy.data.materials.new(m)); me.materials.append(materials[m])
    me.update(); me.validate(verbose=False)
    N = D["N"].astype(np.float32); me.normals_split_custom_set_from_vertices((N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); W, names = limit(D["W"]), [str(b) for b in D["bones"]]
    for k, b in enumerate(names):
        i = np.nonzero(W[:, k] > 0)[0]
        if not len(i): continue
        g = o.vertex_groups.new(name=b); w = np.round(W[i, k], 4)
        for q in np.unique(w): g.add(i[w == q].tolist(), float(q), "REPLACE")
    shapes = [k for k in D if k.startswith("shape_")]
    if shapes:
        o.shape_key_add(name="Basis")
        for k in shapes:
            s = o.shape_key_add(name=k[6:]); s.data.foreach_set("co", (V + D[k].astype(np.float32)).ravel())
            if "n" + k in D: s = o.shape_key_add(name=k[6:] + "__n"); s.data.foreach_set("co", (V + .01 * D["n" + k].astype(np.float32)).ravel())  # FBX has no room for the normals of a shape: they travel as a shape of their own, a centimetre for one, see HeroImport.cs
        for s in o.data.shape_keys.key_blocks: s.value = 0  # new shapes start switched on, and the FBX would carry that into the game
    o.parent = arm; m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm; return o


def twist(D, B):
    """Skin near shoulder and wrist goes over to the twist bones, softly towards the elbow."""
    S = {b["name"]: b for b in B}; names = [str(b) for b in D["bones"]]; W = np.array(D["W"], np.float32); V = D["V"]
    for b in [n for n in names if n + "_Twist" in S]:
        t = b + "_Twist"
        if t in names and W[:, names.index(t)].max() > .01: continue
        if t not in names: names.append(t); W = np.column_stack([W, np.zeros(len(W), np.float32)])
        h, e = np.array(S[b]["head"]), np.array(S[b]["tail"]); u = (V - h) @ (e - h) / ((e - h) @ (e - h)); u = np.clip((u - .02) / .66, 0, 1) if "Upper" in b else np.clip((.96 - u) / .72, 0, 1); part = 1 - u * u * (3 - 2 * u); i, k = names.index(b), names.index(t); w = W[:, i].copy(); W[:, k] += w * part; W[:, i] = w * (1 - part)
    return dict(D, W=W, bones=np.array(names))


def limit(W, n=4):
    W = np.array(W, np.float32); W[W < SMALL] = 0
    if W.shape[1] > n: cut = np.partition(W, -n, axis=1)[:, -n][:, None]; W[W < cut] = 0
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def reduce(D, share):
    """A lighter level from LOD0: points of one place are welded, reduced, and split again where the layout needs it."""
    V, F = D["V"], D["F"]; key = np.unique(np.round(V / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True); first, w = key[1], key[2].ravel(); G = w[F]; ok = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2]); F, G, mt = F[ok], G[ok], D["mat"][ok]; me = bpy.data.meshes.new("low"); me.from_pydata(V[first].tolist(), [], G.tolist()); n0 = len(me.polygons)
    me.polygons.foreach_set("material_index", mt.astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(n0, bool))
    for k in ("UV0", "UV1"): l = me.uv_layers.new(name=k); l.data.foreach_set("uv", D[k].astype(np.float32)[F.ravel()].ravel())
    o = bpy.data.objects.new("low", me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new("d", "DECIMATE"); d.ratio = share; d.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); q.calc_loop_triangles(); T = np.empty(len(q.loop_triangles) * 3, np.int32); q.loop_triangles.foreach_get("loops", T); Lv = np.empty(len(q.loops), np.int32); q.loops.foreach_get("vertex_index", Lv); P = np.empty(len(q.vertices) * 3, np.float32); q.vertices.foreach_get("co", P); P = P.reshape(-1, 3); mi = np.empty(len(q.polygons), np.int32); q.polygons.foreach_get("material_index", mi); tp = np.empty(len(q.loop_triangles), np.int32); q.loop_triangles.foreach_get("polygon_index", tp); U = {}
    for k in ("UV0", "UV1"): u = np.empty(len(q.loops) * 2, np.float32); q.uv_layers[k].data.foreach_get("uv", u); U[k] = u.reshape(-1, 2)[T]
    v = Lv[T]; e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    from mathutils.kdtree import KDTree
    t = KDTree(len(V)); [t.insert(p, i) for i, p in enumerate(V.tolist())]; t.balance(); near = [t.find_n(p, 6) for p in P.tolist()]; fn = np.cross(P[v.reshape(-1, 3)[:, 1]] - P[v.reshape(-1, 3)[:, 0]], P[v.reshape(-1, 3)[:, 2]] - P[v.reshape(-1, 3)[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); nv = np.repeat(fn, 3, 0)
    # of the old points nearby take the normal that suits the side of the face (both sides of thin cloth lie close together)
    N = np.zeros((len(v), 3), np.float32); src = np.zeros(len(v), int)
    for i, (p, f) in enumerate(zip(v, nv)): c = [(q[2] - .004 * float(D["N"][q[1]] @ f), q[1]) for q in near[p]]; src[i] = min(c)[1]; N[i] = D["N"][src[i]]
    k = np.column_stack([v, src, np.round(U["UV0"] * 65536).astype(np.int64)]); _u, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return dict(V=P[v[i]], F=inv.ravel().reshape(-1, 3).astype(np.int32), N=N[i], UV0=U["UV0"][i], UV1=U["UV1"][i], W=D["W"][src[i]], bones=D["bones"], mat=mi[tp], mats=D["mats"], **{s: D[s][src[i]] for s in D if s.startswith("shape_")})


def fbx(path, objs, anim=False):
    """The settings of ART_DIRECTION 9.1."""
    for o in bpy.data.objects: o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]; os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, apply_scale_options="FBX_SCALE_ALL", global_scale=1.0, apply_unit_scale=False, axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=False, add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False, armature_nodetype="NULL",
        bake_anim=anim, bake_anim_use_all_bones=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0, mesh_smooth_type="OFF", use_mesh_modifiers=False, use_tspace=False, path_mode="STRIP", embed_textures=False, use_custom_props=False)


def model():
    t0 = time.time(); fresh(); arm, B = armature([arg("--skeleton")] + args("--bones")); known = {b["name"] for b in B}; files = {}; mats = {}; objs = [arm]; tris = {}
    for f in sorted(glob.glob(os.path.join(arg("--zones"), "*_LOD*.npz"))): z, k = re.match(r"(.+)_LOD(\d)\.npz", os.path.basename(f)).groups(); files.setdefault(z, {})[int(k)] = f
    lods = arg("--lods", ".5,.2,.07"); shares = [] if lods == "none" else [float(q) for q in lods.split(",")]
    for z, L in files.items():
        D0 = dict(np.load(L[0])); miss = [str(b) for b in D0["bones"] if str(b) not in known]; assert not miss, (z, "unknown bones", miss)
        if "--no-twist" not in A: D0 = twist(D0, B)
        if "--blink" in A and z == "Body_Head" and not any(k.startswith("shape_Blink") for k in D0):
            import face; eyes = face.eyeballs(arg("--zones")); D0.update({"shape_Blink_" + s: face.blink(D0["V"], *e, D0["F"]) for s, e in eyes.items()}); print("made lid shapes for", list(eyes))
        for k in range(1 + max(len(shares), max(L))):
            D = D0 if k == 0 else (dict(np.load(L[k])) if "--no-twist" in A else twist(dict(np.load(L[k])), B)) if k in L else reduce(D0, shares[k - 1]); n = "%s_LOD%d" % (z, k); objs.append(mesh(n, D, arm, mats)); tris[k] = tris.get(k, 0) + len(D["F"]); print("%-22s %6d triangles%s" % (n, len(D["F"]), "" if k in L else "  (made here)"), flush=True)
    out = os.path.abspath(arg("--out")); fbx(out, objs); print("MODEL", out, "%.1f MB" % (os.path.getsize(out) / 1e6), len(B), "bones", tris, "%.0fs" % (time.time() - t0), flush=True)
    if "--check" in A: check(out, B, files)


def check(path, B, files):
    fresh(); bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); M = np.array(arm.matrix_world); worst = 0
    for b in B: worst = max(worst, np.linalg.norm((M @ np.array(arm.data.bones[b["name"]].matrix_local))[:3, 3] - b["head"]))
    z = next(iter(files)); o = bpy.data.objects[z + "_LOD0"]; V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", V); V = V.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; W = np.load(files[z][0])["V"]; print("CHECK joints off by at most %.5f m; %s: %d points, box %s to %s, wanted %s to %s" % (worst, z, len(V), V.min(0).round(3), V.max(0).round(3), W.min(0).round(3), W.max(0).round(3)), flush=True)


if __name__ == "__main__": model()
