import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, rig, bpy, numpy as np
from mathutils import Vector
out = os.path.join(hl.WORK, "t")
D = np.load(os.path.join(hl.WORK, "base.npz")); B = np.load(os.path.join(hl.WORK, "body0.npz"))
hl.reset(); hl.gpu(24, (1500, 1500))
hl.fast_mesh("b", B["V"], D["F"], None, hl.principled("clay", (0.42, 0.40, 0.38), 0.5))
c = Vector((0, 0, 1.35)); hl.lights("neutral", c, 1.0)
for n, y in (("front", 0), ("side", 90), ("back", 180)):
    hl.orbit(c, 5, y, 0, 20, ortho=1.0); hl.render(f"{out}/og_{n}.png")
