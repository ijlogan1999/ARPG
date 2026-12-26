"""The map on the museum's globe: an invented world after an 1880s printing, foxed and rubbed. python tools/blender/env/globe.py <out folder>"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
W, H = 1024, 512; v, u = np.mgrid[0:H, 0:W]; la, lo = np.pi * (.5 - (v + .5) / H), 2 * np.pi * (u + .5) / W; X = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1); rng = np.random.default_rng(12)


def fb(f, seed, oct=5):
    out = np.zeros((H, W)); r = np.random.default_rng(seed)
    for k in range(oct):
        for _ in range(7): d = r.normal(size=3); d /= np.linalg.norm(d); out += np.sin(X @ d * f * 2 ** k * r.uniform(.7, 1.3) + r.uniform(0, 6.28)) / 1.7 ** k / 2.6
    return out


land = fb(2.6, 5) - .32 + .25 * np.exp(-((np.abs(la) - 1.45) / .18) ** 2); L = land > 0; tint = fb(3.2, 9, 1); c = np.where(L[..., None], np.array([168, 148, 104]), np.array([92, 108, 100])).astype(float)
for lim, col in ((.35, (150, 104, 76)), (-.9, (134, 136, 92))): k = L & ((tint > lim) if lim > 0 else (tint < lim)); c[k] = col
g = np.hypot(*np.gradient(land)) + 1e-6; coast = np.exp(-(land / g / 1.3) ** 2); sh = np.clip(1 + land / g / 14, 0, 1) * ~L * (np.sin(land / g * 1.3) > .2); c *= (1 - .75 * coast)[..., None]; c *= (1 - .28 * sh)[..., None]
im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
for i in range(24): d.line([(i * W / 24, 0), (i * W / 24, H)], fill=(74, 70, 56), width=1)
for i in range(1, 12): d.line([(0, i * H / 12), (W, i * H / 12)], fill=(74, 70, 56) if i != 6 else (110, 50, 36), width=1 if i != 6 else 3)
a = np.asarray(im, float); s = fb(5, 21); a = a * (.80 + .16 * np.clip(s, -1, 1))[..., None]; k = np.clip((fb(9, 23) - 1.0) * 3, 0, 1)[..., None]; a = a * (1 - .5 * k) + np.array([86, 66, 42]) * .5 * k; Image.fromarray(np.clip(a, 28, 205).astype(np.uint8)).save(os.path.join(sys.argv[1], "T_globe_BaseColor.png"), optimize=True)
