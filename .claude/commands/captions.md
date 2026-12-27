---
description: Add captions synced to my voice
argument-hint: video-file [style requests]
---

Video and requests: $ARGUMENTS

1. Run `python3 scripts/captions.py VIDEO --transcribe-only`. This writes VIDEO_NAME.words.json next to the video.
2. Read it. Fix obvious mishearings and the spelling of names by editing `text` only, never the times. Tell me about any word you are unsure of.
3. Run `python3 scripts/captions.py VIDEO`.
Options: `--no-highlight` (plain white), `--position bottom`, `--max-words 3`.

Rules:
- If no video was named, ask for one. Quote file paths. Never overwrite or delete the original.
- If a tool or Python package is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is and what changed.
