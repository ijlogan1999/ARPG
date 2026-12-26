"""The light model with its baked sheet, as the game gets it.  blender -b <id>.blend -P glook.py -- <id> <out.png> [yaw] [pitch] [pose]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hero"))
import hl, bpy, math, numpy as np
from mathutils import Vector, Matrix
A = hl.args(); ID, OUT = A[0], A[1]; yaw = float(A[2]) if len(A) > 2 else 0; pitch = float(A[3]) if len(A) > 3 else 5; pose = A[4] if len(A) > 4 else "rest"
P = os.path.join(hl.REPO, "Assets", "Art", "People", ID); m = bpy.data.materials["M_" + ID]; t = m.node_tree; b = t.nodes["Principled BSDF"]
def im(n, data): i = bpy.data.images.load(os.path.join(P, "T_%s_%s.png" % (ID, n))); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; i.alpha_mode = "CHANNEL_PACKED"; q = t.nodes.new("ShaderNodeTexImage"); q.image = i; return q
t.links.new(im("BaseColor", 0).outputs[0], b.inputs["Base Color"]); n = t.nodes.new("ShaderNodeNormalMap"); t.links.new(im("Normal", 1).outputs[0], n.inputs["Color"]); t.links.new(n.outputs[0], b.inputs["Normal"]); k = t.nodes.new("ShaderNodeInvert"); t.links.new(im("MaskMap", 1).outputs[1], k.inputs["Color"]); t.links.new(k.outputs[0], b.inputs["Roughness"])
bpy.data.objects[ID + "_LOD1"].hide_render = pose != "lod1"; bpy.data.objects[ID + "_LOD0"].hide_render = pose == "lod1"; ar = bpy.data.objects["Armature"]
if pose == "walk":
    def turn(bn, axis, d): p = ar.pose.bones[bn]; R = Matrix.Rotation(math.radians(d), 4, axis); h = p.matrix.translation.copy(); p.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ p.matrix; bpy.context.view_layer.update()
    for q in (("LeftUpperArm", "Y", 24), ("RightUpperArm", "Y", -24), ("LeftUpperArm", "X", 26), ("RightUpperArm", "X", -26), ("RightLowerArm", "X", -40), ("LeftLowerArm", "X", -18), ("LeftUpperLeg", "X", -28), ("LeftLowerLeg", "X", 14), ("RightUpperLeg", "X", 22), ("RightLowerLeg", "X", 26)): turn(*q)
s = hl.gpu(64, (620, 1000)); hl.world((.05, .055, .065), 1.6); c = Vector((0, 0, .88)); hl.area("key", (-2.2, -2.6, 3.4), c, 1.4, 190, (1, .93, .84)); hl.area("rim", (2.4, 2.2, 2.6), c, 1.2, 150, (.75, .85, 1)); hl.area("fill", (2.6, -2.4, 1.4), c, 2.5, 40)
bpy.ops.mesh.primitive_plane_add(size=12); bpy.context.object.data.materials.append(hl.principled("floor", (.10, .10, .10), .9))
cam = bpy.data.cameras.new("c"); cam.lens = 85; o = hl.link(bpy.data.objects.new("c", cam)); a, e = math.radians(yaw), math.radians(pitch); d = 5.6; o.location = c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d; o.rotation_euler = (c - o.location).to_track_quat("-Z", "Y").to_euler(); s.camera = o; s.render.filepath = OUT; bpy.ops.render.render(write_still=True)
