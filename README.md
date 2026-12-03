# Build your own editor

Eight Claude Code skills I use to plan, cut, check, package and grow the videos on my channel. They run on your own Mac, with your own footage and your own AI subscription. There's no editor app and no subscription beyond the model you already pay for.

| Skill | What it does |
|---|---|
| `video-plan` | Plans a video before you shoot: the lane, the facts it rests on, the beat sheet, the lines you say |
| `edit` | Cuts a folder of clips into what you want, after looking at every clip and asking your intent |
| `seams` | Checks every cut for clipped words, micro-fragments and mouth sounds |
| `finalcut` | Turns an approved cut into an editable 4K Final Cut Pro timeline (FCPXML) |
| `video-review` | Checks a render before you watch it: contact sheet, voice vs music, fragments, clicks |
| `thumbnail` | Designs a matched set of thumbnails and covers from real frames of your video |
| `distribute` | Builds titles, descriptions, captions and a posting checklist from current research |
| `grow-channel` | Finds your next video where what already works on your channel meets what people search |

## Install

First time only, install the tools they use (Apple Silicon Mac):

```
brew install ffmpeg
python3 -m pip install mlx-whisper numpy pillow
```

Then copy the skills into Claude Code, for every project:

```
mkdir -p ~/.claude/skills && cp -R skills/* ~/.claude/skills/
```

Or copy the folders into `.claude/skills/` inside one project. Restart Claude Code, then type `/edit`.

## More

Walkthroughs, videos and the free guide: https://tjsmind.com/build

MIT licensed. Use it, change it, make it yours.
