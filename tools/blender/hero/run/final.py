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
def at(x, z, az, yaw, **k):
    """She stands at x, z, the camera in the direction az from her (degrees on the map, 0 = towards the cannery, 180 = on the side of the quay) and sees her from yaw. A picture is made for the light: the lamp stands before her or beside her, so that face and arm are the lightest things in it and one could tell where it hangs with the wall covered up; never behind the camera, and the only other light is the sky."""
    return dict(x=x, z=z, heroYaw=(az + yaw) % 360, yaw=yaw, **k)


TURN = at(-.6, 1.9, 68, 20)  # the lamp from the side, sheds and sky behind: the one place where the black coat keeps its outline all the way round


wide, tall, near = dict(width=2400, height=1520), dict(width=1800, height=2250), dict(clip="idle", time=.5, width=2000, height=2000); lit = at(-2.2, 1.6, 75, -30)  # the lamp on her, the cold yard behind
STILLS = {
    "beauty_1_lamp": dict(clip="idle", time=2.4, distance=3.7, fov=34, target="1.00", pitch=-2, side=.35, **at(-2.2, 1.4, 106, -20), **wide),
    "beauty_2_corner": dict(clip="idle_restless", time=2.4, distance=3.5, fov=38, target="1.04", pitch=-3, side=.3, **at(-2.2, 1.8, 120, 30), **wide),
    "beauty_3_back": dict(clip="idle", time=.5, yaw=200, pitch=6, distance=4.6, fov=28, target="0.98", **BACK, **tall),
    "beauty_4_cast": dict(clip="cast", time=.95, distance=2.5, fov=36, target="1.38", pitch=-4, side=-.12, **at(-2.2, 2.2, 125, 40), **wide),
    "beauty_5_strike": dict(clip="strike", time=.46, distance=2.2, fov=52, target="1.05", pitch=-13, side=.12, lids=.45, **at(-2.0, 2.0, 120, -25), **wide),
    "beauty_6_bust": dict(clip="idle", time=.5, distance=1.32, fov=30, target="1.64", pitch=-2, side=-.05, look=.7, lids=0, **at(-.8, 1.2, 150, 25), **tall),
    "beauty_7_hold": dict(clip="idle_restless", time=4.1, distance=2.15, fov=34, target="1.36", pitch=9, side=0, **at(-1.6, 1.4, 125, -15), **wide),
    "beauty_8_masts": dict(clip="idle", time=.5, distance=4.9, fov=34, target="1.18", pitch=-9, side=.6, **at(-5, -4, 354, 25), **wide),
    "close_1_face": dict(yaw=14, pitch=1, distance=.95, fov=28, target="Head", up=.03, look=1, lids=0, **near, x=.2, z=1.6, heroYaw=74),
    "close_2_arm": dict(clip="cast", time=.95, pitch=10, distance=.92, fov=30, side=-.17, target="RightLowerArm", width=2000, height=2000, **at(.2, 1.6, 190, 50)),
    "close_3_collar": dict(yaw=195, pitch=12, distance=1.6, fov=30, target="1.5", **near, **BACK),
    "close_4_folio": dict(yaw=48, pitch=6, distance=1.5, fov=30, target="0.98", **near, **QUAY),
    "close_5_boots": dict(yaw=-20, pitch=14, distance=1.4, fov=30, target="0.22", **near, **BRICK),
    **{n: dict(gear=g, clip="idle", time=.5, distance=4.6, fov=31, target="1.02", pitch=0, side=0, **lit, **tall) for n, g in (("set_starting_gear", TWEED), ("set_nothing_equipped", "none"), ("set_mixed", MIX))}}
GAME = {"game_1_idle": ("idle", .5, YARD), "game_2_cast": ("cast", .95, YARD), "game_3_strike": ("strike", .48, YARD), "game_4_run": ("run", .2, LAMP), "game_5_shade": ("idle", 2.4, SHADE)}


def shots():
    L = [dict(dict(name=n, kind="still", camera="orbit", settle=40, lids=0), **k) for n, k in STILLS.items()] + [dict(name=n, kind="still", camera="game", clip=c, time=t, settle=40, lids=0, width=1920, height=1080, **w) for n, (c, t, w) in GAME.items()]
    L += [dict(name="turn_" + n, kind="turn", frames=192, gear=g, clip="idle", time=1, settle=40, spin=True, pitch=3, distance=5.1, fov=28, target="0.95", width=1080, height=1350, **TURN) for n, g in (("bound", "full"), ("starting_gear", TWEED))]
    k = lambda key, at, until, **q: dict(dict(key=key, at=at, until=until), **q)
    # The film: first as the player sees her (walk, run, turn, roll, blow, spell), then close by: the arm that moves by itself, her things one by one, once round her, her face.
    wheel = lambda at, n, y: [k("wheel", at + .12 * i, at + .12 * i, y=y) for i in range(n)]
    L.append(dict(name="play", kind="play", every=2, camera="game", width=1920, height=1080, x=3.0, z=-.5, heroYaw=225, seconds=45, keys=
        wheel(.5, 3, 1) + [k("a", 1.6, 3.8), k("s", 4.4, 6.0), k("leftShift", 4.4, 8.7), k("w", 6.0, 8.7), k("space", 7.1, 7.16), k("aim", 9.3, 9.4, x=.30, y=.30), k("right", 10.0, 10.06), k("aim", 11.9, 12.0, x=.22, y=.62), k("mouse", 12.3, 12.36), k("s", 14.4, 17.3),
        k("c", 17.9, 17.96)] + wheel(18.2, 2, -1) + [k("mouse", 18.8, 18.86), k("0", 20.0, 20.06), k("9", 21.8, 21.86), k("drag", 31.4, 41.4, x=3.75), k("1", 32.4, 32.46), k("4", 33.6, 33.66), k("5", 34.8, 34.86), k("2", 36.0, 36.06), k("3", 37.2, 37.26), k("9", 40.0, 40.06)] + wheel(41.6, 8, 1)))
    return L


if __name__ != "__main__": pass
elif sys.argv[1] == "write":
    p = R + "hero/work/stage/shots/final.json"; json.dump(dict(output=O, width=1600, height=900, format="jpg", shots=shots()), open(p, "w"), indent=1); print(p, len(shots()), "shots")
else:
    os.makedirs(D, exist_ok=True); [os.remove(f) for q in ("beauty_", "close_", "set_", "game_") for f in glob.glob(D + q + "*.jpg") if os.path.basename(f)[:-4] not in {**STILLS, **GAME}]  # pictures of an earlier run that have another name now
    for n in list(STILLS) + list(GAME):
        if os.path.exists(O + n + ".jpg"): Image.open(O + n + ".jpg").convert("RGB").save(D + n + ".jpg", quality=94)
        else: print("missing", n)
    for n, rate, out in (("turn_bound", 24, "turntable_her_own_set"), ("turn_starting_gear", 24, "turntable_starting_gear"), ("play", 30, "gameplay")):
        F = sorted(glob.glob(O + n + "/*.jpg"))
        if not F: print("missing", n); continue
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(rate), "-i", O + n + "/%04d.jpg", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-crf", "18" if n != "play" else "22", D + out + ".mp4"]); print(out, len(F), "pictures", "%.1f MB" % (os.path.getsize(D + out + ".mp4") / 1e6) if r.returncode == 0 else "failed")
