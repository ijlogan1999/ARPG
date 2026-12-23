"""Presentation sheets for concepts and reviews: paper, type and labels are the same everywhere. Normal Python (PIL)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
CON = os.path.join(REPO, "concepts"); W = os.path.join(REPO, "hero", "work", "t")
PAPER, INK, RED = (217, 210, 194), (34, 32, 30), (112, 38, 28)


def font(size, kind=""):
    return ImageFont.truetype(f"C:/Windows/Fonts/pala{kind}.ttf", size)


def paper(w, h, seed=1):
    """Warm paper with a little tooth and darker edges."""
    r = np.random.default_rng(seed); n = r.normal(0, 1, (h // 2 + 1, w // 2 + 1)); n = np.asarray(Image.fromarray(n.astype(np.float32)).resize((w, h), Image.BICUBIC))
    big = np.asarray(Image.fromarray(r.normal(0, 1, (h // 160 + 2, w // 160 + 2)).astype(np.float32)).resize((w, h), Image.BICUBIC))
    y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x) / w, np.minimum(y, h - y) / h); v = 1 - .10 * np.exp(-e / .035)
    return Image.fromarray(np.clip(np.array(PAPER)[None, None] * v[..., None] * (1 + .008 * n + .012 * big)[..., None], 0, 255).astype(np.uint8))


def text(d, xy, s, size=26, kind="", fill=INK, anchor="la", width=None, lead=1.32):
    f = font(size, kind)
    if width is None:
        d.text(xy, s, font=f, fill=fill, anchor=anchor); return xy[1] + size * lead
    x, y = xy; line = ""
    for w in s.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=f) > width and line: d.text((x, y), line, font=f, fill=fill, anchor=anchor); y += size * lead; line = w
        else: line = t
    if line: d.text((x, y), line, font=f, fill=fill, anchor=anchor); y += size * lead
    return y


def title(d, w, head, sub, x=60, y=44):
    text(d, (x, y), head, 50, "b"); text(d, (x, y + 62), sub, 26, "i", (90, 84, 76)); d.line((x, y + 108, w - x, y + 108), fill=INK, width=2)


def multiply(base, im, xy):
    """Lay a picture with a white ground onto the paper."""
    b = np.asarray(base).astype(float).copy(); a = np.asarray(im.convert("RGB")).astype(float) / 255; x, y = xy; h, w = a.shape[:2]
    b[y:y + h, x:x + w] *= a; return Image.fromarray(b.astype(np.uint8))


def oklab(c):
    c = np.asarray(c, float); c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    l = np.cbrt(c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]]))
    return l @ np.array([[.2104542553, 1.9779984951, .0259040371], [.7936177850, -2.4285922050, .7827717662], [-.0040720468, .4505937099, -.8086757660]])


def unlab(L):
    l = (np.asarray(L) @ np.array([[1, 1, 1], [.3963377774, -.1055613458, -.0894841775], [.2158037573, -.0638541728, -1.2914855480]])) ** 3
    c = l @ np.array([[4.0767416621, -1.2684380046, -.0041960863], [-3.3077115913, 2.6097574011, -.7034186147], [.2309699292, -.3413193965, 1.7076147010]]); c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


HA, HB = np.array([0xB8, 0xFF, 0x2E]) / 255, np.array([0xE0, 0x40, 0xFF]) / 255


def hue(t):
    """The Hue at t = 0 (seen straight on) .. 1 (grazing)."""
    t = np.asarray(t, float)[..., None]; return unlab(oklab(HA) * (1 - t) + oklab(HB) * t)


def palette():
    w, h = 1800, 800; im = paper(w, h); d = ImageDraw.Draw(im); title(d, w, "Palette", "Between tar and bone, and one colour that does not belong")
    P = [("Tar black", "#1E1F21", .24), ("Wet slate", "#3A4147", .17), ("Tobacco", "#4A382A", .17), ("Oxblood calf", "#4A261C", .08), ("Bone", "#B9AD92", .12), ("Oxidised brass", "#8A7440", .05), ("Verdigris crease", "#4F6B5C", .035)]
    x = 60; W0 = 1220; tot = sum(p[2] for p in P); r = np.random.default_rng(4)
    for n, c, s in P:
        ww = int(W0 * s / tot); rgb = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]); g = r.normal(0, 1, (380, ww)); g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1)) / 3; v = np.linspace(1.12, .82, 380)[:, None]
        im.paste(Image.fromarray(np.clip(rgb * (v * (1 + .05 * g))[..., None], 0, 255).astype(np.uint8)), (x, 200)); 
        if ww > 90: text(d, (x, 596), n, 25, "b", width=ww - 6); text(d, (x, 660), c, 23, "", (90, 84, 76))
        else: text(d, (x, 596 if ww > 60 else 652), n, 21, "b"); text(d, (x, 624 if ww > 60 else 680), c, 19, "", (90, 84, 76))
        x += ww + 4
    cx, cy, R = 1545, 390, 150; y, xx = np.mgrid[-R:R + 1, -R:R + 1] / R; q = xx ** 2 + y ** 2; nz = np.sqrt(np.maximum(1 - q, 0)); n = np.stack([xx, -y, nz], -1); l = np.array([-.45, .6, .66]); l = l / np.linalg.norm(l); lam = np.clip(n @ l, 0, 1)
    c = hue(np.clip(((1 - nz) - .08) / .62, 0, 1)) * (.35 + .75 * lam)[..., None] + (np.clip(n @ (l + [0, 0, 1]) / np.linalg.norm(l + [0, 0, 1]), 0, 1) ** 60)[..., None] * .5
    a = np.clip((1 - np.sqrt(q)) * R, 0, 1)[..., None]; bg = np.asarray(im)[cy - R:cy + R + 1, cx - R:cx + R + 1] / 255; im.paste(Image.fromarray((np.clip(c * a + bg * (1 - a), 0, 1) * 255).astype(np.uint8)), (cx - R, cy - R))
    text(d, (cx, 596), "The Hue", 25, "b", anchor="ma"); text(d, (cx, 630), "straight on #B8FF2E, grazing #E040FF", 21, "", (90, 84, 76), "ma"); text(d, (cx, 658), "its light is violet #7B3CFF", 21, "", (90, 84, 76), "ma")
    text(d, (60, 742), "Widths show how much of a figure each colour may take. The Hue: under one per cent of a figure, only where something from Outside has touched it.", 24, "i"); im.save(os.path.join(CON, "00_palette.png")); print("palette", im.size)


NAMES = [("bound", "Bound", "wears the covers of the book as a collar", 1), ("column", "Column", "buttoned to the cheekbones, ankle length", 0), ("slung", "Slung", "coat hangs from the shoulders, sleeves empty", 1), ("gown", "Gown", "the doctoral gown she never gave back", 1),
         ("halved", "Halved", "one side to the ground, one cut at the belt", 0), ("frame", "Cradle", "carries the book above her own head", 0), ("apron", "Apron", "a bookbinder at work", 0), ("inverness", "Inverness", "cape coat. A detective, not her", 0),
         ("veil", "Veil", "in mourning for somebody still alive", 0), ("tails", "Tails", "what she wore to her disputation", 0), ("duster", "Duster", "wide hat. That is the Gunfighter", 0), ("shawl", "Shawl", "tired, but not dangerous", 0)]


def silhouettes(src=W):
    cw, ch = 520, 720; g = 200; w, h = 60 * 2 + 4 * cw, 190 + 3 * (ch + g + 110) + 30; im = paper(w, h); d = ImageDraw.Draw(im)
    title(d, w, "Occult Scholar: twelve silhouettes", "Large: from the front. Small: from the game camera, and from behind. The three marked ones go to full design")
    for k, (n, t, s, pick) in enumerate(NAMES):
        x, y = 60 + (k % 4) * cw, 180 + (k // 4) * (ch + g + 110)
        for pre, sc, dx, dy in (("s", 1, 0, 0), ("sg", 290 / 720, 20, ch - 20), ("sb", 290 / 720, 250, ch - 20)):
            a = Image.open(os.path.join(src, f"{pre}_{n}.png")).convert("RGB"); a = a.resize((int(a.width * sc), int(a.height * sc)), Image.LANCZOS); im = multiply(im, a, (x + dx, y + dy))
        d = ImageDraw.Draw(im); yy = y + ch + g + 44; text(d, (x + 8, yy), f"{k + 1}", 40, "b", RED if pick else INK); text(d, (x + 58, yy + 2), t, 32, "b", RED if pick else INK); text(d, (x + 58, yy + 42), s, 22, "i", (80, 74, 66))
        if pick: d.rectangle((x + 2, y + 2, x + cw - 14, yy + 74), outline=RED, width=3)
    im.save(os.path.join(CON, "01_silhouettes.png")); print("silhouettes", im.size)


if __name__ == "__main__":
    for q in sys.argv[1:]: globals()[q]()
