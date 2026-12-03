#!/usr/bin/env python3
"""Turn a rendered cut into a Final Cut Pro timeline. Needs ffmpeg and ffprobe.

  python3 .claude/skills/finalcut/emit_fcpxml.py edl/<tag>_edl.json [--out fcpxml/]

Reads the cut list /edit's assemble.py writes (timeline with src/sin/dur/off, total_s)
and the voice + music stems beside the render (render/stems/<tag>_voice.wav, _music.wav).

How it stays importable (each rule is a past failed import):
  - Shots already encoded by an earlier export are reused (fcpxml/.segment_cache.json),
    so a version that only changes the music re-encodes nothing.
  - Every shot is pre-cut to its own segment at the sequence format (4K, one frame rate,
    video only, no timecode track). Final Cut never has to conform an odd source, so
    vertical clips, phone metadata tracks and mixed rates can't turn clips black or offline.
  - Spine offsets come from the running frame total, so nothing drifts.
  - Audio rides as two connected clips: music on lane -1, voice on lane -2, each a full
    <asset-clip> with a role (an <audio> element gets a stripped inspector).
  - Audio assets carry a rate-undefined format, and end a frame inside the real file.
  - Every path is absolute. tcFormat sits on the sequence only.
  - Every clip file starts at time zero (ffprobe start_time 0). A file whose first frame is
    stamped a frame or more late shows as a black flash at its head in Final Cut, so a late
    segment is re-wrapped with a stream copy (setts=pts=PTS-STARTPTS:dts=DTS-STARTPTS).
After writing, it audits the file (well-formed, paths exist, every file starts at zero,
no overrun, and Final Cut's own DTD when Final Cut is installed) and refuses to report
success if anything fails.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from collections import Counter
from urllib.parse import quote, unquote
from xml.dom import minidom

RATES = {  # rate -> (frameDuration numerator, denominator, FCP format name suffix, ffmpeg fps)
    "23.98": (1001, 24000, "2398", "24000/1001"), "24": (100, 2400, "24", "24"),
    "25": (100, 2500, "25", "25"), "29.97": (1001, 30000, "2997", "30000/1001"),
    "30": (100, 3000, "30", "30"), "50": (100, 5000, "50", "50"),
    "59.94": (1001, 60000, "5994", "60000/1001"), "60": (100, 6000, "60", "60"),
}


def sh(args):
    return subprocess.run(args, capture_output=True, text=True)


def src_rate(path):
    r = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
            "-of", "csv=p=0", path]).stdout.strip()
    m = re.match(r"(\d+)/(\d+)", r)          # phones print "30/1," so take the first fraction only
    if not m or int(m.group(2)) == 0:
        return "29.97"
    f = int(m.group(1)) / int(m.group(2))
    return min(RATES, key=lambda k: abs(float(k) - f))


def duration(path):
    out = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout
    return float(out.strip() or 0)


def start_time(path):
    out = sh(["ffprobe", "-v", "error", "-show_entries", "format=start_time", "-of", "csv=p=0", path]).stdout
    try:
        return float(out.strip())
    except ValueError:
        return 0.0


def zero_start(path, tol=0.001):
    """Re-wrap a file whose first timestamp is not zero (stream copy, no re-encode).
    A late start reads as a black flash at the clip's head in Final Cut. Returns the
    final start_time so the caller can assert on it."""
    st = start_time(path)
    if abs(st) <= tol:
        return st
    tmp = path + ".zero" + os.path.splitext(path)[1]
    r = sh(["ffmpeg", "-y", "-v", "error", "-i", path, "-map", "0", "-c", "copy",
            "-bsf:v", "setts=pts=PTS-STARTPTS:dts=DTS-STARTPTS", tmp])
    if r.returncode:
        raise SystemExit(f"re-wrap to time zero failed for {path}:\n{r.stderr[-800:]}")
    os.replace(tmp, path)
    return start_time(path)


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    edl_path = os.path.abspath(a[0])
    E = json.load(open(edl_path))
    tag, tl = E["tag"], E["timeline"]
    proj = os.path.dirname(os.path.dirname(edl_path))
    out_dir = os.path.abspath(a[a.index("--out") + 1] if "--out" in a else os.path.join(proj, "fcpxml"))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{tag}.fcpxml")
    segdir = os.path.join(out_dir, f"{tag}_segments")
    os.makedirs(segdir, exist_ok=True)

    # One sequence rate: the most common source rate.
    rate = Counter(src_rate(s["src"]) for s in tl).most_common(1)[0][0]
    FN, FD, FNAME, FFPS = RATES[rate]
    fr = lambda t: int(round(t * FD / FN))
    F = lambda n: "0s" if n == 0 else f"{n * FN}/{FD}s"
    url = lambda p: "file://" + quote(os.path.abspath(p))

    total = E.get("total_s") or sum(s["dur"] for s in tl)
    offs, durs, acc = [], [], 0.0
    for i, s in enumerate(tl):
        d = s["dur"] if i < len(tl) - 1 else max(0.1, total - acc)
        offs.append(fr(acc)); durs.append(fr(d)); acc += d
    total_fr = offs[-1] + durs[-1]

    # Pre-cut each shot to a 3840x2160 video-only segment at the sequence rate.
    # A shot already encoded by an earlier export (same source, in point, length, rate and
    # framing) is reused, so a music-only or re-ordered version takes seconds, not minutes.
    cache_path = os.path.join(out_dir, ".segment_cache.json")
    try:
        cache = json.load(open(cache_path))
    except Exception:
        cache = {}
    segs, reused = [], 0
    for i, s in enumerate(tl):
        seg = os.path.join(segdir, f"seg{i:03d}_{s['clip']}.mp4")
        dsec = durs[i] * FN / FD
        w_h = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                  "-of", "csv=p=0:s=x", s["src"]]).stdout.strip().split("x")
        try:
            w, h = int(w_h[0]), int(w_h[1])
        except Exception:
            w, h = 3840, 2160
        side = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                   "stream_side_data=rotation", "-of", "csv=p=0", s["src"]]).stdout
        if re.search(r"-?(90|270)\b", side):
            w, h = h, w
        if w / max(h, 1) < 1.3:   # vertical clip: sit it over a blurred fill, as the render does
            fc = ("[0:v:0]split[a][b];[a]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,"
                  "boxblur=40:2,eq=brightness=-0.08[bg];[b]scale=-2:2160[fg];[bg][fg]overlay=(W-w)/2:0,"
                  f"setsar=1,fps={FFPS}[v]")
        else:
            fc = f"[0:v:0]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,setsar=1,fps={FFPS}[v]"
        key = hashlib.sha1(json.dumps([os.path.abspath(s["src"]), int(os.path.getmtime(s["src"])),
                                       round(s["sin"], 3), durs[i], rate, fc]).encode()).hexdigest()
        prev = os.path.join(out_dir, cache.get(key, "\0"))
        if os.path.isfile(prev):
            if os.path.abspath(prev) != os.path.abspath(seg):
                if os.path.exists(seg):
                    os.remove(seg)
                try:
                    os.link(prev, seg)          # instant where the drive supports it
                except OSError:
                    shutil.copy2(prev, seg)
            zero_start(seg)   # an older export may have cached a late-starting file
            cache[key] = os.path.relpath(seg, out_dir)
            segs.append(seg); reused += 1
            print(f"  segment {i + 1}/{len(tl)} (reused)", end="\r", flush=True)
            continue
        r = sh(["ffmpeg", "-y", "-v", "error", "-i", s["src"], "-ss", f"{s['sin']:.3f}", "-t", f"{dsec + 0.2:.3f}",
                "-filter_complex", fc, "-map", "[v]", "-an", "-dn", "-sn", "-write_tmcd", "0",
                "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                "-video_track_timescale", str(FD), seg])
        if r.returncode:
            raise SystemExit(f"segment {i} failed:\n{r.stderr[-800:]}")
        st = zero_start(seg)
        assert abs(st) <= 0.001, f"segment {i} ({seg}) starts at {st:.3f}s, not 0: it would flash black in Final Cut"
        segs.append(seg)
        cache[key] = os.path.relpath(seg, out_dir)
        json.dump(cache, open(cache_path, "w"), indent=0)
        print(f"  segment {i + 1}/{len(tl)}", end="\r", flush=True)
    json.dump(cache, open(cache_path, "w"), indent=0)
    print(f"\n  {reused} of {len(tl)} segments reused from an earlier export" if reused else "")

    # Audio lanes: stems as AAC, regenerated whenever the WAV is newer (a stale .m4a rides old audio).
    stems = os.path.join(proj, "render", "stems")
    tracks = []
    for nm, role, lane in (("music", "music", -1), ("voice", "dialogue", -2)):
        wav = os.path.join(stems, f"{tag}_{nm}.wav")
        if not os.path.isfile(wav):
            continue
        m4a = os.path.join(out_dir, f"{tag}_{nm}.m4a")
        if not os.path.isfile(m4a) or os.path.getmtime(wav) > os.path.getmtime(m4a):
            sh(["ffmpeg", "-y", "-v", "error", "-i", wav, "-c:a", "aac", "-b:a", "256k", m4a])
        if duration(wav) > 0 and sh(["ffmpeg", "-v", "error", "-i", wav, "-af", "volumedetect", "-f", "null", "-"]
                                    ).stderr.find("max_volume: -91") == -1:
            tracks.append((f"a_{nm}", role, lane, m4a, nm))
    if not tracks:
        print("note: no stems found beside the render; the timeline will have picture only")

    L = ['<?xml version="1.0" encoding="UTF-8"?>', "<!DOCTYPE fcpxml>", '<fcpxml version="1.10">', "  <resources>",
         f'    <format id="r1" name="FFVideoFormat3840x2160p{FNAME}" frameDuration="{FN}/{FD}s" '
         'width="3840" height="2160" colorSpace="1-1-1 (Rec. 709)"/>',
         '    <format id="r2" name="FFVideoFormatRateUndefined"/>']
    seg_frames = []
    for i, seg in enumerate(segs):
        n = fr(duration(seg))
        seg_frames.append(n)
        L += [f'    <asset id="v{i}" name="seg{i:03d}_{tl[i]["clip"]}" start="0s" duration="{F(n)}" hasVideo="1" '
              f'format="r1" videoSources="1">', f'      <media-rep kind="original-media" src="{url(seg)}"/>',
              "    </asset>"]
    adur = {}
    for tid, role, lane, path, nm in tracks:
        adur[tid] = max(1, min(total_fr, fr(duration(path)) - 1))
        L += [f'    <asset id="{tid}" name="{nm}" start="0s" duration="{F(adur[tid])}" format="r2" hasAudio="1" '
              'audioSources="1" audioChannels="2" audioRate="48000">',
              f'      <media-rep kind="original-media" src="{url(path)}"/>', "    </asset>"]
    L += ["  </resources>", f'  <library><event name="{tag}">', f'    <project name="{tag}">',
          f'      <sequence format="r1" duration="{F(total_fr)}" tcStart="0s" tcFormat="NDF" '
          'audioLayout="stereo" audioRate="48k">', "        <spine>"]
    for i, s in enumerate(tl):
        tagl = (f'          <asset-clip ref="v{i}" name="{s["clip"]}" offset="{F(offs[i])}" start="0s" '
                f'duration="{F(durs[i])}" format="r1"')
        if i == 0 and tracks:
            L.append(tagl + ">")
            for tid, role, lane, path, nm in tracks:
                L.append(f'            <asset-clip ref="{tid}" lane="{lane}" offset="0s" start="0s" '
                         f'duration="{F(adur[tid])}" audioRole="{role}" format="r2" name="{nm}"/>')
            L.append("          </asset-clip>")
        else:
            L.append(tagl + "/>")
    L += ["        </spine></sequence></project></event></library>", "</fcpxml>"]
    open(out_path, "w").write("\n".join(L) + "\n")

    # ---- Audit: refuse to call it done if any check fails ----
    problems = []
    try:
        minidom.parse(out_path)
    except Exception as e:
        problems.append(f"not well-formed XML: {e}")
    xml = open(out_path).read()
    for src in re.findall(r'src="file://([^"]+)"', xml):
        p = unquote(src)
        if not p.startswith("/"):
            problems.append(f"relative path: {p}")
        elif not os.path.isfile(p):
            problems.append(f"missing file: {p}")
        elif abs(start_time(p)) > 0.001:
            problems.append(f"does not start at time zero ({start_time(p):.3f}s, flashes black in Final Cut): {p}")
    for i in range(len(tl)):
        if durs[i] > seg_frames[i]:
            problems.append(f"shot {i} ({tl[i]['clip']}) is longer on the timeline than its segment")
    if re.search(r"<asset-clip[^>]*tcFormat", xml):
        problems.append("tcFormat on an asset-clip")
    dtd_dir = "/Applications/Final Cut Pro.app/Contents/Frameworks/Interchange.framework/Versions/A/Resources"
    dtd = os.path.join(dtd_dir, "FCPXMLv1_10.dtd")
    if os.path.isfile(dtd) and shutil.which("xmllint"):
        local = os.path.join(tempfile.mkdtemp(), "fcpxml.dtd")   # xmllint chokes on the space in the app path
        shutil.copy(dtd, local)
        r = sh(["xmllint", "--noout", "--dtdvalid", local, out_path])
        if r.returncode:
            problems.append("fails Final Cut's DTD:\n" + r.stderr[-1200:])
        dtd_note = "passes Final Cut's own DTD"
    else:
        dtd_note = "DTD check skipped (Final Cut or xmllint not found)"

    if problems:
        print("AUDIT FAILED, do not import yet:")
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print(f"wrote {out_path}\n  {len(tl)} shots at {rate} fps, {total_fr * FN / FD:.1f}s, "
          f"audio lanes: {', '.join(t[4] for t in tracks) or 'none'}\n  audit: paths ok, all files start at zero, no overrun, {dtd_note}")
    print("Import in Final Cut: File > Import > XML, pick the file above.")


if __name__ == "__main__":
    main()
