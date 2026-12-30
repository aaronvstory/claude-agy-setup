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
assert boost.detect("I don't really know where the config is") == "", "adverb + epistemic don't should not match"
assert boost.detect("never mind, just try again") == "", "never mind across clause should not match"
assert boost.detect("I never said that; try again") == "", "never said across clause should not match"
assert boost.detect("why is the test still failing?") == "", "debugging question should not match"
assert boost.detect("Make sure the build passes then open a PR") == "", "routine make-sure task should not match"
assert boost.detect("can you make sure this compiles") == "", "routine compile check should not match"
assert boost.detect("switch to the all-in-one installer") == "", "all-in-one should not trigger switch-all"
assert boost.detect("better not use cloc at all") == "", "at all should not trigger switch-all"
assert boost.detect("always run tests before pushing") != ""
assert boost.detect("omg stop doing that every time") != ""
assert boost.detect("Make sure that never happens again") != ""
assert boost.detect("make sure the mac gets the newest release too") != ""
assert boost.detect("Don't lock out on a single try when unlocking") != ""
assert boost.detect("some note\nDon't lock out on a single try") != ""
assert boost.detect("switch to glm-5.4 everywhere in gauntlet") != ""
assert boost.detect("this is a recurring issue on boot") != ""
assert boost.detect("like i said don't let anyone bypass the guard") != ""
assert boost.detect("why r we running all that on openrouter instead of apikey fun") != ""
assert boost.detect("the opus rule is meant for official anthropic apis not agy") != ""
assert boost.detect("is this flag meant to only work on mac?") == "", "question should not trigger clarify-rule"
assert boost.detect("that can't happen because the lock is held") == "", "ordinary explanation should not trigger dont-ever"
assert boost.detect("opening in a generic window should never happen") != ""
assert boost.detect("that should never happen when opening a window") != ""
assert boost.detect("why do you use a Map instead of an object here?") == "", "question should not trigger why-instead"
assert boost.detect("the build keeps failing on CI, can you look at the logs") == "", "CI bug report should not trigger keeps-happening"
assert boost.detect("this branch should never happen in practice, add an assert") == "", "code comment should not trigger should-never"
assert boost.detect("that can't happen again once the lock is held") == "", "explanation should not trigger dont-ever or recurring"
assert boost.detect("this keeps happening whenever I plug in the drive") != ""
assert boost.detect("we need to update deepseek everywhere on mac and windows") != ""
assert boost.detect("I'd rather have one script that handles everything") != ""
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

    t_base = datetime.now(timezone.utc) - timedelta(hours=2)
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

    # Verify CLI accepts both --skip-claude and deprecated --include-claude without error.
    import subprocess, sys
    for flag in ("--skip-claude", "--include-claude"):
        cp = subprocess.run(
            [sys.executable, str(HERE / "t3-reflect-harvest.py"), "--db", str(db), "--state", str(state),
             "--since-hours", "24", "--backfill", "--dry-run", flag],
            capture_output=True, text=True, check=False,
        )
        assert cp.returncode == 0, f"{flag} failed: {cp.stderr}"
    assert "matched 1" in subprocess.run(
        [sys.executable, str(HERE / "t3-reflect-harvest.py"), "--db", str(db), "--state", str(state),
         "--since-hours", "24", "--backfill", "--dry-run", "--skip-claude"],
        capture_output=True, text=True, check=True,
    ).stdout

    # Verify queue-level dedup skips prompts already present in the queue file.
    class FakeRU:
        def should_include_message(self, text): return True
        def detect_patterns(self, text): return ([], None)
        def get_queue_path(self, ws): return Path(ws) / "queue.json"
        def load_queue_at(self, p): return json.loads(p.read_text(encoding="utf-8"))
    (ws / "queue.json").write_text(json.dumps([{"message": "never double queue claudeAgent prompts"}]), encoding="utf-8")
    orig_loader = harvester.load_reflect_utils
    try:
        harvester.load_reflect_utils = lambda cap: FakeRU()
        res_dedup = harvester.harvest(db, state, since_hours=24, backfill=True, dry_run=True, cap_script="")
        assert res_dedup["matched"] == 2 and res_dedup["queued"] == 1, res_dedup
    finally:
        harvester.load_reflect_utils = orig_loader

    # Verify --dump-recent returns all clean human prompts, redacts secrets/paths, keeps tail, and advances watermark.
    rstate = tmp / "review.state"
    d1 = harvester.dump_recent(db, rstate, since_hours=24, backfill=True, dry_run=True)
    assert d1["count"] == 2 and not rstate.exists(), d1
    d2 = harvester.dump_recent(db, rstate, since_hours=24, backfill=True, dry_run=False)
    assert d2["count"] == 2 and rstate.exists(), d2
    d3 = harvester.dump_recent(db, rstate, since_hours=24, backfill=False, dry_run=False)
    assert d3["count"] == 0, d3
    harvester.dump_recent(db, rstate, include_claude=False)
    assert harvester.dump_recent(db, rstate)["count"] == 0, "provider filter lost reviewed IDs"

    # A broken source must not look like an uneventful six-hour check.
    review = tmp / "cycle.state"
    def cli(*flags, source=db, ok=True):
        p = subprocess.run(
            [sys.executable, "-B", str(HERE / "t3-reflect-harvest.py"), "--db", str(source),
             "--review-state", str(review), *flags], capture_output=True, text=True,
        )
        assert (p.returncode == 0) == ok, (p.returncode, p.stderr, p.stdout[:80])
        return p.stdout

    for mode in ("--dry-run", "--dump-recent", "--report"):
        assert "0 prompts" not in cli(mode, source=tmp / "missing.sqlite", ok=False)

    # Interrupting a scheduled review must leave its prompts available. Only the
    # acknowledged batch counts, even if messages arrive while it is being read.
    rules = tmp / "shared-rules.md"
    rules.write_text("# Shared\n- Old build advice\n- Keep this\n", encoding="utf-8")
    def stage():
        out = cli("--stage-review", "--shared-rules", str(rules))
        assert "2 human prompts" in out
        return out.split("review-token: ")[1].split()[0]

    abandoned = stage()
    assert harvester.report(db, review, 1)["pending"] == 2, "staged rows aged out before retry"
    token = stage()
    cli("--ack-review", abandoned, ok=False)
    assert not review.exists()
    # Topic labels and clipping previously hid the actual rule changes.
    doc = ws / "CLAUDE.md"
    doc.write_text("# Project\n- Test upgrades\n  on both platforms.\n", encoding="utf-8")
    rule = "- Keep builds reproducible. " + "Preserve the build inputs. " * 5 + "Verify the result."
    rules.write_text("# Shared\n" + rule + "\n- Keep this\n", encoding="utf-8")
    cli("--ack-review", token, "--saved", str(doc) + "#L99", ok=False)
    # Restaging after a failed sync must retain the original before-image.
    token = cli("--stage-review", "--shared-rules", str(rules)).split("review-token: ")[1].split()[0]
    assert not review.exists()
    with sqlite3.connect(db) as conn:
        conn.execute("INSERT INTO orchestration_v2_projection_messages VALUES (?,?,?,?,?)",
                     ("late", "t1", "user", ts(3), json.dumps({"createdBy": "user", "text": "late arrival"})))
    conn.close()
    cli("--ack-review", token, "--queue-items", "1", "--saved", str(doc) + "#L2-L3", "--prune-checked")
    cli("--ack-review", token, ok=False)
    snapshot = review.read_bytes()
    report = json.loads(cli("--report"))
    assert report["eligible"] == 3 and report["pending"] == 1, report
    assert report["reviewed"] == 2 and report["queue_items"] == 1, report
    shared, project = report["changes"]
    assert shared["before"] == "- Old build advice" and shared["after"] == rule
    assert shared["line"] == 2 and "Keep this" not in shared["after"]
    assert project["document"] == "myrepo/CLAUDE.md" and project["line"] == 2
    assert project["after"] == "- Test upgrades\n  on both platforms."
    assert report["last_prune"] and not report["prune_due"]
    assert b"late arrival" not in snapshot and b"bare cloc" not in snapshot
    assert review.read_bytes() == snapshot
    late = cli("--stage-review")
    assert "1 human prompt" in late and "late arrival" in late
    cli("--ack-review", late.split("review-token: ")[1].split()[0])
    report = json.loads(cli("--report"))
    assert report["pending"] == 0 and report["reviewed"] == 3, report
    assert "0 human prompts" in cli("--stage-review")

    # On upgrade, IDs evicted by the old cap are unverifiable. Do not count
    # them as pending or replay them after the next successful batch.
    capped = tmp / "capped.state"
    original_cap = harvester.LEGACY_MAX_SEEN
    harvester.LEGACY_MAX_SEEN = 2
    try:
        capped.write_text(json.dumps({"last_ts": ts(4), "seen": ["late", "m7"]}))
        first = harvester.report(db, capped, 24)
        assert first["pending"] == 0 and first["unverified"] == 1, first
        with sqlite3.connect(db) as conn:
            conn.execute("INSERT INTO orchestration_v2_projection_messages VALUES (?,?,?,?,?)",
                         ("new", "t1", "user", ts(8), json.dumps({"createdBy": "user", "text": "next"})))
        conn.close()
        assert harvester.dump_recent(db, capped)["count"] == 1
        assert harvester.dump_recent(db, capped)["count"] == 0
    finally:
        harvester.LEGACY_MAX_SEEN = original_cap

    # Verify deferred prompts are never lost when trailing noise has a newer timestamp.
    db_def = tmp / "deferred.sqlite"
    rstate_def = tmp / "review_def.state"
    c2 = sqlite3.connect(db_def)
    c2.executescript("""
        CREATE TABLE projection_projects (project_id TEXT, workspace_root TEXT);
        CREATE TABLE orchestration_v2_projection_threads (
            thread_id TEXT, project_id TEXT, default_provider TEXT, deleted_at TEXT
        );
        CREATE TABLE orchestration_v2_projection_messages (
            message_id TEXT, thread_id TEXT, role TEXT, created_at TEXT, payload_json TEXT
        );
    """)
    c2.execute("INSERT INTO projection_projects VALUES ('p1', ?)", (str(ws),))
    c2.execute("INSERT INTO orchestration_v2_projection_threads VALUES ('t1', 'p1', 'antigravity', NULL)")
    c2.executemany("INSERT INTO orchestration_v2_projection_messages VALUES (?, ?, ?, ?, ?)", [
        ("d1", "t1", "user", ts(0), json.dumps({"createdBy": "user", "text": "first prompt to keep"})),
        ("d2", "t1", "user", ts(1), json.dumps({"createdBy": "user", "text": "second prompt deferred"})),
        ("d3", "t1", "user", ts(2), json.dumps({"createdBy": "user", "text": "<task-notification>trailing noise</task-notification>"})),
    ])
    c2.commit()
    c2.close()
    dr1 = harvester.dump_recent(db_def, rstate_def, since_hours=24, backfill=True, dry_run=False, max_prompts=1)
    assert dr1["count"] == 1 and dr1["deferred"] == 1, dr1
    dr2 = harvester.dump_recent(db_def, rstate_def, since_hours=24, backfill=False, dry_run=False, max_prompts=1)
    assert dr2["count"] == 1 and dr2["deferred"] == 0, dr2
    assert any("second prompt deferred" in it["text"] for items in dr2["groups"].values() for it in items), dr2
    dr3 = harvester.dump_recent(db_def, rstate_def, since_hours=24, backfill=False, dry_run=False, max_prompts=1)
    assert dr3["count"] == 0 and dr3["deferred"] == 0, dr3

    redacted = harvester.redact_text(
        "key sk-1234567890abcdef1234 pat github_pat_1234567890abcdef1234567890 "
        "gkey AIzaSyDummyKey1234567890123456789012 slack xoxb-1234567890-abcdef1234 "
        "auth Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig prose the bearer of bad news "
        "mail a@b.com mac /Users/alice/foo win c:\\users\\bob\\bar json C:\\\\Users\\\\carol\\\\code "
        "host box-1.tail114f7c.ts.net dot ...box-2.tail114f7c.ts.net "
        "ts 100.77.127.106 lan 192.168.50.127. corp 10.0.0.5 priv 172.16.1.9 "
        "local 127.0.0.1 ver v1.10.9.8.7.2 custom SECRETBOX",
        extra_terms=["secretbox"],
        include_default_terms=False,
    )
    for leaked in (
        "sk-1234", "github_pat_", "AIzaSy", "xoxb-", "eyJhbGci", "a@b.com",
        "alice", "bob", "carol", "tail114f7c.ts.net", "box-1.", "box-2.",
        "100.77.127.106", "192.168.50.127", "10.0.0.5", "172.16.1.9", "SECRETBOX",
    ):
        assert leaked not in redacted, f"leaked {leaked!r} in {redacted!r}"
    assert "127.0.0.1" in redacted and "v1.10.9.8.7.2" in redacted, redacted
    assert "the bearer of bad news" in redacted, redacted

    # Verify extra_terms merges with default PII terms rather than suppressing them.
    pii_file = tmp / "pii-terms.txt"
    pii_file.write_text("# comment\ndefaultsecret\n", encoding="utf-8")
    orig_pii_path, orig_pii_cache = harvester.DEFAULT_PII_TERMS, harvester._PII_TERMS_CACHE
    try:
        harvester.DEFAULT_PII_TERMS = pii_file
        harvester._PII_TERMS_CACHE = None
        merged = harvester.redact_text("has defaultsecret and extrasecret", extra_terms=["extrasecret"])
        assert "defaultsecret" not in merged and "extrasecret" not in merged, merged
    finally:
        harvester.DEFAULT_PII_TERMS = orig_pii_path
        harvester._PII_TERMS_CACHE = orig_pii_cache

    import time
    t0 = time.monotonic()
    _ = harvester.redact_text("a." * 20000, include_default_terms=False)
    _ = harvester.redact_text("1." * 20000, include_default_terms=False)
    elapsed = time.monotonic() - t0
    assert elapsed < 0.5, f"redact_text too slow on dotted strings: {elapsed:.2f}s"

    clipped = harvester.clip_head_tail("intro " + ("x" * 200) + " always run tests", 80)
    assert "always run tests" in clipped and len(clipped) <= 80, clipped

print("t3-reflect-harvest.test.py: ok")
