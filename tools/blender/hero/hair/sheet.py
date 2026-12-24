"""python sheet.py TAG [cols] [size] [view,view,...]   puts the pictures of one look on a sheet: hero/work/hair/look/<TAG>.jpg"""
import glob, os, sys
from PIL import Image
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "hero", "work", "hair", "look")
if __name__ == "__main__":
    tag = sys.argv[1]; cols = int(sys.argv[2]) if len(sys.argv) > 2 else 4; n = int(sys.argv[3]) if len(sys.argv) > 3 else 700
    f = [os.path.join(L, "%s_%s.png" % (tag, v)) for v in sys.argv[4].split(",")] if len(sys.argv) > 4 else sorted(glob.glob(os.path.join(L, tag + "_*.png")), key=os.path.getmtime)
    S = Image.new("RGB", (cols * n + (cols + 1) * 6, (len(f) + cols - 1) // cols * (n + 6) + 6), (18, 18, 20))
    for i, p in enumerate(f): S.paste(Image.open(p).convert("RGB").resize((n, n), Image.LANCZOS), (6 + i % cols * (n + 6), 6 + i // cols * (n + 6)))
    S.save(os.path.join(L, tag + ".jpg"), quality=92); print(os.path.abspath(os.path.join(L, tag + ".jpg")), S.size)
