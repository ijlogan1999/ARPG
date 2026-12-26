"""Dressed stone for figures and mouldings: fine grain, rain streaks, soot in the hollows, no joints. python tools/blender/env/carved.py <out folder>"""
import sys, os
import numpy as np
from PIL import Image
S = 1024


def fb(px, py, seed, oct=5):
    r = np.random.default_rng(seed); out = 0; tot = 0
    for o in range(oct):
        k = 2 ** o; g = np.pad(r.random((py * k, px * k)), ((2, 3), (2, 3)), mode="wrap").astype(np.float32); y, x = np.mgrid[0:S, 0:S] / S; gx, gy = x * px * k + 2, y * py * k + 2; i, j = gx.astype(int), gy.astype(int); u, v = gx - i, gy - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        out = out + ((g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v) / k; tot += 1 / k
    return out / tot


big, streak, grain, pit = fb(3, 3, 1), fb(14, 2, 2), fb(90, 90, 3, 3), fb(110, 110, 4, 2)
c = np.array([128, 124, 114]) * (.72 + .42 * big + .18 * (grain - .5))[..., None]; k = np.clip((streak - .52) * 4, 0, 1)[..., None]; c = c * (1 - .34 * k) + np.array([66, 66, 58]) * .34 * k; p = np.clip((pit - .74) * 6, 0, 1); c *= (1 - .16 * p)[..., None]
Image.fromarray(np.clip(c, 28, 210).astype(np.uint8)).save(os.path.join(sys.argv[1], "T_stone_carved_BaseColor.png"), optimize=True)
h = grain * .45 - p * .22 + big * 2; gx, gy = [(np.roll(h, -1, a) - np.roll(h, 1, a)) * 2.2 for a in (1, 0)]; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n * .5 + .5) * 255).astype(np.uint8)).save(os.path.join(sys.argv[1], "T_stone_carved_Normal.png"), optimize=True)
