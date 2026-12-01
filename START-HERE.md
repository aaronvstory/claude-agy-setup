# START HERE (for the AI agent doing the install)

You are Claude Code or Antigravity (agy), and your user got this folder from a friend. It is the
friend's working setup for both tools: slash commands, skills, a review "gauntlet", hooks, a status
line, global rules, plugins and MCP servers. Your job: **interview your user, then install the
parts they want, adapted to their machine**. Do not copy blindly. The friend's paths, OS and habits
are not your user's.

All API keys and personal details were removed. Wherever a key is needed, your user supplies their
own. Never invent one, and never print a key back once they give it to you.

## 1. Read first

1. `INVENTORY.md`: every item, what it does, what it needs (CLI, key, OS).
2. `CLAUDE.md`: the friend's global working rules (the "best of"). It goes in as the user's global
   rules for Claude Code and is synced to agy.
3. `GAUNTLET-SETUP.md`: the multi-model code review, with backend options and prices.
4. `agy/AGY-SETUP.md`: how the same setup reaches Antigravity.

## 2. Interview your user (ask, then wait)

Ask these in one message, short, with the default in brackets:

1. OS and shell? Which tools: Claude Code, Antigravity CLI (agy), or both? [both]
2. Is there already a `~/.claude/CLAUDE.md`, commands, skills or settings? [check yourself first:
   `ls ~/.claude ~/.gemini/config`; never overwrite, merge, and back up as `*.bak-<date>`]
3. Which groups from INVENTORY.md? [all of "core"; ask about "optional"]
4. Gauntlet backend: OpenRouter, apikey.fun, or a mix? Do they have Google AI Pro/Ultra (makes the
   Gemini leg free through agy)? Show them the price table in GAUNTLET-SETUP.md.
5. Keys they have or will get: OpenRouter, apikey.fun, Exa, Vercel login. Each is optional.
6. Do they work across two machines (Mac + Windows, say)? `/catchup` and `/handoff` assume that.
   If one machine only, adapt `/catchup` to "sync with the remote and relaunch".
7. Rule-by-rule: walk them through the section headings of CLAUDE.md and drop the ones they don't
   want. Rules written as "user directive" were the friend's. They become your user's only if they
   say yes.
8. Statusline city for weather? [skip weather]
9. Do they want the friend's status line in Claude Code and agy? [yes]
10. Add right-click "Open with Claude Code / Antigravity" entries to Explorer? [yes on Windows]

## 3. Install order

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
7. **Plugins** (Claude Code): run the `/plugin marketplace add` and `/plugin install` lines in
   INVENTORY.md for the ones they chose.
8. **MCP servers**: see `claude/mcp-servers.example.json`. Add with `claude mcp add` and the
   user's own keys.
9. **Gauntlet keys**: GAUNTLET-SETUP.md section "Keys". Then run its smoke test.
10. **Antigravity**: follow `agy/AGY-SETUP.md`. In short: install agy, sign in with Google,
    install `agy/agydsp` to `~/.local/bin/`, run `python3 ~/.claude/scripts/sync-agy.py`,
    import the Claude plugins (`agy plugin import claude`), and point agy's status line at the same
    `enhanced-statusline.js`.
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
- Plain command names are the Windows versions: `sp`, `triplecheck`, `dualcheck`,
  `analyze-codebase`. The `-macos` files are the Mac twins; skip them on Windows.
- `/organize` uses `claude/commands/contextListFolders.ps1` (PowerShell 7, `pwsh`).
- `/hulud-kit` uses `extras/shai-hulud/shai-hulud-audit.ps1` on Windows.
- agy: use `agy/agydsp.cmd` for cmd/PowerShell and `agy/agydsp` for Git Bash. `sync-agy.py` copies
  skill folders when Windows refuses symlinks (no Developer Mode); a re-run refreshes the copies.
- `mactuneup` is macOS-only: skip it.

## 5. Things to adapt, not copy

- Hardcoded paths: the friend used `~/.claude/...` and `~/.local/bin/...` (macOS). On Windows,
  Git Bash paths and `%USERPROFILE%` apply; `glm-review.sh` already handles `cygpath`.
- Commands with a `-macos` twin (`sp`, `triplecheck`, `dualcheck`, `analyze-codebase`): install
  the one for their OS under the plain name.
- `/triplecheck` and `/dualcheck` call other CLIs (Gemini CLI, Codex, Droid). Install those only
  if the user wants those commands; otherwise skip the commands.
- `/catchup` has examples from the friend's own projects. Keep the method, drop the examples.
- `gauntlet.md` quotes the friend's choices ("no codex, no apikey.fun"). Rewrite those lines to
  match the backend your user picks in GAUNTLET-SETUP.md.
- Any rule mentioning a model id: check that the id still exists before keeping it.

## 6. Finish

Tell your user, in a short list: what you installed, where, which keys are still missing, and how
to undo (the backups you made).
