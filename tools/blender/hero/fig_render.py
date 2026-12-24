"""blender -b -P fig_render.py -- out.png mode res fig.npz [yaw pitch]; mode: sil | clay | color"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector


def load(path, mode="color", skip=()):
    D = np.load(path); O = {}
    for k in D["names"]:
        k = str(k)
        if k in skip: continue
        V, F, S, P, c = D[k + "|V"], D[k + "|F"], D[k + "|S"], D[k + "|P"], str(D[k + "|C"])
        t, sub, r, m, sm = P
        if mode == "sil": mat = SIL
        elif mode == "clay": mat = CLAY
        else: mat = hl.principled(k, hl.srgb(c), float(r), float(m))
        if mode == "color" and (k + "|VC" in D or k + "|VE" in D): mat = painted(k, hl.srgb(c), float(r), float(m), D)
        if len(set(S.tolist())) == 1: o = hl.fast_mesh(k, V, F.reshape(-1, int(S[0])), None, mat, bool(sm))
        else: o = hl.mesh(k, V, np.split(F, np.cumsum(S)[:-1]), None, bool(sm), mat)
        for q, dim in (("VC", 3), ("VE", 1), ("VR", 1)):
            if mode == "color" and k + "|" + q in D:
                a = D[k + "|" + q]
                if dim == 3:
                    a = np.where(a <= .04045, a / 12.92, ((np.maximum(a, 0) + .055) / 1.055) ** 2.4); at = o.data.attributes.new(q, "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.concatenate([a, np.ones((len(a), 1))], 1).astype(np.float32).reshape(-1))
                else: at = o.data.attributes.new(q, "FLOAT", "POINT"); at.data.foreach_set("value", a.astype(np.float32).reshape(-1))
        if mode == "color" and k + "|VM" in D:
            a = D[k + "|VM"]; at = o.data.attributes.new("VM", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", a.astype(np.float32).reshape(-1))
        if t:
            q = o.modifiers.new("s", "SOLIDIFY"); q.thickness = float(t); q.offset = 0; q.edge_crease_inner = q.edge_crease_outer = .85 if k == "coat" else 0
            if mode == "color" and k + "|I" in D: o.data.materials.append(hl.principled(k + "_in", hl.srgb(str(D[k + "|I"])), float(r), float(m))); q.material_offset = 1; q.material_offset_rim = 0
        if sub: hl.subsurf(o, int(sub))
        O[k] = o
    return O


def painted(name, col, rough, metal, D):
    """Material that reads colour, glow and roughness from the vertices. The glow is the Hue: green straight on, magenta at a graze."""
    m = hl.principled(name, col, rough, metal); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def attr(n):
        q = nt.nodes.new("ShaderNodeAttribute"); q.attribute_name = n; return q
    if name + "|VC" in D: nt.links.new(attr("VC").outputs["Color"], b.inputs["Base Color"])
    if name + "|VM" in D:  # marbled endpaper: too fine for the corners of the mesh
        new = nt.nodes.new; ln = nt.links.new; v = attr("VM"); nz = new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 48; ln(v.outputs["Vector"], nz.inputs["Vector"]); sb = new("ShaderNodeVectorMath"); sb.operation = "MULTIPLY_ADD"; sb.inputs[1].default_value = (.034, .034, 0); ln(nz.outputs["Color"], sb.inputs[0]); ln(v.outputs["Vector"], sb.inputs[2]); vo, ve = new("ShaderNodeTexVoronoi"), new("ShaderNodeTexVoronoi")
        for q in (vo, ve): q.voronoi_dimensions = "2D"; q.inputs["Scale"].default_value = 80; ln(sb.outputs[0], q.inputs["Vector"])
        ve.feature = "DISTANCE_TO_EDGE"; sp = new("ShaderNodeSeparateColor"); ln(vo.outputs["Color"], sp.inputs[0]); r = new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; el = r.color_ramp.elements; pal = ((0, "#b3a88f"), (.40, "#aa9e83"), (.72, "#a09175"), (.92, "#8f7d60"))
        while len(el) < len(pal): el.new(.5)
        for e_, (x, h) in zip(el, pal): e_.position = x; e_.color = (*hl.srgb(h), 1)
        ln(sp.outputs[0], r.inputs[0]); th = new("ShaderNodeMapRange"); th.inputs[1].default_value = .02; th.inputs[2].default_value = .11; th.inputs[3].default_value = .30; th.inputs[4].default_value = 1; ln(ve.outputs["Distance"], th.inputs[0]); mu = new("ShaderNodeMix"); mu.data_type = "RGBA"; ln(th.outputs[0], mu.inputs[0]); mu.inputs[6].default_value = (*hl.srgb("#54362a"), 1); vb = new("ShaderNodeTexVoronoi"); vb.voronoi_dimensions = "2D"; vb.feature = "DISTANCE_TO_EDGE"; vb.inputs["Scale"].default_value = 31; ln(sb.outputs[0], vb.inputs["Vector"]); tb = new("ShaderNodeMapRange"); tb.inputs[1].default_value = .01; tb.inputs[2].default_value = .10; tb.inputs[3].default_value = .25; tb.inputs[4].default_value = 1; ln(vb.outputs["Distance"], tb.inputs[0]); m0 = new("ShaderNodeMix"); m0.data_type = "RGBA"; ln(tb.outputs[0], m0.inputs[0]); m0.inputs[6].default_value = (*hl.srgb("#4d5656"), 1); ln(r.outputs[0], m0.inputs[7]); ln(m0.outputs[2], mu.inputs[7]); sx = new("ShaderNodeSeparateXYZ"); ln(v.outputs["Vector"], sx.inputs[0]); mx = new("ShaderNodeMix"); mx.data_type = "RGBA"; ln(sx.outputs[2], mx.inputs[0]); src = b.inputs["Base Color"].links[0].from_socket; ln(src, mx.inputs[6]); ln(mu.outputs[2], mx.inputs[7]); ln(mx.outputs[2], b.inputs["Base Color"])
    if name + "|VR" in D: nt.links.new(attr("VR").outputs["Fac"], b.inputs["Roughness"])
    if name + "|VE" in D:
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .45; r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "EASE"
        r.color_ramp.elements[0].color = (*hl.srgb("#b8ff2e"), 1); r.color_ramp.elements[1].color = (*hl.srgb("#e040ff"), 1); r.color_ramp.elements[0].position = .12; r.color_ramp.elements[1].position = .62
        nt.links.new(lw.outputs["Facing"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Emission Color"]); nt.links.new(attr("VE").outputs["Fac"], b.inputs["Emission Strength"])
    return m


if __name__ == "__main__":
    a = hl.args(); out, mode, res = a[0], a[1], int(a[2]); hl.reset()
    CLAY = hl.principled("clay", (.42, .40, .38), .55)
    SIL = bpy.data.materials.new("sil"); SIL.use_nodes = True; nt = SIL.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (0, 0, 0, 1); nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    load(a[3], mode); yaws = [float(x) for x in a[4].split(",")] if len(a) > 4 else [0, 45, 90, 180]; pitch = float(a[5]) if len(a) > 5 else 5
    c = Vector((0, 0, .95)); ps = []
    if mode == "sil":
        hl.gpu(8, (int(res * .62), res), False, "Standard"); hl.world((.80, .78, .74), 1.0)
    else:
        hl.gpu(24, (int(res * .62), res)); hl.lights("neutral", c, 1.0)
    for y in yaws: hl.orbit(c, 6, y, pitch, 19.5); ps.append(hl.render(out.replace(".png", f"_{int(y)}.png")))
    if len(ps) > 1: hl.sheet(ps, out, len(ps))
    else: os.replace(ps[0], out)
