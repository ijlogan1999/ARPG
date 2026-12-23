"""The hero's body: blend of the two base bodies, reshaped to her proportions, set into the rest pose.

Writes hero/work/body.npz: V (level 3), J (joints), T (tips), names, W1 (weights level 1).
"""
import os, sys, time
import numpy as np
from scipy.sparse import load_npz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, sculpt
from sculpt import fall, smoothstep
WORK = rig.WORK

# length and thickness per bone (across, along, across)
PROP = {
    "Hips": (.94, 1.00, .92), "Spine": (.93, 1.03, .90), "Chest": (.94, 1.03, .90), "UpperChest": (.97, 1.03, .93),
    "Neck": (.90, 1.18, .92), "Head": (.975, 1.0, .985), "Jaw": (1, 1, 1),
    "UpperLeg": (.82, 1.13, .84), "LowerLeg": (.86, 1.14, .86), "Foot": (1.06, 1.17, 1.10), "Toes": (1.06, 1.12, 1.08),
    "Shoulder": (1.0, 1.0, .95), "UpperArm": (.80, 1.12, .82), "LowerArm": (.86, 1.14, .86), "Hand": (.97, 1.07, .97),
}
FINGER = (.94, 1.10, .94)


def proportions():
    s = {}
    for b in rig.BONES:
        k = b.replace("Left", "").replace("Right", "")
        s[b] = PROP.get(k, FINGER if any(f in k for f in ("Thumb", "Index", "Middle", "Ring", "Little")) else (1, 1, 1))
    # the changed arm has grown a little: nobody should notice, everybody should feel it
    s["RightLowerArm"] = (.86, 1.17, .86)
    for f in ("Index", "Middle", "Ring", "Little"):
        for p in ("Proximal", "Intermediate", "Distal"):
            s["Right" + f + p] = (.92, 1.15, .92)
    return s


REST = {"LeftUpperArm": [(rig.Y, -7)], "RightUpperArm": [(rig.Y, 7)], "LeftUpperLeg": [(rig.Y, 2.6)], "RightUpperLeg": [(rig.Y, -2.6)]}
HEEL = 13.0  # degrees: she stands in boots with a 35 mm heel
RESTL = {s + "Foot": [("x", -HEEL)] for s in ("Left", "Right")} | {s + "Toes": [("x", HEEL)] for s in ("Left", "Right")}


def base_mix(D, face=0.42, hands=0.55, rest=0.35):
    F, M = D["VF"].astype(float), D["VM"] - np.array([0, 0, .0393])
    mid = (F + M) / 2
    w = np.full(len(F), rest)
    h = smoothstep((mid[:, 2] - 1.36) / .06); w = w * (1 - h) + face * h
    a = smoothstep((np.abs(mid[:, 0]) - .285) / .075) * smoothstep((1.04 - mid[:, 2]) / .10); w = w * (1 - a) + hands * a
    return F * (1 - w[:, None]) + M * w[:, None]


def main():
    t0 = time.time()
    D = np.load(os.path.join(WORK, "base.npz")); w1 = np.load(os.path.join(WORK, "w1.npz"))
    V = base_mix(D); m = sculpt.Mesh(V, D["F"])
    # flat, bony chest: thirty years of desk work, under a waistcoat
    N = m.normals()
    for s in (1, -1):
        c = np.array([.085 * s, -.115, 1.165])
        w = fall(np.linalg.norm((m.V - c) / [1.0, 1.1, 1.05], axis=1), .125)
        front = smoothstep((-.045 - m.V[:, 1]) / .05)
        tgt = -.088 - .02 * np.cos(np.clip(m.V[:, 0] / .16, -1, 1) * np.pi / 2)
        dy = np.maximum(tgt - m.V[:, 1], 0)
        m.V[:, 1] += dy * w * front * .78
    m.smooth((fall(np.linalg.norm(m.V - [0, -.1, 1.16], axis=1), .22) > 0) * 1.0 * (m.V[:, 1] < -.03), 25)
    S13 = load_npz(os.path.join(WORK, "S13.npz"))
    W = (S13 @ w1["W"]).astype(np.float64); W = m.diffuse(W, 12); W /= W.sum(1, keepdims=True)
    names = [str(n) for n in w1["names"]]
    M, J, T = rig.pose(G=REST, L=RESTL, scale=proportions())
    P = rig.skin(m.V, W, M, names)
    dz = .014 - P[:, 2].min(); P[:, 2] += dz  # 14 mm of sole under the ball of the foot
    for d in (J, T):
        for k in d: d[k] = d[k] + [0, 0, dz]
    print("height", P[:, 2].max().round(3), "hip", J["LeftUpperLeg"].round(3), "shoulder", J["LeftUpperArm"].round(3), "wrist", J["LeftHand"].round(3), "head joint", J["Head"].round(3), "ankle", J["LeftFoot"].round(3))
    np.savez(os.path.join(WORK, "body0.npz"), V=P.astype(np.float32), names=np.array(names), J=np.array([J[b] for b in names]), Tn=np.array(list(T)), T=np.array([T[k] for k in T]))
    np.save(os.path.join(WORK, "w3.npy"), W.astype(np.float32))
    print("%.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
