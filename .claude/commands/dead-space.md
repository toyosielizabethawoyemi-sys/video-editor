---
description: Cut silent gaps and repeated takes
argument-hint: video-file
---

Video and requests: $ARGUMENTS

1. Run `python3 scripts/dead_space.py analyze VIDEO --plan VIDEO.plan.json`.
2. Read every phrase in the plan. Keep the last complete take of a repeated line, set `drop` to true for false starts the script missed, and back to false for deliberate repeats.
3. Run `python3 scripts/dead_space.py render VIDEO --plan VIDEO.plan.json`.
4. List each removed line with its time, and offer to restore any.
If cuts feel rushed, raise `--pad`. If pauses remain, use `--noise -30`.

Rules:
- If no video was named, ask for one. Quote file paths. Never overwrite or delete the original.
- If a tool or Python package is missing, run `sh setup.sh` first.
- Finish by telling me in plain words where the new file is and what changed.
