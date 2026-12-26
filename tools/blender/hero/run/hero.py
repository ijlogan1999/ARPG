"""Fills /hero: Blender source with rig, pieces, levels, materials and clips; the fine model; the game files; textures; a page that explains it.

python hero.py [no-high]   after stage/deliver.sh, because it takes the files that Unity uses (identical files are stored only once in Git LFS)
"""
import os, shutil, subprocess, sys, glob, json, re, collections
import numpy as np
R = "C:/Users/ijlog/Documents/ARPG/"; H = R + "hero/"; W = H + "work/"; A = R + "Assets/Art/Characters/occult_scholar_hero/"; S = R + "tools/blender/hero/stage/"; B = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
WHAT = collections.OrderedDict(Body_Head="head and neck, with mouth and lids", Body_ArmR="the changed right arm", Body_HandL="left hand", Body_Hair="hair, brows, lashes (cards)", Body_Eyes="eyeballs with a separate cornea and a tear line", Plain_Shirt="shirt, always underneath", Plain_Waist="waistband and braces", Plain_Hips="seat of the trousers", Plain_Hips_B="seat of the trousers over the laced boots",  Plain_Trousers="long trousers", Plain_Shoes="low plain shoes", Bound_Coat="greatcoat", Bound_Covers="book covers as a collar", Bound_Under="waistcoat and what of the shirt shows", Bound_Glove="grey glove", Bound_Boots="tall boots with tucked trousers", Bound_Belt="officer's belt and cross strap", Bound_Folio="the chained folio", Bound_Hipstrap="thin strap that carries the folio when the belt is not worn", Tweed_Jacket="tweed jacket", Tweed_Under="tie, and what of the shirt shows", Tweed_Oxfords="oxfords", Tweed_Satchel="satchel")


def run(*a):
    r = subprocess.run([B, "-b", "--factory-startup", "-noaudio", "-P", *a], capture_output=True, text=True, errors="replace"); L = [l for l in (r.stdout + r.stderr).splitlines() if re.match(r"SOURCE|HIGH|materials|Error|Traceback|  File|\w+Error", l)]; print("\n".join(L)[:1500]); return r.returncode


def table():
    N = {}
    for f in glob.glob(W + "zones/*_LOD*.npz"): z, k = re.match(r"(.+)_LOD(\d)\.npz", os.path.basename(f)).groups(); N.setdefault(z, {})[int(k)] = len(np.load(f)["F"])
    fit = sorted(z for z in N if z not in WHAT); L = ["| Piece | What | LOD0 | LOD1 | LOD2 | LOD3 |", "|---|---|---|---|---|---|"] + ["| `%s` | %s | %s |" % (z, w, " | ".join("%d" % N[z].get(k, 0) for k in range(4))) for z, w in WHAT.items() if z in N]; return "\n".join(L), ", ".join("`%s`" % z for z in fit)


def main():
    os.makedirs(H + "textures", exist_ok=True); os.makedirs(H + "clips", exist_ok=True); have = set()
    for f in glob.glob(A + "Textures/*.*"):
        if f.endswith(".meta"): continue
        shutil.copy2(f, H + "textures/"); have.add(os.path.basename(f))
    for f in glob.glob(H + "textures/*.*"):
        if os.path.basename(f) not in have: os.remove(f)  # left over from an earlier run of this script
    shutil.copy2(A + "occult_scholar_hero.fbx", H); [shutil.copy2(f, H + "clips/") for f in glob.glob(A + "Anim_*.fbx")]
    bones = ["--bones", W + "rig/chains.json", "--bones", W + "hair/hair_bones.json"]; run(S + "source.py", "--", "--zones", W + "zones", "--skeleton", W + "rig/skeleton.json", *bones, "--textures", H + "textures", "--clips", W + "anim", "--out", H + "occult_scholar.blend")
    if "no-high" not in sys.argv: run(S + "high.py", "--", "--sheets", W + "game", "--out", H + "occult_scholar_high.blend")
    nb = sum(len(json.load(open(f))) for f in (W + "rig/skeleton.json", W + "rig/chains.json", W + "hair/hair_bones.json")); t, fit = table()
    open(H + "README.md", "w", encoding="utf8").write(open(R + "tools/blender/hero/run/hero_readme.md", encoding="utf8").read().replace("{TABLE}", t).replace("{FIT}", fit).replace("{BONES}", str(nb)))
    for f in sorted(glob.glob(H + "*.*")): print("%8.1f MB  %s" % (os.path.getsize(f) / 1e6, os.path.basename(f)))
    print("%8.1f MB  textures (%d)" % (sum(os.path.getsize(f) for f in glob.glob(H + "textures/*")) / 1e6, len(have)))


main()
