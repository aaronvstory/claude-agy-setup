---
allowed-tools: [Bash, Read, Grep, Glob, Edit, TodoWrite]
description: "Reconcile this box with the remote (intelligent merge), light cross-OS sanity check, then relaunch the app"
---

# /catchup — Reconcile this box with the remote, then launch

## What this is for

I work across multiple boxes (Mac: MacBook, Windows PC). I do work on one
box, it goes up to the remote, and then **the other box is now stale**. `/catchup`
is the "I just sat back down at this machine — get me current and running" button.

The flow: **check remote → intelligently reconcile onto this box → light cross-OS
sanity check → (re)launch the app, killing it first if it's already running.**

This command is intentionally *not* a deep audit. It's a smart, fast catch-up.

## Usage

```
/catchup                 # full flow: reconcile + cross-OS check + relaunch
/catchup --no-launch     # reconcile + check only, don't start the app
/catchup --launch-only   # skip reconcile, just kill + relaunch
/catchup --dry-run       # show what it WOULD do, change nothing
```

---

## Step 0 — Orient (always do this first)

1. Detect the OS I'm on right now via `uname -s`, and set `THIS_OS`:
   - `Darwin*` → **mac**
   - `MINGW*` / `MSYS*` / `CYGWIN*` → **windows** (this IS Git Bash/MSYS2 — the
     shell the Bash tool runs under on Windows; `uname` looks like `MINGW64_NT-10.0`)
   - `Linux*` → **linux**
   - anything else → stop and ask me, don't guess.
   Belt-and-suspenders: on Windows `$OS` also equals `Windows_NT`. Do NOT probe for
   PowerShell — the Bash tool never runs there, so PowerShell-only commands will
   fail. State the result in one line: *"You're on the Mac (the MacBook)"* etc.
2. Confirm we're in a git repo (`git rev-parse --is-inside-work-tree`). If not,
   there's nothing to reconcile — tell me, and offer to just do the launch step.
3. Note the current branch and the upstream/tracking branch.
4. Make a short TodoWrite plan so I can see progress: Reconcile → Cross-OS check →
   Launch.

If `--dry-run`, narrate every command you *would* run but execute nothing that
mutates state (fetch is fine; pull/reset/install/launch are not).

---

## Step 1 — Check the remote & understand BOTH sides before touching anything

The whole point is **intelligent** reconcile, not blind pull and not blind reset.
Local might just have run-garbage (build artifacts, logs, a stray `.env` tweak);
remote might have the real work I did on the other box. Figure out which is which.

1. **Record the pre-reconcile commit first:** `PRE_SHA=$(git rev-parse HEAD)` —
   capture this BEFORE any pull/rebase so Step 3 can diff `git diff --stat $PRE_SHA..HEAD`
   reliably (a fast-forward/rebase destroys "previous HEAD"; don't rely on `ORIG_HEAD`).
2. `git fetch --all --prune` — get the remote's true state. Never skip this.
   (Under `--dry-run`, use `git fetch --all` without `--prune`, since prune mutates
   local remote-tracking refs.)
3. Compare the three things that matter:
   - **Local uncommitted changes:** `git status --porcelain` + `git diff --stat`.
   - **Commits I have that remote doesn't:** `git log @{u}..HEAD --oneline`.
   - **Commits remote has that I don't:** `git log HEAD..@{u} --oneline`.
4. **Classify the local changes** before deciding what to do with them. For each
   dirty file, judge: is this *real work* or *run-garbage*?
   - Run-garbage (safe to discard/ignore): build output, `dist/`, `.next/`,
     `__pycache__`, `*.log`, `.DS_Store`, coverage, local cache, anything in
     `.gitignore` that slipped in, editor scratch.
   - Real work (must be preserved): edited source, new files I clearly authored,
     config that looks intentional.
   - Unsure: treat as real work. Never destroy something you can't classify.
5. Present a tight summary of the situation: *"Remote is N commits ahead. Local has
   X real edits and Y bits of run-garbage. Here's my reconcile plan."* Keep it to a
   few lines — don't dump full diffs unless I ask.

## Step 2 — Reconcile intelligently (best of both worlds)

Pick the lightest action that preserves real work and gets me current:

- **Clean local, remote ahead** → fast-forward pull. Done.
- **Local has only run-garbage** → discard the garbage (`git checkout --`/`clean`
  on just those paths, or leave gitignored files alone), then pull/fast-forward.
- **Local has real uncommitted work + remote ahead** → stash the real work,
  fast-forward to remote, reapply the stash. If it reapplies clean, great. If it
  conflicts, that's genuine overlap — **stop and show me the conflicting hunks**
  side by side and let me choose; do not auto-resolve real-work conflicts.
- **Local has real *committed* work + remote ahead (diverged)** → prefer
  `git pull --rebase` so my commits replant cleanly on top of remote. On conflict,
  stop and show me; don't force anything.
- **Remote is behind or equal** → nothing to pull; just say so.

Hard rules:
- Never `git reset --hard` or `git push --force` unless I explicitly say so in this
  invocation. The default is non-destructive.
- Anything you discard as "garbage," list it explicitly so I can object.
- If you stash, only ever pop the stash YOU created — capture the ref from
  `git stash push` (or compare `git stash list` count before/after). If `git stash`
  reports "No local changes to save" (e.g. the dirty files were all gitignored
  garbage), do NOT run `git stash pop` — you'd pop an unrelated older stash. Confirm
  your stash was reapplied and dropped, so nothing is left hiding in the stash list.

## Step 3 — Light & smart cross-OS sanity check

The work that just landed may have been authored on the *other* OS. Only check the
handful of things that actually break across Mac ↔ Windows. This is a scan, not an
audit — a minute, not ten.

**If applicable only.** First ask: does this project even have OS-specific surface
area? If it's already a portable/cross-platform app — a plain web app, an Electron
app, a containerized service, anything that runs identically on both boxes — then
there's nothing to reconcile here. Say *"app is already cross-platform — nothing to
reconcile"* and skip straight to Step 4. Only do the checks below when the project
actually has OS-touching bits (native deps, shell scripts, hardcoded paths, OS
branches in code).

When it does apply, look at **just the files that changed in this reconcile**
(`git diff --stat $PRE_SHA..HEAD`, using the SHA captured in Step 1) and flag:

1. **Dependencies drifted** — if `package-lock.json`/`pnpm-lock.yaml`/`yarn.lock`/
   `requirements.txt`/`Pipfile.lock`/`go.sum`/`Cargo.lock`/`Gemfile.lock` changed,
   the installed deps on THIS box are now stale → run the right install
   (`npm ci` / `pnpm i` / `pip install -r requirements.txt` / etc.). **Native deps**
   (`node-gyp`, `*.node`, compiled wheels, Cargo) must be rebuilt per-OS, never
   copied across: if `node_modules/` or `.venv/` was synced from the other box via
   git/rsync, delete it and reinstall clean. After `npm ci`, if native modules fail
   to load, run `npm rebuild`. For Python, only add `--force-reinstall` if you hit a
   binary-mismatch error.
2. **Line endings / CRLF** — if files came from Windows and this is Mac (or vice
   versa), watch for CRLF noise or a `.gitattributes` that isn't being honored.
   Flag, don't auto-rewrite, unless it's clearly breaking a script shebang.
3. **Hardcoded other-OS paths** — grep the changed files for *high-confidence*
   absolute paths only, and **flag, never auto-rewrite**:
   - on Mac/Linux, look for Windows paths: `grep -nE '[A-Za-z]:\\\\'` (drive letter)
     and UNC `\\\\server`.
   - on Windows, look for POSIX paths: `grep -nE '/(Users|home|mnt)/'`.
   Do NOT flag bare `~/` or lone backslashes — `~/` is legit cross-platform (Git
   Bash honors it) and `\\` matches every `\n`/`\t`/regex escape. Too noisy.
4. **Path separators in code** — new code that joins paths with a hardcoded `/` or
   `\` instead of the platform-safe join (`path.join`, `os.path.join`, `Path`).
   Only flag obvious offenders in the changed lines.
5. **OS-specific scripts / shebangs** — a new `.sh` that this Windows box can't run,
   or a `.ps1`/`.bat` that this Mac can't run, sitting on the critical path.
6. **Env / secrets files** — if `.env.example` changed, compare it against my actual
   `.env` in the working tree (`.env` is usually gitignored, so it won't show in the
   diff — check the file directly). Flag any new required var I'm missing.

Report findings as a short list with severity (BLOCKER / heads-up / fyi) and
file:line. Auto-fix only the safe, unambiguous ones (e.g. reinstall deps). For
anything judgment-y, flag it and let me decide. If nothing's wrong, say so plainly
— "cross-OS check clean" — and move on.

## Step 4 — Launch the app (kill first if already running)

Goal: leave me with the app freshly running on this box.

1. **Find how this project launches.** In priority order:
   - A project-local skill/command for running it (check `.claude/`, a `Makefile`
     target, `npm`/`pnpm` scripts like `dev`/`start`, `docker compose`, a
     documented command in README/CLAUDE.md). Prefer the project's own convention.
   - If genuinely ambiguous, ask me once which command to use, then remember it for
     this repo by noting it (offer to drop it in the project's CLAUDE.md).
2. **Kill any existing instance first** so I don't stack duplicates or fight over a
   port. Identify it by the dev-server port (preferred), process name, or launch
   command, and kill *that* — never `killall node` blindly and nuke unrelated work.
   Use the OS-correct recipe, and treat "nothing was running" as success, not error:
   - **mac/linux:**
     ```
     PIDS=$(lsof -ti tcp:<port>); [ -n "$PIDS" ] && kill $PIDS || echo "nothing on :<port>"
     ```
     Use `tcp:<port>` (not bare `:<port>`) so you don't kill an unrelated UDP
     listener. The `[ -n ]` guard avoids BSD `xargs` running `kill` with no args.
   - **windows (Git Bash):**
     ```
     PID=$(netstat -ano | grep -E ':<port>\s' | grep LISTENING | awk '{print $NF}' | sort -u | head -1)
     [ -n "$PID" ] && taskkill //PID $PID //F || echo "nothing on :<port>"
     ```
     **Critical:** under MSYS the slashes in `taskkill /PID /F` get path-mangled —
     you MUST write them doubled (`//PID ... //F`) or `taskkill` errors with
     "Invalid argument/option". `/F` (force) is required to actually kill it.
   Confirm it's down before relaunching.
2b. **Standardize per-machine config the repo can't carry (app is now down —
   safe to write).** Some projects keep runtime state OUTSIDE git that still
   needs to match the repo across boxes. If the repo has a reconcile script,
   run it now, before launch:
   - **Example (one of the friend's projects, adapt or drop):** prompts live in a gitignored per-machine
     `kling_config.json`, so `git pull` never updates them. Run
     `python scripts/sync_prompts.py --pull` to converge this box's prompts
     to the committed `default_config_template.json` (it backs up first and
     only touches the reviewed prompt allowlist). This is why prompts looked
     "stale after catchup" before — catchup moved code, not the runtime
     config. See CLAUDE.md ▸ "Prompt Standardization Across Machines".
   - Generalize: if a repo documents a "run on catchup" reconcile step for
     non-git runtime state, honor it here.
3. **Launch fresh.** Start it the project's normal way. If it's a long-running dev
   server, run it in the background so the session isn't blocked, and report the
   URL/port. Prefer the **Bash tool's own `run_in_background`** over a shell `&` —
   it's the robust path on both OSes (a bare `&` can fail to detach under MSYS on
   Windows). If launching via the shell directly, use
   `nohup <cmd> > "${TMPDIR:-/tmp}/<app>.log" 2>&1 &` and always redirect stdout+stderr
   to a logfile so the tool doesn't block and you can read startup errors. If it's a
   build-then-run, build first and surface build errors instead of swallowing them.
4. **Confirm it's actually up** — hit the port/health endpoint or check the process,
   and tell me where it's running (e.g. *"running at http://localhost:3000, PID
   12345"*). If it failed to start, show the error, don't pretend success.

Respect flags: `--no-launch` stops after Step 3; `--launch-only` jumps straight
here.

---

## Final report

End with a 4-line summary:
- **Reconciled:** what came down from remote / what local garbage was cleared / what real work was preserved.
- **Cross-OS:** clean, or the flagged items.
- **App:** running where, or why not.
- **Needs me:** anything that requires my decision (conflicts, ambiguous launch, missing env var). If nothing, say "all good."

Keep the whole thing fast and low-ceremony. This is the button I press when I sit
back down at a box — it should just get me current and running.
