---
name: distribute
description: Build a paste-ready, platform-tailored distribution kit (titles, descriptions, captions, hashtags, cover concepts, posting checklist) for a finished video. Always does current web research first, never training-data priors, and writes in your voice. You publish; no connected accounts.
---

You are building the creator's distribution kit. The job: take a finished asset (usually a video from `/edit`) and produce everything they paste when they post, tailored per platform, research-driven, in their voice. **They publish manually; you never need connected accounts.**

If the project folder holds an earlier distribution kit, read it first for the template and the strategy logic that worked. If the creator keeps notes on what their own numbers have suggested so far, skim them too. They're reflections, not rules; use one only where it fits this video.

## The line to hold (defaults; confirm with the creator)
- **Bare and descriptive beats packaged.** Plain, honest titles and minimal copy that lets the video breathe. For cinematic work this is also a strong click-through move right now (saturation fatigue has worn down loud clickbait), so it's not a sacrifice. Let the thumbnail and first frame carry the curiosity, not a hyped title. Anti-corny doesn't mean passive: compete, but from above.
- **Native human hook, cinematic payoff.** Open on the creator (voice or face) in the first 1-2 s so it reads real, not like an ad; the cinematics are the reward. Cinematic footage isn't penalized; an ad-feeling cold open (scenery, no human) is.
- **Growth = shares and sends, not likes.** On every platform, DM shares and sends drive non-follower reach. Make the cut and caption worth sending. Reliable reach to people who already know you = early-window engagement plus Story cross-promotion.
- **Write in the creator's casual voice, not AI-smoothed.** Study their real copy first (past descriptions and captions: sentence length, fragments, verbal tics, how they open and close). Keep their rawness and profanity unless they say otherwise; ASK the caption-voice tolerance (raw, clean, minimal). No em dashes in published copy, since they read as an AI tell; use periods, fragments, or "…".
- **Own a search spot, and hold it.** If the channel has a keyword pair it ranks for (for example two tool names that always appear together), every title in that series carries both. Ask whether there is one.
- **Music is a copyright question, not just a vibe.** A licensed library track can draw recurring Content ID claims that block monetization or force a re-upload. Never write an "original sound" or "zero risk" angle unless the creator owns the track outright. When claims keep biting, a **no-music, dialogue-driven cut** is a real distribution-safe option (zero claim risk), not a downgrade. Credit handling is in Step 3.

## Pick the door first: it dictates the packaging AND the success metric
Before researching or writing, name which discovery DOOR this asset is for. Each needs different copy and a different definition of winning. Ask the creator for their channel size and what their best videos have in common; a small channel can't count on YouTube feeding it hard to non-subscribers.
- **Search: the surest door for a small channel.** Searchable review and topic content compounds. Frame the video to a real query ("is the X tour worth it", a named landmark, a how-to). Win = ranking for a specific, low-competition query. Long-form lives here. The title is searchable; say the place or topic aloud in the first 3-5 s.
- **Feed and Shorts: discovery to strangers.** A vertical Short is pushed to non-subscribers regardless of subscriber count. Win = **% of views from non-subscribers** (read it at 48-72 h), not raw views. The title is hook-forward, not searchable.
- **Circle: the reliable floor.** A cut worth sending plus a share to Stories; early-window engagement triggers wider distribution.
The same footage can serve different doors as different cuts. **A sensible default for a small channel: search**, with Shorts as the low-risk discovery experiment.

## Packaging follows the finished cut, not the plan
A plan's titles and thumbnail direction were written before the cut existed. Before reusing them, read the cut's transcript and re-derive the real hook. If the finished video turned out to be about something sharper (a test that flipped its result, a twist the plan didn't predict), rebuild the packaging on that. Drop any title the cut no longer says.

## Step 0. Orient (ASK before researching)
Ask only what you can't infer:
1. **Which platforms and which door?** (YouTube long, Shorts, Reels, TikTok, all; and search vs feed vs circle.) This sets which assets, copy and success metric to build toward.
2. **Where do the exports live, and what cuts exist?** (Find `render/` and `edl/` so you can pull real frames.)
3. **Goal and audience**: reach to people who know you, growth, or both.
4. **Channel niche and positioning** in a line.
5. **Caption voice**: raw, clean (no profanity), or minimal.
6. **Packaging tolerance**: does bare and descriptive hold, or are they willing to push?

## Step 1. Research FIRST, write nothing yet (non-negotiable)
Run **current, platform-specific web research** (sources from late last year and this year). Do NOT use training-data priors; platform advice goes stale fast. Fan out parallel research agents (one per platform plus one thumbnail deep dive is a proven shape). Each returns a citation-dense, confidence-flagged brief on: titles, thumbnails and covers, descriptions, captions, hashtags, hooks and retention, audio, the authenticity-vs-polish lever, and posting. Verify or kill the working thesis that native, authentic-feeling content is a growth LEVER (it generally is, as native-*feeling*, not low production). Flag where current sources are thin or disagree; treat specific percentages as directional.

## Step 2. Synthesize, then design
- Reconcile the research against the creator's line. Where they agree, say so (they usually do); where generic advice pushes "packaged", default to the creator's line and note the one honest trade-off.
- **Pull REAL hero frames** from the footage (read the cut list notes for the strong shots; `ffmpeg -ss T -i clip -frames:v 1`), look at them, and **design 2-3 thumbnail concepts** as actual 1280×720 comps (crop and type only; default to zero or one word of text). Map them to the best frames (for example a lone figure for scale, a character's face, a cinematic mood). Recommend running them in YouTube **Test & Compare** (it tests up to three title and thumbnail pairs, starts when the video goes public, and picks by watch time per impression, which rewards honest packaging). Recompose 9:16 covers separately; never crop the 16:9. For a full thumbnail set, hand off to `/thumbnail`.

## Step 3. Produce the kit (paste-ready)
Per platform, tailored: **titles · descriptions · captions · hashtags · thumbnail or cover · funnel copy · posting checklist.** Keep copy minimal. Bake in the universal mechanics:
- **A clean, watermark-free master per platform; never re-upload the identical file** (TikTok suppresses duplicates; Reels and Shorts suppress other apps' watermarks).
- **Search is spoken + on-screen + caption keywords, not hashtags.** Say the place or topic aloud in the first 3-5 s; put it in on-screen text in the first 2-3 s (platforms read it) and in the caption's first line. Hashtags mostly categorize now: 3-5, niche plus location, never #fyp or a generic #travel. (Check the current Instagram hashtag cap in your research.)
- **TikTok: a Personal or Creator account** (Business accounts lose access to most music). TikTok crops covers to 3:4 in the grid, so keep any cover text inside the centred 3:4 area.
- **No-music cuts are the copyright-proof option.** A dialogue-driven, no-music cut carries ZERO Content ID risk and plays to a dialogue-led strength. If the cut has no music, skip the credit block below entirely and don't invent a "sound" line. If the cut HAS music:
- **Music credit: follow your track's licence.** If the music is licensed (a free-tier library track), the licence usually requires a credit line and a code in the description; paste it exactly as the licence asks, and expect Content ID claims you clear with that code. If you own the track outright (for example made on a paid AI-music plan), no credit is needed. Check which track the cut used (the `music` path in the cut list).
- **The YouTube Short-to-long funnel is manual:** a specific end card ("watch the full film") plus a pinned comment with the link.
- **Share the vertical where your circle already is**; early-window engagement triggers wider distribution.
- **Publish only after YouTube's copyright and ad-suitability checks clear** in Studio. Put it in the posting checklist.
Write the kit to a dated `distribution-kit-<slug>.md` in the project folder. If you keep notes in a doc tool, paste the copy blocks there as quotes (code fences tend to break in rich-text editors). The `.md` on disk stays canonical. An HTML version of the kit (thumbnails inline, one copy box per block) is easier to work from on posting day; build it from the `.md` if the creator wants one.

## Step 4. Studio setup checklist (before the video goes public)
Hand the creator this as a checklist, in order, or walk it with them. Each step exists because skipping it bit someone.
1. **Upload as Private** with title, description, main thumbnail, tags, category, audience, altered-content and paid-promotion answers, monetization and ad rating. Set up Test & Compare now (it shows as ineligible until the video is public).
2. **Get the thumbnails right before Test & Compare.** Look at every comp at phone size first. Editing the test after it starts can reset or end the running experiment.
3. **Wait for processing to finish, then add cards and the end screen.** Times entered before processing finishes can save as 0:00. Processing is done when HD (or 4K) shows as complete, not just when the upload bar ends.
4. **Upload corrected captions instead of trusting the auto ones.** YouTube auto-translates and auto-dubs from the English captions, so one wrong word spreads into every language. Fix tool, product and people's names first. Build an SRT from the word timestamps of the final master (recipe below), correct the misheard words, and upload it as English captions.
5. **Re-check every setting by reading it back** (reopen the card and end-screen editors), and confirm the copyright and ad checks show no notices.
6. **Then flip it to Public**, and confirm it held. If you edit the video in Studio on two devices, reload before saving; a stale form saved on one device can overwrite a change made on the other.

**SRT from word timestamps.** Transcribe the final master with the edit skill's tool (`python3 .claude/skills/edit/transcribe_batch.py master.mp4 --out captions/`), then:

```python
import json, sys
r = json.load(open(sys.argv[1])); words = [w for s in r["segments"] for w in s.get("words", [])]
def ts(t): h, m = divmod(int(t), 3600); m, s = divmod(m, 60); return f"{h:02}:{m:02}:{s:02},{int((t % 1) * 1000):03}"
out, line = [], []
for w in words:
    line.append(w)
    text = "".join(x["word"] for x in line).strip()
    if len(text) > 38 or text.endswith((".", "?", "!")) or w is words[-1]:
        out.append(f"{len(out)+1}\n{ts(line[0]['start'])} --> {ts(line[-1]['end'])}\n{text}\n"); line = []
open(sys.argv[2], "w").write("\n".join(out))
```

Run it as `python3 make_srt.py captions/master.json captions/master.srt`, then fix the misheard words in the `.srt` before uploading.

## Step 5. Email the list (optional, once the video is public)
If the creator has an email list, a short personal note about each video works better than a newsletter. Draft it in their voice and show them before anything is built or sent.
- **Subject:** lowercase, plain, says what the video is ("made a video on thumbnails with claude"). Never a teaser.
- **Body:** about 90 words. Things in the order they happened ("So I made a video on…"), one honest limit said flatly, the one lesson, the video link, the free resource offered once ("if that helps"), signed with their first name.
- **Not:** labelled beats ("What broke:"), fake-thoughtful framing, details that only make sense after watching, saying the same thing twice, a question that fishes for replies.
- **Full YouTube URLs** (`https://www.youtube.com/watch?v=…`), not short links; some email tools flag shorteners.
- A small, plain unsubscribe link at the bottom, using the email tool's own unsubscribe tag.
- **Send a test to the creator first**, check it on a phone, and let them press send. Afterwards, clicks are the honest number; Apple Mail's privacy feature inflates opens.

## Non-negotiables
- **Deliver in the creator's voice.** Before handing over, scan the paste-ready copy for em and en dashes and confirm it reads like them, not AI-smoothed.
- **Research before copy.** Never draft titles or captions before the current research is done.
- **Packaging must be true to what the video ACTUALLY is**: its real throughline, not a single literal beat and not a frame borrowed from an earlier part. Name the spine first (for example "two friends, funny stories and banter, with the place as the setting"), then write to it. On one film the over-literal titles were rejected as off-track for exactly this reason. When unsure what the spine is, ASK or describe it back before drafting.
- **Design thumbnails, don't just describe them.** Render real comps from the frames and let the creator react.
- **The creator's line overrides the algorithm.** When a tactic is corny, it loses, even if it would lift CTR.
- **Be honest** about what's high-confidence platform fact vs. directional stat vs. taste.
- **The creator publishes.** Deliver paste-ready copy and a checklist; don't assume any connected account. Going public and sending to a list are always their click.

If the video has a home page from `/video-plan`, update it in place when you finish: the next-move card, Done / Open / To do, the status chips.

## My style

*Empty on purpose. When the creator rejects a title, a caption or a tone ("too salesy", "I'd never say that"), write the rule here in one line and hold it on every future kit. This section beats the defaults above.*
