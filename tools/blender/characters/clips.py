"""clips.py - every shared humanoid clip, as data for bodyik.Body.

Action clips are 1 s long with the hit (release, impact) at exactly 0.5 s. The game drives their time itself: 0..0.5 over
the wind-up and 0.5..1 over the recovery, so one clip fits any attack speed and always lands with the rules.
Loops are cyclic. A key is (time 0..1, ease, pose); ease tells how the pose is reached:
  s = smooth, i = accelerating (a strike), o = settling, l = linear.
"""
import math

from bodyik import STANCE, mix, pose

HIT = 0.5
S = STANCE

EASE = {
    "s": lambda t: t * t * (3 - 2 * t),
    "i": lambda t: t ** 2.4,
    "o": lambda t: 1 - (1 - t) ** 2.4,
    "l": lambda t: t,
}

ACTIONS, LOOPS = {}, {}


def action(name, *keys, end=None):
    """keys between the stance at 0 and the stance (or `end`) at 1."""
    ACTIONS[name] = [(0.0, "s", S)] + list(keys) + [(1.0, "s", end or S)]


def sample(keys, t):
    for (t0, _, a), (t1, e, b) in zip(keys, keys[1:]):
        if t <= t1:
            return mix(a, b, EASE[e]((t - t0) / (t1 - t0)))
    return keys[-1][2]


# ---------------------------------------------------------------- casting (grimoire in the left hand)
BOOK = pose(lh_r=-0.16, lh_u=1.16, lh_f=0.34, le_r=-0.8, le_u=-0.7, le_f=-0.2, lg=0.3, head_p=8)

action("cast_forward",  # the hand lifts a page from the book in a wide arc past the shoulder; the body rises with it
       (0.16, "s", pose(BOOK, rh_r=-0.02, rh_u=1.22, rh_f=0.34, re_r=0.8, re_u=-0.3, re_f=-0.2, spi_y=10, spi_p=10, hip_u=-0.08, rg=0.6, head_p=16)),
       (0.32, "s", pose(BOOK, rh_r=0.36, rh_u=1.66, rh_f=0.14, re_r=1, re_u=-0.1, re_f=-0.3, spi_y=-6, spi_p=-6, pel_y=-10, hip_u=0.005, hip_f=-0.06, rg=0.5, head_y=2, head_p=-6)),
       (0.42, "s", pose(BOOK, rh_r=0.42, rh_u=1.74, rh_f=-0.04, re_r=1, re_u=-0.1, re_f=-0.3, spi_y=-14, spi_p=-12, pel_y=-14, hip_u=0.01, hip_f=-0.08, rg=0.5, head_y=8, head_p=-8, lh_f=0.40)),
       (0.50, "i", pose(BOOK, rh_r=0.22, rh_u=1.38, rh_f=0.72, re_r=0.7, re_u=-0.7, re_f=0, spi_y=-16, spi_p=9, pel_y=-20, hip_f=0.09, rg=0.0, rw=-20, head_y=14, head_p=-2, lf_f=0.26)),
       (0.62, "o", pose(BOOK, rh_r=0.34, rh_u=1.30, rh_f=0.66, re_r=0.7, re_u=-0.7, re_f=0, spi_y=-22, spi_p=9, pel_y=-22, hip_f=0.10, rg=0.0, rw=-10, head_y=18, lf_f=0.26)))

action("cast_ground",
       (0.34, "s", pose(BOOK, rh_r=0.28, rh_u=1.86, rh_f=0.12, re_r=0.8, re_u=0.2, re_f=-0.2, spi_y=2, spi_p=-8, hip_u=-0.02, rg=0.1, head_p=2)),
       (0.50, "i", pose(BOOK, lc=1, rh_r=0.16, rh_u=0.78, rh_f=0.60, re_r=0.9, re_u=0.2, re_f=-0.2, spi_y=-10, spi_p=30, pel_p=12, hip_u=-0.20, hip_f=0.05, rg=0.0, rw=-45, head_p=-14, lf_f=0.28, rf_f=-0.22)),
       (0.66, "o", pose(BOOK, lc=1, rh_r=0.17, rh_u=0.72, rh_f=0.58, re_r=0.9, re_u=0.2, re_f=-0.2, spi_y=-10, spi_p=33, pel_p=13, hip_u=-0.22, hip_f=0.05, rg=0.0, rw=-45, head_p=-14, lf_f=0.28, rf_f=-0.22)))

action("cast_point",
       (0.18, "s", pose(BOOK, rh_r=0.18, rh_u=1.44, rh_f=0.34, re_r=0.9, re_u=-0.4, re_f=-0.1, spi_y=8, rg=0.7)),
       (0.34, "s", pose(BOOK, rh_r=0.34, rh_u=1.56, rh_f=0.44, re_r=0.9, re_u=-0.4, re_f=-0.1, spi_y=0, rg=0.7)),
       (0.50, "i", pose(BOOK, rh_r=0.10, rh_u=1.40, rh_f=0.70, re_r=0.8, re_u=-0.6, re_f=0, spi_y=-14, hip_f=0.05, rg=0.7, head_y=12, lf_f=0.22)),
       (0.66, "o", pose(BOOK, rh_r=0.12, rh_u=1.42, rh_f=0.68, re_r=0.8, re_u=-0.6, re_f=0, spi_y=-14, hip_f=0.05, rg=0.7, head_y=12, lf_f=0.22)))

action("cast_self",
       (0.50, "s", pose(rh_r=0.05, rh_u=1.22, rh_f=0.22, re_r=1, re_u=-0.5, re_f=0, lh_r=-0.07, lh_u=1.18, lh_f=0.24, le_r=-1, le_u=-0.5, le_f=0, spi_p=14, head_p=22, hip_u=-0.07, rs=6, ls=6, rg=0.3)),
       (0.68, "o", pose(rh_r=0.10, rh_u=1.26, rh_f=0.26, re_r=1, re_u=-0.4, re_f=0, lh_r=-0.10, lh_u=1.20, lh_f=0.26, le_r=-1, le_u=-0.5, le_f=0, spi_p=0, head_p=-8, hip_u=-0.02, rg=0.1)))

action("cast_summon",
       (0.25, "s", pose(BOOK, lh_f=0.44, lh_u=1.22, rh_r=0.02, rh_u=1.30, rh_f=0.40, re_r=0.9, re_u=-0.4, re_f=0, rg=0.1, head_p=16)),
       (0.50, "s", pose(BOOK, lh_f=0.58, lh_u=1.02, lh_r=-0.10, lw=-30, rh_r=0.14, rh_u=1.02, rh_f=0.60, re_r=0.9, re_u=-0.4, re_f=0, rw=-20, rg=0.1, spi_p=22, pel_p=8, hip_u=-0.12, head_p=6, lf_f=0.24)),
       (0.75, "s", pose(BOOK, lh_f=0.52, lh_u=1.10, lh_r=-0.14, lw=-20, rh_r=0.40, rh_u=1.24, rh_f=0.50, re_r=0.9, re_u=-0.5, re_f=0, rg=0.0, spi_p=8, head_p=-6, lf_f=0.24)))

SKY = pose(rh_r=0.26, rh_u=1.92, rh_f=0.12, re_r=0.9, re_u=0, re_f=0.3, lh_r=-0.22, lh_u=1.94, lh_f=0.14, le_r=-0.9, le_u=0, le_f=0.3,
           spi_p=-14, head_p=-26, hip_u=0.0, hip_f=0.03, rs=16, ls=16, rg=0.05, lg=0.25)
action("cast_skyward",
       (0.22, "s", pose(BOOK, rh_r=0.08, rh_u=1.06, rh_f=0.34, re_r=0.9, re_u=-0.5, re_f=0, spi_p=16, hip_u=-0.12, head_p=14)),
       (0.50, "i", SKY),
       (0.80, "s", pose(SKY, rh_u=1.86, lh_u=1.88, head_p=-22)))

SHOOT = pose(rh_r=0.10, rh_u=1.42, rh_f=0.74, re_r=0.25, re_u=-1, re_f=0, rg=0.75, spi_y=14, pel_y=22, head_y=-26, spi_p=2, head_p=0,
             rf_f=0.10, rf_r=0.14, rf_y=-4, lf_f=-0.18, lf_r=-0.12, lf_y=42, lh_r=-0.24, lh_u=0.98, lh_f=-0.08, le_f=-1)
SHOOT_KICK = pose(SHOOT, rh_u=1.72, rh_f=0.52, rw=-30, spi_p=-8, spi_y=6, hip_f=-0.05, head_p=4)
SHOOT_END = pose(S, rh_r=0.26, rh_u=1.02, rh_f=0.34, rg=0.75)
action("shoot_pistol",
       (0.30, "o", pose(SHOOT, rh_u=1.40, rh_f=0.70)),
       (0.50, "l", SHOOT),
       (0.56, "o", SHOOT_KICK),
       (0.76, "s", SHOOT))

TWO = pose(rh_r=0.03, rh_u=1.44, rh_f=0.64, re_r=0.7, re_u=-0.8, re_f=0, rg=0.75, lh_r=-0.03, lh_u=1.40, lh_f=0.60, le_r=-0.7, le_u=-0.8, le_f=0, lg=0.7,
           pel_y=0, spi_y=0, head_y=0, spi_p=7, head_p=2, hip_u=-0.09, hip_f=0.03, rf_f=-0.18, rf_r=0.17, lf_f=0.20, lf_r=-0.17)
action("shoot_pistol_aimed",
       (0.24, "o", TWO),
       (0.38, "s", pose(TWO, rh_u=1.46, rh_f=0.60, lh_u=1.42, lh_f=0.56, head_p=5)),
       (0.50, "l", pose(TWO, rh_u=1.46, rh_f=0.61, lh_u=1.42, lh_f=0.57, head_p=5)),
       (0.56, "o", pose(TWO, rh_u=1.70, rh_f=0.46, lh_u=1.66, lh_f=0.44, rw=-25, spi_p=-8, hip_f=-0.06, head_p=2)),
       (0.80, "s", TWO))

LONG = pose(rh_r=0.17, rh_u=1.13, rh_f=0.12, re_r=0.9, re_u=-0.2, re_f=-0.9, rg=0.8, lh_r=-0.02, lh_u=1.20, lh_f=0.52, le_r=-0.7, le_u=-0.9, le_f=0, lg=0.7,
            pel_y=-18, spi_y=-10, head_y=24, spi_p=9, hip_u=-0.09, rf_f=-0.22, rf_r=0.16, lf_f=0.24, lf_r=-0.13)
action("shoot_shotgun",
       (0.16, "s", pose(rh_r=0.14, rh_u=1.02, rh_f=0.06, re_r=1, re_u=-0.1, re_f=-0.4, lh_r=-0.10, lh_u=1.02, lh_f=0.26, spi_y=-16, spi_p=10, rg=0.8)),
       (0.36, "o", LONG),
       (0.50, "l", LONG),
       (0.57, "o", pose(LONG, rh_u=1.22, rh_f=-0.02, lh_u=1.40, lh_f=0.42, spi_p=-10, hip_f=-0.10, hip_u=-0.06, head_p=4)),
       (0.80, "s", pose(LONG, rh_u=1.10, lh_u=1.14)))

SMG = pose(LONG, rh_r=0.16, rh_u=1.24, rh_f=0.14, lh_r=-0.01, lh_u=1.28, lh_f=0.52)
LOOPS["shoot_smg_loop"] = (0.2, lambda t: pose(SMG, rh_f=0.14 - 0.030 * abs(math.sin(2 * math.pi * t)), lh_f=0.52 - 0.030 * abs(math.sin(2 * math.pi * t)),
                                               rh_u=1.24 + 0.012 * math.sin(4 * math.pi * t), lh_u=1.28 + 0.016 * math.sin(4 * math.pi * t),
                                               spi_p=7 - 2.2 * abs(math.sin(2 * math.pi * t)), head_p=1 + math.sin(4 * math.pi * t)))

action("dash_back_shoot",
       (0.20, "s", pose(SHOOT, hip_u=-0.20, spi_p=14, rh_u=1.24, rh_f=0.60)),
       (0.50, "o", pose(SHOOT, hip_u=0.05, spi_p=14, pel_p=10, rf_f=0.38, rf_u=0.22, rf_p=25, lf_f=0.06, lf_u=0.30, lf_p=40)),
       (0.58, "o", pose(SHOOT_KICK, hip_u=0.04, spi_p=6, pel_p=8, rf_f=0.36, rf_u=0.20, rf_p=20, lf_f=0.02, lf_u=0.26, lf_p=35)),
       (0.82, "s", pose(SHOOT, hip_u=-0.24, spi_p=20, rh_u=1.26, rf_f=0.30, lf_f=-0.26)))

THROW_BACK = pose(rh_r=0.34, rh_u=1.62, rh_f=-0.30, re_r=1, re_u=0.1, re_f=-0.1, rg=0.8, lh_r=-0.16, lh_u=1.42, lh_f=0.52, le_r=-0.8, le_u=-0.7, le_f=0, lg=0.1,
                  pel_y=-40, spi_y=-28, head_y=60, spi_p=-10, hip_f=-0.10, hip_u=-0.08, rf_f=-0.22, rf_y=-50, lf_f=0.24)
THROW_OUT = pose(rh_r=0.10, rh_u=1.50, rh_f=0.70, re_r=0.9, re_u=-0.1, re_f=0, rg=0.0, rw=25, lh_r=-0.34, lh_u=1.00, lh_f=-0.10, le_f=-1,
                 pel_y=10, spi_y=28, head_y=-30, spi_p=18, pel_p=6, hip_f=0.14, hip_u=-0.10, lf_f=0.34, rf_f=-0.24, rf_p=30, rf_u=0.03)
action("throw_overhand", (0.36, "s", THROW_BACK), (0.50, "i", THROW_OUT),
       (0.66, "o", pose(THROW_OUT, rh_r=-0.12, rh_u=0.98, rh_f=0.52, spi_p=28, spi_y=34)))

action("throw_underhand",
       (0.32, "s", pose(rh_r=0.36, rh_u=0.92, rh_f=-0.42, re_r=0.7, re_u=0.2, re_f=-0.7, rg=0.8, pel_y=-24, spi_y=-18, head_y=36, spi_p=14, hip_u=-0.12, lf_f=0.24)),
       (0.50, "i", pose(rh_r=0.16, rh_u=1.02, rh_f=0.64, re_r=0.6, re_u=-0.8, re_f=-0.3, rg=0.0, pel_y=0, spi_y=16, head_y=-12, spi_p=18, hip_u=-0.15, hip_f=0.10, lf_f=0.30)),
       (0.64, "o", pose(rh_r=0.14, rh_u=1.34, rh_f=0.62, re_r=0.6, re_u=-0.8, re_f=-0.3, rg=0.0, spi_y=20, head_y=-14, spi_p=8, hip_f=0.08, lf_f=0.30)))

action("drink_flask",
       (0.38, "s", pose(lh_r=-0.05, lh_u=1.54, lh_f=0.22, le_r=-1, le_u=-0.1, le_f=0.3, lg=0.8, spi_p=-4, head_p=-12)),
       (0.50, "s", pose(lh_r=-0.04, lh_u=1.62, lh_f=0.21, le_r=-1, le_u=0.2, le_f=0.3, lg=0.8, spi_p=-10, head_p=-28)),
       (0.72, "l", pose(lh_r=-0.04, lh_u=1.63, lh_f=0.21, le_r=-1, le_u=0.2, le_f=0.3, lg=0.8, spi_p=-11, head_p=-30)))

# ---------------------------------------------------------------- fists and heavy blows
GUARD = pose(rh_r=0.14, rh_u=1.38, rh_f=0.28, re_r=0.6, re_u=-1, re_f=-0.1, rg=1, lh_r=-0.12, lh_u=1.40, lh_f=0.38, le_r=-0.6, le_u=-1, le_f=-0.1, lg=1,
             spi_p=10, hip_u=-0.09, rf_f=-0.20, lf_f=0.18)
JAB_R = pose(GUARD, rh_r=0.02, rh_u=1.44, rh_f=0.80, re_r=0.8, re_u=-0.6, re_f=0, pel_y=14, spi_y=34, head_y=-42, hip_f=0.14, lf_f=0.30, rf_p=25, rf_u=0.02, spi_p=14)
JAB_L = pose(GUARD, lh_r=-0.02, lh_u=1.44, lh_f=0.80, le_r=-0.8, le_u=-0.6, le_f=0, pel_y=-26, spi_y=-26, head_y=46, hip_f=0.14, lf_f=0.30, spi_p=14)
action("melee_jab_1", (0.30, "o", pose(GUARD, rh_f=0.10, rh_r=0.22, pel_y=-26, spi_y=-16, head_y=36, hip_f=-0.04)), (0.50, "i", JAB_R), (0.70, "s", pose(JAB_R, rh_f=0.52, spi_y=22, head_y=-30)), end=S)
action("melee_jab_2", (0.30, "o", pose(GUARD, lh_f=0.12, lh_r=-0.20, pel_y=6, spi_y=26, head_y=-28, hip_f=0.02)), (0.50, "i", JAB_L), (0.70, "s", pose(JAB_L, lh_f=0.52, spi_y=-16, head_y=34)))
action("melee_hook",
       (0.34, "s", pose(GUARD, rh_r=0.52, rh_u=1.22, rh_f=-0.20, re_r=1, re_u=0, re_f=-0.6, pel_y=-46, spi_y=-34, head_y=70, hip_u=-0.16, hip_f=-0.06)),
       (0.44, "i", pose(GUARD, rh_r=0.62, rh_u=1.34, rh_f=0.30, re_r=1, re_u=0.1, re_f=-0.3, pel_y=-14, spi_y=0, head_y=14, hip_u=-0.12, hip_f=0.08, lf_f=0.30)),
       (0.50, "l", pose(GUARD, rh_r=0.10, rh_u=1.44, rh_f=0.70, re_r=1, re_u=0.1, re_f=0, pel_y=24, spi_y=30, head_y=-46, hip_u=-0.09, hip_f=0.16, lf_f=0.30, rf_p=30, rf_u=0.03)),
       (0.66, "o", pose(GUARD, rh_r=-0.36, rh_u=1.36, rh_f=0.42, re_r=0.8, re_u=0.1, re_f=0.5, pel_y=34, spi_y=44, head_y=-60, hip_u=-0.12, hip_f=0.16, lf_f=0.30, rf_p=30, rf_u=0.03)))

OVERHEAD = pose(rh_r=0.10, rh_u=1.94, rh_f=-0.10, re_r=0.9, re_u=0.2, re_f=0.5, rg=1, lh_r=-0.06, lh_u=1.94, lh_f=-0.08, le_r=-0.9, le_u=0.2, le_f=0.5, lg=1,
                spi_p=-18, head_p=-6, hip_u=0.0, hip_f=-0.06, rs=14, ls=14, rf_f=-0.16, lf_f=0.20)
DOWN = pose(rh_r=0.06, rh_u=0.34, rh_f=0.62, re_r=0.8, re_u=0.2, re_f=-0.2, rg=1, lh_r=-0.05, lh_u=0.36, lh_f=0.62, le_r=-0.8, le_u=0.2, le_f=-0.2, lg=1,
            spi_p=46, pel_p=28, head_p=-30, hip_u=-0.34, hip_f=0.06, rf_f=-0.28, rf_p=25, rf_u=0.03, lf_f=0.30)
action("melee_slam", (0.34, "s", OVERHEAD), (0.40, "l", pose(OVERHEAD, spi_p=-21)), (0.50, "i", DOWN), (0.68, "o", pose(DOWN, hip_u=-0.36, rh_u=0.31, lh_u=0.33)))
action("leap_slam",
       (0.14, "s", pose(OVERHEAD, hip_u=-0.26, spi_p=22, rh_u=0.92, lh_u=0.92, rh_f=0.34, lh_f=0.34, rh_r=0.16, lh_r=-0.14, re_f=0, le_f=0)),
       (0.32, "o", pose(OVERHEAD, hip_u=0.04, rf_f=-0.34, rf_u=0.34, rf_p=50, lf_f=0.16, lf_u=0.42, lf_p=25)),
       (0.44, "s", pose(OVERHEAD, spi_p=-10, hip_u=0.04, rf_f=-0.20, rf_u=0.30, rf_p=30, lf_f=0.28, lf_u=0.30, lf_p=10)),
       (0.50, "i", pose(DOWN, hip_u=-0.40)),
       (0.72, "o", pose(DOWN, hip_u=-0.42, rh_u=0.28, lh_u=0.30)))
action("melee_swing_heavy",
       (0.36, "s", pose(rh_r=0.62, rh_u=1.20, rh_f=-0.36, re_r=0.6, re_u=-0.2, re_f=-0.8, rg=1, lh_r=0.34, lh_u=1.18, lh_f=-0.10, le_r=-0.2, le_u=-0.9, le_f=0.5, lg=1,
                        pel_y=-52, spi_y=-46, head_y=84, spi_p=8, hip_u=-0.16, hip_r=0.06, rf_r=0.24, lf_r=-0.18)),
       (0.50, "i", pose(rh_r=0.16, rh_u=1.02, rh_f=0.74, re_r=0.8, re_u=-0.4, re_f=0, rg=1, lh_r=0.02, lh_u=1.02, lh_f=0.68, le_r=-0.8, le_u=-0.6, le_f=0, lg=1,
                        pel_y=6, spi_y=12, head_y=-14, spi_p=20, hip_u=-0.20, hip_f=0.10, rf_r=0.24, lf_r=-0.18, lf_f=0.30)),
       (0.66, "o", pose(rh_r=-0.46, rh_u=1.12, rh_f=0.30, re_r=0.4, re_u=-0.4, re_f=0.8, rg=1, lh_r=-0.54, lh_u=1.10, lh_f=0.08, le_r=-0.6, le_u=-0.4, le_f=-0.6, lg=1,
                        pel_y=44, spi_y=50, head_y=-78, spi_p=14, hip_u=-0.16, hip_f=0.10, hip_r=-0.05, rf_r=0.24, rf_p=30, rf_u=0.03, lf_r=-0.18, lf_f=0.30)))
action("cast_self_fist",
       (0.50, "i", pose(rh_r=-0.04, rh_u=1.30, rh_f=0.20, re_r=1, re_u=-0.2, re_f=0.2, rg=1, spi_p=16, head_p=24, hip_u=-0.10, lh_r=-0.34, lh_u=0.90, lh_f=0.02, lg=1)),
       (0.70, "o", pose(rh_r=-0.03, rh_u=1.31, rh_f=0.21, re_r=1, re_u=-0.2, re_f=0.2, rg=1, spi_p=2, head_p=-6, hip_u=-0.04, lh_r=-0.40, lh_u=0.94, lh_f=0.02, lg=1)))
KNEEL = pose(hip_u=-0.52, hip_f=0.02, rf_f=-0.42, rf_u=0.02, rf_p=50, lf_f=0.30, pel_p=14, spi_p=34, head_p=-18)
action("cast_ground_punch",
       (0.32, "s", pose(rh_r=0.34, rh_u=1.70, rh_f=-0.16, re_r=1, re_u=0.1, re_f=0, rg=1, spi_p=-6, pel_y=-26, spi_y=-16, head_y=36, hip_u=-0.06, lh_f=0.34, lh_u=1.16)),
       (0.50, "i", pose(KNEEL, rh_r=0.08, rh_u=0.12, rh_f=0.52, re_r=0.9, re_u=0.3, re_f=-0.2, rg=1, lh_r=-0.30, lh_u=0.62, lh_f=0.34, lg=0.6)),
       (0.74, "o", pose(KNEEL, hip_u=-0.54, rh_r=0.08, rh_u=0.10, rh_f=0.52, re_r=0.9, re_u=0.3, re_f=-0.2, rg=1, lh_r=-0.30, lh_u=0.60, lh_f=0.34, lg=0.6)))
BELL = pose(lh_r=-0.24, lh_u=1.80, lh_f=0.26, le_r=-0.9, le_u=0, le_f=0.4, lg=0.9, spi_p=-2, ls=12, head_p=-6)
action("ring_bell", (0.34, "s", BELL), (0.50, "i", pose(BELL, lh_r=-0.10, lh_u=1.52, lh_f=0.50, lw=40, spi_p=8)),
       (0.62, "s", pose(BELL, lh_u=1.76)), (0.74, "i", pose(BELL, lh_r=-0.12, lh_u=1.54, lh_f=0.48, lw=40, spi_p=7)))
action("plant_object",
       (0.34, "s", pose(OVERHEAD, rh_u=1.78, lh_u=1.78, rh_f=0.22, lh_f=0.22, spi_p=-8)),
       (0.50, "i", pose(DOWN, rh_u=0.66, lh_u=0.66, rh_f=0.52, lh_f=0.52, hip_u=-0.30, spi_p=30)),
       (0.70, "o", pose(DOWN, rh_u=0.62, lh_u=0.62, rh_f=0.52, lh_f=0.52, hip_u=-0.32, spi_p=30)))
action("reload",
       (0.25, "s", pose(rh_r=0.08, rh_u=1.24, rh_f=0.34, re_r=0.9, re_u=-0.6, re_f=0, rg=0.8, rw=-30, lh_r=-0.24, lh_u=0.94, lh_f=0.02, lg=0.8, head_p=18, spi_p=8)),
       (0.50, "s", pose(rh_r=0.08, rh_u=1.24, rh_f=0.34, re_r=0.9, re_u=-0.6, re_f=0, rg=0.8, rw=-30, lh_r=0.00, lh_u=1.24, lh_f=0.36, le_r=-0.9, le_u=-0.6, le_f=0, lg=0.6, head_p=20, spi_p=8)),
       (0.72, "s", pose(rh_r=0.10, rh_u=1.26, rh_f=0.36, re_r=0.9, re_u=-0.6, re_f=0, rg=0.8, rw=20, lh_r=-0.06, lh_u=1.18, lh_f=0.34, le_r=-0.9, le_u=-0.6, le_f=0, head_p=14, spi_p=8)))
action("dash",
       (0.20, "s", pose(hip_u=-0.18, spi_p=26, rh_f=-0.34, rh_u=1.0, lh_f=-0.34, lh_u=1.0, le_f=-1)),
       (0.50, "o", pose(hip_u=-0.12, spi_p=34, pel_p=10, head_p=-26, hip_f=0.10, rh_f=-0.50, rh_u=1.04, lh_f=-0.50, lh_u=1.04, le_f=-1, rf_f=-0.62, rf_u=0.14, rf_p=50, lf_f=0.36, lf_u=0.10)),
       (0.80, "s", pose(hip_u=-0.24, spi_p=24, rf_f=-0.30, lf_f=0.30)))

# ---------------------------------------------------------------- being hit
FLINCH = pose(spi_p=-14, head_p=-12, hip_f=-0.08, hip_u=-0.07, spi_y=-10, rh_u=1.08, rh_f=0.20, lh_u=1.14, lh_f=0.26, rs=10, ls=10)
ACTIONS["hit_light"] = [(0.0, "s", S), (0.25, "o", FLINCH), (1.0, "s", S)]
ACTIONS["stagger"] = [
    (0.0, "s", S),
    (0.14, "o", pose(FLINCH, hip_f=-0.22, spi_p=-24, head_p=-20, rf_f=-0.42, lf_f=0.02, lf_u=0.06, rh_r=0.52, rh_u=1.20, lh_r=-0.50, lh_u=1.24)),
    (0.40, "s", pose(hip_f=-0.10, hip_u=-0.22, spi_p=36, head_p=16, rf_f=-0.34, lf_f=0.10, rh_u=0.74, rh_f=0.40, lh_u=0.72, lh_f=0.40, spi_r=6)),
    (0.72, "s", pose(hip_f=-0.06, hip_u=-0.18, spi_p=30, head_p=12, rf_f=-0.28, lf_f=0.12, rh_u=0.78, rh_f=0.34, lh_u=0.78, lh_f=0.36, spi_r=-6)),
    (1.0, "s", S)]
ACTIONS["breakdown"] = [
    (0.0, "s", S)] + [(0.18 + 0.16 * i, "s", pose(
        rh_r=0.13, rh_u=1.36, rh_f=0.42, re_r=1, re_u=-0.4, re_f=0.3, lh_r=-0.13, lh_u=1.36, lh_f=0.42, le_r=-1, le_u=-0.4, le_f=0.3, rg=0.4, lg=0.4,
        hip_u=-0.24, spi_p=38, head_p=26, spi_r=(9 if i % 2 else -9), hip_r=(0.06 if i % 2 else -0.06), head_y=(16 if i % 2 else -16), jaw=16)) for i in range(5)] + [(1.0, "s", S)]

LYING = 0.14 - 0.93  # drop that puts the hips of the lying body on the ground
FLAT = pose(hip_u=-0.03, pel_y=0, pel_p=0, spi_y=0, spi_p=-3, rg=0.2, lg=0.2, rw=0, lw=0)
ON_BACK = pose(FLAT, hip_u=0.0, body_p=-88, body_u=LYING, body_f=-0.45, head_p=-4, head_y=30, rh_r=0.62, rh_u=1.24, rh_f=-0.10, re_f=-0.2, lh_r=-0.10, lh_u=1.16, lh_f=0.20, le_r=-1, le_u=-0.2, le_f=0.0,
               rf_r=0.18, rf_f=0.0, rf_y=-26, rf_p=20, lf_r=-0.26, lf_f=0.06, lf_u=0.20, lf_y=34, lf_p=20)
ACTIONS["death_back"] = [
    (0.0, "s", S),
    (0.16, "o", pose(FLINCH, spi_p=-26, head_p=-26, hip_f=-0.12, rh_r=0.50, rh_u=1.30, lh_r=-0.50, lh_u=1.36)),
    (0.42, "i", pose(FLAT, body_p=-48, body_u=-0.42, body_f=-0.34, hip_u=-0.20, spi_p=12, head_p=18, rh_r=0.60, rh_u=1.20, rh_f=0.30, lh_r=-0.60, lh_u=1.26, lh_f=0.30, rf_f=0.20, lf_f=0.34, lf_u=0.12)),
    (0.56, "i", pose(ON_BACK, lf_u=0.16, lf_f=0.26, rh_f=0.10, head_p=10)),
    (0.68, "o", ON_BACK),
    (1.0, "s", pose(ON_BACK, head_y=36))]
# The drowned die with the tool in a fist that never opens: the arm is rolled so that the tool lies on the ground (set drowned).
DROWNED_BACK = pose(ON_BACK, re_r=0.0, re_u=-0.97, re_f=0.26)
ACTIONS["drowned_death_back"] = [
    (0.0, "s", S),
    (0.16, "o", pose(FLINCH, spi_p=-26, head_p=-26, hip_f=-0.12, rh_r=0.50, rh_u=1.30, lh_r=-0.50, lh_u=1.36)),
    (0.42, "i", pose(FLAT, body_p=-48, body_u=-0.42, body_f=-0.34, hip_u=-0.20, spi_p=12, head_p=18, rh_r=0.60, rh_u=1.20, rh_f=0.30, re_r=0.0, re_u=-0.97, re_f=0.26, lh_r=-0.60, lh_u=1.26, lh_f=0.30, rf_f=0.20, lf_f=0.34, lf_u=0.12)),
    (0.56, "i", pose(DROWNED_BACK, lf_u=0.10, lf_f=0.18, rh_f=0.10, head_p=10)),
    (0.68, "o", DROWNED_BACK),
    (1.0, "s", pose(DROWNED_BACK, head_y=36, lf_f=0.01, lf_u=0.0))]
ON_FRONT = pose(FLAT, hip_u=0.0, body_p=88, body_u=LYING, body_f=0.45, head_p=-8, head_y=50, rh_r=0.36, rh_u=1.74, rh_f=0.06, re_r=1, re_u=-0.4, re_f=0, lh_r=-0.40, lh_u=1.02, lh_f=0.08, le_r=-1, le_u=0, le_f=0,
                rf_r=0.13, rf_f=-0.01, rf_p=60, rf_y=-20, lf_r=-0.34, lf_f=0.02, lf_u=0.26, lf_p=60, lf_y=40)
KNEES = pose(KNEEL, rf_f=-0.40, rf_p=60, lf_f=-0.36, lf_p=60, lf_u=0.02, hip_u=-0.50, spi_p=20, head_p=30, rh_r=0.30, rh_u=0.58, rh_f=0.10, lh_r=-0.30, lh_u=0.58, lh_f=0.10)
ACTIONS["death_front"] = [
    (0.0, "s", S),
    (0.28, "s", KNEES),
    (0.42, "l", pose(KNEES, hip_u=-0.52, spi_p=12, head_p=34, spi_r=5)),
    (0.56, "i", pose(ON_FRONT, body_p=52, body_u=-0.50, body_f=0.20, hip_u=-0.24, rf_f=-0.30, lf_f=-0.26, rh_u=1.40, rh_f=0.40)),
    (0.66, "i", ON_FRONT),
    (1.0, "o", pose(ON_FRONT, head_y=56))]

# down on the knees, back on the heels, and folded over; a robe falls round it as it should
SLUMP = pose(FLAT, hip_u=-0.76, hip_f=-0.20, pel_p=62, spi_p=36, spi_r=8, head_p=-8, head_y=46, head_r=18, rf_f=-0.50, rf_r=0.13, rf_p=78, rf_u=0.0, lf_f=-0.48, lf_r=-0.12, lf_p=78, lf_u=0.0,
             rh_r=0.34, rh_u=0.06, rh_f=0.74, re_r=1, re_u=0.05, re_f=-0.2, lh_r=-0.46, lh_u=0.06, lh_f=-0.02, le_r=-1, le_u=0.05, le_f=0.4)
ACTIONS["staff_death_kneel"] = ACTIONS["death_kneel"] = [
    (0.0, "s", S),
    (0.14, "o", pose(FLINCH, spi_p=-14, head_p=-20, hip_f=-0.06)),
    (0.38, "i", pose(KNEES, spi_p=-6, head_p=-16, rh_r=0.40, rh_u=0.70, lh_r=-0.42, lh_u=0.74)),
    (0.52, "s", pose(KNEES, hip_u=-0.56, hip_f=-0.08, spi_p=8, head_p=6, rh_r=0.36, rh_u=0.50, lh_r=-0.38, lh_u=0.52)),
    (0.78, "i", SLUMP),
    (1.0, "o", pose(SLUMP, head_y=52, head_r=22))]

# on the left side, knees drawn up, the tool arm over the body
ON_SIDE = pose(FLAT, hip_u=0.0, body_r=-84, body_y=0, body_u=0.17 - 0.93, spi_p=30, spi_y=6, head_p=16, head_r=-8, rh_r=0.16, rh_u=1.02, rh_f=0.40, ra=1, ra_r=-0.12, ra_u=-0.35, ra_f=1, re_r=1, re_u=-0.2, re_f=-0.2, lh_r=-0.22, lh_u=1.36, lh_f=0.46, le_r=-0.4, le_u=-0.6, le_f=0.4,
               rf_r=0.10, rf_u=0.34, rf_f=0.20, rf_p=30, lf_r=-0.09, lf_u=0.16, lf_f=0.02, lf_p=34)
ACTIONS["death_side"] = [
    (0.0, "s", S),
    (0.16, "o", pose(FLINCH, spi_p=18, spi_r=-12, head_p=16, hip_u=-0.10, rh_r=0.10, rh_u=1.12, rh_f=0.30, lh_r=-0.06, lh_u=1.10, lh_f=0.28)),
    (0.38, "s", pose(KNEES, hip_u=-0.44, spi_p=26, spi_r=-16, head_p=26, rh_r=0.12, rh_u=0.80, rh_f=0.36, lh_r=-0.40, lh_u=0.62, lh_f=0.20)),
    (0.56, "i", pose(ON_SIDE, body_r=-56, body_u=-0.62, hip_u=-0.06, lh_f=0.36)),
    (0.68, "o", ON_SIDE),
    (1.0, "s", pose(ON_SIDE, head_r=-14, rh_u=0.98))]

# ---------------------------------------------------------------- enemies
DROWNED = pose(spi_p=16, spi_r=5, head_p=-14, head_r=12, hip_u=-0.09, rh_r=0.34, rh_u=0.86, rh_f=0.20, lh_r=-0.36, lh_u=0.80, lh_f=0.10, rg=0.7, lg=0.4, rn=.6, rt=18, ln=1, lt=8, jaw=12)
action("enemy_swing",
       (0.40, "s", pose(DROWNED, rh_r=0.60, rh_u=1.66, rh_f=-0.24, re_r=1, re_u=0, re_f=-0.4, pel_y=-34, spi_y=-34, head_y=56, spi_p=-4, hip_f=-0.08, lh_f=0.42, lh_u=1.12)),
       (0.50, "i", pose(DROWNED, rh_r=0.08, rh_u=1.02, rh_f=0.76, re_r=0.9, re_u=0, re_f=0, pel_y=14, spi_y=26, head_y=-32, spi_p=30, hip_f=0.16, hip_u=-0.16, lf_f=0.34)),
       (0.66, "o", pose(DROWNED, rh_r=-0.38, rh_u=0.70, rh_f=0.40, re_r=0.6, re_u=0, re_f=0.5, pel_y=24, spi_y=40, head_y=-50, spi_p=36, hip_f=0.16, hip_u=-0.18, lf_f=0.34)))
action("enemy_flurry",
       (0.36, "s", pose(DROWNED, rh_r=0.44, rh_u=1.50, rh_f=-0.10, re_r=1, re_u=0, re_f=-0.4, lh_r=-0.44, lh_u=1.46, lh_f=-0.06, le_r=-1, le_u=0, le_f=-0.4, spi_p=2, hip_u=-0.18)),
       (0.50, "i", pose(DROWNED, rh_r=-0.10, rh_u=1.00, rh_f=0.70, re_r=0.9, re_u=0, re_f=0, lh_r=-0.44, lh_u=1.50, lh_f=0.10, le_r=-1, le_u=0, le_f=-0.4, spi_y=30, spi_p=24, head_y=-20, hip_f=0.14, lf_f=0.32)),
       (0.62, "i", pose(DROWNED, rh_r=0.44, rh_u=1.40, rh_f=0.10, re_r=1, re_u=0, re_f=-0.4, lh_r=0.10, lh_u=1.00, lh_f=0.70, le_r=-0.9, le_u=0, le_f=0, spi_y=-30, spi_p=24, head_y=24, hip_f=0.16, lf_f=0.32)),
       (0.74, "i", pose(DROWNED, rh_r=-0.12, rh_u=0.90, rh_f=0.68, re_r=0.9, re_u=0, re_f=0, lh_r=-0.40, lh_u=1.20, lh_f=0.10, spi_y=30, spi_p=30, head_y=-20, hip_f=0.16, lf_f=0.32)))
action("enemy_lunge",
       (0.38, "s", pose(DROWNED, hip_u=-0.26, hip_f=-0.15, spi_p=26, head_p=-26, pel_y=-16, spi_y=-22, head_y=32, rh_r=0.46, rh_u=1.02, rh_f=-0.34, re_r=0.5, re_u=-0.5, re_f=-0.7, lh_r=-0.32, lh_u=0.86, lh_f=0.34, rf_f=-0.36)),
       (0.50, "i", pose(DROWNED, hip_u=-0.20, hip_f=0.30, spi_p=30, pel_p=12, head_p=-34, pel_y=12, spi_y=18, head_y=-24, rh_r=0.22, rh_u=0.98, rh_f=1.00, re_r=0.8, re_u=-0.6, re_f=0, rg=0.1, lh_r=-0.28, lh_u=0.98, lh_f=0.74, le_r=-0.7, le_u=-0.7, le_f=-0.2, lg=0.2, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)),
       (0.70, "o", pose(DROWNED, hip_u=-0.26, hip_f=0.26, spi_p=34, pel_p=12, head_p=-30, pel_y=16, spi_y=24, head_y=-30, rh_r=0.06, rh_u=0.88, rh_f=0.84, re_r=0.8, re_u=-0.6, re_f=0, rg=0.8, lh_r=-0.26, lh_u=0.92, lh_f=0.62, le_r=-0.7, le_u=-0.7, le_f=-0.2, lg=0.5, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)))
# the dockhand drives the hook in with his right arm, the left one trails, and he looks at the one he means
action("drowned_enemy_lunge",
       (0.38, "s", pose(DROWNED, hip_u=-0.24, hip_f=-0.14, spi_p=22, head_p=-20, pel_y=-20, spi_y=-26, head_y=40, rh_r=0.46, rh_u=1.12, rh_f=-0.34, re_r=0.5, re_u=-0.5, re_f=-0.7, lh_r=-0.24, lh_u=1.16, lh_f=0.44, rf_f=-0.36)),
       (0.50, "i", pose(DROWNED, hip_u=-0.18, hip_f=0.30, spi_p=30, pel_p=12, head_p=-32, pel_y=14, spi_y=20, head_y=-28, rh_r=0.20, rh_u=1.16, rh_f=1.02, re_r=0.8, re_u=-0.5, re_f=0, lh_r=-0.50, lh_u=0.96, lh_f=-0.06, le_r=-0.6, le_u=0, le_f=-0.8, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)),
       (0.70, "o", pose(DROWNED, hip_u=-0.24, hip_f=0.26, spi_p=34, pel_p=12, head_p=-28, pel_y=18, spi_y=26, head_y=-34, rh_r=0.06, rh_u=1.00, rh_f=0.86, re_r=0.8, re_u=-0.5, re_f=0, lh_r=-0.50, lh_u=0.92, lh_f=-0.04, le_r=-0.6, le_u=0, le_f=-0.8, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)))
# in a long skirt the feet stay close together: a deep stride pulls the cloth in between the legs
_SK = dict(lf_f=0.26, rf_f=-0.12, rf_p=18, rf_u=0.02)
action("skirt_enemy_lunge",
       (0.38, "s", pose(DROWNED, hip_u=-0.10, hip_f=-0.10, spi_p=20, head_p=-22, pel_y=-14, spi_y=-24, head_y=32, rh_r=0.46, rh_u=1.12, rh_f=-0.30, re_r=0.5, re_u=-0.5, re_f=-0.7, lh_r=-0.32, lh_u=0.96, lh_f=0.34, rf_f=-0.14)),
       (0.50, "i", pose(DROWNED, hip_u=-0.08, hip_f=0.13, spi_p=36, pel_p=10, head_p=-36, pel_y=10, spi_y=20, head_y=-26, rh_r=0.22, rh_u=1.06, rh_f=0.92, re_r=0.8, re_u=-0.6, re_f=0, rg=0.1, lh_r=-0.26, lh_u=1.06, lh_f=0.66, le_r=-0.7, le_u=-0.7, le_f=-0.2, lg=0.2, **_SK)),
       (0.70, "o", pose(DROWNED, hip_u=-0.10, hip_f=0.12, spi_p=40, pel_p=10, head_p=-34, pel_y=12, spi_y=26, head_y=-32, rh_r=0.10, rh_u=0.98, rh_f=0.80, re_r=0.8, re_u=-0.6, re_f=0, rg=0.8, lh_r=-0.26, lh_u=0.98, lh_f=0.56, le_r=-0.7, le_u=-0.7, le_f=-0.2, lg=0.5, **_SK)))
# a long shaft in both hands: the hook comes down over the shoulder and rakes across; the lunge is a thrust from the hip
POLE = pose(DROWNED, ra=1, la=1, rg=.85, lg=.85, le_r=-0.8, le_u=-0.6, le_f=0, re_r=0.8, re_u=0.3, re_f=-0.6)
action("pole_enemy_swing",
       (0.18, "s", pose(POLE, rh_r=0.30, rh_u=1.08, rh_f=0.12, ra_r=-0.35, ra_u=0.75, ra_f=0.55, lp=0.38, pel_y=-20, spi_y=-14, head_y=28, spi_p=6)),
       (0.40, "s", pose(POLE, rh_r=0.36, rh_u=1.44, rh_f=0.06, ra_r=0.35, ra_u=0.90, ra_f=-0.20, lp=0.30, pel_y=-32, spi_y=-26, head_y=50, spi_p=-6, hip_f=-0.08, lh_r=0.10, lh_u=1.6, lh_f=0.2)),
       (0.50, "i", pose(POLE, rh_r=0.28, rh_u=0.98, rh_f=0.36, ra_r=-0.42, ra_u=-0.28, ra_f=0.90, lp=0.36, pel_y=6, spi_y=10, head_y=-14, spi_p=28, hip_f=0.16, hip_u=-0.16, lf_f=0.34)),
       (0.66, "o", pose(POLE, rh_r=0.24, rh_u=0.86, rh_f=0.32, ra_r=-0.75, ra_u=-0.35, ra_f=0.62, lp=0.34, pel_y=18, spi_y=22, head_y=-32, spi_p=32, hip_f=0.16, hip_u=-0.18, lf_f=0.34)))
action("pole_enemy_lunge",
       (0.38, "s", pose(POLE, hip_u=-0.24, hip_f=-0.14, spi_p=16, head_p=-14, pel_y=-34, spi_y=-26, head_y=56, rh_r=0.34, rh_u=0.98, rh_f=-0.20, re_r=0.6, re_u=0.6, re_f=-0.5, ra_r=-0.12, ra_u=0.02, ra_f=1, lp=0.42, rf_f=-0.36)),
       (0.50, "i", pose(POLE, hip_u=-0.18, hip_f=0.28, spi_p=24, pel_p=10, head_p=-26, pel_y=-10, spi_y=-8, head_y=16, rh_r=0.26, rh_u=0.94, rh_f=0.42, re_r=0.7, re_u=0.25, re_f=-1.0, ra_r=-0.10, ra_u=0.25, ra_f=1, lp=0.34, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)),
       (0.70, "o", pose(POLE, hip_u=-0.24, hip_f=0.24, spi_p=26, pel_p=10, head_p=-26, pel_y=-14, spi_y=-10, head_y=22, rh_r=0.28, rh_u=0.90, rh_f=0.30, re_r=0.7, re_u=0.25, re_f=-1.0, ra_r=-0.10, ra_u=0.18, ra_f=1, lp=0.36, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)))
# the farmer keeps the bucket in his left hand and drives the fork in with one arm, the shaft under his elbow
_FK = dict(ra=1, rg=.85, lh_r=-0.52, lh_u=0.86, lh_f=0.02, le_r=-0.7, le_u=0, le_f=-0.7, lg=.85)
action("fork_enemy_lunge",
       (0.38, "s", pose(DROWNED, hip_u=-0.24, hip_f=-0.14, spi_p=16, head_p=-14, pel_y=-26, spi_y=-24, head_y=46, rh_r=0.36, rh_u=0.98, rh_f=-0.18, re_r=0.6, re_u=0.6, re_f=-0.5, ra_r=-0.10, ra_u=0.02, ra_f=1, rf_f=-0.36, **_FK)),
       (0.50, "i", pose(DROWNED, hip_u=-0.18, hip_f=0.30, spi_p=26, pel_p=10, head_p=-28, pel_y=8, spi_y=10, head_y=-14, rh_r=0.26, rh_u=0.96, rh_f=0.52, re_r=0.7, re_u=0.6, re_f=-0.4, ra_r=-0.06, ra_u=0.12, ra_f=1, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05, **_FK)),
       (0.70, "o", pose(DROWNED, hip_u=-0.24, hip_f=0.26, spi_p=28, pel_p=10, head_p=-28, pel_y=10, spi_y=12, head_y=-18, rh_r=0.28, rh_u=0.92, rh_f=0.40, re_r=0.7, re_u=0.6, re_f=-0.4, ra_r=-0.06, ra_u=0.04, ra_f=1, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05, **_FK)))
action("enemy_spit",
       (0.40, "s", pose(DROWNED, spi_p=-22, head_p=-30, hip_f=-0.08, rh_r=0.40, rh_u=1.00, rh_f=-0.24, lh_r=-0.40, lh_u=1.00, lh_f=-0.24, le_f=-1, jaw=4, rs=10, ls=10)),
       (0.50, "i", pose(DROWNED, spi_p=36, pel_p=10, head_p=-10, hip_f=0.14, hip_u=-0.16, rh_r=0.42, rh_u=0.98, rh_f=-0.10, lh_r=-0.42, lh_u=0.98, lh_f=-0.10, le_f=-1, jaw=34, lf_f=0.30)),
       (0.70, "o", pose(DROWNED, spi_p=38, pel_p=10, head_p=-6, hip_f=0.14, hip_u=-0.17, rh_r=0.42, rh_u=0.90, rh_f=-0.06, lh_r=-0.42, lh_u=0.90, lh_f=-0.06, le_f=-1, jaw=28, lf_f=0.30)))
action("enemy_stomp",
       (0.38, "s", pose(DROWNED, rf_f=0.18, rf_u=0.46, rf_p=-10, hip_r=-0.08, spi_p=-6, rh_r=0.52, rh_u=1.24, rh_f=0.0, lh_r=-0.52, lh_u=1.24, lh_f=0.0)),
       (0.50, "i", pose(DROWNED, rf_f=0.26, rf_u=0.0, hip_f=0.10, hip_u=-0.24, spi_p=30, rh_r=0.46, rh_u=0.76, rh_f=0.10, lh_r=-0.46, lh_u=0.76, lh_f=0.10)),
       (0.70, "o", pose(DROWNED, rf_f=0.26, rf_u=0.0, hip_f=0.10, hip_u=-0.27, spi_p=34, rh_r=0.46, rh_u=0.70, rh_f=0.12, lh_r=-0.46, lh_u=0.70, lh_f=0.12)))
action("enemy_cast",
       (0.40, "s", pose(rh_r=0.46, rh_u=1.62, rh_f=0.20, re_r=1, re_u=-0.4, re_f=-0.2, rg=0.1, lh_r=-0.46, lh_u=1.62, lh_f=0.20, le_r=-1, le_u=-0.4, le_f=-0.2, lg=0.1, spi_p=-14, head_p=-20, hip_u=-0.02)),
       (0.50, "i", pose(rh_r=0.20, rh_u=1.34, rh_f=0.70, re_r=1, re_u=-0.4, re_f=0, rg=0.0, rw=-30, lh_r=-0.20, lh_u=1.34, lh_f=0.70, le_r=-1, le_u=-0.4, le_f=0, lg=0.0, lw=-30, spi_p=20, head_p=-10, hip_f=0.10, hip_u=-0.10, lf_f=0.26)),
       (0.72, "o", pose(rh_r=0.24, rh_u=1.30, rh_f=0.66, re_r=1, re_u=-0.4, re_f=0, rg=0.0, rw=-30, lh_r=-0.24, lh_u=1.30, lh_f=0.66, le_r=-1, le_u=-0.4, le_f=0, lg=0.0, lw=-30, spi_p=20, head_p=-10, hip_f=0.10, hip_u=-0.11, lf_f=0.26)))
action("enemy_roar",
       (0.36, "s", pose(DROWNED, spi_p=34, head_p=20, hip_u=-0.20, rh_r=0.20, rh_u=1.0, rh_f=0.34, lh_r=-0.20, lh_u=1.0, lh_f=0.34, jaw=0)),
       (0.50, "i", pose(DROWNED, spi_p=-20, head_p=-30, hip_u=-0.08, hip_f=0.06, rh_r=0.66, rh_u=1.24, rh_f=-0.14, re_f=-1, lh_r=-0.66, lh_u=1.24, lh_f=-0.14, le_f=-1, jaw=36, rg=0.3, lg=0.3)),
       (0.80, "l", pose(DROWNED, spi_p=-22, head_p=-32, hip_u=-0.09, hip_f=0.06, rh_r=0.68, rh_u=1.20, rh_f=-0.16, re_f=-1, lh_r=-0.68, lh_u=1.20, lh_f=-0.16, le_f=-1, jaw=36, rg=0.3, lg=0.3)))
# the bishop strikes with the crook, from above, the shaft a hand away from neck and shoulder
action("staff_melee_swing_heavy",
       (0.38, "s", pose(DROWNED, hip_u=-0.12, hip_f=-0.12, spi_p=-8, head_p=-6, pel_y=-16, spi_y=-16, head_y=30, rh_r=0.52, rh_u=1.56, rh_f=-0.02, re_r=1, re_u=-0.2, re_f=-0.3, rg=1, rn=0, ra=1, ra_r=0.30, ra_u=0.95, ra_f=-0.25, lh_r=-0.40, lh_u=1.04, lh_f=0.24, rf_f=-0.36)),
       (0.50, "i", pose(DROWNED, hip_u=-0.16, hip_f=0.24, spi_p=24, pel_p=8, head_p=-24, pel_y=6, spi_y=10, head_y=-12, rh_r=0.36, rh_u=1.12, rh_f=0.62, re_r=1, re_u=-0.2, re_f=-0.3, rg=1, rn=0, ra=1, ra_r=-0.05, ra_u=0.12, ra_f=1, lh_r=-0.44, lh_u=0.92, lh_f=0.06, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)),
       (0.70, "o", pose(DROWNED, hip_u=-0.20, hip_f=0.22, spi_p=28, pel_p=8, head_p=-24, pel_y=8, spi_y=12, head_y=-14, rh_r=0.36, rh_u=1.02, rh_f=0.56, re_r=1, re_u=-0.2, re_f=-0.3, rg=1, rn=0, ra=1, ra_r=-0.05, ra_u=-0.10, ra_f=1, lh_r=-0.44, lh_u=0.90, lh_f=0.04, lf_f=0.52, rf_f=-0.30, rf_p=45, rf_u=0.05)))
# the bishop throws with the staff held up like a sign; the censer arm does the throwing
_ST = dict(rh_r=0.46, rh_u=1.24, rh_f=0.20, re_r=1, re_u=-0.4, re_f=-0.3, rg=1, rn=0, ra=1, ra_r=0.12, ra_u=1, ra_f=0.10, lg=1)
action("staff_throw_overhand",
       (0.36, "s", pose(DROWNED, lh_r=-0.50, lh_u=1.58, lh_f=-0.24, le_r=-1, le_u=0, le_f=-0.4, pel_y=24, spi_y=20, head_y=-38, spi_p=-4, hip_f=-0.08, **{k: v for k, v in _ST.items()})),
       (0.50, "i", pose(DROWNED, lh_r=-0.26, lh_u=1.26, lh_f=0.66, le_r=-1, le_u=0, le_f=0, pel_y=-6, spi_y=-12, head_y=12, spi_p=22, hip_f=0.14, hip_u=-0.14, rf_f=0.10, **_ST)),
       (0.66, "o", pose(DROWNED, lh_r=-0.12, lh_u=0.98, lh_f=0.56, le_r=-1, le_u=0, le_f=0, pel_y=-10, spi_y=-18, head_y=18, spi_p=28, hip_f=0.14, hip_u=-0.16, rf_f=0.10, **_ST)))
# the farmer leans on the fork and slings the apples out of the bucket
_FU = dict(rh_r=0.44, rh_u=1.12, rh_f=0.14, re_r=1, re_u=-0.4, re_f=-0.4, rg=1, ra=1, ra_r=0.10, ra_u=1, ra_f=0.05, lg=1)
action("fork_throw_underhand",
       (0.34, "s", pose(lh_r=-0.52, lh_u=0.94, lh_f=-0.46, le_r=-0.7, le_u=0.2, le_f=-0.7, pel_y=26, spi_y=22, head_y=-40, spi_p=16, hip_u=-0.14, hip_f=-0.08, **_FU)),
       (0.50, "i", pose(lh_r=-0.30, lh_u=1.18, lh_f=0.66, le_r=-0.8, le_u=-0.5, le_f=-0.3, pel_y=-8, spi_y=-16, head_y=16, spi_p=14, hip_u=-0.12, hip_f=0.12, **_FU)),
       (0.66, "o", pose(lh_r=-0.24, lh_u=1.46, lh_f=0.58, le_r=-0.8, le_u=-0.5, le_f=-0.3, pel_y=-12, spi_y=-22, head_y=22, spi_p=4, hip_u=-0.08, hip_f=0.10, **_FU)))
# with the boathook in one fist: over the shoulder and down to the front, the elbow clear of the chest
action("pole_throw_overhand",
       (0.36, "s", pose(DROWNED, rh_r=0.52, rh_u=1.50, rh_f=0.10, re_r=1, re_u=-0.5, re_f=-0.3, rg=1, rn=0, ra=1, ra_r=0.25, ra_u=1, ra_f=0.0, pel_y=-22, spi_y=-18, head_y=36, spi_p=-6, hip_f=-0.10, lh_r=-0.26, lh_u=1.24, lh_f=0.62, le_r=-0.7, le_u=-0.7, le_f=0)),
       (0.50, "i", pose(DROWNED, rh_r=0.42, rh_u=1.18, rh_f=0.60, re_r=1, re_u=0, re_f=-0.2, rg=1, rn=0, ra=1, ra_r=0.30, ra_u=0.10, ra_f=1, pel_y=6, spi_y=12, head_y=-14, spi_p=22, hip_f=0.18, hip_u=-0.14, lf_f=0.36, lh_r=-0.42, lh_u=0.94, lh_f=0.0)),
       (0.66, "o", pose(DROWNED, rh_r=0.38, rh_u=0.96, rh_f=0.52, re_r=1, re_u=0, re_f=-0.2, rg=1, rn=0, ra=1, ra_r=0.20, ra_u=-0.20, ra_f=1, pel_y=10, spi_y=16, head_y=-18, spi_p=30, hip_f=0.18, hip_u=-0.18, lf_f=0.36, lh_r=-0.42, lh_u=0.92, lh_f=0.0)))
# the scarecrow throws his arms wide: with both hands before the face the sickle goes through his hat
action("sickle_enemy_cast",
       (0.40, "s", pose(rh_r=0.62, rh_u=1.56, rh_f=0.16, re_r=1, re_u=-0.4, re_f=-0.2, rg=1, lh_r=-0.50, lh_u=1.60, lh_f=0.20, le_r=-1, le_u=-0.4, le_f=-0.2, lg=0.1, spi_p=-14, head_p=-20, hip_u=-0.02)),
       (0.50, "i", pose(rh_r=0.62, rh_u=1.10, rh_f=0.46, re_r=1, re_u=-0.4, re_f=0, rg=1, lh_r=-0.24, lh_u=1.30, lh_f=0.68, le_r=-1, le_u=-0.4, le_f=0, lg=0.0, lw=-30, spi_p=20, head_p=-10, hip_f=0.10, hip_u=-0.10, lf_f=0.26)),
       (0.72, "o", pose(rh_r=0.62, rh_u=1.04, rh_f=0.42, re_r=1, re_u=-0.4, re_f=0, rg=1, lh_r=-0.28, lh_u=1.26, lh_f=0.64, le_r=-1, le_u=-0.4, le_f=0, lg=0.0, lw=-30, spi_p=20, head_p=-10, hip_f=0.10, hip_u=-0.11, lf_f=0.26)))
# the Orchard-Father as a tree: his roots hang on the hips and stand in the ground, so the hips stay where they are and everything comes from the back
ROOTED = pose(DROWNED, hip_u=0, hip_f=0, hip_r=0, pel_p=0, pel_y=0)
action("rooted_enemy_lunge",
       (0.38, "s", pose(ROOTED, spi_p=-22, spi_y=-52, spi_r=10, head_p=4, head_y=46, rh_r=0.62, rh_u=1.78, rh_f=-0.26, re_r=0.5, re_u=-0.5, re_f=-0.7, lh_r=-0.56, lh_u=1.40, lh_f=0.30)),
       (0.50, "i", pose(ROOTED, spi_p=44, spi_y=36, spi_r=-10, head_p=-34, head_y=-26, rh_r=0.16, rh_u=1.02, rh_f=0.86, re_r=0.8, re_u=-0.6, re_f=0, rg=0.1, lh_r=-0.46, lh_u=0.94, lh_f=0.06, le_r=-0.8, le_u=0, le_f=-0.5, lg=0.2)),
       (0.70, "o", pose(ROOTED, spi_p=52, spi_y=54, spi_r=-14, head_p=-30, head_y=-38, rh_r=0.02, rh_u=0.92, rh_f=0.76, re_r=0.8, re_u=-0.6, re_f=0, rg=0.8, lh_r=-0.48, lh_u=0.92, lh_f=0.02, le_r=-0.8, le_u=0, le_f=-0.6, lg=0.4)))
action("rooted_cast_ground_punch",
       (0.32, "s", pose(ROOTED, rh_r=0.52, rh_u=1.90, rh_f=-0.10, re_r=1, re_u=0.1, re_f=0, rg=.3, lh_r=-0.52, lh_u=1.90, lh_f=-0.10, le_r=-1, le_u=0.1, le_f=0, lg=.3, spi_p=-30, head_p=-10)),
       (0.50, "i", pose(ROOTED, rh_r=0.22, rh_u=0.72, rh_f=0.66, re_r=1, re_u=0.1, re_f=-0.2, rg=1, lh_r=-0.22, lh_u=0.72, lh_f=0.66, le_r=-1, le_u=0.1, le_f=-0.2, lg=1, spi_p=72, head_p=-44)),
       (0.74, "o", pose(ROOTED, rh_r=0.22, rh_u=0.68, rh_f=0.64, re_r=1, re_u=0.1, re_f=-0.2, rg=1, lh_r=-0.22, lh_u=0.68, lh_f=0.64, le_r=-1, le_u=0.1, le_f=-0.2, lg=1, spi_p=76, head_p=-42)))
action("rooted_enemy_roar",
       (0.36, "s", pose(ROOTED, spi_p=30, head_p=16, rh_r=0.24, rh_u=1.06, rh_f=0.36, lh_r=-0.24, lh_u=1.06, lh_f=0.36, jaw=0)),
       (0.50, "i", pose(ROOTED, spi_p=-26, head_p=-22, rh_r=0.68, rh_u=1.62, rh_f=-0.10, re_f=-1, lh_r=-0.68, lh_u=1.62, lh_f=-0.10, le_f=-1, jaw=36, rg=0.1, lg=0.1)),
       (0.80, "l", pose(ROOTED, spi_p=-28, head_p=-24, rh_r=0.70, rh_u=1.56, rh_f=-0.12, re_f=-1, lh_r=-0.70, lh_u=1.56, lh_f=-0.12, le_f=-1, jaw=36, rg=0.3, lg=0.3)))
# the gun in front of the right shoulder, the forearm straight behind it, the left hand under the barrel
AIM = pose(SMG, rh_r=0.20, rh_u=1.18, rh_f=0.36, re_r=-0.05, re_u=-0.35, re_f=-1.0, lh_r=0.03, lh_u=1.262, lh_f=0.60, le_r=-0.6, le_u=-1.0, le_f=0.1, lw=0, pel_y=-14, spi_y=-8, head_y=20, head_r=6)
action("enemy_shoot", (0.26, "o", AIM), *[(0.50 + 0.04 * i, "l", pose(AIM, rh_f=0.33 if i % 2 else 0.36, lh_f=0.54 if i % 2 else 0.57, spi_p=6 if i % 2 else 9)) for i in range(9)])
action("alert", (0.3, "o", pose(DROWNED, spi_p=0, head_p=-6, hip_u=-0.03)), (0.7, "s", pose(DROWNED, spi_p=2, head_p=-8, hip_u=-0.03)))


# ---------------------------------------------------------------- loops
def breathe(base, amount=1.0, sway=0.0):
    def f(t):
        b = 0.5 - 0.5 * math.cos(2 * math.pi * t)
        w = math.sin(2 * math.pi * t)
        return pose(base, spi_p=base["spi_p"] - 2.5 * b * amount, rh_u=base["rh_u"] + 0.012 * b * amount, lh_u=base["lh_u"] + 0.012 * b * amount,
                    hip_u=base["hip_u"] - 0.006 * b * amount, rs=base["rs"] + 2 * b, ls=base["ls"] + 2 * b,
                    spi_r=base["spi_r"] + sway * w, hip_r=base["hip_r"] + 0.008 * sway * w, head_r=base["head_r"] - sway * w)
    return f


LOOPS["idle"] = (2.4, breathe(S))
LOOPS["idle_drowned"] = (3.2, breathe(DROWNED, 0.4, 4.0))
LOOPS["cast_channel"] = (1.2, lambda t: pose(
    BOOK, rh_r=0.16 + 0.05 * math.cos(2 * math.pi * t), rh_u=1.44 + 0.05 * math.sin(2 * math.pi * t), rh_f=0.62, re_r=0.8, re_u=-0.6, re_f=0,
    rg=0.25 + 0.2 * math.sin(4 * math.pi * t), rw=-10 + 12 * math.sin(2 * math.pi * t), spi_y=-10, spi_p=2, head_p=-4, head_y=8))
LOOPS["testify"] = (1.6, lambda t: pose(
    KNEEL, spi_p=8, head_p=-14, rh_r=0.04, rh_u=1.02 - 0.0, rh_f=0.34, re_r=1, re_u=-0.6, re_f=0, rg=0.9, lh_r=-0.03, lh_u=1.0, lh_f=0.36, le_r=-1, le_u=-0.6, le_f=0, lg=0.9,
    spi_r=2 * math.sin(2 * math.pi * t), hip_u=-0.52 - 0.008 * math.cos(2 * math.pi * t)))


def gait(speed, period, duty, heading=0.0, lift=0.12, lean=6.0, crouch=-0.07, bounce=0.03, swing=0.26, base=S, width=0.10, twist=9.0, lurch=0.0, elbow=0.0):
    """In-place locomotion. During its stance (`duty` of the cycle) a foot moves backwards at exactly `speed` m/s, so
    feet do not slide when the body moves at that speed. heading: 0 forward, 90 to the right, 180 backwards."""
    reach = speed * period * duty / 2
    fr, ff = math.sin(math.radians(heading)), math.cos(math.radians(heading))

    def foot(ph):
        ph %= 1.0
        if ph < duty:
            s = 1 - 2 * ph / duty
            roll = max(0.0, (ph / duty - 0.6) / 0.4)
            return reach * s, 0.05 * roll, 32 * roll
        q = (ph - duty) / (1 - duty)
        e = q * q * (3 - 2 * q)
        return reach * (2 * e - 1), lift * math.sin(math.pi * q) + 0.05 * (1 - q), 32 * (1 - q) * (1 - q) - 14 * q * ff

    def f(t):
        l, lu, lp = foot(t)
        r, ru, rp = foot(t + 0.5)
        c = math.cos(2 * math.pi * t)  # +1 when the left foot is in front
        b = math.cos(4 * math.pi * (t - duty * 0.5))
        return pose(base,
                    hip_u=crouch + bounce * (b if duty > 0.5 else -b) * 0.5 - (lurch * 0.03 * max(0, math.sin(2 * math.pi * t))), hip_f=0.02 * ff, hip_r=0.012 * math.sin(2 * math.pi * t),
                    pel_y=-twist * c * ff, pel_p=lean * 0.3 * ff, pel_r=2 * math.sin(2 * math.pi * t), spi_y=twist * 1.7 * c * ff,
                    spi_p=base["spi_p"] * 0.4 + lean * (0.7 if ff >= 0 else 0.2), spi_r=base["spi_r"] + lean * 0.4 * fr + lurch * 5 * math.sin(2 * math.pi * t),
                    head_y=-twist * 0.7 * c * ff, head_p=base["head_p"] - lean * 0.5 * ff,
                    lh_f=base["lh_f"] - swing * c * ff, rh_f=base["rh_f"] + swing * c * ff,
                    lh_u=base["lh_u"] + elbow + 0.10 * swing * abs(c), rh_u=base["rh_u"] + elbow + 0.10 * swing * abs(c),
                    lf_r=-width + l * fr, lf_f=l * ff, lf_u=lu, lf_p=lp, lf_y=4,
                    rf_r=width + r * fr, rf_f=r * ff, rf_u=ru, rf_p=rp, rf_y=-4)
    return f


RUNNER = pose(rh_f=0.10, lh_f=0.10, rh_u=0.98, lh_u=0.98, rg=0.6, lg=0.6)
# name: (seconds, pose function, ground speed in m/s)
GAITS = {
    "walk": (1.6, dict(speed=1.6, period=0.98, duty=0.60, lean=3, crouch=-0.05, swing=0.16)),
    "run": (4.5, dict(speed=4.5, period=0.62, duty=0.36, lean=15, crouch=-0.10, lift=0.24, bounce=0.06, swing=0.30, base=RUNNER, elbow=0.12, twist=11)),
    "run_back": (3.4, dict(speed=3.4, period=0.56, duty=0.42, heading=180, lean=4, crouch=-0.11, lift=0.14, swing=0.14, base=RUNNER)),
    "strafe_l": (3.8, dict(speed=3.8, period=0.56, duty=0.40, heading=-90, lean=8, crouch=-0.12, lift=0.13, swing=0.10, base=RUNNER, width=0.14)),
    "strafe_r": (3.8, dict(speed=3.8, period=0.56, duty=0.40, heading=90, lean=8, crouch=-0.12, lift=0.13, swing=0.10, base=RUNNER, width=0.14)),
    "shamble": (1.6, dict(speed=1.6, period=1.10, duty=0.62, lean=8, crouch=-0.10, lift=0.07, swing=0.10, base=DROWNED, twist=13, lurch=1.0)),
    "lurch": (3.2, dict(speed=3.2, period=0.72, duty=0.46, lean=20, crouch=-0.12, lift=0.15, swing=0.16, base=pose(DROWNED, rh_f=0.44, rh_u=1.08, lh_f=0.40, lh_u=1.02), twist=15, lurch=1.3)),
}

# ---------------------------------------------------------------- the three classes (CLASSES.md, silhouette and animation set)
# A clip named <class>_<name> replaces the shared <name> for that class.
SCHOLAR = pose(BOOK, spi_p=-3, spi_y=2, hip_u=-0.012, hip_f=-0.045, pel_y=-6, head_p=20, head_y=-4, rh_r=0.22, rh_u=1.02, rh_f=0.12, rg=0.2, rf_r=0.10, rf_f=-0.10, rf_y=-16, lf_r=-0.09, lf_f=0.14)
GUNMAN = pose(hip_r=0.055, hip_u=-0.03, pel_r=5, spi_r=-6, spi_p=3, pel_y=-20, spi_y=12, head_y=8, head_p=4, head_r=3, rh_r=0.36, rh_u=0.88, rh_f=0.10, rg=0.75, lh_r=-0.36, lh_u=0.94, lh_f=0.02, le_r=-1, lg=0.4,
              rf_r=0.12, rf_f=-0.10, rf_y=-28, lf_r=-0.17, lf_f=0.16, lf_y=22, lf_p=4)
BOXER = pose(hip_u=-0.13, hip_f=0.03, pel_y=-18, spi_p=20, spi_y=2, head_p=-14, head_y=16, rs=8, ls=8, rh_r=0.19, rh_u=1.23, rh_f=0.30, re_r=0.45, re_u=-1.0, re_f=0.1, rw=0, lw=0, rg=1, rt=62, lt=62,
             lh_r=-0.17, lh_u=1.27, lh_f=0.46, le_r=-0.45, le_u=-1.0, le_f=0.1, lg=1, rf_r=0.22, rf_f=-0.20, rf_y=-34, lf_r=-0.22, lf_f=0.18, lf_y=16)


def scholar_idle(t):
    p = breathe(SCHOLAR, 1.2, 0.6)(t)
    turn = max(0.0, math.sin(2 * math.pi * (t - 0.55))) if 0.55 < t < 0.95 else 0.0  # the free hand hovers as a page turns
    return pose(p, rh_r=0.22 - 0.16 * turn, rh_u=1.02 + 0.24 * turn, rh_f=0.12 + 0.20 * turn, head_y=-4 - 6 * turn)


def zealot_idle(t):
    p = breathe(BOXER, 1.6, 2.2)(t)
    c, w = math.cos(2 * math.pi * t), math.sin(2 * math.pi * t)
    return pose(p, head_r=7 * w, head_y=16 + 5 * c, rh_u=1.16 + 0.03 * w, lh_u=1.20 - 0.03 * w)


# ---------------------------------------------------------------- people who only stand there (sets people_1 .. people_3)
# The leg that carries the weight is straight and its hip is the higher one. Low hips would make Unity fold a nearly straight knee sideways.
EASY = pose(hip_r=0.040, hip_u=0.003, pel_r=-3.5, pel_y=-6, pel_p=0, spi_r=5, spi_y=4, spi_p=2, head_y=2, head_p=0, head_r=1, rh_r=0.300, rh_u=0.880, rh_f=0.03, rw=2, rg=0.34, rn=1, rt=8, lh_r=-0.262, lh_u=0.880, lh_f=0.05, lw=10, lg=0.62, ln=.8, lt=16,
            rf_r=0.080, rf_f=-0.02, rf_y=-7, lf_r=-0.115, lf_f=0.06, lf_y=13)
BEHIND = pose(hip_r=0.0, hip_u=0.006, hip_f=-0.01, pel_y=-3, pel_p=0, spi_y=2, spi_p=-2, head_y=0, head_p=3, rh_r=0.035, rh_u=0.985, rh_f=-0.185, re_r=0.8, re_u=0, re_f=-0.6, rw=0, rg=0.5, lh_r=-0.035, lh_u=1.005, lh_f=-0.2, le_r=-0.8, le_u=0, le_f=-0.6, lw=0, lg=0.5,
              rf_r=0.105, rf_f=-0.02, rf_y=-9, lf_r=-0.105, lf_f=0.02, lf_y=9)
AKIMBO = pose(hip_r=-0.042, hip_u=0.003, pel_r=3.5, pel_y=8, pel_p=0, spi_r=-5, spi_y=-5, spi_p=1, head_y=-3, head_p=0, lh_r=-0.240, lh_u=1.045, lh_f=0.050, le_r=-1, le_u=-0.1, le_f=-0.45, lw=20, lg=0.5, ln=.5, lt=10, rh_r=0.268, rh_u=0.880, rh_f=0.05, rw=12, rg=0.78, rn=.5, rt=24,
              rf_r=0.125, rf_f=0.07, rf_y=-15, lf_r=-0.080, lf_f=-0.02, lf_y=7)


def stand(base, breaths, look, shift, seed):
    """Breath, a slow shift of the weight and a look to one side and back; all of it closes after one turn."""
    def f(t):
        a = 2 * math.pi * t
        b = 0.5 - 0.5 * math.cos(a * breaths)
        w = math.sin(a + seed)
        g = max(0.0, math.sin(a * 1.0 + 2.2 * seed)) ** 3  # most of the time straight ahead
        return pose(base, hip_r=base["hip_r"] + shift * w, hip_u=base["hip_u"] - 0.004 * b, spi_p=base["spi_p"] - 1.6 * b, spi_r=base["spi_r"] - 40 * shift * w, rs=1.5 * b, ls=1.5 * b, head_y=base["head_y"] + look * g, spi_y=base["spi_y"] + 0.2 * look * g,
                    head_p=base["head_p"] + 1.2 * math.sin(2 * a + seed), rh_u=base["rh_u"] + 0.006 * b, lh_u=base["lh_u"] + 0.006 * b)
    return f


LOOPS["people_1_idle"] = (8.0, stand(EASY, 2, 22, 0.010, 0.4))
LOOPS["people_2_idle"] = (9.0, stand(BEHIND, 2, -18, 0.012, 1.7))
LOOPS["people_3_idle"] = (7.5, stand(AKIMBO, 2, -24, 0.008, 2.9))
# hands folded before the apron; an old back that leans on nothing any more; one hand half a fist, the other open
FOLDED = pose(hip_r=0.018, hip_u=0.004, pel_r=-1.5, pel_y=4, pel_p=0, spi_r=2, spi_y=-2, spi_p=3, head_y=3, head_p=5, head_r=-2, rh_r=0.070, rh_u=0.975, rh_f=0.250, re_r=0.9, re_u=-0.3, re_f=-0.4, rw=20, rg=0.78, rn=.15, rt=30, ln=.15, lt=30, lh_r=-0.062, lh_u=0.962, lh_f=0.186, le_r=-0.9, le_u=-0.3, le_f=-0.4, lw=20, lg=0.70,
              rf_r=0.075, rf_f=-0.03, rf_y=-6, lf_r=-0.080, lf_f=0.03, lf_y=8)
STOOPED = pose(hip_r=-0.022, hip_u=-0.006, hip_f=-0.03, pel_r=2, pel_y=-5, pel_p=2, spi_r=-3, spi_y=5, spi_p=16, head_y=-3, head_p=-9, head_r=3, rs=4, ls=4, rh_r=0.255, rh_u=0.850, rh_f=0.12, rw=14, rg=0.66, rn=.6, rt=14, lh_r=-0.250, lh_u=0.860, lh_f=0.10, lw=4, lg=0.40, ln=1, lt=6,
               rf_r=0.090, rf_f=0.05, rf_y=-12, lf_r=-0.085, lf_f=-0.04, lf_y=10)
BELTED = pose(hip_r=0.030, hip_u=0.003, hip_f=0.015, pel_r=-3, pel_y=9, pel_p=0, spi_r=3, spi_y=-7, spi_p=-3, head_y=-2, head_p=2, rh_r=0.292, rh_u=0.878, rh_f=0.07, rw=12, rg=0.85, rn=.4, rt=26, lh_r=-0.262, lh_u=0.880, lh_f=0.05, lw=2, lg=0.30, ln=1, lt=6,
              rf_r=0.100, rf_f=-0.03, rf_y=-9, lf_r=-0.115, lf_f=0.06, lf_y=12)
LOOPS["people_4_idle"] = (8.5, stand(FOLDED, 2, 16, 0.007, 0.9))
LOOPS["people_5_idle"] = (9.5, stand(STOOPED, 2, 20, 0.012, 2.3))
LOOPS["people_6_idle"] = (8.0, stand(BELTED, 2, -20, 0.009, 3.6))
# seated, the seat .46 m high under the hips: forearms on the thighs; upright in a pew with the head bowed; sunk to one side with a hand on the wound
SEATED = pose(hip_u=-0.41, hip_f=-0.06, hip_r=0, pel_r=0, pel_y=0, pel_p=-4, spi_r=2, spi_y=3, spi_p=26, head_y=0, head_p=-10, head_r=2, rs=3, ls=3, rh_r=0.085, rh_u=0.600, rh_f=0.400, re_r=1, re_u=-0.2, re_f=-0.3, rw=0, rg=0.45, rt=20, lh_r=-0.070, lh_u=0.585, lh_f=0.430, le_r=-1, le_u=-0.2, le_f=-0.3, lw=0, lg=0.35, lt=16,
              rf_r=0.170, rf_f=0.32, rf_y=-12, lf_r=-0.150, lf_f=0.40, lf_y=9)
PEW = pose(SEATED, pel_p=-6, spi_r=-2, spi_y=0, spi_p=10, head_p=20, head_r=5, rh_r=0.150, rh_u=0.688, rh_f=0.290, lh_r=-0.150, lh_u=0.688, lh_f=0.280, rg=0.08, lg=0.12, rf_r=0.120, rf_f=0.36, rf_y=-6, lf_r=-0.120, lf_f=0.37, lf_y=6)
SUNK = pose(SEATED, pel_p=-8, spi_r=9, spi_y=-6, spi_p=20, head_p=-2, head_r=-8, rs=6, rh_r=0.310, rh_u=0.520, rh_f=0.060, re_r=1, re_u=0, re_f=-0.6, rg=0.2, lh_r=-0.045, lh_u=0.765, lh_f=0.175, le_r=-1, le_u=-0.4, le_f=0, lg=0.40, rf_r=0.200, rf_f=0.50, rf_y=-16, lf_r=-0.140, lf_f=0.34, lf_y=8)


def sit(base, breaths, look, seed, deep=1.0):
    """As stand, but the hips stay on the seat and only the trunk breathes."""
    def f(t):
        a = 2 * math.pi * t; b = 0.5 - 0.5 * math.cos(a * breaths); g = max(0.0, math.sin(a + 2.2 * seed)) ** 3
        return pose(base, spi_p=base["spi_p"] - 2.0 * deep * b, spi_r=base["spi_r"] + 0.8 * math.sin(a + seed), rs=base["rs"] + 1.5 * deep * b, ls=base["ls"] + 1.5 * deep * b, head_y=base["head_y"] + look * g, head_p=base["head_p"] - 4 * g + 1.2 * math.sin(2 * a + seed), lh_u=base["lh_u"] + 0.004 * deep * b)
    return f


LOOPS["people_7_idle"] = (9.0, sit(SEATED, 2, 16, 0.6))
LOOPS["people_8_idle"] = (12.0, sit(PEW, 1, 5, 2.0, 0.5))
LOOPS["people_9_idle"] = (6.0, sit(SUNK, 3, 9, 1.1, 1.8))
# townspeople walk upright and in no hurry, arms close to the body
for _i, (_v, _p, _sw, _lean) in enumerate(((1.25, 1.06, .15, 2), (1.15, 1.12, .10, 3), (1.35, 1.02, .18, 1), (1.20, 1.08, .09, 2), (0.95, 1.22, .08, 13), (1.40, 1.04, .20, -1))):
    GAITS["people_%d_walk" % (_i + 1)] = (_v, dict(speed=_v, period=_p, duty=.62, lean=_lean, crouch=-.012, bounce=.018, lift=.09, swing=_sw, width=.095, twist=6, base=pose(EASY, kn=.12, hip_r=0, pel_r=0, spi_r=0, pel_y=0, spi_y=0, head_y=0, rh_r=(.285, .275, .30, .270, .28, .305)[_i], lh_r=-(.275, .285, .29, .275, .27, .30)[_i], rg=(.62, .45, .78, .55, .70, .85)[_i], lg=(.50, .66, .40, .72, .58, .45)[_i], rf_f=0, lf_f=0)))
# the bishop walks on the staff: it goes ahead of the left foot, the back bends over it, the censer swings after the step
_BW = gait(speed=1.6, period=1.24, duty=0.64, lean=13, crouch=-0.09, lift=0.07, swing=0, base=pose(DROWNED, **{k: v for k, v in _ST.items()}), twist=15, lurch=1.6)
def staff_walk(t):
    a = 2 * math.pi * t; return pose(_BW(t), rh_r=0.44, rh_u=1.24 + 0.03 * math.cos(2 * a), rh_f=0.30 + 0.15 * math.cos(a), ra_f=0.10 + 0.22 * math.cos(a), lh_r=-0.52, lh_u=0.98 + 0.06 * math.cos(2 * a - 1.4), lh_f=0.10 - 0.26 * math.cos(a - 0.9), lg=1)
LOOPS["staff_walk"] = (1.24, staff_walk)
# changed: the feelers hang low before him and drag after each step, the chained arm swings wide against them
_CW = gait(speed=1.6, period=1.30, duty=0.64, lean=17, crouch=-0.10, lift=0.07, swing=0, base=DROWNED, twist=18, lurch=2.4)
def claw_walk(t):
    a = 2 * math.pi * t; return pose(_CW(t), rh_r=0.44 + 0.10 * math.sin(a - 1.2), rh_u=0.92, rh_f=0.36 + 0.20 * math.cos(a - 0.9), re_r=1, re_u=-0.2, re_f=-0.4, rg=0.1, rn=0, lh_r=-0.54, lh_u=0.98 + 0.05 * math.cos(2 * a), lh_f=0.02 - 0.26 * math.cos(a - 0.7), lg=0.8)
LOOPS["claw_walk"] = (1.30, claw_walk)
# the feelers strike outwards and to the front, below the chin; the chained hand stays on its own side
_CL = dict(lh_r=-0.56, lh_u=1.06, lh_f=-0.06, le_r=-0.9, le_u=-0.4, le_f=-0.4, lg=1)
action("claw_melee_swing_heavy",
       (0.36, "s", pose(rh_r=0.78, rh_u=1.34, rh_f=-0.22, re_r=0.7, re_u=-0.5, re_f=-0.6, rg=0.1, pel_y=-34, spi_y=-34, head_y=60, spi_p=4, hip_u=-0.10, rf_r=0.24, lf_r=-0.18, **_CL)),
       (0.50, "i", pose(rh_r=0.52, rh_u=1.06, rh_f=0.66, re_r=0.9, re_u=-0.4, re_f=-0.1, rg=0, rw=-14, pel_y=-4, spi_y=0, head_y=2, spi_p=18, hip_u=-0.14, hip_f=0.10, rf_r=0.24, lf_r=-0.18, lf_f=0.30, **_CL)),
       (0.66, "o", pose(rh_r=0.34, rh_u=0.90, rh_f=0.62, re_r=0.9, re_u=-0.4, re_f=-0.1, rg=0.1, rw=-10, pel_y=10, spi_y=14, head_y=-20, spi_p=20, hip_u=-0.14, hip_f=0.10, rf_r=0.24, lf_r=-0.18, lf_f=0.30, **_CL)))
action("claw_throw_overhand",
       (0.36, "s", pose(rh_r=0.62, rh_u=1.66, rh_f=-0.12, re_r=1, re_u=-0.2, re_f=-0.2, rg=0.2, pel_y=-26, spi_y=-22, head_y=44, spi_p=-8, hip_f=-0.08, hip_u=-0.06, lf_f=0.24, **_CL)),
       (0.50, "i", pose(rh_r=0.46, rh_u=1.14, rh_f=0.70, re_r=1, re_u=-0.4, re_f=0, rg=0, rw=-16, pel_y=0, spi_y=8, head_y=-8, spi_p=18, hip_f=0.14, hip_u=-0.10, lf_f=0.34, rf_f=-0.24, **_CL)),
       (0.66, "o", pose(rh_r=0.40, rh_u=0.92, rh_f=0.60, re_r=1, re_u=-0.4, re_f=0, rg=0.1, rw=-10, pel_y=4, spi_y=12, head_y=-14, spi_p=24, hip_f=0.14, hip_u=-0.12, lf_f=0.34, rf_f=-0.24, **_CL)))
LOOPS["occult_scholar_idle"] = (3.6, scholar_idle)
LOOPS["gunfighter_idle"] = (2.8, breathe(GUNMAN, 0.9, 1.4))
LOOPS["zealot_idle"] = (2.0, zealot_idle)

S_RUN = pose(BOOK, spi_p=6, lh_f=0.30, lh_u=1.12, rh_f=0.10, rh_u=1.02, rg=0.3, head_p=2)          # book kept level, hunched into the wind
G_RUN = pose(rh_f=0.02, rh_u=0.86, rh_r=0.30, lh_f=0.14, lh_u=1.02, rg=0.75, lg=0.6, spi_p=14)      # low, gun hand trailing
Z_RUN = pose(rh_f=0.26, rh_u=1.12, lh_f=0.28, lh_u=1.12, rh_r=0.28, lh_r=-0.28, re_r=0.9, le_r=-0.9, re_u=-0.7, le_u=-0.7, rg=1, lg=1, rs=8, ls=8, spi_p=16)  # fists up, rolling shoulders
for _c, _base, _speed, _period, _kw in (
        ("occult_scholar", S_RUN, 4.8, 0.66, dict(lean=8, crouch=-0.05, bounce=0.05, swing=0.12, lift=0.20, twist=6)),
        ("gunfighter", G_RUN, 5.5, 0.54, dict(lean=24, crouch=-0.17, bounce=0.03, swing=0.24, lift=0.24, twist=12, elbow=0.06)),
        ("zealot", Z_RUN, 4.6, 0.68, dict(lean=14, crouch=-0.13, bounce=0.085, swing=0.16, lift=0.20, twist=16, lurch=0.9, width=0.17))):
    GAITS[_c + "_run"] = (_speed, dict(speed=_speed, period=_period, duty=0.36, base=_base, **_kw))
    _side = dict(_kw, lean=_kw["lean"] * 0.5, lift=0.13, swing=0.08, crouch=_kw["crouch"] - 0.03, width=0.15, twist=4, lurch=0.0)
    GAITS[_c + "_strafe_l"] = (_speed * 0.85, dict(speed=_speed * 0.85, period=0.54, duty=0.40, heading=-90, base=_base, **_side))
    GAITS[_c + "_strafe_r"] = (_speed * 0.85, dict(speed=_speed * 0.85, period=0.54, duty=0.40, heading=90, base=_base, **_side))
    GAITS[_c + "_run_back"] = (_speed * 0.75, dict(speed=_speed * 0.75, period=0.56, duty=0.42, heading=180, base=_base, **dict(_side, width=_kw.get("width", 0.10))))


def roll(tuck, start=0.12, stand=0.80, end=S, high=0.0):
    """A forward roll with the hands held at `tuck`, measured on the upright chest."""
    tuck = pose(tuck, rc=1, lc=1)
    return [(0.0, "s", S),
            (start, "s", pose(tuck, hip_u=-0.40 + high, spi_p=52, pel_p=20, head_p=30, body_p=25, rf_u=0.02, lf_f=0.16)),
            (0.38, "l", pose(tuck, hip_u=-0.62 + high, spi_p=80, pel_p=30, head_p=40, body_p=165, rf_f=0.22, rf_u=0.18, lf_f=0.28, lf_u=0.18)),
            (0.62, "l", pose(tuck, hip_u=-0.58 + high, spi_p=70, pel_p=24, head_p=30, body_p=305, rf_f=0.10, rf_u=0.10, lf_f=0.24, lf_u=0.08)),
            (stand, "o", pose(end, rc=1, lc=1, body_p=360, hip_u=end["hip_u"] - 0.20, spi_p=end["spi_p"] + 14)),
            (1.0, "s", pose(end, body_p=360))]


ACTIONS["dodge_roll"] = roll(pose(rh_r=0.16, rh_u=1.02, rh_f=0.38, re_r=0.8, re_u=-0.5, re_f=-0.3, rg=0.8, lh_r=-0.16, lh_u=1.02, lh_f=0.38, le_r=-0.8, le_u=-0.5, le_f=-0.3, lg=0.8))

# Scholar: a stumble with the book clutched to the chest. Gunfighter: a fast roll that comes up crouched and aiming.
# Zealot: one heavy shoulder drop, fists in, straight back on guard.
CLUTCH = pose(lh_r=0.02, lh_u=1.20, lh_f=0.20, le_r=-0.9, le_u=-0.5, le_f=0, lg=0.8, rh_r=0.0, rh_u=1.12, rh_f=0.24, re_r=0.9, re_u=-0.5, re_f=0, rg=0.8)
ACTIONS["occult_scholar_dodge_roll"] = roll(CLUTCH, 0.18, 0.84, pose(SCHOLAR, spi_p=16, hip_f=0.05, rh_r=0.46, rh_u=1.10, rh_f=0.16))
ACTIONS["gunfighter_dodge_roll"] = roll(pose(rh_r=0.16, rh_u=0.80, rh_f=0.40, rg=0.8, lh_r=-0.18, lh_u=0.62, lh_f=0.36), 0.09, 0.72, pose(SHOOT, hip_u=-0.26, spi_p=14, rh_u=1.20, rf_f=-0.24, lf_f=0.26, lf_y=10))
ACTIONS["zealot_dodge_roll"] = roll(pose(BOXER, rh_u=1.20, lh_u=1.20, rh_f=0.24, lh_f=0.26), 0.14, 0.78, BOXER)

ACTIONS["occult_scholar_hit_light"] = [(0.0, "s", SCHOLAR), (0.25, "o", pose(SCHOLAR, spi_p=-16, spi_r=8, head_p=8, head_r=14, hip_f=-0.12, hip_u=-0.07, rh_r=0.13, rh_u=1.60, rh_f=0.16, re_r=1, re_u=0, re_f=0.1, rg=0.2)),
                                       (0.55, "s", pose(SCHOLAR, spi_p=6, head_p=20, head_r=8, rh_r=0.13, rh_u=1.60, rh_f=0.16, re_r=1, re_u=0, re_f=0.1, rg=0.2)), (1.0, "s", SCHOLAR)]
ACTIONS["gunfighter_hit_light"] = [(0.0, "s", GUNMAN), (0.22, "o", pose(GUNMAN, pel_y=20, spi_y=24, spi_p=8, head_y=-30, head_p=18, hip_f=-0.14, rf_f=-0.30, rh_f=-0.06, rh_r=0.42, lh_r=-0.36, lh_u=1.14)), (1.0, "s", GUNMAN)]
ACTIONS["zealot_hit_light"] = [(0.0, "s", BOXER), (0.18, "o", pose(BOXER, head_y=-24, head_r=-10, head_p=-6, spi_p=17)), (0.5, "s", pose(BOXER, head_y=20, head_p=-18)), (1.0, "s", BOXER)]

# the farmer carries his fork upright beside him, tines up, and the bucket clear of the leg
FORKED = pose(DROWNED, rh_r=0.40, rh_u=1.02, rh_f=0.16, re_r=1, re_u=-0.4, re_f=-0.4, rg=.95, rn=0, ra=1, ra_r=0.12, ra_u=1, ra_f=0.10, lh_r=-0.47, lh_u=0.84, lh_f=0.04, le_r=-0.8, le_u=0, le_f=-0.6, lg=.95, ln=0)
# the hook is carried beside the leg, its iron forward and down, clear of the coat
HOOKED = pose(DROWNED, rh_r=0.47, rh_u=0.90, rh_f=0.12, re_r=0.8, re_u=-0.1, re_f=-0.6, ra=1, ra_r=0.30, ra_u=-0.45, ra_f=0.80, rg=.85)
LOOPS["pole_idle"] = (3.2, breathe(HOOKED, 0.4, 4.0))
GAITS["pole_walk"] = (GAITS["shamble"][0], dict(GAITS["shamble"][1], base=HOOKED, swing=.03))
GAITS["pole_run"] = (GAITS["lurch"][0], dict(GAITS["lurch"][1], base=HOOKED, swing=.05))
LOOPS["fork_idle"] = (3.2, breathe(FORKED, 0.4, 3.0))
GAITS["fork_walk"] = (GAITS["shamble"][0], dict(GAITS["shamble"][1], base=FORKED, swing=.03))
GAITS["fork_run"] = (GAITS["lurch"][0], dict(GAITS["lurch"][1], base=FORKED, swing=.05))
for _n, (_v, _kw) in GAITS.items():
    LOOPS[_n] = (_kw["period"], gait(**_kw))
SPEEDS = {n: v for n, (v, _) in GAITS.items()}
