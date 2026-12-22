"""characters.py - recipes for the 3 player classes, 6 hub NPC variants and the
shared humanoid bases.  Colours come from ART_DIRECTION 1.1 / 6 (muted, no
pure black or white)."""
import numpy as np

import garments as G
import materials as M
from sdf import Model, Sphere, Ellipsoid, RoundCone, Box, Torus, Plane, Offset, cut, Capsule


def mat(cid, part, family, hex_, **kw):
    name = f"M_{cid}_{part}"
    M.make(name, family, hex_, **kw)
    return name


# ------------------------------------------------------------------ helpers
def spectacles(ctx, m_metal):
    H, hs = ctx.H, ctx.hs
    m = Model("Spectacles")
    for sx in (1, -1):
        m.add(Torus(H(sx * 0.033, -0.106, 0.092), 0.017 * hs, 0.0022, rot=(90, 0, 0)))
        m.add(Capsule(H(sx * 0.050, -0.104, 0.095), H(sx * 0.074, -0.04, 0.098), 0.0018))
    m.add(Capsule(H(-0.016, -0.108, 0.097), H(0.016, -0.108, 0.097), 0.0018))
    return G.Garment("Spectacles", [(m, m_metal, 0.0012)], tris=500, weights=("rigid", "Head"), smooth=0)


def moustache(ctx, m_hair):
    H, hs = ctx.H, ctx.hs
    m = Model("Moustache")
    m.add(RoundCone(H(-0.026, -0.098, 0.050), H(0.026, -0.098, 0.050), 0.0065 * hs, 0.0065 * hs, squash=((0, 1, 0), 0.6)))
    m.add(Sphere(H(0, -0.101, 0.054), 0.009 * hs), 0.006)
    return G.Garment("Moustache", [(m, m_hair, 0.002)], tris=200, weights=("rigid", "Head"), smooth=1)


def tie(ctx, m_tie):
    s = ctx.s
    nz = ctx.z("neck")
    cy = ctx.section(nz - 0.12)[1] - ctx.section(nz - 0.12)[3]
    m = Model("Tie")
    m.add(RoundCone(np.array([0, cy - 0.03 * s, nz - 0.02 * s]), np.array([0, cy - 0.022 * s, nz - 0.36 * s]), 0.012 * s, 0.022 * s, squash=((0, 1, 0), 0.25)))
    return G.Garment("Tie", [(m, m_tie, 0.0025)], tris=200, weights=("transfer",), smooth=1)


def tome(ctx, cid, side="L"):
    """Large chained tome hanging at the hip (Scholar signature)."""
    s = ctx.s
    sx = 1 if side == "L" else -1
    m_cover = mat(cid, "TomeCover", "Leather", "#4A2E22", smoothness=0.35)
    m_pages = mat(cid, "TomePages", "Paper", "#C9BCA0")
    m_brass = mat(cid, "TomeBrass", "Metal", "#9A7B45", smoothness=0.55)
    m_glyph = mat(cid, "TomeGlyph", "Metal", "#5C8A7A", smoothness=0.6, metallic=0.0, emission_hex="#C6FF3A", emission_strength=6.0)
    hip = ctx.P("hip_joint", side)
    cx, cy, rx, ry = ctx.section(ctx.z("hips"))
    c = np.array([sx * (rx + 0.075 * s), cy - 0.01 * s, ctx.z("hips") - 0.16 * s])
    rot = (0, sx * 8, sx * -28)
    cover = Model("cover").add(Box(c, np.array([0.035, 0.12, 0.155]) * s, rot=rot, round=0.008 * s))
    cover.sub(Box(c + np.array([0, -0.01, 0]) * s + np.array([sx * 0.0, 0, 0]), np.array([0.026, 0.118, 0.15]) * s, rot=rot, round=0.004 * s))
    # spine ridges
    for dz in (-0.09, -0.03, 0.03, 0.09):
        cover.add(Capsule(c + np.array([-0.032 * sx, 0.117, dz]) * s + np.array([0, 0, 0]), c + np.array([0.032 * sx, 0.117, dz]) * s, 0.006 * s), 0.004)
    pages = Model("pages").add(Box(c + np.array([0, -0.006, 0]) * s, np.array([0.027, 0.112, 0.148]) * s, rot=rot, round=0.003 * s))
    brass = Model("brass")
    for dy in (-0.115, 0.115):
        for dz in (-0.15, 0.15):
            brass.add(Box(c + np.array([0, dy, dz]) * s, np.array([0.038, 0.018, 0.018]) * s, rot=rot, round=0.004 * s))
    brass.add(Box(c + np.array([0, -0.122, 0]) * s, np.array([0.04, 0.006, 0.022]) * s, rot=rot, round=0.002 * s))  # clasp
    glyph = Model("glyph").add(Ellipsoid(c + np.array([sx * 0.037, 0.0, 0.02]) * s, np.array([0.004, 0.035, 0.035]) * s))
    glyph.sub(Ellipsoid(c + np.array([sx * 0.037, 0.0, 0.02]) * s, np.array([0.01, 0.024, 0.024]) * s))
    glyph.add(Ellipsoid(c + np.array([sx * 0.037, 0.0, 0.02]) * s, np.array([0.004, 0.006, 0.03]) * s))
    # chain from the belt to the top corner
    belt_pt = np.array([sx * (rx + 0.03 * s), cy - 0.06 * s, ctx.z("hips") + 0.06 * s])
    top = c + np.array([0, -0.10, 0.16]) * s
    chain = G.chain_links([belt_pt, belt_pt + np.array([sx * 0.03, 0, -0.04]) * s, top], 0.016 * s, 0.003 * s)
    chain2 = G.chain_links([np.array([sx * (rx + 0.03 * s), cy + 0.06 * s, ctx.z("hips") + 0.06 * s]), c + np.array([0, 0.10, 0.16]) * s], 0.016 * s, 0.003 * s)
    brass.add(chain)
    brass.add(chain2)
    return G.Garment("Tome", [(cover, m_cover, 0.003), (pages, m_pages, 0.003), (brass, m_brass, 0.002), (glyph, m_glyph, 0.0015)],
                     tris=3200, weights=("rigid", "Hips"), symmetric=False, smooth=1)


# ------------------------------------------------------------------ players
def occult_scholar(ctx, cid):
    s = ctx.s
    coat = mat(cid, "Coat", "Wool", "#3A3630")
    shirt = mat(cid, "Shirt", "Linen", "#C9BFA8")
    vest = mat(cid, "Waistcoat", "Tweed", "#4C4A52")
    trous = mat(cid, "Trousers", "Wool", "#2E2B27")
    boots = mat(cid, "Boots", "Leather", "#3A2C20")
    scarf = mat(cid, "Scarf", "Knit", "#5A2E24")
    hair = mat(cid, "Hair", "Hair", "#3A2A20")
    belt = mat(cid, "Belt", "Leather", "#2E241C")
    brass = mat(cid, "Brass", "Metal", "#9A7B45", smoothness=0.55)
    return [
        G.trousers(ctx, trous, offset=0.010, tris=2200),
        G.shirt(ctx, shirt, offset=0.007, tris=2200, neck_lift=0.025, front_drop=0.0),
        G.vest(ctx, vest, offset=0.014, tris=1500, v_depth=0.09),
        G.boots(ctx, boots, top=ctx.z("knee") - 0.06 * s, tris=1800, heel=0.025),
        G.coat(ctx, coat, offset=0.026, hem_z=0.20 * s, flare=0.07, open_front=0.045, collar=0.075, lapels=False,
               tris=9000, slit_from=ctx.z("hips") + 0.02),
        G.belt(ctx, belt, z=ctx.z("hips") + 0.05 * s, offset=0.038, buckle_mat=brass, tris=800),
        G.scarf(ctx, scarf, tail_side=1, tail_len=0.55, tris=1600),
        G.hair(ctx, hair, "bun_high", tris=1500),
        spectacles(ctx, brass),
        tome(ctx, cid, "L"),
    ]


SPECS = [
    dict(id="occult_scholar", name="Occult Scholar", kind="player", variant="female", height=1.78, build=1.0,
         skin="#C29A82", body_tris=14000, recipe=occult_scholar, folder="occult_scholar",
         notes="Spire silhouette: high bun, raised collar, narrow ankle-length coat, chained tome at left hip."),
]


def leg_outer(ctx, z, side):
    v = ctx.body_verts
    sx = 1 if side == "L" else -1
    sel = v[(np.abs(v[:, 2] - z) < 0.012) & (v[:, 0] * sx > 0.02) & (np.abs(v[:, 0]) < 0.3)]
    return float(np.max(np.abs(sel[:, 0]))), float(sel[:, 1].mean())


def holster(ctx, cid, side, top_z, length=0.20, bone=None, name=None):
    s = ctx.s
    sx = 1 if side == "L" else -1
    xo, yc = leg_outer(ctx, top_z - 0.06 * s, side)
    m_l = mat(cid, "Holster", "Leather", "#4A3426", smoothness=0.4)
    m_w = mat(cid, "GunGrip", "Wood", "#5A3A24")
    m_s = mat(cid, "GunSteel", "Metal", "#4A4A4E", smoothness=0.6)
    top = np.array([sx * (xo + 0.018 * s), yc - 0.03, top_z])
    bot = top + np.array([sx * -0.004, 0.025, -length]) * s
    h = Model("holster").add(RoundCone(top, bot, 0.030 * s, 0.020 * s, squash=((1, 0, 0), 0.55)))
    h.add(Box(top + np.array([sx * -0.012, 0.0, 0.03]) * s, np.array([0.006, 0.02, 0.05]) * s), 0.004)  # belt loop
    grip = Model("grip").add(RoundCone(top + np.array([0, -0.01, 0.0]) * s, top + np.array([0, 0.035, 0.075]) * s, 0.013 * s, 0.015 * s, squash=((1, 0, 0), 0.7)))
    hammer = Model("frame").add(RoundCone(top + np.array([0, -0.03, -0.005]) * s, top + np.array([0, -0.022, 0.035]) * s, 0.010 * s, 0.009 * s))
    parts = [(h, m_l, 0.003), (grip, m_w, 0.0025), (hammer, m_s, 0.0025)]
    return G.Garment(name or f"Holster{side}", parts, tris=900, weights=("rigid", bone or "Hips"), symmetric=False, smooth=1)


def cigarette(ctx, cid):
    H, hs = ctx.H, ctx.hs
    m_p = mat(cid, "Cigarette", "Paper", "#D8CDB4")
    m_e = mat(cid, "Ember", "Paper", "#6B3A2A", emission_hex="#C8502A", emission_strength=4.0)
    a, b = H(0.012, -0.098, 0.036), H(0.026, -0.150, 0.028)
    c = Model("cig").add(Capsule(a, b, 0.0035))
    e = Model("ember").add(Sphere(b + (b - a) / np.linalg.norm(b - a) * 0.002, 0.0042))
    return G.Garment("Cigarette", [(c, m_p, 0.001), (e, m_e, 0.001)], tris=120, weights=("rigid", "Head"), symmetric=False, smooth=0)


def back_gun(ctx, cid, gun_fn, angle=40.0, lift=0.0):
    """A long gun slung diagonally across the back (barrel up over the right shoulder)."""
    import math
    s = ctx.s
    a = math.radians(angle)
    d = np.array([-math.sin(a), 0.0, math.cos(a)])
    xw = np.array([0.0, 1.0, 0.0])
    zw = np.cross(xw, d)
    R = np.stack([xw, d, zw], 1)
    uc = ctx.P("upper_chest")
    v = ctx.body_verts
    back_y = float(np.max(v[(np.abs(v[:, 2] - uc[2]) < 0.02) & (np.abs(v[:, 0]) < 0.1)][:, 1]))
    C = np.array([0.0, back_y + 0.075 * s, uc[2] - 0.08 * s + lift])
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = C - R @ np.array([0.0, 0.08, 0.03])
    return G.Garment("BackGun", [], tris=0, weights=("rigid", "UpperChest"), symmetric=False, mesh_fn=gun_fn, xform=M)


def gunfighter(ctx, cid):
    import weapons
    s = ctx.s
    coat = mat(cid, "Duster", "Canvas", "#6E5640")
    shirt = mat(cid, "Shirt", "Linen", "#B49C7A")
    vest = mat(cid, "Waistcoat", "Wool", "#3A3630")
    trous = mat(cid, "Trousers", "Wool", "#463E36")
    boots = mat(cid, "Boots", "Leather", "#3A2C20")
    hat = mat(cid, "Hat", "Felt", "#2E2A26")
    band = mat(cid, "HatBand", "Leather", "#3A2C20")
    hair = mat(cid, "Hair", "Hair", "#4A3A2C")
    belt = mat(cid, "Belt", "Leather", "#3A2C20")
    brass = mat(cid, "Brass", "Metal", "#9A7B45", smoothness=0.55)
    sling = mat(cid, "Sling", "Leather", "#4A3426")
    hz = ctx.z("hips")
    return [
        G.trousers(ctx, trous, offset=0.010, tris=2200),
        G.shirt(ctx, shirt, offset=0.007, tris=2000, neck_lift=0.02, front_drop=0.01),
        G.vest(ctx, vest, offset=0.014, tris=1500, v_depth=0.10),
        G.boots(ctx, boots, top=ctx.z("knee") - 0.10 * s, tris=1800, heel=0.03),
        G.coat(ctx, coat, offset=0.028, hem_z=0.30 * s, flare=0.16, open_front=0.085, collar=0.05, lapels=False,
               tris=9000, cape=0.17, shoulder_pad=0.012, slit_from=hz + 0.10, reveal="R"),
        G.belt(ctx, belt, z=hz + 0.03 * s, offset=0.034, buckle_mat=brass, tris=700),
        holster(ctx, cid, "R", hz - 0.13 * s, bone="RightUpperLeg", name="HolsterLow"),
        holster(ctx, cid, "L", hz + 0.02 * s, length=0.17, bone="Hips", name="HolsterHigh"),
        G.strap(ctx, sling, from_shoulder="R", offset=0.045, tris=700, name="Sling"),
        back_gun(ctx, cid, weapons.tommy_gun, angle=38.0),
        G.hat_brimmed(ctx, hat, brim=0.178, crown_h=0.118, crown_r=0.086, band_mat=band, tilt=6.0, tris=1800),
        G.hair(ctx, hair, "short", tris=700, max_z=0.11),
        cigarette(ctx, cid),
    ]


def turtleneck(ctx, m_knit):
    s = ctx.s
    nz = ctx.z("neck")
    nr = ctx.lm.r(ctx.lm.base["neck_r"])
    m = Model("roll")
    m.add(Torus(np.array([0, 0.01, nz + 0.005 * s]), nr + 0.020 * s, 0.024 * s, sy=1.08), 0.0)
    m.add(Torus(np.array([0, 0.008, nz + 0.038 * s]), nr + 0.012 * s, 0.018 * s, sy=1.08), 0.015 * s)
    m.sub(Offset(ctx.body, 0.003))
    return G.Garment("Collar", [(m, m_knit, 0.003)], tris=1200, weights=("transfer",), smooth=1)


def zealot(ctx, cid):
    s = ctx.s
    knit = mat(cid, "Sweater", "Knit", "#2E3640")
    trous = mat(cid, "Trousers", "Canvas", "#3A3630")
    boots = mat(cid, "Boots", "Leather", "#2E241C")
    wraps = mat(cid, "Bandages", "Bandage", "#C9BFA8")
    cap = mat(cid, "Cap", "Knit", "#4C4A52")
    chain = mat(cid, "Chain", "Metal", "#8A4A2B", smoothness=0.25, metallic=0.0)
    brass = mat(cid, "Reliquary", "Metal", "#9A7B45", smoothness=0.5)
    glass = mat(cid, "RelicGlass", "Metal", "#5C8A7A", smoothness=0.8, metallic=0.0, emission_hex="#E8A14A", emission_strength=3.0)
    belt = mat(cid, "Belt", "Leather", "#3A2C20")
    hair = mat(cid, "Stubble", "Hair", "#3A3028")
    # chain round the right fist + dangling reliquary
    hp = ctx.lm.hand_points("R")
    w = ctx.P("wrist", "R")
    ch = Model("chain")
    for i in range(10):
        t = i / 10.0
        ang = t * 2 * np.pi * 2.2
        x = w[0] - (0.02 + t * 0.07) * s
        c = np.array([x, np.cos(ang) * 0.055 * s, w[2] + np.sin(ang) * 0.042 * s])
        ch.add(Torus(c, 0.010 * s, 0.0035 * s, rot=(90 if i % 2 else 0, 90 + 25 * np.sin(ang), 0), sy=0.62))
    tail = G.chain_links([w + np.array([-0.06, 0.02, -0.04]) * s, w + np.array([-0.05, 0.03, -0.16]) * s], 0.02 * s, 0.0035 * s)
    ch.add(tail)
    rel = Model("reliquary").add(Box(w + np.array([-0.05, 0.03, -0.22]) * s, np.array([0.032, 0.022, 0.045]) * s, round=0.005 * s))
    rel.add(Box(w + np.array([-0.05, 0.03, -0.27]) * s, np.array([0.016, 0.016, 0.01]) * s, round=0.003 * s), 0.003)
    rel.add(Torus(w + np.array([-0.05, 0.03, -0.17]) * s, 0.012 * s, 0.004 * s, rot=(90, 0, 0)), 0.002)
    gl = Model("glass").add(Ellipsoid(w + np.array([-0.05, 0.006, -0.22]) * s, np.array([0.018, 0.008, 0.028]) * s))
    relic = G.Garment("ChainRelic", [(ch, chain, 0.0018), (rel, brass, 0.0025), (gl, glass, 0.0015)], tris=2400,
                      weights=("rigid", "RightHand"), symmetric=False, smooth=1)
    return [
        G.trousers(ctx, trous, offset=0.014, tris=3200, baggy=0.012),
        G.shirt(ctx, knit, offset=0.016, tris=5000, neck_lift=0.055, front_drop=0.0, name="Sweater", sleeves="elbow"),
        turtleneck(ctx, knit),
        G.boots(ctx, boots, top=ctx.z("knee") - 0.20 * s, tris=2000, heel=0.02, offset=0.016),
        G.bandages(ctx, wraps, bulk=0.026, tris=5000),
        G.belt(ctx, belt, z=ctx.z("hips") + 0.04 * s, offset=0.034, tris=600),
        relic,
        G.cap_knit(ctx, cap, tris=1400),
        G.hair(ctx, hair, "crop", tris=500, max_z=0.12),
    ]


# ------------------------------------------------------------------ NPCs
def delphine_rook(ctx, cid):
    s = ctx.s
    dress = mat(cid, "Dress", "Wool", "#33302E")
    blouse = mat(cid, "Blouse", "Linen", "#7A7266")
    cardi = mat(cid, "Cardigan", "Knit", "#3E5F57")
    shoes = mat(cid, "Shoes", "Leather", "#2E241C")
    hair = mat(cid, "Hair", "Hair", "#8A8580")
    keys = mat(cid, "Keys", "Metal", "#9A7B45", smoothness=0.5)
    belt = mat(cid, "Belt", "Leather", "#2E241C")
    hz = ctx.z("hips")
    key_ring = Model("keys")
    xo = ctx.section(hz)[2] + 0.04 * s
    key_ring.add(Torus(np.array([xo, -0.02, hz - 0.02]), 0.022 * s, 0.003 * s, rot=(0, 90, 0)))
    for i in range(4):
        a = -0.6 + i * 0.4
        p = np.array([xo + 0.004, -0.02 + np.sin(a) * 0.02, hz - 0.045 - np.cos(a) * 0.02])
        key_ring.add(Capsule(p, p + np.array([0, np.sin(a) * 0.01, -0.045]) * s, 0.003 * s))
    return [
        G.shirt(ctx, blouse, offset=0.007, tris=1800, neck_lift=0.04, front_drop=0.0, name="Blouse"),
        G.skirt(ctx, dress, hem_z=0.17 * s, flare=0.07, tris=2600, name="Dress"),
        G.coat(ctx, cardi, offset=0.020, hem_z=hz - 0.17 * s, flare=0.03, open_front=0.03, collar=0.0, lapels=False,
               tris=4200, name="Cardigan", back_vent=False, v_bottom=ctx.z("upper_chest") - 0.03 * s),
        G.belt(ctx, belt, z=hz + 0.03 * s, offset=0.03, tris=500),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.07 * s, tris=1000, heel=0.035, name="Shoes"),
        G.hair(ctx, hair, "bun", tris=1500),
        G.Garment("Keys", [(key_ring, keys, 0.0015)], tris=500, weights=("rigid", "Hips"), symmetric=False, smooth=0),
        spectacles(ctx, keys),
    ]


def ozias_pell(ctx, cid):
    s = ctx.s
    shirt = mat(cid, "Shirt", "Linen", "#C9BFA8")
    vest = mat(cid, "Waistcoat", "Tweed", "#5B4B3A")
    apr = mat(cid, "Apron", "Canvas", "#B49C7A")
    trous = mat(cid, "Trousers", "Wool", "#3A3630")
    shoes = mat(cid, "Boots", "Leather", "#3A2C20")
    cap = mat(cid, "Cap", "Tweed", "#6E5640")
    hair = mat(cid, "Hair", "Hair", "#4A3A2C")
    garter = mat(cid, "Armbands", "Leather", "#4A2419")
    sleeves = Model("armbands")
    for side in "LR":
        sh, el = ctx.P("shoulder", side), ctx.P("elbow", side)
        c = sh + (el - sh) * 0.55
        sleeves.add(Torus(c, 0.05 * s * ctx.lm.build, 0.006 * s, rot=(0, 90, 0)))
    return [
        G.trousers(ctx, trous, offset=0.012, tris=2000),
        G.shirt(ctx, shirt, offset=0.010, tris=2200, neck_lift=0.02, front_drop=0.01, sleeves="elbow"),
        G.vest(ctx, vest, offset=0.018, tris=1500, v_depth=0.06),
        G.apron(ctx, apr, hem_z=ctx.z("knee") - 0.06 * s, bib=False, tris=1000),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.09 * s, tris=1000, heel=0.02),
        G.flat_cap(ctx, cap, tris=1200),
        G.hair(ctx, hair, "short", tris=600, max_z=0.12),
        moustache(ctx, hair),
        G.Garment("Armbands", [(sleeves, garter, 0.002)], tris=300, weights=("transfer",), smooth=0),
    ]


def ruth_ingersoll(ctx, cid):
    s = ctx.s
    coat = mat(cid, "Coat", "Wool", "#4E5B63")
    collar = mat(cid, "Collar", "Felt", "#3A3630")
    stock = mat(cid, "Stockings", "Linen", "#6E5A4C", smoothness=0.3)
    shoes = mat(cid, "Shoes", "Leather", "#2E241C")
    hat = mat(cid, "Hat", "Felt", "#2B2A2E")
    band = mat(cid, "HatBand", "Felt", "#4C3557")
    hair = mat(cid, "Hair", "Hair", "#2E2520")
    belt = mat(cid, "Belt", "Leather", "#2E2B27")
    case = mat(cid, "Satchel", "Leather", "#3A2C20")
    hz = ctx.z("hips")
    return [
        G.trousers(ctx, stock, offset=0.002, top=ctx.z("knee") + 0.05 * s, tris=1000, name="Stockings"),
        G.coat(ctx, coat, offset=0.024, hem_z=0.36 * s, flare=0.07, open_front=0.0, collar=0.07, lapels=False,
               tris=7000, collar_mat=collar, back_vent=True),
        G.belt(ctx, belt, z=hz + 0.10 * s, offset=0.05, tris=600),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.05 * s, tris=900, heel=0.04, name="Shoes"),
        G.cloche(ctx, hat, band_mat=band, tris=1400),
        G.hair(ctx, hair, "bob", tris=1000, max_z=0.115),
        G.strap(ctx, case, from_shoulder="L", offset=0.04, tris=500, name="Strap"),
        satchel(ctx, cid, case, side="R"),
    ]


def satchel(ctx, cid, m_leather, side="R", name="Satchel"):
    s = ctx.s
    sx = 1 if side == "L" else -1
    hz = ctx.z("hips")
    cx, cy, rx, ry = ctx.section(hz)
    c = np.array([sx * (rx + 0.05 * s), cy - 0.01, hz - 0.03 * s])
    m = Model("satchel").add(Box(c, np.array([0.04, 0.13, 0.10]) * s, rot=(0, 0, sx * -15), round=0.015 * s))
    m.add(Box(c + np.array([sx * 0.035, -0.0, 0.03]) * s, np.array([0.012, 0.125, 0.075]) * s, rot=(0, 0, sx * -15), round=0.01 * s), 0.004)
    return G.Garment(name, [(m, m_leather, 0.003)], tris=600, weights=("rigid", "Hips"), symmetric=False, smooth=1)


def adelaide_voss(ctx, cid):
    s = ctx.s
    jacket = mat(cid, "Jacket", "Tweed", "#5B4B3A")
    skirt_m = mat(cid, "Skirt", "Canvas", "#7A6A52")
    blouse = mat(cid, "Blouse", "Linen", "#C9BFA8")
    boots = mat(cid, "Boots", "Leather", "#3A2C20")
    hat = mat(cid, "Hat", "Felt", "#6E5640")
    band = mat(cid, "HatBand", "Leather", "#3A2C20")
    hair = mat(cid, "Hair", "Hair", "#6E6258")
    belt = mat(cid, "Belt", "Leather", "#3A2C20")
    brass = mat(cid, "Brass", "Metal", "#9A7B45", smoothness=0.55)
    bag = mat(cid, "Satchel", "Leather", "#4A3426")
    hz = ctx.z("hips")
    return [
        G.shirt(ctx, blouse, offset=0.007, tris=1600, neck_lift=0.03, front_drop=0.0, name="Blouse"),
        G.skirt(ctx, skirt_m, hem_z=0.26 * s, flare=0.08, tris=2400),
        G.boots(ctx, boots, top=ctx.z("knee") - 0.08 * s, tris=1600, heel=0.025),
        G.coat(ctx, jacket, offset=0.022, hem_z=hz - 0.16 * s, flare=0.02, open_front=0.03, collar=0.03, lapels=False,
               tris=5000, name="Jacket", back_vent=False),
        G.belt(ctx, belt, z=hz + 0.03 * s, offset=0.034, buckle_mat=brass, tris=600),
        G.hat_brimmed(ctx, hat, brim=0.16, crown_h=0.095, crown_r=0.084, band_mat=band, pinch=False, brim_down=0.035, tris=1500),
        G.hair(ctx, hair, "bun_low", tris=1100, max_z=0.115),
        spectacles(ctx, brass),
        G.strap(ctx, bag, from_shoulder="R", offset=0.038, tris=500, name="Strap"),
        satchel(ctx, cid, bag, side="L"),
    ]


def dutch_calloway(ctx, cid):
    s = ctx.s
    suit = mat(cid, "Suit", "Wool", "#2E2F33")
    shirt = mat(cid, "Shirt", "Linen", "#C9BFA8")
    tie_m = mat(cid, "Tie", "Linen", "#4A2419", smoothness=0.35)
    shoes = mat(cid, "Shoes", "Leather", "#26201C", smoothness=0.5)
    hat = mat(cid, "Hat", "Felt", "#3A3836")
    band = mat(cid, "HatBand", "Felt", "#262422")
    hair = mat(cid, "Hair", "Hair", "#2A221C")
    hz = ctx.z("hips")
    return [
        G.trousers(ctx, suit, offset=0.012, tris=2000),
        G.shirt(ctx, shirt, offset=0.007, tris=1600, neck_lift=0.025, front_drop=0.01),
        tie(ctx, tie_m),
        G.coat(ctx, suit, offset=0.022, hem_z=hz - 0.18 * s, flare=0.0, open_front=0.03, collar=0.025, lapels=False,
               tris=5500, name="Jacket", back_vent=True, shoulder_pad=0.008),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.04 * s, tris=900, heel=0.02, name="Shoes"),
        G.hat_brimmed(ctx, hat, brim=0.155, crown_h=0.11, crown_r=0.084, band_mat=band, tilt=-3.0, tris=1500),
        G.hair(ctx, hair, "short", tris=600, max_z=0.115),
    ]


def townsfolk_male(ctx, cid):
    s = ctx.s
    slick = mat(cid, "Slicker", "Oilskin", "#B48A2E")
    knit = mat(cid, "Sweater", "Knit", "#4C4A52")
    trous = mat(cid, "Trousers", "Wool", "#3A3630")
    boots = mat(cid, "Boots", "Oilskin", "#26272A")
    hair = mat(cid, "Hair", "Hair", "#5A4A3A")
    return [
        G.trousers(ctx, trous, offset=0.012, tris=1200),
        G.shirt(ctx, knit, offset=0.012, tris=1400, neck_lift=0.04, front_drop=0.0, name="Sweater"),
        G.coat(ctx, slick, offset=0.026, hem_z=ctx.z("knee") - 0.02 * s, flare=0.08, open_front=0.0, collar=0.04, lapels=False,
               tris=3500, name="Slicker", back_vent=False),
        G.boots(ctx, boots, top=ctx.z("knee") - 0.04 * s, tris=1000, offset=0.016),
        G.souwester(ctx, slick, tris=900),
        G.hair(ctx, hair, "short", tris=400, max_z=0.10),
    ]


def townsfolk_female(ctx, cid):
    s = ctx.s
    dress = mat(cid, "Dress", "Wool", "#5B4B3A")
    cardi = mat(cid, "Cardigan", "Knit", "#4C4A52")
    apr = mat(cid, "Apron", "Linen", "#C9BFA8")
    scarf_m = mat(cid, "Headscarf", "Linen", "#7E9C8E")
    shoes = mat(cid, "Shoes", "Leather", "#3A2C20")
    hz = ctx.z("hips")
    H, hs = ctx.H, ctx.hs
    head = Model("h").add(Ellipsoid(H(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * hs))
    kerchief = Model("kerchief").add(Offset(head, 0.014 * hs))
    kerchief.inter(cut(H(0, -0.09, 0.14), (0, -0.55, -0.83)))
    kerchief.add(Ellipsoid(H(0, 0.085, 0.03), np.array([0.03, 0.03, 0.04]) * hs), 0.02 * hs)  # knot at nape
    return [
        G.skirt(ctx, dress, hem_z=0.25 * s, flare=0.08, tris=1600, name="Dress"),
        G.shirt(ctx, dress, offset=0.008, tris=1000, neck_lift=0.02, front_drop=0.02, name="Bodice"),
        G.shawl(ctx, cardi, offset=0.03, drop=0.20, tris=1800),
        G.apron(ctx, apr, hem_z=0.42 * s, bib=True, tris=900),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.06 * s, tris=700, heel=0.025, name="Shoes"),
        G.Garment("Headscarf", [(kerchief, scarf_m, 0.003)], tris=800, weights=("rigid", "Head"), covers=0.02),
    ]



def amos_tilley(ctx, cid):
    s = ctx.s
    navy = mat(cid, "Uniform", "Wool", "#2C3440")
    shirt = mat(cid, "Shirt", "Linen", "#B9B09A")
    tie_m = mat(cid, "Tie", "Linen", "#1E2024", smoothness=0.3)
    boots = mat(cid, "Boots", "Leather", "#26201C", smoothness=0.45)
    belt = mat(cid, "Belt", "Leather", "#2E241C")
    brass = mat(cid, "Brass", "Metal", "#9A7B45", smoothness=0.55)
    hair = mat(cid, "Hair", "Hair", "#8A857C")
    hz = ctx.z("hips")
    return [
        G.trousers(ctx, navy, offset=0.012, tris=2000),
        G.shirt(ctx, shirt, offset=0.007, tris=1600, neck_lift=0.025, front_drop=0.01),
        tie(ctx, tie_m),
        G.coat(ctx, navy, offset=0.022, hem_z=hz - 0.14 * s, flare=0.0, open_front=0.02, collar=0.03, lapels=False,
               tris=5000, name="Jacket", back_vent=False),
        G.belt(ctx, belt, z=hz + 0.06 * s, offset=0.034, buckle_mat=brass, tris=600),
        G.boots(ctx, boots, top=ctx.z("ankle") + 0.08 * s, tris=1000, heel=0.02),
        G.flat_cap(ctx, navy, tris=1200),
        G.hair(ctx, hair, "short", tris=600, max_z=0.12),
        moustache(ctx, hair),
    ]


def constance_wainwright(ctx, cid):
    s = ctx.s
    jacket = mat(cid, "Jacket", "Wool", "#3E5F57")
    skirt_m = mat(cid, "Skirt", "Wool", "#2F3A38")
    blouse = mat(cid, "Blouse", "Linen", "#D8CDB4")
    stock = mat(cid, "Stockings", "Linen", "#6E5A4C", smoothness=0.3)
    shoes = mat(cid, "Shoes", "Leather", "#2E241C", smoothness=0.5)
    hair = mat(cid, "Hair", "Hair", "#8A8378")
    brass = mat(cid, "Brass", "Metal", "#B08D4A", smoothness=0.55)
    hz = ctx.z("hips")
    return [
        G.shirt(ctx, blouse, offset=0.007, tris=1600, neck_lift=0.03, front_drop=0.0, name="Blouse"),
        G.trousers(ctx, stock, offset=0.002, top=ctx.z("knee") + 0.05 * s, tris=1000, name="Stockings"),
        G.skirt(ctx, skirt_m, hem_z=0.30 * s, flare=0.04, tris=2400),
        G.coat(ctx, jacket, offset=0.020, hem_z=hz - 0.10 * s, flare=0.02, open_front=0.03, collar=0.025, lapels=False,
               tris=5000, name="Jacket", back_vent=False),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.04 * s, tris=900, heel=0.04, name="Shoes"),
        G.hair(ctx, hair, "bun_low", tris=1100),
        spectacles(ctx, brass),
    ]


def silas_penhallow(ctx, cid):
    s = ctx.s
    shirt = mat(cid, "Shirt", "Linen", "#C9BFA8")
    vest = mat(cid, "Waistcoat", "Tweed", "#6A2F28")
    trous = mat(cid, "Trousers", "Wool", "#4A4438")
    tie_m = mat(cid, "Tie", "Linen", "#B08D4A", smoothness=0.35)
    shoes = mat(cid, "Shoes", "Leather", "#3A2C20", smoothness=0.45)
    hair = mat(cid, "Hair", "Hair", "#3A2A1E")
    return [
        G.trousers(ctx, trous, offset=0.012, tris=2000),
        G.shirt(ctx, shirt, offset=0.010, tris=2200, neck_lift=0.02, front_drop=0.01),
        tie(ctx, tie_m),
        G.vest(ctx, vest, offset=0.018, tris=1500, v_depth=0.06),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.05 * s, tris=900, heel=0.02, name="Shoes"),
        G.hair(ctx, hair, "short", tris=800),
        moustache(ctx, hair),
    ]


def winifred_oakes(ctx, cid):
    s = ctx.s
    dress = mat(cid, "Dress", "Wool", "#7A6A52")
    cardi = mat(cid, "Cardigan", "Knit", "#8C5A3A")
    stock = mat(cid, "Stockings", "Linen", "#8A7462", smoothness=0.3)
    shoes = mat(cid, "Shoes", "Leather", "#3A2C20")
    hair = mat(cid, "Hair", "Hair", "#5A2E1E")
    brass = mat(cid, "Brass", "Metal", "#9A7B45", smoothness=0.55)
    hz = ctx.z("hips")
    return [
        G.trousers(ctx, stock, offset=0.002, top=ctx.z("knee") + 0.05 * s, tris=1000, name="Stockings"),
        G.skirt(ctx, dress, hem_z=0.32 * s, flare=0.06, tris=2000, name="Dress"),
        G.shirt(ctx, dress, offset=0.008, tris=1400, neck_lift=0.02, front_drop=0.02, name="Bodice"),
        G.coat(ctx, cardi, offset=0.020, hem_z=hz - 0.06 * s, flare=0.0, open_front=0.05, collar=0.0, lapels=False,
               tris=4500, name="Cardigan", back_vent=False),
        G.boots(ctx, shoes, top=ctx.z("ankle") + 0.05 * s, tris=900, heel=0.03, name="Shoes"),
        G.hair(ctx, hair, "bob", tris=1200),
        spectacles(ctx, brass),
    ]


SPECS += [
    dict(id="npc_amos_tilley", name="Amos Tilley", kind="npc", variant="male", height=1.74, build=1.06,
         skin="#C49480", body_tris=11000, recipe=amos_tilley),
    dict(id="npc_constance_wainwright", name="Constance Wainwright", kind="npc", variant="female", height=1.69, build=1.0,
         skin="#C8A08A", body_tris=11000, recipe=constance_wainwright),
    dict(id="npc_silas_penhallow", name="Silas Penhallow", kind="npc", variant="male", height=1.80, build=1.0,
         skin="#C29A82", body_tris=11000, recipe=silas_penhallow),
    dict(id="npc_winifred_oakes", name="Winifred Oakes", kind="npc", variant="female", height=1.60, build=1.0,
         skin="#B98A72", body_tris=11000, recipe=winifred_oakes),
    dict(id="gunfighter", name="Gunfighter", kind="player", variant="male", height=1.82, build=1.06,
         overrides=dict(shoulder_w=0.205, delt_r=0.056), skin="#B98A72", body_tris=14000, recipe=gunfighter,
         notes="Wedge silhouette: storm-cape trench + wide-brim hat, low right holster / high left holster, tommy gun slung diagonally (BackGun mesh, rigid to UpperChest)."),
    dict(id="zealot", name="Zealot", kind="player", variant="male", height=1.78, build=1.22,
         overrides=dict(shoulder_w=0.225, delt_r=0.064, farm_r=(0.056, 0.040), uarm_r=(0.056, 0.043), neck_r=0.070,
                        thigh_r=(0.092, 0.058), calf_r=(0.054, 0.033)),
         skin="#A87C66", body_tris=16000, recipe=zealot, preview_pose=dict(arms_down=64.0, elbow=20.0, fingers=60.0),
         notes="Bollard silhouette: heavy turtleneck sweater, massive bandaged forearms, rust chain + reliquary on right fist, knit watch cap."),
    dict(id="npc_delphine_rook", name="Mrs. Delphine Rook", kind="npc", variant="female", height=1.64, build=1.05,
         skin="#C29A82", body_tris=11000, recipe=delphine_rook, folder="npc_delphine_rook"),
    dict(id="npc_ozias_pell", name="Ozias Pell", kind="npc", variant="male", height=1.72, build=1.16,
         overrides=dict(abdomen=(0.150, 0.118, 0.13)), skin="#C49480", body_tris=11000, recipe=ozias_pell),
    dict(id="npc_ruth_ingersoll", name="Special Agent Ruth Ingersoll", kind="npc", variant="female", height=1.70, build=1.0,
         skin="#C8A08A", body_tris=11000, recipe=ruth_ingersoll),
    dict(id="npc_adelaide_voss", name="Professor Adelaide Voss", kind="npc", variant="female", height=1.68, build=1.0,
         skin="#C29A82", body_tris=11000, recipe=adelaide_voss),
    dict(id="npc_dutch_calloway", name="Vincent \"Dutch\" Calloway", kind="npc", variant="male", height=1.83, build=1.04,
         skin="#B48A72", body_tris=11000, recipe=dutch_calloway),
    dict(id="npc_townsfolk_male", name="Townsfolk (fisherman)", kind="townsfolk", variant="male", height=1.76, build=1.04,
         skin="#B98A72", body_tris=6500, recipe=townsfolk_male,
         variants=[dict(name="yellow_oilskin", M_npc_townsfolk_male_Slicker="#B48A2E"),
                   dict(name="green_oilskin", M_npc_townsfolk_male_Slicker="#3E5F57", M_npc_townsfolk_male_Sweater="#6E5640"),
                   dict(name="sepia_oilskin", M_npc_townsfolk_male_Slicker="#6E5640", M_npc_townsfolk_male_Skin="#8E6450",
                        M_npc_townsfolk_male_Hair="#2A221C")]),
    dict(id="npc_townsfolk_female", name="Townsfolk (woman)", kind="townsfolk", variant="female", height=1.63, build=1.02,
         skin="#C29A82", body_tris=6500, recipe=townsfolk_female,
         variants=[dict(name="brown_dress", M_npc_townsfolk_female_Dress="#5B4B3A"),
                   dict(name="slate_dress", M_npc_townsfolk_female_Dress="#4E5B63", M_npc_townsfolk_female_Headscarf="#B49C7A"),
                   dict(name="bruise_dress", M_npc_townsfolk_female_Dress="#4C3557", M_npc_townsfolk_female_Cardigan="#3E5F57",
                        M_npc_townsfolk_female_Skin="#8E6450")]),
]

BASES = [
    dict(id="humanoid_base", name="Humanoid base (male) - Tidebound/cultist base", kind="base", variant="male", height=1.80,
         skin="#9A9088", body_tris=14000, recipe=None, folder="Shared"),
    dict(id="humanoid_base_female", name="Humanoid base (female)", kind="base", variant="female", height=1.70,
         skin="#9A9088", body_tris=14000, recipe=None, folder="Shared"),
]
