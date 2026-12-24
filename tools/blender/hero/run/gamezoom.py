"""blender -b -P run/gamezoom.py -- <abs out.png> <look> [height in px of the whole 1080p picture, 1080] "yaw,x,y,z,width" ...   The game camera of review.py (pitch 50, 17 m away, the game's dark light), but cut out nearer: the same light, the same distance, more pixels. A width of 5.06 is what review.py shows."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hl, bpy
from mathutils import Vector
A = hl.args(); out, look = A[0], A[1]; V = [[float(q) for q in a.split(",")] for a in A[2:]]; hl.reset()
with bpy.data.libraries.load(os.path.join(hl.WORK, "fig", "low_%s.blend" % look)) as (a, b): b.collections = ["HERO"]
bpy.context.scene.collection.children.link(b.collections[0]); hl.mesh("ground", [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [(0, 1, 2, 3)], None, True, hl.principled("ground", (.045, .045, .05), .30)); hl.lights("mood", Vector((0, 0, .94)), 1.9); hl.world((.05, .06, .075), 1.0); hl.gpu(64, (640, 640)); ps = []
for i, (y, *c, w) in enumerate(V): hl.orbit(Vector(c), 17, y, 50, 2 * math.degrees(math.atan(w / 2 / 17))); ps.append(hl.render(out[:-4] + "_%d.png" % i))
hl.sheet(ps, out, min(len(ps), 4)); [os.remove(p) for p in ps]
