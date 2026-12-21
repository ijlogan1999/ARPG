"""anatomy.py - landmark table + SDF body for the shared humanoid.

One landmark table drives both the body mesh and the armature, so joints always
sit inside the flesh they deform.  Two body variants:  'male' (1.80 m) and
'female' (1.70 m).  Per-character height is a uniform scale of the variant
(ART_DIRECTION 9.1: scale the mesh; every character gets its own copy of the
same-named rig at that scale).

Coordinates: metres, Z up, faces -Y, left = +X.  Right side is mirrored.
"""
import numpy as np
from sdf import Model, Sphere, Ellipsoid, RoundCone, Box, Plane

# ------------------------------------------------------------------ landmarks
# Values for the left side (+X). Mirrored automatically for the right.
MALE = dict(
    height=1.80,
    hips=(0, 0.0, 0.955),
    spine=(0, 0.005, 1.055),
    chest=(0, 0.0, 1.180),
    upper_chest=(0, -0.005, 1.320),
    neck=(0, 0.012, 1.480),
    head=(0, 0.010, 1.590),
    head_top=(0, 0.010, 1.800),
    clavicle=(0.025, -0.01, 1.445),
    shoulder=(0.180, 0.005, 1.440),
    elbow=(0.465, 0.012, 1.440),
    wrist=(0.715, 0.000, 1.440),
    hand_len=0.190,
    hip_joint=(0.092, 0.000, 0.915),
    knee=(0.102, -0.012, 0.505),
    ankle=(0.108, 0.025, 0.085),
    ball=(0.112, -0.115, 0.022),
    toe=(0.115, -0.185, 0.018),
    # flesh
    neck_r=0.061, head_scale=1.0,
    ribs=(0.150, 0.110, 0.165), abdomen=(0.136, 0.100, 0.125), pelvis=(0.148, 0.100, 0.100),
    shoulder_w=0.195, delt_r=0.052, pecs=(0.072, 0.040, 0.055), breast=None,
    glute=(0.078, 0.065, 0.085),
    uarm_r=(0.047, 0.036), farm_r=(0.040, 0.027), thigh_r=(0.083, 0.053), calf_r=(0.049, 0.030),
    hand_scale=1.0, jaw=(0.059, 0.064, 0.058), waist_pinch=0.0,
)

FEMALE = dict(MALE)
FEMALE.update(
    height=1.70,
    ribs=(0.132, 0.098, 0.150), abdomen=(0.118, 0.090, 0.118), pelvis=(0.160, 0.104, 0.106),
    shoulder_w=0.170, delt_r=0.043, pecs=(0.060, 0.03, 0.045), breast=(0.058, 0.055, 0.055),
    glute=(0.088, 0.072, 0.092), clavicle=(0.022, -0.01, 1.445), shoulder=(0.162, 0.005, 1.440),
    elbow=(0.442, 0.012, 1.440), wrist=(0.682, 0.0, 1.440), hand_len=0.175,
    uarm_r=(0.040, 0.031), farm_r=(0.034, 0.023), thigh_r=(0.088, 0.051), calf_r=(0.046, 0.028),
    hip_joint=(0.096, 0.0, 0.915), knee=(0.098, -0.012, 0.505), ankle=(0.100, 0.025, 0.085),
    ball=(0.104, -0.108, 0.022), toe=(0.107, -0.170, 0.018),
    neck_r=0.051, head_scale=0.95, hand_scale=0.9, jaw=(0.050, 0.060, 0.050), waist_pinch=0.012,
)
VARIANTS = {"male": MALE, "female": FEMALE}


def mirror(p):
    return (-p[0], p[1], p[2])


class Landmarks:
    """Scaled landmark set. lm.p('elbow', side='L') -> np.array."""

    def __init__(self, variant="male", height=None, build=1.0, overrides=None):
        base = dict(VARIANTS[variant])
        base.update(overrides or {})
        self.variant = variant
        self.base = base
        self.height = height or base["height"]
        # design tables are authored at 1.80 m; the female table is authored at
        # male coordinates and compressed by its own height.
        self.s = self.height / 1.80
        self.build = build  # >1 = heavier set (girth only)

    def raw(self, key):
        return self.base[key]

    def p(self, key, side="L"):
        v = np.array(self.base[key], dtype=np.float64)
        if side == "R":
            v[0] = -v[0]
        return v * self.s

    def r(self, val):
        return val * self.s * self.build

    def hand_points(self, side="L"):
        """Finger joint chains for one hand (T-pose, palm down, slight spread).
        Returns dict finger -> [prox, inter, dist, tip] and 'palm' centre."""
        sx = 1.0 if side == "L" else -1.0
        w = self.p("wrist", side)
        hs = self.base["hand_scale"] * self.s
        out = {}
        # (y offset at knuckle, segment lengths, splay deg)
        spec = {
            "Index": (-0.026, (0.040, 0.025, 0.021), -6),
            "Middle": (-0.007, (0.044, 0.028, 0.023), -1),
            "Ring": (0.012, (0.041, 0.026, 0.022), 4),
            "Little": (0.029, (0.032, 0.020, 0.019), 9),
        }
        for name, (yo, segs, splay) in spec.items():
            kx = {"Index": 0.094, "Middle": 0.097, "Ring": 0.093, "Little": 0.086}[name]
            start = w + np.array([sx * kx * hs, yo * hs, -0.002 * hs])
            a = np.radians(splay)
            d = np.array([sx * np.cos(a), np.sin(a), -0.04])
            d /= np.linalg.norm(d)
            pts = [start]
            for L in segs:
                pts.append(pts[-1] + d * L * hs)
            out[name] = pts
        # thumb: from base of palm, 45 deg forward and slightly down
        t0 = w + np.array([sx * 0.022 * hs, -0.022 * hs, -0.010 * hs])
        d = np.array([sx * 0.62, -0.72, -0.30])
        d /= np.linalg.norm(d)
        segs = (0.040, 0.032, 0.028)
        pts = [t0]
        for L in segs:
            pts.append(pts[-1] + d * L * hs)
            d = d + np.array([sx * 0.25, 0.05, 0.0])
            d /= np.linalg.norm(d)
        out["Thumb"] = pts
        out["palm"] = w + np.array([sx * 0.050 * hs, -0.001, -0.002 * hs])
        return out


# ------------------------------------------------------------------ body SDF
def body_model(lm: Landmarks, bald=True):
    B = lm.base
    s = lm.s
    g = lm.build
    m = Model("body")
    P = lm.p
    r = lm.r

    # ---- torso
    hips = P("hips")
    m.add(Ellipsoid(hips + np.array([0, 0.008, 0.0]) * s, np.array(B["pelvis"]) * s * [g, g, 1]), 0.0)
    ab = np.array(B["abdomen"]) * s * [g, g, 1]
    ab[0] -= B["waist_pinch"] * s
    m.add(Ellipsoid(P("spine") + np.array([0, -0.006, 0.03]) * s, ab), 0.07 * s)
    m.add(Ellipsoid(P("chest") + np.array([0, 0.0, 0.075]) * s, np.array(B["ribs"]) * s * [g, g, 1]), 0.05 * s)
    # shoulder girdle / upper back
    sw = B["shoulder_w"] * s * (0.5 + 0.5 * g)
    m.add(Ellipsoid(P("upper_chest") + np.array([0, 0.025, 0.07]) * s, np.array([sw * 0.92, 0.078 * s, 0.065 * s])), 0.05 * s)
    # pecs
    pc = np.array(B["pecs"]) * s
    for side in "LR":
        sx = 1 if side == "L" else -1
        m.add(Ellipsoid(P("upper_chest") + np.array([sx * 0.068, -0.062, 0.0]) * s, pc * [g, g, 1], rot=(0, 0, sx * -10)), 0.03 * s)
        if B["breast"]:
            m.add(Ellipsoid(P("chest") + np.array([sx * 0.062, -0.085, 0.085]) * s, np.array(B["breast"]) * s, rot=(15, 0, sx * -12)), 0.03 * s)
        # traps
        m.add(RoundCone(P("neck") + np.array([sx * 0.025, 0.02, -0.005]) * s, P("shoulder", side) + np.array([-sx * 0.035, 0.015, 0.042]) * s, 0.052 * s, 0.036 * s), 0.045 * s)
        # deltoid
        m.add(Ellipsoid(P("shoulder", side) + np.array([sx * 0.012, 0.0, 0.008]) * s, np.array([0.062, 0.052, 0.055]) * s * (B["delt_r"] / 0.052) * g), 0.035 * s)
        # lats (V taper)
        m.add(Ellipsoid(P("chest", side) + np.array([sx * 0.10, 0.035, 0.07]) * s, np.array([0.04, 0.06, 0.11]) * s * [g, 1, 1], rot=(0, sx * 15, 0)), 0.05 * s)
        # glutes
        m.add(Ellipsoid(P("hip_joint", side) + np.array([-sx * 0.022, 0.065, 0.0]) * s, np.array(B["glute"]) * s * g), 0.05 * s)

    # ---- neck & head
    m.add(RoundCone(P("upper_chest") + np.array([0, 0.02, 0.10]) * s, P("head") + np.array([0, 0.0, 0.03]) * s, r(B["neck_r"]), r(B["neck_r"] * 0.9)), 0.03 * s)
    head_model(m, lm)

    # ---- arms
    for side in "LR":
        sx = 1 if side == "L" else -1
        sh, el, wr = P("shoulder", side), P("elbow", side), P("wrist", side)
        ur, fr = B["uarm_r"], B["farm_r"]
        m.add(RoundCone(sh, el, r(ur[0]), r(ur[1])), 0.03 * s)
        # biceps (front, -Y) and triceps (back, +Y)
        m.add(Ellipsoid(sh + (el - sh) * 0.55 + np.array([0, -0.014, 0.004]) * s, np.array([0.085, 0.030, 0.032]) * s * g), 0.025 * s)
        m.add(Ellipsoid(sh + (el - sh) * 0.42 + np.array([0, 0.016, 0.0]) * s, np.array([0.095, 0.030, 0.034]) * s * g), 0.025 * s)
        m.add(RoundCone(el, wr, r(fr[0]), r(fr[1]), squash=((0, 0, 1), 0.82)), 0.025 * s)
        m.add(Ellipsoid(el + (wr - el) * 0.25 + np.array([0, 0.0, 0.004]) * s, np.array([0.075, 0.040, 0.034]) * s * g), 0.03 * s)
        hand_model(m, lm, side)

    # ---- legs
    for side in "LR":
        sx = 1 if side == "L" else -1
        hj, kn, an = P("hip_joint", side), P("knee", side), P("ankle", side)
        tr, cr = B["thigh_r"], B["calf_r"]
        m.add(RoundCone(hj + np.array([0.0, 0.0, 0.02]) * s, kn, r(tr[0]), r(tr[1])), 0.07 * s)
        # quads and hamstrings
        m.add(Ellipsoid(hj + (kn - hj) * 0.45 + np.array([sx * 0.006, -0.026, 0]) * s, np.array([0.058, 0.050, 0.16]) * s * g), 0.03 * s)
        m.add(Ellipsoid(hj + (kn - hj) * 0.40 + np.array([-sx * 0.004, 0.030, 0]) * s, np.array([0.055, 0.050, 0.15]) * s * g), 0.03 * s)
        m.add(Sphere(kn + np.array([0, -0.035, 0.0]) * s, 0.034 * s), 0.025 * s)
        m.add(RoundCone(kn, an, r(cr[0]), r(cr[1])), 0.03 * s)
        m.add(Ellipsoid(kn + (an - kn) * 0.30 + np.array([0, 0.026, 0]) * s, np.array([0.045, 0.045, 0.10]) * s * g), 0.03 * s)
        # foot
        bl, to = P("ball", side), P("toe", side)
        m.add(Sphere(an + np.array([0, 0.018, -0.045]) * s, 0.036 * s), 0.02 * s)
        m.add(RoundCone(an + np.array([0, 0.01, -0.03]) * s, bl + np.array([0, 0, 0.004]) * s, 0.038 * s, 0.027 * s, squash=((sx * 1, 0, 0), 1.0)), 0.02 * s)
        m.add(Ellipsoid((an + bl) * 0.5 + np.array([0, -0.01, -0.03]) * s, np.array([0.042, 0.090, 0.03]) * s), 0.02 * s)
        m.add(Ellipsoid(bl + (to - bl) * 0.5 + np.array([-sx * 0.004, 0, 0.002]) * s, np.array([0.045, 0.045, 0.018]) * s), 0.015 * s)
    # flat soles
    m.inter(Plane((0, 0, -1), 0.0), 0.004)
    return m


def head_model(m, lm):
    s = lm.s * lm.base["head_scale"]
    hc = lm.p("head")  # skull base joint
    o = hc + np.array([0, 0, 0])

    def at(x, y, z):
        return o + np.array([x, y, z]) * s

    # cranium
    m.add(Ellipsoid(at(0, 0.004, 0.118), np.array([0.075, 0.094, 0.092]) * s), 0.02 * lm.s)
    # face mass / jaw
    J = lm.base["jaw"]
    m.add(Ellipsoid(at(0, -0.040, 0.032), np.array(J) * s), 0.03 * s)
    m.add(Sphere(at(0, -0.078, -0.004), 0.022 * s), 0.025 * s)  # chin
    for sx in (1, -1):
        m.add(Ellipsoid(at(sx * 0.045, -0.060, 0.080), np.array([0.024, 0.018, 0.018]) * s), 0.02 * s)  # cheekbone
        m.add(Ellipsoid(at(sx * 0.072, 0.004, 0.072), np.array([0.009, 0.019, 0.026]) * s, rot=(0, 0, sx * -12)), 0.008 * s)  # ear
        m.sub(Sphere(at(sx * 0.033, -0.098, 0.093), 0.014 * s), 0.008 * s)  # eye socket
        m.add(Sphere(at(sx * 0.033, -0.083, 0.092), 0.0125 * s), 0.004 * s)  # eyeball
    m.add(RoundCone(at(-0.038, -0.088, 0.110), at(0.038, -0.088, 0.110), 0.012 * s, 0.012 * s), 0.012 * s)  # brow
    m.add(RoundCone(at(0, -0.096, 0.100), at(0, -0.112, 0.062), 0.007 * s, 0.011 * s), 0.008 * s)  # nose
    m.add(RoundCone(at(-0.018, -0.092, 0.035), at(0.018, -0.092, 0.035), 0.007 * s, 0.007 * s), 0.008 * s)  # lips


def hand_model(m, lm, side):
    s = lm.s * lm.base["hand_scale"]
    hp = lm.hand_points(side)
    sx = 1 if side == "L" else -1
    w = lm.p("wrist", side)
    palm_c = w + np.array([sx * 0.052, -0.002, -0.004]) * s
    m.add(Box(palm_c, np.array([0.046, 0.041, 0.012]) * s, round=0.010 * s), 0.018 * s)
    for name in ("Index", "Middle", "Ring", "Little"):
        pts = hp[name]
        rad = {"Index": 0.0090, "Middle": 0.0093, "Ring": 0.0088, "Little": 0.0078}[name] * s
        m.add(RoundCone(pts[0], pts[1], rad, rad * 0.95), 0.006 * s)
        m.add(RoundCone(pts[1], pts[2], rad * 0.95, rad * 0.88), 0.0)
        m.add(RoundCone(pts[2], pts[3], rad * 0.88, rad * 0.78), 0.0)
    t = hp["Thumb"]
    m.add(RoundCone(t[0], t[1], 0.015 * s, 0.012 * s), 0.012 * s)
    m.add(RoundCone(t[1], t[2], 0.0115 * s, 0.0105 * s), 0.003 * s)
    m.add(RoundCone(t[2], t[3], 0.0105 * s, 0.009 * s), 0.0)
