"""blender -b -P gshow.py -- out.png parts_a.npz[+parts_b.npz] L|H clay|uv|wire res "x,y,z,width,yaw,pitch" ...   the game meshes as they are: backs of faces glow red, holes show"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
a = hl.args(); hl.reset(); skip = [q for q in os.environ.get("SKIP", "").split(",") if q]; only = [q for q in os.environ.get("ONLY", "").split(",") if q]; two = ("stubs", "slips", "leaf", "wrap", "jacket", "jlining", "jthreads", "coat", "waistcoat", "shirt", "scollar", "rsleeve", "cuff", "trousers", "pshirt", "ptrousers", "jshirt", "jcollar", "calfR", "stand", "gusset", "turnback", "lapelLeft", "lapelRight", "jlapelLeft", "jlapelRight", "satflap", "flapLeft", "flapRight", "epauletteLeft", "epauletteRight", "spine") if os.environ.get("DS", "1") == "1" else ()


def mat(ds):
    m = hl.principled("m%d" % ds, (.42, .40, .38), .55); n = m.node_tree; b = n.nodes["Principled BSDF"]; g = n.nodes.new("ShaderNodeNewGeometry"); x = n.nodes.new("ShaderNodeMixShader"); e = n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, 0, 0, 1)
    if a[3] == "uv": u = n.nodes.new("ShaderNodeUVMap"); c = n.nodes.new("ShaderNodeTexChecker"); c.inputs["Scale"].default_value = 100; c.inputs[1].default_value = (.7, .7, .7, 1); c.inputs[2].default_value = (.15, .2, .3, 1); n.links.new(u.outputs[0], c.inputs[0]); n.links.new(c.outputs[0], b.inputs["Base Color"])
    if a[3] == "wire": w = n.nodes.new("ShaderNodeWireframe"); w.use_pixel_size = True; w.inputs[0].default_value = .9; c = n.nodes.new("ShaderNodeMix"); c.data_type = "RGBA"; c.inputs[6].default_value = (.55, .55, .57, 1); c.inputs[7].default_value = (.02, .03, .06, 1); n.links.new(w.outputs[0], c.inputs[0]); n.links.new(c.outputs[2], b.inputs["Base Color"])
    if not ds: n.links.new(g.outputs["Backfacing"], x.inputs[0]); n.links.new(b.outputs[0], x.inputs[1]); n.links.new(e.outputs[0], x.inputs[2]); n.links.new(x.outputs[0], n.nodes["Material Output"].inputs[0])
    return m


M = [mat(0), mat(1)]
for src in a[1].split("+"):
    D = np.load(os.path.join(hl.WORK, "game", src))
    for k in D["parts"]:
        k = str(k)
        if (only and k not in only) or k in skip or k + "|LV" not in D: continue
        q = a[2] if k + "|" + a[2] + "V" in D else "L"; V, F, N, U = (D[k + "|" + q + z] for z in "VFNU"); o = hl.fast_mesh(k, V, F, U[F].reshape(-1, 2), M[k in two], True); o.data.normals_split_custom_set_from_vertices(N.astype(float).tolist())
r = int(a[4]); hl.gpu(32, (r, r)); ps = []
for i, q in enumerate(a[5:]):
    x, y, z, w, yaw, p = map(float, q.split(",")[:6]); hl.lights("neutral", Vector((x, y, z)), max(w, .5)); hl.orbit(Vector((x, y, z)), w / (2 * math.tan(math.radians(11))), yaw, p, 22); ps.append(hl.render(a[0].replace(".png", "_%d.png" % i)))
hl.sheet(ps, a[0], min(len(ps), 4)); [os.remove(p) for p in ps]
