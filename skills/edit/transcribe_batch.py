#!/usr/bin/env python3
"""Transcribe a whole clip folder ONCE, in ONE process, and leave word-timed JSON per clip.

    transcribe_batch.py <clips folder or files...> --out <transcript dir> [--model large-v3-turbo]

Requires an Apple Silicon Mac: mlx-whisper runs on Apple's MLX framework (pip install mlx-whisper).
On other machines, swap in faster-whisper or openai-whisper with word timestamps and keep the same
one-process, one-JSON-per-clip shape.

Why one process: calling the `mlx_whisper` command once per clip restarts Python, reloads the model
and asks Hugging Face whether the model changed, every time. Measured on one machine: 2.7 s per call
against 1.1 s for the same clip inside one process, about 1.5 s of pure overhead per clip, which adds
up fast over a few hundred clips. So: load the model once, set HF_HUB_OFFLINE=1, save word timestamps
per clip, and only read text after that.

Rules: never re-transcribe a clip that already has a JSON (delete the file to force it), and never
transcribe inside the edit loop. Cutting reads these files; it doesn't call Whisper.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")     # the model is cached; don't ask the network every clip
import mlx_whisper                                  # noqa: E402

VIDEO = {".mov", ".mp4", ".m4v", ".mts", ".mkv"}
AUDIO = {".wav", ".m4a", ".mp3", ".aac", ".flac"}


def local_model(name):
    snap = pathlib.Path.home() / f".cache/huggingface/hub/models--mlx-community--whisper-{name}/snapshots"
    try:
        return str(next(snap.iterdir()))
    except (FileNotFoundError, StopIteration):
        os.environ["HF_HUB_OFFLINE"] = "0"           # not cached yet: let it download once
        return f"mlx-community/whisper-{name}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--language", default=None, help="force a language (e.g. en). Auto-detect misreads noisy clips: "
                    "a long, noisy dinner clip once came back as another language's YouTube boilerplate")
    a = ap.parse_args()
    files = []
    for i in a.inputs:
        p = pathlib.Path(i)
        files += sorted(q for q in p.iterdir() if q.suffix.lower() in VIDEO | AUDIO and not q.name.startswith("._")) if p.is_dir() else [p]
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    model = local_model(a.model); t0 = time.time(); done = 0
    for n, f in enumerate(files, 1):
        dst = out / f"{f.stem}.json"
        if dst.exists():
            continue
        wav = out / f".{f.stem}.wav"
        if subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vn", "-ac", "1", "-ar", "16000", str(wav)]).returncode:
            print(f"[{n}/{len(files)}] {f.name}: no audio", flush=True); continue
        try:
            r = mlx_whisper.transcribe(str(wav), path_or_hf_repo=model, word_timestamps=True,
                                       condition_on_previous_text=False, verbose=False,
                                       **({"language": a.language} if a.language else {}))
        except Exception as e:                       # one bad clip never stops the batch
            r = {"text": "", "segments": [], "error": str(e)}
        dst.write_text(json.dumps(r)); wav.unlink(missing_ok=True); done += 1
        print(f"[{n}/{len(files)}] {f.name}: {r.get('text', '').strip()[:80]}", flush=True)
    print(f"transcribed {done} new of {len(files)} in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
