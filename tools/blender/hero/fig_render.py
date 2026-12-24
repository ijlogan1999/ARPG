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


PAPER = "C:/Users/ijlog/Documents/ARPG/hero/work/fig/paper.png"  # hero.papersheet()


def painted(name, col, rough, metal, D):
    """Material that reads colour, glow and roughness from the vertices. The glow is the Hue: green straight on, magenta at a graze."""
    m = hl.principled(name, col, rough, metal); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def attr(n):
        q = nt.nodes.new("ShaderNodeAttribute"); q.attribute_name = n; return q
    if name + "|VC" in D: nt.links.new(attr("VC").outputs["Color"], b.inputs["Base Color"])
    if name + "|VM" in D:  # marbled endpaper: too fine for the corners of the mesh
        new = nt.nodes.new; ln = nt.links.new; v = attr("VM"); mp = new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (.02 / .26, .03 / .30, 0); mp.inputs["Scale"].default_value = (1 / .26, 1 / .30, 0); ln(v.outputs["Vector"], mp.inputs["Vector"]); im = new("ShaderNodeTexImage"); im.image = bpy.data.images.load(PAPER, check_existing=True); ln(mp.outputs[0], im.inputs["Vector"])
        sx = new("ShaderNodeSeparateXYZ"); ln(v.outputs["Vector"], sx.inputs[0]); mx = new("ShaderNodeMix"); mx.data_type = "RGBA"; ln(sx.outputs[2], mx.inputs[0]); ln(b.inputs["Base Color"].links[0].from_socket, mx.inputs[6]); ln(im.outputs[0], mx.inputs[7]); ln(mx.outputs[2], b.inputs["Base Color"])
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
