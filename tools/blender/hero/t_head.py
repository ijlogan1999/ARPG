"""blender -b -P t_head.py -- npz(V,F[,UV]) out.png res yaw,pitch;... [cx cy cz fov side|neutral grid]: head close-ups in clay"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
a = hl.args(); hl.reset(); D = np.load(a[0]); res = int(a[2]); hl.gpu(40, (res, int(res * 1.15)))
m = hl.principled("clay", (.50, .42, .37), .52); o = hl.fast_mesh("h", D["V"], D["F"], None, m)
if "EV" in D: e = hl.principled("eye", (.55, .53, .50), .12); hl.fast_mesh("e", D["EV"], D["EF"], None, e)
if "IV" in D: hl.fast_mesh("i", D["IV"], D["IF"], None, hl.principled("iris", (.035, .045, .04), .2))
c = Vector([float(q) for q in a[4:7]]) if len(a) > 6 else Vector((0, -.045, 1.735)); fov = float(a[7]) if len(a) > 7 else 14; kind = a[8] if len(a) > 8 else "neutral"; hl.lights(kind, c, .34)
if len(a) > 9:  # coordinate grid in front of the face
    g = hl.principled("g", (1, .1, .05), 1.0); g.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1; g.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .1, .05, 1); V, F = [], []
    for k in np.arange(-.10, .101, .01):
        for ax in (0, 1):
            w = .0004 if round(abs(k) * 100) % 5 else .0009; p = np.array([[k - w, -.165, 1.62], [k + w, -.165, 1.62], [k + w, -.165, 1.87], [k - w, -.165, 1.87]]) if ax == 0 else np.array([[-.10, -.165, 1.75 + k - w], [.10, -.165, 1.75 + k - w], [.10, -.165, 1.75 + k + w], [-.10, -.165, 1.75 + k + w]]); n = len(V); V += p.tolist(); F.append([n, n + 1, n + 2, n + 3])
    hl.mesh("grid", V, F, mat=g)
ps = []
for q in a[3].split(";"):
    y, p = map(float, q.split(",")); hl.orbit(c, 1.3, y, p, fov); ps.append(hl.render(a[1].replace(".png", f"_{int(y)}_{int(p)}.png")))
hl.sheet(ps, a[1], len(ps))
