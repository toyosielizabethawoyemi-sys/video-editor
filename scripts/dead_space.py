#!/usr/bin/env python3
"""Remove silent gaps and repeated takes from a video."""
import argparse, difflib, json, os, re, subprocess, sys, tempfile

from common import load_words, output_path


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stderr[-2000:])
    return p


def duration(video):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", video]).stdout)


def silences(video, noise, min_len, total):
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vn", "-af",
               f"silencedetect=noise={noise}dB:d={min_len}", "-f", "null", "-"]).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", log)]
    ends += [total] * (len(starts) - len(ends))
    return [(max(0, s), min(total, e)) for s, e in zip(starts, ends)]


def read_srt(path):
    def secs(t):
        h, m, s = t.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for block in re.split(r"\n\s*\n", f.read().strip()):
            lines = block.splitlines()
            for i, line in enumerate(lines):
                if "-->" in line:
                    a, b = line.split("-->")
                    out.append({"start": secs(a.strip()), "end": secs(b.split()[0]),
                                "text": " ".join(lines[i + 1:]).strip()})
                    break
    return out


def to_phrases(words):
    phrases, cur = [], []
    for w in words:
        if cur and w["start"] - cur[-1]["end"] > 0.5:
            phrases.append(cur)
            cur = []
        cur.append(w)
        if w["text"].endswith((".", "?", "!")):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    return [{"start": c[0]["start"], "end": c[-1]["end"],
             "text": " ".join(w["text"] for w in c)} for c in phrases]


def mark_retakes(phrases, similarity, lookahead=3):
    def words(t):
        return re.findall(r"[\w']+", t.lower())
    for i, p in enumerate(phrases):
        p["drop"] = False
        a = words(p["text"])
        if len(a) < 3:
            continue
        for q in phrases[i + 1:i + 1 + lookahead]:
            b = words(q["text"])
            ratio = difflib.SequenceMatcher(None, a, b).ratio()
            restart = len(b) > len(a) and b[:len(a)] == a
            if ratio >= similarity or restart:
                p["drop"] = True
                p["replaced_by"] = q["start"]
                break


def subtract(spans, cuts):
    for c0, c1 in cuts:
        nxt = []
        for s, e in spans:
            if c1 <= s or c0 >= e:
                nxt.append((s, e))
                continue
            if c0 > s:
                nxt.append((s, c0))
            if c1 < e:
                nxt.append((c1, e))
        spans = nxt
    return spans


def keep_spans(plan):
    pad, total = plan["pad"], plan["duration"]
    gaps = []
    for s, e in plan["silences"]:
        s2 = s + pad if s > 0 else 0
        e2 = e - pad if e < total else total
        if e2 > s2:
            gaps.append((s2, e2))
    spans = subtract([(0, total)], gaps)
    spans = subtract(spans, [(p["start"], p["end"]) for p in plan["phrases"] if p["drop"]])
    return [(s, e) for s, e in spans if e - s > 2 * pad]


def analyze(a):
    total = duration(a.video)
    if a.no_transcript:
        phrases = []
    elif a.srt:
        phrases = read_srt(a.srt)
    else:
        phrases = to_phrases(load_words(a.video, engine=a.engine))
    mark_retakes(phrases, a.similarity)
    plan = {"duration": total, "pad": a.pad,
            "silences": silences(a.video, a.noise, a.min_silence, total), "phrases": phrases}
    with open(a.plan, "w") as f:
        json.dump(plan, f, indent=2)
    print(f"{len(plan['silences'])} silent gaps, {sum(p['drop'] for p in phrases)} likely retakes -> {a.plan}")


def render(a):
    a.out = output_path(a.video, "tight", a.out)
    with open(a.plan) as f:
        spans = keep_spans(json.load(f))
    if not spans:
        sys.exit("Nothing left to keep; check --noise.")
    parts = []
    for i, (s, e) in enumerate(spans):
        parts.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.02,afade=t=out:st={max(0, e-s-0.02):.3f}:d=0.02[a{i}];")
    graph = "".join(parts) + "".join(f"[v{i}][a{i}]" for i in range(len(spans))) + \
        f"concat=n={len(spans)}:v=1:a=1[v][a]"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as g:
        g.write(graph)
    run(["ffmpeg", "-n", "-v", "error", "-i", a.video, "-filter_complex_script", g.name,
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-c:a", "aac", "-b:a", "192k", a.out])
    os.unlink(g.name)
    print(f"{duration(a.video):.1f}s -> {duration(a.out):.1f}s: {a.out}")


ap = argparse.ArgumentParser(description=__doc__)
sub = ap.add_subparsers(required=True)
p = sub.add_parser("analyze")
p.set_defaults(fn=analyze)
p.add_argument("video")
p.add_argument("--plan", default="plan.json")
p.add_argument("--srt")
p.add_argument("--no-transcript", action="store_true")
p.add_argument("--engine", choices=["auto", "whisper", "parakeet"], default="auto")
p.add_argument("--noise", type=float, default=-35)
p.add_argument("--min-silence", type=float, default=0.6)
p.add_argument("--pad", type=float, default=0.15)
p.add_argument("--similarity", type=float, default=0.75)
p = sub.add_parser("render")
p.set_defaults(fn=render)
p.add_argument("video")
p.add_argument("--plan", default="plan.json")
p.add_argument("--out")
args = ap.parse_args()
args.fn(args)
