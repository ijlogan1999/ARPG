"""Build every creature: textures -> per-enemy scripts (subprocesses) -> creature_manifest.json -> lineup.

Usage:  /opt/bpyenv/bin/python tools/blender/creatures/build_all.py [--jobs 2] [--skip-textures] [enemy_id ...]
Deterministic: fixed seeds everywhere; FBX files differ only by their embedded timestamp.
"""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PY = sys.executable
ART = os.path.join(REPO, "Assets", "Art", "Creatures")


def enemy_ids():
    with open(os.path.join(REPO, "Assets", "Data", "enemies.json")) as f:
        return [e["id"] for e in json.load(f)["enemies"]]


def run(eid):
    script = os.path.join(HERE, "enemies", f"{eid}.py")
    if not os.path.exists(script):
        return eid, "MISSING SCRIPT", 0.0
    t = time.time()
    p = subprocess.run([PY, script], cwd=os.path.join(HERE, "enemies"), capture_output=True, text=True)
    status = "ok" if p.returncode == 0 else "FAILED\n" + p.stdout[-1500:] + p.stderr[-1500:]
    return eid, status, time.time() - t


def write_manifest(ids):
    sys.path.insert(0, HERE)
    entries = []
    mats_used = set()
    for eid in ids:
        fp = os.path.join(ART, eid, f"{eid}.creature.json")
        if not os.path.exists(fp):
            continue
        with open(fp) as f:
            d = json.load(f)
        for v in d["variants"]:
            mats_used.update(v.get("materials", []))
            for pr in v.get("props", []):
                mats_used.update(pr.get("materials", []))
        entries.append(d)
    # material table (needs bpy-free import of the registry)
    from crlib import mats as reg
    manifest = {
        "version": 1,
        "generator": "tools/blender/creatures/build_all.py",
        "conventions": {
            "units": "metres, 1 unit = 1 m", "forward": "Blender -Y -> Unity +Z (FBX axis_forward -Z, up Y)",
            "lods": "<id>_LOD0 / <id>_LOD1 meshes in one FBX (Unity LODGroup auto-setup); LOD1 = 50% (boss 60%)",
            "humanoid_rig": "ART_DIRECTION 9.2 bone names; Rig=Humanoid, Copy From Other Avatar (CH_HumanBase) once the "
                            "shared base exists; until then Create From This Model works (all humanoids are T-pose).",
            "uv": "world-metre box projection; all textures tile 1 m = 1024 px -> set wrap Repeat",
            "hue": "slot M_Hue = Star-touched emissive -> SG_Hue sub-graph",
            "hallucinations": "phantoms reuse these models; swap every material slot to the phantom material at runtime",
            "sockets": "non-deform bones kept in the FBX (export with Only Deform Bones OFF so Root/sockets survive)",
        },
        "creatures": entries,
        "materials": {k: v for k, v in sorted(reg.describe_all().items()) if v["name"] in mats_used},
    }
    out = os.path.join(ART, "creature_manifest.json")
    with open(out, "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    return out


def main(argv):
    jobs = 2
    skip_tex = False
    ids = []
    i = 0
    while i < len(argv):
        if argv[i] == "--jobs":
            jobs = int(argv[i + 1]); i += 2
        elif argv[i] == "--skip-textures":
            skip_tex = True; i += 1
        elif argv[i] == "--manifest-only":
            print(write_manifest(enemy_ids())); return 0
        else:
            ids.append(argv[i]); i += 1
    if not skip_tex:
        subprocess.run([PY, os.path.join(HERE, "crlib", "textures.py")], check=True)
    todo = ids or enemy_ids()
    failed = []
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        for eid, status, dt in ex.map(run, todo):
            print(f"{eid:40s} {dt:6.1f}s {status if status == 'ok' else ''}")
            if status != "ok":
                print(status)
                failed.append(eid)
    print("manifest:", write_manifest(enemy_ids()))
    if not ids:
        subprocess.run([PY, os.path.join(HERE, "render_lineup.py")])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
