import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, mh, bpy, numpy as np
from mathutils import Vector
out = os.path.join(hl.WORK, "t")
hl.reset(); hl.gpu(48, (800, 800))
clay = hl.principled("clay", (0.42, 0.40, 0.38), 0.5)
B = mh.Base()
v = B.build(dict(gender=0.12, age=0.72, muscle=0.5, weight=0.18, height=0.62, proportions=0.75), {})
fs = [B.faces[i] for i in B.group_faces("body")]
used = np.unique(np.concatenate(fs)); m = -np.ones(len(v), int); m[used] = np.arange(len(used))
body = hl.mesh("mh", v[used], [[m[a] for a in q] for q in fs], mat=clay); hl.subsurf(body, 2)
h = B.joint(v, "r-hand"); f3 = B.joint(v, "r-finger-3-4"); c = (h * 0.45 + f3 * 0.55)
print("hand", h, "tip", f3)
ps = []
hl.lights("neutral", c, 0.35)
ax = Vector(f3 - h).normalized()
for i, d in enumerate([(-0.6, 0.0, 0.8), (0.3, -0.2, -0.9), (-0.9, -0.4, 0.1)]):
    hl.camera(Vector(c) + Vector(d).normalized() * 0.8, c, 18); ps.append(hl.render(f"{out}/hd{i}.png"))
body.hide_render = True
p = os.path.join(hl.WORK, "src", "hbm", "human_base_meshes_bundle.blend")
with bpy.data.libraries.load(p, link=False) as (a, b):
    b.objects = [n for n in a.objects if n in ("Hand  - Realistic", "GEO-body_female_realistic", "GEO-head_sculpting_realistic")]
for o in b.objects:
    hl.link(o); print(o.name, o.location[:], o.dimensions[:], [ (m_.type, m_.render_levels) for m_ in o.modifiers])
    o.data.materials.clear(); o.data.materials.append(clay); o.hide_render = True
    for m_ in o.modifiers: m_.render_levels = m_.total_levels
o = bpy.data.objects["Hand  - Realistic"]; o.hide_render = False
hl.subsurf(o, 2)
bb = [o.matrix_world @ Vector(x) for x in o.bound_box]; c = sum(bb, Vector()) / 8
hl.lights("neutral", c, 0.35)
for i, d in enumerate([(0, -1, 0.1), (0, 1, 0.1), (1, -0.3, 0.1)]):
    hl.camera(c + Vector(d).normalized() * 1.1, c, 18); ps.append(hl.render(f"{out}/hd{i+3}.png"))
o.hide_render = True
o = bpy.data.objects["GEO-body_female_realistic"]; o.hide_render = False
bpy.context.view_layer.update()
bb = [o.matrix_world @ Vector(x) for x in o.bound_box]; lo = min(b.z for b in bb); hi = max(b.z for b in bb); cx = sum(b.x for b in bb) / 8; cy = sum(b.y for b in bb) / 8
c = Vector((cx, cy, hi - 0.13)); hl.lights("neutral", c, 0.45)
for i, y in enumerate((0, 40)):
    hl.orbit(c, 1.3, y, 0, 16); ps.append(hl.render(f"{out}/hd{i+6}.png"))
xs = max(b.x for b in bb); c = Vector((xs - 0.05, cy - 0.02, lo + 0.80)); hl.lights("neutral", c, 0.35)
hl.orbit(c, 1.0, 20, 0, 18); ps.append(hl.render(f"{out}/hd8.png"))
hl.sheet(ps, f"{out}/hands.png", 3)
