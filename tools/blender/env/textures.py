"""
textures.py - procedural, seamlessly tiling PBR texture sets for the environment kit.

Project Drowned Star. Runs with any Python 3 that has numpy (no Blender needed):
    /opt/bpyenv/bin/python tools/blender/env/textures.py [--res 1024] [--only cobble_wet,...]

Why procedural: CC0 hosts (polyhaven.com, ambientcg.com) were refused by the build
machine's network proxy (HTTP 403), so every map is generated here. Swap any set
for a CC0 scan later by dropping PNGs with the same names into the output folder.

Output (Assets/Art/Textures/Environment/), per material id <id>:
    T_<id>_BaseColor.png  sRGB RGB
    T_<id>_Normal.png     tangent space, OpenGL / Y+ (Unity convention)
    T_<id>_MaskMap.png    linear RGBA: R metallic, G AO, B detail mask, A smoothness
    T_<id>_Height.png     linear grey, 0.5 = base plane (only where useful)
    T_cobble_wet_Puddle.png  linear puddle mask for SG_Wetness

Every texture covers TILE_M = 2 m of surface (1024 px -> 512 px/m, ART_DIRECTION §8
environment texel density). Mask-map smoothness holds the DRY value; the shared
SG_Wetness sub-graph darkens/smooths at runtime (ART_DIRECTION §4.2).

All noise is periodic (lattice sizes divide the image), so every map tiles.
Deterministic: fixed seeds per material.
"""
import argparse
import os
import struct
import sys
import zlib

import numpy as np

TILE_M = 2.0
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Art", "Textures", "Environment")


# ----------------------------------------------------------------------------- png
def write_png(path, arr):
    """arr: HxW (grey) or HxWx3/4 float 0..1 or uint8. Minimal deterministic PNG writer."""
    a = np.asarray(arr)
    if a.dtype != np.uint8:
        a = (np.clip(a, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    if a.ndim == 2:
        a = a[:, :, None]
    h, w, c = a.shape
    ctype = {1: 0, 3: 2, 4: 6}[c]
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


# ----------------------------------------------------------------------------- noise
class Tex:
    """Per-material generator context: resolution, RNG, UV grids (u right, v up)."""

    def __init__(self, res, seed):
        self.res = res
        self.rng = np.random.default_rng(seed)
        t = (np.arange(res) + 0.5) / res
        self.u = np.tile(t, (res, 1))                    # columns
        self.v = np.tile(t[::-1, None], (1, res))        # row 0 is the top (v = 1)

    def value(self, freq, u=None, v=None):
        """Periodic value noise in [0,1], `freq` lattice cells per tile (int)."""
        u = self.u if u is None else u
        v = self.v if v is None else v
        g = self.rng.random((freq, freq))
        x = (u % 1.0) * freq
        y = (v % 1.0) * freq
        x0 = np.floor(x).astype(int)
        y0 = np.floor(y).astype(int)
        fx = x - x0
        fy = y - y0
        fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
        fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
        x0 %= freq
        y0 %= freq
        x1 = (x0 + 1) % freq
        y1 = (y0 + 1) % freq
        a = g[y0, x0] * (1 - fx) + g[y0, x1] * fx
        b = g[y1, x0] * (1 - fx) + g[y1, x1] * fx
        return a * (1 - fy) + b * fy

    def fbm(self, freq, octaves=5, gain=0.5, u=None, v=None, ridged=False):
        tot = np.zeros((self.res, self.res))
        amp, norm = 1.0, 0.0
        f = freq
        for _ in range(octaves):
            n = self.value(f, u, v)
            if ridged:
                n = 1.0 - np.abs(n * 2 - 1)
            tot += n * amp
            norm += amp
            amp *= gain
            f *= 2
        return tot / norm

    def voronoi(self, freq, jitter=0.9, u=None, v=None, sy=1.0):
        """Periodic Voronoi. Returns (F1, F2, cell_random[0..1])."""
        u = self.u if u is None else u
        v = self.v if v is None else v
        fy = max(1, int(round(freq * sy)))
        pts = self.rng.random((fy, freq, 2)) * jitter + (1 - jitter) * 0.5
        rnd = self.rng.random((fy, freq))
        x = (u % 1.0) * freq
        y = (v % 1.0) * fy
        cx = np.floor(x).astype(int)
        cy = np.floor(y).astype(int)
        f1 = np.full(x.shape, 9.0)
        f2 = np.full(x.shape, 9.0)
        cid = np.zeros(x.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx = cx + dx
                ny = cy + dy
                p = pts[ny % fy, nx % freq]
                px = nx + p[..., 0]
                py = ny + p[..., 1]
                d = np.sqrt((x - px) ** 2 + (y - py) ** 2)
                closer = d < f1
                f2 = np.where(closer, f1, np.minimum(f2, d))
                cid = np.where(closer, rnd[ny % fy, nx % freq], cid)
                f1 = np.where(closer, d, f1)
        return f1, f2, cid


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def mix(a, b, t):
    t = np.asarray(t, dtype=float)
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    colour = (a.ndim == 3 or b.ndim == 3 or (a.ndim == 1 and a.size == 3) or (b.ndim == 1 and b.size == 3))
    if t.ndim == 2 and colour:
        t = t[..., None]
    return a * (1 - t) + b * t


def ramp(t, stops):
    """stops: list of (pos, hex). Returns HxWx3 sRGB."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    pos = [s[0] for s in stops]
    cols = [hexc(s[1]) for s in stops]
    for c in range(3):
        out[..., c] = np.interp(t, pos, [col[c] for col in cols])
    return out


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blur(h, sigma_px):
    """Wrap-around gaussian blur via FFT (keeps tiling)."""
    n = h.shape[0]
    f = np.fft.fftfreq(n)
    g = np.exp(-2 * (np.pi * sigma_px) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(h) * g))


def normal_from_height(h_m, res, strength=1.0):
    """h_m: height in metres. Returns OpenGL (Y+) tangent normal map RGB 0..1."""
    px = TILE_M / res
    dhdu = (np.roll(h_m, -1, axis=1) - np.roll(h_m, 1, axis=1)) / (2 * px)
    dhdv = (np.roll(h_m, 1, axis=0) - np.roll(h_m, -1, axis=0)) / (2 * px)  # row 0 = top
    n = np.dstack([-dhdu * strength, -dhdv * strength, np.ones_like(h_m)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def ao_from_height(h_m, res, radius_m=0.05, k=18.0):
    sig = radius_m / TILE_M * res
    occ = blur(h_m, sig) - h_m
    return np.clip(1.0 - occ * k, 0.25, 1.0)


def save_set(name, res, base, height_m, rough, metal=None, detail=None, ao_k=18.0,
             ao_r=0.05, nstrength=1.0, extra=None, save_height=False):
    base = np.clip(base, 30 / 255.0, 240 / 255.0)   # PBR-valid albedo (ART §1)
    nrm = normal_from_height(height_m, res, nstrength)
    ao = ao_from_height(height_m, res, ao_r, ao_k)
    metal = np.zeros((res, res)) if metal is None else metal
    detail = np.ones((res, res)) if detail is None else detail
    rough = np.broadcast_to(np.asarray(rough, dtype=float), (res, res))
    mask = np.dstack([metal, ao, detail, 1.0 - np.clip(rough, 0, 1)])
    p = lambda s: os.path.join(OUT, f"T_{name}_{s}.png")
    write_png(p("BaseColor"), base * mix(1.0, ao[..., None], 0.35))
    write_png(p("Normal"), nrm)
    write_png(p("MaskMap"), mask)
    if save_height:
        hn = height_m - height_m.mean()
        span = max(1e-6, np.abs(hn).max())
        write_png(p("Height"), 0.5 + 0.5 * hn / span)
    for k, v in (extra or {}).items():
        write_png(p(k), v)


# ----------------------------------------------------------------------------- materials
def bricklike(T, rows, cols, offset=0.5, jitter_len=0.0):
    """Running-bond grid. Returns (edge distance in tile units [m], per-block random, local u, local v)."""
    y = T.v * rows
    r = np.floor(y).astype(int)
    lens = None
    x = T.u * cols + (r % 2) * offset
    if jitter_len > 0:
        x = x + T.value(rows, u=np.zeros_like(T.u) + 0.5, v=T.v) * jitter_len
    c = np.floor(x).astype(int)
    fu = x - c
    fv = y - r
    rnd_tab = T.rng.random((rows, cols + 2))
    rnd = rnd_tab[r % rows, c % cols]
    bw = TILE_M / cols
    bh = TILE_M / rows
    edge = np.minimum(np.minimum(fu, 1 - fu) * bw, np.minimum(fv, 1 - fv) * bh)
    return edge, rnd, fu, fv


def mat_cobble_wet(res):
    T = Tex(res, 101)
    # Granite setts ~0.125 x 0.2 m in running bond, warped so they read hand-laid.
    wu = (T.fbm(8, 3) - 0.5) * 0.012
    wv = (T.fbm(8, 3) - 0.5) * 0.012
    T2 = Tex(res, 102)
    T2.u = (T.u + wu) % 1.0
    T2.v = (T.v + wv) % 1.0
    edge, rnd, fu, fv = bricklike(T2, 16, 10)
    mortar_w = 0.012
    dome = smooth(0.0, 0.05, edge - mortar_w)
    stone = edge > mortar_w
    grit = T.fbm(64, 4)
    h = dome * 0.012 + stone * 0.006 + (grit - 0.5) * 0.003 + rnd[...] * 0.004 * stone
    puddle = smooth(0.58, 0.66, T.fbm(3, 3)) * (1 - smooth(0.006, 0.02, h))
    col_s = ramp(rnd * 0.9 + grit * 0.5 - 0.1, [(0, "#3F3D39"), (0.6, "#4C4A46"), (1, "#5B5750")])
    col_m = hexc("#2E2B27")
    grime = T.fbm(25, 5)
    base = mix(col_m, col_s, stone.astype(float) * smooth(0, 0.01, edge - mortar_w))
    base = base * (1 - 0.15 * grime[..., None])
    base = mix(base, base * 0.7, puddle)
    rough = np.where(stone, 0.55, 0.85) + (grit - 0.5) * 0.1
    rough = mix(rough, 0.02, puddle)
    save_set("cobble_wet", res, base, h, rough, detail=stone.astype(float), save_height=True,
             extra={"Puddle": puddle}, ao_r=0.02)


def mat_clapboard(res, name, paint_hex, peel_thresh, seed):
    T = Tex(res, seed)
    boards = 13                                  # 2 m / 13 = 0.154 m exposure
    y = T.v * boards
    r = np.floor(y).astype(int)
    fv = y - r
    joints = T.rng.random((boards, 3))
    # sawtooth overlap: each board thicker at the bottom edge
    h = (1 - fv) * 0.012
    h -= smooth(0.0, 0.04, fv) * 0 + (fv < 0.03) * 0.004
    # a butt joint per board at a random x
    jx = joints[r % boards, 0]
    jd = np.abs(((T.u - jx + 0.5) % 1.0) - 0.5)
    h -= (jd < 0.001) * 0.0015
    grain_u = T.u
    grain_v = (T.v * 1.0 + T.fbm(4, 2) * 0.02)
    grain = T.value(4, u=grain_u, v=(grain_v * 40) % 1.0)
    grain = 0.6 * grain + 0.4 * T.fbm(16, 4, u=(T.u * 1) % 1.0, v=(T.v * 12) % 1.0)
    wood = ramp(grain + joints[r % boards, 1] * 0.3 - 0.15,
                [(0, "#4F3E2E"), (0.5, "#6E5640"), (1, "#80684E")])
    peel = T.fbm(8, 6)
    edge_bias = smooth(0.75, 1.0, fv) * 0.12 + smooth(0.25, 0.0, fv) * 0.06
    bare = smooth(peel_thresh, peel_thresh + 0.02, peel + edge_bias)
    paint = hexc(paint_hex) * (0.92 + 0.12 * T.fbm(32, 3)[..., None])
    # salt / grime streaks running down
    streak = T.fbm(64, 3, u=T.u, v=(T.v * 0.06) % 1.0)
    paint = paint * (1 - 0.18 * smooth(0.55, 0.8, streak)[..., None])
    base = mix(paint, wood, bare)
    base = base * (1 - 0.45 * smooth(0.78, 1.0, fv)[..., None])  # shadow cast by the board above
    base = base * (1 + 0.08 * smooth(0.12, 0.0, fv)[..., None])  # lit lower lip
    h = h + (1 - bare) * 0.0008 + (grain - 0.5) * 0.0006 * bare
    rough = mix(0.80, 0.70, bare)
    save_set(name, res, base, h, rough, detail=bare, ao_r=0.03)


def mat_iron_rusted(res):
    T = Tex(res, 301)
    rustm = T.fbm(5, 6, ridged=True)
    rust = smooth(0.52, 0.6, rustm)
    f1, f2, cid = T.voronoi(60, 1.0)
    pits = (f1 < 0.18) * (cid > 0.6)
    col_r = ramp(T.fbm(20, 4), [(0, "#4A2419"), (0.55, "#6E3A24"), (1, "#8A4A2B")])
    bare = hexc("#3C3B3A") * (0.9 + 0.2 * T.fbm(40, 3)[..., None])
    base = mix(bare, col_r, rust)
    h = rust * 0.0005 - pits * 0.0008 + (T.fbm(40, 4) - 0.5) * 0.0004
    metal = (rust < 0.5).astype(float)
    rough = mix(0.35, 0.85, rust)
    save_set("iron_rusted", res, base, h, rough, metal=metal, detail=rust, ao_r=0.01, ao_k=60)


def mat_iron_painted_black(res):
    T = Tex(res, 311)
    chips = smooth(0.66, 0.68, T.fbm(12, 6))
    rust = smooth(0.6, 0.75, T.fbm(6, 5)) * chips
    paint = hexc("#26272A") * (0.95 + 0.1 * T.fbm(30, 3)[..., None])
    base = mix(paint, hexc("#3C3B3A"), chips)
    base = mix(base, hexc("#8A4A2B"), rust)
    h = (1 - chips) * 0.0003
    metal = chips * (1 - rust)
    metal = (metal > 0.5).astype(float)
    rough = mix(0.55, 0.35, chips)
    rough = mix(rough, 0.85, rust)
    save_set("iron_painted_black", res, base, h, rough, metal=metal, ao_r=0.01, ao_k=40)


def mat_wood_planks(res, name, base_hex, seed, rows=10):
    """Deck / floor planks along U, 0.2 m wide, staggered butt joints, nails, wet grime."""
    T = Tex(res, seed)
    y = T.v * rows
    r = np.floor(y).astype(int)
    fv = y - r
    tab = T.rng.random((rows, 4))
    off = tab[r % rows, 0]
    x = (T.u + off) % 1.0
    seg = np.floor(x * 2).astype(int)       # two planks per tile length
    fu = x * 2 - seg
    gap = np.minimum(np.minimum(fv, 1 - fv) * (TILE_M / rows), np.minimum(fu, 1 - fu) * TILE_M / 2)
    groove = smooth(0.002, 0.008, gap)
    grain = T.value(3, u=T.u, v=(T.v * rows * 6) % 1.0)
    grain = 0.5 * grain + 0.5 * T.fbm(8, 5, u=T.u, v=(T.v * 8) % 1.0)
    plank_rand = T.rng.random((rows, 2))[r % rows, seg % 2]
    base = ramp(grain * 0.7 + plank_rand * 0.4, [(0, "#2F261E"), (0.5, base_hex), (1, "#6A5844")])
    nails = ((np.abs(fu - 0.04) < 0.006) | (np.abs(fu - 0.96) < 0.006)) & \
            ((np.abs(fv - 0.25) < 0.03) | (np.abs(fv - 0.75) < 0.03))
    base = mix(base, hexc("#4A2419"), nails.astype(float))
    grime = T.fbm(6, 5)
    base = base * (1 - 0.25 * smooth(0.5, 0.8, grime)[..., None])
    h = groove * 0.006 + (grain - 0.5) * 0.0015 + plank_rand * 0.001 * groove
    rough = 0.75 - 0.1 * smooth(0.5, 0.8, grime)
    save_set(name, res, mix(hexc("#1E1813"), base, groove), h, rough,
             metal=nails.astype(float), ao_r=0.02, ao_k=30)


def mat_stone_granite(res):
    """Ashlar granite courses (church, seawall): 0.4 m courses, 0.5-1 m blocks."""
    T = Tex(res, 501)
    rows = 5
    y = T.v * rows
    r = np.floor(y).astype(int)
    fv = y - r
    tab = T.rng.random((rows, 8))
    # irregular block lengths: 3 blocks per row with jittered split points
    w = 0.6 + tab[:, :3]
    splits = np.cumsum(w, axis=1) / w.sum(axis=1, keepdims=True) - w[:, :1] / w.sum(axis=1, keepdims=True) * 0.5
    x = (T.u + tab[r % rows, 3]) % 1.0
    sp = splits[r % rows]
    idx = (x[..., None] > sp).sum(-1)
    prev = np.where(idx == 0, sp[..., 2] - 1, np.take_along_axis(sp, np.clip(idx - 1, 0, 2)[..., None], -1)[..., 0])
    nxt = np.where(idx == 3, sp[..., 0] + 1, np.take_along_axis(sp, np.clip(idx, 0, 2)[..., None], -1)[..., 0])
    du = np.minimum(x - prev, nxt - x) * TILE_M
    dv = np.minimum(fv, 1 - fv) * TILE_M / rows
    edge = np.minimum(du, dv)
    brnd = (tab[r % rows, 4] * 7.31 + idx * 0.37) % 1.0
    speck = T.voronoi(180, 1.0)[2]
    big = T.fbm(10, 6)
    stone = smooth(0.008, 0.03, edge)
    base = ramp(big * 0.6 + brnd * 0.4, [(0, "#4E4C48"), (0.5, "#6B6862"), (1, "#7F7B74")])
    base = base * (0.88 + 0.24 * speck[..., None])
    base = mix(hexc("#34312C"), base, stone)
    lichen = smooth(0.62, 0.7, T.fbm(5, 5))
    base = mix(base, hexc("#5C6B4A"), lichen * 0.35)
    h = stone * 0.01 + (big - 0.5) * 0.008 * stone + (speck - 0.5) * 0.0006
    rough = mix(0.9, 0.7, stone)
    save_set("stone_granite", res, base, h, rough, detail=stone, ao_r=0.03, ao_k=25)


def mat_rock_wet(res):
    T = Tex(res, 601)
    f1, f2, cid = T.voronoi(5, 1.0)
    crack = (1 - smooth(0.0, 0.04, f2 - f1)) * smooth(0.45, 0.6, T.fbm(6, 4))
    big = T.fbm(4, 7)
    ridged = T.fbm(8, 5, ridged=True)
    strata = T.fbm(3, 4, u=T.u, v=(T.v * 3 + T.fbm(4, 3) * 0.3) % 1.0)
    h = big * 0.08 + ridged * 0.03 + strata * 0.03 - crack * 0.02
    base = ramp(big * 0.5 + cid * 0.3 + ridged * 0.2, [(0, "#2E3033"), (0.5, "#45474A"), (1, "#5E5C57")])
    weed = smooth(0.6, 0.7, T.fbm(6, 4)) * smooth(0.0, 0.3, 0.5 - big + 0.2)
    base = mix(base, hexc("#3B4A2A"), weed * 0.6)
    base = mix(base, hexc("#26282A"), crack)
    rough = 0.6 - 0.25 * weed + 0.2 * crack
    save_set("rock_wet", res, base, h, rough, ao_r=0.08, ao_k=8, nstrength=0.6)


def mat_plaster_stained(res):
    T = Tex(res, 701)
    n = T.fbm(6, 6)
    stain = smooth(0.55, 0.75, T.fbm(3, 5, u=T.u, v=(T.v * 0.5) % 1.0))
    tide = smooth(0.0, 0.02, np.abs(np.sin(T.v * np.pi * 4 + T.fbm(4, 3) * 2)) - 0.96) * 0.5
    base = hexc("#B49C7A") * (0.92 + 0.12 * n[..., None])
    base = mix(base, hexc("#6E5640"), stain * 0.45 + tide * 0.4)
    cracks = T.voronoi(7, 1.0)
    cr = (1 - smooth(0.0, 0.012, cracks[1] - cracks[0])) * smooth(0.6, 0.75, T.fbm(5, 3))
    base = mix(base, hexc("#4A3E32"), cr * 0.7)
    h = (n - 0.5) * 0.002 - cr * 0.001
    save_set("plaster_stained", res, base, h, 0.9 - stain * 0.1, ao_r=0.02, ao_k=30)


def mat_sand_wet(res):
    T = Tex(res, 801)
    rip = np.sin((T.u * 12 + T.fbm(4, 3) * 1.5) * 2 * np.pi) * 0.5 + 0.5
    n = T.fbm(16, 6)
    wet = smooth(0.45, 0.65, T.fbm(3, 4))
    base = ramp(n * 0.6 + rip * 0.2, [(0, "#6B6150"), (0.5, "#857A64"), (1, "#9C9078")])
    base = base * (1 - 0.3 * wet[..., None])
    shells = (T.voronoi(90, 1.0)[0] < 0.08) * (T.voronoi(90, 1.0)[2] > 0.85)
    base = mix(base, hexc("#C9BFA8"), shells.astype(float))
    h = rip * 0.004 + (n - 0.5) * 0.003
    rough = 0.85 - 0.3 * wet
    save_set("sand_wet", res, base, h, rough, ao_r=0.03, ao_k=12)


def mat_mud(res):
    T = Tex(res, 901)
    n = T.fbm(6, 7)
    ruts = smooth(0.7, 0.95, np.sin((T.u * 2 + T.fbm(2, 3) * 0.4) * 2 * np.pi) * 0.5 + 0.5)
    puddle = smooth(0.66, 0.72, T.fbm(3, 4) + ruts * 0.1)
    stones = (T.voronoi(50, 1.0)[0] < 0.18) * (T.voronoi(50, 1.0)[2] > 0.8)
    base = ramp(n, [(0, "#2C241C"), (0.5, "#3A2C20"), (1, "#54463A")])
    base = mix(base, hexc("#4C4A46"), stones.astype(float))
    base = mix(base, base * 0.82, puddle)
    h = n * 0.03 - ruts * 0.02 + stones * 0.006
    rough = mix(0.8, 0.05, puddle)
    save_set("mud", res, base, h, rough, ao_r=0.05, ao_k=10, nstrength=0.7)


def mat_roof_shingle(res):
    """Weathered cedar shingles: 16 courses (0.125 m exposure), random widths, moss."""
    T = Tex(res, 1001)
    rows = 16
    y = T.v * rows
    r = np.floor(y).astype(int)
    fv = y - r
    tab = T.rng.random((rows, 16))
    x = (T.u + tab[r % rows, 15]) % 1.0
    cuts = np.cumsum(0.5 + tab[:, :12], axis=1)
    cuts = cuts / cuts[:, -1:]
    c = cuts[r % rows]
    idx = (x[..., None] > c).sum(-1)
    lo = np.where(idx == 0, 0.0, np.take_along_axis(c, np.clip(idx - 1, 0, 11)[..., None], -1)[..., 0])
    gapd = np.minimum(x - lo, np.take_along_axis(c, np.clip(idx, 0, 11)[..., None], -1)[..., 0] - x)
    gap = smooth(0.0, 0.003, gapd)
    srnd = (tab[r % rows, 13] * 13.7 + idx * 0.618) % 1.0
    grain = T.fbm(4, 4, u=T.u, v=(T.v * 10) % 1.0)
    base = ramp(srnd * 0.6 + grain * 0.4, [(0, "#3B3632"), (0.5, "#5A534B"), (1, "#736A5E")])
    moss = smooth(0.58, 0.7, T.fbm(5, 5)) * (1 - fv)
    base = mix(base, hexc("#3B4A2A"), moss * 0.6)
    base = base * (1 - 0.45 * (fv < 0.12)[..., None] * (1 - fv / 0.12)[..., None] + 0.0)
    base = mix(hexc("#1E1C1A"), base, gap)
    h = (1 - fv) * 0.01 * gap + (grain - 0.5) * 0.001
    save_set("roof_shingle", res, base, h, 0.8 - moss * 0.1, ao_r=0.02, ao_k=30)


def mat_brick_red(res):
    T = Tex(res, 1101)
    edge, rnd, fu, fv = bricklike(T, 30, 10)        # 0.067 x 0.2 m bricks
    brick = smooth(0.004, 0.008, edge)
    n = T.fbm(32, 4)
    base = ramp(rnd * 0.7 + n * 0.3, [(0, "#5E2E22"), (0.5, "#7A3E2C"), (1, "#8E4A33")])
    efflo = smooth(0.6, 0.75, T.fbm(6, 5))
    base = mix(base, hexc("#C9C1B0"), efflo * 0.35)
    base = mix(hexc("#5A5650"), base, brick)
    h = brick * 0.006 + (n - 0.5) * 0.001
    save_set("brick_red", res, base, h, mix(0.9, 0.85, brick), detail=brick, ao_r=0.01, ao_k=50)


def mat_grass_grey(res):
    T = Tex(res, 1201)
    blades = T.fbm(64, 3, u=T.u, v=(T.v * 0.25) % 1.0)
    n = T.fbm(6, 5)
    # Many small bare spots: one large blotch showed the tiling on every field.
    dirt = smooth(0.62, 0.8, T.fbm(24, 3)) * 0.4
    base = ramp(blades * 0.6 + n * 0.4, [(0, "#4A4B3E"), (0.5, "#6A6A56"), (1, "#8C8A72")])
    base = mix(base, hexc("#3A2C20"), dirt)
    h = blades * 0.01 * (1 - dirt) + n * 0.01
    save_set("grass_grey", res, base, h, 0.9, ao_r=0.02, ao_k=25)


def mat_flagstone(res):
    T = Tex(res, 1301)
    f1, f2, cid = T.voronoi(4, 0.8)
    edge = (f2 - f1) * (TILE_M / 4) / 2
    stone = smooth(0.006, 0.02, edge)
    n = T.fbm(8, 6)
    base = ramp(cid * 0.6 + n * 0.4, [(0, "#3E3E3C"), (0.5, "#585650"), (1, "#6C6860")])
    base = mix(hexc("#2A2824"), base, stone)
    crack = (1 - smooth(0.0, 0.01, T.voronoi(9, 1.0)[1] - T.voronoi(9, 1.0)[0])) * smooth(0.6, 0.7, T.fbm(4, 3))
    base = mix(base, hexc("#24221F"), crack * stone)
    h = stone * 0.008 + (n - 0.5) * 0.004 - crack * 0.002
    save_set("flagstone", res, base, h, mix(0.85, 0.6, stone), detail=stone, ao_r=0.02, ao_k=30)


def mat_gravel_ballast(res):
    T = Tex(res, 1401)
    f1, f2, cid = T.voronoi(80, 1.0)
    pebble = smooth(0.0, 0.25, f2 - f1)
    base = ramp(cid, [(0, "#3A3836"), (0.5, "#585450"), (1, "#6E6A64")])
    base = base * (0.6 + 0.4 * pebble[..., None])
    soot = smooth(0.5, 0.8, T.fbm(5, 4))
    base = mix(base, hexc("#262422"), soot * 0.5)
    h = pebble * 0.015
    save_set("gravel_ballast", res, base, h, 0.85, ao_r=0.01, ao_k=60)


def mat_hay(res):
    T = Tex(res, 1501)
    s1 = T.fbm(4, 3, u=(T.u * 1) % 1.0, v=(T.v * 1) % 1.0)
    straw = T.fbm(128, 3, u=T.u, v=(T.v * 0.0625 + s1 * 0.05) % 1.0)
    base = ramp(straw, [(0, "#5A4A2C"), (0.5, "#8C7848"), (1, "#B49C68")])
    rot = smooth(0.6, 0.75, T.fbm(5, 4))
    base = mix(base, hexc("#4C4232"), rot * 0.6)
    save_set("hay", res, base, straw * 0.01, 0.92, ao_r=0.01, ao_k=50)


def mat_museum_paint(res, ruined):
    """Oil paint on plaster, bottle green. Ruined: most of it peeled off in sheets, black damp running down."""
    T = Tex(res, 1601)
    n = T.fbm(5, 6)
    brush = T.fbm(24, 3, v=(T.v * 0.25) % 1.0)
    base = hexc("#5F7A66") * (0.93 + 0.08 * n[..., None] + 0.05 * brush[..., None])
    h = (n - 0.5) * 0.0008 + brush * 0.0003
    rough = np.full((res, res), 0.55)
    if ruined:
        big = T.fbm(2, 6) * 0.88 + T.fbm(16, 4) * 0.12
        gone = smooth(0.585, 0.592, big)                                   # bare plaster
        lip = smooth(0.572, 0.585, big) * (1 - gone)                       # paint that curls away before it falls
        plaster = hexc("#6B6757") * (0.85 + 0.25 * T.fbm(9, 5)[..., None])
        f1, f2, _ = T.voronoi(9, 1.0)
        craze = 1 - smooth(0.0, 0.035, f2 - f1)                            # old paint cracks into plates
        streak = np.broadcast_to(T.fbm(14, 4)[:1, :], (res, res))        # damp runs straight down
        run = smooth(0.50, 0.72, streak * 0.75 + T.fbm(3, 5) * 0.25)
        lath = smooth(0.68, 0.70, big) * (np.abs(np.sin(T.v * np.pi * 26)) > 0.35)
        base = mix(base * 0.62, hexc("#23261F"), craze * 0.7)
        base = mix(base, plaster, gone)
        base = mix(base, hexc("#C3C7AE"), lip * 0.3)
        base = mix(base, hexc("#4A3A28"), lath * 0.8)
        base = mix(base, hexc("#2A2822"), run * 0.65)
        h = h + (1 - gone) * 0.0025 + lip * 0.006 - lath * 0.004
        rough = 0.75 - 0.45 * run
    save_set("museum_paint_ruined" if ruined else "museum_paint", res, base, h, rough, ao_r=0.012, ao_k=60)


def mat_museum_marble(res, ruined):
    """Waxed black and white tiles, one metre. Ruined: cracked, lifted, filthy."""
    T = Tex(res, 1701)
    c, r = np.floor(T.u * 2).astype(int), np.floor(T.v * 2).astype(int)
    dark = ((c + r) % 2).astype(float)
    fu, fv = T.u * 2 - c, T.v * 2 - r
    joint = 1 - smooth(0.0, 0.006, np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)))
    vein = smooth(0.86, 0.97, T.fbm(5, 6, ridged=True))
    light = hexc("#BDB29A") * (0.94 + 0.1 * T.fbm(6, 5)[..., None])
    light = mix(light, hexc("#8E8574"), vein * 0.6)
    black = mix(np.broadcast_to(hexc("#4B4842"), (res, res, 3)), hexc("#77736A"), vein * 0.5)
    base = mix(light, black, dark)
    base = mix(base, hexc("#4A453C"), joint)
    h = -joint * 0.001
    rough = np.full((res, res), 0.42) + joint * 0.4
    if ruined:
        rnd = T.rng.random((4, 4))[r % 4, c % 4]
        f1, f2, cid = T.voronoi(11, 1.0)
        crack = (1 - smooth(0.0, 0.05, f2 - f1)) * (rnd > 0.35)
        missing = np.clip((rnd > 0.86) * 1.0 + (rnd > 0.6) * (cid > 0.8), 0, 1)
        dirt = smooth(0.38, 0.66, T.fbm(3, 6))
        base = mix(base * 0.8, hexc("#24211D"), crack)
        base = mix(base, hexc("#5A5044"), missing)
        base = mix(base, hexc("#3B342A"), dirt * 0.75)
        h = h - crack * 0.003 - missing * 0.012 + rnd * 0.004
        rough = 0.5 + 0.35 * dirt
    save_set("museum_marble_ruined" if ruined else "museum_marble", res, base, h, rough, ao_r=0.02, ao_k=30)


def mat_museum_parquet(res, ruined):
    """Basket-weave blocks of oak, waxed. Ruined: grey, swollen, blocks missing."""
    T = Tex(res, 1801)
    n = 8
    c, r = np.floor(T.u * n).astype(int), np.floor(T.v * n).astype(int)
    fu, fv = T.u * n - c, T.v * n - r
    turn = (c + r) % 2 == 0
    a, b = np.where(turn, fu, fv), np.where(turn, fv, fu)
    k = np.clip(np.floor(b * 4).astype(int), 0, 3)
    fb = b * 4 - k
    rnd = T.rng.random((n, n, 4))[r % n, c % n, k]
    joint = 1 - smooth(0.0, 0.0025, np.minimum(np.minimum(a, 1 - a) * TILE_M / n, np.minimum(fb, 1 - fb) * TILE_M / n / 4))
    grain = T.fbm(64, 3)
    base = ramp(rnd * 0.65 + grain * 0.35, [(0, "#5A3B22"), (0.5, "#7A5330"), (1, "#93693F")])
    h = -joint * 0.001 + grain * 0.0003
    rough = np.full((res, res), 0.5)
    if ruined:
        missing = (rnd > 0.88).astype(float)
        damp = smooth(0.42, 0.68, T.fbm(3, 6))
        grey = base.mean(axis=2, keepdims=True) * np.array([0.98, 0.92, 0.82])
        base = mix(base, grey, np.full((res, res), 0.75)) * 0.85
        base = mix(base, hexc("#2A241D"), missing)
        base = mix(base, hexc("#26231E"), damp * 0.7)
        h = h - missing * 0.012 + rnd * 0.005
        rough = 0.75 - 0.35 * damp
    base = mix(base, hexc("#2A1D12"), joint)
    save_set("museum_parquet_ruined" if ruined else "museum_parquet", res, base, h, rough, ao_r=0.01, ao_k=60)


MATERIALS = {
    "cobble_wet": mat_cobble_wet,
    "clapboard_weathered": lambda r: mat_clapboard(r, "clapboard_weathered", "#7E7A70", 0.68, 201),
    "clapboard_painted_green": lambda r: mat_clapboard(r, "clapboard_painted_green", "#3E5F57", 0.70, 202),
    "iron_rusted": mat_iron_rusted,
    "iron_painted_black": mat_iron_painted_black,
    "wood_dock_wet": lambda r: mat_wood_planks(r, "wood_dock_wet", "#4A3E32", 401),
    "wood_floor": lambda r: mat_wood_planks(r, "wood_floor", "#5B4632", 402, rows=14),
    "stone_granite": mat_stone_granite,
    "rock_wet": mat_rock_wet,
    "plaster_stained": mat_plaster_stained,
    "sand_wet": mat_sand_wet,
    "mud": mat_mud,
    "roof_shingle": mat_roof_shingle,
    "brick_red": mat_brick_red,
    "grass_grey": mat_grass_grey,
    "flagstone": mat_flagstone,
    "gravel_ballast": mat_gravel_ballast,
    "hay": mat_hay,
    "museum_paint": lambda r: mat_museum_paint(r, False),
    "museum_paint_ruined": lambda r: mat_museum_paint(r, True),
    "museum_marble": lambda r: mat_museum_marble(r, False),
    "museum_marble_ruined": lambda r: mat_museum_marble(r, True),
    "museum_parquet": lambda r: mat_museum_parquet(r, False),
    "museum_parquet_ruined": lambda r: mat_museum_parquet(r, True),
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    names = [n for n in a.only.split(",") if n] or list(MATERIALS)
    for n in names:
        print("texture", n, flush=True)
        MATERIALS[n](a.res)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
