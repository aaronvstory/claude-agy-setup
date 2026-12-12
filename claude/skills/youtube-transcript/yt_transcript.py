#!/usr/bin/env python3
"""Fetch a YouTube video transcript as clean Markdown (yt-dlp timestamps first, Exa fallback).

Usage:
    python3 yt_transcript.py "<youtube-url-or-id>" [-o transcript.md] [--source auto|yt-dlp|exa] [--lang en]

Sources:
    yt-dlp  Free, local, returns [mm:ss] / [h:mm:ss] timestamps from manual or auto captions.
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
    r"(?:(?:youtube(?:-nocookie)?\.com/(?:watch/?\?.*?\bv=|shorts/|live/|embed/|v/)|youtu\.be/))([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])"
    r"|^([A-Za-z0-9_-]{11})$",
    re.I,
)
VTT_TIME_RE = re.compile(r"^\s*(?:(\d{1,2}):)?(\d{2}):(\d{2})[.,]\d+\s*-->\s*")
VTT_TAG_RE = re.compile(r"<[^>]+>")


def extract_video_id(raw):
    m = VIDEO_ID_RE.search((raw or "").strip())
    if not m:
        raise ValueError(f"not a recognized YouTube URL or 11-char video ID: {raw!r}")
    return m.group(1) or m.group(2)


def _fmt_ts(h, m, s):
    hrs, mins, secs = int(h or 0), int(m), int(s)
    if hrs > 0:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def parse_vtt(vtt_text, block_seconds=30, auto=True):
    """Parse WebVTT into clean timestamped paragraphs.

    Splits on blank-line cue blocks so NOTE/STYLE/REGION blocks and cue identifiers never leak
    into the transcript. For YouTube auto-captions (auto=True), deduplicates rolling 2-line cues.
    """
    raw_blocks = re.split(r"\r?\n\s*\r?\n", (vtt_text or "").strip())
    deduped = []
    recent = []  # last few emitted lines for rolling auto-caption overlap suppression

    for block in raw_blocks:
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        first = lines[0]
        if first.startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        # Find the timing line (index 0, or index 1 after an optional cue identifier).
        time_idx = None
        for idx in range(min(2, len(lines))):
            if VTT_TIME_RE.match(lines[idx]):
                time_idx = idx
                break
        if time_idx is None:
            continue
        m = VTT_TIME_RE.match(lines[time_idx])
        h, mm, ss = m.group(1), m.group(2), m.group(3)
        cur_sec = int(h or 0) * 3600 + int(mm) * 60 + int(ss)
        cur_ts = _fmt_ts(h, mm, ss)

        for raw_line in lines[time_idx + 1:]:
            cleaned = html.unescape(VTT_TAG_RE.sub("", raw_line))
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            if not cleaned:
                continue
            if auto:
                if cleaned in recent:
                    continue
                if recent and " " in recent[-1] and cleaned.startswith(recent[-1]):
                    addition = cleaned[len(recent[-1]):].strip()
                    recent[-1] = cleaned
                    if addition:
                        deduped.append((cur_sec, cur_ts, addition))
                    continue
                recent.append(cleaned)
                if len(recent) > 3:
                    recent.pop(0)
            deduped.append((cur_sec, cur_ts, cleaned))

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


def _valid_key(val):
    if not isinstance(val, str):
        return ""
    s = val.strip()
    if len(s) < 12 or s.startswith("${") or s.upper().startswith(("YOUR_", "PUT-", "REPLACE", "PASTE_")):
        return ""
    return s


def _extract_exa_key_from_servers(servers):
    if not isinstance(servers, dict):
        return ""
    exa = servers.get("exa")
    if not isinstance(exa, dict):
        return ""
    for candidate in (
        (exa.get("env") or {}).get("EXA_API_KEY"),
        (exa.get("headers") or {}).get("x-api-key"),
        (exa.get("headers") or {}).get("X-API-Key"),
    ):
        k = _valid_key(candidate)
        if k:
            return k
    return ""


def find_exa_key(claude_json_path=None):
    k = _valid_key(os.environ.get("EXA_API_KEY", ""))
    if k:
        return k
    cj = Path(claude_json_path) if claude_json_path else (Path.home() / ".claude.json")
    if cj.is_file():
        try:
            d = json.loads(cj.read_text(encoding="utf-8"))
        except Exception:
            return ""
        k = _extract_exa_key_from_servers(d.get("mcpServers"))
        if k:
            return k
        for proj in (d.get("projects") or {}).values():
            if isinstance(proj, dict):
                k = _extract_exa_key_from_servers(proj.get("mcpServers"))
                if k:
                    return k
    return ""


def _pick_vtt(vtts, lang_order):
    """Pick the VTT matching the preferred language order instead of lexicographic sort."""
    by_name = {p.name.lower(): p for p in vtts}
    for lang in lang_order:
        suffix = f".{lang.lower()}.vtt"
        for name, path in by_name.items():
            if name.endswith(suffix):
                return path
    return sorted(vtts)[0]


def fetch_ytdlp(video_id, lang="en"):
    exe = shutil.which("yt-dlp")
    if not exe:
        raise RuntimeError("yt-dlp not found on PATH")
    url = f"https://www.youtube.com/watch?v={video_id}"
    lang_order = [lang, f"{lang}-US", f"{lang}-GB"]
    last_err = "no captions returned"

    for flag, kind, is_auto in (
        ("--write-sub", "manual captions", False),
        ("--write-auto-sub", "auto captions", True),
    ):
        with tempfile.TemporaryDirectory() as td:
            out_tpl = str(Path(td) / "%(id)s.%(ext)s")
            cmd = [
                exe, "--skip-download", flag, "--sub-lang", ",".join(lang_order),
                "--sub-format", "vtt", "--write-info-json", "--no-warnings",
                "-o", out_tpl, url,
            ]
            r = subprocess.run(
                cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=45,
            )
            vtts = list(Path(td).glob("*.vtt"))
            if vtts:
                chosen = _pick_vtt(vtts, lang_order)
                vtt_text = chosen.read_text(encoding="utf-8", errors="replace")
                body = parse_vtt(vtt_text, auto=is_auto)
                if not body.strip():
                    last_err = f"{kind} file was empty after parsing"
                    continue
                meta = {}
                infos = sorted(Path(td).glob("*.info.json"))
                if infos:
                    try:
                        meta = json.loads(infos[0].read_text(encoding="utf-8"))
                    except Exception:
                        meta = {}
                title = meta.get("title") or video_id
                channel = meta.get("channel") or meta.get("uploader") or ""
                dur = meta.get("duration_string") or ""
                header = [f"# {title}", f"- URL: {url}", f"- Source: yt-dlp ({kind})"]
                if channel:
                    header.append(f"- Channel: {channel}")
                if dur:
                    header.append(f"- Duration: {dur}")
                return "\n".join(header) + "\n\n" + body + "\n", f"yt-dlp ({kind})"
            lines = (r.stderr or r.stdout or "").strip().splitlines()
            if lines:
                last_err = lines[-1]
            if r.returncode != 0:
                break  # network/auth/video-unavailable error will fail identically on auto-sub pass
    raise RuntimeError(f"yt-dlp failed: {last_err}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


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
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=30) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Exa HTTP {e.code} ({e.reason})")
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


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fetch a YouTube transcript as Markdown (yt-dlp + Exa fallback).")
    ap.add_argument("video", help="YouTube URL or 11-char video ID")
    ap.add_argument("-o", "--out", help="Output markdown path (default: transcript_<videoId>.md)")
    ap.add_argument("--source", choices=("auto", "yt-dlp", "exa"), default="auto")
    ap.add_argument("--lang", default="en", help="Preferred subtitle language for yt-dlp (default: en)")
    ap.add_argument("--stdout", action="store_true", help="Print transcript to stdout instead of writing a file")
    args = ap.parse_args(argv)
    try:
        vid, md, label = fetch_transcript(args.video, source=args.source, lang=args.lang)
        if args.stdout:
            sys.stdout.write(md)
            return 0
        out_path = Path(args.out) if args.out else Path(f"transcript_{vid}.md")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
        print(f"Saved {out_path} ({len(md)} chars, source: {label})")
        return 0
    except Exception as e:
        print(f"youtube-transcript: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
