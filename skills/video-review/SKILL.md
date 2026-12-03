---
name: video-review
description: QA a rendered cut before you watch it. Builds a contact sheet from the render, a voice-vs-music stem table and a cutoff report against the transcript, scans the render for speech fragments, clicks, slivers and dead air, then looks and proposes fixes for bad frames, clipped lines, music over voice and flashes. The final gate of /edit and /finalcut.
---

You are running the **internal review** on a rendered cut, before the creator ever watches it. This is the verification gate that saves their time. On one film it turned a weak first version into a strong one with two targeted fixes: cutting dead pointed-at-the-ground footage and a mid-word audio clip.

This is **both** a standalone command (run it on any rendered cut, anytime) **and the mandatory last step inside `/edit` and `/finalcut`**: the same checklist, one file, two entry points, so it's never skipped before a cut reaches the creator.

## Governing principle: RE-ROUTE, don't DISCARD (don't be rigid)
This is the master rule; it outranks every check below. A flag identifies a defect and proposes the **lightest fix that PRESERVES what's good**. The review never throws material away by reflex.

**Judge PICTURE and AUDIO separately. Never let a verdict on one kill the other.**
- **Bad picture + worth-keeping audio** (the camera pointed down during a great riff): KEEP the audio, float it over B-roll with `asrc`. Don't drop the segment. This is THE save.
- **Good picture + junk audio** (wind, a Whisper hallucination, a mumble): keep the shot as `mute`/`nat` B-roll. Don't lose a beautiful frame because the sound is dead.
- **Drop a segment ONLY when BOTH the picture is unusable AND the audio isn't worth keeping.**

Before proposing to cut or replace anything for a *picture* problem, **read that clip's transcript (the helper prints each spoken segment's gist) and decide if the line earns its place.** A flag is a prompt to judge, not an order to delete. Rules here are heuristics, not laws; the rule's *purpose* (a cut that's beautiful AND keeps the creator's voice) is the master, not its letter. When unsure, ASK.

## Reporting contract: findings go to the creator, verdicts don't
This outranks the checklist too. Most misses come from **suppression, not detection**: the defect the creator later finds was already in a tool's output, and the reviewer filtered it out.
- **Never drop a finding because you judged it not worth fixing.** "Needs a re-shoot", "costs too much", "the line earns its place" are reasons to ASK, never to delete. Recommend; don't decide and report only the conclusion.
- Every surviving finding goes in exactly one tier:
  - **FIX**: objectively wrong, and the repair needs no taste call (a splice click, a clipped word when a clean source exists, a level jump at a join). Do it, and report it done with the measurement that proves it.
  - **ASK**: real, and the repair is a trade (cutting a line, cover vs replace, re-shoot, anything that changes meaning, runtime or the creator's voice). Give the measurement, the options and your recommendation in a line or two, then stop.
  - **NOTE**: real but low stakes, or there before and unchanged. Batch these so they don't eat attention an ASK needs.
- **Say what you filtered:** "24 candidates, 5 survived, here they are." The count describes the detector; the survivors describe the cut.
- **"It was already like that" is a tier, not a dismissal.** Check the previous approved render first, and compare DRY against DRY (voice stem against voice stem). A mixed render hides every defect the music covers.

## The boundary: be honest about it
The scripts **automate the scaffolding** (frame extraction, stem measurement, transcript-vs-cut comparison, scans). They do **NOT** replace judgment: "is this frame actually bad?" is still **you looking at the contact sheet**. What this buys is making that looking **systematic, fast and non-optional**. A clean duration or spec is a hint to LOOK, never a conclusion. **Measure what the viewer will experience** (the rendered file), not what the cut list intended.

## Run it
Run from the workspace folder (the one holding `render/`, `edl/`, `transcript/`). The render and stems must already exist; this reviews a finished render, it doesn't re-cut. In this order:

1. **Dialogue pass** (any cut with speech): `dialogue_audit.py`, below.
2. **Repeats and fragments** (any cut with speech): the takes pass, then `fragment_scan.py`.
3. **Glitch sweep**: `glitch_sweep.py`.
4. **Voice coverage and pauses** (any cut with speech).
5. **Contact sheet**: `review_cut.py`, then walk the checklist with your eyes.
6. **Delivered-file checks.**
7. **Report.**

```
python3 .claude/skills/video-review/review_cut.py render/<tag>.mp4
```
It infers the EDL (`edl/<tag>_edl.json`, written by `/edit`'s `assemble.py`), the stems (`render/stems/<tag>_{voice,music}.wav`), and the transcripts (`transcript/`). Needs `ffmpeg` and Pillow (`pip install pillow`). It writes `render/_review/CONTACT_<tag>.jpg` and prints the stem table, the dialogue out-points, and a FLAG list. (Pass the EDL explicitly as the 2nd argument if it lives elsewhere; `--transcript DIR` to override, `--out DIR` for the sheet, `--cols N` for its width.)

## The dialogue pass: MANDATORY on any talking-head or VO cut
```
python3 .claude/skills/video-review/dialogue_audit.py <cuts.json> <words.json> --parts <dir of rendered parts> [--fix-out cuts_fixed.json]
```
It checks, per cut: (1) the OUT clips the last word; (2) the IN lands inside a word; (3) a **mid-sentence pause** over 1.5 s between word STARTS (a stumble or a think left in the take, which reads as a bad take and even as out of sync); (4) a **blooper at the head**: the first two words recur within 4 s, i.e. a restart, so the cut should start on the second attempt; (5) with `--parts`, it transcribes the first and last 2.5 s of every rendered part and confirms the expected first and last word are actually there. The `--parts` check calls the `mlx_whisper` command, which runs on Apple Silicon Macs only.
- **Cut from WORD-level timestamps, never sentence or segment ones.** On one tutorial, segment ends put 24 of 28 cuts at or before the last word's end.
- **Whisper word END times are unreliable across pauses** (they stretch to the next word). Measure gaps start to start; when in doubt, re-transcribe the 6-8 s around the join with a large Whisper model at word level, or read the energy (recipe below).
- **Cut only in gaps.** An OUT wants 0.20 s or more of quiet before the next word (0.12 s after a sentence-final word); an IN wants 0.20 s after the previous word and never lands inside one. `--fix-out` proposes new in and out points; check them against this rule before you take them.
- **A restart in the take isn't a gap to trim, it's a first attempt to drop.** Start on the second attempt.
- **A lone word left by a pause trim is dropped, not kept.** "So… [long pause] I'd try this yourself" becomes a stray "So" and a jump cut. Start on the full sentence.
- **A mid-word stumble on camera** ("t- try"): cutting the sound also cuts the picture, and the skip shows. Offer three options: leave it, cut it under a short cutaway that shows what's being talked about, or cut it with a punch-in.
- Pauses and bloopers are jump cuts on a static talking head; cut them, and accept the jump. Cover with a cutaway if one is already scheduled there.
- **A replaced or re-recorded line matches its neighbours' speech level**, measured on the speech itself (the loud 5% of 10 ms frames), not the average of the slot. Otherwise soft consonants sink under the music and words sound broken.
- **No clip under 0.5 s.** A sliver that short reads as a flash; merge it into a neighbour.
- **A flag is a defect until the fix is rendered and re-heard.** Never dismiss one with "Whisper heard the word": Whisper drops sub-word fragments, so a clipped "ver-" can read clean.
- **Never report "fixed" without the head and tail transcription of the rendered part.** The log records what finished; only the audio says what's there.

**Energy at a cut (the check Whisper can't do).** For any cut you doubt, read the source's loudness 40 ms either side of the edge:
```
ffmpeg -v error -ss <edge-0.04> -t 0.04 -i <source> -af volumedetect -f null - 2>&1 | grep mean_volume
ffmpeg -v error -ss <edge>      -t 0.04 -i <source> -af volumedetect -f null - 2>&1 | grep mean_volume
```
On a lav mic or VO, where silence sits far down near -80 dB, louder than about -40 dB on BOTH sides is a cut word until a closer look proves a pause. Field clips with room noise around -40 need about -24. The energy outranks Whisper's timings.

**Rebuilt a cut? Diff its words.** Transcribe the new render and the previously approved one at word level and diff the text. Every insert or delete that isn't spelling jitter is a regression or a line you put back by accident. When the creator hears a repeat, the diff also tells you whether it's in the take itself.

## Takes pass: repeats and fragments
These live only in the rendered file, so the cut list can't show them.
- **Repeated takes.** People restart lines mid-take; if the window opens before the restart, both attempts play. Transcribe the render at word level and look for any run of 3 or more words that recurs within 45 s. **Remove the abandoned attempt** (from its first word to the restart), don't just trim the head.
- **The scan shortlists; an isolated re-transcription decides.** Cut 30 s around each hit (`ffmpeg -ss T -t 30 -i render.mp4 -vn hit.wav`), transcribe that alone, and cut only if the repeat survives. Long-file transcripts invent repeats and fake dead air, and parallel phrasing or a self-correction isn't a restart. Read what's said before cutting.
- **Speech fragments:**
  ```
  python3 .claude/skills/video-review/fragment_scan.py render/<tag>.mp4
  ```
  Lists every short voiced run (0.35 s or less) alone between silences: the next line's first syllable leaking past an out-point, a lip smack before an in-point, a word stranded by a pause cut. For each, transcribe a 5 s window alone and find where it came from in the source. **A loud cut edge is a clipped word until the source transcript proves otherwise.**
- **Dead air: measure, never read it off a transcript** (Whisper runs words together across real pauses). Use the speech band, so breaths and hum don't count as talk (recipe in the next section).

## Glitch sweep
```
python3 .claude/skills/video-review/glitch_sweep.py render/<tag>.mp4
```
The defect it hunts: about half a second of something wrong at a cut. Needs numpy. Four checks:
- **Room-tone dropouts.** A gap where the background sound goes to digital silence reads as the room vanishing. Fill it with room tone taken from the quietest steady stretch of the same clip, level-matched, with short crossfades. Never start a fill on the decaying tail of the last word.
- **Visual slivers.** A few frames of the wrong shot between two cuts. Real only when the frames either side match each other and not the middle; scrolling screens and moving graphics fire falsely.
- **Push overshoot.** A screen move that runs past its content and holds a near-empty frame before the cut. Fix by holding the last frame that has content.
- **Clicks.** A real splice click is far steeper than the sound around it; plosives aren't clicks.
It caches the audio as `_gs_48k_<key>.wav` beside the render. Delete it when you're done.

## Voice coverage and pauses
Both measured on the **voice stem**, never the mix.
- **Voice-free stretches.** `ffmpeg -i render/stems/<tag>_voice.wav -af silencedetect=n=-42dB:d=3 -f null - 2>&1 | grep silence_` lists every run of 3 s or more with no voice. On a narrated or screen-driven video each one is an ASK with a proposed fill: run an existing line across it, trim the idle hold, or a new line to record. (A visual montage under music is the exception; say so.)
- **Pause length.** `ffmpeg -i render/stems/<tag>_voice.wav -af "highpass=f=300,lowpass=f=3400,silencedetect=n=-40dB:d=0.5" -f null - 2>&1 | grep silence_` lists every pause over 0.5 s. A good default is to tighten pauses inside speech to about 0.3 s, as long as both cut edges sit in real quiet. Report the total silence before and after. How much breathing room is a style call; once the creator says, it goes in **My style**.
- **Never strand a word while tightening.** Leave no piece under about 0.8 s; keep that pause instead. A camera shot that loses a pause gets split there, so each half stays in sync.
- **Silent face.** Every return to the talking head should start on the words: flag a silent face over 0.25 s before the first word, or a silent tail over 0.4 s before a cut away.

## The contact-sheet checklist
1. **Junk-frame scan (YOUR EYES).** Open `CONTACT_<tag>.jpg`: one frame per segment, sampled from the actual render, labelled `idx clip mode / off +dur`. Hunt for:
   - **black or heavily backlit** frames (a dark subject against a bright window): swap the clip or in-point.
   - **blown-out** sky or highlights: pick a better in-point or another clip (never re-grade the creator's footage).
   - **dead "pointed at the ground or ceiling" footage**, the camera not actually on anything. Check the segment's gist FIRST. If the audio is worth keeping, **float it over beauty with `asrc`**. Only if the audio is also throwaway do you drop it.
   - **tilted or obviously off** frames. Shake can't be seen in a still; flag the segment for a playback pass, don't claim it's smooth.
   One frame can lie. **Re-sample any suspect shot at 25, 55 and 90% of its length** before reporting (`ffmpeg -ss T -i render.mp4 -frames:v 1 f.jpg`, seek before `-i` for single frames). Then propose a specific replacement clip and in-point, or an `asrc` float over named B-roll.
2. **Premature-cutoff check.** The script flags `CUTOFF` (the out splits a word) and `CUT?` (the sentence continues right after). For every flag, decide if the line **completes**. Never end a cut mid-sentence or before the punchline. Fix by extending `dur` to the natural end or moving the out. A trailing complete thought ("…yeah", a finished question) is fine.
3. **Mix-balance check.** The stem table shows voice vs music max dB at every dialogue cluster and a few visual beats. Under speech, music sits **about 8-16 dB below the voice peaks**; on visual beats, music **swells up**. A `MIX` flag means music within 3 dB of the voice (usually a *quiet* source the music drowns, so **raise that beat's `vg`** before ducking the music deeper). A `CLIP` flag means the voice is hitting the limiter: pull that beat's `vg` down. Also listen for **dips or jumps in the music at shot boundaries**: the bed should only change level where the voice comes in or goes out. Tune by levels, then the creator confirms by ear.
4. **Vertical and text safe-area check** (9:16 Reels and any burned-in text). Is the **subject still framed** (heads not cropped)? Does any text **collide, stack, or sit outside the safe margins**? Reels open on the subject in the first 1-2 s.
5. **Cut sanity.** A `FLASH` flag is a sub-1 s segment (subliminal) unless intended. A `SILENT-FLOAT` flag is a segment with `asrc` but `mode:"mute"`; floats must be `voice` mode (`assemble.py` promotes them, so this means the EDL was edited by hand after render). Also watch for **hard audio slams** (a loud beat cutting to silence with no trail) and **same-clip back-to-back jump cuts** that can double a spoken line through the 0.30 s trail (set `"trail": 0.0` on that shot and its same-clip neighbours).
6. **On-screen text and graphics.** Nothing should be on screen for a blink: a title, label or card gone in under a second, or arriving in the last second of its shot, is a FIX (start it earlier or cut it). Text that repeats what the voice is saying usually goes. If you overlay a graphic with ffmpeg, reset its timestamps (`setpts=PTS-STARTPTS`) and compare a composited frame against the bare one: a wrong seek makes `overlay` silently output the base video unchanged. Check every on-screen document, map or chat for private details (a home address, current location, private dates).
7. **Long unchanged picture.** Any stretch where the frame barely changes for a long time (a static talking head, a frozen graphic) is a NOTE tied to what's said over it. A common default is about 8 s; the creator's number goes in **My style**.
8. **Censor check (when a clean, advertiser-friendly upload is claimed).** Verify the ARTIFACT, and **MEASURE the word-window dB. Don't rely on transcribing.**
   - **The mute must actually be silence.** `ffmpeg volume=0:enable='between(t,…)'` can leave an audible remnant. The reliable mute is zeroing the samples in Python (read the voice WAV with the `wave` module and numpy, set `data[int(L*sr):int(R*sr)] = 0`, write it back): true silence around -91 dB.
   - **Transcribing to verify gives FALSE POSITIVES.** Whisper *hallucinates* the censored word over the silence from context. Confirm with `volumedetect` on the **tight word window** of `render/stems/<tag>_voice.wav` (and the `.m4a` Final Cut plays). Take the word's exact span from the word-level transcript; a wider window catches loud neighbours.
   - **Censor depth is the creator's call.** Bulletproof silence is advertiser logic; a half-heard curse is often the joke. PRESENT the choice (full clean vs comedic partial) and let them pick, and don't trim the funny tail chasing runtime.

## Delivered-file checks
- **Video length equals audio length** on every file you hand over: `ffprobe -v error -show_entries stream=codec_type,duration -of csv=p=0 render/<tag>.mp4`. A mismatch freezes the picture or cuts the sound at the end.
- **Any file Final Cut will open starts at time zero:** `ffprobe -v error -show_entries format=start_time -of csv=p=0 <file>` reads 0. A late start flashes black at that clip's head. (`/finalcut`'s script checks its own files.)
- **Lip sync on separately recorded audio:** line up the separate audio's waveform against the camera's own scratch audio, never by watching lips in a still. Re-cut only the shots that are off; leave the ones that pass alone.

## Report back
PASS, or the tiered list (FIX / ASK / NOTE): `timestamp → symptom → likely cause → proposed fix`, with candidate counts per scan. **Propose, don't silently rewrite** the cut. Apply fixes only on the creator's go (or obvious mechanical FIXes you call out). After a fix, re-render and review the changed part again before calling it done.

## Where it sits
- **Inside `/edit`:** the render step ends by running this before the cut is shown. A render isn't "done" until it has passed the review.
- **Inside `/finalcut`:** the cut should have passed this before conforming; re-run it on any derived Reel (the vertical crop and any text are exactly what check 4 exists for).
- **Standalone:** run it anytime, or after any manual tweak to a cut.
- **Not this skill:** creative cut decisions (`/edit`), music or structure *variants* (don't muddy review with exploration), copy and thumbnails (`/distribute`, `/thumbnail`).

## Housekeeping
- Review artifacts go in `render/_review/` (contact sheet plus extracted frames). Safe to overwrite per render; not a deliverable.
- **Any scratch file keyed by name, not content, is a stale cache waiting to happen.** Clear per-render scratch files between renders, or a re-run analyses the old audio.
- **Process hygiene:** every `-loop 1` still gets `-t` and the output `-shortest`; a background render that goes quiet gets `ps aux | grep ffmpeg` before any status is reported (one unbounded still cost 30 minutes). A VO longer than its segment is silently clipped by `-t`: concatenate the picture ranges first, then lay the VO.
- LIVING DOC: when the review misses something that later bites, or catches a new class of defect, add the check here so it's never relearned.

## My style
When the creator corrects a review call (a pause they like longer, a cut they'd keep, a threshold that's too strict), write it here as one line, and follow it over the defaults above.
