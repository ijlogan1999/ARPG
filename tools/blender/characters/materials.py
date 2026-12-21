"""materials.py - Blender materials from texture families + palette tints.

Export graph (what the FBX exporter understands): BaseColor image -> Principled
Base Color (socket default = tint), Normal image -> Normal Map node.  The HDRP
MaskMap cannot travel through FBX, so every material is also described in the
character manifest (textures + tint + smoothness) for the Unity-side material
setup.  preview_mode(True) inserts a tint multiply so Cycles previews match
what Unity will show (albedo = BaseColor texture * tint).
"""
import os

import bpy

import bl

TEX_DIR_REL = "Assets/Art/Textures/Characters"
_cache = {}
FAMILY_MEAN = {}  # filled by build_textures(): mean linear albedo of each family


def tex_path(family, suffix):
    return os.path.join(bl.REPO, TEX_DIR_REL, f"T_Char_{family}_{suffix}.png")


def _img(path, non_color):
    key = (path, non_color)
    if key in _cache and _cache[key].name in bpy.data.images:
        return _cache[key]
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    _cache[key] = img
    return img


# material spec registry for the manifest
SPECS = {}


def make(name, family, tint_hex, smoothness=None, metallic=None, emission_hex=None, emission_strength=0.0):
    """Create (or reuse) a material.  tint_hex is the palette colour (sRGB)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    tint_lin = bl.hex_to_lin(tint_hex)
    mean = FAMILY_MEAN.get(family, (0.75, 0.75, 0.75))
    # Unity/HDRP: albedo = tex * tint  => tint = target / mean(tex) (clamped)
    tint_comp = tuple(min(1.0, t / max(m, 1e-3)) for t, m in zip(tint_lin, mean))
    bsdf.inputs["Base Color"].default_value = (*tint_comp, 1.0)
    base = nodes.new("ShaderNodeTexImage")
    base.name = "BaseColorTex"
    base.image = _img(tex_path(family, "BaseColor"), False)
    base.location = (-600, 300)
    links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
    nrm = nodes.new("ShaderNodeTexImage")
    nrm.image = _img(tex_path(family, "Normal"), True)
    nrm.location = (-600, -300)
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.location = (-300, -300)
    links.new(nrm.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    mask = nodes.new("ShaderNodeTexImage")
    mask.name = "MaskTex"
    mask.image = _img(tex_path(family, "MaskMap"), True)
    mask.location = (-900, 0)
    sep = nodes.new("ShaderNodeSeparateColor")
    links.new(mask.outputs["Color"], sep.inputs["Color"])
    inv = nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    if smoothness is None:
        links.new(mask.outputs["Alpha"], inv.inputs[1])
    else:
        inv.inputs[1].default_value = smoothness
    links.new(inv.outputs[0], bsdf.inputs["Roughness"])
    if metallic is None:
        links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic
    if emission_hex:
        bsdf.inputs["Emission Color"].default_value = (*bl.hex_to_lin(emission_hex), 1)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if family == "Skin":
        bsdf.inputs["Subsurface Weight"].default_value = 0.15
        bsdf.inputs["Subsurface Radius"].default_value = (0.02, 0.008, 0.005)
    mat.diffuse_color = (*tint_lin, 1.0)
    SPECS[name] = dict(
        name=name, family=family, palette_hex=tint_hex,
        tint_linear=[round(c, 4) for c in tint_comp],
        base_color=f"{TEX_DIR_REL}/T_Char_{family}_BaseColor.png",
        normal=f"{TEX_DIR_REL}/T_Char_{family}_Normal.png",
        mask_map=f"{TEX_DIR_REL}/T_Char_{family}_MaskMap.png",
        smoothness_override=smoothness, metallic_override=metallic,
        emission_hex=emission_hex, emission_ev100=(7.0 if emission_hex else None),
        hdrp_shader=("HDRP/Lit (SSS: Skin diffusion profile)" if family == "Skin" else
                     "HDRP/Fabric (CottonWool)" if family in ("Wool", "Tweed", "Knit", "Linen", "Canvas", "Bandage", "Felt") else
                     "HDRP/Lit"),
    )
    return mat


def preview_mode(on=True):
    """Insert/remove a multiply(tex, tint) node so Cycles shows tex*tint."""
    for mat in bpy.data.materials:
        if not mat.node_tree or "BaseColorTex" not in mat.node_tree.nodes:
            continue
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes["BaseColorTex"]
        mix = nt.nodes.get("PreviewTint")
        if on and mix is None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.name = "PreviewTint"
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = bsdf.inputs["Base Color"].default_value[:]
            nt.links.new(tex.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        elif not on and mix is not None:
            nt.nodes.remove(mix)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
