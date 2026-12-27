---
description: Join videos into one vertical 9:16 video
argument-hint: first-video second-video ... [fill]
---

Videos and requests: $ARGUMENTS

1. Keep the videos in exactly the order I named them. If I named fewer than two, or a name matches no file or several files, ask me.
2. Run `python3 scripts/join.py "FIRST" "SECOND" ...`.
3. By default the whole picture is kept, with a blurred background around wide clips. Add `--fill` only if I ask to fill the screen, and warn me that it crops the edges.

Rules:
- Never overwrite or delete the originals.
- If FFmpeg is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is, the clip order and the total length.
