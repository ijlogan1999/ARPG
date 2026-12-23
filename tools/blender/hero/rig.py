"""Skeleton of the base body, proportions of the hero, and posing in plain numpy (works inside and outside Blender)."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..", "..", "..", "hero", "work")

# joint centres on the 50/50 blend of the two base bodies, left side (+X), metres
C = {  # name: (parent, head)
    "Hips": (None, (0, .012, .865)), "Spine": ("Hips", (0, .012, .955)), "Chest": ("Spine", (0, .012, 1.065)),
    "UpperChest": ("Chest", (0, .020, 1.185)), "Neck": ("UpperChest", (0, .012, 1.368)), "Head": ("Neck", (0, -.022, 1.478)),
    "Jaw": ("Head", (0, -.052, 1.490)),
}
S = {
    "Eye": ("Head", (.0329, -.122, 1.5345)),
    "Shoulder": ("UpperChest", (.022, -.036, 1.340)), "UpperArm": ("Shoulder", (.172, .010, 1.303)),
    "LowerArm": ("UpperArm", (.2585, .0225, 1.0695)), "Hand": ("LowerArm", (.3595, -.046, .848)),
    "ThumbProximal": ("Hand", (.3600, -.0800, .8200)), "ThumbIntermediate": ("ThumbProximal", (.3570, -.1175, .8092)), "ThumbDistal": ("ThumbIntermediate", (.3606, -.1425, .7908)),
    "IndexProximal": ("Hand", (.3940, -.1040, .7800)), "IndexIntermediate": ("IndexProximal", (.4090, -.1300, .7506)), "IndexDistal": ("IndexIntermediate", (.4116, -.1424, .7299)),
    "MiddleProximal": ("Hand", (.4000, -.0850, .7730)), "MiddleIntermediate": ("MiddleProximal", (.4200, -.1065, .7323)), "MiddleDistal": ("MiddleIntermediate", (.4229, -.1179, .7065)),
    "RingProximal": ("Hand", (.3985, -.0665, .7715)), "RingIntermediate": ("RingProximal", (.4180, -.0786, .7306)), "RingDistal": ("RingIntermediate", (.4182, -.0862, .7050)),
    "LittleProximal": ("Hand", (.3930, -.0470, .7730)), "LittleIntermediate": ("LittleProximal", (.4085, -.0440, .7297)), "LittleDistal": ("LittleIntermediate", (.4125, -.0437, .7103)),
    "UpperLeg": ("Hips", (.088, .004, .832)), "LowerLeg": ("UpperLeg", (.1215, .016, .432)), "Foot": ("LowerLeg", (.1475, .046, .066)), "Toes": ("Foot", (.1760, -.082, -.006)),
}
TIPS = {  # ends of the last bones
    "Head": (0, -.030, 1.643), "Jaw": (0, -.140, 1.425), "LeftEye": (.0329, -.145, 1.5345), "LeftThumbDistal": (.358, -.158, .777), "LeftIndexDistal": (.408, -.148, .714),
    "LeftMiddleDistal": (.424, -.119, .690), "LeftRingDistal": (.417, -.086, .687), "LeftLittleDistal": (.412, -.042, .696), "LeftToes": (.192, -.140, -.012),
}
JOINTS, PARENT = {}, {}
for k, (p, h) in C.items():
    JOINTS[k], PARENT[k] = np.array(h, float), p
for side, sx in (("Left", 1), ("Right", -1)):
    for k, (p, h) in S.items():
        JOINTS[side + k] = np.array(h, float) * [sx, 1, 1]
        PARENT[side + k] = p if p in C else side + p
for k in list(TIPS):
    TIPS[k] = np.array(TIPS[k], float)
    if k.startswith("Left"):
        TIPS["Right" + k[4:]] = TIPS[k] * [-1, 1, 1]
BONES = [k for k in JOINTS]  # parents always come first
MAIN = {"Hips": "Spine", "Spine": "Chest", "Chest": "UpperChest", "UpperChest": "Neck", "Neck": "Head"}
for s in ("Left", "Right"):
    MAIN |= {s + "Shoulder": s + "UpperArm", s + "UpperArm": s + "LowerArm", s + "LowerArm": s + "Hand", s + "Hand": s + "MiddleProximal",
             s + "UpperLeg": s + "LowerLeg", s + "LowerLeg": s + "Foot", s + "Foot": s + "Toes"}
    for f in ("Thumb", "Index", "Middle", "Ring", "Little"):
        MAIN |= {s + f + "Proximal": s + f + "Intermediate", s + f + "Intermediate": s + f + "Distal"}


def tail(b, J=JOINTS, T=TIPS):
    return J[MAIN[b]] if b in MAIN else T[b]


def frames(J=JOINTS, T=TIPS):
    """Rest axes per bone as columns X Y Z: Y runs along the bone, X is the hinge the joint bends around."""
    R = {}
    for b in BONES:
        y = tail(b, J, T) - J[b]
        y = y / np.linalg.norm(y)
        s = "Left" if b.startswith("Left") else "Right"
        sx = 1 if s == "Left" else -1
        if "UpperArm" in b or "LowerArm" in b:
            a, c = J[s + "LowerArm"] - J[s + "UpperArm"], J[s + "Hand"] - J[s + "LowerArm"]
            x = np.cross(a, c)
        elif "Hand" in b or any(f in b for f in ("Index", "Middle", "Ring", "Little")):
            # knuckle line from little to index
            x = (J[s + "IndexProximal"] - J[s + "LittleProximal"]) * -sx  # turning about +x closes the hand on both sides
        elif "Thumb" in b:
            a, c = J[s + "ThumbIntermediate"] - J[s + "ThumbProximal"], T[s + "ThumbDistal"] - J[s + "ThumbIntermediate"]
            x = np.cross(a, c)
        elif "LowerLeg" in b or "UpperLeg" in b or "Foot" in b or "Toes" in b:
            f = J[s + "Toes"] - J[s + "Foot"]; f[2] = 0
            x = np.cross(f, [0, 0, 1.0])
        else:
            x = np.array([1.0, 0, 0])
        x = x - y * (x @ y)
        x = x / np.linalg.norm(x)
        R[b] = np.stack([x, y, np.cross(x, y)], 1)
    return R


def rot(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


X, Y, Z = np.eye(3)


def pose(G=None, L=None, scale=None, root=(0, 0, 0), J=JOINTS, T=TIPS):
    """Returns {bone: (A 3x3, t 3)} so that p' = A p + t, and the new joints and tips.

    G: {bone: 3x3 or list of (axis, deg)} rotation in world axes, on top of the parent's motion.
    L: {bone: [(axis letter, deg), ...]} rotation about the bone's own rest axes.
    scale: {bone: (across, along, across)} stretches the bone's own flesh and everything hanging on it by position only.
    """
    F = frames(J, T); G, L, scale = G or {}, L or {}, scale or {}
    R, P, M, NJ = {}, {}, {}, {}
    ax = {"x": 0, "y": 1, "z": 2}
    for b in BONES:
        p = PARENT[b]
        Rp = R[p] if p else np.eye(3)
        r = np.eye(3)
        if b in L:
            for a, d in L[b]:
                r = r @ rot(F[b][:, ax[a]], d)
        if b in G:
            g = G[b]
            if not isinstance(g, np.ndarray):
                m = np.eye(3)
                for a, d in g:
                    m = rot(a, d) @ m
                g = m
            r = g @ r
        R[b] = Rp @ r
        P[b] = J[b] + np.asarray(root, float) if p is None else M[p][0] @ J[b] + M[p][1]
        s = np.asarray(scale.get(b, (1, 1, 1)), float)
        A = R[b] @ F[b] @ np.diag(s) @ F[b].T
        M[b] = (A, P[b] - A @ J[b])
        NJ[b] = P[b]
    NT = {b: M[b][0] @ T[b] + M[b][1] for b in T}
    return M, NJ, NT


def skin(V, W, M, names):
    """Linear blend skinning. W (n, bones) in the order of names."""
    out = np.zeros_like(V, dtype=np.float64)
    for k, b in enumerate(names):
        w = W[:, k]
        i = np.nonzero(w > 1e-5)[0]
        if len(i):
            A, t = M[b]
            out[i] += w[i, None] * (V[i] @ A.T + t)
    return out


def frame(a, hint):
    a = a / np.linalg.norm(a); h = hint - a * (hint @ a); h = h / np.linalg.norm(h)
    return np.stack([a, h, np.cross(a, h)], 1)


def two_bone(A, a, b, target, hint):
    """Middle and end point of a two bone chain from A with lengths a, b reaching for target, bending toward hint."""
    v = np.asarray(target, float) - A; d = np.clip(np.linalg.norm(v), abs(a - b) * 1.01, (a + b) * .9995); u = v / np.linalg.norm(v)
    x = (a * a - b * b + d * d) / (2 * d); h = np.sqrt(max(a * a - x * x, 0)); w = np.asarray(hint, float); w = w - u * (w @ u); w = w / np.linalg.norm(w)
    return A + u * x + w * h, A + u * d


def stand(J, T, G=None, L=None, root=(0, 0, 0), feet=None, flat=True, arms=None):
    """Pose with both feet planted. feet: {side: (dx, dy, yaw)} moves the ankle from its rest place; legs are solved by IK.
    arms: {side: dict(to=wrist position, elbow=direction, twist=forearm roll, hand=[(bone axis, degrees)])}"""
    G, L = dict(G or {}), dict(L or {}); feet = feet or {}
    def mat(g):
        if isinstance(g, np.ndarray): return g
        m = np.eye(3)
        for a, d in g: m = rot(a, d) @ m
        return m
    Rh = mat(G.get("Hips", [])); ph = J["Hips"] + np.asarray(root, float)
    for s, sx in (("Left", 1), ("Right", -1)):
        dx, dy, yaw = feet.get(s, (0, 0, 0))
        A = ph + Rh @ (J[s + "UpperLeg"] - J["Hips"]); C_ = J[s + "Foot"] + np.array([dx, dy, 0.0])
        lz = feet.get(s + "Lift", 0.0); C_[2] += lz
        a, b = np.linalg.norm(J[s + "LowerLeg"] - J[s + "UpperLeg"]), np.linalg.norm(J[s + "Foot"] - J[s + "LowerLeg"])
        v = C_ - A; d = min(np.linalg.norm(v), (a + b) * .9995); u = v / np.linalg.norm(v)
        fwd = rot(Z, yaw + sx * 6) @ np.array([0, -1.0, 0])
        x = (a * a - b * b + d * d) / (2 * d); h = np.sqrt(max(a * a - x * x, 0))
        w = fwd - u * (fwd @ u); w /= np.linalg.norm(w); K = A + u * x + w * h
        rest_f = rot(Z, sx * 6) @ np.array([0, -1.0, 0])
        F1 = frame(J[s + "LowerLeg"] - J[s + "UpperLeg"], rest_f); N1 = frame(K - A, fwd)
        F2 = frame(J[s + "Foot"] - J[s + "LowerLeg"], rest_f); N2 = frame(A + u * d - K, fwd)
        R1, R2 = N1 @ F1.T, N2 @ F2.T
        G[s + "UpperLeg"] = Rh.T @ R1; G[s + "LowerLeg"] = R1.T @ R2
        if flat:
            pit = feet.get(s + "Pitch", 0.0); G[s + "Foot"] = R2.T @ (rot(Z, yaw) @ rot(X, pit)); G[s + "Toes"] = [(X, -pit)] if pit else []
    if arms:
        M, NJ, _t = pose(G=G, L=L, root=root, J=J, T=T); F = frames(J, T)
        for s, q in arms.items():
            up, lo, ha = s + "UpperArm", s + "LowerArm", s + "Hand"; Rs = M[s + "Shoulder"][0]; A = NJ[up]
            a, b = np.linalg.norm(J[lo] - J[up]), np.linalg.norm(J[ha] - J[lo]); hint = np.asarray(q.get("elbow", (0, 1, -.2)), float)
            K, E = two_bone(A, a, b, q["to"], hint)
            bend = lambda k, p, e: (lambda c: k - (p + e) / 2 if np.linalg.norm(k - (p + e) / 2) > 1e-4 else hint)(0)
            r0 = bend(J[lo], J[up], J[ha]); r1 = K - (A + E) / 2 if np.linalg.norm(K - (A + E) / 2) > 1e-3 else hint
            R1 = frame(K - A, r1) @ frame(J[lo] - J[up], r0).T; R2 = frame(E - K, r1) @ frame(J[ha] - J[lo], r0).T
            tw = q.get("twist", 0.0); ax = (E - K) / np.linalg.norm(E - K); R1 = rot((K - A) / np.linalg.norm(K - A), q.get("roll", 0.0)) @ R1
            R2 = rot(ax, tw) @ R2
            G[up] = Rs.T @ R1; G[lo] = R1.T @ R2
            if "hand" in q: L[ha] = q["hand"]
    return pose(G=G, L=L, root=root, J=J, T=T)
