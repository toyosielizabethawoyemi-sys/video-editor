---
description: Brighten and balance colour, natural skin
argument-hint: video-file [subtle or strong]
---

Video and requests: $ARGUMENTS

1. Run `python3 scripts/color_grade.py VIDEO` (add `--strength 0.5` for subtle, `1.5` for strong).
2. Open the before/after preview picture and look at it. If skin looks orange, grey or washed out, run again with a lower strength.

Rules:
- If no video was named, ask for one. Quote file paths. Never overwrite or delete the original.
- If a tool or Python package is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is and what changed.
