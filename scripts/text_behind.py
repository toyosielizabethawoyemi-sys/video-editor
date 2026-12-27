#!/usr/bin/env python3
"""A big title behind the speaker."""
import argparse
import sys

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

from common import Matter, head_box, info, output_path, write_video

FONTS = ["DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf",
         "arialbd.ttf", "LiberationSans-Bold.ttf"]


def font(size, path=None):
    for name in ([path] if path else FONTS):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    sys.exit("No bold font found; pass one with --font.")


def title_layer(text, w, h, centre_y, colour, font_path):
    size = 100
    box = font(size, font_path).getbbox(text)
    size = int(min(size * w * 0.94 / (box[2] - box[0]), h * 0.28))
    img = Image.new("RGBA", (w, h))
    y = max(size * 0.6, min(h - size * 0.6, centre_y))
    ImageDraw.Draw(img).text((w / 2, y), text, font=font(size, font_path), anchor="mm",
                             fill=ImageColor.getrgb(colour) + (255,))
    arr = np.asarray(img).astype(np.float32)
    return arr[:, :, 2::-1], arr[:, :, 3:] / 255, size


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("text", help="one short word works best")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--seconds", type=float, default=4.0, help="0 means until the end")
    ap.add_argument("--colour", default="white")
    ap.add_argument("--y", type=float, help="title height, 0 top to 1 bottom (default: automatic)")
    ap.add_argument("--font")
    ap.add_argument("--out")
    a = ap.parse_args()
    meta = info(a.video)
    w, h = meta["w"], meta["h"]
    if not 0 <= a.start < meta["duration"]:
        sys.exit("--start is outside the video.")
    end = a.start + a.seconds if a.seconds > 0 else meta["duration"]
    matter = Matter()
    _, top, _ = head_box(a.video, meta, matter, a.start)
    text = a.text.upper()
    _, _, size = title_layer(text, w, h, h / 2, a.colour, a.font)
    centre = a.y * h if a.y is not None else top + size * 0.17  # head overlaps the lower letters
    colour, alpha, _ = title_layer(text, w, h, centre, a.colour, a.font)
    matter.state = [np.zeros((1, 1, 1, 1), np.float32)] * 4

    def edit(frame, t):
        if not a.start <= t < end:
            return frame
        fade = min(1.0, (t - a.start) / 0.3 if a.start > 0 else 1.0,
                   (end - t) / 0.3 if end < meta["duration"] else 1.0)
        person = matter(frame)[:, :, None]
        visible = alpha * (1 - person) * fade
        return (frame * (1 - visible) + colour * visible).astype(np.uint8)

    write_video(a.video, output_path(a.video, "textbehind", a.out), meta, edit)


if __name__ == "__main__":
    main()
