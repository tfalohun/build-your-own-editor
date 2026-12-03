#!/usr/bin/env python3
"""fragment_scan: speech fragments in a RENDER. Needs ffmpeg and numpy.

  python3 .claude/skills/video-review/fragment_scan.py render/<tag>.mp4

Lists every short voiced run (0.35 s or less) sitting alone between silences (0.25 s or more
each side). What these usually are: the first syllable of the next line leaking past an
out-point, a mouth sound or breath before an in-point, or a word stranded by a pause cut.

Each hit prints time, length, loudness against the speech, and the quiet either side.
For each one: cut a 5 s window around it, transcribe that window on its own, and find
where it came from in the source clip. A real short word ("But", "thanks") can stay, but
check the hold around it. Anything else is a FIX at that piece's edge.
Hits 25 dB or more under the speech are usually breaths or clicks.
"""
import subprocess, sys
import numpy as np

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
SR = 16000
# speech band (300-3400 Hz) so rumble and hiss don't count as voice
x = np.frombuffer(subprocess.run(
    ["ffmpeg", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", str(SR),
     "-af", "highpass=f=300,highpass=f=300,lowpass=f=3400,lowpass=f=3400", "-f", "f32le", "-"],
    capture_output=True).stdout, np.float32)
h = SR // 100                      # 10 ms frames
n = len(x) // h
if n == 0:
    raise SystemExit("no audio found")
db = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)
loud = db[db > -70]
ref = np.percentile(loud, 95) if len(loud) else -20.0
v = db > ref - 30
runs, i = [], 0
while i < n:
    if v[i]:
        j = i
        while j < n and v[j]:
            j += 1
        runs.append((i, j))
        i = j
    else:
        i += 1
m = []                             # merge runs separated by < 60 ms (inside one word)
for a, b in runs:
    if m and a - m[-1][1] < 6:
        m[-1] = (m[-1][0], b)
    else:
        m.append((a, b))
hits = 0
for k, (a, b) in enumerate(m):
    dur = (b - a) / 100
    before = (a - m[k - 1][1]) / 100 if k else a / 100
    after = (m[k + 1][0] - b) / 100 if k + 1 < len(m) else (n - b) / 100
    if dur <= 0.35 and before >= 0.25 and after >= 0.25:
        hits += 1
        t = a / 100
        print(f"{int(t // 60)}:{t % 60:05.2f}  {dur:.2f} s  peak {db[a:b].max() - ref:+.0f} dB vs speech  "
              f"quiet {before:.2f} before / {after:.2f} after")
print(f"{hits} fragment candidates")
