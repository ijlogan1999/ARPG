import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
out = os.path.join(hl.WORK, "t"); a = hl.args(); src = a[0] if a else "body0.npz"
D = np.load(os.path.join(hl.WORK, "base.npz")); B = np.load(os.path.join(hl.WORK, src))
hl.reset(); hl.gpu(32, (700, 1300))
o = hl.fast_mesh("b", B["V"], D["F"], None, hl.principled("clay", (0.42, 0.40, 0.38), 0.5))
red = hl.principled("j", (0.8, 0.05, 0.02), 0.5)
c = Vector((0, 0, 0.92)); hl.lights("neutral", c, 1.0); ps = []
for n, y in (("f", 0), ("q", 40), ("s", 90), ("b", 180)):
    hl.orbit(c, 6, y, 0, 18.5); ps.append(hl.render(f"{out}/bd_{n}.png"))
hl.sheet(ps, f"{out}/body2.png", 4)
