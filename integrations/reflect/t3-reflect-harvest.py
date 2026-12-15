#!/usr/bin/env python3
"""Harvest human corrections from T3 Code's SQLite DB into claude-reflect queues.

T3 Code runs Antigravity (agy) without plugin hooks and does not write to agy's
history.jsonl, so T3 Neon turns never reach claude-reflect. T3 Code does store
every thread's user messages across all providers (antigravity, claudeAgent,
oh-my-pi, codex) in ~/.t3/userdata/statev2.sqlite.

This script reads new human prompts (createdBy == "user", skipping delegated/
subagent messages and harness noise), normalizes git worktrees to the main repo
root, skips prompts already in the target queue, and pipes them through
claude-reflect's capture_learning.py + reflect_boost.py.

Usage:
    python3 ~/.claude/scripts/t3-reflect-harvest.py
    python3 ~/.claude/scripts/t3-reflect-harvest.py --since-hours 168 --dry-run
"""
import argparse
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path.home()
DEFAULT_DB = HOME / ".t3" / "userdata" / "statev2.sqlite"
DEFAULT_STATE = HOME / ".claude" / "t3-reflect-harvest.state"
DEFAULT_REVIEW_STATE = HOME / ".claude" / "t3-reflect-review.state"
MAX_SEEN = 500


def capture_script():
    for root in (HOME / ".claude", HOME / ".claude-ecc"):
        found = sorted(
            (root / "plugins" / "cache" / "claude-reflect-marketplace" / "claude-reflect")
            .glob("*/scripts/capture_learning.py")
        )
        if found:
            return found[-1]
    return None


def load_boost_module():
    p = Path(__file__).with_name("reflect_boost.py")
    if not p.is_file():
        return None
    spec = importlib.util.spec_from_file_location("reflect_boost", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_reflect_utils(cap_script):
    if not cap_script:
        return None
    scripts_dir = str(cap_script.parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from lib import reflect_utils as ru
    return ru


def canonical_repo_root(workspace):
    """Map a git worktree back to the main checkout so queues never split per worktree."""
    if not workspace:
        return str(HOME)
    ws = Path(workspace)
    if not ws.is_dir():
        return str(HOME)
    try:
        r = subprocess.run(
            ["git", "-C", str(ws), "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, timeout=3,
        )
        if r.returncode == 0:
            raw = r.stdout.strip()
            common = Path(raw) if os.path.isabs(raw) else (ws / raw)
            common = common.resolve()
            if common.name == ".git" and common.parent.is_dir():
                return str(common.parent)
    except (OSError, subprocess.SubprocessError):
        pass
    return str(ws)


def existing_messages(ru, workspace):
    try:
        qpath = ru.get_queue_path(workspace)
        items = ru.load_queue_at(qpath) if qpath.exists() else []
        return {str(i.get("message", "")).strip().lower() for i in items}
    except Exception:
        return set()


def load_state(path, since_hours, backfill):
    if not backfill and path.is_file():
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(d, dict) and d.get("last_ts"):
                return d["last_ts"], list(d.get("seen", []))
        except (OSError, ValueError):
            pass
    cutoff = datetime.now(timezone.utc) - timedelta(hours=since_hours)
    return cutoff.strftime("%Y-%m-%dT%H:%M:%S.000Z"), []


def save_state(path, last_ts, seen):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp.{os.getpid()}")
    tmp.write_text(json.dumps({"last_ts": last_ts, "seen": seen[-MAX_SEEN:]}, indent=2), encoding="utf-8")
    tmp.replace(path)


def fetch_user_prompts(db_path, since_ts, include_claude=True):
    uri = db_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        cur = conn.cursor()
        rows = cur.execute(
            """
            SELECT m.message_id, m.created_at, t.default_provider, p.workspace_root, m.payload_json
            FROM orchestration_v2_projection_messages m
            JOIN orchestration_v2_projection_threads t ON m.thread_id = t.thread_id
            LEFT JOIN projection_projects p ON t.project_id = p.project_id
            WHERE m.role = 'user' AND t.deleted_at IS NULL AND m.created_at >= ?
            ORDER BY m.created_at ASC
            """,
            (since_ts,),
        ).fetchall()
    finally:
        conn.close()
    out = []
    for msg_id, created_at, provider, workspace, payload_json in rows:
        if not include_claude and provider == "claudeAgent":
            continue  # Claude Code UserPromptSubmit hooks already run inside T3 Code
        try:
            d = json.loads(payload_json or "{}")
        except ValueError:
            continue
        if d.get("createdBy") != "user":
            continue
        if d.get("delegatedCompletion") or d.get("senderThreadId"):
            continue
        text = str(d.get("text") or "").strip()
        if not text or text.startswith("/"):
            continue
        out.append({
            "id": msg_id,
            "created_at": created_at,
            "provider": provider or "",
            "workspace": workspace or "",
            "text": text,
        })
    return out


def harvest(db_path, state_path, since_hours=168, backfill=False, dry_run=False, cap_script=None, include_claude=True):
    if not db_path.is_file():
        return {"scanned": 0, "matched": 0, "queued": 0, "reason": "no_db"}
    cap = cap_script if cap_script is not None else capture_script()
    if not dry_run and not cap:
        return {"scanned": 0, "matched": 0, "queued": 0, "reason": "no_capture_script"}

    since_ts, seen_list = load_state(state_path, since_hours, backfill)
    seen = set(seen_list)
    rows = fetch_user_prompts(db_path, since_ts, include_claude=include_claude)

    boost = load_boost_module()
    ru = load_reflect_utils(cap)
    boost_path = Path(__file__).with_name("reflect_boost.py")

    ws_cache = {}
    queue_cache = {}
    scanned = matched = queued = failed = 0
    newest_ts = since_ts
    advance_ts = True  # stop advancing watermark past the first transient subprocess failure

    for row in rows:
        if row["id"] in seen:
            continue
        text = row["text"]
        if boost and boost.is_noise(text):
            seen.add(row["id"])
            seen_list.append(row["id"])
            if advance_ts and row["created_at"] > newest_ts:
                newest_ts = row["created_at"]
            continue
        scanned += 1

        # Quick pre-filter so non-correction prompts never spawn a subprocess.
        is_hit = False
        if ru and ru.should_include_message(text) and ru.detect_patterns(text)[0]:
            is_hit = True
        elif boost and boost.detect(text):
            is_hit = True
        if not is_hit:
            seen.add(row["id"])
            seen_list.append(row["id"])
            if advance_ts and row["created_at"] > newest_ts:
                newest_ts = row["created_at"]
            continue
        matched += 1

        raw_ws = row["workspace"]
        if raw_ws not in ws_cache:
            ws_cache[raw_ws] = canonical_repo_root(raw_ws)
        ws = ws_cache[raw_ws]

        if ru:
            if ws not in queue_cache:
                queue_cache[ws] = existing_messages(ru, ws)
            norm = text.strip().lower()
            if norm in queue_cache[ws]:
                seen.add(row["id"])
                seen_list.append(row["id"])
                if advance_ts and row["created_at"] > newest_ts:
                    newest_ts = row["created_at"]
                continue
            queue_cache[ws].add(norm)

        if dry_run:
            queued += 1
            print(f"[dry-run] ({row['provider']}) {Path(ws).name}: {text[:80]!r}")
            continue

        if not Path(ws).is_dir():
            failed += 1
            advance_ts = False
            continue

        payload = json.dumps({"prompt": text, "cwd": ws, "hook_event_name": "UserPromptSubmit"})
        scripts = [cap] + ([boost_path] if boost_path.is_file() else [])
        ok = True
        for s in scripts:
            try:
                r = subprocess.run(
                    [sys.executable, str(s)],
                    input=payload, text=True, cwd=ws, capture_output=True, timeout=20,
                )
                if r.returncode != 0:
                    ok = False
                    break
            except (OSError, subprocess.SubprocessError):
                ok = False
                break
        if ok:
            queued += 1
            seen.add(row["id"])
            seen_list.append(row["id"])
            if advance_ts and row["created_at"] > newest_ts:
                newest_ts = row["created_at"]
        else:
            failed += 1
            advance_ts = False

    if not dry_run and rows:
        save_state(state_path, newest_ts, seen_list)
    return {"scanned": scanned, "matched": matched, "queued": queued, "failed": failed}


def dump_recent(db_path, state_path, since_hours=12, backfill=False, dry_run=False, include_claude=True, max_prompts=120, max_chars=400):
    """Return all clean human prompts since the review watermark, grouped by canonical repo root.

    Designed for LLM-driven Auto-Reflect cycles so subtle durable preferences, rule clarifications,
    and recurring pitfalls are reviewed directly by the model instead of dropped by regex pre-filters.
    """
    if not db_path.is_file():
        return {"count": 0, "groups": {}, "reason": "no_db"}
    since_ts, seen_list = load_state(state_path, since_hours, backfill)
    seen = set(seen_list)
    rows = fetch_user_prompts(db_path, since_ts, include_claude=include_claude)
    boost = load_boost_module()

    ws_cache = {}
    groups = {}
    kept = 0
    newest_ts = since_ts
    for row in rows:
        if row["id"] in seen:
            continue
        text = row["text"]
        if boost and boost.is_noise(text):
            seen.add(row["id"])
            seen_list.append(row["id"])
            if row["created_at"] > newest_ts:
                newest_ts = row["created_at"]
            continue
        raw_ws = row["workspace"]
        if raw_ws not in ws_cache:
            ws_cache[raw_ws] = canonical_repo_root(raw_ws)
        ws = ws_cache[raw_ws]
        one_line = " ".join(text.splitlines()).strip()
        if len(one_line) > max_chars:
            one_line = one_line[: max_chars - 3].rstrip() + "..."
        groups.setdefault(ws, []).append({
            "ts": row["created_at"][:16],
            "provider": row["provider"],
            "text": one_line,
        })
        seen.add(row["id"])
        seen_list.append(row["id"])
        if row["created_at"] > newest_ts:
            newest_ts = row["created_at"]
        kept += 1
        if kept >= max_prompts:
            break

    if not dry_run and rows:
        save_state(state_path, newest_ts, seen_list)
    return {"count": kept, "groups": groups}


def main():
    ap = argparse.ArgumentParser(description="Harvest T3 Code user corrections into claude-reflect queues.")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--state", type=Path, default=DEFAULT_STATE)
    ap.add_argument("--review-state", type=Path, default=DEFAULT_REVIEW_STATE)
    ap.add_argument("--since-hours", type=int, default=168)
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--skip-claude", action="store_true", help="Skip claudeAgent threads (default scans all providers and deduplicates).")
    ap.add_argument("--include-claude", action="store_false", dest="skip_claude", help=argparse.SUPPRESS)
    ap.add_argument("--dump-recent", action="store_true", help="Print all clean human prompts since the review watermark, grouped by repo, for LLM review.")
    ap.add_argument("--max-prompts", type=int, default=120)
    ap.add_argument("--max-chars", type=int, default=400)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.dump_recent:
        res = dump_recent(
            args.db, args.review_state, args.since_hours, args.backfill, args.dry_run,
            include_claude=not args.skip_claude, max_prompts=args.max_prompts, max_chars=args.max_chars,
        )
        print(f"t3-reflect-recent: {res['count']} human prompts across {len(res['groups'])} repos")
        for ws, items in sorted(res["groups"].items()):
            print(f"\n### {Path(ws).name} ({len(items)})")
            for it in items:
                print(f"- [{it['ts']} {it['provider']}] {it['text']}")
        return
    res = harvest(args.db, args.state, args.since_hours, args.backfill, args.dry_run, include_claude=not args.skip_claude)
    print(f"t3-reflect-harvest: scanned {res['scanned']} prompts, matched {res['matched']}, queued {res['queued']}")


if __name__ == "__main__":
    main()
