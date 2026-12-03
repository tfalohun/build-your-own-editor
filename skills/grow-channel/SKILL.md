---
name: grow-channel
description: >
  Find your next YouTube video by looking at what already works on your channel and what people
  actually type into YouTube, then picking where the two overlap. Claude drives your browser through
  YouTube Studio and YouTube search; you only sign in when it asks. Use when you say "grow-channel",
  "/grow-channel", "what video should I make next", "help me grow my channel", or "find my next video".
---

# /grow-channel: your next video, from your numbers and real searches

Three steps. Claude does the clicking, and you make the call.

**What you need:**
- a YouTube channel with a few videos already up (they don't need to have done well);
- Claude Code with a browser connection, such as Google's Chrome DevTools MCP.

**No Claude Code?** Copy the three prompts at the bottom into the Claude in Chrome extension (paid Claude plans). They work the same.

**Rules Claude follows the whole way:**
- **Read only.** Never change, publish, delete or upload anything in YouTube Studio.
- **Sign-ins are yours.** When Google asks you to sign in or verify it's you, stop and ask. Never type a password.
- **Only real numbers.** Use only what's on screen. Say what you couldn't see, and never estimate a number you didn't read.
- **A suggestion isn't search volume.** A search suggestion means people type that phrase. It doesn't say how many. Treat the top results' views as the check.

## Step 1: your numbers
Open YouTube Studio for the user's channel and read:
- **Every video's views, publish date and length,** from Content, or Analytics → Advanced mode. Compare videos fairly: a video that's been up for two years will have more views than one from last month. Where Studio shows it, use views in the first 7 or 28 days.
- **Where views come from** (Analytics → traffic sources): the share from YouTube search, browse and suggested, for the channel and for the top videos.
- **The search terms behind the top videos,** where Studio shows them.

**Report:**
- the videos that clearly did better for their age;
- what those videos have in common (topic, the words in the title, length, format);
- how much of the channel's views come from search.

Double-check anything surprising before you report it. One wrong length or number makes everything after it wrong.

## Step 2: what people type
**Start broad, or you'll keep the user in their lane.** If you only search the user's current topic, you'll mostly find what they already make.
- Type the main word the channel is about (for example "sourdough", "kettlebell" or "claude") into YouTube search, and write down every suggestion.
- Then type that word plus "for", "vs", "how to", and the word plus "youtube". Write those suggestions down too, including ones outside the channel's usual topic.
- For the most promising 5 to 8 suggestions, open the results page and note the top videos' views, ages and whether their titles actually match the search.

**Report each suggestion as one of three:**
- **Crowded:** the top videos have huge view counts and their titles match the search exactly.
- **Real demand with room:** recent videos are doing well, and some titles don't quite answer the search.
- **Thin:** few results, or none that answer it.

Also note where the results look alike (all money-making, all faceless) and nobody is doing something the user could do.

## Step 3: the overlap
Rank five video ideas by how well they fit both sides: what already works on this channel (step 1) and what people search for with room left (step 2). For each idea, say:
- why it fits, in one line for each side;
- what the user would need to show or know to answer that search properly.

For the top idea, write a title that **starts with the exact words people type**, so whoever searched it knows straight away the video is for them. Then add what makes this video different, in brackets or after a colon. Offer two title options.

**Then stop.** The user picks. These are suggestions, not instructions.

## Prompts for Claude in Chrome (copy one at a time)
1. "Open my YouTube Studio analytics. Find which of my videos did best for their age, where their views came from, and what the winners have in common. Use only the real numbers you see. If you need me to sign in, stop and ask."
2. "Now go to YouTube and type just the main word my channel is about, then that word plus 'youtube', 'for', 'vs' and 'how to'. Note every suggestion, including ones outside my usual topic. Open the top results for the most promising ones and note their views and age. Which have real demand with room, and which are crowded?"
3. "Given what works on my channel and what people search, give me five video ideas, best first, and tell me why. For the top one, write a title that starts with the exact words people type."
