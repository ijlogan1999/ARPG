"""blender -b -P t_arm.py -- out.png Right|Left: forearm and hand of the bare body from four sides, hand from four sides"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
a = hl.args(); hl.reset(); W = hl.WORK; B = np.load(os.path.join(W, "body1.npz")); D = np.load(os.path.join(W, "base.npz")); w = np.load(os.path.join(W, "w3.npy")); nm = [str(n) for n in B["names"]]; S = a[1]; J = {n: B["J"][i] for i, n in enumerate(nm)}
k = [i for i, n in enumerate(nm) if n.startswith(S) and any(q in n for q in ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little"))]; m = w[:, k].sum(1) > .3; F = D["F"]; F = F[m[F].all(1)]; u = np.unique(F); r = np.full(len(m), -1); r[u] = np.arange(len(u)); hl.gpu(48, (560, 760))
o = hl.fast_mesh("arm", B["V"][u], r[F], None, hl.principled("clay", (.50, .42, .37), .50)); ps = []
e, h, t = (Vector([float(x) for x in J[S + q]]) for q in ("LowerArm", "Hand", "MiddleDistal")); c1 = e * .45 + h * .55; c2 = h * .45 + t * .55
for c, dist, f, ys in ((c1, 1.3, 19, (0, -90, 180, 90)), (c2, 1.0, 13, (-60, -120, 120, 60))):
    for y in ys: hl.lights("neutral", c, .30); hl.orbit(c, dist, y, 6 if c is c1 else (14 if y in (-60, -120) else -14), f); ps.append(hl.render(a[0].replace(".png", f"_{len(ps)}.png")))
hl.sheet(ps, a[0], 4)
