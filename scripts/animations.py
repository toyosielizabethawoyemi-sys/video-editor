#!/usr/bin/env python3
"""Sparkles or confetti around your head at chosen moments."""
import argparse
import math
import random

import cv2
import numpy as np

from common import Matter, head_box, info, output_path, write_video

GOLD = [(90, 220, 255), (255, 255, 255), (150, 235, 255)]  # BGR
PARTY = [(80, 80, 255), (80, 220, 255), (120, 220, 90), (255, 170, 60), (220, 100, 220)]


def star(cx, cy, r, angle):
    pts = []
    for i in range(8):
        a = angle + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return (np.array(pts) * 16).astype(np.int32)


def make_sparkles(box, w, h, rng):
    x, top, head = box
    out = []
    for i in range(18):
        side = -1 if i % 2 else 1  # both sides of the head, clear of the face
        px = x + side * head * rng.uniform(0.7, 1.35)
        py = top + head * rng.uniform(-0.35, 1.2)
        out.append((min(max(px, 20), w - 20), min(max(py, 20), h - 20),
                    min(w, h) * rng.uniform(0.018, 0.045), rng.uniform(0, 0.6), rng.choice(GOLD)))
    return out


def draw_sparkles(frame, parts, age):
    glow = np.zeros_like(frame)
    solid = frame.copy()
    for x, y, r, delay, colour in parts:
        p = (age - delay) / 0.7
        if 0 < p < 1:
            pts = star(x, y, r * math.sin(math.pi * p), p * 0.8)
            cv2.fillPoly(glow, [pts], colour, cv2.LINE_AA, 4)
            cv2.fillPoly(solid, [pts], colour, cv2.LINE_AA, 4)
    sigma = min(frame.shape[:2]) * 0.008
    return cv2.add(solid, cv2.GaussianBlur(glow, (0, 0), sigma))


def make_confetti(w, h, rng):
    return [(rng.uniform(0, w), rng.uniform(-h * 0.5, -10), rng.uniform(h * 0.45, h * 0.8),
             rng.uniform(-w * 0.05, w * 0.05), min(w, h) * rng.uniform(0.008, 0.018),
             rng.uniform(0, 6.3), rng.choice(PARTY)) for _ in range(90)]


def draw_confetti(frame, parts, age):
    out = frame.copy()
    for x, y, vy, vx, s, phase, colour in parts:
        rect = ((x + vx * age, y + vy * age), (s * 2, s * (0.3 + abs(math.sin(age * 6 + phase)))),
                math.degrees(phase + age * 3))
        cv2.fillPoly(out, [cv2.boxPoints(rect).astype(np.int32)], colour, cv2.LINE_AA)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("--at", type=float, nargs="+", required=True, help="moments, in seconds")
    ap.add_argument("--style", choices=["sparkles", "confetti"], default="sparkles")
    ap.add_argument("--out")
    a = ap.parse_args()
    meta = info(a.video)
    w, h = meta["w"], meta["h"]
    rng = random.Random(7)
    matter = Matter() if a.style == "sparkles" else None
    length = 1.4 if a.style == "sparkles" else 2.5
    events = []
    for t in a.at:
        if not 0 <= t < meta["duration"]:
            print(f"Skipping {t}s: outside the video.")
        elif matter:
            events.append((t, make_sparkles(head_box(a.video, meta, matter, t), w, h, rng)))
        else:
            events.append((t, make_confetti(w, h, rng)))
    draw = draw_sparkles if a.style == "sparkles" else draw_confetti

    def edit(frame, t):
        for start, parts in events:
            if 0 <= t - start <= length:
                frame = draw(frame, parts, t - start)
        return frame

    write_video(a.video, output_path(a.video, "animations", a.out), meta, edit)


if __name__ == "__main__":
    main()
