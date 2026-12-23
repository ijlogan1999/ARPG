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
        if len(set(S.tolist())) == 1: o = hl.fast_mesh(k, V, F.reshape(-1, int(S[0])), None, mat, bool(sm))
        else: o = hl.mesh(k, V, np.split(F, np.cumsum(S)[:-1]), None, bool(sm), mat)
        if t:
            q = o.modifiers.new("s", "SOLIDIFY"); q.thickness = float(t); q.offset = 0
        if sub: hl.subsurf(o, int(sub))
        O[k] = o
    return O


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
