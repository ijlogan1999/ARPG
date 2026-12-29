"""fam_props.py - props (PR_*), the lighthouse lamp gallery and gameplay props.

Scale is real-world (1928 references, ART_DIRECTION §5). Pivot: bottom-centre on the ground
unless noted; front looks Unity +Z. Sockets (empties named socket_*) mark light, fire, spawn
and attach points for the Level Builder / VFX.
"""
import trees
import math

from mathutils import Vector

from common import fbm3, rot, T
from joinery import hewn
import made
import made2
from kit import piece

FAM = "Props"


def ring(mb, c, R, r, mid, seg=16, pseg=6, m=None):
    """Torus ring in the local XY plane (axis Z) - hoops, chain links, tyres."""
    prof = [(R + r * math.cos(2 * math.pi * k / pseg), r * math.sin(2 * math.pi * k / pseg)) for k in range(pseg)]
    prof.append(prof[0])
    mb.lathe(prof, mid, seg=seg, base=c, m=m, close_top=False, close_bottom=False)


# --------------------------------------------------------------------------- street
@piece("PR_GasLampPost", FAM, snap=2, tags=["light_gas_2000K"],
       note="3.7 m cast-iron gas lamp, square four-pane lantern, ladder bar; socket_light at the mantle")
def _(mb):
    made.gas_lamp(mb)
    mb.socket("socket_light", (0, 0, 3.22))


# --------------------------------------------------------------------------- containers


# --------------------------------------------------------------------------- dock


@piece("PR_NetPile", FAM, snap=2, note="heap of tarred fishing net, head rope with cork floats")
def _(mb): made2.net_pile(mb)


@piece("PR_LobsterPot", FAM, snap=2, note="wooden lath lobster trap 0.9 x 0.55 x 0.45 m with buoy")
def _(mb):
    L, W = 0.9, 0.55
    mb.boxmm((-W / 2, -L / 2, 0), (W / 2, L / 2, 0.03), "wood_dock_wet")
    for y in (-L / 2 + 0.02, 0.0, L / 2 - 0.02):
        pts = [(W / 2 * math.cos(math.pi * k / 8), y, 0.03 + 0.4 * math.sin(math.pi * k / 8)) for k in range(9)]
        mb.tube(pts, 0.012, "wood_dock_wet", seg=4)
    for k in range(9):
        a = math.pi * k / 8
        x = W / 2 * math.cos(a)
        z = 0.03 + 0.4 * math.sin(a)
        mb.box((x, 0, z), (0.035, L, 0.012), "wood_dock_wet", m=rot(0, -math.degrees(a) + 90, 0))
    for y in (-L / 2 + 0.01, L / 2 - 0.01):
        pts = [(W / 2 * math.cos(math.pi * k / 8), y, 0.03 + 0.4 * math.sin(math.pi * k / 8)) for k in range(9)]
        mb.quad(pts, "net_mesh")
    mb.tube([(0.2, L / 2, 0.3), (0.35, L / 2 + 0.2, 0.05), (0.5, L / 2 + 0.4, 0.02), (0.55, L / 2 + 0.6, 0.1)], 0.01,
            "rope", seg=4)
    mb.lathe([(0.0, 0.0), (0.07, 0.03), (0.09, 0.15), (0.07, 0.3), (0.02, 0.32), (0.02, 0.5), (0.0, 0.5)],
             "clapboard_painted_green", seg=8, base=(0.55, L / 2 + 0.7, 0.0), m=rot(80, 0, 0))


@piece("PR_Rowboat", FAM, cls="large_prop", snap=2, note="4 m lapstrake dory/rowboat with thwarts and oars; bow toward Unity -Z")
def _(mb): made2.rowboat(mb)


# --------------------------------------------------------------------------- vehicles
def wheel(mb, c, r=0.38, w=0.09, spokes=12):
    with mb.at(T(*c) @ rot(0, 90, 0)):
        ring(mb, (0, 0, 0), r - 0.035, 0.04, "rubber", seg=20, pseg=6)
        mb.lathe([(r - 0.075, -w / 3), (r - 0.06, -w / 3), (r - 0.06, w / 3), (r - 0.075, w / 3)], "wood_dark", seg=20,
                 close_top=False, close_bottom=False)
        mb.cyl((0, 0, -0.06), 0.07, 0.12, "brass_tarnished", seg=10)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            mb.cyl_between((math.cos(a) * 0.06, math.sin(a) * 0.06, 0), (math.cos(a) * (r - 0.07), math.sin(a) * (r - 0.07), 0),
                           0.016, "wood_dark", seg=5, caps=False)


@piece("PR_ModelT", FAM, cls="large_prop", snap=2, tags=["cover"],
       note="1920s Ford Model T touring, top up; ~3.4 x 1.7 x 2.0 m; bonnet toward Unity +Z")
def _(mb):
    made.car(mb, wheel)


# --------------------------------------------------------------------------- churchyard


# --------------------------------------------------------------------------- farm


for _i, _s in enumerate((11, 23, 37)):
    def _mk(i=_i, s=_s):
        @piece(f"PR_AppleTree_{'ABC'[i]}", FAM, cls="large_prop", snap=4,
               note="old orchard apple tree, twig cards with the last ash-grey leaves, ~4.5 m; 4 m footprint")
        def _(mb):
            trees.tree(mb, s)
    _mk()


@piece("PR_AppleTree_HueOvergrown", FAM, cls="large_prop", snap=4, tags=["hue"],
       note="Colour-touched apple tree: bare, Hue veins up the trunk, glowing apples (SG_Hue slot)")
def _(mb):
    trees.tree(mb, 51, hue=True)


# --------------------------------------------------------------------------- fire & light


@piece("PR_HavenLamp_Post", FAM, snap=2, tags=["haven", "light_haven_2200K"],
       note="hero safe-haven lamp standard 3.2 m, big brass lantern; unlit/lit via material state; socket_light")
def _(mb):
    hewn(mb, 0.42, 0.40, -0.05, 0.17, "stone_worn", 41, cell=0.1, bevel=0.03, chips=0.07)
    hewn(mb, 0.30, 0.27, 0.15, 0.31, "stone_worn", 42, cell=0.09, bevel=0.03, chips=0.05)
    made.haven_post(mb)
    mb.socket("socket_light", (0, 0, 2.77))


@piece("PR_HavenLamp_BarnLantern", FAM, snap=2, tags=["haven", "light_kerosene_1900K"],
       note="hurricane lantern on an iron hook bracket (barn haven); socket_light")
def _(mb):
    mb.boxmm((-0.05, 0.0, 1.6), (0.05, 0.04, 2.2), "wood_dock_wet")
    mb.cyl_between((0, 0.0, 2.1), (0, -0.4, 2.1), 0.012, "iron_rusted", seg=5)
    mb.cyl_between((0, -0.4, 2.1), (0, -0.4, 2.02), 0.008, "iron_rusted", seg=4)
    made.hurricane(mb, (0, -0.4, 1.578))
    mb.socket("socket_light", (0, -0.4, 1.79))


@piece("PR_Lantern_Kerosene", FAM, snap=2, tags=["light_kerosene_1900K"], note="0.37 m hurricane lantern, ground/hand prop")
def _(mb):
    made.hurricane(mb, bail=-86)
    mb.socket("socket_light", (0, 0, 0.19))


@piece("PR_VotiveRack_Haven", FAM, snap=2, tags=["haven", "light_candle_1850K"],
       note="iron votive rack, 3 tiers x 8 candles (St. Brendan haven); socket_light")
def _(mb):
    made.votive_rack(mb)
    mb.socket("socket_light", (0, 0, 1.1))


@piece("PR_WaypointObelisk", FAM, snap=2, tags=["waypoint", "interactable"],
       note="2 x 2 x 4 m standing seamark: one hewn granite shaft in a stepped foot, a brass star chart let into its face; "
            "star studs use lamp_glow for the active state")
def _(mb):
    hewn(mb, 0.98, 0.94, -0.12, 0.20, "rock_wet", 3, turn=0.03, bevel=0.07, chips=0.16)
    hewn(mb, 0.70, 0.62, 0.16, 0.50, "rock_wet", 8, shift=(0.03, 0.02), turn=-0.05, bevel=0.06, chips=0.12)
    hewn(mb, 0.47, 0.30, 0.42, 3.62, "rock_wet", 5, shift=(0.02, 0.0), turn=0.02, rough=0.030, bevel=0.07, chips=0.13)
    hewn(mb, 0.31, 0.07, 3.58, 3.98, "rock_wet", 6, shift=(0.02, 0.0), turn=0.02, rough=0.020, bevel=0.05, chips=0.05)
    for z, h in ((0.95, 0.434), (2.92, 0.330)):        # two iron straps that hold a crack shut
        for k in range(4):
            with mb.at(T(0.02, 0, z) @ rot(0, 0, 90 * k + 1)):
                mb.box((0, -h + 0.004, 0), (h * 2 + 0.03, 0.032, 0.07), "iron_rusted")
                for x in (-0.6, 0.55):
                    mb.sphere((x * h, -h - 0.012, 0), 0.019, "iron_rusted", seg=6, rings=4)
    with mb.at(T(0.02, -0.405, 2.05) @ rot(90 - 3.0, 0, 0)):
        mb.lathe([(0.0, 0.004), (0.255, 0.004), (0.262, 0.022), (0.285, 0.030), (0.315, 0.026), (0.322, -0.03)], "brass_tarnished", seg=28)
        ring(mb, (0, 0, 0.006), 0.185, 0.006, "brass_tarnished", seg=24, pseg=4)
        ring(mb, (0.045, 0.02, 0.008), 0.105, 0.005, "copper_verdigris", seg=20, pseg=4)
        for k in range(16):                               # the points of the compass
            a = math.pi * k / 8
            L = 0.052 if k % 4 == 0 else 0.026
            mb.cyl_between((math.cos(a) * 0.245, math.sin(a) * 0.245, 0.007), (math.cos(a) * (0.245 - L), math.sin(a) * (0.245 - L), 0.007), 0.006, "copper_verdigris", seg=4, r2=0.001)
        stars = [(-0.13, 0.10, 0.017), (-0.07, 0.035, 0.012), (0.0, 0.065, 0.013), (0.05, -0.02, 0.021), (0.12, 0.02, 0.011),
                 (0.10, -0.11, 0.013), (-0.02, -0.12, 0.011), (-0.10, -0.07, 0.010), (0.03, 0.15, 0.010)]
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (3, 5), (5, 6)):
            mb.cyl_between((*stars[i][:2], 0.007), (*stars[j][:2], 0.007), 0.0028, "copper_verdigris", seg=4)
        for x, y, q in stars:
            mb.sphere((x, y, 0.008), q, "lamp_glow", seg=8, rings=5, scale=(1, 1, 0.6))
    mb.socket("socket_glow", (0, -0.6, 2.05))


@piece("PR_StarFragment", FAM, cls="large_prop", snap=4, tags=["hue", "boss_arena", "light_hue"],
       note="the Drowned Star fragment, ~6 m: Hue crystal shards, chains to anchors, Hue-glass roots; "
            "M_hue_emissive is the SG_Hue slot (EV 13)")
def _(mb):
    r = mb.rng
    mb.ico((0, 0, 0.2), 1.6, "rock_wet", subdiv=3, scale=(1.2, 1.1, 0.4), displace=0.4, seed=91, flatten_below=-0.2)
    shards = [((0, 0, 0.6), (0.05, 0.1, 1), 6.0, 0.55)]
    for k in range(7):
        a = 2 * math.pi * k / 7 + r.uniform(-0.3, 0.3)
        tilt = r.uniform(0.35, 0.8)
        shards.append(((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.5), (math.cos(a) * tilt, math.sin(a) * tilt, 1),
                       r.uniform(1.6, 3.6), r.uniform(0.18, 0.35)))
    for (p, d, L, rad) in shards:
        p = Vector(p)
        d = Vector(d).normalized()
        mid = p + d * (L * 0.35)
        mb.cyl_between(p, mid, rad * 0.8, "hue_emissive", seg=5, r2=rad)
        mb.cyl_between(mid, p + d * L, rad, "hue_emissive", seg=5, r2=0.0)
    # chains: links alternate orientation, sag from shard to ground anchor
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        p0 = Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, 3.2))
        p1 = Vector((math.cos(a) * 4.2, math.sin(a) * 4.2, 0.3))
        mb.boxmm((p1.x - 0.25, p1.y - 0.25, 0), (p1.x + 0.25, p1.y + 0.25, 0.35), "stone_granite")
        n = 14
        for i in range(n):
            t = (i + 0.5) / n
            q = p0.lerp(p1, t) + Vector((0, 0, -1.0 * math.sin(math.pi * t)))
            tang = (p1 - p0).normalized()
            yaw = math.degrees(math.atan2(tang.y, tang.x))
            pitch = math.degrees(math.atan2(tang.z, math.hypot(tang.x, tang.y)))
            m = rot(90 if i % 2 else 0, 0, 0)
            with mb.at(T(*q) @ rot(0, -pitch, yaw) @ m @ rot(0, 90, 0)):
                ring(mb, (0, 0, 0), 0.12, 0.03, "iron_rusted", seg=8, pseg=4, m=None)
    # Hue-glass roots
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.2
        pts = []
        for j in range(6):
            t = j / 5
            d = 0.8 + 3.2 * t
            pts.append((math.cos(a + 0.3 * t) * d, math.sin(a + 0.3 * t) * d, 0.5 * (1 - t) - 0.05 + 0.1 * math.sin(t * 9 + k)))
        mb.tube(pts, [0.16 * (1 - 0.85 * j / 5) for j in range(6)], "hue_emissive", seg=5)
    mb.socket("socket_hue_light", (0, 0, 3.0))


# --------------------------------------------------------------------------- lighthouse
@piece("EN_Lighthouse_LampGallery", "Lighthouse", cls="building", snap=4, tags=["light_lighthouse_2900K", "hue"],
       note="z02b top: 18 m gallery floor with rail, 4 iron pillars, 5 m glazed lamp room, copper dome, "
            "4 m Fresnel lens (glass rings + Hue core); sockets for the beam and lens")
def _(mb):
    R = 9.0
    mb.lathe([(R, -0.4), (R, 0.0), (0.0, 0.0)], "iron_painted_black", seg=32)
    mb.lathe([(0.0, -0.4), (R - 0.4, -0.4), (R - 1.2, -1.2), (4.0, -1.2)], "stone_granite", seg=32, close_top=False)
    # rail
    n = 36
    for i in range(n):
        a = 2 * math.pi * i / n
        mb.cyl((math.cos(a) * (R - 0.15), math.sin(a) * (R - 0.15), 0), 0.03, 1.1, "iron_painted_black", seg=5)
    for z, rr in ((1.1, 0.035), (0.55, 0.02)):
        ring(mb, (0, 0, z), R - 0.15, rr, "iron_painted_black", seg=36, pseg=4)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c = (math.cos(a) * 5.5, math.sin(a) * 5.5, 0)
        mb.lathe([(0.45, 0.0), (0.45, 0.2), (0.3, 0.3), (0.3, 5.6), (0.4, 5.75), (0.4, 5.9)], "iron_painted_black", seg=12,
                 base=c)
    # lamp room
    RL = 2.5
    sides = 10
    mb.lathe([(RL, 0.0), (RL, 1.0), (0.0, 1.0)], "iron_painted_black", seg=sides)
    for i in range(sides):
        a0 = 2 * math.pi * i / sides
        a1 = 2 * math.pi * (i + 1) / sides
        p0 = (math.cos(a0) * RL, math.sin(a0) * RL)
        p1 = (math.cos(a1) * RL, math.sin(a1) * RL)
        mb.quad([(p0[0], p0[1], 1.0), (p1[0], p1[1], 1.0), (p1[0], p1[1], 4.6), (p0[0], p0[1], 4.6)], "glass_grimy")
        mb.cyl((p0[0], p0[1], 1.0), 0.04, 3.6, "iron_painted_black", seg=5)
        for z in (2.2, 3.4):
            mb.cyl_between((p0[0], p0[1], z), (p1[0], p1[1], z), 0.025, "iron_painted_black", seg=4)
    mb.lathe([(RL + 0.35, 4.6), (RL + 0.35, 4.75), (RL, 5.0), (1.6, 5.9), (0.8, 6.4), (0.35, 6.6), (0.0, 6.62)],
             "copper_verdigris", seg=sides * 2)
    mb.sphere((0, 0, 6.85), 0.28, "copper_verdigris", seg=10, rings=6)
    mb.cyl((0, 0, 7.1), 0.02, 1.2, "iron_painted_black", seg=4)
    # Fresnel lens: stacked prism rings around a Hue core
    mb.cyl((0, 0, 1.0), 0.5, 0.6, "brass_tarnished", seg=12)
    for k in range(9):
        z = 1.6 + k * 0.42
        rr = 0.95 - abs(k - 4) * 0.06
        mb.lathe([(rr - 0.06, z), (rr, z + 0.1), (rr - 0.02, z + 0.38), (rr - 0.08, z + 0.4)], "glass_grimy", seg=16,
                 close_top=False, close_bottom=False)
        ring(mb, (0, 0, z), rr - 0.03, 0.02, "brass_tarnished", seg=16, pseg=4)
    mb.ico((0, 0, 3.4), 0.35, "hue_emissive", subdiv=2, scale=(1, 1, 1.3), displace=0.3, seed=7)
    mb.socket("socket_lens", (0, 0, 3.4))
    mb.socket("socket_beam", (0, 0, 3.4))
