"""Heat weights of the base body for every bone in rig.py -> hero/work/w1.npz (level 1)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, rig, bpy, numpy as np
D = np.load(os.path.join(hl.WORK, "base.npz")); hl.reset()
V = (D["VF"] * 0.5 + (D["VM"] - [0, 0, 0.0393]) * 0.5)[D["L1"]]
o = hl.fast_mesh("body", V * 10, D["F1"].reshape(-1, 4))  # ten times larger: heat weights fail on small meshes
ad = bpy.data.armatures.new("rig"); a = hl.link(bpy.data.objects.new("rig", ad))
bpy.context.view_layer.objects.active = a; bpy.ops.object.mode_set(mode="EDIT")
skip = ("LeftEye", "RightEye", "Jaw")
for b in rig.BONES:
    e = ad.edit_bones.new(b); e.head = rig.JOINTS[b] * 10; e.tail = rig.tail(b) * 10; e.use_deform = b not in skip
for b in rig.BONES:
    if rig.PARENT[b]: ad.edit_bones[b].parent = ad.edit_bones[rig.PARENT[b]]
bpy.ops.object.mode_set(mode="OBJECT")
o.select_set(True); a.select_set(True); bpy.context.view_layer.objects.active = a
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
W = np.zeros((len(V), len(rig.BONES)), np.float32); gi = {g.index: rig.BONES.index(g.name) for g in o.vertex_groups}
for v in o.data.vertices:
    for g in v.groups: W[v.index, gi[g.group]] = g.weight
s = W.sum(1); print("no weight:", (s < 1e-3).sum(), "of", len(V)); W /= np.maximum(s, 1e-6)[:, None]
np.savez(os.path.join(hl.WORK, "w1.npz"), W=W, names=np.array(rig.BONES))
for k, b in enumerate(rig.BONES): print(b, round(float(W[:, k].sum()), 1), end="; ")
