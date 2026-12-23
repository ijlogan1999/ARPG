"""Blender Studio 'realistic' woman and man (CC0, same topology) -> arrays at full sculpt resolution.

Writes hero/work/base.npz: VF, VM (level 3 positions), F (quads), UV (per corner), L0/L1/L2 = indices of the
coarser levels inside level 3, with their faces and corner UVs. Eyes are stored separately.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils.kdtree import KDTree
hl.reset()
p = os.path.join(hl.WORK, "src", "hbm", "human_base_meshes_bundle.blend")
names = ["GEO-body_female_realistic", "GEO-body_male_realistic"]
with bpy.data.libraries.load(p, link=False) as (a, b):
    b.objects = [n for n in a.objects if any(n.startswith(k) for k in names) or n in ("Jaw - Realistic", "Eye - Realistic")]
for o in b.objects: hl.link(o)
bpy.context.view_layer.update()


def arrays(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg); me = e.to_mesh()
    n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v)
    f = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", f)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", ls)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv)
    e.to_mesh_clear()
    return v.reshape(-1, 3), f, ls, uv.reshape(-1, 2)


out = {}
for key, nm in (("VF", names[0]), ("VM", names[1])):
    o = bpy.data.objects[nm]
    m = [m for m in o.modifiers if m.type == "MULTIRES"][0]
    m.levels = m.render_levels = m.sculpt_levels = 3
    bpy.context.view_layer.update()
    v, f, ls, uv = arrays(o)
    print(key, v.shape, set(ls.tolist()), v.min(0), v.max(0), o.matrix_world.translation[:])
    out[key] = v
    if key == "VF":
        assert set(ls.tolist()) == {4}
        out["F"], out["UV"] = f.reshape(-1, 4), uv.reshape(-1, 4, 2)
        base = o
# level index maps through a SIMPLE subdivision, where coarser vertices keep their exact place
b = base.copy(); b.data = base.data.copy(); hl.link(b)
for m in list(b.modifiers): b.modifiers.remove(m)
ss = b.modifiers.new("s", "SUBSURF"); ss.subdivision_type = "SIMPLE"
def lev(k):
    ss.levels = ss.render_levels = k; bpy.context.view_layer.update(); return arrays(b)
v3 = lev(3)[0]; out["P3"] = v3; out["P1"] = lev(1)[0]; kd = KDTree(len(v3))
for i, q in enumerate(v3): kd.insert(q, i)
kd.balance()
for k in (0, 1, 2):
    v, f, ls, uv = lev(k)
    idx = np.array([kd.find(q)[1] for q in v]); err = np.linalg.norm(v3[idx] - v, axis=1).max()
    print("L%d" % k, len(v), len(ls), "err", err, "unique", len(np.unique(idx)) == len(v), "sizes", np.unique(ls, return_counts=True))
    out[f"L{k}"], out[f"F{k}"], out[f"S{k}"], out[f"UV{k}"] = idx, f, ls, uv
# the man's mesh lists some edges the other way round: match his level 3 points to hers through equal coarse shapes
mb = bpy.data.objects[names[1]].copy(); mb.data = mb.data.copy(); hl.link(mb)
for m in list(mb.modifiers): mb.modifiers.remove(m)
co = np.empty(len(base.data.vertices) * 3, np.float32); base.data.vertices.foreach_get("co", co)
mb.data.vertices.foreach_set("co", co); mb.data.update()
s2 = mb.modifiers.new("s", "SUBSURF"); s2.subdivision_type = "SIMPLE"; s2.levels = 3
bpy.context.view_layer.update()
w3 = arrays(mb)[0]; kd = KDTree(len(w3))
for i, q in enumerate(w3): kd.insert(q, i)
kd.balance()
hit = [kd.find(q) for q in v3]; perm = np.array([h[1] for h in hit]); print("match err", max(h[2] for h in hit), "unique", len(np.unique(perm)) == len(perm))
out["VM"] = out["VM"][perm]
for o in bpy.data.objects:
    if o.type == "MESH" and (".eye." in o.name or o.name.startswith(("Jaw", "Eye -"))):
        me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        body = bpy.data.objects[names[0] if "female" in o.name else names[1]]
        M = np.array(body.matrix_world.inverted() @ o.matrix_world) if ".eye." in o.name else np.eye(4)
        v = v @ M[:3, :3].T + M[:3, 3]
        k = o.name.replace(" ", "").replace("GEO-body_", "").replace("_realistic", "").replace("-", "_").replace(".", "_")
        f = [list(q.vertices) for q in me.polygons]
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv)
        out["E_" + k + "_v"], out["E_" + k + "_f"], out["E_" + k + "_s"] = v, np.concatenate(f), np.array([len(q) for q in f])
        out["E_" + k + "_uv"] = uv.reshape(-1, 2)
        print(k, n, v.mean(0), "materials", [m.name for m in me.materials])
np.savez(os.path.join(hl.WORK, "base.npz"), **out)
