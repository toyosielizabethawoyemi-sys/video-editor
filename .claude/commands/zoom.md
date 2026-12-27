---
description: Smooth 120% zoom-ins on key moments
argument-hint: video-file [times or lines]
---

Video and requests: $ARGUMENTS

1. If I gave times, use them. Otherwise run `python3 scripts/captions.py VIDEO --transcribe-only`, read the words, and pick key moments (main points, surprises, the call to action): about one every 10 to 20 seconds, at the start of a sentence, at least 4 seconds apart.
2. Run `python3 scripts/zoom.py VIDEO --at T1 T2 ...`.
3. Tell me each time and the words said there. Options: `--scale 1.2`, `--hold 2.5`.

Rules:
- If no video was named, ask for one. Quote file paths. Never overwrite or delete the original.
- If a tool or Python package is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is and what changed.
