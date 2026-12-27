#!/usr/bin/env python3
"""Burn word-synced captions into a video."""
import argparse
import os
import tempfile

from common import ENCODE, info, load_words, output_path, run


def group(words, max_words, max_chars):
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["start"] - cur[-1]["end"] > 0.6
                    or len(" ".join(x["text"] for x in cur + [w])) > max_chars
                    or cur[-1]["text"].endswith((".", "?", "!"))):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def stamp(t):
    cs = int(round(max(0, t) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def clean(text):
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")


def build_ass(words, meta, max_words, highlight, position):
    w, h = meta["w"], meta["h"]
    size = int(min(w, h) * 0.065)
    margin = int(h * {"bottom": 0.09, "lower": 0.22}[position])
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,DejaVu Sans,{size},&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,1,0,0,0,100,100,0,0,1,{max(2, size // 12)},1,2,{w // 12},{w // 12},{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    lines = group(words, max_words, max_chars=int(w * 0.83 / (size * 0.65)) * 2)
    for n, line in enumerate(lines):
        stop = line[-1]["end"] + 0.25
        if n + 1 < len(lines):
            stop = min(stop, lines[n + 1][0]["start"])
        if not highlight:
            text = " ".join(clean(x["text"]) for x in line)
            events.append((line[0]["start"], stop, text))
            continue
        for i, word in enumerate(line):
            end = line[i + 1]["start"] if i + 1 < len(line) else stop
            text = " ".join(f"{{\\c&H00E5FF&}}{clean(x['text'])}{{\\c&HFFFFFF&}}" if j == i
                            else clean(x["text"]) for j, x in enumerate(line))
            events.append((word["start"], end, text))
    return head + "".join(f"Dialogue: 0,{stamp(a)},{stamp(b)},C,,0,0,0,,{t}\n" for a, b, t in events)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("--words", help="transcript file (default: NAME.words.json)")
    ap.add_argument("--transcribe-only", action="store_true")
    ap.add_argument("--engine", choices=["auto", "whisper", "parakeet"], default="auto")
    ap.add_argument("--max-words", type=int, default=5)
    ap.add_argument("--no-highlight", action="store_true")
    ap.add_argument("--position", choices=["bottom", "lower"], default="lower")
    ap.add_argument("--out")
    a = ap.parse_args()
    meta = info(a.video)
    words = load_words(a.video, a.words, a.engine)
    if a.transcribe_only:
        return
    out = output_path(a.video, "captions", a.out)
    with tempfile.TemporaryDirectory() as tmp:
        ass = os.path.join(tmp, "c.ass")
        with open(ass, "w", encoding="utf-8") as f:
            f.write(build_ass(words, meta, a.max_words, not a.no_highlight, a.position))
        escaped = ass.replace("\\", "/").replace(":", "\\:")
        run(["ffmpeg", "-v", "error", "-n", "-i", a.video, "-vf", f"ass='{escaped}'",
             "-map", "0:v:0", "-map", "0:a:0?", *ENCODE, out])
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
