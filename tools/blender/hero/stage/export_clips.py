"""Clips for Unity from hero/work/anim/<clip>.npz.

blender -b --factory-startup -noaudio -P export_clips.py -- --clips DIR --skeleton skeleton.json --out FOLDER [--only walk,run]

Reads fps, bones, R (frames, bones, 3, 3: world rotation of the bone on top of its rest frame), hips (frames, 3), root (frames, 2: travel that was taken
out, forward is -Y), loop, contact, events (JSON text). Writes FOLDER/Anim_<clip>.fbx (armature only) and FOLDER/clips.json.
A loop gets its first frame again at the end, so that it lasts frames / fps seconds in Unity.

A thing that a clip moves itself (the folio in the strike) comes as <name>_R (frames, 3, 3: rotation on top of the rest pose) and <name>_P (frames, 3: where
its middle is, travel taken out). --bones chains.json has to name its bone and --prop folio:Folio_2:.226,0,.868 which bone it is and where its middle rests.
"""
import bpy, sys, os, json, glob
import numpy as np
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_model as X


def quats(M):
    """Matrices to quaternions without sign flips along the frames."""
    q = np.array([list(Matrix(m.tolist()).to_quaternion()) for m in M])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] = -q[i]
    return q


def reference(name, skeleton, D, B, ix, n=9):
    """Where every joint has to be at a few moments, in Unity's axes, for HeroCheck."""
    R, hips = D["R"].astype(float), D["hips"].astype(float); J = {b["name"]: np.array(b["head"], float) for b in B}; T = {b["name"]: np.array(b["tail"], float) for b in B}; frames = np.unique(np.linspace(0, len(R) - 1, n).round().astype(int)); L = []
    for f in frames:
        P, W = {}, {}
        for b in B:
            k, p = b["name"], b["parent"]; W[k] = R[f, ix[k]] if k in ix else W.get(p, np.eye(3)); P[k] = hips[f] if k == "Hips" else J[k] if not p else P[p] + W[p] @ (J[k] - J[p])
        tip = {k: P[k] + W[k] @ (T[k] - J[k]) for k in P}; L.append(dict(time=float(f / float(D["fps"])), points=[round(float(q), 5) for k in P for v in (P[k], tip[k]) for q in (-v[0], v[2], -v[1])]))
    d = os.path.join(os.path.dirname(os.path.abspath(skeleton)), "..", "stage", "check"); os.makedirs(d, exist_ok=True); json.dump(dict(clip=name, bones=[b["name"] for b in B], lengths=[float(np.linalg.norm(T[b["name"]] - J[b["name"]])) for b in B], moments=L), open(os.path.join(d, name + ".json"), "w"))


def props(D, bones):
    """Tracks of things that are not part of the body, as place and rotation of their bone in Unity's axes, relative to the hero."""
    L = []
    for a in X.args("--prop"):
        name, bone, c = a.split(":"); c = np.array([float(q) for q in c.split(",")])
        if name + "_P" not in D or bone not in bones: continue
        b = bones[bone]; F, h = np.array(b["frame"], float), np.array(b["head"], float); C = np.array([[-1.0, 0, 0], [0, 0, 1], [0, -1, 0]]); S = np.diag([-1.0, 1, 1]); q0 = None; T = []
        for M, P in zip(D[name + "_R"].astype(float), D[name + "_P"].astype(float)):
            u, _s, v = np.linalg.svd(M); M = u @ v; q = np.array(Matrix((C @ M @ F @ S).tolist()).to_quaternion()); q = -q if q0 is not None and q @ q0 < 0 else q; q0 = q; T += np.round(C @ (P + M @ (h - c)), 5).tolist() + np.round([q[1], q[2], q[3], q[0]], 5).tolist()
        L.append(dict(bone=bone, track=T)); print("  carries", name, "as", bone)
    return L


def clip(f, skeleton, out):
    D = np.load(f); name = os.path.basename(f)[:-4]; s = X.fresh(); arm, B = X.armature([skeleton]); ix = {str(b): i for i, b in enumerate(D["bones"])}; fps = int(round(float(D["fps"]))); loop = bool(D["loop"]); R, hips, root = D["R"].astype(float), D["hips"].astype(float), D["root"].astype(float); n = len(R); sec = (n if loop else n - 1) / fps
    speed = float(np.linalg.norm(root[-1] - root[0])) / ((n - 1) / fps) if n > 1 else 0.0
    if loop: R, hips = np.concatenate([R, R[:1]]), np.concatenate([hips, hips[:1]]); root = np.concatenate([root, root[:1] + (root[-1] - root[0]) * n / (n - 1)])
    s.render.fps = fps; s.frame_start, s.frame_end = 0, len(R) - 1; act = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = act; slot = act.slots.new("OBJECT", arm.name) if not len(act.slots) else act.slots[0]; arm.animation_data.action_slot = slot; strip = act.layers.new("L").strips.new(type="KEYFRAME"); bag = strip.channelbag(slot, ensure=True); t = np.arange(len(R), dtype=np.float32); eye = np.broadcast_to(np.eye(3), (len(R), 3, 3))
    def curve(path, i, v): c = bag.fcurves.new(path, index=i); c.keyframe_points.add(len(t)); c.keyframe_points.foreach_set("co", np.column_stack([t, v]).astype(np.float32).ravel()); c.keyframe_points.foreach_set("interpolation", np.full(len(t), 1, np.int32)); c.update()
    W = {}
    for b in B:
        k, p = b["name"], b["parent"]; F = np.array(b["frame"], float); W[k] = R[:, ix[k]] if k in ix else W[p] if p else eye; P = W[p] if p else eye; basis = np.einsum("ji,fkj,fkl,lm->fim", F, P, W[k], F); pb = arm.pose.bones[k]; pb.rotation_mode = "QUATERNION"; q = quats(basis)
        for i in range(4): curve('pose.bones["%s"].rotation_quaternion' % k, i, q[:, i])
        if k == "Hips":
            for i, v in enumerate(((hips - b["head"]) @ F).T): curve('pose.bones["Hips"].location', i, v)
    # does Blender stand where the arrays say?
    J = {b["name"]: np.array(b["head"]) for b in B}; pos = {"Root": J["Root"]}; m = len(R) // 3; s.frame_set(m)
    for b in B:
        if b["name"] == "Hips": pos["Hips"] = hips[m]
        elif b["parent"]: pos[b["name"]] = pos[b["parent"]] + W[b["parent"]][m] @ (J[b["name"]] - J[b["parent"]])
    reference(name, skeleton, D, B, ix); off = max(np.linalg.norm(np.array(arm.pose.bones[k].head) - p) for k, p in pos.items()); path = os.path.join(out, "Anim_%s.fbx" % name); X.fbx(path, [arm], anim=True); ev = json.loads(str(D["events"])) if "events" in D else {}; con = D["contact"] if "contact" in D else np.zeros((n, 4), bool)
    print("CLIP %-14s %3d frames %.2f s loop %d speed %.2f m/s, joints off by %.5f m, %s" % (name, len(R), sec, loop, speed, off, ev), flush=True); assert off < 2e-3, name
    # Unity: x is her right, z is forward
    return dict(id=name, file=os.path.basename(path), loop=loop, fps=fps, frames=len(R), seconds=round(sec, 5), speed=round(speed if loop else 0.0, 4), forward=np.round(root[0, 1] - root[:, 1], 4).tolist(), side=np.round(root[0, 0] - root[:, 0], 4).tolist(), events=[dict(name=k, time=round(float(v), 4)) for k, v in ev.items()], props=props(D, BONES), left=(con[:, 0] | con[:, 1]).astype(int).tolist(), right=(con[:, 2] | con[:, 3]).astype(int).tolist())


BONES = {}


if __name__ == "__main__":
    BONES.update({b["name"]: b for q in X.args("--bones") for b in json.load(open(q))})
    out = os.path.abspath(X.arg("--out")); only = X.arg("--only"); L = []; f = os.path.join(out, "clips.json"); old = {c["id"]: c for c in json.load(open(f))["clips"]} if os.path.exists(f) and only else {}
    for p in sorted(glob.glob(os.path.join(X.arg("--clips"), "*.npz"))):
        if only and os.path.basename(p)[:-4] not in only.split(","): continue
        c = clip(p, X.arg("--skeleton"), out); old[c["id"]] = c
    json.dump(dict(clips=list(old.values())), open(f, "w"), indent=1); print("wrote", f, list(old), flush=True)
