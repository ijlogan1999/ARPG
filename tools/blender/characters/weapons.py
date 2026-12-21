"""weapons.py - hero weapons as hard-surface meshes (bmesh primitives).

Every weapon is modelled in the hand-socket frame (see rig.py):
origin = grip centre inside the closed fist, +Y = along the forearm
(barrel / business end), +Z = thumb side (top of a pistol), +X = back of
the hand.  Parent the FBX root to prop_r / prop_l with an identity local
transform.  (If Unity adds the -90 deg X axis-conversion rotation to the
weapon root, tick 'Bake Axis Conversion' on the weapon import.)
"""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

import bl
import materials


class Builder:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _mat_index(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _tag(self, geom, mat):
        mi = self._mat_index(mat)
        for f in geom:
            if isinstance(f, bmesh.types.BMFace):
                f.material_index = mi
                f.smooth = True

    def cyl(self, p0, p1, r0, r1=None, mat=None, segs=12, cap=True):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        q = d.to_track_quat("Z", "Y")
        M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
        res = bmesh.ops.create_cone(self.bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r0,
                                    radius2=r1 if r1 is not None else r0, depth=L, matrix=M)
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag(faces, mat)
        return res

    def box(self, c, half, mat, rot=(0, 0, 0)):
        R = Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")
        M = Matrix.Translation(Vector(c)) @ R @ Matrix.Diagonal((half[0] * 2, half[1] * 2, half[2] * 2, 1))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag(faces, mat)
        return res

    def torus(self, c, R, r, mat, axis=(0, 0, 1), segs=16, rsegs=6, sy=1.0):
        verts = []
        q = Vector(axis).to_track_quat("Z", "Y").to_matrix()
        grid = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            row = []
            for j in range(rsegs):
                b = 2 * math.pi * j / rsegs
                p = Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a) * sy, r * math.sin(b)))
                row.append(self.bm.verts.new(Vector(c) + q @ p))
            grid.append(row)
        faces = []
        for i in range(segs):
            for j in range(rsegs):
                f = self.bm.faces.new((grid[i][j], grid[(i + 1) % segs][j], grid[(i + 1) % segs][(j + 1) % rsegs], grid[i][(j + 1) % rsegs]))
                faces.append(f)
        self._tag(faces, mat)

    def sphere(self, c, r, mat, segs=12, rings=8, scale=(1, 1, 1)):
        M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((*scale, 1))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=r, matrix=M)
        faces = list({f for v in res["verts"] for f in v.link_faces})
        self._tag(faces, mat)

    def finish(self, bevel=0.0):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, me)
        bl.link(obj)
        for m in self.mats:
            me.materials.append(bpy.data.materials[m])
        if bevel:
            mod = obj.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = 1
            mod.limit_method = "ANGLE"
            mod.angle_limit = math.radians(40)
            bl.apply_modifier(obj, mod)
        bl.shade_smooth(obj)
        me.set_sharp_from_angle(angle=math.radians(35)) if hasattr(me, "set_sharp_from_angle") else None
        return obj


def _mats():
    return {k: v.name for k, v in dict(
        steel=materials.make("M_WP_GunSteel", "Metal", "#4A4A4E", smoothness=0.6),
        wood=materials.make("M_WP_Walnut", "Wood", "#5A3A24"),
        brass=materials.make("M_WP_Brass", "Metal", "#9A7B45", smoothness=0.55),
        leather=materials.make("M_WP_Leather", "Leather", "#3A2C20"),
        paper=materials.make("M_WP_Paper", "Paper", "#C9BCA0"),
        glyph=materials.make("M_WP_HueGlass", "Metal", "#5C8A7A", smoothness=0.8, metallic=0.0, emission_hex="#C6FF3A", emission_strength=6.0),
        iron=materials.make("M_WP_RustIron", "Metal", "#6A4A3A", smoothness=0.3, metallic=0.0),
    ).items()}


def revolver():
    m = _mats()
    b = Builder("WP_Revolver_Service")
    # grip (wood), tilted back towards the wrist
    b.box((0, -0.016, 0.000), (0.014, 0.016, 0.040), m["wood"], rot=(-24, 0, 0))
    b.sphere((0, -0.030, -0.034), 0.016, m["wood"], segs=10, rings=6, scale=(0.85, 1.0, 0.7))
    b.box((0, -0.006, 0.050), (0.012, 0.030, 0.012), m["steel"])               # frame top
    b.cyl((0, 0.008, 0.053), (0, 0.054, 0.053), 0.021, mat=m["steel"], segs=12)  # cylinder
    b.cyl((0, 0.050, 0.060), (0, 0.160, 0.060), 0.0075, mat=m["steel"], segs=10)  # barrel
    b.box((0, 0.100, 0.051), (0.005, 0.060, 0.005), m["steel"])                 # ejector shroud
    b.box((0, 0.155, 0.070), (0.002, 0.004, 0.004), m["steel"])                 # front sight
    b.box((0, -0.034, 0.064), (0.004, 0.010, 0.010), m["steel"], rot=(30, 0, 0))  # hammer
    b.torus((0, 0.020, 0.022), 0.016, 0.0028, m["steel"], axis=(1, 0, 0), segs=12, rsegs=5)  # trigger guard
    b.box((0, 0.016, 0.026), (0.002, 0.003, 0.010), m["steel"], rot=(-15, 0, 0))  # trigger
    return b.finish(0.0015)


def coach_shotgun():
    m = _mats()
    b = Builder("WP_Shotgun_Coach")
    for x in (-0.0125, 0.0125):
        b.cyl((x, 0.05, 0.055), (x, 0.52, 0.055), 0.0135, mat=m["steel"], segs=12)
    b.box((0, 0.28, 0.042), (0.012, 0.23, 0.007), m["steel"])               # rib
    b.box((0, 0.03, 0.050), (0.024, 0.06, 0.026), m["steel"])               # action
    b.box((0, 0.20, 0.033), (0.022, 0.10, 0.016), m["wood"])                # forend
    b.box((0, -0.010, 0.000), (0.016, 0.020, 0.045), m["wood"], rot=(-20, 0, 0))  # wrist / grip
    b.box((0, -0.170, 0.022), (0.021, 0.140, 0.036), m["wood"], rot=(9, 0, 0))     # stock
    b.box((0, -0.312, 0.000), (0.022, 0.006, 0.055), m["leather"], rot=(9, 0, 0))  # butt pad
    for x in (-0.006, 0.006):
        b.box((x, -0.020, 0.075), (0.003, 0.010, 0.008), m["steel"], rot=(35, 0, 0))  # hammers
    b.torus((0, 0.030, 0.015), 0.017, 0.003, m["steel"], axis=(1, 0, 0), segs=12, rsegs=5)
    return b.finish(0.002)


def tommy_gun():
    m = _mats()
    b = Builder("WP_TommyGun_M1928")
    b.box((0, 0.10, 0.060), (0.018, 0.13, 0.022), m["steel"])            # receiver
    b.cyl((0, 0.22, 0.062), (0, 0.48, 0.062), 0.013, mat=m["steel"], segs=12)  # finned barrel
    for i in range(8):
        y = 0.24 + i * 0.022
        b.cyl((0, y, 0.062), (0, y + 0.007, 0.062), 0.018, mat=m["steel"], segs=12)
    b.box((0, 0.50, 0.062), (0.016, 0.028, 0.016), m["steel"])           # Cutts compensator
    b.box((0, 0.00, -0.002), (0.014, 0.018, 0.045), m["wood"], rot=(-16, 0, 0))  # rear grip
    b.box((0, 0.215, 0.010), (0.013, 0.016, 0.040), m["wood"], rot=(-10, 0, 0))  # fore grip
    b.cyl((-0.035, 0.12, 0.000), (0.035, 0.12, 0.000), 0.068, mat=m["steel"], segs=20)  # drum
    b.cyl((-0.038, 0.12, 0.000), (0.038, 0.12, 0.000), 0.018, mat=m["steel"], segs=10)  # drum hub
    b.box((0, -0.18, 0.045), (0.017, 0.16, 0.030), m["wood"], rot=(4, 0, 0))   # stock
    b.box((0, -0.335, 0.040), (0.018, 0.008, 0.045), m["steel"], rot=(4, 0, 0))  # butt plate
    b.torus((0, 0.040, 0.020), 0.018, 0.003, m["steel"], axis=(1, 0, 0), segs=12, rsegs=5)
    b.box((0, 0.10, 0.086), (0.004, 0.012, 0.004), m["steel"])          # bolt knob
    return b.finish(0.002)


def tome():
    m = _mats()
    b = Builder("WP_Tome_Grimoire")
    # spine in the fist along Z, book extends towards +Y
    b.box((0, 0.125, 0), (0.038, 0.125, 0.160), m["leather"])
    b.box((0, 0.128, 0), (0.032, 0.124, 0.154), m["paper"])
    b.cyl((0, 0.0, -0.16), (0, 0.0, 0.16), 0.040, mat=m["leather"], segs=12)  # rounded spine
    for z in (-0.15, 0.15):
        for y in (0.235,):
            b.box((0, y, z), (0.041, 0.018, 0.018), m["brass"])
    b.box((0, 0.252, 0), (0.042, 0.006, 0.024), m["brass"])              # clasp
    b.torus((0.040, 0.13, 0.02), 0.035, 0.004, m["glyph"], axis=(1, 0, 0), segs=16, rsegs=5)
    b.box((0.040, 0.13, 0.02), (0.003, 0.004, 0.03), m["glyph"])
    # chain stub hanging from the spine
    for i in range(5):
        b.torus((0.0, -0.01 - i * 0.022, -0.17), 0.011, 0.0025, m["brass"], axis=(0, 0, 1) if i % 2 else (1, 0, 0), segs=10, rsegs=4)
    return b.finish(0.002)


def brass_knuckles():
    m = _mats()
    b = Builder("WP_BrassKnuckles")
    b.box((-0.022, 0.0, 0.003), (0.008, 0.012, 0.045), m["brass"])      # palm bar
    for i, z in enumerate((0.031, 0.010, -0.011, -0.031)):
        b.torus((-0.002, 0.030, z), 0.0115, 0.0042, m["brass"], axis=(0, 0, 1), segs=14, rsegs=6)
    b.box((-0.004, 0.044, 0.0), (0.012, 0.004, 0.044), m["brass"])      # striking plate
    b.box((-0.016, 0.018, 0.0), (0.004, 0.016, 0.040), m["brass"])      # web to the bar
    return b.finish(0.0015)


def relic_sceptre():
    m = _mats()
    b = Builder("WP_Relic_Sceptre")
    b.cyl((0, 0, -0.12), (0, 0, 0.36), 0.014, mat=m["wood"], segs=10)        # shaft
    b.sphere((0, 0, -0.13), 0.022, m["brass"], segs=10, rings=6)                 # pommel
    for z in (0.06, 0.32):
        b.cyl((0, 0, z), (0, 0, z + 0.02), 0.019, mat=m["brass"], segs=10)
    # reliquary cage with Hue glass vial
    b.sphere((0, 0, 0.43), 0.035, m["glyph"], segs=12, rings=8, scale=(1, 1, 1.5))
    for k in range(4):
        a = k * math.pi / 2
        p0 = (math.cos(a) * 0.03, math.sin(a) * 0.03, 0.37)
        p1 = (math.cos(a) * 0.045, math.sin(a) * 0.045, 0.43)
        p2 = (math.cos(a) * 0.012, math.sin(a) * 0.012, 0.50)
        b.cyl(p0, p1, 0.004, mat=m["brass"], segs=6)
        b.cyl(p1, p2, 0.004, mat=m["brass"], segs=6)
    b.cyl((0, 0, 0.50), (0, 0, 0.53), 0.008, 0.002, mat=m["brass"], segs=8)
    b.torus((0, 0, 0.36), 0.03, 0.005, m["brass"], segs=14, rsegs=5)
    # rusted chain wound round the shaft below the grip
    for i in range(6):
        b.torus((0.018 * math.cos(i), 0.018 * math.sin(i), -0.03 + i * 0.012), 0.009, 0.0022, m["iron"],
                axis=(math.cos(i + 1.57), math.sin(i + 1.57), 0.3), segs=8, rsegs=4)
    return b.finish(0.0015)


WEAPONS = {
    "WP_Revolver_Service": (revolver, "prop_r", "Smith & Wesson M10-style .38 service revolver"),
    "WP_Shotgun_Coach": (coach_shotgun, "prop_r", "double-barrel coach gun (left hand on forend in anims)"),
    "WP_TommyGun_M1928": (tommy_gun, "prop_r", "Thompson M1928-style SMG with 50-round drum"),
    "WP_Tome_Grimoire": (tome, "prop_l", "Scholar's grimoire held by the spine"),
    "WP_BrassKnuckles": (brass_knuckles, "prop_r", "Zealot brass knuckles (mirror for prop_l)"),
    "WP_Relic_Sceptre": (relic_sceptre, "prop_r", "reliquary sceptre with Hue vial"),
}
