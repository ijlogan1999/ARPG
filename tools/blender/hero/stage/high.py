"""The fine model the relief was baked from, as one Blender file: one object per texture sheet, in the same layout as the light meshes.

blender -b --factory-startup -noaudio -P high.py -- --sheets hero/work/game --out occult_scholar_high.blend
"""
import bpy, sys, os
import numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; arg = lambda k: A[A.index(k) + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); n = 0; m = bpy.data.materials.new("Clay")
for s in ("Skin", "Arm", "Coat", "Kit", "Book", "Plain", "Tweed"):
    D = np.load(os.path.join(arg("--sheets"), "sheet_%s.npz" % s)); V, F, U = D["HV"].astype(np.float32), D["HF"].astype(np.int32), D["HT"].astype(np.float32); me = bpy.data.meshes.new("High_" + s); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32))
    l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", U[F].ravel()); me.materials.append(m); me.update(); me.validate(); o = bpy.data.objects.new("High_" + s, me); bpy.context.scene.collection.objects.link(o); n += len(F); print("High_" + s, len(F), flush=True)
out = os.path.abspath(arg("--out")); os.makedirs(os.path.dirname(out), exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print("HIGH", out, "%.1f MB" % (os.path.getsize(out) / 1e6), n, "faces")
