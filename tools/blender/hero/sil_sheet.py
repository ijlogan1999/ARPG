"""blender -b -P sil_sheet.py -- mode out_prefix yaw pitch res name ... : one picture per figure"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, fig_render as fr
from mathutils import Vector
a = hl.args(); mode, out, yaw, pitch, res = a[0], a[1], float(a[2]), float(a[3]), int(a[4])
for n in a[5:]:
    hl.reset(); fr.CLAY = hl.principled("clay", (.42, .40, .38), .55)
    S = bpy.data.materials.new("sil"); S.use_nodes = True; nt = S.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (0, 0, 0, 1); nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); fr.SIL = S
    fr.load(os.path.join(hl.WORK, "fig", n + ".npz"), mode); c = Vector((0, 0, .95))
    if mode == "sil": hl.gpu(16, (int(res * .72), res), False, "Standard"); hl.world((1, 1, 1), 1.0)
    else: hl.gpu(24, (int(res * .72), res)); hl.lights("neutral", c, 1.0)
    hl.orbit(c, 8, yaw, pitch, 14.6); hl.render(f"{out}_{n}.png")
    if mode == "sil":  # the same figure from the game camera, and its back
        hl.orbit(c, 22, 45, 50, 5.6); hl.render(f"{out}g_{n}.png"); hl.orbit(c, 8, yaw + 180, pitch, 14.6); hl.render(f"{out}b_{n}.png")
