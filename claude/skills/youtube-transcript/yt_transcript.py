#!/usr/bin/env python3
"""Fetch a YouTube video transcript as clean Markdown (yt-dlp timestamps first, Exa fallback).

Usage:
    python3 yt_transcript.py "<youtube-url-or-id>" [-o transcript.md] [--source auto|yt-dlp|exa] [--lang en]

Sources:
    yt-dlp  Free, local, returns [mm:ss] timestamps from manual or auto captions.
    exa     Fast (~2s) full transcript via Exa /contents API (needs EXA_API_KEY); no timestamps.
    auto    Try yt-dlp first for timestamps, fall back to Exa on any error or missing captions.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

VIDEO_ID_RE = re.compile(
    r"(?:(?:youtube\.com/(?:watch\?.*?\bv=|shorts/|live/|embed/)|youtu\.be/))([A-Za-z0-9_-]{11})"
    r"|^([A-Za-z0-9_-]{11})$"
)
VTT_TIME_RE = re.compile(r"^(?:(\d{2}):)?(\d{2}):(\d{2})\.\d+\s+-->\s+")
VTT_TAG_RE = re.compile(r"<[^>]+>")


def extract_video_id(raw):
    m = VIDEO_ID_RE.search((raw or "").strip())
    if not m:
        raise ValueError(f"not a recognized YouTube URL or 11-char video ID: {raw!r}")
    return m.group(1) or m.group(2)


def _fmt_ts(h, m, s):
    total_m = int(h or 0) * 60 + int(m)
    return f"{total_m:02d}:{int(s):02d}"


def parse_vtt(vtt_text, block_seconds=30):
    """Parse WebVTT into clean, deduplicated [mm:ss] paragraphs.

    YouTube auto-captions emit rolling 2-line cues where line 2 of cue N becomes line 1 of
    cue N+1 (plus inline <00:00:01.230><c> word</c> tags). Deduplicating line-by-line removes
    all rolling overlap while preserving timestamps.
    """
    deduped = []
    cur_sec = None
    cur_ts = None
    recent = []  # last few emitted lines to suppress rolling 2-line repeats

    for raw_line in (vtt_text or "").splitlines():
        line = raw_line.strip()
        m = VTT_TIME_RE.match(line)
        if m:
            h, mm, ss = m.group(1), m.group(2), m.group(3)
            cur_sec = int(h or 0) * 3600 + int(mm) * 60 + int(ss)
            cur_ts = _fmt_ts(h, mm, ss)
            continue
        if not line or line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        if cur_ts is None:
            continue
        cleaned = html.unescape(VTT_TAG_RE.sub("", line))
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned or cleaned in recent:
            continue
        if recent and cleaned.startswith(recent[-1]):
            addition = cleaned[len(recent[-1]):].strip()
            recent[-1] = cleaned
            if addition:
                deduped.append((cur_sec, cur_ts, addition))
            continue
        recent.append(cleaned)
        if len(recent) > 4:
            recent.pop(0)
        deduped.append((cur_sec, cur_ts, cleaned))

    # Group into ~block_seconds timestamped paragraphs.
    out = []
    group_start = None
    group_ts = None
    parts = []
    for sec, ts, text in deduped:
        if group_start is None:
            group_start, group_ts, parts = sec, ts, [text]
        elif sec - group_start >= block_seconds:
            out.append(f"[{group_ts}] " + " ".join(parts))
            group_start, group_ts, parts = sec, ts, [text]
        else:
            parts.append(text)
    if parts and group_ts is not None:
        out.append(f"[{group_ts}] " + " ".join(parts))
    return "\n\n".join(out)


def find_exa_key():
    key = os.environ.get("EXA_API_KEY", "").strip()
    if key:
        return key
    claude_json = Path.home() / ".claude.json"
    if claude_json.is_file():
        try:
            d = json.loads(claude_json.read_text(encoding="utf-8", errors="ignore"))
            k = (((d.get("mcpServers") or {}).get("exa") or {}).get("env") or {}).get("EXA_API_KEY", "")
            if k and not k.startswith("${"):
                return k.strip()
        except Exception:
            pass
    return ""


def fetch_ytdlp(video_id, lang="en"):
    exe = shutil.which("yt-dlp")
    if not exe:
        raise RuntimeError("yt-dlp not found on PATH")
    url = f"https://www.youtube.com/watch?v={video_id}"
    with tempfile.TemporaryDirectory() as td:
        out_tpl = str(Path(td) / "%(id)s.%(ext)s")
        # Try manual captions first so we can accurately label manual vs auto captions.
        caption_kind = "manual captions"
        for flag, kind in (("--write-sub", "manual captions"), ("--write-auto-sub", "auto captions")):
            cmd = [
                exe, "--skip-download", flag, "--sub-lang", f"{lang},{lang}-US,{lang}-GB",
                "--sub-format", "vtt", "--write-info-json", "--no-warnings",
                "-o", out_tpl, url,
            ]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
            vtts = sorted(Path(td).glob("*.vtt"))
            if vtts:
                caption_kind = kind
                vtt_text = vtts[0].read_text(encoding="utf-8", errors="replace")
                body = parse_vtt(vtt_text)
                if not body.strip():
                    continue
                meta = {}
                infos = sorted(Path(td).glob("*.info.json"))
                if infos:
                    try:
                        meta = json.loads(infos[0].read_text(encoding="utf-8", errors="replace"))
                    except Exception:
                        meta = {}
                title = meta.get("title") or video_id
                channel = meta.get("channel") or meta.get("uploader") or ""
                dur = meta.get("duration_string") or ""
                header = [f"# {title}", f"- URL: {url}", f"- Source: yt-dlp ({caption_kind})"]
                if channel:
                    header.append(f"- Channel: {channel}")
                if dur:
                    header.append(f"- Duration: {dur}")
                return "\n".join(header) + "\n\n" + body + "\n", f"yt-dlp ({caption_kind})"
            last_err = (r.stderr or r.stdout or "").strip().splitlines()[-1:]
        msg = last_err[0] if last_err else "no captions returned"
        raise RuntimeError(f"yt-dlp failed: {msg}")


def fetch_exa(video_id):
    key = find_exa_key()
    if not key:
        raise RuntimeError("EXA_API_KEY not set (env or ~/.claude.json)")
    url = f"https://www.youtube.com/watch?v={video_id}"
    payload = json.dumps({"urls": [url], "text": True}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.exa.ai/contents",
        data=payload,
        headers={
            "x-api-key": key,
            "Content-Type": "application/json",
            "User-Agent": "youtube-transcript-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        detail = (e.read() or b"")[:200].decode("utf-8", "ignore")
        raise RuntimeError(f"Exa HTTP {e.code}: {detail}")
    except Exception as e:
        raise RuntimeError(f"Exa request failed: {e}")
    results = d.get("results") or []
    text = (results[0].get("text") or "").strip() if results else ""
    if not text:
        raise RuntimeError("Exa returned empty transcript text")
    header = f"<!-- Source: Exa /contents (no timestamps) | URL: {url} -->\n\n"
    return header + text + "\n", "Exa (no timestamps)"


def fetch_transcript(url_or_id, source="auto", lang="en"):
    vid = extract_video_id(url_or_id)
    order = ["yt-dlp", "exa"] if source == "auto" else [source]
    errors = []
    for src in order:
        try:
            if src == "yt-dlp":
                md, label = fetch_ytdlp(vid, lang=lang)
            else:
                md, label = fetch_exa(vid)
            return vid, md, label
        except Exception as e:
            errors.append(f"{src}: {e}")
    raise RuntimeError(" | ".join(errors))


def main():
    ap = argparse.ArgumentParser(description="Fetch a YouTube transcript as Markdown (yt-dlp + Exa fallback).")
    ap.add_argument("video", help="YouTube URL or 11-char video ID")
    ap.add_argument("-o", "--out", help="Output markdown path (default: transcript_<videoId>.md)")
    ap.add_argument("--source", choices=("auto", "yt-dlp", "exa"), default="auto")
    ap.add_argument("--lang", default="en", help="Preferred subtitle language for yt-dlp (default: en)")
    ap.add_argument("--stdout", action="store_true", help="Print transcript to stdout instead of writing a file")
    args = ap.parse_args()
    try:
        vid, md, label = fetch_transcript(args.video, source=args.source, lang=args.lang)
    except Exception as e:
        print(f"youtube-transcript: {e}", file=sys.stderr)
        sys.exit(1)
    if args.stdout:
        sys.stdout.write(md)
        return
    out_path = Path(args.out) if args.out else Path(f"transcript_{vid}.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8", newline="\n")
    print(f"Saved {out_path} ({len(md)} chars, source: {label})")


if __name__ == "__main__":
    main()
