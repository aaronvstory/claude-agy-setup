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
    python3 ~/.claude/scripts/t3-reflect-harvest.py --stage-review
    python3 ~/.claude/scripts/t3-reflect-harvest.py --ack-review TOKEN
    python3 ~/.claude/scripts/t3-reflect-harvest.py --report
"""
import argparse
import difflib
import hashlib
import importlib.util
import json
import os
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path.home()
DEFAULT_DB = HOME / ".t3" / "userdata" / "statev2.sqlite"
DEFAULT_STATE = HOME / ".claude" / "t3-reflect-harvest.state"
DEFAULT_REVIEW_STATE = HOME / ".claude" / "t3-reflect-review.state"
DEFAULT_PII_TERMS = HOME / ".herenow" / "pii-terms.txt"
LEGACY_MAX_SEEN = 500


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


def read_state(path):
    if not path.exists():
        return {}
    d = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not d.get("last_ts") or not isinstance(d.get("seen"), list):
        raise ValueError("invalid checkpoint")
    for key in ("last_ts", "tracked_since"):
        if key in d:
            datetime.strptime(d[key], "%Y-%m-%dT%H:%M:%S.%fZ")
    return d


def hours_ago(hours):
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(json.dumps(data, indent=2).encode("utf-8"))
    Path(f.name).replace(path)


def save_state(path, last_ts, seen, tracked_since, cycle=None):
    state = {"last_ts": last_ts, "seen": seen, "tracked_since": tracked_since}
    cycles = read_state(path).get("cycles", [])
    if cycle:
        cycles.append(cycle)
    if cycles:
        state["cycles"] = cycles[-120:]
    write_json(path, state)


def fetch_user_prompts(db_path, since_ts, include_claude=True, skipped=None):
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
            ORDER BY m.created_at ASC, m.message_id ASC
            """,
            (since_ts,),
        ).fetchall()
    finally:
        conn.close()
    out = []
    malformed = 0
    for msg_id, created_at, provider, workspace, payload_json in rows:
        if not include_claude and provider == "claudeAgent":
            continue  # Claude Code UserPromptSubmit hooks already run inside T3 Code
        try:
            d = json.loads(payload_json or "null")
        except (TypeError, ValueError):
            d = None
        if isinstance(d, dict) and (d.get("scheduledTaskId") or d.get("delegatedCompletion") or d.get("senderThreadId")):
            continue
        if not isinstance(d, dict) or not d.get("createdBy"):
            malformed += 1
            continue
        if d["createdBy"] != "user":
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
    if malformed:
        if malformed == len(rows):
            raise ValueError("unrecognized T3 message format")
        print(f"t3-reflect: {malformed} unreadable messages", file=sys.stderr)
        if skipped is not None:
            skipped["unreadable"] = malformed
    return out


def scan_window(db_path, state_path, since_hours, backfill, include_claude, skipped=None):
    """Catch up after outages and rescan the overlap for late T3 writes."""
    state = {} if backfill else read_state(state_path)
    cutoff = hours_ago(since_hours)
    cursor = state.get("last_ts", cutoff)
    previous = state.get("seen", [])
    start = min(cutoff, cursor)
    if cursor < cutoff and "tracked_since" in state:
        # After a long outage, keep the overlap from the last successful scan.
        start = min(cursor, state["tracked_since"])
    if not backfill:
        start = min(start, prior_batch(state_path).get("tracked_since", start))
    rows = fetch_user_prompts(db_path, start, skipped=skipped)
    # Older releases kept only the last 500 IDs. Don't replay an evicted
    # prefix when upgrading a busy installation.
    tracked = max(start, state.get("tracked_since", start))
    if "tracked_since" not in state and len(previous) == LEGACY_MAX_SEEN:
        retained = set(previous)
        first = next((r["created_at"] for r in rows if r["id"] in retained), cursor)
        tracked = min(first, cursor)
    # Retain every ID in the overlap, even during a busy day.
    active = {row["id"] for row in rows}
    if not include_claude:
        rows = [r for r in rows if r["provider"] != "claudeAgent"]
    return cursor, [mid for mid in previous if mid in active], tracked, rows


def harvest(db_path, state_path, since_hours=168, backfill=False, dry_run=False, cap_script=None, include_claude=True):
    if not db_path.is_file():
        return {"scanned": 0, "matched": 0, "queued": 0, "reason": "no_db"}
    cap = cap_script if cap_script is not None else capture_script()
    if not dry_run and not cap:
        return {"scanned": 0, "matched": 0, "queued": 0, "reason": "no_capture_script"}

    since_ts, seen_list, tracked, rows = scan_window(db_path, state_path, since_hours, backfill, include_claude)
    seen = set(seen_list)

    boost = load_boost_module()
    ru = load_reflect_utils(cap)
    boost_path = Path(__file__).with_name("reflect_boost.py")

    ws_cache = {}
    queue_cache = {}
    scanned = matched = queued = failed = 0
    newest_ts = since_ts
    advance_ts = True  # stop advancing watermark past the first transient subprocess failure

    for row in rows:
        if row["created_at"] < tracked or row["id"] in seen:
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
            label = "(no-repo)" if Path(ws).resolve() == HOME.resolve() else redact_text(Path(ws).name)
            print(f"[dry-run] ({row['provider']}) {label}: {redact_text(text)[:80]!r}")
            continue

        if not Path(ws).is_dir():
            failed += 1
            newest_ts = min(newest_ts, row["created_at"])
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
            newest_ts = min(newest_ts, row["created_at"])
            advance_ts = False

    if not dry_run and rows:
        save_state(state_path, newest_ts, seen_list, tracked)
    return {"scanned": scanned, "matched": matched, "queued": queued, "failed": failed}


REDACT_PATTERNS = [
    (re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
        r"|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{30,}|xox[abposr]-[A-Za-z0-9-]{10,})\b"
    ), "[REDACTED_KEY]"),
    (re.compile(r"\bBearer\s+(?=[A-Za-z0-9._~+/=-]*[\d._+/=-])[A-Za-z0-9._~+/=-]{12,}", re.I), "Bearer [REDACTED_KEY]"),
    (re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?:/Users/|/home/|[A-Za-z]:[\\/]+Users[\\/]+)[^/\\\s\"']+", re.I), "~"),
    (re.compile(r"(?<![A-Za-z0-9-])(?<![A-Za-z0-9-]\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.ts\.net\b", re.I), "[REDACTED_HOST]"),
    (re.compile(
        r"(?<!\d)(?<!\d\.)(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])|10\.\d{1,3}|192\.168"
        r"|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?!\d)(?!\.\d)"
    ), "[REDACTED_IP]"),
]
FALLBACK_NOISE = re.compile(
    r"\s*(Below is a conversation log|Here is a note offered by a side agent|<task-notification>"
    r"|<cross-session-message|Another Claude session sent a message|This session is being continued"
    r"|\[Artifact comment|Caveat: The messages below|<command-(name|message)>|<local-command)",
    re.I,
)
_PII_TERMS_CACHE = None


def _compile_terms_regex(terms):
    cleaned = sorted({str(t).strip() for t in terms if len(str(t).strip()) >= 2}, key=len, reverse=True)
    if not cleaned:
        return None
    joined = "|".join(re.escape(t) for t in cleaned)
    return re.compile(rf"(?<![A-Za-z0-9])(?:{joined})(?![A-Za-z0-9])", re.I)


def load_pii_terms_regex(path=None):
    global _PII_TERMS_CACHE
    use_default = path is None or path == DEFAULT_PII_TERMS
    target = DEFAULT_PII_TERMS if path is None else Path(path)
    if use_default and _PII_TERMS_CACHE is not None:
        return _PII_TERMS_CACHE or None
    terms = [HOME.name, socket.gethostname().split(".")[0]]
    try:
        for line in target.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s and not s.startswith("#") and len(s) >= 2:
                terms.append(s)
    except FileNotFoundError:
        pass
    except (OSError, UnicodeError) as exc:
        raise SystemExit(f"t3-reflect-harvest: cannot read redaction terms ({type(exc).__name__})")
    rx = _compile_terms_regex(terms)
    if use_default:
        _PII_TERMS_CACHE = rx or False
    return rx


def redact_text(text, extra_terms=None, include_default_terms=True):
    out = text
    for rx, repl in REDACT_PATTERNS:
        out = rx.sub(repl, out)
    if include_default_terms:
        default_rx = load_pii_terms_regex()
        if default_rx:
            out = default_rx.sub("[REDACTED]", out)
    if extra_terms:
        extra_rx = _compile_terms_regex(extra_terms)
        if extra_rx:
            out = extra_rx.sub("[REDACTED]", out)
    return out


def clip_head_tail(text, max_chars):
    max_chars = max(40, int(max_chars))
    if len(text) <= max_chars:
        return text
    marker = " ... "
    budget = max_chars - len(marker)
    head = budget // 3
    tail = budget - head
    return text[:head].rstrip() + marker + text[-tail:].lstrip()


def dump_recent(db_path, state_path, since_hours=12, backfill=False, dry_run=False, include_claude=True, max_prompts=120, max_chars=400, commit=True):
    """Return all clean human prompts since the review watermark, grouped by canonical repo root.

    Designed for LLM-driven Auto-Reflect cycles so subtle durable preferences, rule clarifications,
    and recurring pitfalls are reviewed directly by the model instead of dropped by regex pre-filters.
    """
    if not db_path.is_file():
        return {"count": 0, "deferred": 0, "groups": {}, "reason": "no_db", "_pending_state": None}
    since_ts, seen_list, tracked, rows = scan_window(db_path, state_path, since_hours, backfill, include_claude)
    seen = set(seen_list)
    boost = load_boost_module()

    ws_cache = {}
    groups = {}
    kept = 0
    deferred = 0
    newest_ts = since_ts
    for row in rows:
        if row["created_at"] < tracked or row["id"] in seen:
            continue
        text = row["text"]
        if (boost and boost.is_noise(text)) or (not boost and FALLBACK_NOISE.match(text)):
            if not deferred:
                seen.add(row["id"])
                seen_list.append(row["id"])
                if row["created_at"] > newest_ts:
                    newest_ts = row["created_at"]
            continue
        if kept >= max_prompts:
            newest_ts = min(newest_ts, row["created_at"])
            deferred += 1
            continue
        raw_ws = row["workspace"]
        if raw_ws not in ws_cache:
            ws_cache[raw_ws] = canonical_repo_root(raw_ws)
        ws = ws_cache[raw_ws]
        collapsed = " ".join(text.splitlines()).strip()
        one_line = clip_head_tail(redact_text(collapsed), max_chars)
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

    pending = (state_path, newest_ts, seen_list, tracked) if not dry_run else None
    if commit and pending:
        save_state(*pending)
    return {"count": kept, "deferred": deferred, "groups": groups, "_pending_state": pending}


def pending_file(path):
    return path.with_name(path.name + ".pending")


def revision(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def prior_batch(path):
    try:
        batch = json.loads(pending_file(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return batch if isinstance(batch, dict) and batch.get("base") == revision(path) else {}


def shared_lines(path):
    if path.name != "shared-rules.md":
        raise ValueError("expected shared-rules.md")
    return redact_text(path.read_text(encoding="utf-8-sig")).splitlines()


def shared_changes(path, before):
    after = shared_lines(path)
    changes = []
    for kind, i, j, start, end in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if kind != "equal":
            changes.append({"document": path.name, "line": start + 1, "old_line": i + 1,
                            "before": "\n".join(before[i:j]), "after": "\n".join(after[start:end])})
    return changes


def saved_rule(ref):
    """Read only the exact project or machine-local lines that the reviewer saved."""
    match = re.fullmatch(r"(.+)#L([1-9]\d*)(?:-L([1-9]\d*))?", ref)
    if not match:
        raise ValueError("--saved requires a document and line range, e.g. CLAUDE.md#L4-L5")
    path = Path(match[1]).expanduser()
    allowed = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")
    target = path.resolve()
    if path.name not in allowed or target.name not in allowed or target.parent != path.parent.resolve():
        raise ValueError("unsupported rule document")
    start, end = int(match[2]), int(match[3] or match[2])
    lines = target.read_text(encoding="utf-8-sig").splitlines()
    snippet = "\n".join(lines[start-1:end])
    if end > len(lines) or not snippet.strip():
        raise ValueError("missing or empty rule range")
    parent = path.parent.resolve()
    project = parent.name
    if project == ".claude" and parent != (HOME / ".claude").resolve():
        project = parent.parent.name + "/.claude"
    label = project + "/" + path.name
    return {"document": redact_text(label), "line": start, "before": "", "after": redact_text(snippet)}


def last_prune(cycles):
    return next((c["at"] for c in reversed(cycles) if c.get("prune_checked")), None)


def stage_review(path, result, base, shared=None):
    # A retry may freely replace the ticket. No prompt bodies are persisted.
    _, last_ts, seen, tracked = result["_pending_state"]
    token = secrets.token_hex(12)
    batch = {
        "token": token, "base": base, "last_ts": last_ts, "seen": seen,
        "count": result["count"], "tracked_since": tracked,
    }
    if shared:
        shared = shared.expanduser().resolve()
        try:
            batch["shared"] = "~/" + shared.relative_to(HOME.resolve()).as_posix()
        except ValueError:
            batch["shared"] = str(shared)
        # A retry can arrive after edits landed but before sync finished.
        prior = prior_batch(path)
        batch["before"] = prior["before"] if prior.get("shared") == batch["shared"] else shared_lines(shared)
        previous = last_prune(read_state(path).get("cycles", []))
        due = not previous or previous <= hours_ago(7 * 24) or shared.stat().st_size > 12000
        print(f"shared-rules.md: {shared.stat().st_size} bytes, prune due: {due}")
    write_json(pending_file(path), batch)
    print(f"review-token: {token}")


def acknowledge(path, token, queue_items, saved, prune_checked=False):
    pending = pending_file(path)
    if not pending.is_file():
        raise ValueError("no staged review")
    batch = json.loads(pending.read_text(encoding="utf-8"))
    if batch["token"] != token or batch["base"] != revision(path):
        raise ValueError("stale review, stage again")
    changes = []
    if "shared" in batch:
        shared = Path(batch["shared"]).expanduser()
        changes = shared_changes(shared, batch["before"])
    elif prune_checked:
        raise ValueError("stage with --shared-rules before recording maintenance")
    changes.extend(saved_rule(ref) for ref in saved)
    cycle = {
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "reviewed": batch["count"], "queue_items": queue_items,
        "changes": changes, "prune_checked": prune_checked,
    }
    if "shared" in batch:
        cycle["shared_bytes"] = shared.stat().st_size
    save_state(path, batch["last_ts"], batch["seen"], batch["tracked_since"], cycle)
    pending.unlink()
    print(f"Review recorded: {batch['count']} prompts, {queue_items} queue items, {len(changes)} edits")
    if changes:
        print(json.dumps({"changes": changes}))


def report(db_path, path, hours):
    """Count activity independently of the checkpoint. Never print prompt text."""
    cutoff = hours_ago(hours)
    skipped = {}
    _, previous, tracked, rows = scan_window(db_path, path, hours, False, True, skipped)
    boost = load_boost_module()
    clean = [r for r in rows if not (boost.is_noise(r["text"]) if boost else FALLBACK_NOISE.match(r["text"]))]
    active = [r for r in clean if r["created_at"] >= cutoff]
    seen = set(previous)
    cycles = read_state(path).get("cycles", [])
    checks = [c for c in cycles if c["at"] >= cutoff]
    pruned = last_prune(cycles)
    size = next((c["shared_bytes"] for c in reversed(cycles) if "shared_bytes" in c), 0)
    return {
        "hours": hours, "eligible": len(active),
        "seen_in_window": sum(r["id"] in seen for r in active),
        "pending": sum(r["created_at"] >= tracked and r["id"] not in seen for r in clean),
        "unverified": sum(r["created_at"] < tracked and r["id"] not in seen for r in active) + skipped.get("unreadable", 0),
        "latest_in_window": active[-1]["created_at"] if active else None,
        "staged": pending_file(path).exists(),
        "last_success": cycles[-1]["at"] if cycles else None,
        "checks": len(checks),
        "reviewed": sum(c["reviewed"] for c in checks),
        "queue_items": sum(c["queue_items"] for c in checks),
        "last_prune": pruned, "prune_due": not pruned or pruned <= hours_ago(7 * 24) or size > 12000,
        "changes": [edit for c in checks for edit in c.get("changes", [])],
        "saved": [redact_text(s) for c in checks for s in c.get("saved", [])],  # legacy labels only
    }


def main():
    ap = argparse.ArgumentParser(description="Harvest T3 Code user corrections into claude-reflect queues.")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--state", type=Path, default=DEFAULT_STATE)
    ap.add_argument("--review-state", type=Path, default=DEFAULT_REVIEW_STATE)
    ap.add_argument("--since-hours", type=int, help="Lookback for late arrivals. Also catch up from an older checkpoint.")
    ap.add_argument("--backfill", action="store_true", help="Ignore the checkpoint. Use --dry-run for inspection.")
    ap.add_argument("--skip-claude", action="store_true", help="Skip claudeAgent threads (default scans all providers and deduplicates).")
    ap.add_argument("--include-claude", action="store_false", dest="skip_claude", help=argparse.SUPPRESS)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dump-recent", action="store_true", help="Print and mark new prompts seen immediately (legacy).")
    mode.add_argument("--stage-review", action="store_true", help="Print pending prompts without marking them reviewed.")
    mode.add_argument("--ack-review", metavar="TOKEN", help="Record a completed staged review.")
    mode.add_argument("--report", action="store_true", help="Read-only activity and confirmed review counts (default 24 hours).")
    ap.add_argument("--queue-items", type=int, default=0, help="Number of processed queue items for this review.")
    ap.add_argument("--shared-rules", type=Path, help="Track edits to shared-rules.md from staging through acknowledgement.")
    ap.add_argument("--prune-checked", action="store_true", help="Record a completed weekly review of the shared rules.")
    ap.add_argument("--saved", action="append", default=[], help="Repeat for each saved project or local rule, e.g. CLAUDE.md#L3-L4.")
    ap.add_argument("--max-prompts", type=int, default=120)
    ap.add_argument("--max-chars", type=int, default=400)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.max_prompts < 1 or args.queue_items < 0 or (args.since_hours is not None and args.since_hours < 1):
        ap.error("invalid count or lookback")
    if args.ack_review is None and (args.saved or args.queue_items or args.prune_checked):
        ap.error("--saved, --prune-checked and --queue-items require --ack-review")
    if args.shared_rules and not args.stage_review:
        ap.error("--shared-rules requires --stage-review")
    if (args.stage_review or args.ack_review is not None) and (args.dry_run or args.backfill or args.skip_claude):
        ap.error("staged reviews must cover all providers without --dry-run or --backfill")
    if args.ack_review is not None:
        acknowledge(args.review_state, args.ack_review, args.queue_items, args.saved, args.prune_checked)
        return
    if not args.db.is_file():
        raise SystemExit("t3-reflect: no_db (T3 database missing)")
    if args.report:
        print(json.dumps(report(args.db, args.review_state, args.since_hours or 24)))
        return
    if args.dump_recent or args.stage_review:
        since_hours = args.since_hours or (24 if args.stage_review else 12)
        base = revision(args.review_state) if args.stage_review else None
        res = dump_recent(
            args.db, args.review_state, since_hours, args.backfill, args.dry_run,
            include_claude=not args.skip_claude, max_prompts=args.max_prompts, max_chars=args.max_chars,
            commit=False,
        )
        if res.get("reason"):
            raise SystemExit(f"t3-reflect: {res['reason']}")
        cap_note = f" (capped at {args.max_prompts}, {res['deferred']} deferred)" if res["deferred"] else ""
        print(f"t3-reflect-recent: {res['count']} human prompts across {len(res['groups'])} repos{cap_note}")
        home_resolved = str(HOME.resolve())
        for ws, items in sorted(res["groups"].items()):
            label = "(no-repo)" if str(Path(ws).resolve()) == home_resolved else Path(ws).name
            print(f"\n### {redact_text(label)} ({len(items)})")
            for it in items:
                print(f"- [{it['ts']} {it['provider']}] {it['text']}")
        sys.stdout.flush()
        if args.stage_review:
            stage_review(args.review_state, res, base, args.shared_rules)
        elif res.get("_pending_state"):
            save_state(*res["_pending_state"])
        return
    since_hours = args.since_hours if args.since_hours is not None else 168
    res = harvest(args.db, args.state, since_hours, args.backfill, args.dry_run, include_claude=not args.skip_claude)
    if res.get("reason") or res.get("failed"):
        raise SystemExit(f"t3-reflect: {res.get('reason') or 'capture failed'} (failed={res.get('failed', 0)})")
    print(f"t3-reflect-harvest: scanned {res['scanned']} prompts, matched {res['matched']}, queued {res['queued']}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise SystemExit(f"t3-reflect: {type(exc).__name__} ({redact_text(str(exc))})")
