#!/usr/bin/env python3
"""Render a cut from a cut list (EDL). Self-contained: needs only ffmpeg, ffprobe and numpy.

  python3 .claude/skills/edit/assemble.py edl/<tag>.json [--out render/] [--4k]

The cut list is JSON you write by hand (or with Claude):

  {
    "tag": "trip_v1",
    "music": "/abs/path/track.mp3",          optional; looped if shorter than the cut
    "music_offset": 0.0,                      optional; start the track this many seconds in
    "timeline": [
      {"src": "/abs/path/IMG_0101.MOV", "sin": 12.4, "dur": 3.2, "mode": "voice"},
      {"src": "/abs/path/IMG_0102.MOV", "sin": 0.0,  "dur": 4.0, "mode": "mute",
       "asrc": ["/abs/path/IMG_0101.MOV", 15.6]},        float a line over a better picture
      ...
    ]
  }

Per-shot keys: src, sin (seconds into the source), dur, mode, and optionally
  vg     voice gain for this shot (default 1.4; quiet/distant lines ~1.8, loud close ones ~1.0)
  asrc   [source, sin]: take this shot's AUDIO from another clip/time (an asrc float)
  trail  seconds the audio runs past the picture cut (default 0.30; 0 for back-to-back
         jump cuts in the same clip, or the lines double up)
Modes: voice / react / hook  = speech, full level, music ducks under it
       resolve               = full level, but music stays UP (endings)
       nat                   = natural sound, low (0.35), music not ducked
       mute                  = picture only
A mute shot with an asrc is promoted to voice, so a floated line is never silent.

Writes render/<tag>.mp4, render/stems/<tag>_voice.wav + _music.wav, and
edl/<tag>_edl.json (the list with offsets and speech clusters added), which
/video-review and /finalcut both read.
"""
import json, os, subprocess, sys, tempfile
import numpy as np

SR = 48000
GAIN = {"voice": 1.4, "react": 1.4, "hook": 1.4, "resolve": 1.4, "nat": 0.35, "mute": 0.0}
SPEECH = {"voice", "react", "hook"}
MUSIC_BASE, DUCK = 0.62, 0.13          # music level on visual beats / under speech
TRAIL = 0.30


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("ffmpeg failed:\n" + " ".join(args) + "\n" + r.stderr[-1500:])
    return r


def probe(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:stream_side_data=rotation:format=duration", "-of", "json", path])
    d = json.loads(r.stdout)
    st = (d.get("streams") or [{}])[0]
    w, h = st.get("width", 0), st.get("height", 0)
    rot = 0
    for sd in st.get("side_data_list", []) or []:
        rot = abs(int(sd.get("rotation", 0) or 0))
    if rot in (90, 270):
        w, h = h, w
    return w, h, float(d.get("format", {}).get("duration", 0) or 0)


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                        "stream=codec_name", "-of", "csv=p=0", path], capture_output=True, text=True)
    return r.stdout.strip() not in ("", "unknown")


def read_wav(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).copy()


def write_wav(path, a):
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                        "-c:a", "pcm_s16le", path], input=np.clip(a, -1, 1).astype(np.float32).tobytes())
    if p.returncode:
        raise SystemExit(f"could not write {path}")


def video_filter(w, h, W, H):
    """Landscape sources cover-crop; vertical sources sit over a blurred fill of themselves."""
    if w and h and w / h < 1.3:
        return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=40:2,eq=brightness=-0.08[bg];[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0,setsar=1,fps=30")
    return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30"


def clusters_of(tl):
    """Merge speech shots into clusters (gaps under 0.8 s join) for ducking and review."""
    spans = sorted((s["off"], s["off"] + s["dur"]) for s in tl if s["mode"] in SPEECH)
    out = []
    for a, b in spans:
        if out and a - out[-1][1] < 0.8:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def music_envelope(clusters, total):
    """Duck-dominant: BASE on visuals, DUCK across every speech cluster. Never swells inside one."""
    n = int(total * SR) + 1
    env = np.full(n, MUSIC_BASE, dtype=np.float32)
    t = np.arange(n) / SR
    for a, b in clusters:
        down = np.clip((t - (a - 0.05)) / 0.12, 0, 1)        # fast duck-in
        up = np.clip(((b + 0.55) - t) / 0.55, 0, 1)          # gentle swell back
        dip = np.minimum(down, up)
        env = np.minimum(env, MUSIC_BASE - (MUSIC_BASE - DUCK) * dip)
    fade = int(min(2.0, total / 4) * SR)                     # fade the bed in and out
    env[:fade] *= np.linspace(0, 1, fade)
    env[-fade:] *= np.linspace(1, 0, fade)
    return env


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    edl_path = args[0]
    out_dir = args[args.index("--out") + 1] if "--out" in args else "render"
    W, H = (3840, 2160) if "--4k" in args else (1920, 1080)
    E = json.load(open(edl_path))
    tag = E.get("tag") or os.path.splitext(os.path.basename(edl_path))[0]
    tl = E["timeline"]

    off = 0.0
    for s in tl:
        s["clip"] = os.path.splitext(os.path.basename(s["src"]))[0]
        if s.get("asrc"):
            s["asrc"] = [s["asrc"][0], float(s["asrc"][1])]
            if s.get("mode", "mute") == "mute":
                s["mode"] = "voice"
        s.setdefault("mode", "nat")
        if s["mode"] not in GAIN:
            raise SystemExit(f"unknown mode '{s['mode']}' on {s['clip']}")
        s["off"] = round(off, 3)
        off += s["dur"]
    total = off
    os.makedirs(os.path.join(out_dir, "stems"), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=f"{tag}_")

    # 1. Picture: pre-extract every shot with ONE accurate output seek, then concat-copy.
    parts = []
    for i, s in enumerate(tl):
        w, h, srcdur = probe(s["src"])
        if s["sin"] + s["dur"] > srcdur + 0.05:
            raise SystemExit(f"shot {i} ({s['clip']}) runs past the end of its source ({srcdur:.2f}s)")
        p = os.path.join(tmp, f"v{i:03d}.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", s["src"], "-ss", f"{s['sin']:.3f}", "-t", f"{s['dur']:.3f}",
             "-filter_complex", f"[0:v:0]{video_filter(w, h, W, H)}[v]", "-map", "[v]", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", p])
        parts.append(p)
        print(f"  picture {i + 1}/{len(tl)}", end="\r", flush=True)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    vid = os.path.join(tmp, "video.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid])

    # 2. Voice stem: each shot's audio placed at its offset, with an L-cut trail and soft edges.
    voice = np.zeros((int((total + 1) * SR), 2), dtype=np.float32)
    for i, s in enumerate(tl):
        g = GAIN[s["mode"]] if s.get("vg") is None or s["mode"] in ("nat", "mute") else float(s["vg"])
        if s["mode"] == "mute" or g == 0:
            continue
        asrc, asin = (s["asrc"][0], s["asrc"][1]) if s.get("asrc") else (s["src"], s["sin"])
        if not has_audio(asrc):
            continue
        trail = TRAIL if s.get("trail") is None else float(s["trail"])
        dur = s["dur"] + (trail if i < len(tl) - 1 else 0)
        p = os.path.join(tmp, f"a{i:03d}.wav")
        fade_in, fade_out = 0.04, (trail if trail > 0.05 else 0.04)
        # areverse,afade=in,areverse is the fade-out: afade=t=out after a seek silences the clip.
        af = (f"asetpts=PTS-STARTPTS,volume={g},afade=t=in:d={fade_in},"
              f"areverse,afade=t=in:d={fade_out},areverse")
        run(["ffmpeg", "-y", "-v", "error", "-i", asrc, "-ss", f"{asin:.3f}", "-t", f"{dur:.3f}",
             "-map", "0:a:0", "-af", af, "-ac", "2", "-ar", str(SR), p])
        a = read_wav(p)
        k = int(s["off"] * SR)
        voice[k:k + len(a)] += a[: len(voice) - k]
    voice = voice[: int(total * SR)]

    # 3. Music stem: loop to a flat WAV first, then bake the ducking envelope sample-exact.
    clusters = clusters_of(tl)
    music = np.zeros_like(voice)
    if E.get("music"):
        m = os.path.join(tmp, "music.wav")
        run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", E["music"],
             "-ss", f"{float(E.get('music_offset', 0)):.3f}", "-t", f"{total:.3f}",
             "-ac", "2", "-ar", str(SR), m])
        mm = read_wav(m)[: len(voice)]
        env = music_envelope(clusters, total)[: len(mm)]
        music[: len(mm)] = mm * env[:, None]

    vstem = os.path.join(out_dir, "stems", f"{tag}_voice.wav")
    mstem = os.path.join(out_dir, "stems", f"{tag}_music.wav")
    write_wav(vstem, voice)
    write_wav(mstem, music)

    # 4. Sum the two stems, limit, mux with the picture.
    mix = os.path.join(tmp, "mix.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", vstem, "-i", mstem, "-filter_complex",
         "[0][1]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]", "-map", "[a]", mix])
    out = os.path.join(out_dir, f"{tag}.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", mix, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", out])

    E.update({"tag": tag, "timeline": tl, "total_s": round(total, 3),
              "clusters": [list((round(a, 3), round(b, 3))) for a, b in clusters]})
    edl_out = os.path.join(os.path.dirname(os.path.abspath(out_dir)), "edl", f"{tag}_edl.json")
    os.makedirs(os.path.dirname(edl_out), exist_ok=True)
    json.dump(E, open(edl_out, "w"), indent=1)
    print(f"\nwrote {out}  ({total:.1f}s, {len(tl)} shots, {len(clusters)} speech clusters)")
    print(f"      {vstem}\n      {mstem}\n      {edl_out}")


if __name__ == "__main__":
    main()
