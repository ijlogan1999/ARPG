"""blender -b --factory-startup -noaudio -P run/clay.py -- <out.png> <res> "x,y,z,width,yaw,pitch;..." mesh.npz[:key,key] ...   arrays V F (or <key>V <key>F) in grey clay, one row per file, one column per view; backs of faces red"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hl, bpy, math, numpy as np
from mathutils import Vector
a = hl.args(); out, res, views, files = a[0], int(a[1]), [[float(k) for k in q.split(",")] for q in a[2].split(";")], a[3:]; hl.reset(); hl.gpu(10, (res, res)); hl.world(); ps = []


def clay(name, c):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial"); mix = t.nodes.new("ShaderNodeMixShader"); g = t.nodes.new("ShaderNodeNewGeometry"); A, B = (t.nodes.new("ShaderNodeBsdfDiffuse") for _ in (0, 1)); A.inputs[0].default_value = (*c, 1); B.inputs[0].default_value = (.5, .06, .05, 1)
    t.links.new(g.outputs["Backfacing"], mix.inputs[0]); t.links.new(A.outputs[0], mix.inputs[1]); t.links.new(B.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], o.inputs[0]); return m


COL = [(.55, .53, .50), (.42, .30, .24), (.25, .33, .40), (.40, .42, .28)]
for f in files:
    f, keys = (f.rsplit(":", 1) + [""])[:2] if f.count(":") > 1 or (f.count(":") == 1 and f[1] != ":") else (f, ""); D = np.load(f); obs = [hl.fast_mesh("m%d" % i, D[k + "V"].astype(float), D[k + "F"], mat=clay("c%d" % i, COL[i % 4])) for i, k in enumerate(keys.split(","))]
    for j, (x, y, z, w, yaw, p) in enumerate(views): t = Vector((x, y, z)); hl.lights("neutral", t, max(w, .5)); hl.orbit(t, w / (2 * math.tan(math.radians(11))), yaw, p, 22); ps.append(hl.render(out.replace(".png", "_%02d.png" % len(ps))))
    for o in obs: bpy.data.objects.remove(o)
hl.sheet(ps, out, len(views)); [os.remove(p) for p in ps]
