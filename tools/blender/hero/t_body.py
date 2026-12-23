import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, mh, bpy, numpy as np
out = os.path.join(hl.WORK, "t"); os.makedirs(out, exist_ok=True)
B = mh.Base()
v = B.build(dict(gender=0.12, age=0.72, muscle=0.5, weight=0.18, height=0.62, proportions=0.75),
            {})
print("height", v[:mh.N_BODY, 2].max() - v[:mh.N_BODY, 2].min())
hl.reset(); hl.gpu(48, (900, 900))
clay = hl.principled("clay", (0.42, 0.40, 0.38), 0.55)
eye = hl.principled("eye", (0.7, 0.7, 0.7), 0.1)
def part(names, mat, ss=2):
    f = [i for n in names for i in B.group_faces(n)]
    fs = [B.faces[i] for i in f]
    used = np.unique(np.concatenate(fs)); m = -np.ones(len(v), int); m[used] = np.arange(len(used))
    o = hl.mesh(names[0], v[used], [[m[a] for a in q] for q in fs], mat=mat); hl.subsurf(o, ss); return o
b = part(["body"], clay); part(["helper-l-eye", "helper-r-eye"], eye, 1)
z0 = v[:mh.N_BODY, 2].min(); b.location.z = -z0
for o in bpy.data.objects: o.location.z = -z0
head = B.joint(v, "head"); eyeL = B.joint(v, "l-eye"); hc = (0, eyeL[1] + 0.05, eyeL[2] - z0 - 0.02)
print("eye", eyeL, "joints", {n: B.joint(v, n).round(3).tolist() for n in ("l-shoulder", "l-elbow", "l-hand", "pelvis", "neck", "l-knee", "l-ankle")})
hl.lights("neutral", hc, 0.45)
ps = []
for i, yaw in enumerate((0, 35, 90)):
    hl.orbit(hc, 1.1, yaw, 0, 16); ps.append(hl.render(f"{out}/h{i}.png"))
hl.lights("neutral", (0, 0, 0.95), 1.0)
for i, yaw in enumerate((0, 90, 180)):
    hl.orbit((0, 0, 0.92), 6.5, yaw, 0, 18); ps.append(hl.render(f"{out}/b{i}.png"))
hl.sheet(ps, f"{out}/body.png", 3)
