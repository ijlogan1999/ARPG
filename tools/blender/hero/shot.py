"""blender -b -P shot.py -- out.png fig.npz mode res "x,y,z,width,yaw,pitch[,near]" ...   quick close-ups next to each other"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, math, fig_render as fr
from mathutils import Vector
a = hl.args(); hl.reset(); mode = a[2]
if mode == "clay": fr.CLAY = hl.principled("clay", (.42, .40, .38), .55)
if a[1].endswith(".blend"):
    with bpy.data.libraries.load(a[1]) as (A, B): B.collections = ["HERO"]
    bpy.context.scene.collection.children.link(B.collections[0]); sk = tuple(q for q in os.environ.get("SKIP", "").split(",") if q)
    for m in bpy.data.materials:
        if mode == "clay" and m.node_tree and "CLAY" in m.node_tree.nodes: m.node_tree.nodes["CLAY"].outputs[0].default_value = 1
    for o in list(B.collections[0].objects): o.hide_render = bool(sk) and o.name.startswith(sk)
else: fr.load(a[1], mode, os.environ.get("SKIP", "").split(","))
r = int(a[3]); hl.gpu(40, (r, r)); ps = []
for i, q in enumerate(a[4:]):
    x, y, z, w, yaw, p, *n = map(float, q.split(",")); hl.lights("neutral", Vector((x, y, z)), max(w, .5)); d = w / (2 * math.tan(math.radians(11))); o = hl.orbit(Vector((x, y, z)), d, yaw, p, 22)
    if n: o.data.clip_start = d - n[0]
    ps.append(hl.render(a[0].replace(".png", "_%d.png" % i)))
hl.sheet(ps, a[0], min(len(ps), 4)); [os.remove(p) for p in ps]
