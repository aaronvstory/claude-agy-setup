---
allowed-tools: [Bash, Read, Glob, Grep, Task, ToolSearch]
description: "Run the review gauntlet on the current branch: a code-reviewer subagent + /glm + /deepseek through OpenRouter + /gemini (Gemini 4 Neon, high) through agy on the user's Google Ultra plan (never the API key), in parallel (four sources across four model families), then reconcile findings and fix. No codex, no apikey.fun (user, 2026-09-26). PR bots are optional/best-effort only."
---

# /gauntlet — multi-model review gauntlet on the current branch

Run **four independent reviews in parallel**: a `code-reviewer` subagent (Claude)
plus `/glm` and `/deepseek` through OpenRouter, plus `/gemini` (Gemini 4 Neon,
high effort) through agy on the user's Google Ultra plan, never the API key (user, 2026-11-30). Then reconcile their findings, fix
everything high-confidence, and re-verify. Four model families means four different
blind spots.

> **No codex and no apikey.fun (user directive 2026-09-26: "remove codex for now
> from the gauntlets globally ... just rely on the cheap openrouter models (no
> apikey.fun either for now)").** Every external leg goes through the OpenRouter
> wrapper `~/.claude/skills/glm/glm-review.sh` on its default backend. Never pass
> `-b apikeyfun`. The one exception is the Gemini leg, which uses `-b gemini` (added
> 2026-11-27, user request). To restore codex later, `gauntlet.md.bak-20260926` holds the
> old text.
This is the "final check before merge-prep" pass. **Does not need a PR or a
working GitHub remote** — it runs on the local branch diff.

> **The PR review bots are NOT part of the gauntlet.** They've been unreliable
> (Kilo infra-fails/pends, Codoki quota-gates, CodeRabbit Free is summary-only).
> Gauntlet's four authoritative sources are the **code-reviewer subagent**,
> **GLM**, **DeepSeek** and **Gemini**. Bot output, IF a PR happens to exist, is a
> best-effort *bonus* — glance at it, never block on it, never wait for it.

## Running it from agy (Antigravity)

agy reads this file as its `/gauntlet` skill, but it has no `Task` subagent and no `run_in_background`. Map the legs (user, 2026-12-02: the gauntlet and PR workflow "should be standard both for claude and agy and whether win or mac"):

1. **Claude leg:** start a headless Claude Code reviewer on the user's Claude plan, read-only:
   `claude -p --agent code-reviewer --permission-mode plan "Review the full diff (git diff main...HEAD) in <repo> for high-confidence correctness bugs. Cite file:line." > "$SCRATCH/claude_review.txt" 2>&1`
2. **GLM and DeepSeek legs:** the same `glm-review.sh` commands as in Step 1 below, each with its own `-o` file.
3. **Gemini leg:** you are Gemini. Never start agy from inside agy. Write your own review of the same diff as this leg.
4. Start legs 1 and 2 as background jobs, then wait for all of them. A leg can take 6-7 minutes.
   - bash (macOS, Git Bash): end each command with `&`, then run `wait`.
   - PowerShell (Windows): `$j = Start-Job { <command> }` per leg, then `Wait-Job $j`.
5. Reconcile and fix (Step 2), then follow the PR workflow: push, squash-merge, sync main.

## What it does (all four, concurrently)

1. **`code-reviewer` subagent** — spawn a `code-reviewer` agent on the FULL
   branch diff (`git diff main...HEAD`, never one commit) with the feature
   context, focused on high-confidence correctness findings.
2. **`/glm` review** — run Zhipu GLM (1M context) on the same diff for a
   second opinion from a second model family. Read-only by construction: it is a single
   chat completion with the diff embedded, so it cannot touch the branch.
3. **`/deepseek` review** — run DeepSeek V4.1 Flash (1M context) on the same diff
   for a third family. Same wrapper, pinned to `deepseek,novita,deepinfra`.
4. **`/gemini` review**: Gemini 4 Neon at high effort on the same diff, a fourth family.
   Same wrapper, `-b gemini`, which runs `agy -p` on the Google sign-in. No API key, no credits.
5. *(optional bonus)* if a PR exists, glance at bot checks/comments — non-blocking.

Then **reconcile**: fix every finding two or more sources agree on, plus any
single-source CRITICAL/HIGH that reproduces; re-run the affected tests; push.
Then merge: when the reviews come back good, squash-merge and relaunch the new build (user directive 2026-11-07).

---

## Execution

### Step 0 — Resolve the branch + diff (a PR is NOT required)
```bash
# SCRATCH must be SET, not assumed. Every path below uses it, and an unset one expands to "",
# so `-o "$SCRATCH/glm_review.txt"` becomes "/glm_review.txt" - written to the filesystem root
# on macOS and an outright failure on Windows, which kills the gauntlet before a reviewer starts.
# Use the session scratchpad dir from your system prompt; the mktemp is only a fallback.
SCRATCH="${SCRATCH:-$(mktemp -d)}"
mkdir -p "$SCRATCH" || { echo "no scratch dir"; exit 1; }

BRANCH=$(git branch --show-current)
[[ "$BRANCH" == "main" || "$BRANCH" == "master" ]] && { echo "On $BRANCH — nothing to review."; exit 1; }
git diff main...HEAD > "$SCRATCH/gauntlet_diff.txt"   # scratchpad dir on Windows, not /tmp
echo "Reviewing $BRANCH, diff $(wc -l < "$SCRATCH/gauntlet_diff.txt") lines"
PR=$(gh pr view --json number -q .number 2>/dev/null || true)   # optional; blank is fine
```
The gauntlet runs on the local branch diff; a PR is optional. On Windows, write
the diff to the session scratchpad dir, not `/tmp`.

### Step 1 — Launch ALL FOUR reviews IN PARALLEL (single message, don't serialize)

**(a) code-reviewer subagent** — `Task` with `subagent_type: "code-reviewer"`.
Give it: the feature's intent (what changed and why), the instruction to run
`git diff main...HEAD` for the WHOLE branch, the specific risk areas to
scrutinize, and "report ONLY high-confidence actionable findings ranked
CRITICAL/HIGH/MEDIUM/LOW with file:line + concrete failure scenario + fix; do
NOT edit files." It may run the project's tests to verify claims.

**(b) /glm review — a full peer, not an optional extra.** Zhipu GLM through
OpenRouter, pinned to a fast-host pool (`glm-5.3-flash` by default). **You choose what it sees**:
pass `--diff` and/or `--file`, and the wrapper embeds them with line numbers so `file:line`
citations are real.

```bash
bash ~/.claude/skills/glm/glm-review.sh -C "$(git rev-parse --show-toplevel)" \
  --diff main...HEAD -o "$SCRATCH/glm_review.txt" \
  "Review this diff for correctness, regressions, security and missing tests.
   Return ONLY actionable findings ranked CRITICAL/HIGH/MEDIUM/LOW, each with
   file:line, a concrete failure scenario, and the fix."
```

`mkdir -p "$SCRATCH"` first — the wrapper now refuses to start on an unwritable `-o` rather than
billing a call and writing nothing, but a verified directory is still the habit.

**`run_in_background: true`, always.** This is not a style note on Windows: `settings.json` sets
`BASH_DEFAULT_TIMEOUT_MS=300000`, so a FOREGROUND run is killed by the Bash tool at exactly 300s
every time. That constant 300 was mistaken for a gateway timeout for weeks. A backgrounded command
is not subject to the cap. Never raise the cap, and never run this inside a Task subagent — the
subagent exits before the HTTPS call returns.

Read the output file when it finishes. On OpenRouter a two-file review lands in 15-30s; a large
branch diff takes longer. Concurrency is free — it is a plain HTTPS call, so it runs happily
alongside the other legs and the subagent.

**If the glm leg times out, do NOT re-run it with a bigger `--stall`.** The model is on a shared
upstream pool. When that pool saturates, some hosts return a fast 429 and at least one accepts
the job and streams nothing at all — and with one timeout those look identical to deep reasoning.
A session hit exactly this on 2026-09-08, raised the stall as the old error text advised, and
bought a second dead wait: 181s then 341s, two billed calls, no review. The wrapper now splits
the two (`--ttfb` 60s for the first byte, `--stall` 180s after it starts) and fails over to
another host on its own, so ONE invocation is still all you make. If it reports a 429 the pool is
genuinely busy — retrying in a minute is the correct move; a longer stall never is.

**Always `glm-5.3-flash`, NEVER plain `glm-5.3` (user directive 2026-09-03).** Flash is the wrapper
default, so pass NO `-m`. It always reasons, and that reasoning is exactly why it is both cheap and
good. It is no longer slow: routing moved off apikey.fun to a pinned fast pool, which cut the same
review from 345s to 61-149s. Background it and read the file. Do NOT reach for non-flash — it costs
~10x for no better answer.

**(c) /deepseek review — the third family.** DeepSeek `deepseek-v4.1-flash`
through the SAME wrapper:

```bash
bash ~/.claude/skills/glm/glm-review.sh -C "$(git rev-parse --show-toplevel)" \
  -m deepseek/deepseek-v4.1-flash --provider deepseek,novita,deepinfra \
  --effort high --max-tokens 96000 --diff main...HEAD -o "$SCRATCH/deepseek_review.txt" \
  "Review this diff for correctness, regressions, security and missing tests.
   Return ONLY actionable findings ranked CRITICAL/HIGH/MEDIUM/LOW, each with
   file:line, a concrete failure scenario, and the fix."
```

Hosts: `deepseek,novita,deepinfra`.
- DeepSeek's own host is the cheapest: $0.15 in, $0.60 out per million tokens.
- It counts as a host that can train on prompts.
  The account privacy setting excludes such hosts unless you allow them at
  `openrouter.ai/settings/privacy`.
- While it is excluded, OpenRouter serves the leg from Novita or DeepInfra.
  A retry pinned to the excluded host skips to the next host.
  So this command works with the setting on or off.
- Skip Venice. Its status was degraded on 2026-09-10 (`-5`, 77% uptime).
- A retry stays inside these hosts. It never pins a glm host.

Effort is `high`. Measured 2026-09-10 on one 18 KB plan, both served by Novita:

| effort | wall | speed | reasoning tokens | cost |
|---|---|---|---|---|
| `low` | 20s | 160 tok/s | 2,410 | $0.0061 |
| `high` | 32s | 173 tok/s | 4,603 | $0.0089 |

`high` found the most important bug in that plan: the app uid cannot read the
injection marker under SELinux. glm found the same bug. `low` missed it.
One sample only. The extra cost is 12 seconds and $0.003.

**Pass `--max-tokens 96000`.** The budget covers reasoning too.
On a 62 KB diff at `high`, DeepSeek spent all of the default 32000 tokens on
reasoning and wrote nothing. With 96000 it used 23,754 and returned 13 findings.
DeepSeek allows up to 384,000.

**(d) /gemini review: the fourth family.** Gemini 4 Neon through the SAME wrapper, run as headless
`agy -p` on the user's Google sign-in (Ultra plan). Never the API key: user, 2026-11-30, "it all needs
to be on the ultra plan everywhere for gauntlet and for the windows box". The wrapper runs agy with `--mode plan`,
which reads files and writes nothing (default headless mode writes files since agy 1.5.21, tested 2026-12-01).

```bash
bash ~/.claude/skills/glm/glm-review.sh -b gemini --effort high --max-tokens 65536 \
  -C "$(git rev-parse --show-toplevel)" --diff main...HEAD -o "$SCRATCH/gemini_review.txt" \
  "Review this diff for correctness, regressions, security and missing tests.
   Return ONLY actionable findings ranked CRITICAL/HIGH/MEDIUM/LOW, each with
   file:line, a concrete failure scenario, and the fix."
```

`--effort high` picks agy's `gemini-4-neon-high`; `--max-tokens` is ignored on this backend. If agy
is not signed in, or a Windows SSH session cannot reach Credential Manager, the wrapper exits 5.
Report the leg as absent then, never as clean. On the Windows box, run it from a Claude session in the desktop,
not over SSH.

### What one gauntlet costs (measured 2026-09-10)

Medium diff: 62 KB, 9 files, 841 changed lines. All legs run in parallel.

| leg | wall | cost | findings |
|---|---|---|---|
| code-reviewer subagent | — | $0 (Max plan quota) | — |
| glm-5.3-flash | 50s | $0.005 | 11 |
| deepseek-v4.1-flash, high, 96k | 107s | $0.017 | 13 |
| **total** | **~6 min** (slowest leg) | **~$0.10** | |

- Codex used to be about 85% of the cost ($0.65 of apikey.fun balance for this
  diff). It is out of the gauntlet since 2026-09-26.
- glm and DeepSeek together cost about two cents.
- DeepSeek's own host reports `$0` in the stream. Its cost here comes from
  its tokens at list price: $0.15 in, $0.60 out per million.

Large diff: 114 KB, 12 files, 2,065 changed lines. OpenRouter legs only:
glm $0.006 in 13s · DeepSeek about $0.02 in 125s.

**Three legs is still ONE round.** The SHIP rule below stays in force.
More reviewers give more coverage in one pass.
They never justify another round of nitpicks.

**It is ONE API call, not an agentic loop, and that is deliberate.** An earlier
version drove the opencode CLI so the model could read the repo itself. Measured
on a real repo: ONE agentic turn cost 220-270s and produced ~9,000 reasoning
tokens against about THIRTY of content, then asked for another tool call. That is
what produced "stuck at the opencode banner" and "89 bytes, no findings". The same
review as a single embedded request returns real findings in minutes, not turns. The
agentic driver has been removed outright rather than left as a flag.

**Default model is `glm-5.3-flash`** — Zhipu's new flash model (previewed as
`ox-alpha`). Measured from the gateway's own billing: **82 flash requests / 1.37M
tokens cost $0.64, against 13 glm-5.3 requests / 133K tokens at $1.06** — ~17x
cheaper per token, ~10x cheaper per review.

The trade is wall clock: flash took 353s where glm-5.3 took 79-91s on the same
file, because flash spends ~3x its budget on reasoning tokens (13,888 of 15,721) —
which is precisely why it is cheap AND why its output is good. Quality is comparable
or better. `-m glm-5.3` (non-flash) is retired as an option by user directive
(2026-09-03): do not use it. Flash's ~6min is expected — background it and wait.

**A long run is not a hang.** The wrapper prints `thinking... Ns` to stderr every
30 seconds precisely so it is never mistaken for one again.

**Verify its findings.** Strong lead generator on threading, lifecycle and
error-path bugs, but in this mode it cannot run your code, so nothing it reports
is empirically confirmed.

**(optional bonus) PR bots** — only if `$PR` is non-empty, glance once (never wait):
```bash
[[ -n "$PR" ]] && gh pr checks $PR && gh pr view $PR --json comments \
  --jq '.comments[] | {author: .author.login, body: .body, at: .createdAt}'
```
Ignore-list (never block on these): **Kilo**, **Codoki**, **CodeRabbit Free**,
GH-Actions billing-locked failures. Their absence/failure is non-blocking and
does NOT gate the gauntlet — the model reviews above are what count.

### Step 2 — Reconcile + fix
- Collect findings from all four reviews (+ any bot bonus). De-dupe.
- **Fix now:** anything TWO OR MORE sources agree on; any single-source
  CRITICAL/HIGH that you can reproduce/confirm by reading the code. Add a
  regression test per fix.
- **Skip:** style nits, pre-existing issues unrelated to the diff, LOCAL-app
  false positives (auth/CSRF/file-access on a single-user desktop app),
  stale bot re-posts anchored to a pre-fix commit.
- Re-run the affected tests in the PROJECT venv, re-check EOL (`git diff --stat`),
  no `nul` files, portability gate if the repo has one.

### Step 3 — Push, report, merge, relaunch
- Commit the fixes (clear message, `Co-Authored-By: Claude Opus <noreply@anthropic.com>`), push.
- Report each finding's disposition (fixed / skipped + why) and which verifications ran, then
  the reviewer scoreboard from Step 4.
- **Merge when the reviews come back good** (user directive 2026-11-07: "not gating merges - always
  gauntlet first then merge if reviews come back good"). Squash-merge, then rebuild, reinstall and
  reopen the app as the new version. Stop and ask only when a real finding is left unfixed.


### Step 4 — Reviewer scoreboard (every run, keep it short; user request 2026-11-27)

The user wants a broad, quick read on which reviewers actually help. After Step 2, sort every
finding from every source into one of three buckets. Judge by reading the code, not by which
model said it:
- **real**: verified against the code (fixed, or a true issue deliberately deferred).
- **false positive (FP)**: verified wrong, or it describes code that is not there.
- **other**: nits, style, out-of-scope or unverifiable. Counted in `found`, not in real or FP.

A real finding is **unique** when no other source reported the same issue. `crit_high` = real
findings rated CRITICAL or HIGH. **Time** is each leg's measured wall clock, never a guess: a
wrapper leg's last stderr line starts with it (`87s, ...`, plus `$cost` when OpenRouter reports
one); the code-reviewer's time is in its Task completion line. A leg that did not run (missing key, timeout, error) is
"absent": show it as absent, never log it as a clean run.

**1. This run**, one quick-read table, at most one line per reviewer:

| Reviewer | Time | Found | Real | FP | Unique | Best catch (10 words max) |
|---|---|---|---|---|---|---|
| code-reviewer | 2m 0s | 4 | 3 | 0 | 1 | null deref when cache is cold |

Then one sentence: which reviewer earned its time this run, and which was slow noise.

**2. Log it** (one row per reviewer that ran; `run` = `YYYY-MM-DD HH:MM repo@branch`):

```bash
python3 ~/.claude/scripts/gauntlet-stats.py add '[{"run":"2026-11-27 22:40 myrepo@feat-x","source":"gemini","model":"gemini-4-neon","findings":3,"confirmed":3,"false_pos":0,"unique":2,"crit_high":2,"secs":15}, ...]'
```

`confirmed` holds the real count. `secs` is required; add `"cost": <USD>` when the leg printed one. Sources: `code-reviewer`, `glm`, `deepseek`, `gemini`, plus any
optional leg under its own name.

**3. Running totals**: `python3 ~/.claude/scripts/gauntlet-stats.py --last 20`. Paste the
table, then add one line on overall worth: catches against time and false positives, for
example "gemini: most unique catches at 5 s per real finding; deepseek: 107 s a run, mostly
false positives, a candidate to drop". Do not pad it. If fewer than 5 runs are logged, say the
totals are too thin to judge yet.

---

## Usage
```
/gauntlet            # full gauntlet on the current branch's PR
/gauntlet <PR#>      # target a specific PR number
```

## Notes
- Project-specifics (the venv path, the portability gate command, the feature
  context) come from the repo's CLAUDE.md — read it first.
- code-reviewer + glm are the gauntlet's floor; deepseek adds a family. glm costs
  about $0.008 a review, which is what makes it a real peer rather than the
  optional leg kimi was. It is NOT fast (~6min) — background it and read the file
  when it lands; the cost is the reason to keep it, not the speed. An unavailable
  reviewer is still never a reason to stall — say which ones actually ran. PR bots
  are a non-blocking bonus. If one can't run, say WHICH one and why, and run the
  remaining ones — never silently drop a source and never report a
  two-source run as a full gauntlet.
- Beyond the merge gate, also reach for `/glm` or `/deepseek` (or the full
  `/gauntlet`) **any time you're unsure** — a tricky bug, an unfamiliar API, a
  design call — to get strong different-model eyes, not only before merging.
- It ends with the merge and the relaunch of the new build, when the reviews come back good.
