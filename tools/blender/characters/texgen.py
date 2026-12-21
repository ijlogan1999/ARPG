"""texgen.py - tileable procedural PBR texture sets for characters (numpy).

Each family writes three 1024^2 PNGs into Assets/Art/Textures/Characters/:
  T_Char_<Family>_BaseColor.png  sRGB, near-neutral (tinted per material in the
                                  manifest / Unity material: albedo = tex * tint)
  T_Char_<Family>_Normal.png      tangent space, OpenGL (Y+)
  T_Char_<Family>_MaskMap.png     HDRP mask: R metallic, G AO, B detail mask,
                                  A smoothness

All patterns tile (FFT noise is periodic; stripes use integer frequencies).
UVs on the characters are world-scaled: 1 UV unit = 1 m, so a 1024 texture
gives 10.24 px/cm (ART_DIRECTION 8 texel density).
"""
import os

import numpy as np

N = 1024


def _rng(seed):
    return np.random.default_rng(seed)


def fbm(seed, beta=2.0, lo=1.0, hi=None, n=N):
    """Periodic 1/f^beta noise in [0,1]. lo/hi: frequency band in cycles per tile."""
    r = _rng(seed)
    w = r.standard_normal((n, n))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(n) * n
    fx = np.fft.fftfreq(n) * n
    f = np.sqrt(fy[:, None] ** 2 + fx[None, :] ** 2)
    amp = np.where(f < lo, 0.0, 1.0 / np.maximum(f, 1e-6) ** (beta / 2.0))
    if hi is not None:
        amp *= np.exp(-(f / hi) ** 2)
    out = np.real(np.fft.ifft2(F * amp))
    out -= out.min()
    out /= max(out.max(), 1e-9)
    return out


def aniso_noise(seed, sx, sy, n=N):
    """Periodic noise stretched along one axis: sx, sy = feature size in px."""
    r = _rng(seed)
    w = r.standard_normal((n, n))
    F = np.fft.fft2(w)
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    amp = np.exp(-((fx * sx) ** 2 + (fy * sy) ** 2))
    out = np.real(np.fft.ifft2(F * amp))
    out -= out.min()
    out /= max(out.max(), 1e-9)
    return out


def grid_uv(n=N):
    v, u = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    return u, v  # rows = v (bottom-up when written via Blender pixels)


def cells(seed, count, n=N):
    """Periodic Worley F1 distance (0..1) and cell id, for leather grain etc."""
    r = _rng(seed)
    pts = r.random((count, 2))
    u, v = grid_uv(n)
    best = np.full((n, n), 9.0)
    second = np.full((n, n), 9.0)
    cid = np.zeros((n, n), dtype=np.int32)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(u - px)
        dx = np.minimum(dx, 1 - dx)
        dy = np.abs(v - py)
        dy = np.minimum(dy, 1 - dy)
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < best
        second = np.where(closer, best, np.minimum(second, d))
        cid = np.where(closer, i, cid)
        best = np.where(closer, d, best)
    return best, second, cid


def normal_from_height(h, strength):
    """OpenGL normal (Y+) from a periodic height field (rows = +v)."""
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx, ny = -dx * strength * N / 256.0, -dy * strength * N / 256.0
    nz = np.ones_like(h)
    L = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / L * 0.5 + 0.5, ny / L * 0.5 + 0.5, nz / L * 0.5 + 0.5], -1)


def ao_from_height(h, radius=6, strength=1.0):
    k = np.fft.fft2(h)
    f = np.sqrt(np.fft.fftfreq(N)[:, None] ** 2 + np.fft.fftfreq(N)[None, :] ** 2)
    blur = np.real(np.fft.ifft2(k * np.exp(-(f * radius * 3.0) ** 2)))
    ao = 1.0 - np.clip((blur - h) * 4.0 * strength, 0, 1)
    return np.clip(ao, 0, 1)


def weave(u, v, freq, ang=0.0):
    a = np.sin(2 * np.pi * u * freq)
    b = np.sin(2 * np.pi * v * freq)
    over = (np.sin(2 * np.pi * u * freq / 2) * np.sin(2 * np.pi * v * freq / 2)) > 0
    return np.where(over, 0.5 + 0.5 * np.abs(a), 0.5 + 0.5 * np.abs(b))


# ----------------------------------------------------------------- families
def fam_skin():
    u, v = grid_uv()
    blot = fbm(11, 2.6, 2) * 0.6 + fbm(12, 1.6, 16) * 0.4
    pores = fbm(13, 0.6, 120)
    col = np.stack([0.93 + 0.05 * (blot - 0.5), 0.90 - 0.06 * (blot - 0.5), 0.89 - 0.05 * (blot - 0.5)], -1)
    col *= (0.97 + 0.03 * pores)[..., None]
    h = pores * 0.6 + fbm(14, 1.2, 40) * 0.4
    rough_smooth = 0.42 + 0.08 * (fbm(15, 2.0, 4) - 0.5)
    return col, h, 0.25, rough_smooth, 0.0, 0.0


def fam_wool():
    u, v = grid_uv()
    wv = weave(u, v, 256)
    fuzz = fbm(21, 0.8, 80)
    mott = fbm(22, 2.4, 2)
    base = 0.86 + 0.08 * (mott - 0.5) + 0.06 * (fuzz - 0.5) - 0.06 * (1 - wv)
    col = np.stack([base, base * 0.99, base * 0.97], -1)
    h = wv * 0.6 + fuzz * 0.4
    sm = 0.10 + 0.04 * (fuzz - 0.5)
    return col, h, 0.6, sm, 0.0, 1.0


def fam_tweed():
    u, v = grid_uv()
    wv = weave(u, v, 192)
    herring = np.sin(2 * np.pi * (u * 96 + np.abs(((v * 24) % 1.0) - 0.5) * 4))
    fleck = fbm(31, 0.3, 200)
    mott = fbm(32, 2.2, 3)
    base = 0.82 + 0.10 * (mott - 0.5) + 0.05 * herring - 0.05 * (1 - wv)
    col = np.stack([base + 0.10 * (fleck > 0.78), base * 0.98 + 0.03 * (fleck > 0.80), base * 0.95 - 0.04 * (fleck > 0.8)], -1)
    h = wv * 0.5 + 0.25 * (herring * 0.5 + 0.5) + fleck * 0.25
    return col, h, 0.7, 0.09 + 0.03 * (mott - 0.5), 0.0, 1.0


def fam_knit():
    u, v = grid_uv()
    cols = 150  # stitches across 1 m -> 6.7 mm stitch
    x = (u * cols) % 1.0
    y = (v * cols * 1.4) % 1.0
    vshape = np.abs(x - 0.5) * 2.0
    stitch = np.clip(1.0 - np.abs(((y + vshape * 0.5) % 1.0) - 0.5) * 2.4, 0, 1)
    rib = 0.5 + 0.5 * np.cos(2 * np.pi * u * cols)
    cable = 0.5 + 0.5 * np.cos(2 * np.pi * u * 8)
    fuzz = fbm(41, 0.8, 100)
    h = stitch * 0.55 + rib * 0.25 + cable * 0.12 + fuzz * 0.08
    base = 0.80 + 0.14 * h + 0.04 * (fbm(42, 2.2, 2) - 0.5)
    col = np.stack([base, base, base * 1.0], -1)
    return col, h, 1.4, 0.07 + 0.03 * fuzz, 0.0, 1.0


def fam_linen():
    u, v = grid_uv()
    wv = weave(u, v, 320)
    slub = aniso_noise(51, 2, 40)
    mott = fbm(52, 2.4, 2)
    base = 0.90 + 0.05 * (mott - 0.5) + 0.04 * (slub - 0.5) - 0.04 * (1 - wv)
    col = np.stack([base, base * 0.985, base * 0.96], -1)
    h = wv * 0.7 + slub * 0.3
    return col, h, 0.35, 0.16 + 0.04 * (mott - 0.5), 0.0, 1.0


def fam_canvas():
    u, v = grid_uv()
    twill = 0.5 + 0.5 * np.sin(2 * np.pi * (u + v) * 180)
    mott = fbm(61, 2.2, 2)
    wear = fbm(62, 1.6, 4)
    base = 0.84 + 0.08 * (mott - 0.5) + 0.04 * (twill - 0.5) + 0.06 * np.clip(wear - 0.65, 0, 1)
    col = np.stack([base, base * 0.98, base * 0.94], -1)
    h = twill * 0.7 + fbm(63, 1.0, 60) * 0.3
    return col, h, 0.5, 0.15 + 0.05 * (wear - 0.5), 0.0, 1.0


def fam_leather():
    n1 = fbm(71, 1.0, 90)
    n2 = fbm(75, 1.0, 140)
    grain = np.clip(1.0 - np.abs(n1 - 0.5) * 6.0, 0, 1) * 0.6 + np.clip(1.0 - np.abs(n2 - 0.5) * 6.0, 0, 1) * 0.4
    scuff = fbm(72, 1.8, 3)
    scr = aniso_noise(73, 1.5, 60)
    mott = fbm(74, 2.0, 2)
    base = 0.82 + 0.10 * (mott - 0.5) - 0.06 * grain + 0.08 * np.clip(scuff - 0.62, 0, 1) * 3
    col = np.stack([base, base * 0.97, base * 0.93], -1)
    h = (1 - grain) * 0.6 + (1 - scr) * 0.15 + mott * 0.25
    sm = 0.45 - 0.20 * np.clip(scuff - 0.6, 0, 1) * 3 - 0.05 * grain
    return col, h, 0.8, np.clip(sm, 0.15, 0.6), 0.0, 1.0


def fam_oilskin():
    folds = fbm(81, 2.8, 2)
    crease = aniso_noise(82, 3, 90)
    crease = np.abs(crease - 0.5) * 2
    worn = np.clip(1 - crease * 4, 0, 1)
    base = 0.86 + 0.08 * (folds - 0.5) + 0.03 * worn
    col = np.stack([base, base * 0.98, base * 0.92], -1)
    h = folds * 0.85 + (1 - crease) * 0.15
    sm = 0.70 - 0.10 * worn
    return col, h, 0.5, sm, 0.0, 0.5


def fam_felt():
    f = fbm(91, 0.9, 60)
    m = fbm(92, 2.2, 2)
    base = 0.85 + 0.06 * (f - 0.5) + 0.06 * (m - 0.5)
    col = np.stack([base] * 3, -1)
    return col, f, 0.3, 0.14 + 0.03 * (m - 0.5), 0.0, 0.5


def fam_hair():
    u, v = grid_uv()
    strands = aniso_noise(101, 0.8, 160)  # long along v
    clump = aniso_noise(102, 6, 90)
    base = 0.78 + 0.18 * (strands - 0.5) + 0.10 * (clump - 0.5)
    col = np.stack([base] * 3, -1)
    h = strands * 0.7 + clump * 0.3
    return col, h, 0.8, 0.38 + 0.12 * (strands - 0.5), 0.0, 1.0


def fam_bandage():
    u, v = grid_uv()
    gauze = weave(u, v, 128)
    stain = fbm(111, 2.4, 3)
    base = 0.92 - 0.04 * (1 - gauze) - 0.18 * np.clip(stain - 0.6, 0, 1) * 2.5
    col = np.stack([base, base * 0.96, base * 0.88], -1)
    return col, gauze * 0.8 + stain * 0.2, 0.7, 0.10 + 0.02 * stain, 0.0, 1.0


def fam_metal():
    scr = aniso_noise(121, 0.7, 80)
    patina = fbm(122, 2.2, 3)
    pits = fbm(123, 0.6, 150)
    base = 0.92 - 0.10 * np.clip(patina - 0.55, 0, 1) * 3 - 0.05 * (pits > 0.85)
    col = np.stack([base] * 3, -1)
    h = pits * 0.3 + (1 - scr) * 0.1
    sm = 0.62 - 0.25 * np.clip(patina - 0.55, 0, 1) * 3 - 0.08 * scr
    metal = np.where(patina > 0.8, 0.0, 1.0)
    return col, h, 0.2, np.clip(sm, 0.2, 0.7), metal, 0.0


def fam_wood():
    u, v = grid_uv()
    warp = aniso_noise(131, 2, 80)
    rings = 0.5 + 0.5 * np.sin(2 * np.pi * (u * 40 + warp * 6))
    pores = aniso_noise(132, 0.8, 30)
    base = 0.72 + 0.18 * rings + 0.08 * (pores - 0.5)
    col = np.stack([base, base * 0.93, base * 0.86], -1)
    return col, rings * 0.3 + pores * 0.7, 0.3, 0.45 + 0.1 * rings, 0.0, 0.0


def fam_paper():
    f = fbm(141, 0.8, 80)
    stain = fbm(142, 2.4, 2)
    base = 0.92 + 0.04 * (f - 0.5) - 0.10 * np.clip(stain - 0.6, 0, 1) * 2
    col = np.stack([base, base * 0.97, base * 0.9], -1)
    return col, f, 0.2, 0.12, 0.0, 0.0


FAMILIES = {
    "Skin": fam_skin, "Wool": fam_wool, "Tweed": fam_tweed, "Knit": fam_knit, "Linen": fam_linen,
    "Canvas": fam_canvas, "Leather": fam_leather, "Oilskin": fam_oilskin, "Felt": fam_felt,
    "Hair": fam_hair, "Bandage": fam_bandage, "Metal": fam_metal, "Wood": fam_wood, "Paper": fam_paper,
}


def mean_linear(col):
    c = np.clip(col, 0, 1)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin.reshape(-1, 3).mean(0)


def build_family(name, out_dir, save_png):
    col, h, nstr, smooth, metal, detail = FAMILIES[name]()
    col = np.clip(col, 0, 1)
    h = (h - h.min()) / max(h.max() - h.min(), 1e-9)
    nrm = normal_from_height(h, nstr)
    ao = ao_from_height(h, 4, 0.8)
    alpha = np.ones((N, N))

    def full(x):
        return np.broadcast_to(np.asarray(x, dtype=np.float64), (N, N))

    mask = np.stack([full(metal), 0.75 + 0.25 * ao, full(detail), np.clip(full(smooth), 0, 1)], -1)
    paths = {}
    for suffix, img in (("BaseColor", np.dstack([col, alpha])), ("Normal", np.dstack([nrm, alpha])), ("MaskMap", mask)):
        p = os.path.join(out_dir, f"T_Char_{name}_{suffix}.png")
        save_png(img.astype(np.float32), p)
        paths[suffix] = p
    return paths, mean_linear(col)
