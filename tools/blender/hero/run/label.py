"""label.py <sheet.png> <out.jpg>: writes the time into every panel of a sheet of pose_shot.py (it leaves a .json beside it) and saves it no wider than 2000 pixels"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1:3]; im = Image.open(src).convert("RGB"); j = src.replace(".png", ".json"); k = min(1, 2000 / im.width); im = im.resize((int(im.width * k), int(im.height * k)), 3)
if os.path.exists(j) and os.path.getmtime(j) >= os.path.getmtime(src) - 5:
    q = json.load(open(j)); n = len(q["names"]); rows = -(-n // q["cols"]); pad = 6; w = (im.width / k - pad) / q["cols"]; h = (im.height / k - pad) / rows; d = ImageDraw.Draw(im); font = ImageFont.truetype("arial.ttf", max(11, round(.062 * w * k)))
    for i, (clip, t) in enumerate(q["names"]):
        x, y = (pad + (i % q["cols"]) * w) * k + 5, (pad + (i // q["cols"]) * h) * k + 3
        try: s = "%s %.2f" % (clip.replace("idle_restless", "restless"), float(t))
        except ValueError: s = t
        d.text((x + 1, y + 1), s, (30, 30, 32), font); d.text((x, y), s, (235, 235, 228), font)
im.save(out, quality=90); print(os.path.basename(out), im.size)
