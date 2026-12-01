#!/usr/bin/env python3
"""agy PreInvocation hook: send new agy prompts to claude-reflect, so agy learns like Claude Code.

agy hooks get no prompt text, but agy logs every prompt to ~/.gemini/antigravity-cli/history.jsonl.
Each run takes the prompts newer than the last run and pipes each one to claude-reflect's own
capture_learning.py, in the prompt's workspace folder. Corrections typed in agy then land in the same
per-project learnings queue that /reflect reads in Claude Code and in agy. /reflect banks them into
~/.claude/CLAUDE.md, and sync-agy.py copies that file into agy's rules.

Always prints {} (agy needs a JSON object on stdout) and never blocks the turn.
Install: copy hooks.windows.json or hooks.macos.json (kit: integrations/reflect/) to
~/.gemini/config/hooks.json. Use %USERPROFILE% or $HOME in the command: agy does not expand a "~"
in the middle of a hook command on Windows (measured 2026-12-01).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
HISTORY = HOME / ".gemini" / "antigravity-cli" / "history.jsonl"
STATE = HOME / ".gemini" / "antigravity-cli" / "reflect-capture.state"
TAIL_BYTES = 65536  # the newest prompts are at the end; no need to read the whole log


def capture_script():
    for root in (HOME / ".claude", HOME / ".claude-ecc"):
        found = sorted((root / "plugins" / "cache" / "claude-reflect-marketplace" / "claude-reflect")
                       .glob("*/scripts/capture_learning.py"))
        if found:
            return found[-1]
    return None


def recent_entries():
    if not HISTORY.exists():
        return []
    with HISTORY.open("rb") as f:
        f.seek(0, os.SEEK_END)
        start = max(0, f.tell() - TAIL_BYTES)
        f.seek(start)
        lines = f.read().decode("utf-8", errors="replace").splitlines()
    if start > 0:
        lines = lines[1:]  # the seek can land mid-line; a read from byte 0 has no cut line
    entries = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and isinstance(e.get("timestamp"), int):
            entries.append(e)
    return entries


def main():
    sys.stdin.read()  # the payload is not needed
    entries = recent_entries()
    if not entries:
        return
    newest = max(e["timestamp"] for e in entries)
    try:
        last = int(STATE.read_text().strip())
    except (OSError, ValueError):
        STATE.write_text(str(newest))  # first run: start from now, do not replay old history
        return
    if newest <= last:
        return
    script = capture_script()
    boost = Path(__file__).with_name("reflect_boost.py")  # catches the forms claude-reflect misses
    for e in entries:
        text = str(e.get("display") or "")
        if e["timestamp"] <= last or e.get("type") == "slash_command" or not text or text.startswith("/"):
            continue
        workspace = e.get("workspace") or str(HOME)
        if script and Path(workspace).is_dir():
            payload = json.dumps({"prompt": text, "cwd": workspace, "hook_event_name": "UserPromptSubmit"})
            for s in [script] + ([boost] if boost.exists() else []):
                subprocess.run([sys.executable, str(s)], input=payload, text=True,
                               cwd=workspace, capture_output=True, timeout=20)
    STATE.write_text(str(newest))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # a learning hook must never break an agy turn
        pass
    print("{}")
