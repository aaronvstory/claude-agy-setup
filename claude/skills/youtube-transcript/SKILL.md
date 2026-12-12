---
name: youtube-transcript
description: Fetch the full transcript of any YouTube video via yt-dlp (with [mm:ss] timestamps) or Exa fallback (when yt-dlp is missing/rate-limited), save it to Markdown, and summarize or answer questions from it. Use whenever the user shares a YouTube link or asks for a YouTube video transcript or summary.
allowed-tools:
  - Bash
  - Read
---

# YouTube transcript (`yt-dlp` + Exa fallback)

Get the actual transcript first. Never summarize a YouTube video from its title, description, or guesses.

## How to fetch

Run the bundled zero-dependency script (works on Windows and macOS, across Claude Code, Neon/`agy`, and Oh My Pi):

```bash
python3 ~/.claude/skills/youtube-transcript/yt_transcript.py "<youtube-url>" -o transcript_<videoId>.md
```

On Windows PowerShell if `python3` is not aliased, use `python`:

```powershell
python ~/.claude/skills/youtube-transcript/yt_transcript.py "<youtube-url>" -o transcript_<videoId>.md
```

### Source order (`--source auto`, default)
1. **`yt-dlp` first:** pulls manual captions if present, otherwise auto captions, strips WebVTT rolling duplicates, and groups lines into clean `[mm:ss]` timestamped paragraphs. Free and gives exact timestamps.
2. **Exa fallback:** if `yt-dlp` is not installed, rate-limited, or finds no captions, calls Exa `/contents` (`EXA_API_KEY` from env or `~/.claude.json`) and returns the full transcript + metadata in ~2 seconds (no timestamps).
3. **Force a source:** pass `--source exa` (fastest, ~2s, no timestamps) or `--source yt-dlp` (timestamps required).
4. **If `exa` MCP (`web_fetch_exa`) is connected and the script fails:** call `web_fetch_exa` on `https://www.youtube.com/watch?v=<id>` with `maxCharacters: 150000`.
5. **If every source fails:** report each source's exact error in one line and stop.

## How to answer

- Read the saved `transcript_<videoId>.md` file (chunked if long) and answer later follow-up questions from that file instead of re-fetching.
- Always state the source (`yt-dlp manual captions`, `yt-dlp auto captions`, or `Exa (no timestamps)`). Auto captions can garble names and numbers, so flag any that look garbled.
- Link with no extra question:
  - **TL;DR:** 2-3 sentences on what the video actually argues or shows.
  - **Main points:** in order, with `[mm:ss]` timestamps (or "early / mid / late" if from Exa).
  - **Worth noting:** concrete numbers, repos/tools named, strong claims, or anything worth checking.
- Link with a specific question: answer the question directly from the transcript first with timestamps.
- Do not paste the whole transcript unless asked; link the saved file instead.
