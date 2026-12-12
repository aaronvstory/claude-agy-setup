#!/usr/bin/env python3
"""Self-check for yt_transcript.py (no network calls).

    python3 claude/skills/youtube-transcript/yt_transcript.test.py
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("yt_transcript", HERE / "yt_transcript.py")
yt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yt)

# 1. Video ID extraction across all common YouTube URL formats + bare ID.
cases = [
    ("https://www.youtube.com/watch?v=Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("https://www.youtube.com/watch?list=PL123&v=Vp_4em-d7SE&t=42s", "Vp_4em-d7SE"),
    ("https://youtu.be/Vp_4em-d7SE?si=abc", "Vp_4em-d7SE"),
    ("https://www.youtube.com/shorts/Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("https://www.youtube.com/live/Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("Vp_4em-d7SE", "Vp_4em-d7SE"),
]
for raw, want in cases:
    got = yt.extract_video_id(raw)
    assert got == want, f"{raw}: got {got!r}, want {want!r}"

try:
    yt.extract_video_id("https://example.com/not-youtube")
    raise AssertionError("expected ValueError for non-YouTube URL")
except ValueError:
    pass

# 2. VTT parser strips tags, deduplicates rolling auto-caption lines, and groups timestamps.
sample_vtt = """WEBVTT
Kind: captions
Language: en

00:00:00.220 --> 00:00:03.050 align:start position:0%
I'm<00:00:00.380><c> about</c><00:00:00.620><c> to</c> show you &amp; explain

00:00:03.050 --> 00:00:03.060
I'm about to show you &amp; explain

00:00:03.060 --> 00:00:06.000
I'm about to show you &amp; explain
43 open source repos

00:00:06.000 --> 00:00:06.010
43 open source repos
 

00:00:06.010 --> 00:00:09.000
43 open source repos
that actually make money

00:00:40.000 --> 00:00:43.000
Second paragraph after 30s gap.
"""
parsed = yt.parse_vtt(sample_vtt, block_seconds=30)
assert parsed.count("I'm about to show you & explain") == 1, parsed
assert parsed.count("43 open source repos") == 1, parsed
assert "[00:00] I'm about to show you & explain 43 open source repos that actually make money" in parsed, parsed
assert "[00:40] Second paragraph after 30s gap." in parsed, parsed

# 3. Auto fallback uses Exa when yt-dlp raises.
orig_ytdlp, orig_exa = yt.fetch_ytdlp, yt.fetch_exa
try:
    yt.fetch_ytdlp = lambda vid, lang="en": (_ for _ in ()).throw(RuntimeError("rate limited"))
    yt.fetch_exa = lambda vid: (f"exa transcript for {vid}", "Exa (no timestamps)")
    vid, md, label = yt.fetch_transcript("https://youtu.be/Vp_4em-d7SE", source="auto")
    assert vid == "Vp_4em-d7SE" and "exa transcript" in md and "Exa" in label
finally:
    yt.fetch_ytdlp, yt.fetch_exa = orig_ytdlp, orig_exa

print("yt_transcript.test.py: ok")
