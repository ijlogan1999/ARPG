"""blender -b -P view.py -- out.png mode res file.npz:key[:color] ... ; renders packed garments (weld for display) and bodies"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
a = hl.args(); out, mode, res = a[0], a[1], int(a[2])
hl.reset()
W = hl.WORK
def shell(D, V, name, col, thick=.003):
    m = np.full(len(D["used"]), -1); m[D["used"]] = np.arange(D["used"].sum()); v = V[D["used"]]
    o = hl.fast_mesh(name, v, m[D["F"]], None, hl.principled(name, hl.srgb(col), .8))
    bpy.context.view_layer.objects.active = o
    # weld the sewn pairs
    p = np.arange(len(v)); s = m[D["sew"]]
    if len(s):
        c = (v[s[:, 0]] + v[s[:, 1]]) / 2; v = v.copy(); v[s[:, 0]] = c; v[s[:, 1]] = c
        o.data.vertices.foreach_set("co", v.astype(np.float32).reshape(-1))
        w = o.modifiers.new("w", "WELD"); w.merge_threshold = .0004
    if thick:
        q = o.modifiers.new("s", "SOLIDIFY"); q.thickness = thick; q.offset = 0
    hl.subsurf(o, 1)
    return o
body = None
for q in a[3:]:
    k = q.split("|")
    if k[0] == "body":
        B = np.load(os.path.join(W, k[1])); L = np.load(os.path.join(W, "base.npz"))
        hl.fast_mesh("body", B["V"][L["L2"]], L["F2"].reshape(-1, 4), None, hl.principled("skin", hl.srgb("#8f7f72"), .55))
    else:
        D = np.load(k[0]); V = np.load(k[1])["V"] if k[1] else D["X"]
        shell(D, V, os.path.basename(k[0]), k[2])
c = Vector((0, 0, .92)); ps = []
if mode == "four":
    hl.gpu(24, (int(res * .62), res)); hl.lights("neutral", c, 1.0)
    for y in (0, 45, 90, 180): hl.orbit(c, 6, y, 5, 18.5); ps.append(hl.render(out.replace(".png", f"_{y}.png")))
    hl.sheet(ps, out, 4)
elif mode == "side4":
    hl.gpu(24, (int(res * .62), res)); hl.lights("side", c, 1.0)
    for y in (0, 45, 90, 180): hl.orbit(c, 6, y, 5, 18.5); ps.append(hl.render(out.replace(".png", f"_{y}.png")))
    hl.sheet(ps, out, 4)
