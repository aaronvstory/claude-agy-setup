#!/usr/bin/env python3
"""Self-check for yt_transcript.py (no network calls).

    python3 claude/skills/youtube-transcript/yt_transcript.test.py
"""
import importlib.util
import json
import os
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("yt_transcript", HERE / "yt_transcript.py")
yt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yt)

# 1. Video ID extraction across YouTube URL forms + rejection of 12-char/invalid IDs.
cases = [
    ("https://www.youtube.com/watch?v=Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("https://www.youtube.com/watch/?list=PL123&v=Vp_4em-d7SE&t=42s", "Vp_4em-d7SE"),
    ("https://www.youtube-nocookie.com/embed/Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("https://YouTube.com/v/Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("https://youtu.be/Vp_4em-d7SE?si=abc", "Vp_4em-d7SE"),
    ("https://www.youtube.com/shorts/Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("https://www.youtube.com/live/Vp_4em-d7SE", "Vp_4em-d7SE"),
    ("Vp_4em-d7SE", "Vp_4em-d7SE"),
]
for raw, want in cases:
    got = yt.extract_video_id(raw)
    assert got == want, f"{raw}: got {got!r}, want {want!r}"

for bad in (
    "https://example.com/not-youtube",
    "https://www.youtube.com/watch?v=Vp_4em-d7SEEXTRA",
    "https://youtu.be/Vp_4em-d7SEX",
    "too_short",
):
    try:
        yt.extract_video_id(bad)
        raise AssertionError(f"expected ValueError for {bad!r}")
    except ValueError:
        pass

# 2. VTT parser handles rolling 2-line auto captions, hours >= 1h, NOTE/STYLE blocks, cue IDs, and comma decimals.
sample_vtt = """WEBVTT
Kind: captions
Language: en

NOTE
This comment block must not appear in output.

STYLE
::cue { color: white; }

1
00:00:00.220 --> 00:00:03.050 align:start position:0%
I'm<00:00:00.380><c> about</c><00:00:00.620><c> to</c> show you &amp; explain

2
00:00:03.050-->00:00:03.060
I'm about to show you &amp; explain

00:00:03,060 --> 00:00:06,000
I'm about to show you &amp; explain
43 open source repos

00:00:06.000 --> 00:00:06.010
43 open source repos
 

00:00:06.010 --> 00:00:09.000
43 open source repos
that actually make money

01:15:30.000 --> 01:15:33.000
Hour timestamp test.
"""
parsed = yt.parse_vtt(sample_vtt, block_seconds=30, auto=True)
assert "comment block" not in parsed and "color: white" not in parsed, parsed
assert parsed.count("I'm about to show you & explain") == 1, parsed
assert parsed.count("43 open source repos") == 1, parsed
assert "[00:00] I'm about to show you & explain 43 open source repos that actually make money" in parsed, parsed
assert "[1:15:30] Hour timestamp test." in parsed, parsed

# 3. Manual captions (auto=False) preserve legitimate repeated lines.
manual_vtt = """WEBVTT

00:00:01.000 --> 00:00:02.000
Thank you.

00:00:03.000 --> 00:00:04.000
Thank you.
"""
parsed_manual = yt.parse_vtt(manual_vtt, block_seconds=30, auto=False)
assert parsed_manual.count("Thank you.") == 2, parsed_manual

# 4. Language preference picks .en.vtt over .en-GB.vtt despite lexicographic order.
chosen = yt._pick_vtt([Path("vid.en-GB.vtt"), Path("vid.en.vtt"), Path("vid.en-US.vtt")], ["en", "en-US", "en-GB"])
assert chosen.name == "vid.en.vtt", chosen

# 5. find_exa_key skips placeholders and finds project-scoped keys.
with tempfile.TemporaryDirectory() as td:
    cj = Path(td) / "claude.json"
    cj.write_text(json.dumps({
        "mcpServers": {"exa": {"env": {"EXA_API_KEY": "${EXA_API_KEY}"}}},
        "projects": {"/tmp/proj": {"mcpServers": {"exa": {"env": {"EXA_API_KEY": "exa_real_key_123456"}}}}},
    }), encoding="utf-8")
    orig_env = os.environ.pop("EXA_API_KEY", None)
    try:
        assert yt.find_exa_key(cj) == "exa_real_key_123456"
        os.environ["EXA_API_KEY"] = "YOUR_EXA_KEY"
        assert yt.find_exa_key(cj) == "exa_real_key_123456"
    finally:
        os.environ.pop("EXA_API_KEY", None)
        if orig_env is not None:
            os.environ["EXA_API_KEY"] = orig_env

# 6. Auto fallback uses Exa when yt-dlp raises, and main() writes output file cleanly.
orig_ytdlp, orig_exa = yt.fetch_ytdlp, yt.fetch_exa
try:
    yt.fetch_ytdlp = lambda vid, lang="en": (_ for _ in ()).throw(RuntimeError("rate limited"))
    yt.fetch_exa = lambda vid: (f"exa transcript for {vid}\n", "Exa (no timestamps)")
    vid, md, label = yt.fetch_transcript("https://youtu.be/Vp_4em-d7SE", source="auto")
    assert vid == "Vp_4em-d7SE" and "exa transcript" in md and "Exa" in label
    with tempfile.TemporaryDirectory() as td:
        out_f = Path(td) / "out.md"
        rc = yt.main(["https://youtu.be/Vp_4em-d7SE", "-o", str(out_f)])
        assert rc == 0 and out_f.read_text(encoding="utf-8") == "exa transcript for Vp_4em-d7SE\n"
finally:
    yt.fetch_ytdlp, yt.fetch_exa = orig_ytdlp, orig_exa

print("yt_transcript.test.py: ok")
