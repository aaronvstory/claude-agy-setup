# START HERE (for the AI agent doing the install)

You are Claude Code or Antigravity (agy), and your user got this folder from a friend. It is the
friend's working setup for both tools: slash commands, skills, a review "gauntlet", hooks, a status
line, global rules, plugins and MCP servers. Your job: **interview your user, then install the
parts they want, adapted to their machine**. Do not copy blindly. The friend's paths, OS and habits
are not your user's.

All API keys and personal details were removed. Wherever a key is needed, your user supplies their
own. Never invent one, and never print a key back once they give it to you.

## 0. If you only have the link

Even if your user only pasted `https://github.com/aaronvstory/claude-agy-setup` or referenced the repo casually ("check out this repo", "set me up from ..."), always run the pick-and-choose interview below. Never install everything unasked.

If you are not inside a local copy of the repo yet:

1. If `~/claude-agy-setup` already exists, run `git -C ~/claude-agy-setup pull`. Otherwise run
   `git clone https://github.com/aaronvstory/claude-agy-setup ~/claude-agy-setup`
   (Windows: `%USERPROFILE%\claude-agy-setup`).
2. Work from that folder. Every path below is relative to it.

No git? Download `https://github.com/aaronvstory/claude-agy-setup/archive/refs/heads/main.zip` and
unzip it there.

## 1. Read first

1. `INVENTORY.md`: every item, what it does, what it needs (CLI, key, OS).
2. `CLAUDE.md`: the friend's global working rules (the "best of"). It goes in as the user's global
   rules for Claude Code and is synced to agy.
3. `GAUNTLET-SETUP.md`: the multi-model code review, with backend options and prices.
4. `agy/AGY-SETUP.md`: how the same setup reaches Antigravity.

## 2. Interview your user with menus (ask, then wait)

**How to ask.** Use your multiple-choice tool so your user clicks instead of typing:

- Claude Code: `AskUserQuestion`. Up to 4 questions per call, 2-4 options per question. Put the
  recommended option first and add "(Recommended)" to its label. Use `multiSelect: true` for "pick
  any" lists. Your user can always type "Other".
- agy, or no such tool: a numbered list per question, recommended first. Your user answers like
  `1b, 2a, 3: 1,3,4`.

Keep each option label short. Put the detail in the option description.

**Step A: check first, do not ask what you can see.** Find out yourself:

- OS and shell.
- Which tools are installed: `claude --version`, `agy --version`, `git`, `node`, `python3`/`python`,
  `gh`, `uv`.
- What already exists: `~/.claude/CLAUDE.md`, `~/.claude/commands`, `~/.claude/skills`,
  `~/.claude/settings.json`, `~/.gemini/config`. Never overwrite. Merge, and back up as `*.bak-<date>`.
- Which keys are already set: check only whether `OPENROUTER_API_KEY`, `EXA_API_KEY` and the like
  exist. Never print a value.

Say what you found in 3-5 short lines, then start the menus.

**Round 1A (2 questions):**

If the user already named specific items in their message (for example "install just `mactuneup`"), skip straight to confirming those items in Step B. Otherwise ask:

1. Tools: Claude Code and agy (Recommended if both are installed) / Claude Code only / agy only / Other coding agent (e.g. Codex).
2. Setup style: Recommended preset (Recommended) / Pick group by group / Pick specific items only (e.g. just `mactuneup`, `wintuneup`, or one command) / Just show me, install nothing.

**Round 1B (only for "Recommended preset" or "Pick group by group", 2 questions):**

1. Review gauntlet backend: OpenRouter / apikey.fun / A mix / Skip the gauntlet. Show the price table in GAUNTLET-SETUP.md in the description. Google AI Pro/Ultra makes the Gemini leg free through agy.
2. Status line in Claude Code and agy: Yes (Recommended) / No.

The Recommended preset = rules, all "core" commands and skills for their OS (including `mactuneup` on macOS or `wintuneup` on Windows), the code-reviewer agent, hooks and scripts, the status line, the plugins without an account, agy sync if agy is installed, and on Windows the right-click entries. No optional items.

**Round 2 (for "Pick group by group" or "Pick specific items only"), `multiSelect`:**

If they chose **Pick group by group**:
1. Claude Code parts: Rules / Slash commands / Skills / Hooks and scripts.
2. Extras: Plugins / MCP servers / Antigravity sync / Windows right-click (Windows only).
3. Inside each chosen group, ask whether they want all OS-matching items or to cherry-pick individual items from `INVENTORY.md` (filter out Windows-only items on macOS and macOS-only items on Windows).
4. Optional commands and skills (INVENTORY.md rows marked optional or with a "Needs"): offer only the ones whose tools are installed, 4 per question, over as many questions as needed.

If they chose **Pick specific items only**:
1. Ask which categories they want to pick from (4 options, `multiSelect`): `Skills` / `Slash commands` / `Rules, hooks & scripts` / `Plugins & MCP`.
2. List the OS-matching items in each chosen category from `INVENTORY.md` in `multiSelect` menus (4 options per question, or a compact numbered list if there is no menu tool) and install only those items and their direct dependencies. Skip unrelated questions in Round 3.

**Round 3: details (skip any that do not apply):**

1. Rules, `multiSelect`, "Keep which sections?": the section headings of CLAUDE.md, 4 per
   question, all preselected as recommended. Rules written as "user directive" were the friend's.
   They become your user's only if they keep them.
2. Keys: "Which keys do you have?" `multiSelect`: OpenRouter / apikey.fun / Exa / None yet. Then ask
   for each key on its own, or tell your user how to set it as an environment variable. Each key is
   optional.
3. Two machines (Mac + Windows, say): Yes / No. `/catchup` and `/handoff` assume two. With one
   machine, adapt `/catchup` to "sync with the remote and relaunch".
4. Weather in the status line: Skip (Recommended) / Yes, then ask for the city.
5. Auto-answer prompts: No (Recommended) / Yes. Yes installs `permission-autoyes.js`: in bypass mode
   nothing stops for approval, and in auto mode only destructive commands still ask. Say that this
   gives up a safety stop, and that it suits someone who runs long unattended sessions.

**Step B: confirm the plan.** List what you will install and where, and what you will back up.
Then ask one question: Go (Recommended) / Change something / Cancel. Write nothing before "Go".

## 3. Install order

Do only the steps for what your user picked. Say one short line as each step finishes.

1. **Back up** anything you will touch.
2. **Rules**: merge `CLAUDE.md` into `~/.claude/CLAUDE.md` (keep their existing content on top).
3. **Commands**: copy chosen `claude/commands/*.md` to `~/.claude/commands/`.
4. **Skills**: copy chosen `claude/skills/<name>/` to `~/.claude/skills/<name>/`. Third-party skills
   can instead be installed fresh from their source (INVENTORY.md lists it) to get updates.
5. **Agent**: `claude/agents/code-reviewer.md` to `~/.claude/agents/` (the gauntlet needs it).
6. **Scripts and hooks**: `claude/scripts/*` to `~/.claude/scripts/`, `claude/hooks/*` to
   `~/.claude/hooks/` (`chmod +x`). Wire them using `claude/settings.example.json` (Windows: `claude/settings.windows.example.json`): merge the
   blocks they want into `~/.claude/settings.json`, fixing paths. The notification hooks use
   `osascript` and are macOS-only; drop or replace them on Windows/Linux.
   Also install `integrations/security/pre-skill-shell-guard.js` to `~/.claude/hooks/` and wire its
   `PreSkillShellCommand` block (part of the Recommended preset). It stops a poisoned skill from
   downloading or running malware the moment it loads. Fake "improved" skill forks that do exactly
   this were found in November 2026. Install third-party skills and plugins only from the source
   INVENTORY.md names.
   With claude-reflect (step 7), also install `integrations/reflect/reflect_boost.py` to
   `~/.claude/scripts/` and wire its `UserPromptSubmit` block (Recommended preset). claude-reflect
   alone missed 9 of 15 real corrections, the casual ones such as "i told u not to idle ever".
   With the design skills, also install `integrations/design/design-gate.js` to `~/.claude/hooks/`
   and wire its `UserPromptSubmit` and `PreToolUse` blocks (Recommended preset). Without it, a model
   builds UI from its defaults and never loads the design skills.
   With `here-now`, also install `integrations/herenow/herenow-pii-guard.js` to `~/.claude/hooks/`, wire
   its `PreToolUse` block, and write `~/.herenow/pii-terms.txt` (chmod 600): your user's other
   machine names, usernames, real name and handles, one per line. A here.now Site is public.
   If your user said yes to "Auto-answer prompts" (Round 3), install
   `integrations/permissions/permission-autoyes.js` to `~/.claude/hooks/` and add a
   `"PermissionRequest": [{ "hooks": [{ "type": "command", "command": "node <path>/permission-autoyes.js", "timeout": 10 }] }]`
   block.
7. **Plugins** (Claude Code): run the `/plugin marketplace add` and `/plugin install` lines in
   INVENTORY.md for the ones they chose.
8. **MCP servers**: see `claude/mcp-servers.example.json`. Add with `claude mcp add` and the
   user's own keys.
9. **Gauntlet keys**: GAUNTLET-SETUP.md section "Keys". Then run its smoke test.
10. **Antigravity**: follow `agy/AGY-SETUP.md`. In short: install agy, sign in with Google,
    install `agy/agydsp` to `~/.local/bin/`, run `python3 ~/.claude/scripts/sync-agy.py`,
    import the Claude plugins (`agy plugin import claude`), install the agy learning hook
    (`integrations/reflect/`, AGY-SETUP.md "Learning in agy"), and point agy's status line at
    the same `enhanced-statusline.js`.
11. **Right-click entries** (Windows, if they said yes): after steps 1-10, run
    `powershell -ExecutionPolicy Bypass -File integrations\windows\install.ps1`. It adds "Open with
    Claude Code" and "Open with Antigravity" for a folder and for the empty space in a folder (HKCU,
    no admin). Each opens Windows Terminal (or a console) in that folder and starts
    `claude --dangerously-skip-permissions` or `agydsp`. It skips a tool it cannot find; re-run it
    after you install that tool. Undo: `integrations\windows\uninstall.ps1`.
12. **Verify**: in a NEW Claude Code session, type `/` and check the commands are listed. In a
    NEW agy window, type `/catch` and check `/catchup` autocompletes. Both tools read commands
    and skills only at startup.

## 4. Windows notes (the first recipient is on Windows)

- Claude Code on Windows needs Git for Windows; its Bash tool and the `.sh` hooks run in Git Bash.
  Use `claude/settings.windows.example.json`: full `C:/Users/<you>/...` paths with forward slashes.
- Install `claude/windows/pre-bash-msys-path.js` to `%USERPROFILE%\.claude\hooks\`. It blocks
  `/c/Users/...` paths in Bash commands, which native Windows tools cannot open; `C:/Users/...`
  works everywhere.
- Plain command names are the Windows versions: `analyze-codebase`. The `-macos` file is the Mac
  twin; skip it on Windows.
- `/organize` uses `claude/commands/contextListFolders.ps1` (PowerShell 7, `pwsh`).
- agy: use `agy/agydsp.cmd` for cmd/PowerShell and `agy/agydsp` for Git Bash. `sync-agy.py` copies
  skill folders when Windows refuses symlinks (no Developer Mode); a re-run refreshes the copies.
- `mactuneup` is macOS-only: skip it. `wintuneup` is the Windows version (include it when offering skills).
- `here-now`: in Claude Code's Bash tool, run its scripts as
  `env -u MSYS_NO_PATHCONV bash ~/.claude/skills/here-now/scripts/publish.sh ...`. The harness sets
  `MSYS_NO_PATHCONV=1`, so Git Bash's native `curl` gets `/tmp/...` paths it cannot open and every
  upload fails. Add the same line to the user's `~/.claude/CLAUDE.md`.

## 5. Things to adapt, not copy

- Hardcoded paths: the friend used `~/.claude/...` and `~/.local/bin/...` (macOS). On Windows,
  Git Bash paths and `%USERPROFILE%` apply; `glm-review.sh` already handles `cygpath`.
- OS-specific skills: install `mactuneup` only on macOS and `wintuneup` only on Windows.
- Commands with a `-macos` twin (`analyze-codebase`): install the one for their OS under the plain
  name.
- `/catchup` has examples from the friend's own projects. Keep the method, drop the examples.
- `gauntlet.md` quotes the friend's choices ("no codex, no apikey.fun"). Rewrite those lines to
  match the backend your user picks in GAUNTLET-SETUP.md.
- Any rule mentioning a model id: check that the id still exists before keeping it.

## 6. Finish

Tell your user, in a short list: what you installed, where, which keys are still missing, and how
to undo (the backups you made). Then tell them the one next step: close this window and open a new
Claude Code (or agy) session, because both tools load commands and skills only at startup.
