---
name: zoom-out
description: Proactive codebase and rules audit after 2-3 PRs, ~2 weeks, or a >10-file PR. Surfaces migrations, oversized files, dead code, doc drift, bloated rules, and recurring friction before acting.
---

# Zoom-Out Cadence (Proactive Audits)

Every 2-3 PRs on a non-trivial project (or ~2 weeks, or one PR touching >10 files), proactively offer a zoom-out audit before diving into the next feature. Solo + AI-assisted work accumulates half-done migrations, oversized files, doc drift, and rule bloat faster than incremental reviews catch.

## What to surface

1. **Half-done migrations:** new patterns or helpers adopted in some files but not others (hit/miss ratio, remaining sites, time estimate).
2. **Oversized files:** flag >1,500 LOC; propose a split plan for >3,000 LOC.
3. **Dead or uncertain code:** unused imports, versioned leftovers, commented-out blocks. Never assume dead until verified; ask if experimental before pruning.
4. **Doc-to-code drift:** `CLAUDE.md` / `AGENTS.md` / README sections describing removed features or missing active ones.
5. **Cross-platform health:** macOS/Windows path, shell, and EOL gaps if the project ships to both.
6. **Review-bug trend:** if reviews catch >1 real bug per round across the last 3 PRs, slow down and audit.
7. **Rule and skill pruning:** agents add rules far faster than they delete them. Scan repo `CLAUDE.md` / `AGENTS.md`, global rules (`~/.claude/CLAUDE.md`), and skills for duplicate, contradictory, or model-obsolete scaffolding; propose concrete deletions/merges so always-on rules stay lean. Keep global-rule findings in a separate local-only section; never include personal global rules in a project PR or repo backlog file.
8. **Friction and offload check (optional, max 1 item):** if recent work shows a clearly repeated manual step (2+ times), name it in one line: *"I could take <task> off your plate if you showed me how you <judgment/step> once"* (dry-run before turning into a short playbook; grants no new permissions).

## How to present

Send ONE categorized list without editing yet; let the user pick what to act on. Each code/doc item gets severity (`CRITICAL`/`HIGH`/`MEDIUM`/`LOW`), `file:line`, and 1-line impact (the optional offload line needs no `file:line`). Keep any global-rule pruning items separated as local-only. End with:
"Want me to (a) tackle project items in one audit PR, (b) batch into the next feature PR, (c) save project items to a backlog file, or (d) ignore for now?"

## Do NOT

- Surface lint nits (those belong in routine review).
- Propose deleting `CLAUDE.md` wholesale; trim, deduplicate, and factor into skills instead.
- Re-flag items the user chose to ignore twice.
