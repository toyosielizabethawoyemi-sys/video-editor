---
description: Sparkles or confetti at key moments
argument-hint: video-file [times, sparkles or confetti]
---

Video and requests: $ARGUMENTS

1. If I gave times, use them. Otherwise run `python3 scripts/captions.py VIDEO --transcribe-only`, read the words, and pick only a few highlights (a win, a reveal, the call to action).
2. Run `python3 scripts/animations.py VIDEO --at T1 T2 ...` with `--style sparkles` (default) or `--style confetti`.
3. Tell me each time and the words said there.

Rules:
- If no video was named, ask for one. Quote file paths. Never overwrite or delete the original.
- If a tool or Python package is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is and what changed.
