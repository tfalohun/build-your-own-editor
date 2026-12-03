#!/usr/bin/env python3
"""video-review: automated scaffolding for a post-edit QA pass.

Takes a RENDERED cut + its EDL (the format /edit's assemble.py writes) and emits the three
things that take time to set up by hand, so the agent can spend its attention on
JUDGMENT (is this frame actually crap?) instead of plumbing:

  1. a per-SEGMENT contact sheet sampled FROM THE RENDER (what actually shipped),
     the agent then LOOKS for black / blown-out / pointed-at-the-ground / tilted frames
  2. a stem-balance table (voice vs music at every dialogue cluster + visual beats),
     flags music>=voice and voice clipping the limiter
  3. a premature-cutoff report, each spoken segment's out-point vs the word-level
     transcript, flagging lines cut mid-word / mid-sentence; plus sub-1s flash flags

It PROPOSES; it does not auto-fix. The contact-sheet "is it crap" call is still the
agent's eyes, this just makes that looking systematic, fast, and non-optional.

Usage:
  review_cut.py <render.mp4> [edl.json] [--transcript DIR] [--out DIR] [--cols N]
If edl.json is omitted it's inferred from the render name -> <proj>/edl/<tag>_edl.json.
Transcript dir defaults to <proj>/transcript (or <proj>/transcript/out). Needs Pillow: pip install pillow.
"""
import json, os, re, subprocess, sys, math

def sh(args):
    return subprocess.run(args, capture_output=True, text=True)

def vol(path, ss, dur):
    """max_volume, mean_volume (dB) over a window; (None,None) if silent/missing."""
    r = sh(["ffmpeg","-hide_banner","-ss",f"{ss:.3f}","-t",f"{max(dur,0.05):.3f}",
            "-i",path,"-af","volumedetect","-f","null","-"])
    mx = re.search(r"max_volume:\s*(-?\d+\.?\d*)", r.stderr)
    mn = re.search(r"mean_volume:\s*(-?\d+\.?\d*)", r.stderr)
    return (float(mx.group(1)) if mx else None, float(mn.group(1)) if mn else None)

def load_words(tdir, clip):
    """flattened [(word,start,end)] from mlx_whisper json; [] if absent."""
    p = os.path.join(tdir, f"{clip}.json")
    if not os.path.exists(p): return []
    d = json.load(open(p)); out = []
    for s in d.get("segments", []):
        ws = s.get("words")
        if ws:
            for w in ws:
                out.append((w.get("word","").strip(), w.get("start",0.0), w.get("end",0.0)))
        elif s.get("text","").strip():
            out.append((s["text"].strip(), s.get("start",0.0), s.get("end",0.0)))
    return out

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    render = a[0]
    proj = os.path.dirname(os.path.dirname(os.path.abspath(render)))  # <proj>/render/x.mp4
    tag = os.path.splitext(os.path.basename(render))[0]
    edl = a[1] if len(a) > 1 else os.path.join(proj, "edl", f"{tag}_edl.json")
    tdir = sys.argv[sys.argv.index("--transcript")+1] if "--transcript" in sys.argv else os.path.join(proj, "transcript")
    if not os.path.isdir(tdir) or not any(f.endswith(".json") for f in os.listdir(tdir)):
        if os.path.isdir(os.path.join(tdir, "out")): tdir = os.path.join(tdir, "out")
    outdir = sys.argv[sys.argv.index("--out")+1] if "--out" in sys.argv else os.path.join(proj, "render", "_review")
    cols = int(sys.argv[sys.argv.index("--cols")+1]) if "--cols" in sys.argv else 6
    os.makedirs(outdir, exist_ok=True)

    if not os.path.exists(edl):
        print(f"!! EDL not found: {edl}\n   (pass it explicitly: review_cut.py <render> <edl.json>)"); sys.exit(1)
    E = json.load(open(edl)); tl = E["timeline"]; total = E.get("total_s", sum(s["dur"] for s in tl))
    # Clusters are (start, end) in older EDLs and (start, end, deep) in newer ones,
    # where deep marks a cluster the cut deliberately drops the music out
    # under. Normalise to 3-tuples here so every consumer below works with either shape.
    clusters = [tuple(c) + ((False,) if len(c) < 3 else ()) for c in E.get("clusters", [])]
    flags = []

    # ---------- 1. CONTACT SHEET FROM THE RENDER (orientation-aware) ----------
    from PIL import Image, ImageDraw, ImageFont
    try: font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 20)
    except: font = ImageFont.load_default()
    pr = sh(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0:s=x",render])
    try: rw,rh = [int(x) for x in pr.stdout.strip().split("x")[:2]]
    except: rw,rh = 1920,1080
    portrait = rh > rw
    TW,TH = (236,420) if portrait else (420,236)     # PORTRAIT shown at true 9:16 so head-crop/safe-area is judgable
    if portrait and cols == 6: cols = 8
    thumbs = []
    for i, s in enumerate(tl):
        t = s["off"] + min(s["dur"]*0.5, max(s["dur"]-0.1, 0))
        jp = os.path.join(outdir, f"seg_{i:02d}.jpg")
        sh(["ffmpeg","-y","-loglevel","error","-ss",f"{t:.2f}","-i",render,"-frames:v","1","-vf",f"scale={TW}:-1",jp])
        if not os.path.exists(jp): continue
        cell = Image.new("RGB",(TW,TH),(20,20,20))
        fr = Image.open(jp).convert("RGB"); fr.thumbnail((TW,TH))       # preserve aspect, no squish
        cell.paste(fr, ((TW-fr.width)//2, (TH-fr.height)//2))
        dr = ImageDraw.Draw(cell); dr.rectangle([0,0,TW,42], fill=(0,0,0))
        asr = f" a<{os.path.splitext(os.path.basename(s['asrc'][0]))[0]}" if s.get("asrc") else ""
        dr.text((4,1),  f"{i:02d} {s['clip']}{asr} {s['mode']}", fill=(255,230,0), font=font)
        dr.text((4,21), f"{s['off']:.0f}s +{s['dur']:.1f}", fill=(150,220,255), font=font)
        thumbs.append(cell)
        if s["dur"] < 1.0:
            flags.append(f"FLASH  seg {i:02d} {s['clip']} is {s['dur']:.2f}s (<1s), subliminal flash unless intended")
        if s.get("asrc") and s.get("mode") == "mute":
            flags.append(f"SILENT-FLOAT seg {i:02d} {s['clip']}: has asrc but mode=mute, the engine drops audio at gain 0 BEFORE asrc is read, so the floated line is SILENT. Use mode=voice for asrc floats")
    if thumbs:
        rows = math.ceil(len(thumbs)/cols)
        sheet = Image.new("RGB",(cols*TW, rows*TH),(20,20,20))
        for i,im in enumerate(thumbs):
            r,c = divmod(i,cols); sheet.paste(im,(c*TW, r*TH))
        sheetp = os.path.join(outdir, f"CONTACT_{tag}.jpg"); sheet.save(sheetp, quality=85)
    else:
        sheetp = "(no frames)"

    # ---------- 2. STEM BALANCE ----------
    vstem = os.path.join(proj,"render","stems",f"{tag}_voice.wav")
    mstem = os.path.join(proj,"render","stems",f"{tag}_music.wav")
    stem_rows = []
    if os.path.exists(vstem) and os.path.exists(mstem):
        # dialogue clusters: music should sit well UNDER voice peaks
        for (cs,ce,_deep) in clusters:
            vmx,_ = vol(vstem, cs, ce-cs); mmx,_ = vol(mstem, cs, ce-cs)
            stem_rows.append(("speak", cs, ce, vmx, mmx))
            if vmx is not None and mmx is not None:
                if mmx >= vmx - 3:
                    flags.append(f"MIX    {cs:.1f}-{ce:.1f}s music {mmx:.1f}dB vs voice {vmx:.1f}dB, music NOT under the voice (≤3dB), duck deeper / raise vg")
                if vmx >= -0.3:
                    flags.append(f"CLIP   {cs:.1f}-{ce:.1f}s voice peak {vmx:.1f}dB, hitting the limiter, pull this beat's vg down")
        # a few visual beats (gaps between clusters): music should SWELL up
        gaps, prev = [], 0.0
        for (cs,ce,_deep) in clusters:
            if cs-prev > 1.5: gaps.append((prev+0.3, cs-0.3))
            prev = ce
        if total-prev > 1.5: gaps.append((prev+0.3, total-0.3))
        for (gs,ge) in gaps[:4]:
            mmx,_ = vol(mstem, gs, min(ge-gs,2.0))
            stem_rows.append(("visual", gs, ge, None, mmx))

    # ---------- 3. PREMATURE-CUTOFF CHECK ----------
    cut_rows = []
    for i, s in enumerate(tl):
        if s["mode"] not in ("voice","react","hook","resolve"): continue
        aclip, asin = (os.path.splitext(os.path.basename(s["asrc"][0]))[0], s["asrc"][1]) if s.get("asrc") else (s["clip"], s["sin"])
        aout = asin + s["dur"]
        words = load_words(tdir, aclip)
        if not words:
            cut_rows.append((i, aclip, "(no transcript)", "(no transcript)", "", "")); continue
        inc = [w for w in words if w[1] >= asin-0.05 and w[1] < aout-0.02]
        nxt = [w for w in words if w[1] >= aout-0.02 and w[1] < aout+0.45]
        straddle = [w for w in words if w[1] < aout-0.02 < w[2]-0.02]   # a word spans the out-point
        last = " ".join(w[0] for w in inc[-6:]) if inc else "(none)"
        gist = " ".join(w[0] for w in inc[:11]) + ("…" if len(inc) > 11 else "")   # for "is this audio worth keeping?"
        after = " ".join(w[0] for w in nxt[:3])
        cut_rows.append((i, aclip, gist or "(none)", last, after, "STRADDLE" if straddle else ("CONT" if nxt else "")))
        if straddle:
            flags.append(f"CUTOFF seg {i:02d} {aclip}: out-point splits a word, '…{last}' |X| '{after}', extend dur or move the out")
        elif nxt and not re.search(r"[.!?]$", (inc[-1][0] if inc else "")):
            flags.append(f"CUT?   seg {i:02d} {aclip}: line may continue, '…{last}' → '{after}…', confirm it feels complete")

    # ---------- REPORT ----------
    print(f"\n=== VIDEO-REVIEW  {tag}  ({total:.1f}s, {len(tl)} segs, {len(clusters)} dialogue clusters) ===")
    print(f"CONTACT SHEET → {sheetp}")
    print("   (LOOK at it: black / blown-out / pointed-at-ground / tilted frames → swap clip or asrc-float over beauty)\n")
    if stem_rows:
        print("STEM BALANCE (voice vs music, max dB):")
        for kind,s0,s1,vmx,mmx in stem_rows:
            v = f"{vmx:6.1f}" if vmx is not None else "   -- "
            m = f"{mmx:6.1f}" if mmx is not None else "   -- "
            tagk = "speak " if kind=="speak" else "visual"
            note = ""
            if kind=="speak" and vmx is not None and mmx is not None:
                note = f"  (music {vmx-mmx:.0f}dB under voice)"
            print(f"  {tagk} {s0:6.1f}-{s1:6.1f}  voice {v}  music {m}{note}")
        print("   target: under speech music ~8-16dB below voice peaks; on visual beats music swells up\n")
    print("SPOKEN SEGMENTS (gist = is this audio worth keeping? · out = does the line complete?):")
    for i,clip,gist,last,after,mark in cut_rows:
        status = ('|X| '+after) if mark=='STRADDLE' else ('→ '+after+'…' if mark=='CONT' else '✓')
        print(f"  seg {i:02d} {clip:7} \"{gist}\"")
        print(f"         out: …{last}  {status}")
    print()
    if flags:
        print(f"⚑ {len(flags)} FLAG(S):")
        for f in flags: print("  - "+f)
    else:
        print("✓ no automated flags (still eyeball the contact sheet)")
    print()

if __name__ == "__main__":
    main()
