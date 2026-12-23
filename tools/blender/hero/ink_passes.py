"""blender -b -P ink_passes.py -- fig.npz out_prefix res yaw,yaw pitch fov [zoom cx cy cz]: beauty, normal + depth and part passes for ink.py"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, fig_render as fr
from mathutils import Vector


def override(kind, dist):
    m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    if kind == "id":
        o = nt.nodes.new("ShaderNodeObjectInfo"); w = nt.nodes.new("ShaderNodeTexWhiteNoise"); w.noise_dimensions = "1D"; nt.links.new(o.outputs["Random"], w.inputs["W"]); nt.links.new(w.outputs["Color"], e.inputs[0])
    else:
        g = nt.nodes.new("ShaderNodeNewGeometry"); t = nt.nodes.new("ShaderNodeVectorTransform"); t.vector_type, t.convert_from, t.convert_to = "NORMAL", "WORLD", "CAMERA"; nt.links.new(g.outputs["Normal"], t.inputs[0]); s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(t.outputs[0], s.inputs[0])
        c = nt.nodes.new("ShaderNodeCombineXYZ"); d = nt.nodes.new("ShaderNodeCameraData")
        for k in range(2):
            q = nt.nodes.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = .5; q.inputs[2].default_value = .5; nt.links.new(s.outputs[k], q.inputs[0]); nt.links.new(q.outputs[0], c.inputs[k])
        q = nt.nodes.new("ShaderNodeMapRange"); q.inputs[1].default_value, q.inputs[2].default_value = dist - 1.6, dist + 1.6; nt.links.new(d.outputs["View Distance"], q.inputs[0]); nt.links.new(q.outputs[0], c.inputs[2]); nt.links.new(c.outputs[0], e.inputs[0])
    return m


def passes(prefix, res, aspect=.72, samples=48):
    sc = bpy.context.scene; vl = bpy.context.view_layer; hl.gpu(samples, (int(res * aspect), res)); sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"; vl.material_override = None; hl.render(prefix + "_c.png")
    dist = (sc.camera.location - Vector(sc.camera["target"])).length; w = sc.world; old = [l.hide_render for l in bpy.data.objects if l.type == "LIGHT"]
    for kind in ("nd", "id"):
        hl.gpu(4, (int(res * aspect), res), False, "Raw"); sc.render.film_transparent = True; vl.material_override = override(kind, dist); hl.render(f"{prefix}_{kind}.png")
    vl.material_override = None


if __name__ == "__main__":
    a = hl.args(); hl.reset(); fr.load(a[0], "color"); res = int(a[2]); yaws = [float(q) for q in a[3].split(",")]; pitch, fov = float(a[4]), float(a[5]); c = Vector((float(a[7]), float(a[8]), float(a[9]))) if len(a) > 9 else Vector((0, 0, .96)); dist = float(a[6]) if len(a) > 6 else 8; asp = float(a[10]) if len(a) > 10 else .72
    hl.gpu(48, (int(res * asp), res)); hl.lights("neutral", Vector((0, 0, 1.0)), 1.0)
    for q in bpy.data.objects:  # drawing light: one clear side, soft shadow side
        if q.name.startswith("key"): q.data.energy *= 1.5
        if q.name.startswith("fill"): q.data.energy *= .55
    for y in yaws:
        cam = hl.orbit(c, dist, y, pitch, fov); cam["target"] = tuple(c); passes(f"{a[1]}_{int(y)}", res, asp)
