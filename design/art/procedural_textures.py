"""
procedural_textures.py — Project Drowned Star
Owner: Art Director. Fallback PBR texture generator for when CC0 sources
(ambientCG, Poly Haven) are unreachable. See design/art/ART_DIRECTION.md §4.3.

Run headless with Blender 4.x:
    blender -b -P design/art/procedural_textures.py -- \
        --out Assets/Art/Textures/Procedural --res 2048 --materials all

Outputs per material <id> (Unity HDRP conventions):
    T_<id>_BaseColor.png   sRGB
    T_<id>_MaskMap.png     linear RGBA = metallic, AO, detail mask, smoothness
    T_<id>_Normal.png      tangent space, OpenGL (Y+)
    T_<id>_Height.png      linear, 0.5 = base plane
    T_<id>_Puddle.png      (cobble only) linear puddle mask for SG_Wetness

All textures tile seamlessly: noise/voronoi are sampled on a flat (Clifford)
torus in 4D, banded patterns use integer frequencies of the UV.

Method: every channel is built as a shader-node expression, routed into an
Emission shader and baked (Cycles EMIT bake). Normal and AO are derived from
the baked height in numpy with wrap-around, so they also tile.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np

TAU = 2.0 * math.pi


# --------------------------------------------------------------------------- utils
def hex_lin(h):
    """sRGB hex -> linear RGBA tuple for Blender node colour inputs."""
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def sock(node, identifier, outputs=False):
    """Find a socket by identifier (robust across Blender 4.x Mix-node layouts)."""
    coll = node.outputs if outputs else node.inputs
    for s in coll:
        if s.identifier == identifier:
            return s
    return coll[identifier]


class G:
    """Tiny node-graph builder."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.n = self.nt.nodes
        self.l = self.nt.links
        self._torus = None

    def link(self, a, b):
        self.l.new(a, b)

    def _in(self, node_input, value):
        if hasattr(value, "is_output"):
            self.link(value, node_input)
        else:
            node_input.default_value = value

    # torus coordinates: (cos u, sin u, cos v) + W = sin v, radius 1/2pi
    def torus(self):
        if self._torus:
            return self._torus
        tc = self.n.new("ShaderNodeTexCoord")
        sep = self.n.new("ShaderNodeSeparateXYZ")
        self.link(tc.outputs["UV"], sep.inputs[0])
        r = 1.0 / TAU
        parts = []
        for axis in (0, 1):
            ang = self.math("MULTIPLY", sep.outputs[axis], TAU)
            parts.append(self.math("MULTIPLY", self.math("COSINE", ang), r))
            parts.append(self.math("MULTIPLY", self.math("SINE", ang), r))
        comb = self.n.new("ShaderNodeCombineXYZ")
        self.link(parts[0], comb.inputs[0])
        self.link(parts[1], comb.inputs[1])
        self.link(parts[2], comb.inputs[2])
        self._torus = (comb.outputs[0], parts[3])
        return self._torus

    def uv(self, axis):
        tc = self.n.new("ShaderNodeTexCoord")
        sep = self.n.new("ShaderNodeSeparateXYZ")
        self.link(tc.outputs["UV"], sep.inputs[0])
        return sep.outputs[axis]

    def math(self, op, a, b=None, c=None):
        m = self.n.new("ShaderNodeMath")
        m.operation = op
        self._in(m.inputs[0], a)
        if b is not None:
            self._in(m.inputs[1], b)
        if c is not None:
            self._in(m.inputs[2], c)
        return m.outputs[0]

    def noise(self, scale, detail=4.0, rough=0.5, kind="FBM", seed_w=0.0):
        """Seamless 4D noise. `scale` = features per tile."""
        vec, w = self.torus()
        t = self.n.new("ShaderNodeTexNoise")
        t.noise_dimensions = "4D"
        if hasattr(t, "noise_type"):          # Blender 4.1+ (Musgrave merged)
            t.noise_type = kind
        self.link(vec, t.inputs["Vector"])
        # seed_w offsets W so two noises with the same scale decorrelate
        self.link(self.math("ADD", w, seed_w) if seed_w else w, t.inputs["W"])
        t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = detail
        t.inputs["Roughness"].default_value = rough
        return t.outputs["Fac"]

    def voronoi(self, scale, feature="F1", randomness=1.0, out="Distance"):
        vec, w = self.torus()
        v = self.n.new("ShaderNodeTexVoronoi")
        v.voronoi_dimensions = "4D"
        v.feature = feature
        self.link(vec, v.inputs["Vector"])
        self.link(w, v.inputs["W"])
        v.inputs["Scale"].default_value = scale
        v.inputs["Randomness"].default_value = randomness
        return v.outputs[out]

    def ramp(self, fac, stops):
        """stops: list of (pos, hex or float). Returns Color output."""
        r = self.n.new("ShaderNodeValToRGB")
        self._in(r.inputs["Fac"], fac)
        els = r.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for el, (pos, val) in zip(els, stops):
            el.position = pos
            el.color = hex_lin(val) if isinstance(val, str) else (val, val, val, 1.0)
        return r.outputs["Color"]

    def mix_col(self, fac, a, b):
        m = self.n.new("ShaderNodeMix")
        m.data_type = "RGBA"
        self._in(sock(m, "Factor_Float"), fac)
        self._in(sock(m, "A_Color"), hex_lin(a) if isinstance(a, str) else a)
        self._in(sock(m, "B_Color"), hex_lin(b) if isinstance(b, str) else b)
        return sock(m, "Result_Color", outputs=True)

    def lerp(self, fac, a, b):
        # a + (b - a) * fac   (floats or sockets)
        return self.math("MULTIPLY_ADD", fac, self.math("SUBTRACT", b, a), a)

    def step(self, edge, x, soft=0.02):
        """smoothstep-ish threshold: 0 below edge, 1 above."""
        m = self.n.new("ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        self._in(m.inputs["Value"], x)
        m.inputs["From Min"].default_value = edge - soft
        m.inputs["From Max"].default_value = edge + soft
        return m.outputs["Result"]


# --------------------------------------------------------------------------- materials
# Each builder returns dict: base (colour socket), rough, metal, height (0..1), [puddle]

def mat_cobble_wet(g):
    edge = g.voronoi(6.0, "DISTANCE_TO_EDGE", 0.85)
    cell = g.voronoi(6.0, "F1", 0.85, out="Color")
    rgb2bw = g.n.new("ShaderNodeRGBToBW")
    g.link(cell, rgb2bw.inputs[0])
    stone_mask = g.step(0.06, edge, 0.02)                  # 1 = stone, 0 = mortar
    stone_col = g.ramp(rgb2bw.outputs[0], [(0.0, "#3F3D39"), (1.0, "#5B5750")])
    grime = g.noise(25.0, 6.0, 0.6)
    col = g.mix_col(stone_mask, "#2E2B27", stone_col)
    col = g.mix_col(g.math("MULTIPLY", grime, 0.15), col, "#1E1C19")
    dome = g.step(0.25, edge, 0.2)
    detail = g.noise(40.0, 3.0, 0.5, seed_w=3.1)
    height = g.math("ADD", g.math("MULTIPLY", dome, 0.8), g.math("MULTIPLY", detail, 0.1), )
    height = g.math("ADD", height, 0.05)
    low = g.noise(1.5, 1.0, 0.5, seed_w=7.7)
    puddle = g.math("MULTIPLY", g.step(0.62, low, 0.03),
                    g.math("SUBTRACT", 1.0, g.step(0.35, height, 0.05)))
    rough = g.lerp(stone_mask, 0.85, 0.55)
    return dict(base=col, rough=rough, metal=0.0, height=height, puddle=puddle)


def mat_clapboard_weathered(g):
    v = g.uv(1)
    u = g.uv(0)
    boards = 7.0                                            # ~0.15 m per board on 1 m tile
    saw = g.math("FRACT", g.math("MULTIPLY", v, boards))     # 0..1 within each board
    row = g.math("FLOOR", g.math("MULTIPLY", v, boards))
    joint = g.math("FRACT", g.math("ADD", g.math("MULTIPLY", u, 2.0), g.math("MULTIPLY", row, 0.37)))
    joint_mask = g.math("SUBTRACT", 1.0, g.step(0.01, joint, 0.004))
    grain = g.noise(30.0, 8.0, 0.6, kind="FBM", seed_w=1.3)
    wood = g.ramp(grain, [(0.3, "#5A4532"), (0.7, "#6E5640")])
    peel_n = g.noise(8.0, 10.0, 0.65, seed_w=4.2)
    peel = g.step(0.58, g.math("ADD", peel_n, g.math("MULTIPLY", saw, 0.08)), 0.01)  # 1 = bare wood
    col = g.mix_col(peel, "#7E7A70", wood)
    salt = g.noise(4.0, 2.0, 0.5, seed_w=9.0)
    col = g.mix_col(g.math("MULTIPLY", g.step(0.7, salt, 0.1), 0.25), col, "#D8D2C4")
    height = g.math("SUBTRACT", g.math("MULTIPLY", saw, 0.8), g.math("MULTIPLY", joint_mask, 0.3))
    height = g.math("SUBTRACT", height, g.math("MULTIPLY", peel, 0.05))
    rough = g.lerp(peel, 0.80, 0.70)
    return dict(base=col, rough=rough, metal=0.0, height=height)


def mat_iron_rusted(g):
    rust_n = g.noise(5.0, 8.0, 0.6, kind="RIDGED_MULTIFRACTAL")
    rust = g.step(0.45, rust_n, 0.08)                      # 1 = rust
    pits = g.voronoi(60.0, "F1", 1.0)
    pit_mask = g.math("SUBTRACT", 1.0, g.step(0.12, pits, 0.03))
    rust_col = g.ramp(g.noise(18.0, 5.0, 0.55, seed_w=2.0),
                      [(0.0, "#4A2419"), (0.5, "#8A4A2B"), (1.0, "#B46A3C")])
    col = g.mix_col(rust, "#3C3B3A", rust_col)
    height = g.math("ADD", 0.5, g.math("SUBTRACT", g.math("MULTIPLY", rust, 0.1),
                                       g.math("MULTIPLY", pit_mask, 0.16)))
    rough = g.lerp(rust, 0.35, 0.85)
    metal = g.math("SUBTRACT", 1.0, g.math("ROUND", rust))  # binary metallic
    return dict(base=col, rough=rough, metal=metal, height=height)


def mat_oilskin(g):
    folds = g.noise(3.0, 2.0, 0.5)
    crease = g.noise(9.0, 3.0, 0.5, kind="RIDGED_MULTIFRACTAL", seed_w=5.0)
    height = g.math("ADD", g.math("MULTIPLY", folds, 0.7), g.math("MULTIPLY", crease, 0.3))
    ridge = g.step(0.65, height, 0.1)
    col = g.mix_col(g.math("MULTIPLY", g.math("SUBTRACT", 1.0, height), 0.5), "#B48A2E", "#6E5020")
    col = g.mix_col(g.math("MULTIPLY", ridge, 0.4), col, "#D8C080")
    rough = g.lerp(ridge, 0.30, 0.45)
    return dict(base=col, rough=rough, metal=0.0, height=height)


def mat_wool_coat(g):
    u, v = g.uv(0), g.uv(1)
    n = 120.0
    wu = g.math("SINE", g.math("MULTIPLY", u, TAU * n))
    wv = g.math("SINE", g.math("MULTIPLY", v, TAU * n))
    weave = g.math("MULTIPLY_ADD", g.math("MULTIPLY", wu, wv), 0.5, 0.5)
    fuzz = g.noise(400.0, 2.0, 0.5, seed_w=6.0)
    fleck = g.voronoi(200.0, "F1", 1.0, out="Color")
    fleck_bw = g.n.new("ShaderNodeRGBToBW")
    g.link(fleck, fleck_bw.inputs[0])
    col = g.mix_col(g.math("MULTIPLY", fuzz, 0.2), "#3A3630", "#4A443C")
    col = g.mix_col(g.step(0.96, fleck_bw.outputs[0], 0.005), col, "#8A4A2B")
    col = g.mix_col(g.math("SUBTRACT", 1.0, g.step(0.04, fleck_bw.outputs[0], 0.005)), col, "#5C8A7A")
    height = g.math("ADD", g.math("MULTIPLY", weave, 0.7), g.math("MULTIPLY", fuzz, 0.3))
    rough = g.lerp(fuzz, 0.89, 0.95)
    return dict(base=col, rough=rough, metal=0.0, height=height)


def mat_salt_crust(g):
    cr = g.voronoi(14.0, "DISTANCE_TO_EDGE", 1.0)
    n = g.noise(20.0, 6.0, 0.6)
    col = g.ramp(n, [(0.0, "#A8A090"), (1.0, "#D8D2C4")])
    height = g.math("ADD", g.math("MULTIPLY", g.step(0.05, cr, 0.03), 0.6), g.math("MULTIPLY", n, 0.4))
    return dict(base=col, rough=0.9, metal=0.0, height=height)


def mat_plaster_stained(g):
    v = g.uv(1)
    tide = g.math("MULTIPLY_ADD", g.math("SINE", g.math("MULTIPLY", v, TAU * 5)), 0.5, 0.5)
    low = g.math("SUBTRACT", 1.0, g.step(0.35, v, 0.05))   # stains only on lower third
    stain = g.math("MULTIPLY", g.math("MULTIPLY", g.step(0.8, tide, 0.05), low), 0.5)
    blotch = g.noise(3.0, 6.0, 0.6)
    col = g.mix_col(g.math("ADD", stain, g.math("MULTIPLY", g.step(0.6, blotch, 0.1), 0.3)), "#B49C7A", "#6E5640")
    height = g.math("MULTIPLY", g.noise(30.0, 4.0, 0.5, seed_w=2.0), 0.3)
    return dict(base=col, rough=0.9, metal=0.0, height=height)


MATERIALS = {
    "cobble_wet": mat_cobble_wet,
    "clapboard_weathered": mat_clapboard_weathered,
    "iron_rusted": mat_iron_rusted,
    "oilskin": mat_oilskin,
    "wool_coat": mat_wool_coat,
    "salt_crust": mat_salt_crust,
    "plaster_stained": mat_plaster_stained,
}


# --------------------------------------------------------------------------- baking
def setup_scene(res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "Standard"
    sc.render.bake.margin = 0
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    plane = bpy.context.active_object
    return plane


def bake_channel(g, plane, out_sock, name, res, colour):
    nt = g.nt
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    if hasattr(out_sock, "is_output"):
        nt.links.new(out_sock, em.inputs["Color"])  # float sockets convert to grey
    else:
        em.inputs["Color"].default_value = (out_sock, out_sock, out_sock, 1.0)
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    img = bpy.data.images.new(name, res, res, alpha=False, float_buffer=not colour)
    img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    bpy.context.view_layer.objects.active = plane
    plane.select_set(True)
    bpy.ops.object.bake(type="EMIT")
    arr = np.array(img.pixels[:], dtype=np.float32).reshape(res, res, 4)
    nt.nodes.remove(tex)
    nt.nodes.remove(em)
    return img, arr


def save_rgba(arr, path, colour):
    res = arr.shape[0]
    img = bpy.data.images.new(os.path.basename(path), res, res, alpha=True)
    img.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx, ny, nz = -dx * strength, -dy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    # Blender image rows go bottom->top, so +row = +V = OpenGL Y+
    return np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5, np.ones_like(h)], -1)


def ao_from_height(h, radius=8):
    blur = h.copy()
    for _ in range(3):  # cheap wrap-around box blur
        acc = np.zeros_like(blur)
        for s in range(-radius, radius + 1, max(1, radius // 4)):
            acc += np.roll(blur, s, 0) + np.roll(blur, s, 1)
        blur = acc / (2 * len(range(-radius, radius + 1, max(1, radius // 4))))
    cav = np.clip((h - blur) * 4.0 + 1.0, 0.0, 1.0)
    return 0.6 + 0.4 * cav


NORMAL_STRENGTH = {"cobble_wet": 40, "clapboard_weathered": 30, "iron_rusted": 25,
                   "oilskin": 18, "wool_coat": 10, "salt_crust": 20, "plaster_stained": 8}


def build(mat_id, out_dir, res):
    plane = setup_scene(res)
    mat = bpy.data.materials.new("M_" + mat_id)
    mat.use_nodes = True
    plane.data.materials.append(mat)
    g = G(mat)
    ch = MATERIALS[mat_id](g)
    pre = os.path.join(out_dir, "T_" + mat_id)

    _, base = bake_channel(g, plane, ch["base"], mat_id + "_base", res, True)
    save_rgba(base, pre + "_BaseColor.png", True)
    _, rough = bake_channel(g, plane, ch["rough"], mat_id + "_rough", res, False)
    _, metal = bake_channel(g, plane, ch["metal"], mat_id + "_metal", res, False)
    _, height = bake_channel(g, plane, ch["height"], mat_id + "_height", res, False)
    h = height[..., 0]
    h = (h - h.min()) / max(1e-6, h.max() - h.min())
    save_rgba(np.stack([h, h, h, np.ones_like(h)], -1), pre + "_Height.png", False)
    save_rgba(normal_from_height(h, NORMAL_STRENGTH.get(mat_id, 20) * res / 2048.0), pre + "_Normal.png", False)
    ao = ao_from_height(h)
    mask = np.stack([metal[..., 0], ao, np.ones_like(h), 1.0 - rough[..., 0]], -1)
    save_rgba(mask, pre + "_MaskMap.png", False)
    if "puddle" in ch:
        _, pud = bake_channel(g, plane, ch["puddle"], mat_id + "_puddle", res, False)
        p = pud[..., 0]
        save_rgba(np.stack([p, p, p, np.ones_like(p)], -1), pre + "_Puddle.png", False)
    print("[procedural_textures] wrote", pre + "_*")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="Assets/Art/Textures/Procedural")
    ap.add_argument("--res", type=int, default=2048)
    ap.add_argument("--materials", default="all", help="comma list or 'all': " + ",".join(MATERIALS))
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    ids = list(MATERIALS) if a.materials == "all" else a.materials.split(",")
    for mid in ids:
        build(mid.strip(), os.path.abspath(a.out), a.res)


if __name__ == "__main__":
    main()
