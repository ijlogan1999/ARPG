import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
out = os.path.join(hl.WORK, "t")
D = np.load(os.path.join(hl.WORK, "base.npz"))
hl.reset(); hl.gpu(32, (1500, 1800))
V = D["VF"] * 0.5 + (D["VM"] - [0, 0, 0.0393]) * 0.5
print("range", V.min(0), V.max(0))
o = hl.fast_mesh("b", V, D["F"], None, hl.principled("clay", (0.42, 0.40, 0.38), 0.5))
c = Vector((0, 0, 0.82)); hl.lights("neutral", c, 1.0)
for n, y in (("front", 0), ("side", 90), ("back", 180)):
    hl.orbit(c, 5, y, 0, 20, ortho=1.8); hl.render(f"{out}/ortho_{n}.png")
