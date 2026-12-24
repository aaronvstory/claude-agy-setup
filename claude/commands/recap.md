---
allowed-tools: [Bash, Read, Glob, Grep]
description: "Triage and catch up on a stale T3 Code thread or branch: verify relevance against main, give a 15-second ELI5 and next step, or clean up and settle if obsolete. (Distinct from /catchup, which syncs machines.)"
---

# /recap - Stale thread triage and catch-up

Triggers: `/recap`, "catch me up", "where were we", "what's left on this thread".
(To sync code across two machines and relaunch the app, use `/catchup` instead.)

Goal: get back into flow on an old thread in 15 seconds, or clear it out if the work is already done or obsolete.

## 1. Check reality against `main`

1. If a git remote exists, run `git fetch origin --prune` (non-destructive).
2. Inspect current state:
   - Original goal from this thread.
   - Branch, worktree, dirty edits (`git status --short`), unique commits (`git log <base>..HEAD --oneline`), and what landed on `<base>` since divergence (`git log HEAD..origin/<base> --oneline`).
3. Check conceptual drift (not just merge conflicts):
   - Was this already merged, fixed, or superseded by newer commits on `<base>`?
   - Did touched APIs, files, or architecture change underneath this branch?
   - Is it still worth finishing?

Pick a disposition:
- **DROP:** clear evidence the work is already merged/fixed on `<base>`, superseded, or no longer relevant.
- **REWORK:** goal still matters, but `<base>` changed underneath so a mechanical rebase would keep the wrong design.
- **CONTINUE:** still needed (choose this whenever DROP is borderline).

## 2A. DROP - clean up and settle (only when clearly obsolete)

1. Stop any background processes/watchers started by *this* thread strictly by recorded handle (task ID or verified PID command line; never by port or process name).
2. Check for unmerged/dirty user work (`git status --short` and unpushed commits not in `<base>`). **Never discard dirty edits or unique commits without asking.**
3. If the worktree is clean and no unique work would be lost:
   - In T3 Code, call `t3_thread_organize` (`settle`) as your last tool call, then post a 2-line receipt explaining why it was dropped.
   - Outside T3 Code, post the 2-line receipt and note any branch/worktree safe to delete.
4. If dirty edits or unpushed unique commits exist, leave the thread unsettled, list them clearly, and ask how to proceed.

## 2B. CONTINUE or REWORK - 15-second ELI5

Leave the thread unsettled. Do NOT rebase or force-push unless the user asked to modernize/rebase (if asked, inspect `git range-diff` and run targeted checks after rebasing).

Reply in plain English using exactly these 4 short parts (no commit play-by-play):

- **What:** one sentence on the problem and why it still matters.
- **Where:** branch/worktree status, what is already built, and whether `<base>` drifted (`clean` / `rebase needed` / `REWORK: <smallest rewrite>`).
- **Left:** 1-3 concrete bullets on remaining work or blockers.
- **Next:** one concrete recommended action first.
