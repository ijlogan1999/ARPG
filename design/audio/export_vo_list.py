#!/usr/bin/env python3
"""
export_vo_list.py — Project Drowned Star
Builds the voice-over recording list (CSV) from the dialogue script files.

Input:  Assets/Data/dialogue/*.json (recursive). Each file may be
          - one scene:          {"scene_id": "...", "lines": [ {...}, ... ]}
          - a list of scenes:   [ {"scene_id": ..., "lines": [...]}, ... ]
          - a wrapper:          {"scenes": [ ...scenes... ]}
        Each line: {"id": "line_...", "speaker": "...", "text": "...",
                    "emotion": "...", "direction": "...", ...extra fields}
        Lines may carry "choices": [ {"id": "line_...", "text": "...", ...} ];
        choices with an id are exported as player lines (notes=player_choice).

Output: CSV sorted by speaker, scene, order with columns
          line_id, scene_id, order, speaker, vo_path, text, emotion, direction,
          word_count, est_seconds, recorded, notes, source_file, <extra fields...>
        plus a per-speaker summary on stderr.

VO file convention (design/audio/AUDIO.md §8): VO/<speaker>/<line_id>.ogg

Usage:
  python3 design/audio/export_vo_list.py
  python3 design/audio/export_vo_list.py -i Assets/Data/dialogue -o design/audio/vo_recording_list.csv
  python3 design/audio/export_vo_list.py --vo-root Assets/Audio/VO   # fill 'recorded'
  python3 design/audio/export_vo_list.py --by-speaker out_dir/       # one CSV per speaker too
  python3 design/audio/export_vo_list.py --strict                    # exit 1 on problems

Standard library only.
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DESIGN = os.path.dirname(HERE)                    # design/
DEFAULT_IN = os.path.join(os.path.dirname(REPO_DESIGN), "Assets", "Data", "dialogue")
DEFAULT_OUT = os.path.join(HERE, "vo_recording_list.csv")

BASE_COLS = ["line_id", "scene_id", "order", "speaker", "vo_path", "text", "emotion",
             "direction", "word_count", "est_seconds", "recorded", "notes", "source_file"]
KNOWN_LINE_KEYS = {"id", "speaker", "text", "emotion", "direction", "choices"}
WPM = 150.0             # delivery speed used for estimates
PER_LINE_PAD = 0.6      # seconds of breath/handling per line
SPEAKER_RE = re.compile(r"[^a-z0-9_]+")
TAG_RE = re.compile(r"<[^>]+>")                        # rich-text tags: removed
PLACEHOLDER_RE = re.compile(r"\{([^}]+)\}")             # {player_name} -> [player_name] for actors


def speaker_folder(speaker):
    s = SPEAKER_RE.sub("_", str(speaker or "unknown").strip().lower()).strip("_")
    return s or "unknown"


def spoken_text(text):
    t = TAG_RE.sub("", str(text or ""))
    t = PLACEHOLDER_RE.sub(r"[\1]", t)
    return re.sub(r"\s+", " ", t).strip()


def estimate(text):
    words = len(re.findall(r"[A-Za-z0-9'’-]+", spoken_text(text)))
    return words, round(words / WPM * 60.0 + PER_LINE_PAD, 1)


def iter_scenes(doc):
    """Yield scene dicts from any of the accepted top-level shapes."""
    if isinstance(doc, list):
        for item in doc:
            yield from iter_scenes(item)
    elif isinstance(doc, dict):
        if "lines" in doc:
            yield doc
        elif isinstance(doc.get("scenes"), list):
            for sc in doc["scenes"]:
                yield from iter_scenes(sc)


def scalar(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return "" if v is None else str(v)


def collect(input_dir, problems):
    rows = []
    files = []
    for root, _, names in os.walk(input_dir):
        for n in names:
            if n.lower().endswith(".json"):
                files.append(os.path.join(root, n))
    files.sort()
    for path in files:
        rel = os.path.relpath(path, os.path.dirname(input_dir.rstrip(os.sep)) or ".")
        try:
            with open(path, encoding="utf-8-sig") as f:
                doc = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            problems.append(f"{rel}: cannot parse JSON ({e})")
            continue
        scenes = list(iter_scenes(doc))
        if not scenes:
            problems.append(f"{rel}: no scenes with a 'lines' array found")
        for scene in scenes:
            scene_id = scene.get("scene_id") or scene.get("id") or os.path.splitext(os.path.basename(path))[0]
            if not (scene.get("scene_id") or scene.get("id")):
                problems.append(f"{rel}: scene without scene_id (using '{scene_id}')")
            order = 0
            for line in scene.get("lines") or []:
                if not isinstance(line, dict):
                    problems.append(f"{rel}:{scene_id}: non-object line skipped")
                    continue
                order += 1
                rows.append(make_row(line, scene_id, order, rel, "", problems))
                for ch in line.get("choices") or []:
                    if isinstance(ch, dict) and ch.get("id"):
                        order += 1
                        ch = dict(ch)
                        ch.setdefault("speaker", "player")
                        rows.append(make_row(ch, scene_id, order, rel, "player_choice", problems))
    return rows, len(files)


def make_row(line, scene_id, order, rel, note, problems):
    lid = str(line.get("id") or "").strip()
    where = f"{rel}:{scene_id}#{order}"
    notes = [note] if note else []
    if not lid:
        problems.append(f"{where}: line without id")
        lid = f"MISSING_ID_{scene_id}_{order}"
        notes.append("missing_id")
    elif not lid.startswith("line_"):
        problems.append(f"{where}: id '{lid}' does not start with 'line_'")
    speaker = line.get("speaker")
    if not speaker:
        problems.append(f"{where}: {lid} has no speaker")
        notes.append("missing_speaker")
    text = line.get("text")
    if not text:
        problems.append(f"{where}: {lid} has no text")
        notes.append("missing_text")
    folder = speaker_folder(speaker)
    words, secs = estimate(text)
    row = OrderedDict(
        line_id=lid, scene_id=scene_id, order=order, speaker=folder,
        vo_path=f"VO/{folder}/{lid}.ogg", text=spoken_text(text) if text else "",
        emotion=scalar(line.get("emotion")), direction=scalar(line.get("direction")),
        word_count=words, est_seconds=secs, recorded="", notes=";".join(notes),
        source_file=rel,
    )
    extras = OrderedDict((k, scalar(v)) for k, v in line.items() if k not in KNOWN_LINE_KEYS)
    row["_extras"] = extras
    return row


def mark_recorded(rows, vo_root):
    for r in rows:
        base = os.path.join(vo_root, r["speaker"], r["line_id"])
        r["recorded"] = "yes" if any(os.path.isfile(base + ext) for ext in (".ogg", ".wav")) else "no"


def write_csv(path, rows, extra_cols):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(BASE_COLS + extra_cols)
        for r in rows:
            w.writerow([r[c] for c in BASE_COLS] + [r["_extras"].get(c, "") for c in extra_cols])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export the VO recording list from dialogue JSON.")
    ap.add_argument("-i", "--input", default=DEFAULT_IN, help="dialogue folder (default Assets/Data/dialogue)")
    ap.add_argument("-o", "--output", default=DEFAULT_OUT, help="CSV path (default design/audio/vo_recording_list.csv)")
    ap.add_argument("--vo-root", help="folder holding recorded VO/<speaker>/<line_id>.ogg; fills 'recorded'")
    ap.add_argument("--by-speaker", metavar="DIR", help="also write one CSV per speaker into DIR")
    ap.add_argument("--speaker", action="append", help="only export these speaker ids (repeatable)")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any problem is found")
    a = ap.parse_args(argv)

    if not os.path.isdir(a.input):
        print(f"[export_vo_list] input folder not found: {a.input}", file=sys.stderr)
        return 2

    problems = []
    rows, nfiles = collect(a.input, problems)

    seen = {}
    for r in rows:
        if r["line_id"] in seen:
            problems.append(f"duplicate line id {r['line_id']} in {r['source_file']} (first in {seen[r['line_id']]})")
            r["notes"] = ";".join(filter(None, [r["notes"], "duplicate_id"]))
        else:
            seen[r["line_id"]] = r["source_file"]

    if a.speaker:
        wanted = {speaker_folder(s) for s in a.speaker}
        rows = [r for r in rows if r["speaker"] in wanted]
    if a.vo_root:
        mark_recorded(rows, a.vo_root)

    rows.sort(key=lambda r: (r["speaker"], r["scene_id"], r["order"]))
    extra_cols = []
    for r in rows:
        for k in r["_extras"]:
            if k not in extra_cols and k not in BASE_COLS:
                extra_cols.append(k)

    write_csv(a.output, rows, extra_cols)
    if a.by_speaker:
        groups = defaultdict(list)
        for r in rows:
            groups[r["speaker"]].append(r)
        for spk, rs in groups.items():
            write_csv(os.path.join(a.by_speaker, f"vo_{spk}.csv"), rs, extra_cols)

    # summary
    stats = defaultdict(lambda: [0, 0, 0.0, 0])
    for r in rows:
        s = stats[r["speaker"]]
        s[0] += 1
        s[1] += r["word_count"]
        s[2] += r["est_seconds"]
        s[3] += 1 if r["recorded"] == "yes" else 0
    err = sys.stderr
    print(f"[export_vo_list] {nfiles} file(s), {len(rows)} line(s) -> {a.output}", file=err)
    if rows:
        print(f"  {'speaker':<28}{'lines':>7}{'words':>8}{'minutes':>9}" + (f"{'recorded':>10}" if a.vo_root else ""), file=err)
        for spk in sorted(stats):
            n, wds, secs, rec = stats[spk]
            print(f"  {spk:<28}{n:>7}{wds:>8}{secs / 60:>9.1f}" + (f"{rec:>10}" if a.vo_root else ""), file=err)
        tot = sum(v[2] for v in stats.values())
        print(f"  {'TOTAL':<28}{len(rows):>7}{sum(v[1] for v in stats.values()):>8}{tot / 60:>9.1f}", file=err)
    if problems:
        print(f"[export_vo_list] {len(problems)} problem(s):", file=err)
        for p in problems:
            print("  - " + p, file=err)
    return 1 if (a.strict and problems) else 0


if __name__ == "__main__":
    sys.exit(main())
