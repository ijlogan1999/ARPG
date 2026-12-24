"""load(clip): the posed skeleton of a clip at any time. Plain numpy, works inside and outside Blender.

    import clip
    w = clip.load("walk")          # or the path of an npz
    p = w.at(0.40)                 # seconds; a loop goes on for ever and keeps travelling, a one-shot stays in its first or last pose
    p.R[i], p.P[i] + p.root        # rotation of bone i against its rest pose, place of its joint in the world
    v = R @ (v_rest - J) + P + root   # that is how a point is carried by a bone; J = clip.J[i], the joint in the rest pose

python -I clip.py                  a table of all clips, and a test that at() gives back the stored frames
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so that python -I finds the files next to it
import numpy as np
import core as c

J, NAMES, IDX = c.J, c.NAMES, c.IDX
CLIPS = ("idle", "idle_restless", "walk", "run", "roll", "cast", "strike")


class Posed:
    """R (bones, 3, 3), P (bones, 3) in place, root (3,) travel, contact (4,) left heel, left toe, right heel, right toe, folio None or (R, P) of the book while it flies"""
    def __init__(s, R, P, root, contact, folio): s.R, s.P, s.root, s.contact, s.folio = R, P, root, contact, folio

    def joint(s, bone): return s.P[IDX[bone]] + s.root


class Clip:
    def __init__(s, path):
        d = np.load(path, allow_pickle=True); s.name = os.path.splitext(os.path.basename(path))[0]; s.fps, s.loop, s.events = float(d["fps"]), bool(d["loop"]), json.loads(str(d["events"])); R = d["R"].astype(float); s.n = len(R)
        full = np.repeat(np.eye(3)[None, None], s.n, 0).repeat(len(NAMES), 1)
        for k, b in enumerate(d["bones"]): full[:, IDX[str(b)]] = R[:, k]
        s.q, s.hips, s.root, s.contact = c.quat(full), d["hips"].astype(float), np.concatenate([d["root"], np.zeros((s.n, 1))], 1).astype(float), d["contact"].astype(bool)
        s.folio = (c.quat(d["folio_R"].astype(float)), d["folio_P"].astype(float)) if "folio_P" in d.files else None
        s.seconds = (s.n if s.loop else s.n - 1) / s.fps  # of a loop: until its first frame comes again
        s.travel = (s.root[-1] - s.root[0]) * (s.n / (s.n - 1.0) if s.loop else 1.0)  # way of one round

    def at(s, t):
        x = float(t) * s.fps; x = x if s.loop else min(max(x, 0.0), s.n - 1.0); i = int(np.floor(x + 1e-9)); f = max(x - i, 0.0); k = i + 1; turn = lambda j: (j % s.n, s.travel * (j // s.n)) if s.loop else (min(j, s.n - 1), np.zeros(3))
        (a, ra), (b, rb) = turn(i), turn(k); lin = lambda A: A[a] * (1 - f) + A[b] * f

        def rot(q): p, r = q[a], q[b]; m = p * (1 - f) + r * np.where((p * r).sum(-1, keepdims=True) < 0, -f, f); return c.mat(m / np.linalg.norm(m, axis=-1, keepdims=True))
        R = rot(s.q); P = c.fk(R[None], lin(s.hips)[None])[0]; root = (s.root[a] + ra) * (1 - f) + (s.root[b] + rb) * f; return Posed(R, P, root, s.contact[a], (rot(s.folio[0]), lin(s.folio[1])) if s.folio else None)


def load(clip): return Clip(clip if str(clip).endswith(".npz") else "%s/%s.npz" % (c.ANIM, clip))


if __name__ == "__main__":
    for k in sys.argv[1:] or CLIPS:
        w = load(k); d = np.load("%s/%s.npz" % (c.ANIM, k), allow_pickle=True); err = max(np.abs(w.at(i / w.fps).R[[IDX[str(b)] for b in d["bones"]]] - d["R"][i]).max() for i in range(w.n)); half = [w.at((i + .5) / w.fps) for i in range(w.n - 1)]
        step = max(np.linalg.norm((w.at(t + .001).P + w.at(t + .001).root) - (w.at(t).P + w.at(t).root), axis=1).max() for t in ([w.seconds - .0005, 2 * w.seconds - .0005] if w.loop else [w.seconds - .0005]))
        print("%-13s %3d frames, %.3f s, %s, way of one round %.2f m, events %s | stored frames come back to %.0e, seam moves %.1f mm in 1 ms, bones keep their length to %.0e m" % (k, w.n, w.seconds, "loop" if w.loop else "once", np.linalg.norm(w.travel), w.events, err, step * 1000, max(abs(np.linalg.norm(p.P[IDX["LeftFoot"]] - p.P[IDX["LeftLowerLeg"]]) - np.linalg.norm(J[IDX["LeftFoot"]] - J[IDX["LeftLowerLeg"]])) for p in half)))
