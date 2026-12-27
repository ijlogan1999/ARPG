"""The light game model of a person.  blender -b -P game.py -- <id> [size]

Reads hero/work/people/<id>.npz. Every part loses triangles down to its share, all lie on one sheet, the folds, colours and wear of the high model are baked onto it.
-> Assets/Art/People/<id>/<id>.fbx (LOD0, LOD1, bones), T_<id>_{BaseColor,Normal,MaskMap}.png
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hero")); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import hl, bpy, numpy as np
from mathutils import Vector, kdtree
import fig_render as fr
A = hl.args(); ID = A[0]; SIZE = int(A[1]) if len(A) > 1 else 2048; T0 = time.time()
D = np.load(os.path.join(hl.WORK, "people", ID + ".npz")); OUT = os.path.join(hl.REPO, "Assets", "Art", "People", ID); os.makedirs(OUT, exist_ok=True)
# part: triangles at LOD0, share of the sheet per area, kind of surface
SHARE = dict(body=(3600, 1.5, "skin"), eyeLeft=(110, 5, "eye"), eyeRight=(110, 5, "eye"), LeftBoot=(420, 1, "leather"), RightBoot=(420, 1, "leather"), LeftSole0=(60, .6, "leather"), LeftSole1=(60, .6, "leather"), RightSole0=(60, .6, "leather"), RightSole1=(60, .6, "leather"),
             pshirt=(260, 1, "knit"), scollar=(200, 1, "linen"), ptrousers=(1500, 1, "wool"), coat=(3000, 1, "wool"), ccollar=(260, 1, "wool"), lapelLeft=(160, 1, "wool"), lapelRight=(160, 1, "wool"), cap=(420, 1, "wool"), peak=(110, 1, "wool"), hair=(3400, .8, "hair"),
             buttons=(300, .7, "leather"), pocketL=(160, 1, "wool"), pocketR=(160, 1, "wool"), LeftTop=(150, 1, "rubber"), RightTop=(150, 1, "rubber"), LeftShaft=(420, 1, "rubber"), RightShaft=(420, 1, "rubber"), rope=(1400, .7, "linen"), gaffpole=(110, .8, "wood"), gaffhook=(300, .8, "iron"), shells=(2300, .7, "shell"))
OWN = {"enemy_tidebound_dockhand": dict(coat=(3000, 1, "oilskin"), cap=(520, 1, "oilskin"), hair=(700, .6, "hair"), LeftBoot=(420, 1, "rubber"), RightBoot=(420, 1, "rubber"), pshirt=(200, .7, "knit"), ptrousers=(700, .8, "wool"))}
SHARE.update(OWN.get(ID, {})); FIXED = {str(b) for b in D["fixed"]} if "fixed" in D else set(); bone = lambda b: b + "_fixed" if b in FIXED else b  # no animation finds these
SHARE.update(skirt=(1500, 1, "wool"), belt=(300, .7, "leather"), buckle=(60, .6, "iron"), keys=(420, .6, "iron"), brooch=(60, .6, "iron"), hat=(1300, 1, "wool"), ribbon=(300, .6, "linen"), stockings=(300, .5, "wool"), apron=(700, 1, "linen"), aband=(420, .8, "linen"), shawl=(1500, 1, "knit"), scarf=(700, 1.1, "linen"), knot=(200, .9, "linen"))
if "shawl" in D["names"]: SHARE.update(coat=(4200, 1, "wool"))
SHARE.update(mask=(900, 1.3, "leather"), stitches=(180, .8, "linen"), stole=(320, 1, "linen"), bib=(260, 1, "rubber"), tag=(16, 1, "linen"), gun_R=(700, .8, "iron"), drum_R=(220, .8, "iron"), wood_R=(160, .8, "wood"), haft_R=(48, .7, "wood"), haft_L=(48, .7, "wood"), blade_R=(90, .8, "iron"), blade_L=(90, .8, "iron"))
if ID == "enemy_grey_husk": SHARE.update(pshirt=(1500, 1, "linen"), coat=(1300, 1, "linen"), ptrousers=(1500, 1, "linen"))
if ID == "enemy_congregation_gunman": SHARE.update(coat=(3000, 1, "oilskin"), mask=(2600, 1.3, "leather"))
if "bib" in D["names"] and "vbuttons" in D["names"]: SHARE.update(bib=(700, 1, "linen"), collar=(900, 1, "wool"))
if ID == "enemy_hearer": SHARE.update(coat=(3600, 1, "linen"))
if ID == "enemy_gill_gutter": SHARE.update(apron=(600, 1, "rubber"), coat=(1700, 1, "linen"))
SHARE.update(crape=(120, 1, "linen"), beard=(2600, 1.1, "hair"), cork=(2000, .9, "wood"), lid=(420, .9, "wood"), anchorchain=(1900, .7, "iron"), anchor=(700, .8, "iron"), helmet=(2200, 1.1, "iron"), glass=(240, 1.2, "eye"), corselet=(900, 1, "iron"), hose=(620, .8, "rubber"), lead=(260, .7, "iron"), LeftSole2=(60, .6, "iron"), RightSole2=(60, .6, "iron"))
if "captain" in ID: SHARE.update(coat=(8200, 1, "oilskin"))
if "diver" in ID: SHARE.update(coat=(3600, 1, "linen"), ptrousers=(1500, 1, "linen"))
if "bishop" in ID: SHARE.update(maw=(200, 2.2, "eye"), roots=(9000, .8, "leather"), tendrilIndex=(1500, 1, "eye"), tendrilMiddle=(1500, 1, "eye"), tendrilRing=(1500, 1, "eye"), tendrilLittle=(1500, 1, "eye"), coat=(8000, 1, "linen"), chasuble=(5000, 1.1, "wool"), pillar=(1300, 1.2, "linen"), amice=(500, 1, "linen"), mitre=(1700, 1.1, "wool"), candles=(2400, .9, "skin"), armchain=(2200, .7, "iron"), chain_L=(1000, .7, "iron"), censer_L=(1500, 1, "iron"), pole_R=(420, .8, "wood"), blade_R=(1200, .8, "iron"), cord_R=(900, .7, "linen"), body=(9000, 1.3, "skin"))
if "orchard" in ID: SHARE.update(pshirt=(2400, 1, "linen"), ptrousers=(2600, 1, "linen"), apron=(700, 1.1, "linen"), bib=(360, 1, "linen"), aband=(300, .9, "linen"), rolls=(420, 1, "linen"), buttons=(110, .8, "iron"), hat=(2200, 1.3, "eye"), wristband=(420, 1, "linen"), apples=(2600, 1, "eye"), branches=(8000 if ID.endswith("p2") else 1500, .9, "wood"), roots=(7000, .8, "wood"), pole_R=(300, .8, "wood"), blade_R=(620, .8, "iron"), bucket_L=(700, 1, "wood"), hoops_L=(700, .8, "iron"), water_L=(760, 1, "eye"), body=(5200, 1.4, "skin"))
if "spitter" in ID: SHARE.update(coat=(5200, 1, "wool"), sac=(1700, 1.5, "eye"))
if "scarecrow" in ID: SHARE.update(sack=(1500, 1.4, "linen"), cord=(420, .8, "linen"), crop=(9999, .5, "eye"), post=(620, .9, "wood"), lash=(420, .7, "linen"), coat=(4600, 1, "wool"), blade_R=(260, .9, "iron"), haft_R=(120, .7, "wood"))
SHARE.update(orphrey=(500, 1, "linen"), book_L=(60, 1, "leather"), pages_L=(28, 1, "linen"), flower=(180, .8, "linen"), chain=(260, .6, "iron"), lantern_L=(1100, .9, "iron"), flame_L=(160, .8, "linen"), lantern=(1100, .9, "iron"))
if "usher" in ID: SHARE.update(mask=(500, 1.3, "skin"), coat=(3000, 1, "linen"))
if "deacon" in ID: SHARE.update(coat=(3200, 1, "linen"))
SHARE.update(braids=(900, .8, "hair"), ribbonL=(40, .5, "linen"), ribbonR=(40, .5, "linen"), strap=(240, .7, "leather"), satchel=(420, .9, "leather"), satchelstraps=(60, .6, "leather"), tie=(120, .8, "linen"), moustache=(420, .8, "hair"), wisps=(1300, .8, "hair"))
if ID in ("gunfighter", "zealot"): SHARE.update(body=(6500, 1.7, "skin"), pshirt=(900, 1, "linen"), waistcoat=(2200, 1, "wool"), vbuttons=(160, .7, "iron"), lace=(120, .8, "linen"), rounds=(540, .8, "iron"), collar=(1100, 1, "wool"), hatband=(120, .8, "linen"), hat=(1500, 1.1, "wool"), hair=(2600, .9, "hair"), coat=(9000, 1, "wool"), ptrousers=(2600, 1, "wool"), lapelLeft=(300, 1, "wool"), lapelRight=(300, 1, "wool"), LeftBoot=(800, 1, "leather"), RightBoot=(800, 1, "leather"), wrapLeft=(1500, 1.2, "linen"), wrapRight=(1500, 1.2, "linen"), handLeft=(700, 1.2, "linen"), handRight=(700, 1.2, "linen"), lacehem=(700, 1, "linen"), fistchain=(2600, .8, "iron"))
if ID in ("npc_silas_penhallow", "npc_ozias_pell"): SHARE.update(pshirt=(1900, 1, "linen"), coat=(1500, 1, "wool"))
if ID == "npc_winifred_oakes": SHARE.update(coat=(3000, 1, "knit"))
if ID.startswith("npc_") and {"skirt", "apron", "belt", "brooch", "braids", "scarf"} & set(map(str, D["names"])) or "nell" in ID: SHARE.update(hair=(1500 if "scarf" in D["names"] else 7000, 1.2, "hair"), wisps=(700, .7, "hair"), bun=(260, .8, "hair"))
if ID == "npc_hollis_marsh": SHARE.update(pshirt=(1900, 1, "linen"), coat=(1500, 1, "wool"), badge=(90, .8, "iron"))
if ID == "npc_tom_greeley": SHARE.update(pshirt=(2600, 1, "knit"), ptrousers=(2400, 1, "oilskin"), apron=(500, 1, "oilskin"), bib=(300, 1, "oilskin"), aband=(240, .8, "oilskin"), strap=(200, .8, "oilskin"), buttons=(110, .8, "iron"))
if ID == "npc_abijah_lowe": SHARE.update(coat=(3600, 1, "wool"), beard=(2600, 1.1, "hair"))
if ID in ("npc_tom_greeley", "npc_abijah_lowe", "npc_eben_coffin", "npc_silas_penhallow", "enemy_hearer", "enemy_gill_gutter"): SHARE.update(hair=(6500, 1.2, "hair"))  # bareheaded with short hair: with fewer triangles the locks break into strips
OTHER = (400, 1, "wool")


def nodes(m): t = m.node_tree; return t, t.nodes, t.nodes["Principled BSDF"]


DRAPED = ("coat", "waistcoat", "pshirt", "skirt")  # simulated cloth: its triangles are large, so in a fold whole triangles counted as crease and came out as jagged dark marks; it is baked from a finer, rounded surface


def surface(name, kind):
    """Colour of the part times what years have done to it: lighter on worn folds, darker in the creases, dirt from below, a grain of its own."""
    has = lambda q: name + "|" + q in D; m = hl.principled("H_" + name, hl.srgb(str(D[name + "|C"])), float(D[name + "|P"][2]), float(D[name + "|P"][3])); t, N, b = nodes(m); L = t.links.new
    def new(k, **kw):
        q = N.new(k)
        for a, v in kw.items(): setattr(q, a, v)
        return q
    def math(op, a, c): q = new("ShaderNodeMath", operation=op, use_clamp=True); [L(v, q.inputs[i]) if not isinstance(v, (int, float)) else setattr(q.inputs[i], "default_value", v) for i, v in enumerate((a, c))]; return q.outputs[0]
    def noise(scale, detail=4, rough=.6, stretch=None):
        q = new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = scale; q.inputs["Detail"].default_value = detail; q.inputs["Roughness"].default_value = rough; v = geo.outputs["Position"]
        if stretch: mp = new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L(v, mp.inputs[0]); v = mp.outputs[0]
        L(v, q.inputs["Vector"]); return q.outputs[0]
    def mix(f, a, c, blend="MIX"):
        q = new("ShaderNodeMix", data_type="RGBA", blend_type=blend); (L(f, q.inputs[0]) if not isinstance(f, float) else setattr(q.inputs[0], "default_value", f))
        for i, v in ((6, a), (7, c)): L(v, q.inputs[i]) if not isinstance(v, tuple) else setattr(q.inputs[i], "default_value", v)
        return q.outputs[2]
    def ramp(v, *stops):
        q = new("ShaderNodeValToRGB"); e = q.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (p, g) in enumerate(stops): e[i].position = p; e[i].color = (g, g, g, 1)
        L(v, q.inputs[0]); return q.outputs[0]
    def glow():
        """The Hue: green running into violet, only where the high model has it."""
        if not has("VE"): b.inputs["Emission Strength"].default_value = 0; return
        at = new("ShaderNodeAttribute", attribute_name="VE"); q = ramp(noise(16, 2), (.44, 0), (.58, 1)); c = mix(q, *(tuple(hl.srgb(h)) + (1,) for h in (("#8fd0c4", "#6fb0b8") if "spitter" in ID else ("#b8ff2e", "#e040ff")))); L(c, b.inputs["Emission Color"]); L(math("MULTIPLY", at.outputs["Fac"], .30), b.inputs["Emission Strength"])
    geo = new("ShaderNodeNewGeometry"); base = tuple(hl.srgb(str(D[name + "|C"]))) + (1,)
    if has("VC"): at = new("ShaderNodeAttribute", attribute_name="VC"); col = at.outputs["Color"]
    else: col = mix(1.0, base, (1, 1, 1, 1), "MULTIPLY")
    if kind == "eye":
        if has("VR"): at = new("ShaderNodeAttribute", attribute_name="VR"); L(at.outputs["Fac"], b.inputs["Roughness"])
        L(col, b.inputs["Base Color"]); glow(); return m
    fine = {"wool": 420, "knit": 300, "linen": 500, "leather": 260, "skin": 380, "hair": 300, "oilskin": 150, "rubber": 200, "wood": 220, "iron": 90, "shell": 330}[kind]; amt = {"wool": .30, "knit": .26, "linen": .14, "leather": .22, "skin": .10, "hair": .24, "oilskin": .14, "rubber": .16, "wood": .40, "iron": .45, "shell": .24}[kind]
    grain = ramp(noise(fine, 2, .7, (1, 1, .12) if kind == "hair" else None), (.30, 1 - amt), (.70, 1 + amt * .8)); col = mix(1.0, col, grain, "MULTIPLY")
    blot = ramp(noise(9, 5, .62), (.32, .975 if kind in ("wool", "knit") else .96), (.68, 1.02)); col = mix(1.0, col, blot, "MULTIPLY")
    if kind in ("wool", "knit"):  # twill: fine slanting ribs, uneven as woven by hand
        def rib(scale, sx):
            q = new("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL"); mp = new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (sx, sx, 1); L(geo.outputs["Position"], mp.inputs[0]); L(mp.outputs[0], q.inputs["Vector"]); q.inputs["Scale"].default_value = scale; q.inputs["Distortion"].default_value = .9; q.inputs["Detail"].default_value = 2; q.inputs["Detail Scale"].default_value = .4; return q.outputs[0]
        col = mix(1.0, col, ramp(rib(88, .8) if kind == "wool" else rib(60, .05), (.15, .84), (.75, 1.06)), "MULTIPLY")
    ao = new("ShaderNodeAmbientOcclusion", samples=12); ao.inputs["Distance"].default_value = .035; crease = ramp(ao.outputs["AO"], (.25, .88 if name in DRAPED else .52), (.92, 1.0)); col = mix(1.0, col, crease, "MULTIPLY")
    rough = float(D[name + "|P"][2]) if kind != "hair" else max(float(D[name + "|P"][2]), .82)  # thin locks with a gloss glitter like wire from afar
    if kind in ("wool", "leather", "linen", "knit", "oilskin", "rubber", "wood", "iron"):
        z = new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], z.inputs[0]); worn = ramp(geo.outputs["Pointiness"], (.505, 0), (.545, 1)); patch = ramp(noise(22, 4), (.42, 0), (.62, 1)); worn = math("MULTIPLY", worn, patch)
        col = mix(math("MULTIPLY", worn, {"rubber": .10, "wool": .10, "knit": .12, "linen": .16}.get(kind, .42)), col, tuple(np.minimum(np.array(base[:3]) * 2.6 + .02, 1)) + (1,))
        low = math("MULTIPLY", ramp(z.outputs["Z"], (.0, 1), (.42, 0)), ramp(noise(26, 6, .7), (.36, .15), (.66, 1))); col = mix(math("MULTIPLY", low, .75 if kind != "rubber" else .35), col, tuple(hl.srgb("#574b3a")) + (1,))
    L(col, b.inputs["Base Color"]); r = ramp(noise(30, 4), (.3, max(rough - .10, .05)), (.7, min(rough + .08, 1))); L(r, b.inputs["Roughness"]) if not has("VR") else None
    if has("VR"): at = new("ShaderNodeAttribute", attribute_name="VR"); L(at.outputs["Fac"], b.inputs["Roughness"])
    bump = new("ShaderNodeBump"); bump.inputs["Distance"].default_value = {"wool": .0007, "knit": .0012, "linen": .0004, "leather": .0006, "skin": .0006, "hair": .0005, "oilskin": .0006, "rubber": .0004, "wood": .0012, "iron": .0011, "shell": .0008}[kind]; bump.inputs["Strength"].default_value = .8; L(noise(fine, 3, .7, (1, 1, .12) if kind == "hair" else None), bump.inputs["Height"]); L(bump.outputs[0], b.inputs["Normal"])
    return m


WOVEN = {"wool": 1.0, "knit": 1.0, "linen": .6, "oilskin": .8, "leather": .15}  # how much of the fine weave the game lays over a part


def attribute(o, n, q):
    a = D[n + "|" + q]
    if q == "VC": a = np.where(a <= .04045, a / 12.92, ((np.maximum(a, 0) + .055) / 1.055) ** 2.4); at = o.data.attributes.new(q, "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.concatenate([a, np.ones((len(a), 1))], 1).astype(np.float32).ravel())
    else: at = o.data.attributes.new(q, "FLOAT", "POINT"); at.data.foreach_set("value", a.astype(np.float32).ravel())


def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)


def part_legs(o, k, w):
    """Where the thighs touch, the baking rays would start inside the other leg. The legs are moved apart by up to three centimetres for the bake."""
    if k not in ("ptrousers", "body") or "crotch" not in D: return
    X = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); g = np.sign(w); t = np.clip((float(D["crotch"]) - X[:, 2]) / .05, 0, 1); u = g * X[:, 0]
    d = (g * .03 * np.clip(1 - u / .13, 0, 1) * t * t * (3 - 2 * t)).astype(np.float32); X[:, 0] += d; o.data.vertices.foreach_set("co", X.ravel()); o.data.attributes.new("parted", "FLOAT", "POINT").data.foreach_set("value", d); o.data.update()


HANGS = dict(coat=0, skirt=0, pillar=1, chasuble=1, apron=1, aband=1, stole=1, orphrey=1, rope=1, shells=1, roots=0, sac=0)  # part: how many layers lie under it


def fallen(o, k):
    """The shape "Fallen": on a dead body a skirt or an open coat does not stand up like a tent, it sinks onto the legs. Depth is pressed together, some of the width gained goes to the sides."""
    if k not in HANGS or not str(ID).startswith("enemy_"): return
    X = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3); z = X[:, 2]
    if k == "roots":  # the middle line of every root lies down, its thickness stays
        e = np.array([q.vertices[:] for q in o.data.edges]); n = np.maximum(np.bincount(e.ravel(), minlength=len(X)), 1); m = X[:, 1].astype(float)
        for _ in range(60): m = .4 * m + .6 * (np.bincount(e[:, 0], m[e[:, 1]], len(X)) + np.bincount(e[:, 1], m[e[:, 0]], len(X))) / n
        u = (m - .03) / .11; d = np.zeros_like(X); d[:, 1] = .03 + .11 * u / (1 + np.abs(u) ** 3) ** (1 / 3) - m; o.data.attributes.new("fallen", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", d.astype(np.float32).ravel()); return
    t = np.clip((1.16 - z) / .22, 0, 1); t = t * t * (3 - 2 * t); h = np.interp(z, [.1, .5, .95, 1.15], [.070, .095, .135, .160]); c = np.interp(z, [.1, .5, 1.0], [.030, .010, .0]); h = h * (np.interp(z, [.3, .8], [1.25, 1.75]) if "spitter" in str(ID) else 1)
    if k == "sac":  # a skin of water: it runs to the lowest place and lies flat on the chest
        m = X[:, 1].max(); q = (X[:, 1] - m) * .42; a = np.clip((1.40 - z) / .25, 0, 1); d = np.zeros_like(X); d[:, 1] = (m + q - X[:, 1]) * a; d[:, 0] = X[:, 0] * .38 * a; o.data.attributes.new("fallen", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", d.astype(np.float32).ravel()); return
    u = (X[:, 1] - c) / h; y = c + (h + .005 * HANGS[k]) * u / (1 + np.abs(u) ** 3) ** (1 / 3) + .010 * np.sin(X[:, 0] * 31 + z * 9) * np.sign(u) * (k != "roots"); d = np.zeros_like(X)
    e = np.array([q.vertices[:] for q in o.data.edges]); n = np.maximum(np.bincount(e.ravel(), minlength=len(X)), 1); y = X[:, 1] + (y - X[:, 1]) * t; hem = np.clip((.62 - z) / .30, 0, 1); y = c + (y - c) * (1 - (.45 if z.min() < .30 else .0) * hem); side = np.sign(u); w = X[:, 0].astype(float)  # the hem has no body to lie on: it goes down furthest, and its torn ends do not stand up
    for _ in range(60 if "bishop" in str(ID) else 14): y = (1 - .55 * t) * y + .55 * t * (np.bincount(e[:, 0], y[e[:, 1]], len(X)) + np.bincount(e[:, 1], y[e[:, 0]], len(X))) / n
    wide = w.copy()
    if "bishop" in str(ID) and z.min() < .30:  # a pleated robe: pressed flat only in depth, every pleat becomes a sheet of its own; opened sideways too it is one cloth
        for _ in range(60): w = (1 - .55 * t) * w + .55 * t * (np.bincount(e[:, 0], w[e[:, 1]], len(X)) + np.bincount(e[:, 1], w[e[:, 0]], len(X))) / n
        for a_ in np.arange(z.min(), 1.16, .04):  # as wide as before
            q = np.abs(z - a_) < .03
            if q.sum() > 8: w[q & (np.abs(z - a_) <= .02)] *= np.clip(np.percentile(np.abs(wide[q]), 95) / max(np.percentile(np.abs(w[q]), 95), 1e-4), 1, 1.5)
    spit = "spitter" in str(ID) or "nell" in str(ID)
    if spit or "bishop" in str(ID):  # cloth that has gone down lies in folds: both layers rise and sink together, more towards the hem
        a_ = w / np.interp(z, [.1, 1.1], [1.0, .55]); q = 1 - np.abs(np.sin(a_ * 17 + 2.2 * np.sin(z * 5.5) + 1.1 * np.sin(a_ * 6 + 2))); y = y - .030 * t * (q ** 1.7 - .30) * np.interp(z, [.1, .9], [1.0, .35]) * side * np.clip(np.abs(u) * 3, 0, 1)
    slim = np.interp(z, [.1, 1.0], [.30, .0]) if spit else 0.  # her skirt falls to one side and follows the legs
    y = np.where(t > 0, y, X[:, 1]); d[:, 1] = y - X[:, 1]; d[:, 0] = w - wide + wide * (.12 - slim) * t + (.09 * t * np.interp(z, [.1, .9], [1., 0]) if spit else 0)
    o.data.attributes.new("fallen", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", d.astype(np.float32).ravel())


def fallen_key(o):
    if "fallen" not in o.data.attributes: return
    n = len(o.data.vertices); d = np.empty(n * 3, np.float32); o.data.attributes["fallen"].data.foreach_get("vector", d); X = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", X); o.data.attributes.remove(o.data.attributes["fallen"])
    o.shape_key_add(name="Basis", from_mix=False); q = o.shape_key_add(name="Fallen", from_mix=False); q.data.foreach_set("co", X + d); q.value = 0


def leg_side(W): return sum(W[:, bones.index("Left" + q)] - W[:, bones.index("Right" + q)] for q in ("UpperLeg", "LowerLeg"))


def only(*os_):
    bpy.ops.object.select_all(action="DESELECT")
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active = os_[0]


def unfold(o, k, least=.45, turns=60):
    """Thinning the mesh turns small faces of draped cloth over, mostly at the elbow. The bake looks the wrong way there and paints a jagged dark mark. Such faces are smoothed until they look the way their surroundings look."""
    n = len(o.data.vertices); X = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", X); X = X.reshape(-1, 3).astype(float); o.data.calc_loop_triangles(); Q = np.array([t.vertices[:] for t in o.data.loop_triangles]); e = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 0]]]), 1); e, c = np.unique(e, axis=0, return_counts=True); deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]; free = np.ones(n, bool); free[np.unique(e[c == 1])] = False; first = None
    def mean(A): r = np.zeros_like(A); [np.add.at(r, e[:, x], A[e[:, 1 - x]]) for x in (0, 1)]; return r / deg
    for _ in range(turns):
        fn = np.cross(X[Q[:, 1]] - X[Q[:, 0]], X[Q[:, 2]] - X[Q[:, 0]]); N = np.zeros_like(X); [np.add.at(N, Q[:, x], fn) for x in range(3)]
        for _i in range(3): N = .4 * N + .6 * mean(N)
        g = N[Q].sum(1); bad = (fn * g).sum(1) < least * np.linalg.norm(fn, axis=1) * np.linalg.norm(g, axis=1); first = int(bad.sum()) if first is None else first
        if not bad.any(): break
        m = np.zeros(n); m[np.unique(Q[bad])] = 1; m = np.maximum(m, .6 * (mean(m[:, None])[:, 0] > 0)) * free; X += (mean(X) - X) * (.7 * m)[:, None]
    o.data.vertices.foreach_set("co", X.astype(np.float32).ravel()); o.data.update(); print("UNFOLDED", k, first, "->", int(bad.sum()), flush=True)


def rim_of(o):
    """A search tree over points along the open edges of a piece."""
    from mathutils.kdtree import KDTree
    c = {}
    for f_ in o.data.polygons:
        for e in f_.edge_keys: c[e] = c.get(e, 0) + 1
    L_ = [o.data.vertices[a].co.lerp(o.data.vertices[b].co, u) for (a, b), n_ in c.items() if n_ == 1 for u in (0, .25, .5, .75)]; t_ = KDTree(len(L_)); [t_.insert(q, k_) for k_, q in enumerate(L_)]; t_.balance(); return t_


def tree_of(o):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [f_.vertices[:] for f_ in o.data.polygons])


def behind(low_, over, gap, reach, ramp=.012):
    """A lower layer keeps its distance where another one covers it. Nothing is cut away, so no hole can open; at the edge of the cover it stays where it is."""
    import numpy as np_
    t_, rim = tree_of(over), rim_of(over); me = low_.data; axis = sum((v.co for v in over.data.vertices), over.data.vertices[0].co * 0) / len(over.data.vertices); n_ = 0; move = {}
    for v in me.vertices:
        p, nr, _i, d = t_.find_nearest(v.co, reach)
        if p is None: continue
        far_ = rim.find(p)[2]
        if far_ < 1e-4: continue
        out = nr.copy(); r_ = p - axis; r_.z = 0; out = out if out.dot(r_) > 0 else -out; deep = (p - v.co).dot(out); w = min(far_ / ramp, 1.0)
        if deep < gap * w: move[v.index] = out * -(gap * w - deep); n_ += 1
    keys = me.shape_keys.key_blocks if me.shape_keys else []
    for i_, m_ in move.items():
        me.vertices[i_].co += m_
        for b_ in keys: b_.data[i_].co += m_
    me.update(); print("BEHIND", low_.name, over.name, n_, "of", len(me.vertices), flush=True)


def above(over, low_, inner, outer, reach):
    """The upper layer is lifted off the lower one where they lie together: its inner side by one gap, its outer side by a larger one."""
    t_ = tree_of(low_); me = over.data; axis = sum((v.co for v in me.vertices), me.vertices[0].co * 0) / len(me.vertices); move = {}
    for v in me.vertices:
        p, nr, _i, d = t_.find_nearest(v.co, reach)
        if p is None: continue
        r_ = p - axis; r_.z = 0; out = nr if nr.dot(r_) > 0 else -nr; gap = outer if v.normal.dot(out) > 0 else inner; high = (v.co - p).dot(out)
        if high < gap: move[v.index] = out * (gap - high)
    for i_, m_ in move.items():
        for b_ in (me.shape_keys.key_blocks if me.shape_keys else []): b_.data[i_].co += m_
        me.vertices[i_].co += m_
    me.update(); print("ABOVE", over.name, low_.name, len(move), "of", len(me.vertices), flush=True)


def bare(low_, over, reach=.018, edge=.010):
    """Skin that lies wholly under another piece is never seen; thinned out it would only come through. It goes, but for a margin along the edges and holes."""
    import bmesh
    t_, rim = tree_of(over), rim_of(over); under = [t_.find_nearest(v.co, reach)[0] is not None and rim.find(v.co)[2] > edge for v in low_.data.vertices]
    bm = bmesh.new(); bm.from_mesh(low_.data); bm.verts.ensure_lookup_table(); g = [f_ for f_ in bm.faces if all(under[v.index] for v in f_.verts)]; n_ = len(g); bmesh.ops.delete(bm, geom=g, context="FACES"); bm.to_mesh(low_.data); bm.free(); low_.data.update(); print("BARE", low_.name, "under", over.name, n_, flush=True)


def apply(o, m): only(o); bpy.ops.object.modifier_apply(modifier=m.name)


hl.reset(); names = [str(k) for k in D["names"]]; bones = [str(b) for b in D["bones"]]; HIGH, LOW = [], []
for k in names:
    V, F, S, P = D[k + "|V"], D[k + "|F"], D[k + "|S"], D[k + "|P"]; n, share, kind = SHARE.get(k, OTHER); fc = np.split(F, np.cumsum(S)[:-1]); W = D[k + "|W"]
    if k in ("ccollar", "scollar"): fc = [t[::-1] for t in fc]  # their outer side is the back of the draft
    h = hl.mesh("H_" + k, V, fc, None, True, surface(k, kind)); [attribute(h, k, q) for q in ("VC", "VR", "VE") if k + "|" + q in D]; [HIGH.append(h)]
    if k in DRAPED:
        only(h); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.object.mode_set(mode="OBJECT"); ss = h.modifiers.new("s", "SUBSURF"); ss.levels = ss.render_levels = 2; ss.boundary_smooth = "PRESERVE_CORNERS"
    if k + "|LV" in D: V, fc, W = D[k + "|LV"], np.split(D[k + "|LF"], np.cumsum(D[k + "|LS"])[:-1]), D[k + "|L|W"]
    l = hl.mesh("L_" + k, V, fc, None, True)
    for j, b in enumerate(bones):
        i = np.nonzero(W[:, j] > .01)[0]
        if len(i):
            g = l.vertex_groups.new(name=bone(b))
            for v in np.unique(np.round(W[i, j], 2)): g.add(i[np.round(W[i, j], 2) == v].tolist(), float(v), "REPLACE")
    only(l); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.mesh.delete_loose(); bpy.ops.object.mode_set(mode="OBJECT"); c = tris(l)
    if c > n: m = l.modifiers.new("d", "DECIMATE"); m.ratio = n / c; m.use_collapse_triangulate = True; apply(l, m)
    if k in ("coat", "waistcoat", "pshirt"): unfold(l, k)
    part_legs(h, k, leg_side(D[k + "|W"]))
    sg = {l.vertex_groups[b_].index: g_ for b_, g_ in ((bone(a_ + q), g_) for a_, g_ in (("Left", 1), ("Right", -1)) for q in ("UpperLeg", "LowerLeg")) if b_ in l.vertex_groups}; part_legs(l, k, np.array([sum(sg.get(q.group, 0) * q.weight for q in v.groups) for v in l.data.vertices]))
    fallen(l, k); l["share"] = share; LOW.append(l); print("PART", k, c, "->", tris(l), "%.1f s" % (time.time() - T0), flush=True)

by_ = {l.name[2:]: l for l in LOW}
if "gunman" in str(ID): bare(by_["body"], by_["mask"])
if "tide_bishop" in str(ID): behind(by_["coat"], by_["chasuble"], .030, .070)  # the alb swings with the knees and would come through the front
if "gunfighter" in str(ID): behind(by_["pshirt"], by_["coat"], .010, .040, .004)
if "bib" in by_ and "collar" in by_: above(by_["collar"], by_["bib"], .004, .009, .020)

# one sheet
for l in LOW:
    only(l); l.data.uv_layers.new(name="UVMap"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=np.radians(72), island_margin=.0, area_weight=.3, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    P = np.array([[*l.data.vertices[i].co] for i in range(len(l.data.vertices))]); U = np.empty(len(l.data.loops) * 2, np.float32); l.data.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2); l.data.calc_loop_triangles(); T = np.array([t.loops[:] for t in l.data.loop_triangles]); vi = np.array([q.vertex_index for q in l.data.loops]); X = P[vi[T]]; a3 = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1).sum(); u = U[T]; e, g = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; a2 = np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]).sum(); U *= np.sqrt(a3 / a2) * l["share"]; l.data.uv_layers[0].data.foreach_set("uv", U.ravel())
for i_, l in enumerate(LOW): at_ = l.data.attributes.new("part", "INT", "FACE"); at_.data.foreach_set("value", np.full(len(l.data.polygons), i_, np.int32))
PARTS = [l.name[2:] for l in LOW]; only(*LOW); bpy.ops.object.join(); low = bpy.context.view_layer.objects.active; low.name = ID + "_LOD0"; low.data.name = low.name
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="ADD", margin=3 / SIZE, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT"); print("SHEET %.1f s" % (time.time() - T0), tris(low), "triangles", flush=True)

# bake
s = hl.gpu(32, (64, 64), False); s.cycles.bake_type = "NORMAL"; bk = s.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = .012; bk.max_ray_distance = .030; bk.margin = 8
m = hl.principled("M_" + ID); low.data.materials.clear(); low.data.materials.append(m); t, N, b = nodes(m); im = N.new("ShaderNodeTexImage"); N.active = im
def image(n, data): i = bpy.data.images.new(n, SIZE, SIZE, alpha=True, float_buffer=False); i.generated_color = (0, 0, 0, 0); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; im.image = i; return i
def grab(i): a = np.empty(SIZE * SIZE * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(SIZE, SIZE, 4)
def store(i, n): i.filepath_raw = os.path.join(OUT, "T_%s_%s.png" % (ID, n)); i.file_format = "PNG"; i.save()
ONE = {}
for i_, k in enumerate(PARTS):  # each piece by itself: beside another one it would take that one's colour, or none
    import bmesh
    o_ = low.copy(); o_.data = low.data.copy(); hl.link(o_); bm = bmesh.new(); bm.from_mesh(o_.data); la = bm.faces.layers.int["part"]; bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if f_[la] != i_], context="FACES"); bm.to_mesh(o_.data); bm.free(); o_.hide_render = True; ONE[k] = o_
def apart(ty, **kw):
    bk.margin = 0; first = True; low.hide_render = True  # the light models would darken the creases of the high one: only the one being baked may be there, and that one Blender leaves out
    for h in HIGH:
        k = h.name[2:]
        if k not in ONE or not len(ONE[k].data.polygons): continue
        ONE[k].hide_render = False; only(ONE[k], h); bpy.ops.object.bake(type=ty, use_clear=first, **kw); first = False; ONE[k].hide_render = True
    bk.margin = 8; low.hide_render = False
def spread(i, turns=24):
    """Fills what no ray has reached, and the seams, from the nearest points that have a colour."""
    a = grab(i); have = a[..., 3] > .5
    for _ in range(turns):
        c, n_ = np.zeros_like(a[..., :3]), np.zeros(have.shape, np.float32)
        for ax, d_ in ((0, 1), (0, -1), (1, 1), (1, -1)): q = np.roll(have, d_, ax); c += np.roll(a[..., :3], d_, ax) * q[..., None]; n_ += q
        new_ = ~have & (n_ > 0); a[new_, :3] = c[new_] / n_[new_][:, None]; have |= new_
    a[..., 3] = 1; i.pixels.foreach_set(a.astype(np.float32).ravel()); i.update()
R = {}
for n, ty, data in (("Normal", "NORMAL", True), ("BaseColor", "DIFFUSE", False), ("rough", "ROUGHNESS", True), ("ao", "AO", True), *((("Emissive", "EMIT", False),) if any(k + "|VE" in D for k in names) else ())):
    R[n] = image(n, data); kw = dict(pass_filter={"COLOR"}) if ty == "DIFFUSE" else {}; s.cycles.samples = 32 if ty != "AO" else 96
    if ty == "AO": only(low, *HIGH); bpy.ops.object.bake(type=ty, **kw)
    else: apart(ty, **kw); spread(R[n])
    print("BAKED", n, "%.1f s" % (time.time() - T0), flush=True)
hl_ = R["weave"] = image("weave", True)
for h in HIGH:  # which parts are cloth
    t2, N2, b2 = nodes(h.data.materials[0]); L2 = t2.links; [L2.remove(q) for n_ in ("Emission Color", "Emission Strength") for q in list(b2.inputs[n_].links)]; w_ = WOVEN.get(SHARE.get(h.name[2:], OTHER)[2], 0.0); b2.inputs["Emission Color"].default_value = (w_, w_, w_, 1); b2.inputs["Emission Strength"].default_value = 1
s.cycles.samples = 8; apart("EMIT"); spread(R["weave"])
for o_ in ONE.values(): bpy.data.objects.remove(o_)
only(low, *HIGH); low.data.attributes.remove(low.data.attributes["part"])
if "parted" in low.data.attributes:  # the legs back to where they belong
    X = np.empty(len(low.data.vertices) * 3, np.float32); low.data.vertices.foreach_get("co", X); d = np.empty(len(low.data.vertices), np.float32); low.data.attributes["parted"].data.foreach_get("value", d); X[0::3] -= d; low.data.vertices.foreach_set("co", X); low.data.attributes.remove(low.data.attributes["parted"]); low.data.update()
low.data.calc_loop_triangles(); T3 = [t_ for t_ in low.data.loop_triangles]; U3 = low.data.uv_layers[0].data; q_ = [(t_.area, abs((U3[t_.loops[1]].uv - U3[t_.loops[0]].uv).cross(U3[t_.loops[2]].uv - U3[t_.loops[0]].uv)) / 2, SHARE and 1) for t_ in T3]; r_ = np.array([(b_ / a_) ** .5 for a_, b_, _ in q_ if a_ > 1e-6]); open(os.path.join(OUT, ID + "_uv.txt"), "w").write("%.4f" % float(np.median(r_))); print("UV PER METRE %.3f" % np.median(r_), flush=True)
store(R["Normal"], "Normal"); store(R["BaseColor"], "BaseColor"); "Emissive" in R and store(R["Emissive"], "Emissive"); r, a = grab(R["rough"]), grab(R["ao"]); k = np.ones_like(r); k[..., 0] = 0; k[..., 2] = grab(R["weave"])[..., 0]; k[..., 1] = np.where(k[..., 2] > .3, .55 + .45 * a[..., 0], .28 + .72 * a[..., 0]); k[..., 3] = np.where(k[..., 2] > .9, np.minimum(1 - r[..., 0], .22), 1 - r[..., 0])  # wool is matt, wet or not
mk = bpy.data.images.new("mask", SIZE, SIZE, alpha=True); mk.colorspace_settings.name = "Non-Color"; mk.alpha_mode = "CHANNEL_PACKED"; mk.pixels.foreach_set(k.astype(np.float32).ravel()); store(mk, "MaskMap")

# bones, lighter version, file
for h in HIGH: bpy.data.objects.remove(h)
J = {b: Vector(map(float, p)) for b, p in zip(bones, D["J"])}; TT = {str(b): Vector(map(float, p)) for b, p in zip(D["Tn"], D["T"])}; import rig
ar = bpy.data.armatures.new("Armature"); ao = hl.link(bpy.data.objects.new("Armature", ar)); only(ao); bpy.ops.object.mode_set(mode="EDIT"); Fr = rig.frames({q: np.array(v) for q, v in J.items()}, {q: np.array(v) for q, v in TT.items()})
for q in rig.BONES: e = ar.edit_bones.new(bone(q)); e.head = J[q]; e.tail = J[rig.MAIN[q]] if q in rig.MAIN else TT[q]; e.align_roll(Vector(Fr[q][:, 2])); e.parent = ar.edit_bones[bone(rig.PARENT[q])] if rig.PARENT[q] else None
bpy.ops.object.mode_set(mode="OBJECT"); l1 = low.copy(); l1.data = low.data.copy(); l1.name = l1.data.name = ID + "_LOD1"; hl.link(l1); md = l1.modifiers.new("d", "DECIMATE"); md.ratio = .5; apply(l1, md); fallen_key(low); fallen_key(l1)
for o in (low, l1):
    only(o); bpy.ops.object.vertex_group_limit_total(limit=4); bpy.ops.object.vertex_group_normalize_all(lock_active=False); o.parent = ao; o.modifiers.new("Armature", "ARMATURE").object = ao
z = max(v.co.z for v in low.data.vertices); k = float(D["height"]) / z; ao.scale = (k, k, k); only(ao, low, l1); bpy.context.view_layer.objects.active = ao; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(hl.WORK, "people", ID + ".blend"), compress=True); import hem; hem.add(D, low, l1, ao, k, OUT, ID); only(ao, low, l1)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, ID + ".fbx"), use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, use_tspace=False, mesh_smooth_type="FACE", axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL", use_armature_deform_only=False)
print("GAME", ID, "LOD0", tris(low), "LOD1", tris(l1), "scale %.3f" % k, "%.1f s" % (time.time() - T0), flush=True)
