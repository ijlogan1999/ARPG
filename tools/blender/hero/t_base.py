import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector
out = os.path.join(hl.WORK, "t")
D = np.load(os.path.join(hl.WORK, "base.npz"))
hl.reset(); hl.gpu(48, (760, 760))
clay = hl.principled("clay", (0.42, 0.40, 0.38), 0.5); eye = hl.principled("eye", (0.6, 0.6, 0.6), 0.15)
VF, VM = D["VF"], D["VM"].copy()
VM[:, 2] -= 0.0393
ps = []
for k, w in (("F", 0.0), ("mix", 0.5), ("M", 1.0)):
    V = VF * (1 - w) + VM * w
    o = hl.fast_mesh(k, V, D["F"], None, clay)
    es = []
    for s in "LR":
        ev = D[f"E_female_eye_{s}_v"]; f = D[f"E_female_eye_{s}_f"]; ls = D[f"E_female_eye_{s}_s"]
        es.append(hl.mesh("e", ev, np.split(f, np.cumsum(ls)[:-1]), mat=eye))
    c = Vector((0, -0.05, 1.53)); hl.lights("neutral", c, 0.45)
    for i, y in enumerate((0, 40, 90)):
        hl.orbit(c, 1.3, y, 0, 13.5); ps.append(hl.render(f"{out}/bs_{k}{i}.png"))
    c = Vector((-0.335, -0.055, 0.86)); hl.lights("neutral", c, 0.4)
    hl.orbit(c, 1.0, -60, 10, 17); ps.append(hl.render(f"{out}/bs_{k}3.png"))
    for x in [o] + es: x.hide_render = True
hl.sheet(ps, f"{out}/base.png", 4)
uv = D["UV"].reshape(-1, 2); im = np.zeros((1200, 2700, 3), np.float32) + 0.1
F3 = D["F"]; zc = VF[F3].mean(1); q = (D["UV"].mean(1) * 299).astype(int)
col = (zc - zc.min(0)) / (zc.max(0) - zc.min(0)); im[1199 - q[:, 1], q[:, 0]] = col
hl.save(im, f"{out}/base_uv.png"); print("uv", uv.min(0), uv.max(0))
