"""Shared helpers: video info, safe output names, models, transcription, frame pipes."""
import json
import os
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

import numpy as np

CACHE = Path(os.environ.get("VIDEO_EDITOR_CACHE", Path.home() / ".cache" / "video-editor"))
GH = "https://github.com"
PARAKEET = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
RVM_URL = f"{GH}/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"
ENCODE = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stderr[-2000:])
    return p


def info(video):
    if not os.path.isfile(video):
        sys.exit(f"No such video: {video}")
    data = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                           "-of", "json", video]).stdout)
    v = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if not v:
        sys.exit("That file has no video.")
    w, h = v["width"], v["height"]
    rotation = next((int(d["rotation"]) for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if abs(rotation) % 180 == 90:  # phone footage: FFmpeg turns it upright when decoding
        w, h = h, w
    num, den = map(int, v["avg_frame_rate"].split("/"))
    fps = num / den if num and den else 30.0
    if v.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        print("Warning: this is HDR footage; colours may look washed out. Record in SDR if you can.")
    return {"w": w - w % 2, "h": h - h % 2, "fps": min(fps, 60.0),
            "duration": float(data["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in data["streams"])}


def output_path(video, suffix, out=None):
    """A new file next to the original. Existing files are never overwritten."""
    src = Path(video)
    path = Path(out) if out else src.with_name(f"{src.stem}_{suffix}.mp4")
    stem, n = path.stem, 2
    while path.exists():
        path = path.with_name(f"{stem}_{n}{path.suffix}")
        n += 1
    return str(path)


def download(url, name):
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / name
    if not dest.exists():
        print(f"Downloading {name} (first time only)...", flush=True)
        part = dest.with_suffix(dest.suffix + ".part")
        urllib.request.urlretrieve(url, part)
        part.rename(dest)
    return dest


# ---------- speech to text ----------

def _whisper(video, model):
    from faster_whisper import WhisperModel
    segments, _ = WhisperModel(model, compute_type="int8").transcribe(video, word_timestamps=True)
    return [{"start": w.start, "end": w.end, "text": w.word.strip()}
            for s in segments for w in s.words]


def _parakeet(video):
    """Backup speech model hosted on GitHub, for places where Whisper cannot be downloaded."""
    import sherpa_onnx
    folder = CACHE / PARAKEET
    if not (folder / "tokens.txt").exists():
        archive = download(f"{GH}/k2-fsa/sherpa-onnx/releases/download/asr-models/{PARAKEET}.tar.bz2",
                           f"{PARAKEET}.tar.bz2")
        with tarfile.open(archive) as t:
            t.extractall(CACHE, filter="data")
        archive.unlink()
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(folder / "encoder.int8.onnx"), decoder=str(folder / "decoder.int8.onnx"),
        joiner=str(folder / "joiner.int8.onnx"), tokens=str(folder / "tokens.txt"),
        model_type="nemo_transducer", num_threads=os.cpu_count() or 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.float32)
    rate, words, pos = 16000, [], 0
    while pos < len(audio):
        end = min(pos + 30 * rate, len(audio))
        if end < len(audio):  # split at the quietest point so no word is cut in half
            tail = audio[end - 8 * rate:end]
            blocks = np.abs(tail[:len(tail) // 1600 * 1600]).reshape(-1, 1600).mean(axis=1)
            end = end - 8 * rate + int(blocks.argmin()) * 1600 + 800
        stream = rec.create_stream()
        stream.accept_waveform(rate, audio[pos:end])
        rec.decode_stream(stream)
        res, chunk = stream.result, []
        for token, t in zip(res.tokens, res.timestamps):
            t += pos / rate
            text = token.replace("\u2581", " ")
            if not chunk or text.startswith(" "):
                chunk.append({"start": t, "end": t + 0.25, "text": text.strip()})
            else:
                chunk[-1]["text"] += text
                if text.strip() not in (".", ",", "?", "!"):
                    chunk[-1]["end"] = t + 0.25
        words += [w for w in chunk if w["text"]]
        pos = end
    for a, b in zip(words, words[1:]):
        a["end"] = min(a["end"], b["start"])
    return words


def transcribe(video, engine="auto", model="small"):
    if engine in ("auto", "whisper"):
        try:
            words = _whisper(video, model)
            print("Transcribed with Whisper.")
            return words
        except Exception as e:
            if engine == "whisper":
                sys.exit(f"Whisper failed: {e}")
            print("Whisper is not available here; using the Parakeet backup model (English).")
    return _parakeet(video)


def load_words(video, path=None, engine="auto"):
    """Return timed words, reusing (and keeping your edits to) NAME.words.json."""
    path = Path(path) if path else Path(video).with_suffix(".words.json")
    if path.exists():
        print(f"Using saved transcript {path}")
        return json.loads(path.read_text(encoding="utf-8"))
    if not info(video)["audio"]:
        sys.exit("This video has no sound to transcribe.")
    words = transcribe(video, engine)
    if not words:
        sys.exit("No speech was found.")
    path.write_text(json.dumps(words, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Saved transcript to {path}")
    return words


# ---------- frames ----------

def frames(video, meta, start=0.0, limit=None):
    """Yield upright BGR frames at a steady frame rate."""
    w, h = meta["w"], meta["h"]
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", video, "-map", "0:v:0",
           "-vf", f"fps={meta['fps']},crop={w}:{h}:0:0"]
    if limit:
        cmd += ["-frames:v", str(limit)]
    p = subprocess.Popen(cmd + ["-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    try:
        while True:
            buf = p.stdout.read(w * h * 3)
            if len(buf) < w * h * 3:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.wait()


def write_video(video, out, meta, edit):
    """Pass every frame through edit(frame, seconds) and keep the original sound."""
    cmd = ["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{meta['w']}x{meta['h']}", "-r", str(meta["fps"]), "-i", "-", "-i", video,
           "-map", "0:v", "-map", "1:a:0?", *ENCODE, out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, frame in enumerate(frames(video, meta)):
        p.stdin.write(edit(frame, i / meta["fps"]).tobytes())
    p.stdin.close()
    if p.wait():
        sys.exit("FFmpeg could not write the video.")
    print(f"Saved {out}")


# ---------- person cut-out ----------

class Matter:
    """RobustVideoMatting: how much of each pixel belongs to the person (0 to 1)."""

    def __init__(self):
        import onnxruntime as ort
        self.session = ort.InferenceSession(str(download(RVM_URL, "rvm_mobilenetv3.onnx")),
                                            providers=["CPUExecutionProvider"])
        self.state = [np.zeros((1, 1, 1, 1), np.float32)] * 4

    def __call__(self, frame):
        src = frame[:, :, ::-1].astype(np.float32).transpose(2, 0, 1)[None] / 255
        ratio = np.array([min(1.0, 512 / max(frame.shape[:2]))], np.float32)
        feed = {"src": src, "downsample_ratio": ratio}
        feed.update({f"r{i + 1}i": s for i, s in enumerate(self.state)})
        out = self.session.run(None, feed)
        self.state = out[2:]
        return out[1][0, 0]


def head_box(video, meta, matter, t):
    """(centre x, top of head, head width) in pixels around time t."""
    frame = next(frames(video, meta, start=max(0, t), limit=1), None)
    w, h = meta["w"], meta["h"]
    fallback = (w / 2, h * 0.2, w * 0.3)
    if frame is None:
        return fallback
    matter.state = [np.zeros((1, 1, 1, 1), np.float32)] * 4
    mask = matter(frame) > 0.5
    rows = np.where(mask.sum(axis=1) > w * 0.04)[0]
    if not len(rows):
        return fallback
    top = int(rows[0])
    band = mask[top:top + int((h - top) * 0.25) + 1]
    cols = np.where(band.any(axis=0))[0]
    return (float(np.median(np.nonzero(band)[1])), float(top),
            float(min(cols[-1] - cols[0], w * 0.6)))
