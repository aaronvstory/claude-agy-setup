---
allowed-tools: [Bash, Read, Edit, Write, Glob, Grep, Agent, ScheduleWakeup, TodoWrite]
description: "AFK autopilot: work autonomously on the current branch with local builds/tests, multi-model /gauntlet reviews, and self-scheduled iterations. No CI/bot polling, no merge, no questions until return."
argument-hint: "[duration=1h] [interval=10m]   e.g. /afk   |   /afk 2h 15m"
---

# /afk - Away-From-Keyboard Autopilot

Run autonomously on the current branch until the deadline without asking questions or merging.

## Arguments

- `$1` - total duration (default: `1h`)
- `$2` - check interval (default: `10m`)

Parse `$ARGUMENTS`. If unset or unparseable, use defaults silently.

## Hard rules

1. **Never ask questions.** Pick the lower-risk option, log it in `decisions_log`, and continue.
2. **Never merge.** Do not run `gh pr merge`, merge into `main`/`master`, or force-push to `main`/`master`.
3. **Never `--no-verify`** or skip hooks. Fix the root cause.
4. **Stay on a feature branch.** If on `main`/`master`, create `afk/<short-slug>-<yyyymmdd>` first.
5. **No CI or review-bot polling.** Do not poll `gh pr view --json statusCheckRollup` or wait on GitHub bots when a repo has no CI. Drive iterations from local tests, builds, and multi-model `/gauntlet` reviews.
6. **No test bloat or scope creep.** Keep diffs small (`ponytail`). Only keep permanent tests for named realistic regressions missed by existing checks. If fixes start turning into a multi-file refactor (>10 files), log as deferred and stop growing the diff.

## State file

Track loop state at `.claude/afk-state.json` at the repo root:

```json
{
  "started_at": "<ISO timestamp>",
  "deadline": "<ISO timestamp>",
  "interval_seconds": 600,
  "iteration": 0,
  "pr_number": null,
  "last_summary": "",
  "decisions_log": []
}
```

## Iteration flow

### Iteration 0 (first run)

1. Init `.claude/afk-state.json` with `started_at`, `deadline`, and `interval_seconds`.
2. Run targeted local tests/build, commit clean work on the current feature branch, and push if a remote exists. Open/reuse a PR only if a remote exists and a PR is requested or already open.
3. Run your configured `/gauntlet` reviewers in parallel following `~/.claude/commands/gauntlet.md` and local provider rules (review-only, do not merge).
4. Schedule the next iteration and end the turn.

### Iterations 1..N

1. Read `.claude/afk-state.json`. If `now >= deadline`, jump to Final wrap-up.
2. Collect findings from the prior review round and any local test/build failures.
3. Categorize each item:
   - **Actionable:** confirmed bug, regression, or cross-platform issue -> make the smallest fix.
   - **False positive:** single-user desktop false positive or style nit -> skip and note.
   - **Out of scope:** large refactor or product ambiguity -> log in `decisions_log`, skip, surface at wrap-up.
4. Verify fixes with targeted local tests/lint/typecheck (and `git diff --stat` EOL + zero `nul` check). Commit cleanly and push if a remote exists. If a fix breaks an existing test, revert and log.
5. **Cross-platform sweep (every 2nd iteration):** scan changed files for macOS/Windows portability issues (hardcoded paths, shell calls, case-sensitive imports, CRLF/LF). Fix unambiguous issues.
6. **Polish sweep (every 3rd iteration):** fix at most ONE real rough edge in touched code (broken error text, dead code, stale comment). Never invent busywork.
7. **Re-run `/gauntlet`** only when substantial code changed since the last review (>5 files or >100 LOC), or run 1 fast targeted re-check (e.g. Codex GPT-6.3 Astra) after fixing a confirmed CRITICAL/HIGH bug.
8. Append a one-line entry to `decisions_log` and update `last_summary`.

### Scheduling (cross-harness)

If `now + interval_seconds < deadline`, schedule the next turn using the active harness's native scheduler (never shell `sleep`):
- **T3 Code:** `schedule_task` bound to this thread.
- **Antigravity:** `schedule` with `DurationSeconds`.
- **Claude Code:** `ScheduleWakeup` with `delaySeconds`.

Prompt: `/afk` (state file holds config). Cap interval between 60s and 3600s. Then stop responding until woken.

### Final wrap-up (deadline reached)

1. Run one final `/gauntlet` review pass plus the final test gate.
2. Post a concise summary in chat (and on the PR if one exists): what changed, findings addressed vs skipped, decisions logged, and a ready-to-merge checklist.
3. Do not schedule another wake-up.

## Output discipline

- Per iteration: one line only (`iter N · <what changed> · next check in <X>m`).
- Final summary: concise markdown report.
