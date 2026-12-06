#!/usr/bin/env python3
"""Self-check for t3-reflect-harvest.py and reflect_boost.py. Uses a throwaway SQLite DB.

    python3 integrations/reflect/t3-reflect-harvest.test.py
"""
import importlib.util
import json
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


boost = load_mod("reflect_boost", HERE / "reflect_boost.py")
harvester = load_mod("t3_reflect_harvest", HERE / "t3-reflect-harvest.py")

# 1. reflect_boost catches real corrections and skips 1-word false positives like "always".
assert boost.detect("always") == "", "bare 'always' should not match"
assert boost.detect("never") == "", "bare 'never' should not match"
assert boost.detect("I don't know where the config is") == "", "epistemic don't know should not match"
assert boost.detect("always run tests before pushing") != ""
assert boost.detect("omg stop doing that every time") != ""
assert boost.detect("Make sure that never happens again") != ""
assert boost.detect("Don't lock out on a single try when unlocking") != ""
assert boost.detect("switch to glm-5.4 everywhere in gauntlet") != ""
assert boost.detect("this is a recurring issue on boot") != ""
assert boost.detect("<task-notification>remember this</task-notification>") == ""

# 2. harvester extracts only real createdBy=='user' prompts and skips delegated/subagent/slash/noise.
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    db = tmp / "statev2.sqlite"
    state = tmp / "harvest.state"
    ws = tmp / "myrepo"
    ws.mkdir()

    conn = sqlite3.connect(db)
    conn.executescript("""
        CREATE TABLE projection_projects (project_id TEXT, workspace_root TEXT);
        CREATE TABLE orchestration_v2_projection_threads (
            thread_id TEXT, project_id TEXT, default_provider TEXT, deleted_at TEXT
        );
        CREATE TABLE orchestration_v2_projection_messages (
            message_id TEXT, thread_id TEXT, role TEXT, created_at TEXT, payload_json TEXT
        );
    """)
    conn.execute("INSERT INTO projection_projects VALUES ('p1', ?)", (str(ws),))
    conn.execute("INSERT INTO orchestration_v2_projection_threads VALUES ('t1', 'p1', 'antigravity', NULL)")
    conn.execute("INSERT INTO orchestration_v2_projection_threads VALUES ('t2', 'p1', 'claudeAgent', '2026-12-01T00:00:00Z')")
    conn.execute("INSERT INTO orchestration_v2_projection_threads VALUES ('t3', 'p1', 'claudeAgent', NULL)")

    t_base = datetime.now(timezone.utc) - timedelta(hours=1)
    ts = lambda mins: (t_base + timedelta(minutes=mins)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    msgs = [
        ("m1", "t1", "user", ts(0), json.dumps({
            "createdBy": "user", "text": "omg never use bare cloc on this repo again"
        })),
        ("m2", "t1", "user", ts(1), json.dumps({
            "createdBy": "user", "delegatedCompletion": {"taskId": "x"}, "text": "never do X"
        })),
        ("m3", "t1", "user", ts(2), json.dumps({
            "createdBy": "user", "senderThreadId": "parent", "text": "always do Y"
        })),
        ("m4", "t1", "user", ts(3), json.dumps({
            "createdBy": "agent", "text": "never do Z"
        })),
        ("m5", "t1", "user", ts(4), json.dumps({
            "createdBy": "user", "text": "/compact"
        })),
        ("m6", "t2", "user", ts(5), json.dumps({
            "createdBy": "user", "text": "never touch deleted thread"
        })),
        ("m7", "t3", "user", ts(6), json.dumps({
            "createdBy": "user", "text": "never double queue claudeAgent prompts"
        })),
    ]
    conn.executemany("INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, ?, ?, ?)", msgs)
    conn.commit()
    conn.close()

    since_before = (t_base - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    rows_all = harvester.fetch_user_prompts(db, since_before)
    assert [r["id"] for r in rows_all] == ["m1", "m7"], rows_all
    rows_no_claude = harvester.fetch_user_prompts(db, since_before, include_claude=False)
    assert [r["id"] for r in rows_no_claude] == ["m1"], rows_no_claude

    # Missing capture script must not write/advance state.
    res_missing = harvester.harvest(db, state, since_hours=24, backfill=True, dry_run=False, cap_script="")
    assert res_missing.get("reason") == "no_capture_script" and not state.exists(), res_missing

    res = harvester.harvest(db, state, since_hours=24, backfill=True, dry_run=True, cap_script="")
    assert res["scanned"] == 2 and res["matched"] == 2 and res["queued"] == 2, res

print("t3-reflect-harvest.test.py: ok")
