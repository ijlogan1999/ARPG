"""build_clips.py - clips for the creatures that do not use the humanoid rig (rats, crawler, heifer, whelp, Colour, moths).

  blender -b --factory-startup -P tools/blender/creatures/build_clips.py -- [--sheet folder] [--no-export] [--only id,id]

Writes Assets/Art/Creatures/<id>/A_<id>_<clip>.fbx and the "clips" list of creature_manifest.json. Clips: idle, move,
attack, cast, stagger, death. Actions are 1 s long with the hit at 0.5 s, like the shared humanoid clips.
A pose is {bone: (turn_x, turn_y, turn_z, move_left, move_forward, move_up)} in degrees and metres, about world axes on top
of the parent's motion. +x turns a leg back and a head down, +z turns to the creature's left.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "characters"))
import charbuild  # noqa: E402

FPS = 30
MANIFEST = os.path.join(REPO, "Assets/Art/Creatures/creature_manifest.json")
TAU = 2 * math.pi
sin = lambda t: math.sin(TAU * t)
cos = lambda t: math.cos(TAU * t)


def ease(t, kind="s"):
    t = max(0.0, min(1.0, t))
    return {"s": t * t * (3 - 2 * t), "i": t ** 2.4, "o": 1 - (1 - t) ** 2.4, "l": t}[kind]


def strike(t, top=0.38, hit=0.5, hold=0.68):
    """(wind-up 0..1, blow 0..1): the wind-up rises, turns into the blow at the hit, and both settle at the end."""
    if t < top:
        return ease(t / top), 0.0
    if t < hit:
        k = ease((t - top) / (hit - top), "i")
        return 1 - k, k
    if t < hold:
        return 0.0, 1.0
    return 0.0, 1 - ease((t - hold) / (1 - hold))


def add(p, bone, x=0.0, y=0.0, z=0.0, left=0.0, fwd=0.0, up=0.0):
    a = p.get(bone, (0,) * 6)
    p[bone] = tuple(u + v for u, v in zip(a, (x, y, z, left, fwd, up)))


# ---------------------------------------------------------------- four legs
class Quad:
    def __init__(self, bones, height, speed, period, amp, stiff=False):
        self.b, self.h, self.speed, self.period, self.amp, self.stiff = bones, height, speed, period, amp, stiff
        self.neck = [b for b in bones if b.startswith("neck")]
        self.spine = [b for b in bones if b.startswith("spine")]
        self.tail = [b for b in bones if b.startswith("tail")]
        self.long = "leg_fl_03" in bones

    def legs(self, p, t, amp):
        for leg, ph in (("fl", 0.0), ("br", 0.06), ("fr", 0.5), ("bl", 0.56)):
            u = (t + ph) % 1
            swing = max(0.0, math.sin(TAU * (u - 0.5))) if u > 0.5 else 0.0
            add(p, f"leg_{leg}_01", x=-amp * cos(u))
            if leg[0] == "f":
                add(p, f"leg_{leg}_02", x=-amp * 0.5 * swing)
                if self.long:
                    add(p, f"leg_{leg}_03", x=amp * 2.2 * swing)
            else:
                add(p, f"leg_{leg}_02", x=amp * 1.0 * swing)
                if self.long:
                    add(p, f"leg_{leg}_03", x=-amp * 1.3 * swing)

    def wag(self, p, t, amount):
        for i, b in enumerate(self.tail):
            add(p, b, z=amount / len(self.tail) * 3 * math.sin(TAU * t - i * 0.7))

    def head(self, p, x, z=0.0, jaw=0.0):
        for b in self.neck + ["head"]:
            add(p, b, x=x / (len(self.neck) + 1), z=z / (len(self.neck) + 1))
        add(p, "jaw", x=jaw)

    def idle(self, t):
        p = {}
        self.head(p, 3 * sin(t), 0 if self.stiff else 5 * sin(t))
        self.wag(p, t, 0 if self.stiff else 10)
        add(p, self.spine[-1], x=1.2 * sin(t))
        return p

    def move(self, t):
        p = {}
        self.legs(p, t, self.amp)
        add(p, "pelvis", up=0.03 * self.h * cos(2 * t), z=3 * sin(t))
        for b in self.spine:
            add(p, b, z=-3 * sin(t) / len(self.spine))
        self.head(p, 5 * cos(2 * t + 0.1))
        self.wag(p, t, 14)
        return p

    def attack(self, t):
        w, s = strike(t)
        p = {}
        add(p, "pelvis", fwd=self.h * (0.28 * s - 0.16 * w), up=-self.h * 0.10 * w)
        self.head(p, 34 * w - 30 * s, jaw=10 * w + 26 * s * (1 - ease((t - 0.52) / 0.1)))
        for leg in ("fl", "fr"):
            add(p, f"leg_{leg}_01", x=16 * w - 34 * s)
        for leg in ("bl", "br"):
            add(p, f"leg_{leg}_01", x=-12 * w + 26 * s)
        self.wag(p, t, 12)
        return p

    def cast(self, t):
        w, s = strike(t, hold=0.8)
        p = {}
        self.head(p, 26 * w - 44 * s, jaw=30 * s)
        add(p, self.spine[-1], x=8 * w - 10 * s)
        add(p, "pelvis", up=-self.h * 0.06 * w)
        return p

    def stagger(self, t):
        k = ease(t / 0.15, "o") * (1 - ease((t - 0.6) / 0.4))
        p = {}
        add(p, "pelvis", fwd=-0.14 * self.h * k, up=-0.12 * self.h * k, y=8 * k)
        self.head(p, 20 * k, 26 * k * sin(t * 1.5))
        for leg, s in (("fl", 1), ("fr", -1), ("bl", 1), ("br", -1)):
            add(p, f"leg_{leg}_01", x=-14 * k, y=-9 * s * k)
        return p

    def death(self, t):
        k = ease(t / 0.55, "i")
        q = ease((t - 0.5) / 0.3, "o")
        p = {}
        add(p, "pelvis", y=86 * k, up=-self.h * 0.72 * k, left=-0.2 * self.h * k)
        self.head(p, 18 * k - 10 * q, 20 * q)
        for leg, a in (("fl", -14), ("fr", 22), ("bl", 20), ("br", -12)):
            add(p, f"leg_{leg}_01", x=a * k)
            add(p, f"leg_{leg}_02", x=(24 if leg[0] == "b" else -16) * q)
        return p


# ---------------------------------------------------------------- six limbs
class Crawler:
    speed, period, h = 4.2, 0.62, 0.5
    LIMBS = [(a + "_" + s, sx, ph) for a, off in (("limbA", 0.0), ("limbB", 0.5), ("limbC", 0.0)) for s, sx, ph in (("l", 1, off), ("r", -1, off + 0.5))]
    SPINE = [f"spine_{i:02d}" for i in range(1, 7)]

    def idle(self, t):
        p = {}
        for i, (l, sx, ph) in enumerate(self.LIMBS):
            add(p, l + "_01", y=-sx * 2 * sin(t + i * 0.17))
        add(p, "face", x=6 * sin(t), z=8 * sin(2 * t))
        add(p, "jaw", x=5 + 5 * sin(3 * t))
        return p

    def move(self, t):
        p = {}
        for l, sx, ph in self.LIMBS:
            u = (t + ph) % 1
            lift = max(0.0, math.sin(TAU * (u - 0.5))) if u > 0.5 else 0.0
            add(p, l + "_01", z=-sx * 24 * cos(u), y=-sx * 20 * lift)
            add(p, l + "_03", y=-sx * 22 * lift)
        for i, b in enumerate(self.SPINE):
            add(p, b, z=4 * math.sin(TAU * t - i * 0.9))
        add(p, "face", z=6 * sin(2 * t))
        return p

    def attack(self, t):
        w, s = strike(t)
        p = {}
        for b in self.SPINE[3:]:
            add(p, b, x=-24 * w + 7 * s)
        add(p, "spine_01", fwd=0.30 * s - 0.18 * w)
        for l, sx, _ in self.LIMBS[:2]:
            add(p, l + "_01", y=-sx * 44 * w + sx * 6 * s, z=-sx * 40 * s)
            add(p, l + "_03", y=-sx * 40 * w)
        add(p, "jaw", x=30 * (w + s))
        return p

    def cast(self, t):
        return self.attack(t)

    def stagger(self, t):
        k = ease(t / 0.15, "o") * (1 - ease((t - 0.6) / 0.4))
        p = {}
        for b in self.SPINE[3:]:
            add(p, b, x=-13 * k, z=9 * k * sin(2 * t))
        for l, sx, _ in self.LIMBS:
            add(p, l + "_01", y=-sx * 14 * k)
        add(p, "spine_01", fwd=-0.25 * k)
        return p

    def death(self, t):
        k, q = ease(t / 0.5, "i"), ease((t - 0.35) / 0.4)
        p = {}
        add(p, "spine_01", y=178 * k, up=0.30 * math.sin(math.pi * k) + 0.12 * k - 0.30 * k)
        for i, (l, sx, _) in enumerate(self.LIMBS):
            add(p, l + "_01", y=-sx * 26 * k * (1 - q) - sx * 34 * q, z=(8 if i % 2 else -8) * q)
            add(p, l + "_02", y=sx * 46 * q)
            add(p, l + "_03", y=sx * 40 * q)
        return p

    def mount(self, k, t=0.0):
        """The pose of a skeleton on its stand (k = 1): reared up, forelimbs spread, as a wired exhibit."""
        p = {}
        for b in self.SPINE[2:]:
            add(p, b, x=-19 * k)
        add(p, "spine_01", x=4 * k, up=0.06 * k)
        for i, (l, sx, _) in enumerate(self.LIMBS):
            if i < 2:
                add(p, l + "_01", y=-sx * 26 * k, z=-sx * 24 * k)
                add(p, l + "_02", y=-sx * 18 * k)
                add(p, l + "_03", y=-sx * 34 * k)
            elif i < 4:
                add(p, l + "_01", y=sx * 12 * k, z=sx * 8 * k)
        add(p, "face", z=12 * k)
        return p

    def awaken(self, t):
        """Frame 0 is the exhibit. It rattles, folds up small, and drops onto its limbs."""
        k = 1 - ease((t - 0.45) / 0.45)
        rattle = ease(t / 0.12) * (1 - ease((t - 0.5) / 0.2))
        p = self.mount(k)
        for i, b in enumerate(self.SPINE):
            add(p, b, z=5 * rattle * math.sin(t * 95 + i * 2.1), y=4 * rattle * math.sin(t * 80 + i * 1.3))
        for i, (l, sx, _) in enumerate(self.LIMBS):
            add(p, l + "_01", y=-sx * 9 * rattle * math.sin(t * 88 + i * 1.7) - sx * 20 * math.sin(math.pi * ease((t - 0.45) / 0.5)))
            add(p, l + "_03", y=-sx * 12 * rattle * math.sin(t * 101 + i))
        add(p, "jaw", x=30 * ease((t - 0.3) / 0.2) * (1 - ease((t - 0.85) / 0.15)))
        return p


# ---------------------------------------------------------------- the museum's great skeleton
class Unclassified:
    speed, period, h = 3.2, 0.9, 1.3
    LIMBS = [(a + "_" + s, sx, ph) for a, off in (("limbA", 0.0), ("limbB", 0.3), ("limbC", 0.6), ("limbD", 0.85)) for s, sx, ph in (("l", 1, off), ("r", -1, off + 0.5))]
    SPINE = [f"spine_{i:02d}" for i in range(1, 8)]
    TAIL = [f"tail_{i:02d}" for i in range(1, 5)]

    def sway(self, p, t, k=1.0):
        for i, b in enumerate(self.TAIL):
            add(p, b, z=6 * k * math.sin(TAU * t - i * 0.8), x=2 * k * math.sin(TAU * t * 2 - i))

    def idle(self, t):
        p = {}
        for i, (l, sx, _) in enumerate(self.LIMBS):
            add(p, l + "_01", y=-sx * 2 * sin(t + i * 0.13))
        add(p, "spine_04", up=0.03 * sin(t))
        add(p, "neck_01", x=4 * sin(t), z=5 * cos(t))
        add(p, "skull", z=6 * cos(t + 0.1), y=4 * sin(t))
        add(p, "jaw", x=8 + 6 * sin(3 * t))
        self.sway(p, t)
        return p

    def move(self, t):
        p = {}
        for l, sx, ph in self.LIMBS:
            u = (t + ph) % 1
            lift = max(0.0, math.sin(TAU * (u - 0.5))) if u > 0.5 else 0.0
            add(p, l + "_01", z=-sx * 18 * cos(u), y=-sx * 17 * lift)
            add(p, l + "_03", y=-sx * 20 * lift)
        for i, b in enumerate(self.SPINE):
            add(p, b, z=3.5 * math.sin(TAU * t - i * 0.8))
        add(p, "neck_01", x=6, z=-4 * math.sin(TAU * t - 5))
        add(p, "jaw", x=10)
        self.sway(p, t, 1.6)
        return p

    def attack(self, t):
        """The lunge: gathers itself backwards and throws its whole length forward, jaws first."""
        w, s = strike(t)
        p = {}
        add(p, "spine_01", fwd=-0.75 * w + 0.7 * s, up=-0.12 * w)
        for b in self.SPINE[4:]:
            add(p, b, x=-13 * w + 3 * s)
        add(p, "neck_01", x=20 * w - 4 * s)
        add(p, "neck_02", x=18 * w - 12 * s)
        add(p, "jaw", x=34 * w + 10 * s)
        for l, sx, _ in self.LIMBS:
            front = l[4] in "AB"
            add(p, l + "_01", z=-sx * (30 if front else 16) * s + sx * 20 * w, y=-sx * (26 if front else 4) * w)
            add(p, l + "_03", y=-sx * (24 if front else 0) * w)
        for b in self.TAIL:
            add(p, b, x=-12 * w + 4 * s)
        return p

    def sweep(self, t):
        """The tail comes round: the body coils one way, then whips back the other."""
        w, s = strike(t, hold=0.72)
        p = {}
        for b in self.SPINE:
            add(p, b, z=-7 * w + 9 * s)
        for i, b in enumerate(self.TAIL):
            add(p, b, z=-24 * w + 34 * s, x=-6 * w)
        add(p, "neck_01", z=16 * w - 18 * s)
        add(p, "skull", z=16 * w - 18 * s)
        add(p, "jaw", x=18 * (w + s))
        for l, sx, _ in self.LIMBS:
            add(p, l + "_01", y=-sx * 7 * w, z=-6 * w + 9 * s)
        return p

    def cast(self, t):
        """It rears, shakes loose what is not fastened, and stamps."""
        w, s = strike(t, top=0.34, hit=0.5, hold=0.62)
        p = {}
        shake = w * math.sin(t * 90)
        for i, b in enumerate(self.SPINE[2:]):
            add(p, b, x=-13 * w + 2 * s, z=3 * shake * math.sin(i * 1.9 + 1))
        add(p, "neck_01", x=22 * w)
        add(p, "neck_02", x=18 * w - 10 * s)
        add(p, "jaw", x=36 * w + 12 * s)
        add(p, "spine_01", up=-0.1 * w - 0.08 * s)
        for l, sx, _ in self.LIMBS:
            if l[4] in "AB":
                add(p, l + "_01", y=-sx * 38 * w + sx * 6 * s, z=-sx * 14 * w)
                add(p, l + "_02", y=-sx * 14 * w)
                add(p, l + "_03", y=-sx * 26 * w)
            else:
                add(p, l + "_01", y=sx * 8 * w)
        self.sway(p, t * 2, 1 + w)
        return p

    def stagger(self, t):
        k = ease(t / 0.15, "o") * (1 - ease((t - 0.6) / 0.4))
        p = {}
        add(p, "spine_01", fwd=-0.3 * k, up=-0.26 * k)
        for b in self.SPINE[3:]:
            add(p, b, z=6 * k * sin(2 * t), x=4 * k)
        for l, sx, _ in self.LIMBS:
            add(p, l + "_01", y=-sx * 13 * k)
            add(p, l + "_03", y=sx * 10 * k)
        add(p, "skull", y=24 * k, z=16 * k * sin(2 * t))
        add(p, "jaw", x=26 * k)
        return p

    def death(self, t):
        """The wire gives way: legs splay, the cage drops, the skull rolls to one side."""
        k, q = ease(t / 0.55, "i"), ease((t - 0.3) / 0.5)
        p = {}
        add(p, "spine_01", up=-0.62 * k, x=5 * k)
        for i, b in enumerate(self.SPINE):
            add(p, b, z=(9 if i % 2 else -8) * k, y=(5 if i % 2 else -4) * k)
        for i, (l, sx, _) in enumerate(self.LIMBS):
            add(p, l + "_01", y=-sx * (24 + 5 * (i % 3)) * k + sx * 52 * q, z=(16 if i % 2 else -14) * q)
            add(p, l + "_02", y=sx * 28 * q)
            add(p, l + "_03", y=-sx * 40 * q)
        for i, b in enumerate(self.TAIL):
            add(p, b, x=(7 if i < 2 else -3) * k, z=12 * k)
        add(p, "neck_01", x=16 * k)
        add(p, "neck_02", x=10 * k)
        add(p, "skull", y=55 * q, z=22 * q)
        add(p, "jaw", x=34 * q)
        return p

    def mount(self, k):
        """On its stand: the front third raised, neck arched, forelegs lifted like a rearing horse, tail in a curve."""
        p = {}
        for b in self.SPINE[3:]:
            add(p, b, x=-12 * k)
        add(p, "neck_01", x=16 * k)
        add(p, "neck_02", x=22 * k)
        add(p, "skull", x=10 * k, z=14 * k)
        for l, sx, _ in self.LIMBS:
            if l[4] == "A":
                add(p, l + "_01", y=-sx * 22 * k, z=-sx * 26 * k)
                add(p, l + "_03", y=-sx * 38 * k)
            elif l[4] == "B":
                add(p, l + "_01", y=sx * 10 * k, z=-sx * 10 * k)
                add(p, l + "_02", y=sx * 14 * k)
        for i, b in enumerate(self.TAIL):
            add(p, b, x=-9 * k, z=10 * k)
        return p

    def awaken(self, t):
        """Frame 0 is the exhibit. The head turns first; then all of it shakes, tears free and comes down on its feet."""
        k = 1 - ease((t - 0.62) / 0.22, "i")
        look = ease(t / 0.18) * (1 - ease((t - 0.7) / 0.2))
        rattle = ease((t - 0.18) / 0.15) * (1 - ease((t - 0.72) / 0.15))
        land = math.sin(math.pi * max(0.0, min(1.0, (t - 0.8) / 0.2)))
        p = self.mount(k)
        add(p, "skull", z=-30 * look, y=14 * look)
        add(p, "jaw", x=34 * ease((t - 0.4) / 0.2) * (1 - ease((t - 0.9) / 0.1)))
        for i, b in enumerate(self.SPINE + self.TAIL):
            add(p, b, z=2.6 * rattle * math.sin(t * 120 + i * 2.1), y=2.6 * rattle * math.sin(t * 97 + i * 1.3))
        for i, (l, sx, _) in enumerate(self.LIMBS):
            add(p, l + "_01", y=-sx * 5 * rattle * math.sin(t * 110 + i * 1.7) - sx * 8 * land)
            add(p, l + "_03", y=sx * 8 * land)
        add(p, "spine_01", up=-0.16 * land)
        return p


# ---------------------------------------------------------------- the Colour: a veil with six arms
class Colour:
    speed, period, h = 2.4, 2.4, 3.0
    ARMS = [(a + s, sx, i) for i, a in enumerate(("armA", "armB", "armC")) for s, sx in (("_l", 1), ("_r", -1))]

    def drift(self, t, amount=1.0):
        p = {}
        for i in range(1, 5):
            add(p, f"spine_{i:02d}", x=3 * amount * math.sin(TAU * t - i * 0.8), y=3 * amount * math.cos(TAU * t - i * 0.8))
        for a, sx, i in self.ARMS:
            for j in (1, 2, 3):
                add(p, f"{a}_{j:02d}", y=-sx * 9 * amount * math.sin(TAU * t - i * 0.9 - j * 0.7), z=6 * amount * math.cos(TAU * t - i - j))
        add(p, "column", up=0.06 * amount * sin(t))
        return p

    def idle(self, t):
        return self.drift(t)

    def move(self, t):
        p = self.drift(t, 1.3)
        add(p, "spine_01", x=9)
        return p

    def attack(self, t):
        w, s = strike(t, hold=0.75)
        p = self.drift(t, 0.5 * (1 - max(w, s)))
        for a, sx, i in self.ARMS:
            add(p, a + "_01", y=-sx * (46 - 24 * i) * w, z=-sx * 62 * s)
            add(p, a + "_02", z=-sx * 22 * s)
        add(p, "spine_02", x=-12 * w + 16 * s)
        add(p, "column", up=0.25 * w)
        return p

    def cast(self, t):
        w, s = strike(t, hold=0.75)
        p = self.drift(t, 0.4)
        for a, sx, i in self.ARMS:
            add(p, a + "_01", y=-sx * (52 - 20 * i) * s + sx * 30 * w)
        add(p, "head", x=-26 * s)
        add(p, "column", up=0.35 * s - 0.15 * w)
        return p

    def stagger(self, t):
        k = ease(t / 0.1, "o") * (1 - ease((t - 0.5) / 0.5))
        p = self.drift(3 * t, 1 + 3 * k)
        add(p, "spine_01", x=-16 * k)
        return p

    def death(self, t):
        k = ease(t / 0.8)
        p = self.drift(2 * t, 1 - k)
        add(p, "column", up=-1.9 * k)
        for i in range(1, 5):
            add(p, f"spine_{i:02d}", x=(26 if i % 2 else -10) * k, up=-0.32 * k)
        for a, sx, i in self.ARMS:
            add(p, a + "_01", y=sx * 74 * k)
            add(p, a + "_02", y=sx * 30 * k)
        return p


# ---------------------------------------------------------------- the moths: a cloud that keeps a shape
class Moths:
    speed, period, h = 3.8, 2.0, 1.5
    REST = [(0.75, 0.0, 1.0), (0.53, 0.53, 1.7), (0.0, 0.75, 1.0), (-0.53, 0.53, 1.7), (-0.75, 0.0, 1.0), (-0.53, -0.53, 1.7), (0.0, -0.75, 1.0), (0.53, -0.53, 1.7)]

    def cloud(self, turns, spread=1.0, up=0.0, wave=0.12, t=0.0, fwd=0.0):
        p = {}
        for i, (x, y, z) in enumerate(self.REST):
            a = TAU * turns
            nx, ny = (x * math.cos(a) - y * math.sin(a)) * spread, (x * math.sin(a) + y * math.cos(a)) * spread
            nz = 1.35 + (z - 1.35) * spread + wave * math.sin(TAU * (2 * t) + i * 1.9) + up
            add(p, f"cloud_{i + 1:02d}", left=nx - x, fwd=-(ny - y) + fwd, up=nz - z, z=360 * turns)
        add(p, "cloud_core", up=up, fwd=fwd)
        return p

    def idle(self, t):
        return self.cloud(t, t=t)

    def move(self, t):
        return self.cloud(t, 0.85, t=t, fwd=0.15)

    def attack(self, t):
        w, s = strike(t)
        return self.cloud(t, 1 + 0.6 * w - 0.65 * s, t=t, fwd=0.7 * s - 0.2 * w)

    def cast(self, t):
        w, s = strike(t, hold=0.75)
        return self.cloud(t, 1 - 0.6 * w + 0.9 * s, t=t, up=0.4 * w)

    def stagger(self, t):
        k = ease(t / 0.12, "o") * (1 - ease((t - 0.4) / 0.6))
        return self.cloud(0, 1 + 0.8 * k, t=t)

    def death(self, t):
        p = self.cloud(0.3 * ease(t, "o"), 1 + 0.7 * ease(t, "o"), t=t * 0.5)
        for i in range(8):
            k = ease((t - 0.05 * (i % 4)) / 0.7, "i")
            add(p, f"cloud_{i + 1:02d}", up=-(self.REST[i][2] + 0.1 - 0.06) * k)
        add(p, "cloud_core", up=-1.3 * ease(t / 0.8, "i"))
        return p


CREATURES = {
    "enemy_wall_rats": lambda b: Quad(b, 0.08, 6.0, 0.24, 38),
    "enemy_blighted_heifer": lambda b: Quad(b, 1.3, 3.5, 0.66, 24),
    "enemy_unseen_angle_whelp": lambda b: Quad(b, 0.95, 7.0, 0.42, 36, stiff=True),
    "enemy_lath_crawler": lambda b: Crawler(),
    "enemy_elite_unclassified": lambda b: Unclassified(),
    "enemy_unseen_colour_that_walks": lambda b: Colour(),
    "enemy_hue_moth_swarm": lambda b: Moths(),
}
CLIPS = ("idle", "move", "attack", "cast", "stagger", "death")
EXTRA = {"enemy_lath_crawler": ("awaken",), "enemy_elite_unclassified": ("sweep", "awaken")}  # frame 0 of awaken = the pose on a museum stand


class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.par = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"

    def key(self, p, frame, last):
        unknown = [b for b in p if b not in self.rest]
        if unknown:
            raise KeyError(unknown)
        M = {}
        for b in self.arm.data.bones:
            n = b.name
            par = self.par[n]
            follow = self.rest[n].copy() if par is None else M[par] @ self.rest[par].inverted() @ self.rest[n]
            m = follow.copy()
            if n in p:
                x, y, z, left, fwd, up = p[n]
                r = Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")
                m = (r @ follow.to_3x3()).to_4x4()
                m.translation = follow.to_translation() + Vector((left, -fwd, up))
            M[n] = m
            local = follow.inverted() @ m
            pb = self.arm.pose.bones[n]
            q = local.to_quaternion()
            if n in last and last[n].dot(q) < 0:
                q = -q
            last[n] = q.copy()
            pb.rotation_quaternion = q
            pb.location = local.to_translation()
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            pb.keyframe_insert("location", frame=frame)


def load(cid):
    import bl
    bl.reset_scene()
    bpy.ops.import_scene.fbx(filepath=os.path.join(REPO, f"Assets/Art/Creatures/{cid}/{cid}.fbx"))
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    return arm, CREATURES[cid]([b.name for b in arm.data.bones])


def length_of(maker, clip):
    return maker.period if clip == "move" else 2.4 if clip == "idle" else 1.6 if clip == "awaken" else 1.0


def sheet(folder, cid):
    import numpy as np
    import preview
    arm, maker = load(cid)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in meshes:
        o.hide_render = "_LOD1" in o.name
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    size = max((max(q[i] for q in pts) - min(q[i] for q in pts)) for i in range(3))
    rig = Rig(arm)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 190, 150
    sc.render.image_settings.file_format = "PNG"
    tgt = Vector((0, 0, max(q.z for q in pts) * 0.45))
    sc.camera = preview._camera("C", tgt + Vector((-4.6, -3.2, 3.0)) * max(1, size), tgt, ortho=size * 1.7)
    rows = []
    tmp = os.path.join(folder, "cell.png")
    for c in CLIPS + EXTRA.get(cid, ()):
        row = []
        for k in range(6):
            t = k / 6 if c in ("idle", "move") else k / 5 if c == "awaken" else (0.18, 0.36, 0.5, 0.6, 0.8, 1.0)[k]
            rig.key(getattr(maker, c)(t), 1, {})
            bpy.context.view_layer.update()
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True)
            row.append(preview._load_px(tmp))
        rows.append(np.concatenate(row, axis=1))
    preview.save_png(np.concatenate(rows[::-1], axis=0), os.path.join(folder, cid + "_clips.png"))
    os.remove(tmp)


def export(cid):
    out = []
    for clip in CLIPS + EXTRA.get(cid, ()):
        arm, maker = load(cid)
        for o in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
            bpy.data.objects.remove(o, do_unlink=True)
        rig = Rig(arm)
        length = length_of(maker, clip)
        frames = max(8, round(length * FPS))
        arm.animation_data_create()
        arm.animation_data.action = bpy.data.actions.new(f"A_{cid}_{clip}")
        last = {}
        for i in range(frames + 1):
            rig.key(getattr(maker, clip)(i / frames), i * length * FPS / frames, last)
        sc = bpy.context.scene
        sc.render.fps, sc.frame_start, sc.frame_end = FPS, 0, max(1, round(length * FPS))
        path = f"Assets/Art/Creatures/{cid}/A_{cid}_{clip}.fbx"
        charbuild.export_fbx(os.path.join(REPO, path), [], arm, bake_anim=True)
        out.append(dict(id=f"A_{cid}_{clip}", clip=clip, file=path, length_s=round(sc.frame_end / FPS, 4), loop=clip in ("idle", "move"),
                        speed_mps=maker.speed if clip == "move" else None))
        print("[clips]", cid, clip)
    return out


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    ids = opt("--only").split(",") if opt("--only") else list(CREATURES)
    if opt("--sheet"):
        for cid in ids:
            sheet(opt("--sheet"), cid)
    if "--no-export" in args:
        return
    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)
    for cid in ids:
        made = export(cid)
        for c in manifest["creatures"]:
            for v in c["variants"]:
                if v["file"].endswith(f"/{cid}.fbx"):
                    v["clips"] = made
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)


main()
