#!/usr/bin/env python3
"""Join videos, in the order given, into one vertical 9:16 video."""
import argparse

from common import ENCODE, info, output_path, run


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--fill", action="store_true",
                    help="crop to fill the screen (default: show the whole picture on a blurred background)")
    ap.add_argument("--out")
    a = ap.parse_args()
    if len(a.videos) < 2:
        ap.error("name at least two videos")
    metas = [info(v) for v in a.videos]  # fails early if any file is missing

    cmd, graph, extra = ["ffmpeg", "-v", "error", "-n"], [], len(a.videos)
    for v in a.videos:
        cmd += ["-i", v]
    cover = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    square = "scale='trunc(iw*sar/2)*2':ih,setsar=1"
    end = "fps=30,format=yuv420p,setsar=1"
    for i, meta in enumerate(metas):
        if a.fill:
            graph.append(f"[{i}:v:0]{square},{cover},{end}[v{i}]")
        else:
            graph.append(f"[{i}:v:0]{square},split[bg{i}][fg{i}];[bg{i}]{cover},gblur=sigma=30[b{i}];"
                         f"[fg{i}]scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2[f{i}];"
                         f"[b{i}][f{i}]overlay=(W-w)/2:(H-h)/2,{end}[v{i}]")
        sound = f"{i}:a:0"
        if not meta["audio"]:  # a silent track keeps the later clips in sync
            cmd += ["-f", "lavfi", "-t", str(meta["duration"]), "-i", "anullsrc=r=48000:cl=stereo"]
            sound, extra = f"{extra}:a", extra + 1
        graph.append(f"[{sound}]aresample=48000:async=1:first_pts=0,"
                     f"aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")
    pairs = "".join(f"[v{i}][a{i}]" for i in range(len(metas)))
    graph.append(f"{pairs}concat=n={len(metas)}:v=1:a=1[v][a]")

    out = output_path(a.videos[0], "joined", a.out)
    run(cmd + ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", *ENCODE, out])
    print(f"Saved {out} ({info(out)['duration']:.1f}s from {len(metas)} clips)")


if __name__ == "__main__":
    main()
