# Video editor

Seven commands for editing talking-head videos, using free tools only. Every command makes a **new copy** next to your video. Your original is never changed.

## How to use

Open this folder in Claude Code (needs a paid Claude plan), then type a command followed by your video's name.

Without Claude Code, you can attach a video in a Claude chat that can reach this repository and ask, for example, "run the captions command on this video".

| Type this | What you get | New file ends in |
|---|---|---|
| `/join one.mp4 two.mp4` | Clips combined, in order, into one vertical 9:16 video | `_joined` |
| `/dead-space my-video.mp4` | Long pauses and repeated takes removed | `_tight` |
| `/color-grade my-video.mp4` | Brighter, balanced colour | `_color` |
| `/zoom my-video.mp4` | Smooth zoom-ins on key moments | `_zoom` |
| `/animations my-video.mp4` | Sparkles (or confetti) at highlights | `_animations` |
| `/text-behind my-video.mp4 HELLO` | A big word behind your head | `_textbehind` |
| `/captions my-video.mp4` | Words on screen, in time with your voice | `_captions` |

You can add wishes in plain English, such as `/zoom my-video.mp4 at 5 and 20 seconds`.

## Best order

Join separate clips first if you have them, then:

1. dead-space
2. color-grade
3. zoom
4. text-behind
5. animations
6. captions (last, so zooms don't enlarge or crop the words)

Feed each new file into the next step.

## Tips

- Record in good light, in SDR (not HDR), with a fairly quiet background.
- Check the captions before posting. Names are often misheard; just ask Claude to fix them.
- Put text-behind near the start, where you're sitting still.

## Setup

Claude runs `sh setup.sh` if something is missing. The first use downloads free speech and cut-out models.

Speech recognition uses Whisper. Where Whisper's model can't be downloaded, it switches to NVIDIA's free Parakeet model, which handles English only.
