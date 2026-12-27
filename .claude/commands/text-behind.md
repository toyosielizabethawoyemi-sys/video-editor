---
description: Big title word behind me
argument-hint: video-file WORD
---

Video and requests: $ARGUMENTS

1. If I did not give a title word, ask for one. Short words read best.
2. Run `python3 scripts/text_behind.py VIDEO "WORD"`.
3. Grab a frame from the result and look at it. If my head hides too much of the word, run again with a smaller `--y` value (for example 0.15).
Options: `--start 0`, `--seconds 4` (0 = whole video), `--colour yellow`.

Rules:
- If no video was named, ask for one. Quote file paths. Never overwrite or delete the original.
- If a tool or Python package is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is and what changed.
