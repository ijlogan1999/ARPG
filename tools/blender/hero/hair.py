"""Hair as guide strands that are combed over the skull step by step, so they hug it and never stand off like a helmet.

A 1926 Eton crop, grown out and hacked back by herself: parted on her left, dragged across to her right, a lank fringe
falling over the drooping eye, uneven at the nape.
"""
import numpy as np
from sculpt import smoothstep


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def scalp(b, J, low=0.0):
    """0..1 hair density over the skin: high forehead, thin temples, cropped nape."""
    q = b.V - J["Head"]; x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    front = .112 - .5 * np.maximum(.030 - np.abs(x - .045), 0)  # receding corners, a low point in the middle and at the temples
    line = np.where(y < -.040, front, 0) + np.where(y >= -.040, .112 - .070 * smoothstep((y + .040) / .035) - .076 * smoothstep((y - .000) / .055), 0) - low
    ear = (x > .058) & (np.abs(y - .012) < .024) & (z < .062)
    return smoothstep((z - line) / .010 + .5) * ~ear * (b.bone(("Head", "Neck")) > .4) * (y > -.108)


def field(p, J, part=.030):
    """Combing direction at skull points p (world, rest pose)."""
    q = p - J["Head"]; x, y, z = q[:, 0], q[:, 1], q[:, 2]; s = np.where(x > part, 1.0, -1.0)
    top = smoothstep((z - .095) / .05); front = smoothstep((-.050 - y) / .035) * (x < part + .01); nape = smoothstep((y - .045) / .035) * (1 - top)
    d = np.stack([s * .95, np.full(len(p), .42), np.full(len(p), -.05)], 1) * top[:, None] + np.stack([s * .10, np.full(len(p), .62), np.full(len(p), -.78)], 1) * (1 - top)[:, None]
    f = np.stack([np.full(len(p), -.96), np.full(len(p), .06), np.full(len(p), -.12)], 1); d = d * (1 - front[:, None]) + f * front[:, None]
    n = np.stack([-.15 * np.sign(x), np.full(len(p), .05), np.full(len(p), -1.0)], 1); d = d * (1 - nape[:, None]) + n * nape[:, None]
    return norm(d)


def guides(b, J, n=600, seed=3, steps=10, length=(.045, .100), lift=(.002, .011), wild=.16, stray=.03, fringe=1.15, low=0.0):
    """Returns (n, steps + 1, 3) points and a (n,) random number per strand."""
    rng = np.random.default_rng(seed); dens = scalp(b, J, low); a = np.zeros(len(b.V)); F = b.F
    ar = np.linalg.norm(np.cross(b.V[F[:, 2]] - b.V[F[:, 0]], b.V[F[:, 3]] - b.V[F[:, 1]]), axis=1)
    for k in range(4): np.add.at(a, F[:, k], ar)
    w = a * dens; i = rng.choice(len(w), n, p=w / w.sum()); p = b.V[i] + rng.normal(0, .0012, (n, 3)); q = p - J["Head"]
    side = smoothstep((np.abs(q[:, 0]) - .045) / .020) * smoothstep((.125 - q[:, 2]) / .03)  # cropped above the ears and at the nape, long on top
    L = rng.uniform(*length, n) * np.where((q[:, 1] > .035) & (q[:, 2] < .10), .42, 1.0) * (1 - .52 * side) * np.where((q[:, 1] < -.050) & (q[:, 2] > .09), fringe, 1.0)
    nape = (q[:, 1] > .022) & (q[:, 2] < .115); zc = -.032 + .014 * np.sin(q[:, 0] * 95 + 1.1) * np.sin(q[:, 0] * 41) + rng.uniform(-.007, .005, n); L = np.where(nape, np.minimum(L, np.maximum(q[:, 2] - zc, .003) / .88 + .004), L)  # she cut it by touch, without a mirror
    h = rng.uniform(*lift, n) + .004 * smoothstep((q[:, 2] - .10) / .05); wl = np.where(rng.random(n) < stray, 4.0, 1.0) * wild; nd = rng.normal(0, 1, (n, 3))
    P = [b.drop(p, -.001, 2)]; d = norm(field(p, J) + nd * wl[:, None] * .6)
    for k in range(steps):
        t = (k + 1) / steps; d = norm(.62 * d + .38 * field(P[-1], J) + nd * wl[:, None] * .25 * t + np.array([0, 0, -.30]) * t); e, nn, _c = b.dist(P[-1], 8)
        d = norm(d - nn * np.minimum((d * nn).sum(1), 0)[:, None] - nn * ((d * nn).sum(1) * (e < .03))[:, None] * .55)
        x = P[-1] + d * (L / steps)[:, None]; e, nn, _c = b.dist(x, 8); want = h * np.sin(np.pi * min(.12 + t * .62, .62)); over = np.maximum(want - e, 0) + np.minimum(want + .012 * t - e, 0) * .5 * (e < .05)
        P.append(x + nn * over[:, None])
    return np.stack(P, 1), rng.random(n)
