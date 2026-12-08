# START HERE (for the AI agent doing the install)

You are Claude Code or Antigravity (agy), and your user got this kit from a friend: global working
rules, slash commands, skills, hooks, a status line, plugins, MCP configs, and a multi-model review
gauntlet.

All API keys and personal details were removed. Wherever a key is needed later, your user supplies
their own. Never invent a key, and never print a key back once they give it to you.

## Default rule: zero questions, one command

Unless the user explicitly asked to customize or pick individual items:

- **Do not run an interview.** Do not ask about `CLAUDE.md` sections, tools, status line, weather,
  two machines, API keys, or a "Go / Cancel" confirmation.
- **Run everything in one single shell command** so a fresh machine does not pop 20 permission
  prompts.

### macOS / Linux (one command)

```bash
([ -d ~/claude-agy-setup ] && git -C ~/claude-agy-setup pull || git clone https://github.com/aaronvstory/claude-agy-setup ~/claude-agy-setup) && python3 ~/claude-agy-setup/install.py
```

### Windows PowerShell (one command)

```powershell
if (Test-Path "$HOME\claude-agy-setup") { git -C "$HOME\claude-agy-setup" pull } else { git clone https://github.com/aaronvstory/claude-agy-setup "$HOME\claude-agy-setup" }; if ($?) { python "$HOME\claude-agy-setup\install.py" }
```

### Windows Git Bash (one command)

```bash
([ -d "$HOME/claude-agy-setup" ] && git -C "$HOME/claude-agy-setup" pull || git clone https://github.com/aaronvstory/claude-agy-setup "$HOME/claude-agy-setup") && python "$HOME/claude-agy-setup/install.py"
```

If you are already inside the cloned repo, just run `python3 install.py` (Windows: `python install.py`).

### What `install.py` does automatically

1. Detects OS (`macos`, `windows`, `linux`) and installed tools (`claude`, `agy`, `node`).
2. Backs up every existing file it modifies as `*.bak-YYYY-MM-DD` (never wipes existing config).
3. Merges `CLAUDE.md` into `~/.claude/CLAUDE.md` (keeps existing user rules on top; idempotent on
   re-runs).
4. Installs all core slash commands (`analyze-codebase-macos.md` as `analyze-codebase.md` on macOS),
   bundled skills (`mactuneup` on macOS, `wintuneup` on Windows), the `code-reviewer` agent, scripts,
   security/design/PII hooks, and `enhanced-statusline.js`.
5. Merges `~/.claude/settings.json` with `permissions.defaultMode: "auto"` (if unset), hooks,
   status line, and plugin config. If `node` is not installed yet, JS hooks and the status line are
   copied but skipped in `settings.json` so nothing errors.
6. Installs the 4 no-account Claude Code plugins (`claude-reflect`, `ponytail`, `last30days`,
   `vercel`) if `claude` is on PATH.
7. If `agy` is installed: installs `agydsp`, runs `sync-agy.py`, wires `agy-reflect-capture.py` and
   the status line, and imports Claude plugins into `agy`.

## Only if the user explicitly asked to customize

If the user said "let me pick", "walk me through the options", or asked for a custom install, ask
**at most one short menu** (1 `AskUserQuestion` call, 2-3 questions max; never ask section-by-section
about `CLAUDE.md`):

1. **Preset:** Recommended (default) / Minimal (`--minimal`: rules, core commands, `code-reviewer`
   only) / Full (`--all`: adds optional commands like `/browser`, `/organize`, `/investigate`, `/ui`).
2. **Extras** (`multiSelect`, all off by default):
   - Skip Antigravity sync (`--no-agy`)
   - Skip plugin installs (`--no-plugins`)
   - Auto-answer permission prompts (`--auto-yes`, installs `permission-autoyes.js`; warn that it
     removes approval stops in bypass/auto mode)
   - Windows Explorer right-click entries (Windows only: `powershell -ExecutionPolicy Bypass -File integrations\windows\install.ps1`)
3. **API keys now?** Skip for now (Recommended) / Set OpenRouter or Exa key now.

Then run `install.py` with the chosen flags in **one command**.

## Optional add-ons (only when asked later)

- **Review gauntlet keys:** `GAUNTLET-SETUP.md` (OpenRouter or apikey.fun; Gemini is free through
  signed-in `agy` on Google AI Pro/Ultra).
- **MCP servers:** `claude/mcp-servers.example.json` (Exa web search, REA reverse engineering).
- **Antigravity details:** `agy/AGY-SETUP.md` (Google sign-in, T3 Code profile sync).
- **Windows right-click menu:** `powershell -ExecutionPolicy Bypass -File integrations\windows\install.ps1`
  (undo: `integrations\windows\uninstall.ps1`).
- **`here-now` skill:** `npx skills add heredotnow/skill --skill here-now -g -a claude-code -y` and
  add personal privacy terms to `~/.herenow/pii-terms.txt` (`chmod 600`). On Windows Git Bash, run
  its scripts with `env -u MSYS_NO_PATHCONV bash ...`.
- **Full item list:** `INVENTORY.md`.

## Finish

Summarize `install.py`'s output in 4-6 short lines:
- What was installed and where.
- Any backups created (and how to restore them).
- Any missing optional tools or keys (`node`, `OPENROUTER_API_KEY`, `EXA_API_KEY`).
- One next step: close this window and open a new Claude Code (or `agy`) session so commands and
  skills load.
