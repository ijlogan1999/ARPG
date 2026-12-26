"""CC0 scans from Poly Haven as the surfaces of the game, under the names the materials already use.

python scans.py fetch            the maps into hero/work/surf/src/<scan>/ (1k is enough: the camera is 22 m away)
python scans.py write [id ...]   T_<id>_BaseColor / _Normal / _MaskMap (and _Height of the cobbles) into Assets/Art/Textures/Environment

The colour of each scan is moved to a mean from ART_BIBLE's palette; its own stains and differences stay. textures.py still makes what is not listed here.
"""
import io, json, os, sys, urllib.request
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(REPO, "hero", "work", "surf", "src"); OUT = os.path.join(REPO, "Assets", "Art", "Textures", "Environment")
# id: (scan, mean colour, share of the scan's own colour that stays 0..1, contrast, roughness factor)
SET = {
    "cobble_wet": ("cobblestone_floor_07", "#4A4F52", .45, 1.10, .85),
    "flagstone": ("precast_stone_paving", "#57565A", .30, .95, .90),
    "stone_granite": ("stone_brick_wall_001", "#62625F", .35, 1.0, 1.0),
    "brick_red": ("brick_wall_02", "#6E4B3F", .60, 1.0, 1.0),
    "clapboard_weathered": ("weathered_plank_siding", "#7C766A", .45, 1.10, 1.0),
    "clapboard_painted_green": ("green_rough_planks", "#4C5A50", .55, 1.0, 1.0),
    "plaster_stained": ("worn_plaster_wall", "#8F8875", .60, 1.0, 1.0),
    "iron_rusted": ("rusty_metal_04", "#54382C", .60, 1.0, 1.0),
    "iron_painted_black": ("rusty_metal_sheet", "#2A2B2C", .15, .7, .9),
    "wood_floor": ("old_wood_floor", "#5E4A39", .45, 1.10, .95),
    "wood_dock_wet": ("dark_wooden_planks", "#544A3E", .45, 1.10, .85),
    "rock_wet": ("seaside_rock", "#4B4E50", .35, 1.05, .80),
    "grass_grey": ("withered_grass", "#6B6956", .45, 1.05, 1.0),
    "gravel_ballast": ("gravel_stones", "#4C4944", .30, .90, 1.0),
    "mud": ("muddy_tracks", "#4A3E33", .45, 1.05, .85),
    "sand_wet": ("damp_beach_sand", "#6E6655", .50, 1.05, .85),
    "roof_shingle": ("roof_slates_02", "#4C4B49", .35, 1.05, 1.0),
    "bark": ("bark_brown_02", "#4A433B", .35, 1.10, 1.0),
    "stone_worn": ("rock_face_03", "#6E6E69", .12, 1.0, 1.0),
    "hay": ("thatch_roof_angled", "#8A7A58", .10, 1.25, 1.0),
    "wood_dark": ("wood_cabinet_worn_long", "#3A2C20", .30, .90, 1.0),
    "trim_paint": ("wood_peeling_paint_weathered", "#98938A", .12, .50, 1.0),
    "copper_verdigris": ("rusty_metal_sheet", "#567A6C", .25, 1.6, 1.0),
    "brass_tarnished": ("rusty_metal_sheet", "#7E6638", .12, 1.3, .75),
    "mahogany": ("european_walnut_veneer_04", "#5A2E1E", .10, 2.6, .65),
    "mahogany_rotten": ("wood_cabinet_worn_long", "#3A2E26", .15, 1.1, 1.1),
    "net": ("withered_grass", "#3B4230", .20, 1.1, .75),
    "museum_parquet": ("herringbone_parquet", "#7A5638", .60, 1.10, 1.0),
    "museum_marble": ("marble_tiles", "#A39C8D", .50, .9, 1.0),
}
DULL = {"museum_parquet": .55}  # share of the shine that stays: years of shoes
INVERT = ("trim_paint",)  # the scan is dark paint on pale wood; here the paint is pale
METAL = {"brass_tarnished": 1., "copper_verdigris": 0., "mahogany": 0.}  # what the scan says about metal does not fit the new use
RUINED = ("museum_parquet", "museum_marble")  # the ruined version keeps the damage painted by textures.py
MAPS = ("Diffuse", "nor_gl", "arm", "Displacement")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=60).read()


def fetch():
    for scan in sorted({s[0] for s in SET.values()}):
        d = os.path.join(SRC, scan); os.makedirs(d, exist_ok=True)
        if all(os.path.exists(os.path.join(d, m + ".png")) for m in MAPS): continue
        f = json.loads(get("https://api.polyhaven.com/files/" + scan))
        for m in MAPS:
            e = f[m]["1k"]; e = e.get("png") or e["jpg"]
            Image.open(io.BytesIO(get(e["url"]))).save(os.path.join(d, m + ".png"))
        print(scan, flush=True)


def load(p, mode="RGB"):
    im = Image.open(p)
    a = np.asarray(im, float) / (65535. if im.mode.startswith("I") else 255.) if im.mode.startswith("I") else np.asarray(im.convert(mode), float) / 255
    if a.shape[0] != 1024: a = np.asarray(Image.fromarray((a * 255).round().astype(np.uint8)).resize((1024, 1024), 1), float) / 255
    return a


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)
hexc = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
LUM = np.array([.2126, .7152, .0722])


def save(name, a): Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(os.path.join(OUT, name), optimize=True)


def write(ids):
    for i in ids:
        scan, mean, own, con, rough = SET[i]; d = os.path.join(SRC, scan); C = lin(load(os.path.join(d, "Diffuse.png"))); T = hexc(mean)
        L = C @ LUM; rel = (L / L.mean()) ** (-con if i in INVERT else con); rel /= rel.mean()
        tone = C / np.maximum(L, 1e-4)[..., None]; mid = (C.mean((0, 1)) / L.mean()); tt = T / (T @ LUM)
        c = rel[..., None] * (T @ LUM) * (tt * (1 - own) + own * tt * tone / mid)
        c = np.clip(c, hexc("#1C1C1C") * .8, hexc("#D8CDB4"))
        n, arm = load(os.path.join(d, "nor_gl.png")), load(os.path.join(d, "arm.png"))
        mask = np.stack([arm[..., 2], arm[..., 0], np.ones(L.shape), (1 - np.clip(arm[..., 1] * rough, 0, 1)) * DULL.get(i, 1)], -1)
        if i in METAL: mask[..., 0] = METAL[i]
        if i in RUINED:  # what the old pair differs by, taken before anything is written
            keep = os.path.join(SRC, "damage_" + i + ".npz")
            if not os.path.exists(keep):
                a, b = (lin(load(os.path.join(OUT, f"T_{i}{r}_BaseColor.png"))) for r in ("", "_ruined")); s = [load(os.path.join(OUT, f"T_{i}{r}_MaskMap.png"), "RGBA")[..., 3] for r in ("", "_ruined")]
                np.savez(keep, c=((b @ LUM + .01) / (a @ LUM + .01)).astype(np.float32), s=(s[1] - s[0]).astype(np.float32))
            q = np.load(keep); k = np.asarray(Image.fromarray(np.clip(q["c"], 0, 1.4)).resize((256, 256), 1).resize((1024, 1024), 3))
            save(f"T_{i}_ruined_BaseColor.png", srgb(c * np.clip(k, .12, 1.1)[..., None])); m = mask.copy(); m[..., 3] = np.clip(m[..., 3] + q["s"], 0, .95); save(f"T_{i}_ruined_MaskMap.png", m); save(f"T_{i}_ruined_Normal.png", n)
        save(f"T_{i}_BaseColor.png", srgb(c)); save(f"T_{i}_Normal.png", n); save(f"T_{i}_MaskMap.png", mask)
        h = load(os.path.join(d, "Displacement.png"), "L"); h = h if h.ndim == 2 else h[..., 0]
        if os.path.exists(os.path.join(OUT, f"T_{i}_Height.png")): save(f"T_{i}_Height.png", .5 + (h - h.mean()))
        print(i, scan, "mean", (srgb(c.mean((0, 1))) * 255).round().astype(int), "smooth %.2f" % mask[..., 3].mean(), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "fetch": fetch()
    else: write(sys.argv[2:] or list(SET))
