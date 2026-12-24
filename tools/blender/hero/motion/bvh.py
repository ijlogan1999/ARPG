"""BVH reader in plain numpy. Everything comes out in Blender axes (she faces -Y, Z up, her left is +X) and metres."""
import numpy as np

TO_BLENDER = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])  # Y up, facing +Z -> Z up, facing -Y
UNIT = {"style100": .01, "cmu": 2.54 / 45}  # centimetres; the CMU files count in 1/0.45 inch


def axis_rot(ax, deg):
    t = np.radians(deg); c, s = np.cos(t), np.sin(t); R = np.zeros((len(t), 3, 3)); i, j = (ax + 1) % 3, (ax + 2) % 3
    R[:, ax, ax] = 1; R[:, i, i] = c; R[:, j, j] = c; R[:, i, j] = -s; R[:, j, i] = s
    return R


class Clip:
    """names, parent, off (rest offsets), R (frames, joints, 3, 3) world rotation against the rest pose, P (frames, joints, 3), ends {joint: rest offset of its end site}"""
    def __init__(s, names, parent, off, ends, R, P, fps): s.names, s.parent, s.off, s.ends, s.R, s.P, s.fps = names, parent, off, ends, R, P, fps
    def i(s, n): return s.names.index(n)
    def r(s, n): return s.R[:, s.i(n)]
    def p(s, n): return s.P[:, s.i(n)]
    def end(s, n): return s.p(n) + np.einsum("nij,j->ni", s.r(n), s.ends[n])
    def cut(s, a, b, step=1): return Clip(s.names, s.parent, s.off, s.ends, s.R[a:b:step], s.P[a:b:step], s.fps / step)


def read(path, kind="style100"):
    head, body = open(path).read().split("MOTION"); names, parent, off, chan, ends, stack, n = [], [], [], [], {}, [], None
    for l in head.splitlines():
        w = l.split()
        if not w: continue
        if w[0] in ("ROOT", "JOINT"): names.append(w[1]); parent.append(stack[-1] if stack else -1); off.append(None); chan.append([]); n = len(names) - 1
        elif w[0] == "End": n = -1 - stack[-1]
        elif w[0] == "{": stack.append(n)
        elif w[0] == "}": stack.pop()
        elif w[0] == "OFFSET":
            o = np.array(w[1:4], float)
            if n >= 0: off[n] = o
            else: ends[names[-1 - n]] = o
        elif w[0] == "CHANNELS": chan[n] = w[2:]
    L = body.strip().splitlines(); dt = float(L[1].split(":")[1]); D = np.array(" ".join(L[2:]).split(), float).reshape(int(L[0].split(":")[1]), -1)
    N, J, u = len(D), len(names), UNIT[kind]; R, P, c = np.zeros((N, J, 3, 3)), np.zeros((N, J, 3)), 0
    for j in range(J):
        r, t = np.repeat(np.eye(3)[None], N, 0), np.repeat(off[j][None], N, 0)
        for k in chan[j]:
            a = "XYZ".index(k[0])
            if "position" in k: t = t.copy() if j else t * (1 if j else 1); t[:, a] = D[:, c] + (0 if not j else 0)
            else: r = r @ axis_rot(a, D[:, c])
            c += 1
        p = parent[j]
        if p < 0: R[:, j], P[:, j] = r, t
        else: R[:, j] = R[:, p] @ r; P[:, j] = P[:, p] + np.einsum("nij,nj->ni", R[:, p], t)
    M = TO_BLENDER
    return Clip(names, parent, np.array(off) @ M.T * u, {k: M @ v * u for k, v in ends.items()}, M @ R @ M.T, P @ M.T * u, 1 / dt)
