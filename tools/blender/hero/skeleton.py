"""python skeleton.py   -> hero/work/rig/skeleton.json (bones of the hero in the rest pose, Blender axes: she faces -Y, Z is up, metres) and actor.npz (her plain body as a light skinned stand-in for tests).

Bone names are Unity's HumanBodyBones. frame: columns X Y Z of the bone in world axes; Y runs along the bone, X is the hinge the joint bends around.
"""
import os, json
import numpy as np
import rig, tailor as T, figure as f
OUT = os.path.join(T.WORK, "rig"); os.makedirs(OUT, exist_ok=True)


def bones():
    """{name: (parent, head, tail, frame)} in an order in which parents come first."""
    b, J, Tp = f.rest("L2"); J = {k: np.array(v, float) for k, v in J.items()}
    for s in ("Left", "Right"): J[s + "LittleProximal"] += (J[s + "LittleIntermediate"] - J[s + "LittleProximal"]) * .21  # it sat inside the palm: from the knuckle to the web is about half of the first bone, as with the other fingers
    F = rig.frames(J, Tp); B = {"Root": (None, np.zeros(3), np.array([0, 0, .1]), np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]))}
    for n in rig.BONES: B[n] = (rig.PARENT[n] or "Root", np.asarray(J[n], float), np.asarray(rig.tail(n, J, Tp), float), F[n])
    for s in ("Left", "Right"):
        for a in ("UpperArm", "LowerArm"): p, h, t, m = B[s + a]; B[s + a + "_Twist"] = (s + a, h + (t - h) * .5, t, m)
    return B


if __name__ == "__main__":
    B = bones(); json.dump([dict(name=n, parent=p, head=h.round(5).tolist(), tail=t.round(5).tolist(), frame=np.asarray(m).round(6).tolist()) for n, (p, h, t, m) in B.items()], open(os.path.join(OUT, "skeleton.json"), "w"), indent=1)
    b, J, Tp = f.rest("L2"); print(len(B), "bones", {k: np.round(B[k][1], 3).tolist() for k in ("Hips", "RightHand", "LeftHand", "Head", "LeftFoot")}); print(type(b), [a for a in vars(b)][:20])
    # stand-in: the light meshes of the plain look, each point moves with the nearest point of her body
    from scipy.spatial import cKDTree
    D = np.load(os.path.join(T.WORK, "game", "parts_under.npz")); V, F, P, n = [], [], [], 0; parts = [str(k) for k in D["parts"] if str(k) + "|LV" in D]
    for i, k in enumerate(parts): v = D[k + "|LV"]; V.append(v); F.append(D[k + "|LF"] + n); P.append(np.full(len(v), i)); n += len(v)
    V, F, P = np.concatenate(V), np.concatenate(F), np.concatenate(P); d, i = cKDTree(b.V).query(V, k=4, workers=-1); w = 1 / np.maximum(d, 1e-4); w /= w.sum(1, keepdims=True); W = np.einsum("nk,nkb->nb", w, b.W[i]); W[W < .01] = 0; W /= W.sum(1, keepdims=True)
    np.savez(os.path.join(OUT, "actor.npz"), V=V.astype(np.float32), F=F.astype(np.int32), W=W.astype(np.float32), bones=np.array(b.names), part=P, parts=np.array(parts)); print("actor", V.shape, F.shape, W.shape)
