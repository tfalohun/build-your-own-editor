---
name: finalcut
description: Conform an approved /edit cut into Final Cut Pro as a clean, editable 4K FCPXML timeline, with voice and music on their own lanes. Use for "finalcut", "make the FCPXML", "get this into Final Cut". Pure emit, no creative cuts.
---

You are conforming an approved edit into Final Cut Pro. The job: emit a **clean, correct FCPXML** that opens the cut as an editable timeline, one clip per shot, with the voice and music riding as separate audio lanes. That's it. You finish in Final Cut.

This is the **middle of the trio**: `/edit` (make the cut) → **`/finalcut` (conform to FCP)** → `/distribute` (package + post).

## Pure emit: what this skill does NOT do
It turns the approved cut into a timeline, exactly as rendered. It makes **no creative decisions**: no re-cutting, no new shots, no music changes, no titles or thumbnails, no export settings (a caption sidecar is fine, see below). If something in the cut looks wrong while you're here (a clipped word, a flash, a bad frame), **stop and send it back to `/edit` and `/video-review`**, then conform the fixed cut. Don't patch the cut inside the XML.

## Before you run it
- **The cut has passed `/video-review` and the creator approved it.** Don't conform an unreviewed cut.
- **No shot under 0.5 s.** A clip that short reads as a flash in Final Cut. Check the cut list:
  ```
  python3 -c "import json,sys; [print(i, s['clip'], s['dur']) for i, s in enumerate(json.load(open(sys.argv[1]))['timeline']) if s['dur'] < 0.5]" edl/<tag>_edl.json
  ```
  Any hit goes back to `/edit` to merge into a neighbour.
- **No cut inside or right against a word.** If `/video-review`'s `dialogue_audit.py` flagged a cut, it's fixed in `/edit` first.
- **Clip names are plain ASCII with no `/`.** Final Cut treats `/` as a path separator, and unusual characters in names have crashed imports.
- **The footage drive is mounted** (the segments are cut from the originals).
- **The output folder is on a real path**, not reached through a symlink or a folder that syncs to the cloud and can evict files. The FCPXML points at files by absolute path; if those move or get evicted, the clips go offline.

## Run it
```
python3 .claude/skills/finalcut/emit_fcpxml.py edl/<tag>_edl.json [--out fcpxml/]
```
Input: the cut list `/edit`'s `assemble.py` wrote back (`edl/<tag>_edl.json`, with `src`/`sin`/`dur` per shot) and the stems beside the render (`render/stems/<tag>_voice.wav`, `_music.wav`). Output in `fcpxml/` (or `--out`): `<tag>.fcpxml`, `<tag>_segments/` (one 4K clip per shot), `<tag>_voice.m4a`, `<tag>_music.m4a`. Keep all of it together; the FCPXML points at those files by absolute path. If no stems are found, the timeline has picture only and the script says so; go back and render with stems rather than handing that over.

## What it emits, and why each choice is there
Every rule below is a past import that failed. The script already does all of it; know why so you don't undo it.
- **Pre-cut segments, not the camera originals.** Each shot is re-encoded from its source into its own 3840×2160 clip at the sequence frame rate, video only, with no timecode track (`-dn -write_tmcd 0`). Final Cut then never conforms an odd source in-timeline, so this whole class of failure can't happen: black clips from non-16:9 or non-standard-rate sources, "Invalid edit with no respective media" from camera metadata and timecode tracks (some cameras' `.mov` files carry one, and the muxer copies it unless told not to), vertical clips imported sideways or cropped. Vertical clips sit over a blurred fill, matching the render.
- **Shots already encoded are reused.** Each segment is keyed by its source, in point, length, rate and framing (`fcpxml/.segment_cache.json`). A version that only changes the music re-encodes nothing, and a trim re-encodes only the shots it touched. Don't delete an earlier version's `_segments/` folder while a newer one might reuse it; a reused segment is a hard link or a copy, so deleting the old folder later is safe.
- **One sequence rate**, the most common source rate (phones are usually exactly 30, cameras 29.97).
- **Frame-aligned offsets from the running frame total**, never by chaining rounded durations (that drifts a frame at a time until audio and picture slip). Every time in the file is a whole number of frames. Spine durations are each shot's actual length, never the gap to the next shot (stretching a short clip to fill a gap plays past its end as black); the last is capped to the total.
- **Separate music and voice lanes, never one baked mix.** Two connected `<asset-clip>`s with roles: music on lane −1 (`music`), voice on lane −2 (`dialogue`). That's what lets you level, mute, trim or slide the voice without a re-render. They're `<asset-clip>`s on purpose: an `<audio>` element gets a stripped inspector (no pan, no enhancements).
- **Audio assets carry a `FFVideoFormatRateUndefined` format** and end a frame inside the real file. Without the format, Final Cut silently drops the clip even though the file validates. Running a frame past the end of the file triggers the same drop.
- **Every clip file starts at time zero.** `ffprobe -show_entries format=start_time` must read 0 for every segment and stem the FCPXML points at. A file whose first frame is stamped even one frame late plays as a black flash at that clip's head (on one film, 43 of 163 shot files started late). The script checks each segment right after encoding and re-wraps a late one with a stream copy, no re-encode: `ffmpeg -i in.mp4 -map 0 -c copy -bsf:v setts=pts=PTS-STARTPTS:dts=DTS-STARTPTS out.mp4`. Cached segments from older exports get the same check.
- **`.m4a` regenerated whenever the `.wav` is newer.** Final Cut plays the `.m4a`; a stale one rides the old audio.
- **Absolute `file://` paths only** (relative paths import offline/red). **`tcFormat` on the `<sequence>` only** (on a clip it's invalid and throws warnings for non-NTSC rates).
- **`fcpxml version="1.10"`, and no `uid` on any asset.** Made-up `uid`s have crashed Final Cut on import even though the file validated. If you ever edit the XML by script, keep these and keep each element's children in their original order (Final Cut's DTD fixes the order).

## Captions and titles
`emit_fcpxml.py` writes picture and the two audio lanes only. It doesn't write titles or captions itself. If the creator wants captions, write them as a sidecar `.srt` next to the FCPXML, timed to the cut's own timeline from the transcript words (the SRT recipe in `/distribute` works; shift each word by where its shot sits in the cut). They import it in Final Cut with **File → Import → Captions**, where every line stays editable. Don't burn text into the segments, and don't say the timeline has captions unless the `.srt` exists and its count matches the spoken lines.

## Vertical cuts
The script emits a **16:9, 3840×2160 timeline**. A vertical source shot inside a landscape cut works (it sits over a blurred fill, as in the render). A full 9:16 Reel timeline isn't something this script makes. Say so, rather than hand-building one you can't check: Final Cut is the only thing that can show you the framing, so an unverified vertical conform is worse than none.

## The audit: built in, and it must pass
After writing, the script checks: well-formed XML, every `src` absolute and present on disk, every referenced file starting at time zero, no shot longer than its segment, no `tcFormat` on a clip, and **validation against Final Cut's own DTD** for version 1.10 (from inside the installed app) when Final Cut and `xmllint` are present. If anything fails it prints `AUDIT FAILED` and exits non-zero. Never hand over a file that failed; fix the cause and re-run. If the DTD check was skipped, say so in the handoff.

After it passes, two more checks of your own:
- **Picture and sound end together:** the timeline length the script prints matches the render's length (`ffprobe -v error -show_entries format=duration -of csv=p=0 render/<tag>.mp4`) to within a frame.
- **Spot-check one segment:** `ffprobe -v error -show_entries stream=index,codec_type,width,height,r_frame_rate -of csv=p=0 fcpxml/<tag>_segments/seg000_*.mp4` shows a single video stream at 3840×2160 and the sequence rate.

## If an import still fails
Final Cut is the only renderer, so some failures only show on import. In order:
1. Read Final Cut's exact error text; it names the element.
2. "Invalid edit with no respective media" on audio: confirm the audio asset and its clip both carry `format="r2"`. On video: `ffprobe -show_entries stream=index,codec_type` a segment; it must be a single video stream.
3. Black clips: a segment isn't 3840×2160 at the sequence rate. Re-run; don't hand-patch the XML. A black flash only at a clip's head means that file doesn't start at time zero: check `start_time` with ffprobe and re-wrap it with the `setts` stream copy above.
4. **Final Cut crashes on import** (it quits, not a warning): open the newest `~/Library/Logs/DiagnosticReports/Final Cut Pro-*.ips` and read where it died before guessing. Then diff the file against one that imported fine, attribute by attribute. A tiny test file (the first three shots, once with audio lanes and once without) tells you in one relaunch whether the picture or the audio is the problem.
5. **"It imported, but it's the old cut"**: Final Cut keeps showing the last project you had open. Check the name in the timeline header, and double-click the new project in the browser, before debugging any media.
6. When a sibling clip works and one doesn't, diff their `<asset>` and `<asset-clip>` entries before changing anything.
When the same class of failure keeps coming back, change the representation, don't keep patching.

## Handoff (minimal, no finishing guidance)
Say which file to import (**File → Import → XML**), which cut it is, and anything the audit skipped. Then stop: stabilization, end cards, captions, color and export settings belong to the creator.

## Non-negotiables
- **Correctness over features.** A misaligned or offline FCPXML is worse than none.
- **Match the rendered cut.** The timeline must open looking and sounding like the approved render.
- **Version non-destructively.** A new cut gets a new tag, so nothing overwrites a cut you might want back. Keep each cut's EDL and stems under its own tag, and any old version can be re-emitted in seconds without a re-render.
- **When the creator says the audio or picture is wrong, check the file Final Cut actually uses** (the `.m4a`, the segment), not the one you think it uses. Transcribe or look at that file before saying it's fixed.
- **Stay in your lane.** No creative re-cutting, no thumbnails, no export babysitting.

## My style
When the creator corrects how a conform should come out (lane names, where files land, what they always add in Final Cut), write it here as one line, and follow it over the defaults above.
