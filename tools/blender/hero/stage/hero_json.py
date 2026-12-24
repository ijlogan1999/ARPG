"""python hero_json.py [--force] [--zones DIR] [--bones chains.json, may be given several times]   -> Assets/Art/Characters/occult_scholar_hero/hero.json

First version of the file that tells Unity what belongs to what. Zones and items are written down here; the capsules for the hanging things are
measured on the body (hero/work/rig/actor.npz). All fields are described in README.md. An existing file is only replaced with --force.
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..")); OUT = os.path.join(ROOT, "Assets", "Art", "Characters", "occult_scholar_hero", "hero.json")
ZONES = sys.argv[sys.argv.index("--zones") + 1] if "--zones" in sys.argv else os.path.join(ROOT, "hero", "work", "stage", "standin", "zones")
SLOTS = ["body", "hands", "feet", "belt", "off_hand"]
BASE = ["Body_Head", "Body_ArmR", "Body_HandL", "Body_Eyes", "Body_Hair", "Plain_Shirt", "Plain_Waist", "Plain_Trousers", "Plain_Shoes"]
ITEMS = [
    dict(id="bound_greatcoat", slot="body", name="Bound greatcoat", show=["Bound_Coat", "Bound_Covers", "Bound_Under"], hide=["Plain_Shirt", "Plain_Waist"]),
    dict(id="base_tweed_jacket", slot="body", name="Tweed jacket", show=["Tweed_Jacket", "Tweed_Under"], hide=["Plain_Shirt", "Plain_Waist"]),
    dict(id="bound_glove", slot="hands", name="Grey glove", show=["Bound_Glove"], hide=["Body_HandL"]),
    dict(id="bound_boots", slot="feet", name="Laced boots", show=["Bound_Boots"], hide=["Plain_Shoes", "Plain_Trousers"]),
    dict(id="base_worn_oxfords", slot="feet", name="Worn oxfords", show=["Tweed_Oxfords"], hide=["Plain_Shoes"]),
    dict(id="bound_belt", slot="belt", name="Belt and cross strap", show=["Bound_Belt_P"], hide=["Bound_Hipstrap_P"]),
    dict(id="base_satchel_strap", slot="belt", name="Satchel", show=["Tweed_Satchel_P"], hide=[]),
    dict(id="chained_folio", slot="off_hand", name="Chained folio", show=["Bound_Folio_P", "Bound_Hipstrap_P"], hide=[])]
# belts and bags lie differently over every set of clothes: ../fit.py makes them for the plain shirt (P), the tweed jacket (T) and the greatcoat (C); the one they were modelled on has no letter
VARIANTS = [dict(zone=z + "_P", use=z + e[z in ("Tweed_Satchel",)], **{"with": i}) for i, e in (("bound_greatcoat", ("", "_C")), ("base_tweed_jacket", ("_T", ""))) for z in ("Bound_Belt", "Bound_Folio", "Bound_Hipstrap", "Tweed_Satchel")]
FULL = ["bound_greatcoat", "bound_glove", "bound_boots", "bound_belt", "chained_folio"]
# which zone a chain of bones belongs to; the numbers of the springs stand in ../posed.py, where they are tried out
HANGS = dict(Coat="Bound_Coat", Cover="Bound_Covers", Folio="Bound_Folio", Satchel="Tweed_Satchel", Hair="Body_Hair")
sys.path.insert(0, os.path.join(HERE, ".."))
import posed


def capsules():
    """One capsule per limb: radius as wide as the leg really is, a little less so that cloth lies on it."""
    A = np.load(os.path.join(ROOT, "hero", "work", "rig", "actor.npz")); S = {b["name"]: b for b in json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}; names = [str(b) for b in A["bones"]]; C = []
    def add(b, lo, hi, scale=.92, part=0.5):
        s = S[b]; h, t, F = np.array(s["head"]), np.array(s["tail"]), np.array(s["frame"]); ln = np.linalg.norm(t - h); q = (A["V"][A["W"][:, names.index(b)] > part] - h) @ F; m = (q[:, 1] > lo * ln) & (q[:, 1] < hi * ln); c = np.median(q[m][:, [0, 2]], 0); r = float(np.median(np.hypot(q[m, 0] - c[0], q[m, 2] - c[1]))) * scale
        C.append(dict(bone=b, a=[round(float(c[0]), 4), round(lo * ln, 4), round(float(c[1]), 4)], b=[round(float(c[0]), 4), round(hi * ln, 4), round(float(c[1]), 4)], r=round(r, 4)))
    for s in ("Left", "Right"): add(s + "UpperLeg", .05, .95); add(s + "LowerLeg", .02, .85)
    add("Hips", .0, .9, .80, .4); return C


def lamps():
    """The weak violet light that comes out of the holes in the forearm: in front of the two large ones."""
    S = {b["name"]: b for b in json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}; s = S["RightLowerArm"]; e, w, F = np.array(s["head"]), np.array(s["tail"]), np.array(s["frame"]); L = np.linalg.norm(w - e); ax = (w - e) / L; a = np.array([0, -1.0, 0]); a -= ax * (a @ ax); a /= np.linalg.norm(a); b = np.cross(ax, a)
    p = np.mean([e + ax * t * L + (np.cos(q) * a + np.sin(q) * b) * .075 for t, q in ((.68, .55), (.40, .14))], 0); return [dict(zone="Body_ArmR", bone="RightLowerArm", at=np.round((p - e) @ F, 4).tolist(), color="#7B3CFF", lumen=1.3, range=.55)]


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
        if a == "Swag": continue
        k, d, gr, r = posed.SPRING[a]; tip = np.linalg.norm(np.array(bones[-1]["tail"]) - bones[-1]["head"]); L.append(dict(zone=HANGS[a], chain=[b["name"] for b in bones], stiffness=k, damping=d, gravity=gr, radius=r, tip=round(float(tip), 4), hold=posed.HOLD.get(a, 0), **({"hinge": list(posed.HINGE[a])} if a in posed.HINGE else {}), **({"over": True} if a in posed.OVER else {}), **corners(bones)))
    coat = [l["chain"][0] for l in L if l["zone"] == "Bound_Coat"]; return L, [dict(a=a, b=b, strength=q) for a, b, q in posed.LINKS if a in coat and b in coat]


def ropes():
    """The chain between belt and book, see HeroRopes.cs."""
    f = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--bones"]; B = [b for p in f for b in json.load(open(p))]; c = [b for b in B if b["name"].startswith("Swag")]; S = {b["name"]: b for b in B + json.load(open(os.path.join(ROOT, "hero", "work", "rig", "skeleton.json")))}
    if not c: return []
    loc = lambda b, p: np.round((np.array(p) - S[b]["head"]) @ np.array(S[b]["frame"]), 5).tolist(); ln = [float(np.linalg.norm(np.array(b["tail"]) - b["head"])) for b in c]; h = np.array(S["LeftHand"]["head"]); fist = h * .45 + np.array(S["LeftMiddleProximal"]["head"]) * .55 + np.array(S["LeftHand"]["frame"]) @ [0, 0, .025]
    return [dict(zone="Bound_Folio", to="Folio_2", hand="LeftHand", chain=[b["name"] for b in c], shown=round(sum(q for q, b in zip(ln, c) if not b.get("park")), 5), tail=loc("Folio_2", c[-1]["tail"]), palm=loc("LeftHand", fist), **{"from": "Hips"})]


if __name__ == "__main__":
    if os.path.exists(OUT) and "--force" not in sys.argv: sys.exit(OUT + " is there already, --force replaces it")
    S, L = springs(); D = dict(slots=SLOTS, base=BASE, full=FULL, items=ITEMS, variants=VARIANTS, springs=S, links=L, ropes=ropes(), colliders=capsules(), lamps=lamps(), eyes=eyes(), lods=[.25, .10, .04, .008])
    json.dump(D, open(OUT, "w"), indent=1); print("wrote", OUT); print(json.dumps(D["colliders"]))
