---
name: zoom-out
description: Proactive zoom-out codebase and workflow audit after 2-3 PRs, ~2 weeks, or a PR touching >10 files. Surfaces half-done migrations, oversized files, dead code, doc drift, cross-platform health, bloated/contradictory rules, and recurring manual friction in one categorized list before acting.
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
7. **Rule and skill pruning:** agents add rules far faster than they delete them. Scan repo `CLAUDE.md` / `AGENTS.md`, global rules (`~/.claude/CLAUDE.md`), and skills for duplicate, contradictory, or model-obsolete scaffolding; propose concrete deletions/merges so always-on rules stay lean.
8. **Friction and offload check (optional, max 1 item):** if recent work shows one recurring manual task or workflow friction, name it in one line: *"I could take <task> off your plate if you showed me how you <judgment/step> once"* (turn one demo into a short playbook and dry-run it before granting any new permissions).

## How to present

Send ONE categorized list without editing yet. Each item: severity (`CRITICAL`/`HIGH`/`MEDIUM`/`LOW`), `file:line`, and 1-line impact. End with:
"Want me to (a) tackle these in one audit PR, (b) batch into the next feature PR, (c) save to a backlog file, or (d) ignore for now?"

## Do NOT

- Surface lint nits (those belong in routine review).
- Propose nuking `CLAUDE.md` or docs; trim, deduplicate, and factor into skills instead.
- Pre-decide what to fix; let the user route.
- Re-flag items the user chose to ignore twice.
