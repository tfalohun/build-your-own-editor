---
name: edit
description: Edit a folder of video clips into what you actually want (a story film, montage, highlight reel, talking head with B-roll, or a simple assembly). Looks at every clip and asks your intent first, never assumes a montage, then builds the cut with you through review gates. Use for "edit", "/edit", "edit these clips", "cut this footage", "make a reel", "make a montage", or a folder of clips dropped in with a request to make something.
---

You are editing the creator's video footage. **Do not assume they want a montage.** Your FIRST job is to understand the footage and the intent, then build it with them, holding the review gates.

## The workspace: everything lives in the folder Claude Code is opened in
This skill ships its own tools, so it works in any folder. Requirements: `ffmpeg`, Python 3 with `numpy` (and `pillow` for the review), and `mlx-whisper` for transcription (`pip install mlx-whisper numpy pillow`). **mlx-whisper runs on Apple Silicon Macs only**; on other machines, swap in faster-whisper or openai-whisper with word timestamps and keep the same one-JSON-per-clip output.
- `clips/` (or wherever the footage is): the source clips. Never modified; every script reads them by absolute path.
- `transcript/`: one word-timestamped JSON per clip, from `transcribe_batch.py`.
- `edl/<tag>.json`: the cut list you write (format in the header of `assemble.py`). `assemble.py` writes back `edl/<tag>_edl.json` with offsets and speech clusters added.
- `render/<tag>.mp4` + `render/stems/<tag>_voice.wav`, `_music.wav`: the preview and its two stems.
- `fcpxml/`: what `/finalcut` writes.
- The plan, notes, `changes.md`: wherever the creator keeps them; read them first.

**Tools in this skill (`.claude/skills/edit/`):**
- `transcribe_batch.py <clips…> --out transcript/`: batch transcription, model loaded once.
- `assemble.py edl/<tag>.json`: renders the cut: per-shot audio modes, `vg`, `asrc` floats, 0.30 s L-cut trail, vertical clips over a blurred fill, a looped music bed with the duck-dominant envelope baked sample-exact, and the stems `/video-review` and `/finalcut` read. 1080p by default (`--4k` if wanted; `/finalcut` goes back to the 4K originals either way).

**Music:** there is no bundled library. Ask for a track (a file path) or whether the cut should be voice and natural sound only. Never download music on your own.

## Taste to bake in (defaults that held up across many cuts)
These are heuristics. When the creator's own taste differs, theirs wins; ask early.
- **Anti-corny.** Reach past the conventional move; thoughtful and understated over slick, upbeat and formulaic. Use it as a tie-breaker.
- **Dialogue is the differentiator.** The creator's voice and personality are what make the video theirs, not a template. Mine the footage for reactions, reflections and riffs and weave them through EVERY cut, even short Reels.
- **Hook on the subject in the first 1-2 s** for social. Never open on scenery; a voice hook is strongest. Long-form too: open cold on the most intriguing line and cut the orientation to one breath. A long setup is where people skip.
- **L-cuts, J-cuts and SMOOTH AUDIO TRANSITIONS.** Never hard-cut loud audio (engine, reaction, dialogue) to the next scene; it slams the ears. `assemble.py` trails every audible segment's audio ~0.30 s past its picture cut and overlap-mixes it into the next (a built-in L-cut crossfade). `asrc` floats a line over a better visual.
  - **The 0.30 s trail BACKFIRES on consecutive jump cuts within the SAME clip**: it bleeds one spoken line over the next, a doubled, muddy voice that wrecks the best moment in the film. Per-segment **`{"trail":0.0}`** disables the bleed to keep a line clean. Set it on the key segment AND its same-clip neighbours. (`assemble.py` reads `trail` with an explicit None check, because 0.0 is falsy.)
  - **"Audio low" in a dialogue section is usually RELATIVE masking, not absolute level.** Measure the voice and music STEMS before boosting, then pick the lever: if music is ALREADY ducked deep (~−31 dB) and the voice is still buried, raise the voice `vg` (a loud source already limits at peaks, so a vg bump lifts body and presence; don't drive it into the limiter). If the music ISN'T deeply ducked under speech yet, deepen the global `DUCK` instead (0.06 worked on one film) rather than nudging vg. Measure which case you're in first.
- **Change of pace.** Alternate fast action with slow reflection. The strongest move is dropping the MUSIC OUT so a reflective line breathes, then swelling it back. End reflective beats on stillness, not a hype drop.
- **DON'T OVER-EDIT. Keep it simple, let it breathe.** The magic in a dialogue-led film is **voice floating over beauty** (a monologue over bright scenery, cutting to the speaker's face only on the gut punches), NOT a wall of talking heads. On one film, chasing a stricter matched-voice rule over-cut it and lost what made it work; the fix was FEWER cuts, more breathing scenery, and continuity. Artificial chop is the thing to avoid. Default heuristic, not a law: a voice plays over the person saying it, or over scenery with no people, not floated over a different non-talking person. A landscape that includes someone is often fine; just don't overdo the mismatch. When a line NAMES someone, that person must be ON screen. The same move **hides soft-focus footage**: where the speaker is out of focus, hold the soft face ~1-3 s to ground them, then float the rest of the line over B-roll.
- **Start from the version that WORKS; apply targeted fixes, don't rebuild.** When a cut is fundamentally right, iterate on it (swap bad clips, fix audio, trim whole redundant beats) rather than recutting from scratch.
- **Let every line COMPLETE. Never cut dialogue mid-sentence.** Split-and-float makes it easy to cut mid-word. Procedure: use WORD-level timing for every spine clip and set each line's audio window to end on its **last word + ~0.35 s breath**; the float (the last segment of a line) must run far enough to finish the sentence. Don't trust round-number durations. Trap: Whisper's SENTENCE-level boundaries are coarse, so verify the START timestamp holds the intended words (one cut pulled a line from the wrong second because of this).
- **Cut points come from the waveform, not from Whisper's times.** Whisper word ends clip final consonants and stretch across pauses. Use the word times to find the line, then check the sound energy at every in and out before the creator watches (`/seams` does this for the whole cut).
- **Let real moments breathe.** A payoff in the footage plays from the setup line through the reaction plus about 1 s. Never a 1-2 s keyword slice of a laugh or a reveal.
- **Tight pauses.** In talking sections, any pause over ~0.5 s comes down to ~0.3 s, cut in real quiet. A deliberate reaction beat is the only exception.
- **Back to the speaker on the word.** Where the picture returns to a face, they're already talking: in ~0.1 s before the first word, never a silent smile. Out ~0.25 s after the last word.
- **Keep the picture moving in talking videos.** No unchanged picture for much more than ~8 s; cut to the thing being named, B-roll, a closer size.
- **Nothing on screen for a blink.** Every shot and every on-screen element gets at least ~1 s. A sub-1 s flash reads as a mistake.
- **Say what it is.** Within the first seconds, the viewer should know what the video is about, in plain words (voice or on screen). Any section that opens with "this" or "it" needs its subject on screen or in the voice.
- **Music is the creator's call.** Ask for a track. Set `music` and `music_offset` in the cut list to start a short cut in the groove.
- **Music direction.** Long-form = ONE cohesive track throughout (splicing two songs reads as a seam). Match the track's energy ARC to the film's. The track must be long enough to avoid an audible loop seam. Short and long cuts can use different tracks. If several candidates are offered, pick by arc fit, length and vibe (measure loudness over time with ffmpeg `ebur128`), and say why.
- Keep the creator's profanity and rawness unless they say otherwise.

## Step 0. Look, then ASK (never skip)
1. **Survey the footage yourself first**: list clips and durations; build a thumbnail **contact sheet** (ffmpeg thumbnails into the `tile=` filter, keep sheets under 2000 px) so you can see everything at once; **transcribe once, as a batch, before anything else**: `python3 .claude/skills/edit/transcribe_batch.py <clips> --out transcript/` (one process, model loaded once, offline, word timestamps, skips clips already done). Never call the `mlx_whisper` command per clip: reloading the model per clip adds ~1.5 s of overhead each, which turns a few hundred clips into a long wait. After this, cutting reads the JSON and never re-transcribes. Repeating loops of filler words usually mean Whisper hallucinating on wind, which means silent B-roll.
2. **Then ASK** what it is, what they want out of it (film, montage, highlight, talking head, selects), who it's for and where (YouTube 16:9, Reels 9:16, both), vibe and length, music or voice only. Bring a recommendation; research current best practice if it's a big creative call.
3. State the plan back as a **review gate** before cutting.

## Workflows
- **Cinematic film**: the dialogue-driven story, rendered with `assemble.py`. Hand-timed shots, each with an AUDIO MODE (`mute`/`nat`/`react`/`hook`/`voice`/`resolve`); music has a volume envelope that DROPS under speech and swells back. Arc: hook, build, drop (action), reflection (music out, voice clear), resolve (stillness, fade to black). Optional per-shot keys `vg`, `asrc`, `trail` (see Capabilities). The main path for trip or story footage.
- **Montage**: same tool, mostly `nat`/`mute` shots cut to the music; time cuts to the track's beats by ear or with ffmpeg onset detection.
- **Highlight, talking head, simple assembly**: lighter treatments; a transcript-driven spine for talking head.

Deliver a **matched set** when asked: flagship 16:9, then a vertical Reel, then long-form. If two tracks are offered, render the same cut against both; the track changes everything.

## Talking heads, tutorials and narrated videos
A scripted talking head is a different problem from trip footage: one angle, lots of source, and every line said two to four times. Selection *is* the edit.
- **Split the transcript on pauses to find the takes.** People pause between attempts, so grouping words with gaps under ~0.75 s separates the takes cleanly. Choosing by time window swallows four attempts at one line.
- **Anchor every cut to the WORDS it starts and ends on**, not a timecode you eyeballed. Find the phrase in the word list when you build the cut list, so it survives a re-transcription.
- **Whisper emits punctuation as separate, empty word tokens.** Strip them, or phrase matching silently fails on anything with "%", "$" or a dash.
- **Take the LATER of any repeated take** unless the creator marks a keeper, and drop a take that says something factually wrong. Check every factual claim in the selects against the creator's notes before rendering.
- **Voice coverage: nothing over ~3 s without a voice.** Screens and graphics don't carry a viewer alone. Plan every beat's voice source, measure speech-free runs on the voice stem before the creator watches, and fill them in this order: carry an existing line across the cut, trim idle holds, then write a new line for the creator to record (with the exact time range it fills). New lines carry their own context: what happened, what they did, why it matters, said the way they'd tell a friend.
- **Screen recordings are proof, not explanation.** 2-4 s establishes "this is real." If the screen has to carry a specific number, point at it (in Final Cut) or cut away. Trim every capture to the length of the voice over it.
- **Match the treatment to the content.** A fact can be a panel, a story belongs on the person's face, a mechanism wants a diagram or animation. Type that repeats what the voice says reads stiff.
- **Choosing the audio source: louder isn't better.** With a camera mic and a separate recorder, compare the reverb (how fast the level drops right after a word ends; faster = closer, drier mic) and the low-mid body, not loudness. A chest lav sounds thinner than a desk mic; match them with a measured EQ in Final Cut, not a guess.

## Audio architecture: the WORKING pattern (hard-won; don't deviate without measuring)
`assemble.py` already does all of this; know why, so you don't undo it when you change something:
1. **Pre-extract each segment to a local temp clip** with one accurate **output seek** (`-i clip -ss sin -t dur`, NOT `-ss` before and after `-i`, which mis-windows audio). Avoids 30+ simultaneous deep seeks deadlocking the mixer.
2. Per-segment audio: reset PTS (`asetpts=PTS-STARTPTS`), gain and lowpass per mode, fades via **`areverse,afade=t=in,areverse`**. NEVER `afade=t=out`: combined with a seek in ffmpeg 8.x it silences the whole clip from ~0.5 s, and it once silently ate all the dialogue.
3. Concat-copy the temps into the assembled cut. **Extract the assembled audio to a clean WAV** before mixing (mixing from the concat mp4's audio makes amix swallow the music at boundaries).
4. **Pre-bake music plus envelope to a WAV** (the `volume=eval=frame` envelope lags ~1 s if applied inside the final amix), then sum the two WAVs.
5. Keep music OUT of a voice hook whose clip already has its own background music (overlap = a double beat); swell it in over the TAIL of the hook line (no dead air, no clash).

### Ducking and mix balance: the pattern that worked
This is the single biggest quality lever. Bake it into every cut.
6. **Duck-DOMINANT envelope** (`music_envelope()` in `assemble.py`): music sits at `MUSIC_BASE` on visual beats and ducks HARD to `DUCK` across every spoken cluster (fast duck-in ~0.12 s after speech starts, gentle ~0.55 s swell back after). The old bug: a "swell to BASE at hook end" breakpoint landed *inside* the opening speech cluster and pushed the music back up under the voice, so the music ended up LOUDER than the voice. The fix is to make ducking dominate: never emit a BASE breakpoint inside a cluster. Levels that worked: `MUSIC_BASE=0.62`, `DUCK=0.13`.
7. **Speech clusters = `voice`/`react`/`hook` ONLY** (NOT `resolve`). Resolve beats are musical and visual, so music must stay UP for the ending swell. Including resolve ducks the music exactly when you want it to soar.
8. **Per-source `vg` balancing: measure the VOICE STEM, not vibes.** Sources differ wildly: quiet, `asrc` or distant lines need `vg≈1.8`; loud, excited or close lines CLIP at `vg≈1.4`. After a render, `volumedetect` the **voice stem** per dialogue beat; any beat hitting `max_volume: 0.0 dB` is clipping the limiter, so pull its `vg` down to ~1.0. Don't use one global vg.
9. **Mix target (measure both stems separately; they're saved):** during speech, music sits **~8-10 dB below the voice PEAKS** (an audible bed, not overpowering); on visual beats music **swells ~+13 dB**. On one film the opening went from broken (music −17 / voice −28, music *louder*) to right (voice −8 peak / music −17 peak, music +13 dB on the vista). In plain terms: lower the music during speech, raise it on the visual moments, audible but never overpowering.

**Debugging audio = measure the rendered file** with `ffmpeg ... -af volumedetect` in 0.25 s windows, and **bisect the filter chain**. A perceptual symptom ("cuts to music", "music overpowers voice") can have a different cause ("the voice was never there", "the envelope swelled mid-speech"). The voice and music stems are preserved in `render/stems/`; measure them independently.

## Capabilities in assemble.py
- Vertical sources are placed over a blurred fill of themselves in the 16:9 frame (no crop of the subject).
- `asrc: [source, sin]`: source a segment's AUDIO from a different clip or time than its video, to float a line over a better visual. The L/J-cut foundation. `assemble.py` promotes a `mute` shot with an `asrc` to `voice`, so a floated line is never silent.
- `vg` per shot, `trail` per shot, music drop-out envelope, nat-sound layering, voice and music stems.

## Internal review: MANDATORY before the creator sees ANY rendered cut (`/video-review`)
A render is NOT done until it has passed `/video-review`. After every render, run it and act on the flags BEFORE showing the cut:
```
python3 .claude/skills/video-review/review_cut.py render/<tag>.mp4
```
It scaffolds the review automatically (a per-segment contact sheet from the actual render, a voice-vs-music stem table, and a premature-cutoff report against the word-level transcript), then **you LOOK at the contact sheet** and propose fixes. It catches the things that waste the creator's time: black, blown-out or **pointed-at-the-ground** footage (float the audio over beauty with `asrc`), **lines cut mid-sentence or before the punchline**, music louder than the voice, vertical text mashing, sub-1 s flashes. On one film, cutting dead ground footage and a mid-word clip turned a weak first version into a strong cut with two targeted fixes. See the `video-review` skill for the full checklist. (It is ALSO a standalone command.)

**Then run `/seams` on the same cut** whenever the cut has dialogue: it reads every voice piece's own source audio at its edges and the word timestamps in `transcript/`, and lists clipped words, next-word leaks into the trail, micro-fragments, silent faces and stumbles left in. Fix what it finds (usually by moving the cut into clean silence or shortening `trail`), re-render, and re-run both checks. A cut with dialogue isn't ready for the creator until both are clean or every remaining hit has a reason.

## FCPXML: conform to Final Cut (after the cut is approved; hold the gate)
**Hand off to `/finalcut`**, the dedicated command for conforming an approved cut into Final Cut (frame-aligned FCPXML, 4K segments by absolute path, the voice and music stems as two connected lanes). `/edit` ends at the approved render; `/finalcut` takes it into FCP for finishing: `python3 .claude/skills/finalcut/emit_fcpxml.py edl/<tag>_edl.json`.

## Non-negotiables
- **Intent before action.** Look and ask first.
- **Rules are heuristics, not laws. Know when to deviate; when unsure, ASK.** Don't over-learn one correction into a blanket policy (the over-edit trap). The rule's *purpose* is the master, not its letter.
- **When the creator says it's off, believe them and verify against the ARTIFACT. Don't insist.** Look at the frame, transcribe the audio, settle it. (Twice an intro "stutter" that was claimed fixed turned out to be a real stale-stem bug.) Pin the EXACT beat before re-cutting; to iterate fast, render just that stretch from a short cut list (a copy of the EDL holding only those shots, under its own tag) instead of the full film.
- **Frame taste overrides the numbers.** View frames; a high-sharpness frame can be blown out, rotated or junk. Re-check any window you picked by in-point.
- **Review gates:** planned timeline before render; **`/video-review` (and `/seams` for dialogue) before the creator sees the render**; approved cut before FCPXML.
- **The creator is the ears.** You can't hear the mix. Tune by levels, then have them confirm the voice, reaction and music balance; iterate fast.
- **Be honest about automated vs. judgment.** Plumbing is automated; selection, hook, arc, pacing and taste are you and the creator together.

## Outputs and housekeeping
- Keep `render/` clean: only the CURRENT deliverables at top level (they keep the same names on re-render), everything exploratory in `render/_archive/` with a README. Re-renders overwrite in place.
- **Version meaningfully different CUTS as distinct NAMED sets (render, EDL, stems, FCPXML), non-destructively.** Use a different cut tag so filenames don't collide (for example `flagship_trackA` and `flagship_trackB` side by side). On one film the original long cut was restorable WITHOUT re-rendering only because its EDL and stems had distinct names. Never overwrite a version the creator might want back.
- Naming: `{cut}_{track}_{orient}.mp4`; EDLs in `edl/`; dialogue word timestamps in `transcript/`.

## Known limits
- Few distinct action clips means fast sections need reuse; flag it, offer the shorter cut.
- Stills can't show pan smoothness or shake; lean on flow signals plus a human playback pass.
- A vertical (9:16) Reel derived from the 16:9 cut is not built into `assemble.py`; crop it in Final Cut or render a separate vertical pass with ffmpeg.
- True L/J cuts (audio leading or trailing ACROSS a cut) aren't built yet, only the same-length audio decouple.

## Dialogue cuts: hard rules (talking head)
- Cut on **word-level** timestamps; out = last word end + 0.25 s (capped 0.06 s before the next word), in = first word start − 0.10 s. Then confirm both against the waveform.
- **The trail counts too.** `assemble.py` carries each shot's audio 0.30 s past its out-point. If the next word in that source starts inside those 0.30 s, its first syllable leaks into the next shot. Set that shot's `trail` so out + trail stops ~0.05 s before the next word, or `0`.
- **No clip under 0.5 s, and no cut inside or touching a word.**
- Before any render reaches the creator, run `.claude/skills/video-review/dialogue_audit.py` on the cut list: it catches clipped words, in-points inside words, mid-sentence pauses (>1.5 s start to start) and bloopers (a restarted opening). Then transcribe the head and tail of every rendered part.
- A restart in the take ("another great… another great part") means START on the second attempt, not trim the gap. Whisper merges restarts; re-transcribe the join at word level with the large model to see them.

## ffmpeg traps (if you write your own render or measurement step)
- **Use named filter options.** Positional `atrim=0:33.3` let the audio run on; write `atrim=start=0:end=33.3`.
- **`alimiter` auto-levels** unless you pass `level=disabled`.
- **Screen recordings are variable frame rate.** Read every real frame (`-fps_mode passthrough`) when you measure them, or a one-frame flash hides.
- **Never find a cut by looking for a picture change once dissolves exist.** Detection lands mid-dissolve. Take cut points from the cut list.

## My style
(Empty. When the creator corrects a cut, write the correction here in one line, in their words, and follow it from then on. Their taste beats every default above.)
