"""python hair_zones.py [--hair hair.npz] --out DIR   -> Body_Hair_LOD0..3.npz and Body_Eyes_LOD0.npz for export_model.py

Sorts the parts of hero/work/hair/hair.npz (fields <part>|V F UV N W B M, see ../hair) into the zones of the model:
  Hair_LOD<k>                  -> Body_Hair_LOD<k>, brows and lashes with it in the first three levels
  EyeL, EyeR, Cornea*, Tear*   -> Body_Eyes_LOD0 (whatever else is in the file goes there too, so that nothing gets lost unseen)
Blend shapes come along; parts without them get zeros. Centre and radius of the balls are kept as eye_L, eye_R, their direction at rest as gaze_L, gaze_R for the lids and the look (face.py, hero_json.py).
The bones of the long locks stand in hair_bones.json beside it: pass that file to export_model.py, export_clips.py and hero_json.py as one more --bones.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def join(D, parts):
    """Several parts as one zone: one list of bones, one list of materials."""
    bones, mats, out = [], [], dict(V=[], F=[], N=[], UV0=[], W=[], mat=[]); n = 0; shapes = sorted({k.split("|")[1] for k in D.files if "|shape_" in k and k.split("|")[0] in parts}); out.update({s: [] for s in shapes})
    for p in parts:
        for b in np.atleast_1d(D[p + "|B"]): bones += [str(b)] * (str(b) not in bones)
    for p in parts:
        V, F, B, m = D[p + "|V"], D[p + "|F"], [str(b) for b in np.atleast_1d(D[p + "|B"])], str(D[p + "|M"]); W = np.zeros((len(V), len(bones)), np.float32); w = np.asarray(D[p + "|W"], np.float32).reshape(len(V), -1)
        for k, b in enumerate(B): W[:, bones.index(b)] = w[:, k]
        if m not in mats: mats.append(m)
        for k, a in dict(V=V, F=F + n, N=D[p + "|N"], UV0=D[p + "|UV"], W=W, mat=np.full(len(F), mats.index(m), np.int32)).items(): out[k].append(a)
        for s in shapes: out[s].append(D[p + "|" + s] if p + "|" + s in D.files else np.zeros((len(V), 3), np.float32))
        n += len(V)
    out = {k: np.concatenate(a) for k, a in out.items()}; return dict(out, UV1=out["UV0"], bones=np.array(bones), mats=np.array(mats))


if __name__ == "__main__":
    D = np.load(arg("--hair", os.path.join(ROOT, "hero", "work", "hair", "hair.npz")), allow_pickle=False); out = arg("--out"); os.makedirs(out, exist_ok=True)
    parts = [k[:-2] for k in D.files if k.endswith("|V")]; small = [p for p in parts if p.startswith(("Brow", "Lash"))]; eyes = [p for p in parts if p not in small and not p.startswith("Hair_LOD")]
    Z = {"Body_Hair_LOD%d" % k: ["Hair_LOD%d" % k] + (small if k < 3 else []) for k in range(4) if "Hair_LOD%d" % k in parts}
    if eyes: Z["Body_Eyes_LOD0"] = eyes
    for z, p in Z.items():
        a = join(D, p); a.update({"eye_" + s: np.append(D["Eye%s|centre" % s], D["Eye%s|radius" % s]) for s in "LR" if z == "Body_Eyes_LOD0" and "Eye%s|centre" % s in D.files}); a.update({"gaze_" + s: D["Eye%s|gaze" % s] for s in "LR" if z == "Body_Eyes_LOD0" and "Eye%s|gaze" % s in D.files}); np.savez(os.path.join(out, z + ".npz"), **a); print("%-16s %6d triangles  %s  %s" % (z, len(a["F"]), " ".join(p), " ".join(a["mats"])))
