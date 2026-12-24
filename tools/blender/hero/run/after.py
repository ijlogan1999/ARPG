"""after.py <folder>: what comes when the player walks on after a move, from the game: hero/work/stage/after/ (list shots/after.json) -> reviews/<folder>/game_after.jpg, brightened, for only the movement counts"""
import os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
R = "C:/Users/ijlog/Documents/ARPG/"; O = R + "hero/work/stage/after/"; F = ImageFont.truetype("arial.ttf", 17); n = 9; w = 220; S = Image.new("RGB", (n * w, 3 * w), (12, 12, 12)); d = ImageDraw.Draw(S)
for r, (name, first) in enumerate((("strike", 18), ("roll", 17), ("cast", 21))):
    for i in range(n):
        p = O + "after_%s/%04d.jpg" % (name, first + i)
        if os.path.exists(p): S.paste(ImageEnhance.Brightness(Image.open(p).convert("RGB").resize((w - 4, w - 4), 3)).enhance(1.7), (i * w, r * w)); d.text((i * w + 6, r * w + 4), "%s %.1f" % (name, (first + i) / 10 - 1.0), (235, 235, 228), F)
S.save(R + "reviews/%s/game_after.jpg" % sys.argv[1], quality=90); print(S.size)
