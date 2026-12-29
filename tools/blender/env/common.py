"""
common.py - shared helpers for the procedural environment kit (Project Drowned Star).

Run under Blender 5.x as a Python module (`/opt/bpyenv/bin/python`) or inside Blender.

Conventions (see tools/blender/env/README in build_all.py docstring):
  * 1 Blender unit = 1 m. Blender Z up. Model FRONT / wall OUTER face looks to Blender -Y,
    which becomes Unity +Z after FBX export (forward -Z, up Y, space transform baked).
  * Every piece is built into one bmesh by a MeshBuilder `mb`, with material slots
    named M_<material id> (Unity remaps by name).
  * UVs: box projection in object space, 1 UV unit = TILE_M (2 m) so all tiling
    materials share the 512 px/m environment texel density.
  * Deterministic: every piece gets random.Random(crc32(piece id)); noise from
    mathutils.noise with fixed offsets.
"""
import math
import os
import random
import zlib
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_ENV = os.path.join(REPO, "Assets", "Art", "Environment")
TEX_DIR = os.path.join(REPO, "Assets", "Art", "Textures", "Environment")
TILE_M = 2.0

# --------------------------------------------------------------------------- materials
# id -> base colour (sRGB hex, used when no texture / for previews), roughness, metallic,
# optional texture set (T_<tex>_*), emission EV hint, alpha.
MATS = {
    "cobble_wet": dict(col="#4C4A46", rough=0.55, tex="cobble_wet"),
    "mud": dict(col="#3A2C20", rough=0.8, tex="mud"),
    "sand_wet": dict(col="#857A64", rough=0.8, tex="sand_wet"),
    "grass_grey": dict(col="#6A6A56", rough=0.9, tex="grass_grey"),
    "flagstone": dict(col="#585650", rough=0.75, tex="flagstone"),
    "gravel_ballast": dict(col="#585450", rough=0.85, tex="gravel_ballast"),
    "clapboard_weathered": dict(col="#7E7A70", rough=0.8, tex="clapboard_weathered"),
    "clapboard_painted_green": dict(col="#3E5F57", rough=0.75, tex="clapboard_painted_green"),
    "trim_paint": dict(col="#A8A294", rough=0.75, tex="trim_paint"),                 # window/door trim, faded white
    "plaster_stained": dict(col="#B49C7A", rough=0.9, tex="plaster_stained"),
    "brick_red": dict(col="#7A3E2C", rough=0.85, tex="brick_red"),
    "roof_shingle": dict(col="#5A534B", rough=0.8, tex="roof_shingle"),
    "wood_dock_wet": dict(col="#4A3E32", rough=0.75, tex="wood_dock_wet"),
    "wood_floor": dict(col="#5B4632", rough=0.7, tex="wood_floor"),
    "wood_dark": dict(col="#3A2C20", rough=0.6, tex="wood_dark"),                     # pews, furniture, handles
    "stone_granite": dict(col="#6B6862", rough=0.85, tex="stone_granite"),
    "rock_wet": dict(col="#45474A", rough=0.6, tex="rock_wet"),
    "iron_rusted": dict(col="#8A4A2B", rough=0.85, tex="iron_rusted"),
    "iron_painted_black": dict(col="#26272A", rough=0.55, tex="iron_painted_black"),
    "brass_tarnished": dict(col="#9A7B45", rough=0.45, metal=1.0, tex="brass_tarnished"),
    "copper_verdigris": dict(col="#5C8A7A", rough=0.75, tex="copper_verdigris"),
    "glass_grimy": dict(col="#C8D0C8", rough=0.25, alpha=0.35),
    "glass_museum": dict(col="#7E8A86", rough=0.06, alpha=0.08),   # polished daily: only its reflections show
    "glass_edge": dict(col="#A9B8B2", rough=0.10, alpha=0.62),      # the broken rim of a pane catches the light
    "coffin_paint": dict(col="#A08F6C", rough=0.62), "coffin_wood": dict(col="#6B4A31", rough=0.55), "coffin_blue": dict(col="#2F4650", rough=0.6), "coffin_red": dict(col="#6A2F24", rough=0.65),
    "glass_broken": dict(col="#8FA09A", rough=0.12, alpha=0.24),
    "glass_stained": dict(col="#4C3557", rough=0.3, alpha=0.6),
    "lamp_glow": dict(col="#E8A14A", rough=0.3, emit=2.0),          # gas mantle / lantern glass (EV via Unity)
    "ember": dict(col="#C8502A", rough=0.9, emit=3.0),
    "hue_emissive": dict(col="#C6FF3A", rough=0.4, emit=6.0),       # SG_Hue slot
    "water_harbour": dict(col="#1F3A3D", rough=0.05, alpha=0.8),
    "water_cistern": dict(col="#1A2A2C", rough=0.05, alpha=0.8),
    "rope": dict(col="#6E5640", rough=0.9, tex="rope"),
    "net": dict(col="#3B4A2A", rough=0.9, tex="net"),
    "linen_cotton": dict(col="#C9BFA8", rough=0.85),
    "burlap": dict(col="#8C7652", rough=0.95),
    "wool_coat": dict(col="#3A3630", rough=0.92),
    "hay": dict(col="#8C7848", rough=0.92, tex="hay"),
    "foliage_ash": dict(col="#5E604E", rough=0.9, tex="twigs", cutout=0.4),
    "plaster_white": dict(col="#A8A294", rough=0.75),               # museum mouldings and casts
    "stone_carved": dict(col="#6E6A62", rough=0.8, tex="stone_carved"),   # carved.py: figures and mouldings
    "stone_worn": dict(col="#6E6E69", rough=0.9, tex="stone_worn"),
    "fish_scale": dict(col="#7C8488", rough=0.35),
    "net_mesh": dict(col="#4A4438", rough=0.95, tex="knotted_net", cutout=0.35),
    "cork": dict(col="#7A6448", rough=0.95),
    "net_tarred": dict(col="#2A2621", rough=0.95, tex="knotted_net"),
    "apple_withered": dict(col="#5A2E22", rough=0.6),
    "bark": dict(col="#4A433B", rough=0.9, tex="bark"),
    "pumpkin": dict(col="#8A5428", rough=0.6, tex="pumpkin"),
    "car_paint_black": dict(col="#1E1F21", rough=0.35),
    "rubber": dict(col="#1E1E1E", rough=0.8),
    "leather_worn": dict(col="#3A2C20", rough=0.55),
    "coal": dict(col="#1E1E1E", rough=0.7),
    "salt_crust": dict(col="#B4AEA2", rough=0.9),
    "paper_aged": dict(col="#D8CDB4", rough=0.9),
    "wax_candle": dict(col="#D8CDB4", rough=0.6),
    "museum_paint": dict(col="#5F7A66", rough=0.55, tex="museum_paint"),
    "museum_paint_ruined": dict(col="#6E6A58", rough=0.7, tex="museum_paint_ruined"),
    "museum_marble": dict(col="#8A8478", rough=0.25, tex="museum_marble"),
    "museum_marble_ruined": dict(col="#5A5448", rough=0.7, tex="museum_marble_ruined"),
    "museum_parquet": dict(col="#7A5330", rough=0.35, tex="museum_parquet"),
    "museum_parquet_ruined": dict(col="#4A4236", rough=0.6, tex="museum_parquet_ruined"),
    "mahogany": dict(col="#5A2E1E", rough=0.35, tex="mahogany"),                    # museum joinery, polished
    "mahogany_rotten": dict(col="#3A2E26", rough=0.8, tex="mahogany_rotten"),
    "ooze_black": dict(col="#1E1E20", rough=0.06),                  # what has come up through the museum floor
    "bone": dict(col="#B8AA8A", rough=0.7),
    "iron_steel": dict(col="#7C7D7C", rough=0.42, metal=1.0),        # old plate, oiled now and then
    "pewter": dict(col="#8A8880", rough=0.48, metal=1.0),            # organ pipes: tin and lead
    "gilt": dict(col="#B08D4A", rough=0.35, metal=1.0),
    "velvet_red": dict(col="#54211E", rough=0.92, tex="velvet_red"),
    "carpet_field": dict(col="#563E35", rough=0.93, tex="carpet_field"),        # museum_surfaces.py, repeats every 0.25 m
    "carpet_border": dict(col="#533E36", rough=0.93, tex="carpet_border"),
    "carpet_field_ruined": dict(col="#3E342B", rough=0.95, tex="carpet_field_ruined"),
    "carpet_border_ruined": dict(col="#372F27", rough=0.95, tex="carpet_border_ruined"),
    "canvas_dark": dict(col="#3E3A30", rough=0.6),                  # old oil paintings
    "canvas_sky": dict(col="#6E7C82", rough=0.6),
    "paintings": dict(col="#4A4234", rough=0.42, tex="paintings"),   # paintings.py: the coast, the benefactor
    "globe": dict(col="#7A7258", rough=0.45, tex="globe"),            # globe.py
    "leaf_dark": dict(col="#2F3E2C", rough=0.55),
    "leaf_dead": dict(col="#5E4E34", rough=0.9),
    "greybox": dict(col="#808080", rough=0.5),
}


# Open (non-solid) sheets are emitted double-faced so nothing disappears under Unity's backface
# culling - except walkable ground / water surfaces, which are only ever seen from above.
SINGLE_SIDED_OK = {"carpet_field", "carpet_border", "carpet_field_ruined", "carpet_border_ruined", "cobble_wet", "mud", "sand_wet", "grass_grey", "flagstone", "gravel_ballast", "water_harbour",
                   "water_cistern", "rock_wet", "wood_floor", "museum_marble", "museum_marble_ruined",
                   "museum_parquet", "museum_parquet_ruined",
                   "net_mesh"}  # the last one: its material is double-sided


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (a,)


def get_material(mid, textured=True):
    """Blender material M_<mid>. Textured preview network when the PNG set exists."""
    name = "M_" + mid
    m = bpy.data.materials.get(name)
    if m:
        return m
    spec = MATS[mid]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(spec["col"])
    bsdf.inputs["Roughness"].default_value = spec.get("rough", 0.5)
    bsdf.inputs["Metallic"].default_value = spec.get("metal", 0.0)
    if "emit" in spec:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(spec["col"])
        bsdf.inputs["Emission Strength"].default_value = spec["emit"]
    if "alpha" in spec:
        bsdf.inputs["Alpha"].default_value = spec["alpha"]
    m.diffuse_color = hex_rgba(spec["col"])
    tex = spec.get("tex")
    if textured and tex:
        bc = os.path.join(TEX_DIR, f"T_{tex}_BaseColor.png")
        nm = os.path.join(TEX_DIR, f"T_{tex}_Normal.png")
        if os.path.exists(bc):
            ti = nt.nodes.new("ShaderNodeTexImage")
            ti.image = bpy.data.images.load(bc, check_existing=True)
            nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
            if "cutout" in spec: nt.links.new(ti.outputs["Alpha"], bsdf.inputs["Alpha"])
        if os.path.exists(nm):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = bpy.data.images.load(nm, check_existing=True)
            tn.image.colorspace_settings.name = "Non-Color"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def texture_set(mid):
    """Manifest helper: texture files for a material id (relative to repo)."""
    tex = MATS[mid].get("tex")
    if not tex:
        return None
    rel = "Assets/Art/Textures/Environment/"
    out = {k: f"{rel}T_{tex}_{k}.png" for k in ("BaseColor", "Normal", "MaskMap") if os.path.exists(os.path.join(TEX_DIR, f"T_{tex}_{k}.png"))}
    if os.path.exists(os.path.join(TEX_DIR, f"T_{tex}_Height.png")):
        out["Height"] = f"{rel}T_{tex}_Height.png"
    return out


# --------------------------------------------------------------------------- math helpers
def seed_of(s):
    return zlib.crc32(s.encode("utf-8")) & 0x7FFFFFFF


def noise3(p, scale=1.0, offset=(0.0, 0.0, 0.0)):
    """Signed Perlin noise in ~[-1, 1], deterministic."""
    return noise.noise(Vector((p[0] * scale + offset[0], p[1] * scale + offset[1], p[2] * scale + offset[2])))


def fbm3(p, scale=1.0, octaves=4, offset=(0.0, 0.0, 0.0)):
    tot, amp, norm = 0.0, 1.0, 0.0
    s = scale
    for i in range(octaves):
        tot += noise3(p, s, (offset[0] + i * 17.3, offset[1] + i * 5.1, offset[2] + i * 11.7)) * amp
        norm += amp
        amp *= 0.5
        s *= 2.0
    return tot / norm


def rot(rx=0.0, ry=0.0, rz=0.0):
    """Rotation matrix from Euler angles in DEGREES (XYZ)."""
    return (Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Rotation(math.radians(ry), 4, "Y")
            @ Matrix.Rotation(math.radians(rx), 4, "X"))


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation(Vector((x, y, z)))


def S(x, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return Matrix.Diagonal(Vector((x, y, z, 1.0)))


# --------------------------------------------------------------------------- mesh builder
class MeshBuilder:
    """Accumulates primitives into one bmesh with per-face material indices.

    `self.xf` is the current placement matrix; use `with mb.at(...)` to nest.
    `self.lod` lets builders skip fine detail for reduced variants (0 = full).
    """

    def __init__(self, name, lod=0):
        self.name = name
        self.bm = bmesh.new()
        self.mat_ids = []
        self.rng = random.Random(seed_of(name))
        self.sockets = []          # (name, Matrix world)
        self.xf = Matrix.Identity(4)
        self.lod = lod
        self.meta = {}

    # -- placement
    @contextmanager
    def at(self, m):
        old = self.xf
        self.xf = old @ m
        try:
            yield
        finally:
            self.xf = old

    def socket(self, name, loc=(0, 0, 0), m=None):
        mm = self.xf @ T(*loc) @ (m or Matrix.Identity(4))
        self.sockets.append((name, mm))

    def mi(self, mid):
        if mid not in self.mat_ids:
            self.mat_ids.append(mid)
        return self.mat_ids.index(mid)

    def _finish(self, verts, mid, faces=None):
        if faces is None:
            faces = {f for v in verts for f in v.link_faces}
        idx = self.mi(mid)
        for f in faces:
            f.material_index = idx
        return faces

    # -- primitives (all honour self.xf)
    def box(self, c, size, mid, m=None):
        """Box centred at c with full extents `size`, optional local rotation m."""
        mm = self.xf @ T(*c) @ (m or Matrix.Identity(4)) @ S(*size)
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mm)
        return self._finish(r["verts"], mid)

    def boxmm(self, lo, hi, mid):
        c = [(a + b) * 0.5 for a, b in zip(lo, hi)]
        s = [max(1e-4, b - a) for a, b in zip(lo, hi)]
        return self.box(c, s, mid)

    def cyl(self, base, r, h, mid, seg=12, r2=None, m=None, caps=True):
        """Cylinder/frustum standing on `base` along local +Z."""
        mm = self.xf @ T(*base) @ (m or Matrix.Identity(4)) @ T(0, 0, h * 0.5)
        res = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=seg,
                                    radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=mm)
        return self._finish(res["verts"], mid)

    def cyl_between(self, p0, p1, r, mid, seg=8, r2=None, caps=True):
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        L = d.length
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        m = q.to_matrix().to_4x4()
        return self.cyl(p0, r, L, mid, seg=seg, r2=r2, m=m, caps=caps)

    def sphere(self, c, r, mid, seg=12, rings=8, scale=(1, 1, 1), m=None):
        mm = self.xf @ T(*c) @ (m or Matrix.Identity(4)) @ S(*scale)
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r, matrix=mm)
        return self._finish(res["verts"], mid)

    def ico(self, c, r, mid, subdiv=2, scale=(1, 1, 1), m=None, displace=0.0, dscale=1.0, seed=0.0,
            flatten_below=None):
        """Displaced icosphere (rocks, foliage clumps). Displacement in object space."""
        mm = self.xf @ T(*c) @ (m or Matrix.Identity(4)) @ S(*scale)
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=r, matrix=Matrix.Identity(4))
        vs = res["verts"]
        off = (seed * 13.1, seed * 7.7, seed * 3.3)
        for v in vs:
            n = v.co.normalized()
            if displace:
                v.co += n * (fbm3(v.co, dscale / max(r, 1e-3), 3, off) * displace * r)
            if flatten_below is not None and v.co.z < flatten_below * r:
                v.co.z = flatten_below * r + (v.co.z - flatten_below * r) * 0.15
            v.co = mm @ v.co
        return self._finish(vs, mid)

    def poly_prism(self, pts, y0, y1, mid, plane="XZ"):
        """Extrude a 2D polygon (CCW in plane) between y0..y1 (plane XZ) or z0..z1 (plane XY)."""
        bm = self.bm
        if plane == "XZ":
            a = [bm.verts.new(self.xf @ Vector((p[0], y0, p[1]))) for p in pts]
            b = [bm.verts.new(self.xf @ Vector((p[0], y1, p[1]))) for p in pts]
        else:
            a = [bm.verts.new(self.xf @ Vector((p[0], p[1], y0))) for p in pts]
            b = [bm.verts.new(self.xf @ Vector((p[0], p[1], y1))) for p in pts]
        faces = []
        faces.append(bm.faces.new(a))
        faces.append(bm.faces.new(list(reversed(b))))
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((a[i], b[i], b[j], a[j])))
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return self._finish(None, mid, set(faces))

    def lathe(self, profile, mid, seg=16, base=(0, 0, 0), m=None, mids=None, close_top=True,
              close_bottom=True, angle=360.0):
        """Revolve [(r, z), ...] (bottom to top) around local Z. `mids` per band optional."""
        bm = self.bm
        mm = self.xf @ T(*base) @ (m or Matrix.Identity(4))
        full = abs(angle - 360.0) < 1e-6
        nseg = seg if full else seg + 1
        rings = []
        for (r, z) in profile:
            ring = []
            for i in range(nseg):
                a = math.radians(angle) * i / seg
                ring.append(bm.verts.new(mm @ Vector((r * math.cos(a), r * math.sin(a), z))))
            rings.append(ring)
        faces = []
        for k in range(len(rings) - 1):
            band = []
            for i in range(seg):
                j = (i + 1) % nseg
                quad = (rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])
                try:
                    f = bm.faces.new(quad)
                except ValueError:
                    continue
                band.append(f)
            faces += band
            if mids:
                for f in band:
                    f.material_index = self.mi(mids[min(k, len(mids) - 1)])
        if full and close_bottom and profile[0][0] > 1e-4:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
        if full and close_top and profile[-1][0] > 1e-4:
            faces.append(bm.faces.new(rings[-1]))
        bmesh.ops.remove_doubles(bm, verts=[v for r in rings for v in r], dist=1e-5)
        faces = [f for f in faces if f.is_valid]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        if mids:
            return set(faces)
        return self._finish(None, mid, set(faces))

    def loft(self, sections, mid, close_sections=False, cap=False):
        """Quad strips between consecutive sections (each a list of 3D points, same count)."""
        bm = self.bm
        rows = [[bm.verts.new(self.xf @ Vector(p)) for p in sec] for sec in sections]
        faces = []
        n = len(rows[0])
        for k in range(len(rows) - 1):
            for i in range(n if close_sections else n - 1):
                j = (i + 1) % n
                faces.append(bm.faces.new((rows[k][i], rows[k][j], rows[k + 1][j], rows[k + 1][i])))
        if cap and close_sections:
            faces.append(bm.faces.new(list(reversed(rows[0]))))
            faces.append(bm.faces.new(rows[-1]))
        return self._finish(None, mid, set(faces)), rows

    def tube(self, pts, radii, mid, seg=6, caps=True):
        """Swept circle along a 3D polyline (branches, rope, chains, fenders)."""
        pts = [Vector(p) for p in pts]
        if not isinstance(radii, (list, tuple)):
            radii = [radii] * len(pts)
        if mid in ("ooze_black", "bone") and 3 <= len(pts) <= 12:  # grown things have no corners: a curve through the points
            q, w, n = [], [], len(pts)
            for i in range(n - 1):
                a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
                for k in range(3):
                    t = k / 3
                    q.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t ** 2 + (b * 3 - a - c * 3 + d) * t ** 3) * 0.5)
                    w.append((radii[i] + (radii[i + 1] - radii[i]) * (3 * t * t - 2 * t ** 3)) * (1 + (0.10 * math.sin((i + t) * 5.1) if mid == "ooze_black" else 0)))
            pts, radii, seg = q + [pts[-1]], w + [radii[-1]], max(seg, 9 if mid == "ooze_black" else 7)
        secs = []
        prev_n = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            ref = prev_n if prev_n is not None else (Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)))
            n1 = (ref - t * ref.dot(t)).normalized()
            n2 = t.cross(n1)
            prev_n = n1
            secs.append([p + (n1 * math.cos(2 * math.pi * k / seg) + n2 * math.sin(2 * math.pi * k / seg)) * radii[i]
                         for k in range(seg)])
        return self.loft(secs, mid, close_sections=True, cap=caps)[0]

    def grid(self, x0, y0, w, d, nx, ny, mid, hfn=None, z=0.0):
        """Horizontal grid from (x0,y0) size w x d, heights z + hfn(x, y)."""
        bm = self.bm
        vs = []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                x = x0 + w * i / nx
                y = y0 + d * j / ny
                h = z + (hfn(x, y) if hfn else 0.0)
                row.append(bm.verts.new(self.xf @ Vector((x, y, h))))
            vs.append(row)
        faces = set()
        for j in range(ny):
            for i in range(nx):
                faces.add(bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])))
        self._finish(None, mid, faces)
        return vs

    def quad(self, pts, mid):
        f = self.bm.faces.new([self.bm.verts.new(self.xf @ Vector(p)) for p in pts])
        return self._finish(None, mid, {f})

    def assign_by_normal(self, faces, direction, mid, thresh=0.9):
        """Re-assign faces whose (world) normal points along `direction` (e.g. inner wall face)."""
        d = Vector(direction).normalized()
        idx = self.mi(mid)
        for f in faces:
            if f.is_valid and f.normal.dot(d) > thresh:
                f.material_index = idx

    # -- output
    def fix_normals(self):
        """Recalculate normals outward on every closed (manifold) island; open surfaces keep
        their authored winding (grids face +Z, cliff faces face outward, etc.)."""
        bm = self.bm
        seen = set()
        for f0 in bm.faces:
            if f0.index in seen or not f0.is_valid:
                continue
            stack = [f0]
            island = []
            seen.add(f0.index)
            while stack:
                f = stack.pop()
                island.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            stack.append(g)
            closed = all(len(e.link_faces) == 2 for f in island for e in f.edges)
            if closed:
                bmesh.ops.recalc_face_normals(bm, faces=island)
            else:
                self._open_faces.extend(island)

    def double_open_thin(self):
        """Open sheets (glass, net, cloth, fenders, open lathe bands) get a flipped twin so they
        render from both sides without relying on a double-sided material."""
        ids = {i for i, m in enumerate(self.mat_ids) if m not in SINGLE_SIDED_OK}
        if not ids:
            return
        bm = self.bm
        bm.normal_update()
        twins = {}  # one vertex per vertex, so that the back is as smooth as the front

        def twin(v):
            if v not in twins:
                twins[v] = bm.verts.new(v.co - v.normal * 0.002)
            return twins[v]

        for f in [f for f in self._open_faces if f.is_valid and f.material_index in ids]:
            vs = [twin(v) for v in reversed(f.verts)]
            g = bm.faces.new(vs)
            g.material_index = f.material_index

    def to_object(self, name, smooth_angle=35.0):
        bm = self.bm
        bm.faces.index_update()
        self._open_faces = []
        self.fix_normals()
        self.double_open_thin()
        bm.normal_update()
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY",
                              ngon_method="BEAUTY")
        for f in bm.faces:
            f.smooth = True
        lim = math.radians(smooth_angle)
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_face_angle(math.pi) > lim:
                e.smooth = False
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        for mid in self.mat_ids:
            me.materials.append(get_material(mid))
        box_uv(me)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def box_uv(me, tile=TILE_M):
    """Object-space box projection: 1 UV unit = `tile` metres; vertical faces keep V = up."""
    if not me.uv_layers or "UVMap" not in me.uv_layers:
        me.uv_layers.new(name="UVMap")
    me.uv_layers.active = me.uv_layers["UVMap"]
    uv = me.uv_layers["UVMap"].data
    own = me.uv_layers["Own"].data if "Own" in me.uv_layers else None       # joinery.own(): boards, staves, rope
    mark = me.attributes["own"].data if own and "own" in me.attributes else None
    vs = me.vertices
    for p in me.polygons:
        n = p.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if mark and mark[p.index].value:
            for li in p.loop_indices:
                uv[li].uv = own[li].uv
            continue
        for li in p.loop_indices:
            co = vs[me.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                u, v = co.x, (co.y if n.z >= 0 else -co.y)
            elif ax >= ay:
                u, v = (co.y if n.x >= 0 else -co.y), co.z
            else:
                u, v = (-co.x if n.y >= 0 else co.x), co.z
            uv[li].uv = (u / tile, v / tile)
    if own:
        me.uv_layers.remove(me.uv_layers["Own"])
    if mark:
        me.attributes.remove(me.attributes["own"])


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# --------------------------------------------------------------------------- scene / LOD / export
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0


def make_lod(src, name, ratio):
    """Decimate (collapse) copy of `src` as a new object (modifier applied)."""
    ob = bpy.data.objects.new(name, src.data.copy())
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    me.name = name
    bpy.data.meshes.remove(old)
    return ob


def make_hull_lod(src, name):
    """Building LOD2: convex hull 'box' impostor of LOD0, keeps the dominant material."""
    bm = bmesh.new()
    bm.from_mesh(src.data)
    counts = {}
    for f in bm.faces:
        counts[f.material_index] = counts.get(f.material_index, 0) + f.calc_area()
    dom = max(counts, key=counts.get) if counts else 0
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:], use_existing_faces=False)
    keep = {g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context="FACES_ONLY")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.material_index = dom
        f.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in src.data.materials:
        me.materials.append(m)
    box_uv(me)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _pin_fbx_timestamp():
    """Make FBX output byte-reproducible: the exporter stamps datetime.now() into the header."""
    import datetime
    from io_scene_fbx import export_fbx_bin as efb
    if getattr(efb, "_ds_pinned", False):
        return
    orig = efb.fbx_header_elements

    def fixed(root, scene_data, time=None):
        return orig(root, scene_data, time=datetime.datetime(2000, 1, 1, 0, 0, 0))
    efb.fbx_header_elements = fixed
    efb._ds_pinned = True


def export_fbx(path, objects):
    """Unity-friendly FBX: +Y up, -Z forward, 1 unit = 1 m, transforms baked, no leaf bones."""
    _pin_fbx_timestamp()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", global_scale=1.0,
        axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=True,
        mesh_smooth_type="FACE", use_tspace=True, use_mesh_modifiers=True, add_leaf_bones=False,
        bake_anim=False, path_mode="STRIP", embed_textures=False, use_custom_props=False,
        use_metadata=False, use_triangles=True)
