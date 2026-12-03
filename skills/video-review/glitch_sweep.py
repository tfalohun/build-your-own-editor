#!/usr/bin/env python3
"""glitch_sweep: micro-glitch checks that only the RENDERED FILE can answer.

The defect it hunts: about half a second of something wrong at a cut, in the picture,
the sound, or both. Needs ffmpeg, ffprobe and numpy.

  python3 .claude/skills/video-review/glitch_sweep.py render/<tag>.mp4 [--floor -65] [--sliver 0.85]

Four checks, each with the false-positive trap that makes the naive version useless:

1. ROOM-TONE DROPOUTS. A noise floor that's too quiet reads as the room vanishing.
   Measure BROADBAND level, never speech-band (a pink-noise floor has almost no
   300-3400 Hz energy). Don't estimate room tone from "quiet frames": word decay
   contaminates them. Use the median of SUSTAINED quiet runs.

2. VISUAL SLIVERS. Two cuts close together. A real inserted sliver has the frames
   either side matching each other and NOT the middle (A~C high, A~B and B~C low).
   Scrolling documents, animating graphics and video calls fire the same detector
   and aren't defects. The A/B/C test is what separates them.

3. PUSH OVERSHOOT. A screen or document move that runs past its own content and
   holds a near-empty frame before the cut.

4. CLICKS. Every loud low-frequency peak (plosives, a knock) has a big sample step.
   Compare each candidate to the LOCAL 99.9th-percentile slope; a real splice click
   is several times steeper.

It caches the render's audio as _gs_48k_<key>.wav next to the render (keyed on the
file's path, size and time, so a re-render is never read stale). Safe to delete.
"""
import argparse, hashlib, json, os, subprocess, sys, wave
import numpy as np

def probe_fps(src):
    r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0",
        "-show_entries","stream=r_frame_rate","-of","default=nw=1:nk=1",src],
        capture_output=True, text=True).stdout.strip()
    n,d = r.split("/"); return float(n)/float(d)

def vsignal(src, W=160, H=88):
    """Per-frame mean-abs-diff and a 4x4 block signature. H,W must divide by 4."""
    p = subprocess.Popen(["ffmpeg","-v","error","-i",src,"-vf",
        f"scale={W}:{H},format=gray","-f","rawvideo","-"], stdout=subprocess.PIPE)
    fs = W*H; prev=None; diffs=[]; sigs=[]
    while True:
        b = p.stdout.read(fs)
        if len(b) < fs: break
        f = np.frombuffer(b,dtype=np.uint8).reshape(H,W).astype(np.float32)
        sigs.append(f.reshape(4,H//4,4,W//4).mean(axis=(1,3)).ravel())
        diffs.append(0.0 if prev is None else float(np.abs(f-prev).mean()))
        prev = f
    p.stdout.close(); p.wait()
    return np.array(diffs), np.array(sigs)

def envelopes(src, sp):
    # keyed on the render's path + mtime + size, so a re-render in the same folder never reuses stale audio
    st = os.stat(src)
    key = hashlib.md5(f"{os.path.abspath(src)}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:10]
    wav = os.path.join(sp,f"_gs_48k_{key}.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg","-y","-v","error","-i",src,"-vn","-ac","1",
                        "-ar","48000","-c:a","pcm_s16le",wav],check=True)
    w=wave.open(wav); sr=w.getframerate()
    x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.
    w.close()
    hop=int(0.01*sr); n=len(x)//hop
    bb=20*np.log10(np.sqrt((x[:n*hop].reshape(-1,hop)**2).mean(axis=1))+1e-12)
    return x, sr, bb

def runs_of(mask, minlen):
    out=[]; s=None
    for i,v in enumerate(mask):
        if v and s is None: s=i
        elif not v and s is not None:
            out.append((s,i)); s=None
    if s is not None: out.append((s,len(mask)))
    return [(a,b) for a,b in out if b-a>=minlen]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("render"); ap.add_argument("--floor", type=float, default=-65.0)
    ap.add_argument("--sliver", type=float, default=0.85)
    a=ap.parse_args()
    src=a.render; sp=os.path.dirname(os.path.abspath(src)) or "."
    fps=probe_fps(src)
    fmt=lambda t:f"{int(t//60)}:{t%60:06.3f}"

    x,sr,bb = envelopes(src,sp)

    # ---- 1. room-tone dropouts -------------------------------------------------
    sus=runs_of((bb>a.floor)&(bb<-46), 30)
    room=float(np.median([bb[s:e].mean() for s,e in sus])) if sus else -52.0
    holes=runs_of(bb<=a.floor, 20)
    tot=sum(e-s for s,e in holes)*0.01
    print(f"\n=== 1. ROOM-TONE DROPOUTS ===")
    print(f"  sustained room tone {room:+.1f} dBFS")
    if holes:
        fl=float(np.median([bb[s:e].mean() for s,e in holes]))
        print(f"  {len(holes)} holes, {tot:.1f}s ({100*tot/(len(bb)*0.01):.1f}% of cut), "
              f"floor {fl:+.1f} dBFS  -> {room-fl:+.1f} dB below room tone")
        if room-fl > 8:
            print(f"  ^ DEFECT: the room audibly vanishes. Fill at {room:+.1f} dBFS with "
                  f"donor tone and 40 ms crossfades.")
            print(f"    GUARD every fill start past any live decay (level > -60 dBFS) or you "
                  f"clip the last word's tail.")
        for s,e in sorted(holes,key=lambda r:r[0]-r[1])[:8]:
            print(f"      {fmt(s*0.01)}  {(e-s)*0.01:5.2f}s")
    else:
        print("  none")

    # ---- 2/3. visual --------------------------------------------------------
    diff,sig = vsignal(src)
    thr=max(6.0,float(np.percentile(diff,99.0)))
    cuts=[]
    for i in range(1,len(diff)):
        if diff[i]>thr and (not cuts or i-cuts[-1]>2): cuts.append(i)
    cos=lambda p,q: float(p@q/(np.linalg.norm(p)*np.linalg.norm(q)+1e-9))
    print(f"\n=== 2. VISUAL SLIVERS ({len(cuts)} cuts, threshold {thr:.1f}) ===")
    maxf=int(a.sliver*fps); found=0
    for k in range(len(cuts)-1):
        p,q = cuts[k],cuts[k+1]; n=q-p
        if not (1<=n<=maxf): continue
        A,B,C = sig[max(p-4,0)], sig[p+n//2], sig[min(q+4,len(sig)-1)]
        ac,ab,bc = cos(A,C),cos(A,B),cos(B,C)
        if ac>0.985 and ab<0.975 and bc<0.975:
            found+=1
            print(f"  {fmt(p/fps)}  {n}f {n/fps:.3f}s  INSERTED SLIVER "
                  f"(A~C {ac:.3f}, A~B {ab:.3f}, B~C {bc:.3f})")
    if not found: print("  none (short intervals all tested as within-shot motion)")

    print(f"\n=== 3. PUSH OVERSHOOT (shot ends on a near-empty frame) ===")
    bounds=[0]+cuts+[len(diff)-1]; hits=0
    for k in range(len(bounds)-1):
        s_,e_=bounds[k],bounds[k+1]
        if (e_-s_)/fps < 0.8: continue
        # content density = fraction of the signature that is mid-grey, tail vs body
        tail=sig[max(e_-int(0.25*fps),s_):e_]
        body=sig[s_:max(e_-int(0.5*fps),s_+1)]
        if not len(tail) or not len(body): continue
        cd=lambda S: float(((S>40)&(S<200)).mean())
        if cd(body)>0.12 and cd(tail)<0.35*cd(body):
            hits+=1
            print(f"  {fmt(s_/fps)}-{fmt(e_/fps)}  content {100*cd(body):.0f}% -> "
                  f"{100*cd(tail):.0f}% in the last 0.25s  -> holds an empty frame before the cut")
    if not hits: print("  none")

    # ---- 4. clicks ------------------------------------------------------------
    d1=np.abs(np.diff(x)); print(f"\n=== 4. SPLICE CLICKS ===")
    cand=np.where(d1>max(float(np.percentile(d1,99.999)),0.25))[0]
    real=[]
    for i in cand:
        t=i/sr
        if real and t-real[-1][0]<0.25: continue
        lo,hi=max(i-int(0.05*sr),0),min(i+int(0.05*sr),len(d1))
        localp=float(np.percentile(d1[lo:hi],99.9))
        ratio=d1[i]/max(localp,1e-9)
        if ratio>3.0: real.append((t,ratio))
    if real:
        for t,r in real[:15]: print(f"  {fmt(t)}  step is {r:.1f}x the local slope -> real click")
    else:
        print(f"  none ({len(cand)} candidates, all within the local slope -> plosives, not splices)")
    print()

if __name__=="__main__":
    main()
