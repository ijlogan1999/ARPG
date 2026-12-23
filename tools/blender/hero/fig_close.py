"""blender -b -P fig_close.py -- out.png fig.npz: close-ups of the places that decide whether it holds together"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, fig_render as fr
from mathutils import Vector
a = hl.args(); hl.reset(); fr.load(a[1], "color"); hl.gpu(40, (700, 700)); hl.lights("neutral", Vector((0, 0, 1.2)), 1.0); ps = []
for k, (c, y, p, w) in enumerate((((0, -.05, 1.66), 12, 4, .52), ((0, -.02, 1.38), 5, 4, .50), ((.24, -.05, .98), 38, 6, .60), ((-.30, -.12, 1.14), -30, 8, .46), ((0, .05, 1.52), 172, 8, .62), ((.10, -.02, 1.55), 40, 35, .50))):
    import math; fov = 22; d = w / (2 * math.tan(math.radians(fov / 2))); hl.orbit(Vector(c), d, y, p, fov); ps.append(hl.render(a[0].replace(".png", f"_{k}.png")))
hl.sheet(ps, a[0], len(ps))
