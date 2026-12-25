"""Pictures of the Unity scene for the reviews of step 8.

python round8.py write            -> hero/work/stage/shots/review8.json, the order for HeroCapture (see stage/README.md)
python round8.py sheets <folder>  -> reviews/<folder>/*.jpg from the pictures it made
"""
import json, os, sys, glob
from PIL import Image
import final
R = "C:/Users/ijlog/Documents/ARPG/"; O = R + "hero/work/stage/review8/"
TWEED = "base_tweed_jacket,base_worn_oxfords,base_satchel_strap"; MIX = "base_tweed_jacket,bound_glove,bound_boots,bound_belt,chained_folio"; MIX2 = "bound_greatcoat,base_worn_oxfords,base_satchel_strap"
LAMP, SHADE, YARD, LIT = dict(x=-1.2, z=2.0, heroYaw=150), dict(x=.5, z=-3.0, heroYaw=60), dict(x=1.5, z=1.2, heroYaw=215), dict(x=-2.2, z=1.6, heroYaw=45)


def shots():
    L = []; add = lambda name, **k: L.append(dict(dict(name=name, kind="still", clip="idle", time=.5, settle=30, lids=0), **k)); play = lambda name, **k: L.append(dict(dict(name=name, kind="play", every=6, camera="game", width=800, height=600, x=2.4, z=1.0, heroYaw=215), **k))
    add("game_far", camera="game", distance=16.5, width=1920, height=1080, **YARD); add("game_lamp", camera="game", distance=16.5, width=1920, height=1080, **LAMP)
    for n, c, t in (("cast", "cast", .95), ("strike", "strike", .48), ("run", "run", .2), ("roll", "roll", .42)): add("act_" + n, clip=c, time=t, camera="game", distance=16.5, width=1920, height=1080, **YARD)
    for i, g in enumerate(("full", TWEED, "none", MIX, MIX2)): add("set_%d" % i, gear=g, camera="orbit", yaw=-12, pitch=50, distance=9, fov=15, target="0.95", width=640, height=800, **YARD); add("near_%d" % i, gear=g, camera="orbit", yaw=25, pitch=8, distance=4.4, fov=30, target="0.95", width=640, height=800, **YARD)
    for n, w, y in (("yard", YARD, 25), ("yardback", YARD, 205), ("lamp", LIT, -30), ("lampback", LIT, 200), ("shade", SHADE, 25), ("shadeback", SHADE, 215)): add("light_" + n, camera="orbit", yaw=y, pitch=8, distance=4.4, fov=30, target="0.95", width=640, height=800, **w)
    head = dict(camera="orbit", target="Head", pitch=2, distance=.75, fov=30, up=.04, look=1, lids=0, width=800, height=800)
    for n, y in (("front", 5), ("left", 60), ("right", -50)): add("face_" + n, yaw=y, **{**head, "width": 1600, "height": 1600}, **YARD)
    near = lambda name, target, yaw, pitch, distance, **k: add(name, camera="orbit", target=target, yaw=yaw, pitch=pitch, distance=distance, fov=30, width=800, height=800, **dict(final.QUAY, **k))
    near("arm", "RightLowerArm", 10, 5, .85, up=-.08); near("arm_cast", "RightLowerArm", 50, 10, 1.0, clip="cast", time=.95, x=.2, z=1.6, heroYaw=240); near("glove", "LeftHand", 50, 10, 1.05, up=-.08); near("collar", "1.52", 195, 14, 1.35, **final.BACK); near("belt", "1.10", 5, 5, 1.2); near("boots", "0.25", -20, 15, 1.4)
    [add(n, **dict(k, camera="orbit", settle=40)) for n, k in final.STILLS.items() if n.startswith("beauty")]
    [L.append(dict(name="turn_" + n, kind="turn", frames=8, gear=g, clip="idle", time=1, settle=40, spin=True, pitch=3, distance=5.1, fov=28, target="0.95", width=500, height=625, **final.TURN)) for n, g in (("own", "full"), ("gear", TWEED))]
    play("play_run", seconds=3.4, keys=[dict(key="c", at=.02, until=.08), dict(key="a", at=1.4, until=3.0), dict(key="leftShift", at=1.4, until=3.0)]); play("play_roll", seconds=3.4, keys=[dict(key="c", at=.02, until=.08), dict(key="a", at=1.3, until=3.0), dict(key="space", at=1.9, until=1.96)])  # the camera needs a second to come near
    return L


def row(names, w, h):
    I = [Image.open(O + n + ".jpg").convert("RGB").resize((w, h), 3) if os.path.exists(O + n + ".jpg") else Image.new("RGB", (w, h), (90, 0, 0)) for n in names]; o = Image.new("RGB", (len(I) * (w + 6) - 6, h), (12, 12, 12)); [o.paste(i, (k * (w + 6), 0)) for k, i in enumerate(I)]; return o


def sheet(path, rows):
    W = max(r.width for r in rows); o = Image.new("RGB", (W, sum(r.height + 6 for r in rows) - 6), (12, 12, 12)); y = 0
    for r in rows: o.paste(r, (0, y)); y += r.height + 6
    k = min(1, 2000 / o.width); o = o.resize((int(o.width * k), int(o.height * k)), 3); o.save(path, quality=90); print(os.path.basename(path), o.size)


if sys.argv[1] == "write":
    p = R + "hero/work/stage/shots/review8.json"; json.dump(dict(output=O, width=1600, height=900, format="jpg", shots=shots()), open(p, "w"), indent=1); print(p, len(shots()), "shots")
else:
    D = R + "reviews/%s/" % sys.argv[2]; os.makedirs(D, exist_ok=True)
    for n in ("game_far", "game_lamp"): Image.open(O + n + ".jpg").convert("RGB").save(D + n + ".jpg", quality=92)
    for n in ("cast", "strike", "run", "roll"): Image.open(O + "act_%s.jpg" % n).crop((600, 270, 1320, 810)).save(O + "cut_%s.jpg" % n, quality=95)
    sheet(D + "actions.jpg", [row(["cut_cast", "cut_strike"], 960, 720), row(["cut_run", "cut_roll"], 960, 720)]); sheet(D + "sets.jpg", [row(["set_%d" % i for i in range(5)], 480, 600), row(["near_%d" % i for i in range(5)], 480, 600)])
    sheet(D + "lights.jpg", [row(["light_yard", "light_lamp", "light_shade"], 640, 800), row(["light_yardback", "light_lampback", "light_shadeback"], 640, 800)]); sheet(D + "faces.jpg", [row(["face_front", "face_left", "face_right"], 660, 660)]); sheet(D + "close.jpg", [row(["arm", "arm_cast", "glove"], 660, 660), row(["collar", "belt", "boots"], 660, 660)])
    for n in final.STILLS:
        if n.startswith("beauty") and os.path.exists(O + n + ".jpg"): I = Image.open(O + n + ".jpg").convert("RGB"); I.thumbnail((1600, 1750), 3); I.save(D + n + ".jpg", quality=92)
    T = [[Image.open(f).convert("RGB") for f in sorted(glob.glob(O + "turn_%s/*.jpg" % n))[:8]] for n in ("own", "gear")]
    if all(T): o = Image.new("RGB", (8 * 250 - 4, 2 * 312 - 4), (12, 12, 12)); [o.paste(i.resize((246, 308), 3), (k * 250, j * 312)) for j, r in enumerate(T) for k, i in enumerate(r)]; o.save(D + "turn.jpg", quality=92); print("turn", o.size)
    for n in ("play_run", "play_roll"):
        F = sorted(glob.glob(O + n + "/*.jpg")); F = F[int(len(F) * 1.25 / 3.4):]; pick = [F[int(i * (len(F) - 1) / 11)] for i in range(12)]; I = [Image.open(f).convert("RGB").resize((500, 375), 3) for f in pick]; o = Image.new("RGB", (4 * 506 - 6, 3 * 381 - 6), (12, 12, 12)); [o.paste(i, (k % 4 * 506, k // 4 * 381)) for k, i in enumerate(I)]; o.save(D + n + ".jpg", quality=90); print(n, o.size)
