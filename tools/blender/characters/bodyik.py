"""bodyik.py - full-body pose solver for the shared armature.

A pose is a flat dict of numbers, so two poses can be blended key by key. Space: (right, up, forward) in metres for a
1.80 m body standing at the origin. Hands and feet are placed with analytic two-bone IK; everything is solved upright
first and `body_*` then turns the finished pose about the hips (rolls, falls).
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import rig

STANCE = dict(
    # hips offset from rest, then pelvis / spine / head angles in degrees (yaw + = to the left, pitch + = forward, roll + = lean right)
    hip_r=0.0, hip_u=-0.045, hip_f=0.0, pel_y=-12.0, pel_p=2.0, pel_r=0.0,
    spi_y=6.0, spi_p=5.0, spi_r=0.0, head_y=6.0, head_p=-3.0, head_r=0.0,
    # hands: target, elbow direction, extra wrist bend (+ = towards the palm), finger curl 0..1
    rh_r=0.30, rh_u=0.95, rh_f=0.05, re_r=0.45, re_u=-0.2, re_f=-0.9, rw=8.0, rg=0.45,
    lh_r=-0.29, lh_u=0.96, lh_f=0.10, le_r=-0.45, le_u=-0.2, le_f=-0.9, lw=8.0, lg=0.45,
    # something long in the right fist: ra = 1 turns the fist so that it points along (ra_r, ra_u, ra_f), as far as a wrist goes;
    # la = 1 puts the left hand on it, lp metres further along
    ra=0.0, ra_r=0.0, ra_u=0.0, ra_f=1.0, la=0.0, lp=0.45, kn=0.0,
    # shoulders lift; c = 1: the hand target is measured on the upright chest and moves with it (tucks, deep bows)
    rs=0.0, ls=0.0, rc=0.0, lc=0.0,
    # feet: ankle position on the floor, lift, toe direction (+ = to the left), pitch (+ = toes down)
    rf_r=0.13, rf_f=-0.14, rf_u=0.0, rf_y=-22.0, rf_p=0.0,
    lf_r=-0.12, lf_f=0.12, lf_u=0.0, lf_y=8.0, lf_p=0.0,
    # turn of the finished pose about the hips, then a shift of the whole body (up, forward)
    body_p=0.0, body_y=0.0, body_r=0.0, body_u=0.0, body_f=0.0,
    jaw=0.0,
    # rn, ln = 1: a hand at rest, each finger more bent than the one before; rt, lt: how far the thumb closes (degrees at grip 1)
    rn=0.0, ln=0.0, rt=30.0, lt=30.0,
)


def pose(base=None, **kw):
    p = dict(base or STANCE)
    for k in kw:
        if k not in STANCE:
            raise KeyError(k)
    p.update(kw)
    return p


def mix(a, b, t):
    return {k: a[k] + (b[k] - a[k]) * t for k in a}


def bl_vec(r, u, f):
    """(right, up, forward) -> Blender world (faces -Y, its left is +X)."""
    return Vector((-r, -f, u))


def _turn(yaw, pitch, roll):
    return (Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X")
            @ Matrix.Rotation(math.radians(-roll), 3, "Y"))


class Body:
    """Caches the rest pose of an armature and writes solved poses to its pose bones."""

    def __init__(self, arm):
        self.arm = arm
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
        self.order = [b.name for b in arm.data.bones]  # parents come first
        self.length = {b.name: (b.tail_local - b.head_local).length for b in arm.data.bones}
        self.ankle = self.rest["LeftFoot"].to_translation().z
        self.hips = self.rest["Hips"].to_translation()
        self.finger = {s: rig.finger_sign(arm, s) for s in ("Left", "Right")}
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"

    def _child(self, M, name):
        """World matrix of a bone that keeps its rest offset to its (already solved) parent."""
        par = self.parent[name]
        return M[par] @ self.rest[par].inverted() @ self.rest[name]

    @staticmethod
    def _spin(m, rot3):
        t = m.to_translation()
        out = (rot3 @ m.to_3x3()).to_4x4()
        out.translation = t
        return out

    def _limb(self, M, upper, lower, target, pole, x_sign):
        """Two-bone IK. x_sign relates the bend plane normal to the bone X axis (from the rest rolls)."""
        up_rest = self._child(M, upper)
        a = up_rest.to_translation()
        l1, l2 = self.length[upper], self.length[lower]
        d = target - a
        dist = min(max(d.length, abs(l1 - l2) * 1.05 + 0.02), (l1 + l2) * 0.9985)
        d.normalize()
        side = pole - d * pole.dot(d)
        if side.length < 1e-5:
            side = Vector((0, 0, 1)).cross(d)
        side.normalize()
        ca = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
        ang = math.acos(max(-1, min(1, ca)))
        knee = a + d * (l1 * math.cos(ang)) + side * (l1 * math.sin(ang))
        end = a + d * dist
        y1, y2 = (knee - a).normalized(), (end - knee).normalized()
        x = d.cross(side).normalized() * -x_sign  # normal of upper x lower
        for name, head, y in ((upper, a, y1), (lower, knee, y2)):
            z = x.cross(y).normalized()
            m = Matrix((x, y, z)).transposed().to_4x4()
            m.translation = head
            M[name] = m
        return end

    def grip(self, M, side):
        """Middle of the closed fist and the direction of what it holds, towards the thumb."""
        h = M[side + "Hand"] @ self.rest[side + "Hand"].inverted()
        a, b, c = (h @ self.rest[side + n + "Proximal"].to_translation() for n in ("Index", "Little", "Middle"))
        d = (c - h @ self.rest[side + "Hand"].to_translation()).normalized()
        ax = a - b
        ax = (ax - d * ax.dot(d)).normalized()
        palm = (h.to_3x3() @ self._palm(side)).normalized()
        return c + palm * 0.03, ax

    def _palm(self, side):
        """Out of the palm, in the rest pose: the way the finger tips go when the hand closes."""
        m = self.rest[side + "MiddleProximal"]
        x = (m.to_3x3() @ Vector((1, 0, 0))).normalized()
        y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        return Matrix.Rotation(math.radians(self.finger[side] * 90), 3, x) @ y

    def _aim(self, M, side, want, k):
        """Turns the forearm's roll (up to 85 degrees), then the wrist sideways (up to 38), until the fist points along `want`."""
        name = side + "Hand"
        d = (M[side + "LowerArm"].to_3x3() @ Vector((0, 1, 0))).normalized()
        ax = self.grip(M, side)[1]
        a, b = ax - d * ax.dot(d), want - d * want.dot(d)
        if b.length > 0.05:
            roll = max(-85, min(85, math.degrees(math.atan2(d.dot(a.cross(b)), a.dot(b)))))
            M[name] = self._spin(M[name], Matrix.Rotation(math.radians(roll * k), 3, d))
        ax = self.grip(M, side)[1]
        n = ax.cross(want)
        if n.length > 1e-4:
            M[name] = self._spin(M[name], Matrix.Rotation(math.radians(min(38, math.degrees(ax.angle(want))) * k), 3, n.normalized()))

    def solve(self, p):
        """World (armature space) matrices of every bone for a pose dict."""
        M = {"Root": self.rest["Root"].copy()}
        hips = self.rest["Hips"].copy()
        hips = self._spin(hips, _turn(p["pel_y"], p["pel_p"], p["pel_r"]))
        hips.translation = self.hips + bl_vec(p["hip_r"], p["hip_u"], p["hip_f"])
        M["Hips"] = hips
        third = _turn(p["spi_y"] / 3, p["spi_p"] / 3, p["spi_r"] / 3)
        for n in ("Spine", "Chest", "UpperChest"):
            M[n] = self._spin(self._child(M, n), third)
        half = _turn(p["head_y"] / 2, p["head_p"] / 2, p["head_r"] / 2)
        for n in ("Neck", "Head"):
            M[n] = self._spin(self._child(M, n), half)
        for side, s, sx in (("Right", "r", -1), ("Left", "l", 1)):
            sh = side + "Shoulder"
            M[sh] = self._spin(self._child(M, sh), Matrix.Rotation(math.radians(-sx * p[s + "s"]), 3, "Y"))
            target, pole = bl_vec(p[s + "h_r"], p[s + "h_u"], p[s + "h_f"]), bl_vec(p[s + "e_r"], p[s + "e_u"], p[s + "e_f"])
            if p[s + "c"]:
                chest = M["UpperChest"] @ self.rest["UpperChest"].inverted()
                target = target.lerp(chest @ target, p[s + "c"])
                pole = pole.lerp(chest.to_3x3() @ pole, p[s + "c"])
            # The sign must follow the rest rolls of the arm: with the wrong one both bones are rolled by 180 degrees,
            # which Unity cannot tell from -180, and blended clips throw the arms around.
            self._limb(M, side + "UpperArm", side + "LowerArm", target, pole.normalized(), -sx)
            hand = self._child(M, side + "Hand")
            ax = (hand.to_3x3() @ Vector((1, 0, 0))).normalized()
            M[side + "Hand"] = self._spin(hand, Matrix.Rotation(math.radians(self.finger[side] * p[s + "w"]), 3, ax))
            if side == "Right" and p["ra"] > 0.001:
                self._aim(M, side, bl_vec(p["ra_r"], p["ra_u"], p["ra_f"]).normalized(), p["ra"])
            if side == "Left" and p["la"] > 0.001:
                at, along = self.grip(M, "Right")
                goal, free = at + along * p["lp"], M["LeftHand"].copy()
                for _ in range(4):  # the fist closes round it, so the wrist has to stand off
                    self._limb(M, "LeftUpperArm", "LeftLowerArm", target, pole.normalized(), -1)
                    M["LeftHand"] = self._spin(self._child(M, "LeftHand"), Matrix.Identity(3))
                    self._aim(M, "Left", along, 1.0)
                    target = target + (goal - self.grip(M, "Left")[0]) * p["la"]
            foot_yaw = math.radians(p[s + "f_y"])
            pole = Matrix.Rotation(foot_yaw * 0.7, 3, "Z") @ bl_vec((-1 if side == "Right" else 1) * p["kn"], 0.12, 1)
            target = bl_vec(p[s + "f_r"], self.ankle + p[s + "f_u"], p[s + "f_f"])
            # -1: the X axis of the legs points to the right at rest; with +1 the thighs turn half round inside the clothes
            self._limb(M, side + "UpperLeg", side + "LowerLeg", target, pole.normalized(), -1)
            at = M[side + "LowerLeg"] @ Vector((0, self.length[side + "LowerLeg"], 0))
            foot = self.rest[side + "Foot"].copy()
            foot = self._spin(foot, _turn(p[s + "f_y"], p[s + "f_p"], 0))
            foot.translation = at
            M[side + "Foot"] = foot
        turn = _turn(p["body_y"], p["body_p"], p["body_r"]).to_4x4()
        if any(p[k] for k in ("body_p", "body_y", "body_r", "body_u", "body_f")):
            c = Matrix.Translation(hips.to_translation())
            whole = Matrix.Translation(bl_vec(0, p["body_u"], p["body_f"])) @ c @ turn @ c.inverted()
            for n in M:
                if n != "Root":
                    M[n] = whole @ M[n]
        for n in self.order:
            if n in M:
                continue
            m = self._child(M, n)
            if n == "Jaw":
                ax = (m.to_3x3() @ Vector((1, 0, 0))).normalized()
                m = self._spin(m, Matrix.Rotation(math.radians(-p["jaw"]), 3, ax))
            for side, s in (("Left", "l"), ("Right", "r")):
                if n.startswith(side) and any(f in n for f in rig.FINGERS):
                    rest = {"Index": .55, "Middle": .85, "Ring": 1.10, "Little": 1.30}.get(next((f for f in ("Index", "Middle", "Ring", "Little") if f in n), ""), 1.0)
                    curl = p[s + "g"] * (p[s + "t"] if "Thumb" in n else 78 * (1 + p[s + "n"] * (rest - 1)))
                    ax = (m.to_3x3() @ Vector((1, 0, 0))).normalized()
                    m = self._spin(m, Matrix.Rotation(math.radians(self.finger[side] * curl), 3, ax))
            M[n] = m
        return M

    def key(self, p, frame, last):
        """Solves a pose and keys it. `last` keeps quaternion signs continuous between frames."""
        M = self.solve(p)
        for n in self.order:
            pb = self.arm.pose.bones[n]
            par = self.parent[n]
            local = (self.rest[n].inverted() @ M[n]) if par is None else \
                ((self.rest[par].inverted() @ self.rest[n]).inverted() @ (M[par].inverted() @ M[n]))
            q = local.to_quaternion()
            if n in last and last[n].dot(q) < 0:
                q = -q
            last[n] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            if n == "Hips":
                pb.location = local.to_translation()
                pb.keyframe_insert("location", frame=frame)
