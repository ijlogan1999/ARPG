"""One command for hair, brows, lashes and eyes of the hero:

python tools/blender/hero/hair/build.py [--no-textures]      -> hero/work/hair/hair.npz, hair_bones.json and hero/work/hair/tex/*.png

Reads the head from hero/work/fig/hero_a.npz (part "body") and the bones from hero/work/rig/skeleton.json. See README.md for the fields.
"""
import json, os, sys, time
from multiprocessing import Process
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import atlas, cards, eyes, groom


def store(D, name, p, slot, bones):
    """One part into the dictionary that becomes hair.npz."""
    n, u = len(p["V"]), np.unique(p["F"])
    if len(u) < n: i = np.full(n, -1); i[u] = np.arange(len(u)); p = {k: i[a] if k == "F" else a[u] if np.ndim(a) and len(a) == n else a for k, a in p.items()}  # no loose points
    f32 = lambda a: np.asarray(a, np.float32); D[name + "|V"], D[name + "|F"], D[name + "|UV"], D[name + "|N"], D[name + "|T"] = f32(p["V"]), np.asarray(p["F"], np.int32), f32(p["UV"]), f32(p["N"]), f32(p["T"]); W = np.asarray(p["W"], float); W = W / W.sum(1, keepdims=True); D[name + "|W"], D[name + "|B"], D[name + "|M"] = f32(W), np.array(bones), np.array(slot)
    if "S" in p: D[name + "|S"] = f32(p["S"])
    if "C" in p: D[name + "|C"] = f32(p["C"])
    for k in p:
        if k.startswith("shape_") or k in ("centre", "radius", "gaze"): D[name + "|" + k] = f32(p[k])


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(atlas.TEX, exist_ok=True); D = {}; h = groom.Head(); eyes.follow(os.path.join(groom.WORK, "fig", "hero_a.npz")); edges = {s: eyes.lids(h, s) for s in "LR"}; print("head and lids %.1fs, %d points" % (time.time() - t0, len(h.V)), flush=True)
    paint = [] if "--no-textures" in sys.argv else [Process(target=atlas.build), Process(target=eyes.paint, args=(edges,))]; [p.start() for p in paint]
    H, B = cards.build(h); print("cards %.1fs" % (time.time() - t0), flush=True)
    for k, p in H.items(): store(D, k, p, "Hair_Hair", ("Head",) + cards.CHAIN)
    for k, (p, slot, bones) in eyes.build(h, edges).items(): store(D, k, p, slot, bones)
    print("eyes %.1fs" % (time.time() - t0), flush=True)
    D["names"] = np.array([k[:-2] for k in D if k.endswith("|V")]); np.savez_compressed(os.path.join(atlas.OUT, "hair.part.npz"), **D); os.replace(os.path.join(atlas.OUT, "hair.part.npz"), os.path.join(atlas.OUT, "hair.npz")); json.dump(B, open(os.path.join(atlas.OUT, "hair_bones.json"), "w"), indent=1)
    for k in D["names"]: print("  %-10s %6d triangles %6d points  %s" % (k, len(D[k + "|F"]), len(D[k + "|V"]), D[k + "|M"]))
    [p.join() for p in paint]; assert all(p.exitcode == 0 for p in paint), "a sheet was not painted"
    print("BUILD %.1fs -> %s" % (time.time() - t0, os.path.join(atlas.OUT, "hair.npz")))
