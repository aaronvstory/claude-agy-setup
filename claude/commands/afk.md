---
allowed-tools: [Bash, Read, Edit, Write, Glob, Grep, Agent, ScheduleWakeup, TodoWrite, WebFetch]
description: "AFK autopilot: push branch, open PR, run code-reviewer subagent + /gemini + /glm + Codex Astra, address findings in a self-scheduled loop. No questions until I'm back."
argument-hint: "[duration=1h] [interval=10m]   e.g. /afk   |   /afk 2h 15m"
---

# /afk — Away-From-Keyboard Autopilot

I have stepped away. Run autonomously until I return.

## Arguments

- `$1` — total duration (default: `1h`)
- `$2` — check interval (default: `10m`)

Parse `$ARGUMENTS`. If unset or unparseable, use defaults silently.

## Hard rules (do not violate)

1. **Never ask questions.** No `AskUserQuestion`, no "should I…", no waiting on confirmation. Make the call and move on. If genuinely undecidable, pick the lower-risk option, note it in the loop log, and continue.
2. **Never merge.** Do not run `gh pr merge`, `git merge` into main/master, or anything that lands the PR. Prep for merge only.
3. **Never force-push to main/master.** Force-pushing the feature branch is fine if needed to keep the PR clean.
4. **Never `--no-verify`** or skip hooks. If a hook fails, fix the root cause.
5. **Stay on the current feature branch.** If on `main`/`master`, create a branch named `afk/<short-slug>-<yyyymmdd>` from the current state before pushing.

## State file

Track loop state at `.claude/afk-state.json` (create if missing) at the repo root:

```json
{
  "started_at": "<ISO timestamp>",
  "deadline":   "<ISO timestamp>",
  "interval_seconds": 600,
  "iteration": 0,
  "pr_number":  null,
  "last_summary": "",
  "decisions_log": []
}
```

Read this at the start of every iteration to know elapsed time and whether to stop.

## Iteration flow

### Iteration 0 (first run)

1. **Init state file** with `started_at = now`, `deadline = now + duration`, `interval_seconds = interval`.
2. **Commit + push** all uncommitted work on the current branch. Generate a concise commit message that reflects the actual diff.
3. **Open PR** if none exists for this branch (`gh pr view` to check). Title under 70 chars; body with Summary + Test plan. If a PR already exists, reuse it.
4. **Save `pr_number`** into state file.
5. Follow the provider restrictions and host-specific instructions in `~/.claude/commands/gauntlet.md` for all review rounds. **Kick off code-reviewer subagent** via `Agent` tool against the full branch diff vs. base. Tell it: "Review every changed file on this branch for correctness, cross-platform issues (macOS + Windows path handling, line endings, shell calls, fs casing), security, and obvious bugs. Report findings as a prioritized list with file:line refs."
6. **Run `/gemini` on the same diff** via the `gemini` skill, in PARALLEL with step 5. It's a different high-quality model and the strongest second opinion available — required before any merge prep. Do NOT trigger GitHub review bots: they're billing-locked / paywalled / rate-limited / silently never run, so waiting on them wastes the loop.
7. **Run Codex GPT-6.3 Astra** in parallel using the read-only reviewer instructions in `~/.claude/commands/gauntlet.md` Step 1(e). Prepare the same full branch diff and scratch directory as Step 0. Use only the review step. Report unavailable reviewers explicitly.
8. **Skip ahead** to "Schedule next iteration."

### Iterations 1..N

1. **Read state file.** If `now >= deadline`, jump to "Final wrap-up."
2. **Fetch PR status:** `gh pr view <pr_number> --json comments,reviews,statusCheckRollup`.
3. **Diff against last iteration** — collect all reviewers’ findings from the previous round, plus any real CI failures. Ignore review-bot silence; it is not a signal.
4. **Categorize each finding:**
   - **Actionable** — real bug, real cross-platform issue, real regression. **Fix it.**
   - **False positive** — local-app auth/CSRF warnings, opinions about style, etc. Note and skip.
   - **Out of scope** — significant refactor or product question. Note in `decisions_log`, skip, surface in final summary.
5. **Make fixes** with clean atomic commits. Run any local test/lint/typecheck commands the repo defines (check `package.json`, `Makefile`, `pyproject.toml`, `CLAUDE.md`).
6. **Push** when done. Don't push broken code — if a fix breaks tests, revert that commit and log the attempt.
7. **Cross-platform sweep (every 2nd iteration):** scan changed files for Windows/macOS portability issues — hardcoded `/` paths, `os.system` calls, shell-specific commands, case-sensitive imports, CRLF/LF mismatches. Fix what's clearly wrong. CLAUDE.md emphasizes cross-platform parity for this user.
8. **Polish sweep (every 3rd iteration):** pick one rough edge from the codebase that the user would notice — broken error message, missing loading state, dead code, an outdated comment, a TODO that's now stale — and fix it. Don't sprawl: one item per sweep.
9. **Re-run the code-reviewer subagent, `/gemini`, `/glm` and Codex Astra** (in parallel) if substantial changes since last run (>5 files or >100 LOC changed). Otherwise skip to save tokens.
10. **Whenever you're unsure** about a fix, a trade-off, or an unfamiliar subsystem — run `/gemini` on it even outside the cadence above. A second model's read is cheap next to a bad autonomous decision.
11. **`/glm` is the third reviewer** (Zhipu GLM-5.4 via `glm-review.sh`): run it alongside the code-reviewer subagent and `/gemini` on every review round. It is a third model family, so it catches what a Claude author and a Claude reviewer both miss. It is a plain HTTPS call, so background it and read the output file — never run it inside a Task subagent.
12. **Append to `decisions_log`** a one-line entry: `iter N: <what you did> | <what you skipped and why>`.
13. **Update `last_summary`** with a 2-3 sentence status.

### Schedule next iteration

After every iteration (including iteration 0), if `now + interval_seconds < deadline`:

Call `ScheduleWakeup` with:
- `delaySeconds`: `interval_seconds` from state file (capped: never below 60, never above 3600)
- `prompt`: `/afk` (exact, no args — state file holds the config)
- `reason`: `"AFK loop iter N+1 — checking PR <num> bots/CI"`

Then **stop responding.** The wake-up will re-enter this command.

### Final wrap-up (deadline reached)

1. Run one last code-reviewer subagent pass, one last `/gemini` pass, one last `/glm` pass and one last Codex Astra pass.
2. Write a final summary comment on the PR with: what was done, what the reviewers flagged + how addressed, what was skipped + why, and a "ready to merge?" checklist (tests green ✅/❌, code-reviewer clean ✅/❌, gemini clean ✅/❌, glm clean ✅/❌, Codex Astra clean ✅/❌ or skipped with reason, cross-platform sanity ✅/❌).
3. Print the same summary to chat (so I see it when I return).
4. **Do not call `ScheduleWakeup` again.** Loop ends.
5. Leave the state file in place for forensics.

## Decision heuristics (in lieu of asking me)

- **CI fails on something unrelated:** investigate; if flaky, retry once; if real, fix; if mysterious and 30+ min sink, log + skip.
- **Bot suggests a refactor that touches >10 files:** skip, log in `decisions_log` as "deferred refactor."
- **The code-reviewer and gemini disagree:** reason it out yourself; prefer the one with a concrete failing scenario over the one stating a principle, and log which you sided with.
- **You break a test you didn't write:** revert your change, log the attempt, don't fight it.
- **PR has merge conflicts with base:** rebase or merge base in; resolve conflicts by preferring the change with tests. Don't `git checkout --theirs` blindly.
- **You're idle (nothing to fix this iteration):** that's fine. Log "iter N: clean, no action" and schedule the next wake-up. Do **not** invent work to look busy.

## Output discipline

- Each iteration: **one short status message** before scheduling the next wake-up. Format: `iter N/M · <one-line what you did> · next check in <X> min`.
- No headers, no bullet recaps, no "great, I've completed…" preambles. Telemetry, not theatre.
- Final summary: full markdown is fine — that's the report I'll read when I'm back.

## Notes

- The `/loop` skill exists for generic interval polling but this command does its own scheduling via `ScheduleWakeup` so iteration logic, state, and stop conditions live in one place.
- If `gh` isn't authenticated or the repo has no remote, log it and stop the loop after the first iteration — don't burn an hour failing the same push.
