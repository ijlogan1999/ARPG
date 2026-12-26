"""Creature material registry.

Every material is (texture set, sRGB tint, extras). In Unity HDRP Lit:
    _BaseColorMap = T_Cr_<set>_BaseColor, _BaseColor = tint (multiplied)
    _MaskMap      = T_Cr_<set>_MaskMap   (R metal, G AO, B detail, A smoothness)
    _NormalMap    = T_Cr_<set>_Normal    (OpenGL)
`M_Hue` is the single Star-touched emissive slot: replace with SG_Hue (ART_DIRECTION 1.2)
in Unity; the Blender stand-in is a flat hue_ref emission.

Hallucination variants (phantoms) are NOT separate models: swap every slot to the phantom
material (VFX owns: desaturated #9A8FB0, no shadow) at runtime.
"""
import os
import bpy
from . import textures

# key -> dict(set=texture set or None, tint=hex, rough=override?, emit=(hex, strength), notes)
MATS = {
    # --- skins
    "SkinDrowned":   dict(set="SkinDrowned", tint="#FFFFFF", hdrp="Lit, SSS profile DrownedSkin"),
    "SkinDrownedPale": dict(set="SkinDrowned", tint="#E8EEF0", hdrp="Lit, SSS DrownedSkin; porcelain sheen"),
    "SkinPallid":    dict(set="SkinDrowned", tint="#E6D8CC", hdrp="Lit, SSS Skin; cold human skin"),
    "SkinAsh":       dict(set="SkinAsh", tint="#FFFFFF", hdrp="Lit; detail mask B = cracks -> Hue leak"),
    "HideAsh":       dict(set="SkinAsh", tint="#E4E0D8", hdrp="Lit; heifer hide like dried paint"),
    "SkinBloated":   dict(set="SkinDrowned", tint="#F0E6DA", hdrp="Lit, SSS; Orchard-Father, lit from within"),
    "SkinFaceless":  dict(set="SkinDrowned", tint="#F4F0EC", hdrp="Lit, smoothness x1.3 (porcelain); Usher"),
    "FleshWrong":    dict(set="FleshWrong", tint="#FFFFFF", hdrp="Lit; roughness noise per ART 4.1"),
    # --- cloth
    "OilskinYellow": dict(set="Oilskin", tint="#D8A848", hdrp="Lit; mat_oilskin classic yellow"),
    "OilskinGreen":  dict(set="Oilskin", tint="#6E8C80", hdrp="Lit; mat_oilskin sea_green"),
    "OilskinBlack":  dict(set="Oilskin", tint="#505050", hdrp="Lit; black oilskin (gunman)"),
    "RubberApron":   dict(set="Oilskin", tint="#7A6A5A", hdrp="Lit; cannery rubber"),
    "WoolCharcoal":  dict(set="Wool", tint="#6A6660", hdrp="Fabric Wool; suits"),
    "WoolNavy":      dict(set="Wool", tint="#56627A", hdrp="Fabric Wool; jersey"),
    "WoolBrown":     dict(set="Wool", tint="#8A7660", hdrp="Fabric Wool; tweed/trousers"),
    "WoolBlack":     dict(set="Wool", tint="#484848", hdrp="Fabric Wool; morning coat"),
    "ClothRotten":   dict(set="ClothRotten", tint="#B0A898", hdrp="Fabric; generic rotten cloth (shawls, scarves, rags)"),
    "ClothSurplice": dict(set="ClothRotten", tint="#E0DCCF", hdrp="Fabric Cotton; salt-stiff surplice"),
    "ClothStole":    dict(set="ClothRotten", tint="#6E9070", hdrp="Fabric; seaweed-green Congregation stole"),
    "ClothSmock":    dict(set="ClothRotten", tint="#A8A08A", hdrp="Fabric Cotton; net-mender smock"),
    "ClothDress":    dict(set="ClothRotten", tint="#9A9098", hdrp="Fabric Cotton; print dress, greyed"),
    "ClothOveralls": dict(set="Canvas", tint="#8A94A0", hdrp="Fabric Cotton; denim overalls"),
    "ClothVestment": dict(set="ClothRotten", tint="#C8C0A8", hdrp="Fabric; Crane's rotted alb"),
    "ClothChasuble": dict(set="ClothRotten", tint="#7A8E7A", hdrp="Fabric; Crane's chasuble, verdigris-green, wet/dry wrong"),
    "ClothDalmatic": dict(set="ClothRotten", tint="#8A5A4A", hdrp="Fabric; Deacon's dalmatic, faded red"),
    "ClothCoatFarm": dict(set="ClothRotten", tint="#8A7A62", hdrp="Fabric; farm coat"),
    "Canvas":        dict(set="Canvas", tint="#FFFFFF", hdrp="Lit; diving suit canvas"),
    "Burlap":        dict(set="Canvas", tint="#C8B898", hdrp="Lit; scarecrow head sack"),
    "Leather":       dict(set="Leather", tint="#FFFFFF", hdrp="Lit; mat_leather_worn"),
    "LeatherBlack":  dict(set="Leather", tint="#707070", hdrp="Lit; black gloves/shoes"),
    "Cork":          dict(set="Canvas", tint="#B89A70", hdrp="Lit; cork life-vest blocks"),
    # --- hard
    "Brass":         dict(set="Brass", tint="#FFFFFF", hdrp="Lit metallic by mask"),
    "Iron":          dict(set="Iron", tint="#FFFFFF", hdrp="Lit metallic by mask"),
    "IronDark":      dict(set="Iron", tint="#8A8A8A", hdrp="Lit; gun metal"),
    "Wood":          dict(set="Wood", tint="#FFFFFF", hdrp="Lit"),
    "Bark":          dict(set="Bark", tint="#FFFFFF", hdrp="Lit"),
    "Straw":         dict(set="Straw", tint="#FFFFFF", hdrp="Lit; detail mask B = Hue glow in stuffing"),
    "Barnacle":      dict(set="BarnacleCrust", tint="#FFFFFF", hdrp="Lit"),
    "Scales":        dict(set="Scales", tint="#FFFFFF", hdrp="Lit; fish-scale mask"),
    "Chitin":        dict(set="Chitin", tint="#FFFFFF", hdrp="Lit, Iridescence mask = MaskMap B, thickness 0.6-0.9"),
    "BonePlaster":   dict(set="BonePlaster", tint="#C8C4BC", hdrp="Lit"),
    "BoneGnawed":    dict(set="BonePlaster", tint="#E8C8C0", hdrp="Lit; undercroft pink variant"),
    "FurRat":        dict(set="FurRat", tint="#FFFFFF", hdrp="Lit (VAT-animated in Unity)"),
    "PaperMatte":    dict(set="PaperMatte", tint="#FFFFFF", hdrp="Lit, smoothness 0, double-sided; no thickness"),
    "Glass":         dict(set=None, tint="#1A2426", rough=0.05, hdrp="Lit transparent; diver porthole (dark water)"),
    "LanternGlass":  dict(set=None, tint="#C8D0C8", rough=0.1, alpha=0.3, hdrp="Lit transparent grimy glass (mat_glass_grimy)"),
    "EyeDark":       dict(set=None, tint="#1E1A1C", rough=0.1, hdrp="Lit; wet black eyes / sockets"),
    "Teeth":         dict(set=None, tint="#C8BCA0", rough=0.4, hdrp="Lit; human molars"),
    "Seaweed":       dict(set="ClothRotten", tint="#5A6E3A", hdrp="Lit, alpha-clip candidate; kelp"),
    "Rope":          dict(set="Canvas", tint="#9A8A68", hdrp="Lit"),
    "Hair":          dict(set="FurRat", tint="#6A6460", hdrp="Lit hair; wet"),
    "SacCyan":       dict(set=None, tint="#7EC8C0", rough=0.1, emit=("#2EF7D0", 0.6),
                          hdrp="Lit translucent (transmission), faint cyan emissive 6 EV; spitter throat sac"),
    "Gold":          dict(set="Brass", tint="#FFE8A0", hdrp="Lit metallic; watch chain"),
    "Carnation":     dict(set=None, tint="#9A9894", rough=0.8, hdrp="Lit; grey carnation"),
    "FaceVoid":      dict(set=None, tint="#141414", rough=1.0, hdrp="Unlit near-black, receives no light (Deacon's face stays dark)"),
    "Apple":         dict(set=None, tint="#7A2A20", rough=0.35, hdrp="Lit; apples ripening on the Orchard-Father"),
    "Ribbon":        dict(set="ClothRotten", tint="#C89AA0", hdrp="Fabric; child's ribbon (Ada's quest tie-in)"),
    "CandleWax":     dict(set=None, tint="#D8CDB4", rough=0.5, hdrp="Lit SSS wax; congregation candles in Crane's back"),
    "Flame":         dict(set=None, tint="#E8A14A", rough=1.0, emit=("#E8A14A", 8.0), hdrp="Unlit emissive lamp_amber 1850 K (human light)"),
    "AshCloth":      dict(set="ClothRotten", tint="#A8A6A0", hdrp="Fabric; Hue-drained grey clothing"),
    "Rubber":        dict(set="Oilskin", tint="#3A3634", hdrp="Lit; diving hose / boots rubber"),
    "MothWing":      dict(set=None, tint="#9A968A", rough=0.9, hdrp="Lit, double-sided; dusty moth wings"),
    "HueVeil":       dict(set=None, tint="#2EF7D0", rough=0.5, emit=("#7B3CFF", 1.5), alpha=0.13,
                          hdrp="SG_Hue variant, double-sided: transparent additive veil, alpha ~0.13, ignores fog; lights the wrong things (VFX)"),
    # --- one baked sheet for one creature (crlib/flesh.py)
    "Heifer":        dict(set="Heifer", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet"),
    "Crawler":       dict(set="Crawler", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet"),
    "Whelp":         dict(set="Whelp", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet"),
    "Rat":           dict(set="Rat", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet"),
    "Colour":        dict(set="Colour", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet, most of it is glow"),
    "RatCrack":      dict(set="RatCrack", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet"),
    "Moth":          dict(set="Moth", tint="#FFFFFF", sheet=True, hdrp="Lit, double-sided; own sheet"),
    "Unclassified":  dict(set="Unclassified", tint="#FFFFFF", sheet=True, hdrp="Lit; own sheet"),
    # --- the Star
    "Hue":           dict(set=None, tint="#C6FF3A", rough=0.4, emit=("#C6FF3A", 6.0), name="M_Hue",
                          hdrp="SG_Hue sub-graph (ART 1.2): OKLab cycle, ignores fog, local CA, 7-9 EV"),
}


def mat_name(key):
    return MATS[key].get("name", "M_Cr_" + key)


def _srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, a=1.0):
    h = h.lstrip("#")
    return tuple(_srgb_to_lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (a,)


def _img(path, noncolor):
    name = os.path.basename(path)
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(path, check_existing=True)
        im.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
    return im


def get(key):
    name = mat_name(key)
    m = bpy.data.materials.get(name)
    if m:
        return m
    d = MATS[key]
    m = bpy.data.materials.new(name)
    m["cr_registry"] = True
    m.use_nodes = True
    nt = m.node_tree
    n = nt.nodes
    bsdf = n.get("Principled BSDF")
    out = n.get("Material Output")
    tint = hex_lin(d["tint"])
    bsdf.inputs["Base Color"].default_value = tint
    m.diffuse_color = tint
    if d.get("set"):
        p = textures.tex_paths(d["set"])
        tc = n.new("ShaderNodeTexImage"); tc.image = _img(p["BaseColor"], False)
        tm = n.new("ShaderNodeTexImage"); tm.image = _img(p["MaskMap"], True)
        tn = n.new("ShaderNodeTexImage"); tn.image = _img(p["Normal"], True)
        mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(tc.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = tint
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        sep = n.new("ShaderNodeSeparateColor")
        nt.links.new(tm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
        inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        nt.links.new(tm.outputs["Alpha"], inv.inputs[1])
        nt.links.new(inv.outputs[0], bsdf.inputs["Roughness"])
        nm = n.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Roughness"].default_value = d.get("rough", 0.5)
    if d.get("alpha") is not None:
        bsdf.inputs["Alpha"].default_value = d["alpha"]
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    if d.get("emit"):
        col, strength = d["emit"]
        bsdf.inputs["Emission Color"].default_value = hex_lin(col)
        bsdf.inputs["Emission Strength"].default_value = strength
    return m


def describe(key):
    d = MATS[key]
    out = {"name": mat_name(key), "tint": d["tint"], "hdrp": d.get("hdrp", "")}
    if d.get("set"):
        p = textures.tex_paths(d["set"])
        out["textures"] = {k: os.path.relpath(v, textures.REPO).replace(os.sep, "/") for k, v in p.items()}
        if not d.get("sheet"):
            out["detail_mask"] = textures.TEXTURE_SETS[d["set"]][3]
        elif os.path.exists(p["BaseColor"].replace("BaseColor", "Emissive")):
            out["textures"]["Emissive"] = out["textures"]["BaseColor"].replace("BaseColor", "Emissive")
    else:
        out["smoothness"] = round(1 - d.get("rough", 0.5), 2)
    if d.get("alpha") is not None:
        out["alpha"] = d["alpha"]
        out["surface"] = "transparent"
    if d.get("emit"):
        out["emissive"] = {"color": d["emit"][0], "note": "Hue EV100 7-9 per ART 1.2" if key == "Hue" else "low"}
    return out


def describe_all():
    return {k: describe(k) for k in MATS}
