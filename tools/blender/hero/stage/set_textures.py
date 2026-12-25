"""python -I set_textures.py FOLDER [FOLDER ...]   -> Assets/Art/HeroStage/Textures/T_Stage_<Name>_{BaseColor,MaskMap,Normal,Height}.png

Makes HDRP maps from CC0 scans of Poly Haven (folders as written by the fetch script: <id>/{diff,nor,rough,ao,disp}). The colours are pulled towards
the palette of ART_DIRECTION and everything is wet: darker, smoother in the hollows. Mask: R metal, G openness, B detail, A smoothness.
"""
import os, sys
import numpy as np
from PIL import Image
OUT = os.path.join(os.environ.get("SET_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "Assets", "Art", "HeroStage"), "Textures")   # SET_OUT: another folder than the project's
# name: scan, mean colour wanted, how far towards it, colourfulness kept, wetness 0..1, metal
WANT = dict(
    Cobble=("cobblestone_floor_08", "#45433f", .85, .75, .75, 0), Brick=("red_bricks_04", "#54413a", .9, .36, .4, 0), BrickFill=("brick_wall_001", "#574c45", .85, .32, .45, 0),
    BrickOne=("rough_plaster_brick_04", "#54402f", .95, .5, .4, 0), Silt=("brown_mud_03", "#201c17", .95, .6, .85, 0), Stone=("rough_plaster_brick_04", "#47453f", .9, .5, .5, 0), Lime=("rough_plaster_brick_04", "#6f6c62", .9, .4, .2, 0),
    Iron=("metal_plate_02", "#26272a", .85, .6, .5, .25), Rust=("rust_coarse_01", "#4a2a1b", .8, .8, .3, 0), Wood=("weathered_planks", "#3a2f27", .85, .6, .55, 0), Boards=("dark_planks", "#3b3d3a", .8, .6, .5, 0))
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
hx = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255)


def find(i):
    for f in sys.argv[1:]:
        if os.path.isdir(os.path.join(f, i)): return os.path.join(f, i)
    raise SystemExit("no scan " + i)


def blur(a, s):
    """Soft picture of a tiling one, s in pixels."""
    f = [np.exp(-2 * (np.pi * s * np.fft.fftfreq(k)) ** 2) for k in a.shape]; return np.fft.ifft2(np.fft.fft2(a) * np.outer(*f)).real.astype(np.float32)


def grey(p):
    """One channel as 0..1, whatever the depth of the file."""
    a = np.asarray(Image.open(p)); a = a[..., 0] if a.ndim == 3 else a; return a.astype(np.float32) / (65535 if a.dtype == np.uint16 or a.max() > 255 else 255)


def file(d, n): return next((os.path.join(d, n + e) for e in (".jpg", ".png") if os.path.exists(os.path.join(d, n + e))), None)
SAME = ("BrickOne", "Lime")     # share the normals of Stone, it is the same scan
LARGE = ("Cobble", "Brick")     # 2K; the others come down to 1K, which is still above the 512 pixels per metre of ART_DIRECTION
def save(name, a):
    a = np.asarray(a, np.float32); a = a if name.split("_")[0] in LARGE else a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, -1).mean((1, 3)).squeeze(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, "T_Stage_%s.png" % name), compress_level=6)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, (i, want, pull, vivid, wet, metal) in WANT.items():
        d = find(i); c = lin(np.asarray(Image.open(file(d, "diff")).convert("RGB")).astype(np.float32) / 255); r = grey(file(d, "rough")); n = c.shape[:2]; ao = grey(file(d, "ao")) if file(d, "ao") else np.ones(n, np.float32); h = grey(file(d, "disp")); lo, hi = np.percentile(h, (.5, 99.5)); h = np.clip((h - lo) / max(hi - lo, 1e-4), 0, 1)
        l = c @ np.array([.2126, .7152, .0722], np.float32); low = blur(l, n[0] / 9); c *= ((l.mean() / np.maximum(low, 1e-3)) ** .8)[..., None]; l = c @ np.array([.2126, .7152, .0722], np.float32)  # light and dark sides of the scan would show as stripes
        c = l[..., None] + (c - l[..., None]) * vivid; m = c.reshape(-1, 3).mean(0); c = c * (1 - pull + pull * hx(want) / np.maximum(m, 1e-4)); c = np.clip(c, 0, .85)
        # water sits in the hollows and leaves a film on the rest
        low = np.clip(1 - h * 1.25, 0, 1); film = wet * (.62 + .38 * low); rough = np.clip(r * (1 - .72 * film) + .02, .05, 1); c *= (1 - .30 * film * (1 - metal))[..., None]
        save(name + "_BaseColor", srgb(np.maximum(c, .0025))); save(name + "_MaskMap", np.stack([np.full(n, metal, np.float32), ao, np.full(n, .5, np.float32), 1 - rough], -1))
        if name not in SAME: save(name + "_Normal", np.asarray(Image.open(file(d, "nor")).convert("RGB")).astype(np.float32) / 255)
        if name in ("Cobble", "Silt"): save(name + "_Height", h)
        print("%-9s from %-24s mean %s smooth %.2f" % (name, i, np.round(srgb(c.reshape(-1, 3).mean(0)) * 255).astype(int).tolist(), float((1 - rough).mean())), flush=True)
    # where wet and lime begin: R and G noise with hard and soft edges, tiles
    rng = np.random.default_rng(4); n = 512; k = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); L = []
    for lowest in (3, 5): f = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.where(k >= lowest, 1 / np.maximum(k, 1) ** 1.45, 0)).real; f = (f - f.mean()) / f.std(); L.append(np.clip(.5 + .22 * f, 0, 1))
    Image.fromarray((np.stack([L[0], L[1], np.zeros((n, n)), np.ones((n, n))], -1) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_Stage_Patches_Mask.png"))
