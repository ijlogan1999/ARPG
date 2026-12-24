"""The last pictures and films for /renders, from the Unity scene.

python final.py write   -> hero/work/stage/shots/final.json, the order for HeroCapture (see stage/README.md)
python final.py collect -> renders/*.jpg and renders/*.mp4 (needs ffmpeg)
"""
import json, os, sys, glob, subprocess
from PIL import Image
R = "C:/Users/ijlog/Documents/ARPG/"; O = R + "hero/work/stage/final/"; D = R + "renders/"
TWEED = "base_tweed_jacket,base_worn_oxfords,base_satchel_strap"; MIX = "base_tweed_jacket,bound_glove,bound_boots,bound_belt,chained_folio"
LAMP, SHADE, YARD = dict(x=-1.2, z=2.0, heroYaw=150), dict(x=.5, z=-3.0, heroYaw=60), dict(x=1.5, z=1.2, heroYaw=215)
QUAY, BRICK, BACK = dict(x=-2.6, z=2.2, heroYaw=90), dict(x=.6, z=2.4, heroYaw=270), dict(x=-1.2, z=2.0, heroYaw=140)  # the lamp on her and the cold houses behind; the lamp on her and the brick behind; seen from behind with nothing in the way
full, wide, near = dict(distance=4.6, fov=28, target="0.98", width=1800, height=2250), dict(distance=4.4, fov=30, target="1.05", width=2250, height=1800), dict(clip="idle", time=.5, width=2000, height=2000)
STILLS = {
    "beauty_1_lamp": dict(clip="idle", time=.5, yaw=20, pitch=3, **full, **QUAY),
    "beauty_2_wall": dict(clip="idle", time=2.4, yaw=-22, pitch=3, **full, **BRICK),
    "beauty_3_back": dict(clip="idle", time=.5, yaw=200, pitch=6, **full, **BACK),
    "beauty_4_cast": dict(clip="cast", time=.95, yaw=25, pitch=3, **wide, **QUAY),
    "beauty_5_strike": dict(clip="strike", time=.51, yaw=-66, pitch=3, side=.2, **wide, **BRICK),
    "beauty_6_bust": dict(clip="idle", time=.5, yaw=20, pitch=2, distance=1.9, fov=28, target="1.52", width=1800, height=2250, look=.6, lids=0, **QUAY),
    "beauty_7_arch": dict(clip="idle", time=2.4, yaw=-30, pitch=3, **full, **BACK),
    "close_1_face": dict(yaw=14, pitch=1, distance=.95, fov=28, target="Head", up=.03, look=1, lids=0, **near, **QUAY),
    "close_2_arm": dict(clip="cast", time=.95, yaw=-40, pitch=12, distance=1.0, fov=30, target="RightLowerArm", width=2000, height=2000, **BRICK),
    "close_3_collar": dict(yaw=195, pitch=12, distance=1.6, fov=30, target="1.5", **near, **BACK),
    "close_4_folio": dict(yaw=48, pitch=6, distance=1.5, fov=30, target="0.98", **near, **QUAY),
    "close_5_boots": dict(yaw=-20, pitch=14, distance=1.4, fov=30, target="0.22", **near, **BRICK),
    "set_starting_gear": dict(gear=TWEED, clip="idle", time=.5, yaw=20, pitch=3, **full, **BRICK),
    "set_nothing_equipped": dict(gear="none", clip="idle", time=.5, yaw=20, pitch=3, **full, **BRICK),
    "set_mixed": dict(gear=MIX, clip="idle", time=.5, yaw=20, pitch=3, **full, **QUAY)}
GAME = {"game_1_idle": ("idle", .5, YARD), "game_2_cast": ("cast", .95, YARD), "game_3_strike": ("strike", .55, YARD), "game_4_run": ("run", .2, LAMP), "game_5_shade": ("idle", 2.4, SHADE)}


def shots():
    L = [dict(dict(name=n, kind="still", camera="orbit", settle=40), **k) for n, k in STILLS.items()] + [dict(name=n, kind="still", camera="game", clip=c, time=t, settle=40, width=1920, height=1080, **w) for n, (c, t, w) in GAME.items()]
    L += [dict(name="turn_" + n, kind="turn", frames=192, gear=g, clip="idle", time=1, settle=40, spin=True, yaw=20, pitch=5, distance=4.6, fov=28, target="0.95", width=1080, height=1350, **QUAY) for n, g in (("bound", "full"), ("starting_gear", TWEED))]
    k = lambda key, at, until, **q: dict(dict(key=key, at=at, until=until), **q)
    L.append(dict(name="play", kind="play", every=2, camera="game", width=1920, height=1080, x=3.0, z=1.0, heroYaw=215, seconds=24, keys=[k("c", .02, .08), k("a", 2.0, 4.0), k("a", 4.6, 6.4), k("leftShift", 4.6, 6.4), k("d", 7.4, 9.4), k("space", 8.4, 8.46), k("mouse", 10.4, 10.46), k("right", 12.6, 12.66), k("s", 14.4, 16.0), k("0", 17.0, 17.06), k("9", 18.6, 18.66), k("1", 20.2, 20.26), k("3", 21.4, 21.46)]))
    return L


if __name__ != "__main__": pass
elif sys.argv[1] == "write":
    p = R + "hero/work/stage/shots/final.json"; json.dump(dict(output=O, width=1600, height=900, format="jpg", shots=shots()), open(p, "w"), indent=1); print(p, len(shots()), "shots")
else:
    os.makedirs(D, exist_ok=True)
    for n in list(STILLS) + list(GAME):
        if os.path.exists(O + n + ".jpg"): Image.open(O + n + ".jpg").convert("RGB").save(D + n + ".jpg", quality=94)
        else: print("missing", n)
    for n, rate, out in (("turn_bound", 24, "turntable_her_own_set"), ("turn_starting_gear", 24, "turntable_starting_gear"), ("play", 30, "gameplay")):
        F = sorted(glob.glob(O + n + "/*.jpg"))
        if not F: print("missing", n); continue
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(rate), "-i", O + n + "/%04d.jpg", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-crf", "18", D + out + ".mp4"]); print(out, len(F), "pictures", "%.1f MB" % (os.path.getsize(D + out + ".mp4") / 1e6) if r.returncode == 0 else "failed")
