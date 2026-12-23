import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
D = np.load(os.path.join(hl.WORK, "t", "boot.npz")); hl.reset(); hl.gpu(32, (700, 800)); ps = []
m = hl.principled("l", (.09, .06, .045), .42); k = hl.principled("s", (.03, .025, .02), .6)
o = hl.fast_mesh("b", D["G"].reshape(-1, 3), D["F"], None, m); hl.subsurf(o, 1)
for q in ("S0", "S1"):
    V, F, n = D[q + "V"], D[q + "F"].tolist(), int(D[q + "m"]); F += [list(range(n))[::-1], list(range(len(V) - n, len(V)))]
    hl.mesh(q, V, F, mat=k, smooth=False)
c = Vector((.12, -.02, .22)); hl.lights("neutral", c, .5)
for y, p in ((90, 5), (-90, 5), (0, 5), (40, 25), (180, 5), (90, 80)): hl.orbit(c, 2.2, y, p, 14); ps.append(hl.render(f"{hl.WORK}/t/bt_{y}_{p}.png"))
hl.sheet(ps, f"{hl.WORK}/t/boot.png", 3)
