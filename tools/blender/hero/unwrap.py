"""blender -b -P unwrap.py: her skin cut open along the seams of unwrap_prep.py and laid flat, in metres, for all four levels of the body.  -> hero/work/game/unwrap.npz"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, bmesh, numpy as np
G = os.path.join(hl.WORK, "game"); D = np.load(os.path.join(G, "unwrap_in.npz")); hl.reset(); S = D["S"]; st = np.append(0, np.cumsum(S)); F = D["F"]; see = D["see"]; V = D["V"]
def make(name, faces, V):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [F[st[k]:st[k + 1]].tolist() for k in faces]); me.uv_layers.new(name="UVMap"); me.update(); o = hl.link(bpy.data.objects.new(name, me)); return o
UV = np.zeros((len(F), 2)); seams = {tuple(sorted(q)) for q in D["seam"].tolist()}
for c in np.unique(D["comp"][see]):
    faces = np.nonzero(see & (D["comp"] == c))[0]
    if len(faces) < 50: see[faces] = False; continue
    o = make("c%d" % c, faces, V); me = o.data; bpy.context.view_layer.objects.active = o; o.select_set(True)
    for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in seams
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", fill_holes=True, margin=0.0); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", fill_holes=True, margin=0.0, no_flip=True, iterations=60, use_weights=False)
    bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); u = u.reshape(-1, 2); k = 0
    for f in faces: n = S[f]; UV[st[f]:st[f + 1]] = u[k:k + n]; k += n
B = np.load(os.path.join(hl.WORK, "base.npz")); P3 = B["P3"]; o = make("all", range(len(S)), P3[B["L0"]]); o.data.uv_layers[0].data.foreach_set("uv", UV.astype(np.float32).reshape(-1)); ss = o.modifiers.new("s", "SUBSURF"); ss.subdivision_type = "SIMPLE"; ss.uv_smooth = "NONE"; out = dict(UV0=UV, see0=see)
o.data.attributes.new("seen", "FLOAT", "FACE").data.foreach_set("value", see.astype(np.float32)); o.data.attributes.new("face", "INT", "FACE").data.foreach_set("value", np.arange(len(S), dtype=np.int32))
for lv in (1, 2, 3):
    ss.levels = ss.render_levels = lv; bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); q = np.empty(len(me.polygons), np.int32); me.attributes["face"].data.foreach_get("value", q); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    out["UV%d" % lv] = u.reshape(-1, 4, 2); out["own%d" % lv] = q; vi = vi.reshape(-1, 4); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); e.to_mesh_clear(); F_ = B["F"] if lv == 3 else B["L%d" % lv][B["F%d" % lv].reshape(-1, 4)]; print("level", lv, len(q), "corner mismatch to the sculpt, max", np.abs(co[vi] - P3[F_]).max())
np.savez(os.path.join(G, "unwrap.npz"), **out); print("UNWRAP ok")
