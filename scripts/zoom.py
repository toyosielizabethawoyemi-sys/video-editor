#!/usr/bin/env python3
"""Smooth zoom-ins at chosen moments."""
import argparse

import cv2
import numpy as np

from common import Matter, head_box, info, output_path, write_video


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("--at", type=float, nargs="+", required=True, help="moments, in seconds")
    ap.add_argument("--hold", type=float, default=2.5, help="seconds each zoom lasts")
    ap.add_argument("--scale", type=float, default=1.2)
    ap.add_argument("--ramp", type=float, default=0.4)
    ap.add_argument("--out")
    a = ap.parse_args()
    meta = info(a.video)
    w, h = meta["w"], meta["h"]
    matter = Matter()
    moments = []
    for t in sorted(a.at):
        if not 0 <= t < meta["duration"]:
            print(f"Skipping {t}s: outside the video.")
            continue
        x, top, head = head_box(a.video, meta, matter, t)
        moments.append((t, x, min(h * 0.6, top + head * 0.7)))

    def edit(frame, t):
        for start, x, y in moments:
            amount = min(ease((t - start) / a.ramp), ease((start + a.hold - t) / a.ramp))
            if amount > 0:
                z = 1 + (a.scale - 1) * amount
                m = np.float32([[z, 0, (1 - z) * x], [0, z, (1 - z) * y]])
                return cv2.warpAffine(frame, m, (w, h), flags=cv2.INTER_CUBIC,
                                      borderMode=cv2.BORDER_REPLICATE)
        return frame

    write_video(a.video, output_path(a.video, "zoom", a.out), meta, edit)


if __name__ == "__main__":
    main()
