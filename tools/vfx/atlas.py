#!/usr/bin/env python3
"""Draws the pictures the effects are made of: a 4 x 4 atlas and the puddle maps. Same result every time.

    python tools/vfx/atlas.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Assets", "Art", "VFX")
N = 256
rng = np.random.default_rng(1928)
y, x = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1
r, a = np.hypot(x, y), np.arctan2(y, x)
smooth = lambda lo, hi, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - lo) / (hi - lo), 0, 1))


def noise(size, first=4, octaves=5, wrap=False):
    total, weight = np.zeros((size, size)), 0
    for o in range(octaves):
        n = first * 2 ** o
        if n >= size: break
        g = rng.random((n, n))
        g = np.pad(g, 2, mode="wrap")
        big = np.asarray(Image.fromarray((g * 255).astype("uint8")).resize(((n + 4) * size // n,) * 2, Image.BICUBIC), float) / 255
        cut = 2 * size // n
        total += big[cut:cut + size, cut:cut + size] * 0.5 ** o
        weight += 0.5 ** o
    return total / weight


def drawn(paint, blur=1.0):
    img = Image.new("L", (N * 2, N * 2))
    paint(ImageDraw.Draw(img), N * 2)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(blur * 2)).resize((N, N), Image.LANCZOS), float) / 255


def letter(seed):
    """A sign that belongs to no alphabet."""
    q = np.random.default_rng(seed)

    def paint(d, s):
        p = lambda u, v: (s * (0.5 + 0.32 * u), s * (0.5 + 0.38 * v))
        for _ in range(3):
            pts = [p(*q.uniform(-1, 1, 2)) for _ in range(3)]
            d.line(pts, fill=255, width=int(s * 0.055), joint="curve")
        c = q.uniform(-0.6, 0.6, 2)
        e = q.uniform(0.25, 0.6)
        box = [p(c[0] - e, c[1] - e), p(c[0] + e, c[1] + e)]
        d.arc([*box[0], *box[1]], q.uniform(0, 360), q.uniform(400, 640), fill=255, width=int(s * 0.05))
    return drawn(paint)


def cracks(d, s):
    q = np.random.default_rng(7)
    for i in range(9):
        ang, at = i / 9 * 6.283 + q.uniform(-0.2, 0.2), np.array([s / 2, s / 2])
        w = s * 0.03
        while w > 1.5 and np.hypot(*(at - s / 2)) < s * 0.47:
            ang += q.uniform(-0.5, 0.5)
            to = at + np.array([np.cos(ang), np.sin(ang)]) * s * 0.05
            d.line([*at, *to], fill=255, width=int(w))
            at, w = to, w * 0.86


def runes(d, s):
    for e, w in ((0.48, 0.012), (0.36, 0.008), (0.2, 0.008)):
        d.ellipse([s * (0.5 - e), s * (0.5 - e), s * (0.5 + e), s * (0.5 + e)], outline=255, width=int(s * w))
    q = np.random.default_rng(3)
    for i in range(14):
        t = i / 14 * 6.283
        c = np.array([0.5 + 0.42 * np.cos(t), 0.5 + 0.42 * np.sin(t)]) * s
        for _ in range(2):
            u = q.uniform(-1, 1, 4) * s * 0.03
            d.line([c[0] + u[0], c[1] + u[1], c[0] + u[2], c[1] + u[3]], fill=255, width=int(s * 0.008))
    pts = [(s * (0.5 + 0.36 * np.cos(k * 6.283 * 3 / 7)), s * (0.5 + 0.36 * np.sin(k * 6.283 * 3 / 7))) for k in range(8)]
    d.line(pts, fill=255, width=int(s * 0.008))


def shard(d, s):
    d.polygon([(s * 0.5, s * 0.06), (s * 0.68, s * 0.6), (s * 0.46, s * 0.94), (s * 0.36, s * 0.42)], fill=255)


def splat():
    d = smooth(0.62, 0.42, r + 0.35 * (noise(N, 5, 3) - 0.5))
    for _ in range(26):
        t, u, s = rng.uniform(0, 6.283), rng.uniform(0.45, 0.9), rng.uniform(0.02, 0.07)
        d = np.maximum(d, smooth(s, s * 0.5, np.hypot(x - u * np.cos(t), y - u * np.sin(t))))
    return d


edge = smooth(1, 0.8, r)
tiles = [
    np.clip(1 - r, 0, 1) ** 2,                                                        # 0 glow
    smooth(0.95, 0.15, r + 0.7 * (noise(N, 4) - 0.5)) * (0.55 + 0.45 * noise(N, 6)),  # 1 smoke
    np.exp(-(x / 0.10) ** 2) * smooth(1, 0.55, np.abs(y)),                            # 2 streak along y
    letter(11), letter(12), letter(13),                                               # 3-5 letters
    splat(),                                                                          # 6 drops
    drawn(shard, 0.6),                                                                # 7 shard
    np.exp(-((r - 0.86) / 0.045) ** 2) + 0.25 * smooth(0.45, 0.86, r) * (r < 0.86),   # 8 ring
    drawn(cracks, 0.7) * edge,                                                        # 9 cracks
    smooth(0.5, 0.05, np.abs(x) / np.clip(1 - np.abs(y * 0.9 - 0.1), 0.05, 1) ** 0.8 + 0.35 * (noise(N, 5) - 0.5)) * smooth(1, 0.7, np.abs(y)),  # 10 flame
    np.clip(0.04 / (np.abs(x) + 0.02) * np.clip(1 - np.abs(y), 0, 1) ** 3 + 0.04 / (np.abs(y) + 0.02) * np.clip(1 - np.abs(x), 0, 1) ** 3, 0, 1) * edge,  # 11 glint
    (0.5 + 0.5 * np.cos(r * 28)) * smooth(1, 0.5, r) * smooth(0, 0.3, r),             # 12 ripples
    smooth(0.95, 0.2, r + 0.5 * (noise(N, 5) - 0.5)),                                 # 13 scorch
    np.exp(-((r - 0.75) / 0.09) ** 2) + smooth(0.16, 0.0, np.hypot(x + 0.35, y + 0.35)),  # 14 bubble
    drawn(runes, 0.5),                                                                # 15 circle of signs
]
os.makedirs(OUT, exist_ok=True)
sheet = np.zeros((N * 4, N * 4))
for i, t in enumerate(tiles):
    t = np.clip(t, 0, 1) * smooth(1, 0.94, np.maximum(np.abs(x), np.abs(y)))
    sheet[i // 4 * N:(i // 4 + 1) * N, i % 4 * N:(i % 4 + 1) * N] = t
alpha = (sheet * 255).astype("uint8")
Image.merge("RGBA", [Image.new("L", alpha.shape, 255)] * 3 + [Image.fromarray(alpha)]).save(os.path.join(OUT, "T_EffectAtlas.png"))

# Puddles: a dark water colour with the outline in alpha, and a mask map (smoothness in alpha).
M = 512
yy, xx = np.mgrid[0:M, 0:M] / (M - 1) * 2 - 1
for k in range(3):
    shape = smooth(0.82, 0.62, np.hypot(xx, yy) + 0.75 * (noise(M, 3, 5) - 0.5))
    img = np.dstack([np.full((M, M), 16), np.full((M, M), 19), np.full((M, M), 20), shape * 255]).astype("uint8")
    Image.fromarray(img, "RGBA").save(os.path.join(OUT, "T_Puddle_%d.png" % (k + 1)))
Image.fromarray(np.dstack([np.zeros((8, 8)), np.full((8, 8), 255), np.zeros((8, 8)), np.full((8, 8), 250)]).astype("uint8"), "RGBA").save(os.path.join(OUT, "T_PuddleMask.png"))
print("effect atlas and puddles written to", OUT)
