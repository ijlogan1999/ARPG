"""Procedural PBR texture sets for creatures (numpy, deterministic, tileable).

Each set is written to Assets/Art/Textures/Creatures/ as
    T_Cr_<Name>_BaseColor.png  sRGB
    T_Cr_<Name>_Normal.png     tangent space, OpenGL (Y+)
    T_Cr_<Name>_MaskMap.png    linear: R metallic, G AO, B detail mask, A smoothness (HDRP)

Tiling: 1 tile = 1 m at 1024 px (ART_DIRECTION 8: 1024 px/m for characters);
creature meshes use world-metre box-projected UVs, so set wrap = Repeat in Unity.
The B (detail) channel is reused as a per-material feature mask, documented in
TEXTURE_SETS[...]['detail'] (e.g. veins on drowned skin -> Hue emissive mask).

Run standalone:  /opt/bpyenv/bin/python tools/blender/creatures/crlib/textures.py [--res 1024] [names...]
"""
import os
import sys
import math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT_DIR = os.path.join(REPO, "Assets", "Art", "Textures", "Creatures")


# ----------------------------------------------------------------------------- noise
def _rng(seed):
    return np.random.default_rng(seed)


def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def value_noise(res, freq, seed, fx=None):
    """Tileable value noise in [0,1]. freq = lattice cells per tile (int). fx = x freq if anisotropic."""
    fy = int(freq)
    fx = int(fx or freq)
    lat = _rng(seed).random((fy, fx))
    v = np.arange(res) * fy / res
    u = np.arange(res) * fx / res
    vi = np.floor(v).astype(int); vf = _fade(v - vi)
    ui = np.floor(u).astype(int); uf = _fade(u - ui)
    v0, v1 = vi % fy, (vi + 1) % fy
    u0, u1 = ui % fx, (ui + 1) % fx
    a = lat[v0][:, u0]; b = lat[v0][:, u1]
    c = lat[v1][:, u0]; d = lat[v1][:, u1]
    uf = uf[None, :]; vf = vf[:, None]
    return (a * (1 - uf) + b * uf) * (1 - vf) + (c * (1 - uf) + d * uf) * vf


def fbm(res, freq, octaves, seed, gain=0.5, fx=None):
    out = np.zeros((res, res)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        f = freq * 2 ** o
        out += amp * value_noise(res, f, seed + o * 101, fx=(fx * 2 ** o) if fx else None)
        tot += amp; amp *= gain
    return out / tot


def ridged(res, freq, octaves, seed, gain=0.5):
    out = np.zeros((res, res)); amp = 1.0; tot = 0.0
    for o in range(octaves):
        n = value_noise(res, freq * 2 ** o, seed + o * 37)
        out += amp * (1 - np.abs(n * 2 - 1)); tot += amp; amp *= gain
    return out / tot


def voronoi(res, cells, seed, jitter=0.9, aniso=(1.0, 1.0)):
    """Tileable Worley noise. Returns F1, F2 (in cell units) and per-pixel cell random id [0,1)."""
    r = _rng(seed)
    pts = r.random((cells, cells, 2)) * jitter + (1 - jitter) / 2
    ids = r.random((cells, cells))
    coord = (np.arange(res) + 0.5) * cells / res
    V, U = np.meshgrid(coord, coord, indexing="ij")
    ci_v = np.floor(V).astype(int); ci_u = np.floor(U).astype(int)
    f1 = np.full((res, res), 9.0); f2 = np.full((res, res), 9.0); cid = np.zeros((res, res))
    for dv in (-1, 0, 1):
        for du in (-1, 0, 1):
            cv = ci_v + dv; cu = ci_u + du
            p = pts[cv % cells, cu % cells]
            pv = cv + p[..., 0]; pu = cu + p[..., 1]
            d = np.sqrt(((V - pv) * aniso[0]) ** 2 + ((U - pu) * aniso[1]) ** 2)
            idv = ids[cv % cells, cu % cells]
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            cid = np.where(closer, idv, cid)
            f1 = np.where(closer, d, f1)
    return f1, f2, cid


def sample_wrap(img, du, dv):
    """Bilinear sample img at (pixel + offset) with wrap; offsets in pixels (arrays)."""
    res = img.shape[0]
    V, U = np.meshgrid(np.arange(res), np.arange(res), indexing="ij")
    x = U + du; y = V + dv
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = x - x0; fy = y - y0
    x0 %= res; y0 %= res; x1 = (x0 + 1) % res; y1 = (y0 + 1) % res
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy)
            + img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)


def blur(img, r):
    """Cheap wrap box blur, 3 passes ~ gaussian."""
    out = img
    for _ in range(3):
        acc = np.zeros_like(out)
        for k in range(-r, r + 1):
            acc += np.roll(out, k, axis=1)
        out = acc / (2 * r + 1)
        acc = np.zeros_like(out)
        for k in range(-r, r + 1):
            acc += np.roll(out, k, axis=0)
        out = acc / (2 * r + 1)
    return out


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def ramp(t, stops):
    """stops: list of (pos, '#hex'). Returns HxWx3 sRGB."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    pos = [s[0] for s in stops]; cols = [hexc(s[1]) for s in stops]
    for i in range(len(stops) - 1):
        a, b = pos[i], pos[i + 1]
        m = (t >= a) & (t <= b) if i == 0 else (t > a) & (t <= b)
        f = ((t - a) / max(b - a, 1e-6))[..., None]
        out = np.where(m[..., None], cols[i] * (1 - f) + cols[i + 1] * f, out)
    out = np.where((t < pos[0])[..., None], cols[0], out)
    out = np.where((t > pos[-1])[..., None], cols[-1], out)
    return out


def mixc(a, b, f):
    f = f[..., None] if np.ndim(f) == 2 else f
    return a * (1 - f) + b * f


def uvgrid(res):
    c = (np.arange(res) + 0.5) / res
    return np.meshgrid(c, c, indexing="ij")  # V, U


# ----------------------------------------------------------------------------- recipes
# each returns dict(base=HxWx3 sRGB, height=HxW [0..1], rough=HxW, metal=HxW, detail=HxW)

def t_skin_drowned(res, s):
    mott = fbm(res, 4, 5, s)
    blot = sstep(0.55, 0.75, fbm(res, 3, 4, s + 9))
    vein = ridged(res, 6, 4, s + 3)
    vein = sstep(0.86, 0.97, vein)
    pore = fbm(res, 128, 2, s + 5)
    base = ramp(mott, [(0, "#5F6E6A"), (0.5, "#7E8E86"), (1, "#A3B0A8")])
    base = mixc(base, hexc("#4C3557"), blot * 0.45)
    base = mixc(base, hexc("#3E4A62"), vein * 0.55)
    base *= (0.94 + 0.06 * pore)[..., None]
    h = 0.5 + 0.08 * (pore - 0.5) + 0.12 * vein + 0.15 * (fbm(res, 8, 3, s + 7) - 0.5)
    rough = 0.22 + 0.12 * fbm(res, 16, 3, s + 11)
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=vein)


def t_skin_ash(res, s):
    f1, f2, cid = voronoi(res, 14, s, 0.95)
    crack = 1 - sstep(0.0, 0.07, f2 - f1)
    f1b, f2b, _ = voronoi(res, 40, s + 1, 0.95)
    crack2 = 1 - sstep(0.0, 0.05, f2b - f1b)
    cracks = np.maximum(crack, crack2 * 0.6)
    n = fbm(res, 6, 5, s + 2)
    base = ramp(n * 0.7 + cid * 0.3, [(0, "#6E6C66"), (0.5, "#9A968C"), (1, "#BDB8AC")])
    base = mixc(base, hexc("#2E2A2C"), cracks * 0.85)
    flake = sstep(0.6, 0.65, fbm(res, 20, 3, s + 4))
    base = mixc(base, hexc("#CFCAC0"), flake * 0.35)
    h = 0.6 - 0.45 * cracks + 0.08 * flake + 0.05 * (n - 0.5)
    rough = 0.9 - 0.05 * n
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=crack)


def t_scales(res, s):
    V, U = uvgrid(res)
    rows = 32
    vv = V * rows
    row = np.floor(vv)
    uu = U * rows / 1.0 + 0.5 * (row % 2)
    fu = uu - np.floor(uu) - 0.5
    fv = vv - row
    # scale = circle centred at bottom of the row cell, overlapping upward
    d = np.sqrt(fu ** 2 + (fv * 0.9) ** 2)
    edge = sstep(0.42, 0.55, d)
    cellid = value_noise(res, rows, s)
    n = fbm(res, 8, 4, s + 3)
    base = ramp(0.4 * n + 0.6 * cellid, [(0, "#6C7A72"), (0.6, "#9AA59E"), (1, "#C4CCC4")])
    base = mixc(base, hexc("#3A4640"), edge * 0.7)
    h = 0.4 + 0.5 * (1 - fv) * (1 - edge) + 0.05 * n
    rough = 0.32 + 0.3 * edge
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=1 - edge)


def t_barnacle(res, s):
    f1, f2, cid = voronoi(res, 18, s, 0.9)
    cone = np.clip(1 - f1 / 0.55, 0, 1)
    hole = sstep(0.18, 0.10, f1)
    f1b, _, _ = voronoi(res, 45, s + 2, 0.9)
    small = np.clip(1 - f1b / 0.5, 0, 1)
    h = 0.15 + 0.65 * cone ** 0.7 - 0.5 * hole * cone + 0.2 * small ** 1.2
    algae = sstep(0.5, 0.7, fbm(res, 5, 4, s + 5)) * (1 - cone)
    base = ramp(cid * 0.5 + h * 0.5, [(0, "#6E6A5E"), (0.5, "#B8B2A2"), (1, "#D2CCBC")])
    base = mixc(base, hexc("#2E2A26"), hole * 0.9)
    base = mixc(base, hexc("#3B4A2A"), algae * 0.85)
    rough = 0.82 - 0.4 * algae
    return dict(base=base, height=np.clip(h, 0, 1), rough=rough, metal=np.zeros_like(h), detail=cone)


def _weave(res, freq, s):
    V, U = uvgrid(res)
    wa = 0.5 + 0.5 * np.sin(U * 2 * np.pi * freq)
    wb = 0.5 + 0.5 * np.sin(V * 2 * np.pi * freq)
    checker = (np.floor(U * freq) + np.floor(V * freq)) % 2
    return np.where(checker > 0, wa, wb)


def t_cloth_rotten(res, s):
    weave = _weave(res, 160, s)
    rot = fbm(res, 5, 5, s + 1)
    holes = sstep(0.74, 0.78, fbm(res, 7, 4, s + 2))
    stain = sstep(0.45, 0.8, fbm(res, 3, 4, s + 3))
    mildew = sstep(0.62, 0.8, fbm(res, 10, 4, s + 4))
    base = ramp(rot, [(0, "#6A665E"), (1, "#8E897E")])
    base *= (0.85 + 0.15 * weave)[..., None]
    base = mixc(base, hexc("#4A4032"), stain * 0.55)
    base = mixc(base, hexc("#5C6A4E"), mildew * 0.4)
    base = mixc(base, hexc("#24201E"), holes)
    h = 0.5 + 0.12 * weave - 0.4 * holes + 0.1 * (rot - 0.5)
    rough = 0.9 - 0.25 * stain
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=holes)


def t_wool(res, s):
    V, U = uvgrid(res)
    weave = _weave(res, 200, s)
    tw = 0.5 + 0.5 * np.sin((U + V) * 2 * np.pi * 120)
    fleck_f1, _, fleck_id = voronoi(res, 90, s + 1)
    fleck = sstep(0.18, 0.08, fleck_f1)
    n = fbm(res, 6, 4, s + 2)
    base = ramp(n, [(0, "#706C66"), (1, "#8A867E")])
    base *= (0.85 + 0.1 * weave + 0.05 * tw)[..., None]
    base = mixc(base, np.where((fleck_id > 0.5)[..., None], hexc("#8A4A2B"), hexc("#5C8A7A")), fleck * 0.25)
    wet = sstep(0.55, 0.75, fbm(res, 3, 3, s + 3))
    base = mixc(base, base * 0.7, wet)
    h = 0.5 + 0.1 * weave + 0.05 * tw
    rough = 0.92 - 0.2 * wet
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=wet)


def t_oilskin(res, s):
    folds = fbm(res, 3, 2, s)
    V, U = uvgrid(res)
    warp = fbm(res, 4, 3, s + 1)
    crease = ridged(res, 5, 3, s + 2)
    crease = sstep(0.8, 0.95, crease)
    wear = sstep(0.6, 0.75, folds + 0.2 * fbm(res, 20, 3, s + 3))
    base = ramp(folds, [(0, "#7E7A6E"), (1, "#9C988A")])
    base = mixc(base, base * 0.65, crease)
    base = mixc(base, hexc("#B8B4A4"), wear * 0.3)
    h = 0.5 + 0.3 * (folds - 0.5) - 0.12 * crease
    rough = 0.3 + 0.18 * wear + 0.1 * crease
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=wear)


def t_canvas(res, s):
    weave = _weave(res, 90, s)
    n = fbm(res, 4, 5, s + 1)
    patch = sstep(0.55, 0.85, fbm(res, 3, 3, s + 2))
    base = ramp(n, [(0, "#6E665A"), (1, "#958B78")])
    base *= (0.82 + 0.18 * weave)[..., None]
    base = mixc(base, hexc("#4A4438"), patch * 0.5)
    h = 0.5 + 0.18 * weave + 0.15 * (n - 0.5)
    rough = 0.85 - 0.3 * patch
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=patch)


def t_brass(res, s):
    n = fbm(res, 6, 5, s)
    verd = sstep(0.62, 0.78, fbm(res, 5, 5, s + 1))
    dent = fbm(res, 12, 3, s + 2)
    base = ramp(n, [(0, "#6E5530"), (0.5, "#9A7B45"), (1, "#B89558")])
    base = mixc(base, hexc("#5C8A7A"), verd)
    metal = (verd < 0.5).astype(float)
    h = 0.5 + 0.1 * (dent - 0.5) + 0.1 * verd
    rough = np.where(metal > 0, 0.38 + 0.2 * n, 0.8)
    return dict(base=base, height=h, rough=rough, metal=metal, detail=verd)


def t_iron(res, s):
    rust = sstep(0.42, 0.6, ridged(res, 5, 5, s))
    pits_f1, _, _ = voronoi(res, 60, s + 1)
    pits = sstep(0.15, 0.08, pits_f1) * rust
    n = fbm(res, 10, 4, s + 2)
    base = mixc(ramp(n, [(0, "#34332F"), (1, "#4A4844")]),
                ramp(n, [(0, "#4A2419"), (0.5, "#8A4A2B"), (1, "#B46A3C")]), rust)
    metal = (rust < 0.5).astype(float)
    h = 0.5 + 0.08 * rust - 0.15 * pits
    rough = np.where(metal > 0, 0.4, 0.85)
    return dict(base=base, height=h, rough=rough, metal=metal, detail=rust)


def t_leather(res, s):
    f1, f2, _ = voronoi(res, 70, s)
    grain = sstep(0.0, 0.12, f2 - f1)
    scuff = sstep(0.6, 0.8, fbm(res, 6, 4, s + 1))
    n = fbm(res, 4, 4, s + 2)
    base = ramp(n, [(0, "#2E2218"), (1, "#4A3828")])
    base = mixc(base, hexc("#6E5640"), scuff * 0.5)
    h = 0.5 + 0.08 * grain
    rough = 0.5 + 0.25 * scuff
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=scuff)


def t_chitin(res, s):
    f1, f2, cid = voronoi(res, 6, s, 0.8)
    groove = 1 - sstep(0.0, 0.06, f2 - f1)
    dome = np.clip(1 - f1 / 0.9, 0, 1)
    stri = 0.5 + 0.5 * np.sin(f1 * 60)
    base = ramp(cid, [(0, "#14101A"), (0.5, "#1A1420"), (1, "#262030")])
    base = mixc(base, hexc("#0E0A12"), groove)
    base *= (0.92 + 0.08 * stri)[..., None]
    h = 0.4 + 0.4 * dome ** 0.5 - 0.35 * groove + 0.02 * stri
    rough = 0.15 + 0.3 * groove
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=1 - groove)


def t_bark(res, s):
    V, U = uvgrid(res)
    warp = fbm(res, 4, 3, s) * 0.08
    ridges = value_noise(res, 40, s + 1, fx=40)  # placeholder for shape
    fis = ridged(res, 6, 4, s + 2)
    # vertical fissures: anisotropic noise stretched in V
    an = fbm(res, 2, 5, s + 3, fx=24)
    fiss = sstep(0.55, 0.3, an)
    base = ramp(an + 0.2 * fis, [(0, "#2A231C"), (0.5, "#4A3E32"), (1, "#6E6458")])
    lichen = sstep(0.68, 0.8, fbm(res, 8, 4, s + 4))
    base = mixc(base, hexc("#7E8470"), lichen * 0.5)
    h = 0.3 + 0.6 * (1 - fiss) * an + 0.05 * fis
    rough = 0.85
    return dict(base=base, height=np.clip(h, 0, 1), rough=np.full_like(h, rough),
                metal=np.zeros_like(h), detail=lichen)


def t_straw(res, s):
    an = fbm(res, 2, 5, s, fx=48, gain=0.6)
    an2 = fbm(res, 3, 4, s + 1, fx=96)
    strand = sstep(0.45, 0.7, an2)
    grey = fbm(res, 3, 3, s + 2)
    base = ramp(an, [(0, "#5E5A48"), (0.5, "#9A9478"), (1, "#C0B898")])
    base = mixc(base, hexc("#8C8A84"), sstep(0.4, 0.7, grey) * 0.6)  # Hue-drained grey
    base = mixc(base, base * 0.6, 1 - strand)
    h = 0.3 + 0.5 * strand * an
    rough = 0.8
    glow = sstep(0.7, 0.85, fbm(res, 6, 4, s + 3))  # detail = where stuffing glows Hue
    return dict(base=base, height=h, rough=np.full_like(h, rough), metal=np.zeros_like(h), detail=glow)


def t_fur(res, s):
    an = fbm(res, 4, 5, s, fx=48, gain=0.65)
    clump = fbm(res, 6, 3, s + 1)
    base = ramp(an * 0.6 + clump * 0.4, [(0, "#2E2620"), (0.5, "#5E5448"), (1, "#8A7E6E")])
    mange = sstep(0.68, 0.75, fbm(res, 8, 4, s + 2))
    base = mixc(base, hexc("#9A7A78"), mange * 0.7)
    h = 0.4 + 0.4 * an
    rough = 0.7 - 0.2 * clump
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=mange)


def t_bone_plaster(res, s):
    n = fbm(res, 5, 5, s)
    hair = sstep(0.9, 0.97, ridged(res, 10, 3, s + 1))  # horsehair strands
    f1, f2, _ = voronoi(res, 10, s + 2)
    crack = 1 - sstep(0.0, 0.04, f2 - f1)
    flesh = sstep(0.55, 0.75, fbm(res, 4, 4, s + 3))
    base = ramp(n, [(0, "#A89C88"), (1, "#D0C6B0")])
    base = mixc(base, hexc("#9A6E6E"), flesh * 0.45)
    base = mixc(base, hexc("#3A2C20"), hair * 0.8)
    base = mixc(base, hexc("#6E6458"), crack * 0.6)
    h = 0.5 + 0.15 * (n - 0.5) - 0.2 * crack + 0.05 * hair
    rough = 0.55 + 0.3 * n
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=flesh)


def t_wood(res, s):
    V, U = uvgrid(res)
    warp = fbm(res, 3, 4, s, fx=1) * 3
    rings = 0.5 + 0.5 * np.sin((U * 18 + warp) * 2 * np.pi)
    grain = fbm(res, 2, 5, s + 1, fx=40)
    rot = sstep(0.6, 0.8, fbm(res, 4, 4, s + 2))
    base = ramp(rings * 0.4 + grain * 0.6, [(0, "#2E261E"), (0.5, "#4A3E32"), (1, "#6E5E4A")])
    base = mixc(base, hexc("#3B4A2A"), rot * 0.4)
    h = 0.5 + 0.1 * rings + 0.1 * grain
    rough = 0.75 + 0.1 * rot
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=rot)


def t_paper(res, s):
    n = fbm(res, 3, 6, s)
    fib = fbm(res, 64, 2, s + 1)
    base = ramp(n, [(0, "#5A6070"), (1, "#7A8090")])
    h = 0.5 + 0.03 * fib + 0.05 * n
    rough = np.full_like(h, 0.97)
    return dict(base=base, height=h, rough=rough, metal=np.zeros_like(h), detail=n)


def t_flesh_wrong(res, s):
    n = fbm(res, 5, 5, s)
    rough = fbm(res, 40, 2, s + 1)  # high-frequency roughness variation (ART 4.1)
    vein = sstep(0.85, 0.96, ridged(res, 8, 4, s + 2))
    base = ramp(n, [(0, "#4C3540"), (0.5, "#6B4A55"), (1, "#8A6670")])
    base = mixc(base, hexc("#2B1F33"), vein * 0.6)
    h = 0.5 + 0.2 * (n - 0.5) + 0.1 * vein
    return dict(base=base, height=h, rough=0.2 + 0.7 * rough, metal=np.zeros_like(h), detail=vein)


TEXTURE_SETS = {
    # name: (fn, seed, normal strength, detail-mask meaning, notes)
    "SkinDrowned":  (t_skin_drowned, 11, 2.0, "vein mask (drive M_Hue vein emission)", "mat_skin_drowned; SSS profile DrownedSkin"),
    "SkinAsh":      (t_skin_ash, 12, 4.0, "crack mask (Hue light leaks)", "grey husk / heifer hide / Hue-drained bodies"),
    "Scales":       (t_scales, 13, 3.0, "scale body mask", "fish-scale masks, gutter apron scales"),
    "BarnacleCrust": (t_barnacle, 14, 6.0, "barnacle cone mask", "diver boots, Wreck-Captain, Tide-Brute crust"),
    "ClothRotten":  (t_cloth_rotten, 15, 2.5, "hole mask (alpha-clip candidate)", "tint per garment; rotten vestments, smocks, surplices"),
    "Wool":         (t_wool, 16, 2.0, "wet patch mask", "suits, coats, jerseys; tint per garment"),
    "Oilskin":      (t_oilskin, 17, 2.5, "worn-ridge mask", "mat_oilskin; tint yellow or sea_green"),
    "Canvas":       (t_canvas, 18, 3.0, "patch mask", "diving suit, burlap, aprons"),
    "Brass":        (t_brass, 19, 1.5, "verdigris mask", "diver helmet, lantern, buttons"),
    "Iron":         (t_iron, 20, 2.0, "rust mask", "anchor, wrench, hooks"),
    "Leather":      (t_leather, 21, 1.5, "scuff mask", "boots, belts, gloves"),
    "Chitin":       (t_chitin, 22, 4.0, "plate mask (HDRP iridescence mask)", "mat_chitin_eldritch"),
    "Bark":         (t_bark, 23, 5.0, "lichen mask", "Orchard-Father branches, roots"),
    "Straw":        (t_straw, 24, 4.0, "glow mask (Hue stuffing)", "scarecrow stuffing"),
    "FurRat":       (t_fur, 25, 3.0, "mange mask", "wall rats"),
    "BonePlaster":  (t_bone_plaster, 26, 3.0, "gnawed-flesh mask", "lath-crawler bone, plaster, horsehair"),
    "Wood":         (t_wood, 27, 2.5, "rot mask", "lath strips, gaff/crozier poles, crate lid, cradle"),
    "PaperMatte":   (t_paper, 28, 1.0, "unused", "Angle-Whelp folded planes (fully matte)"),
    "FleshWrong":   (t_flesh_wrong, 29, 2.5, "vein mask", "mat_flesh_wrong; Crane P2/P3 membranes"),
}


# ----------------------------------------------------------------------------- packing
def normal_from_height(h, strength):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    res = h.shape[0]
    k = strength * res / 256.0
    n = np.stack([-dx * k, -dy * k, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def ao_from_height(h, res):
    r = max(2, res // 128)
    b = blur(h, r)
    ao = 1 - np.clip((b - h) * 3.0, 0, 0.6)
    return ao


def save_png(arr, path, srgb):
    import bpy
    hgt, wid = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((hgt, wid, 1))], -1)
    name = os.path.basename(path)
    img = bpy.data.images.new(name, wid, hgt, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    img.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def build_set(name, res=1024, out_dir=OUT_DIR):
    fn, seed, nstr, _, _ = TEXTURE_SETS[name]
    d = fn(res, seed)
    h = np.clip(d["height"], 0, 1)
    base = np.clip(d["base"], 30 / 255, 240 / 255)  # PBR-valid albedo (ART 1)
    nrm = normal_from_height(h, nstr)
    ao = ao_from_height(h, res)
    rough = np.broadcast_to(d["rough"], h.shape)
    mask = np.stack([np.broadcast_to(d["metal"], h.shape), ao,
                     np.clip(d["detail"], 0, 1), 1 - np.clip(rough, 0, 1)], -1)
    os.makedirs(out_dir, exist_ok=True)
    pre = os.path.join(out_dir, f"T_Cr_{name}")
    save_png(base, pre + "_BaseColor.png", True)
    save_png(nrm, pre + "_Normal.png", False)
    save_png(mask, pre + "_MaskMap.png", False)
    return pre


def tex_paths(name):
    pre = os.path.join(OUT_DIR, f"T_Cr_{name}")
    return {k: pre + f"_{k}.png" for k in ("BaseColor", "Normal", "MaskMap")}


def main(argv):
    res = 1024
    names = []
    i = 0
    while i < len(argv):
        if argv[i] == "--res":
            res = int(argv[i + 1]); i += 2
        else:
            names.append(argv[i]); i += 1
    for n in names or list(TEXTURE_SETS):
        print("texture", n, build_set(n, res))


if __name__ == "__main__":
    main(sys.argv[1:])
