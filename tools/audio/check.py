#!/usr/bin/env python3
"""Measures every clip: silence, clipping, a click at the end or at the seam of a loop, length. Draws a sheet of spectrograms with --sheet.

    python tools/audio/check.py [--sheet out.png id id ...]
"""
import json, os, shutil, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FF = shutil.which("ffmpeg")


def read(path, stereo):
    raw = subprocess.run([FF, "-loglevel", "error", "-i", path, "-f", "f32le", "-ar", "48000", "-ac", "2" if stereo else "1", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<f4")
    return x.reshape(-1, 2).mean(1) if stereo else x


def main():
    events = json.load(open(os.path.join(ROOT, "Assets", "Data", "sounds.json"), encoding="utf-8"))["events"]
    clip = lambda e, v=1: os.path.join(ROOT, "Assets", "Audio", e["group"], "%s_%02d.ogg" % (e["id"], v))
    if "--sheet" in sys.argv:
        from scipy import signal
        from PIL import Image, ImageDraw
        i = sys.argv.index("--sheet")
        out, ids = sys.argv[i + 1], sys.argv[i + 2:]
        cells = []
        for e in [next(e for e in events if e["id"] == k) for k in ids]:
            x = read(clip(e), e["group"] in ("music", "ambience"))
            _, _, s = signal.spectrogram(x, 48000, nperseg=2048, noverlap=1536)
            rows = np.unique(np.geomspace(2, s.shape[0] - 1, 150).astype(int))
            p = 10 * np.log10(s[rows][::-1] + 1e-12)
            img = Image.fromarray((np.clip((p + 95) / 70, 0, 1) * 255).astype("uint8")).resize((300, 150))
            ImageDraw.Draw(img).text((4, 2), "%s %.1fs" % (e["id"][4:], len(x) / 48000), fill=255)
            cells.append(img)
        sheet = Image.new("L", (300 * 5, 154 * ((len(cells) + 4) // 5)))
        for k, c in enumerate(cells):
            sheet.paste(c, (300 * (k % 5), 154 * (k // 5)))
        sheet.save(out)
        return
    bad = 0
    for e in events:
        for v in range(1, e["variants"] + 1):
            x = read(clip(e, v), e["group"] in ("music", "ambience"))
            peak, rms = np.abs(x).max(), np.sqrt((x ** 2).mean())
            notes = []
            if peak < 0.05 or not np.isfinite(peak): notes.append("silent")
            if abs(x.mean()) > 0.02: notes.append("offset %.3f" % x.mean())
            if e.get("loop"):
                seam, usual = abs(x[0] - x[-1]), np.abs(np.diff(x)).max()
                if seam > usual * 1.5 + 0.01: notes.append("seam %.3f, usual %.3f" % (seam, usual))
            else:
                if np.abs(x[-64:]).max() > 0.08: notes.append("cut off at %.2f" % np.abs(x[-64:]).max())
                first = np.argmax(np.abs(x) > 0.1 * peak) / 48000
                if first > 0.25 and e["group"] in ("skills", "impacts", "ui"): notes.append("starts late %.2f s" % first)
            if notes:
                bad += 1
                print("%-44s %d  %.2fs peak %.2f rms %.3f  %s" % (e["id"], v, len(x) / 48000, peak, rms, ", ".join(notes)))
    print("%d clips with a note" % bad)


main()
