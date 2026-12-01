#!/usr/bin/env python3
"""gauntlet-stats.py: running scoreboard of the /gauntlet reviewers. macOS and Windows.

Log one run (one JSON object per reviewer, as a list):
    python3 ~/.claude/scripts/gauntlet-stats.py add '[{"run": "...", "source": "glm", ...}, ...]'
Show totals:
    python3 ~/.claude/scripts/gauntlet-stats.py            # all runs
    python3 ~/.claude/scripts/gauntlet-stats.py --last 10  # last 10 runs

Row fields: run, source, findings, confirmed, false_pos, unique, secs (required);
model, crit_high, cost (USD) (optional). Definitions are in ~/.claude/commands/gauntlet.md, Step 4.
Ledger: ~/.claude/gauntlet-ledger.jsonl (GAUNTLET_LEDGER overrides, for tests).
"""
import json, os, sys
from collections import defaultdict

LEDGER = os.environ.get("GAUNTLET_LEDGER") or os.path.join(os.path.expanduser("~"), ".claude", "gauntlet-ledger.jsonl")
REQUIRED = ("run", "source", "findings", "confirmed", "false_pos", "unique", "secs")


def add(raw):
    rows = json.loads(raw)
    rows = rows if isinstance(rows, list) else [rows]
    for r in rows:
        missing = [f for f in REQUIRED if f not in r]
        if missing:
            sys.exit(f"gauntlet-stats: row for {r.get('source', '?')} is missing {missing}")
    with open(LEDGER, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"logged {len(rows)} reviewer rows to {LEDGER}")


def show(last):
    if not os.path.exists(LEDGER):
        print("No gauntlet runs logged yet.")
        return
    rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
    runs = list(dict.fromkeys(r["run"] for r in rows))          # first-seen order
    if last:
        keep = set(runs[-last:])
        rows = [r for r in rows if r["run"] in keep]
        runs = runs[-last:]
    agg = defaultdict(lambda: defaultdict(float))
    for r in rows:
        a = agg[r["source"]]
        a["runs"] += 1
        for k in ("findings", "confirmed", "false_pos", "unique", "crit_high", "secs", "cost"):
            a[k] += r.get(k) or 0
        a["costed"] += "cost" in r
    print(f"Gauntlet scoreboard, {len(runs)} run(s). Ranked by unique real catches.")
    print(f"{'reviewer':<16}{'runs':>5}{'found':>7}{'real':>6}{'FP':>5}{'FP %':>6}{'unique':>8}{'crit/high':>11}"
          f"{'avg s':>7}{'s/real':>8}{'avg $':>8}")
    for s, a in sorted(agg.items(), key=lambda kv: (-kv[1]["unique"], -kv[1]["confirmed"])):
        fp = 100 * a["false_pos"] / a["findings"] if a["findings"] else 0
        avg = a["secs"] / a["runs"]
        per_real = f"{a['secs'] / a['confirmed']:.0f}" if a["confirmed"] else "-"
        cost = f"{a['cost'] / a['costed']:.3f}" if a["costed"] else "-"
        print(f"{s:<16}{int(a['runs']):>5}{int(a['findings']):>7}{int(a['confirmed']):>6}{int(a['false_pos']):>5}"
              f"{fp:>5.0f}%{int(a['unique']):>8}{int(a['crit_high']):>11}{avg:>7.0f}{per_real:>8}{cost:>8}")
    print("s/real = seconds of wall clock per real finding (lower is better value). avg $ only where a leg reports cost.")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "add":
        add(sys.argv[2])
    else:
        n = int(sys.argv[sys.argv.index("--last") + 1]) if "--last" in sys.argv else 0
        show(n)
