"""python hero_json.py [--force] [--zones DIR] [--bones chains.json, may be given several times]   -> Assets/Art/Characters/occult_scholar_hero/hero.json

First version of the file that tells Unity what belongs to what. Zones and items are written down here; the capsules for the hanging things are
measured on the body (hero/work/rig/actor.npz). All fields are described in README.md. An existing file is only replaced with --force.
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..")); OUT = os.path.join(ROOT, "Assets", "Art", "Characters", "occult_scholar_hero", "hero.json")
ZONES = sys.argv[sys.argv.index("--zones") + 1] if "--zones" in sys.argv else os.path.join(ROOT, "hero", "work", "stage", "standin", "zones")
SLOTS = ["body", "hands", "feet", "belt", "off_hand"]
BASE = ["Body_Head", "Body_ArmR", "Body_HandL", "Body_Eyes", "Body_Hair", "Plain_Shirt", "Plain_Waist", "Plain_Hips", "Plain_Trousers", "Plain_Shoes"]
ITEMS = [
    dict(id="bound_greatcoat", slot="body", name="Bound greatcoat", show=["Bound_Coat", "Bound_Covers", "Bound_Under"], hide=["Plain_Shirt", "Plain_Waist", "Plain_Hips"]),
    dict(id="base_tweed_jacket", slot="body", name="Tweed jacket", show=["Tweed_Jacket", "Tweed_Under"], hide=["Plain_Shirt", "Plain_Waist"]),
    dict(id="bound_glove", slot="hands", name="Grey glove", show=["Bound_Glove"], hide=["Body_HandL"]),
    dict(id="bound_boots", slot="feet", name="Laced boots", show=["Bound_Boots"], hide=["Plain_Shoes", "Plain_Trousers"]),
    dict(id="base_worn_oxfords", slot="feet", name="Worn oxfords", show=["Tweed_Oxfords"], hide=["Plain_Shoes"]),
    dict(id="bound_belt", slot="belt", name="Belt and cross strap", show=["Bound_Belt_P"], hide=["Bound_Hipstrap_P"]),
    dict(id="base_satchel_strap", slot="belt", name="Satchel", show=["Tweed_Satchel_P"], hide=[]),
    dict(id="chained_folio", slot="off_hand", name="Chained folio", show=["Bound_Folio_P", "Bound_Hipstrap_P"], hide=[])]
# belts and bags lie differently over every set of clothes: ../fit.py makes them for the plain shirt (P), the tweed jacket (T) and the greatcoat (C); the one they were modelled on has no letter
VARIANTS = [dict(zone=z + "_P", use=z + e[z in ("Tweed_Satchel",)], **{"with": i}) for i, e in (("bound_greatcoat", ("", "_C")), ("base_tweed_jacket", ("_T", ""))) for z in ("Bound_Belt", "Bound_Folio", "Bound_Hipstrap", "Tweed_Satchel")] + [dict(zone="Plain_Hips", use="Plain_Hips_B", **{"with": "bound_boots"})]  # the seat over the trousers that are tucked into the boots: ../hipfit.py
FULL = ["bound_greatcoat", "bound_glove", "bound_boots", "bound_belt", "chained_folio"]
# which zone a chain of bones belongs to; the numbers of the springs stand in ../posed.py, where they are tried out
HANGS = dict(Coat="Bound_Coat", Cover="Bound_Covers", Folio="Bound_Folio", Satchel="Tweed_Satchel", Hair="Body_Hair")
sys.path.insert(0, os.path.join(HERE, ".."))
import posed


def capsules():
    """The capsules of ../posed.py, each in the space of its bone. Round a foot cloth goes the shortest way, a leg pushes it ahead."""
    S = {b["name"]: b for b in json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}; loc = lambda b, p: np.round((p - np.array(S[b]["head"])) @ np.array(S[b]["frame"]), 4).tolist()
    return [dict(bone=b, a=loc(b, p), b=loc(b, q), r=round(float(r), 4), **({"round": True} if "Foot" in b else {})) for b, p, q, r in posed.capsules(S)]


def lamps():
    """The weak violet light that comes out of the holes in the forearm: in front of the two large ones."""
    S = {b["name"]: b for b in json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}; s = S["RightLowerArm"]; e, w, F = np.array(s["head"]), np.array(s["tail"]), np.array(s["frame"]); L = np.linalg.norm(w - e); ax = (w - e) / L; a = np.array([0, -1.0, 0]); a -= ax * (a @ ax); a /= np.linalg.norm(a); b = np.cross(ax, a)
    p = np.mean([e + ax * t * L + (np.cos(q) * a + np.sin(q) * b) * .075 for t, q in ((.68, .55), (.40, .14))], 0); return [dict(zone="Body_ArmR", bone="RightLowerArm", at=np.round((p - e) @ F, 4).tolist(), color="#7B3CFF", lumen=.6, range=.55)]


def eyes():
    """Middle of each eyeball in the space of its bone: the eyes turn about this point, wherever the bone sits."""
    import face; S = {b["name"]: b for b in json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}; L = []; E = np.load(os.path.join(ZONES, "Body_Eyes_LOD0.npz"))
    for k, (c, r) in face.eyeballs(ZONES).items(): b = S["LeftEye" if k == "L" else "RightEye"]; L.append(dict(bone=b["name"], centre=np.round((c - b["head"]) @ np.array(b["frame"]), 5).tolist(), **({"gaze": np.round(E["gaze_" + k], 5).tolist()} if "gaze_" + k in E.files else {})))
    return L


def corners(bones):
    """What the joints of a chain carry, each point in the space of its bone: it never dips into the ground."""
    C = [(j, (np.array(b["corners"]) - b["head"]) @ np.array(b["frame"])) for j, b in enumerate(bones) if "corners" in b]
    return dict(corners=np.concatenate([p for _, p in C]).round(4).ravel().tolist(), cornerOf=[j for j, p in C for _ in p]) if C else {}


def springs():
    f = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--bones"] or [os.path.join(ROOT, "hero", "work", "stage", "standin", "chains.json")]; B = [b for p in f for b in json.load(open(p))]; G = {}
    for b in B: G.setdefault(b["name"] if b["name"].startswith("Cover") else b["name"].rsplit("_", 1)[0], []).append(b)
    L = []
    for g, bones in G.items():
        a = g.split("_")[0]
        if a in ("Swag", "Yoke") or bones[0]["name"].endswith("_Half"): continue
        k, d, gr, r = posed.SPRING[a]; tip = np.linalg.norm(np.array(bones[-1]["tail"]) - bones[-1]["head"]); L.append(dict(zone=HANGS[a], chain=[b["name"] for b in bones], stiffness=k, damping=d, gravity=gr, radius=r, tip=round(float(tip), 4), hold=posed.HOLD.get(a, 0), **({"lead": [*posed.LEAD[g], len(bones) // 2]} if g in posed.LEAD else {}), **({"hinge": list(posed.HINGE[a])} if a in posed.HINGE else {}), **({"over": True, "shortZone": posed.SHORT["tweed"][0], "shortRate": posed.SHORT["tweed"][1]} if a in posed.OVER else {}), **({"drag": posed.HEAVY[a][0], "most": list(posed.HEAVY[a][1])} if a in posed.HEAVY else {}), **corners(bones)))
    coat = [l["chain"][0] for l in L if l["zone"] == "Bound_Coat"]; return L, [dict(a=a, b=b, strength=q, group=g) for a, b, q, g in posed.LINKS if a in coat and b in coat], [dict(a=a, b=b, strength=0, group=g) for a, b, g in posed.NEAR if a in coat and b in coat]


def _place(b, p):
    """A point of the bind pose in the space of a bone."""
    return np.round((np.array(p, float) - b["head"]) @ np.array(b["frame"]), 5)


def drives():
    """What switches the corrective shapes on, see posed.drives(). Directions stand in Blender's axes of the bind pose."""
    return [dict(parent=p, bone=b, shapes=n, ways=D.round(5).ravel().tolist(), matrix=I.round(6).ravel().tolist()) for p, b, n, D, I in posed.drives()]


def boxes(bones):
    """What hangs at her hip as a box: inner side, edges and sample points in the space of its bone, see posed.BOX. The legs push it out, it holds the cloth."""
    L = []
    for a, b in posed.BOX.items():
        c = [q for q in bones if q["name"].startswith(a + "_")][-1]; F = np.array(c["frame"]); h = np.array(c["head"]); o = posed.un(np.array(b["out"], float)); p0 = np.array(b["at"], float); y, z = (g.ravel() for g in np.meshgrid(np.linspace(*b["y"], 5), np.linspace(*b["z"], 5))); P = np.stack([p0[0] - (o[1] * (y - p0[1]) + o[2] * (z - p0[2])) / o[0], y, z], 1)
        L.append(dict(zone=HANGS[a], bone=c["name"], at=_place(c, p0).tolist(), side=np.round(o @ F, 5).tolist(), back=np.round(F[1], 5).tolist(), up=np.round(F[2], 5).tolist(), rangeBack=[round(v - h[1], 4) for v in b["y"]], rangeUp=[round(v - h[2], 4) for v in b["z"]], turn=b["turn"], cloth=b["cloth"], gap=b["gap"], points=np.concatenate([_place(c, q) for q in P]).tolist()))
    return L


def arms(bones):
    """Which arm keeps off which box, and the balls along forearm and hand that do, see posed.Stage.OFF."""
    st = posed.Stage(); L = []
    for S, box, sg, far, lean, ys, zs in posed.Stage.OFF:
        c = next(b for b in bones if b["name"] == box); F = np.array(c["frame"]); h = np.array(c["head"]); n = np.array([sg, -lean, 0.0])
        L.append(dict(zone=HANGS[box.split("_")[0]], bone=box, arm=S + "UpperArm", side=np.round(n @ F, 5).tolist(), far=round(float(far - n @ h), 5), away=np.round(np.array([sg, 0, 0.0]) @ F, 5).tolist(), back=np.round(F[1], 5).tolist(), up=np.round(F[2], 5).tolist(), rangeBack=[round(v - h[1], 4) for v in ys], rangeUp=[round(v - h[2], 4) for v in zs],
                      balls=[dict(bone=b, at=_place(st.S[b], p).tolist(), r=r) for b, p, r in st._touch(S)]))
    return L


def quat(r):
    """x, y, z, w of a rotation matrix"""
    w = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]]); n = np.linalg.norm(w); a = np.arctan2(n / 2, (np.trace(r) - 1) / 2); u = w / n if n > 1e-9 else np.array([1.0, 0, 0]); return np.round([*(np.sin(a / 2) * u), np.cos(a / 2)], 6).tolist()


def loose():
    """How the left arm hangs when no book is worn, see posed.Stage._loose. Blender's axes."""
    F = posed.Stage()._hanging(); n = [f for f in F if f.startswith("Left") and "Arm" not in f and "Hand" not in f]
    return dict(zone=HANGS["Folio"], upper=quat(F["LeftUpperArm"]), lower=quat(F["LeftLowerArm"]), hand=quat(F["LeftHand"]), bend=np.round(F["bend"], 5).tolist(), swing=posed.Stage.HANG["swing"], fingers=n, turns=[v for f in n for v in quat(F[f])])


def ropes():
    """The chain between belt and book, see HeroRopes.cs."""
    f = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--bones"]; B = [b for p in f for b in json.load(open(p))]; c = [b for b in B if b["name"].startswith("Swag")]; S = {b["name"]: b for b in B + json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}
    if not c: return []
    loc = lambda b, p: np.round((np.array(p) - S[b]["head"]) @ np.array(S[b]["frame"]), 5).tolist(); ln = [float(np.linalg.norm(np.array(b["tail"]) - b["head"])) for b in c]; h = np.array(S["LeftHand"]["head"]); fist = h * .45 + np.array(S["LeftMiddleProximal"]["head"]) * .55 + np.array(S["LeftHand"]["frame"]) @ [0, 0, .025]
    return [dict(zone="Bound_Folio", to="Folio_2", hand="LeftHand", chain=[b["name"] for b in c], shown=round(sum(q for q, b in zip(ln, c) if not b.get("park")), 5), tail=loc("Folio_2", c[-1]["tail"]), palm=loc("LeftHand", fist), **{"from": "Hips"})]


if __name__ == "__main__":
    if os.path.exists(OUT) and "--force" not in sys.argv: sys.exit(OUT + " is there already, --force replaces it")
    S, L, N = springs(); C = [b for i, a in enumerate(sys.argv) if a == "--bones" for b in json.load(open(sys.argv[i + 1]))]; D = dict(slots=SLOTS, base=BASE, full=FULL, items=ITEMS, variants=VARIANTS, springs=S, links=L, near=N, ropes=ropes(), boxes=boxes(C), loose=loose(), arms=arms(C), drives=drives(), colliders=capsules(), lamps=lamps(), eyes=eyes(), lods=[.25, .10, .04, .008])
    json.dump(D, open(OUT, "w"), indent=1); print("wrote", OUT); print(json.dumps(D["colliders"]))
