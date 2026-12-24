"""python -I look.py <clip> [job ...]   renders jobs of view.py and joins them to sheets and mp4 in hero/work/anim/look/. Without jobs: the three standard sheets."""
import sys, os, json, glob, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # so that python -I finds the files next to it
from PIL import Image, ImageDraw
import core as c
BL = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = c.ANIM + "/look"
STD = ["sheet:front:12:6:420:.72", "sheet:side:12:6:420:.8", "sheet:game:12:6:420:.8"]
FILM = ["film:front:640:.8", "film:side:640:.9", "film:game:640:1.0"]
WIDE = {"strike": 1.1, "roll": 1.0}  # these need room at the sides: the book on its chain, the coat on the ground


def join(pre):
    tmp = pre + "_tmp"
    for f in sorted(glob.glob(tmp + "/sheet_*.json")):
        q = json.load(open(f)); ims = [(Image.open(p).convert("RGB"), k) for p, k in q["files"]]; w, h = ims[0][0].size; n = q["cols"]; S = Image.new("RGB", (n * w, (len(ims) + n - 1) // n * h))
        for i, (im, k) in enumerate(ims): ImageDraw.Draw(im).text((5, 4), "%d  %.2f s" % (k, k / q["fps"]), fill=(255, 235, 140)); S.paste(im, (i % n * w, i // n * h))
        S.save(q["out"]); print(q["out"], S.size)
    for f in sorted(glob.glob(tmp + "/film_*.json")):
        q = json.load(open(f)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(q["fps"]), "-i", q["dir"] + "/%04d.png", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", q["out"]], check=True); print(q["out"])
    shutil.rmtree(tmp)


def look(clip, jobs, tag="", path=None):
    os.makedirs(OUT, exist_ok=True); pre = "%s/%s%s" % (OUT, clip, tag); shutil.rmtree(pre + "_tmp", ignore_errors=True)
    r = subprocess.run([BL, "-b", "--factory-startup", "-noaudio", "-P", HERE + "/view.py", "--", path or "%s/%s.npz" % (c.ANIM, clip), pre] + jobs, capture_output=True, text=True)
    bad = [l for l in (r.stdout + r.stderr).splitlines() if any(k in l for k in ("Error", "Traceback", "line "))]
    if bad: print("\n".join(bad[-12:]))
    join(pre)


if __name__ == "__main__":
    a = sys.argv[1:]; jobs = a[1:] or STD
    if jobs == ["film"]: jobs = FILM
    if jobs in (STD, FILM) and a[0] in WIDE: jobs = [j[:j.rindex(":") + 1] + str(WIDE[a[0]]) for j in jobs]
    look(a[0], jobs)
