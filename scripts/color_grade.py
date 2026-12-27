#!/usr/bin/env python3
"""Gentle brightness and colour balance that protects skin tones."""
import argparse
import math

import numpy as np

from common import ENCODE, frames, info, output_path, run


def measure(video, meta):
    samples = []
    for i in range(12):
        f = next(frames(video, meta, start=meta["duration"] * (i + 0.5) / 12, limit=1), None)
        if f is not None:
            samples.append(f[::4, ::4].reshape(-1, 3))
    px = np.concatenate(samples).astype(np.float32) / 255
    luma = px @ np.array([0.114, 0.587, 0.299], np.float32)
    chroma = px.max(axis=1) - px.min(axis=1)
    neutral = px[(chroma < 0.12) & (luma > 0.2) & (luma < 0.9)]  # greys and whites only
    return float(np.median(luma)), neutral.mean(axis=0) if len(neutral) > len(px) * 0.03 else None


def filters(luma, neutral, strength):
    parts = []
    if neutral is not None:
        b, g, r = neutral
        grey = (b + g + r) / 3
        # half correction, capped, so skin never shifts far
        gain = [1 + (min(1.06, max(0.94, grey / c)) - 1) * 0.5 * strength for c in (r, g, b)]
        parts.append("colorchannelmixer=rr={:.3f}:gg={:.3f}:bb={:.3f}".format(*gain))
    gamma = math.log(min(0.9, max(0.05, luma))) / math.log(0.48)
    gamma = 1 + (min(1.35, max(0.92, gamma)) - 1) * strength
    parts.append(f"eq=gamma={gamma:.3f}:contrast={1 + 0.04 * strength:.3f}")
    parts.append(f"vibrance=intensity={0.12 * strength:.3f}")
    return ",".join(parts)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("--strength", type=float, default=1.0, help="0.5 subtle, 1 normal, 1.5 strong")
    ap.add_argument("--out")
    a = ap.parse_args()
    meta = info(a.video)
    chain = filters(*measure(a.video, meta), a.strength)
    out = output_path(a.video, "color", a.out)
    run(["ffmpeg", "-v", "error", "-n", "-i", a.video, "-vf", chain,
         "-map", "0:v:0", "-map", "0:a:0?", *ENCODE, out])
    preview = out.rsplit(".", 1)[0] + "_preview.jpg"
    mid = str(meta["duration"] / 2)
    run(["ffmpeg", "-v", "error", "-y", "-ss", mid, "-i", a.video, "-ss", mid, "-i", out,
         "-filter_complex", "[0:v]scale=-2:720[a];[1:v]scale=-2:720[b];[a][b]hstack",
         "-frames:v", "1", preview])
    print(f"Applied: {chain}\nSaved {out}\nBefore/after picture: {preview}")


if __name__ == "__main__":
    main()
