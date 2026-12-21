# Set up this computer

For a user who shared this repository, install the full portable kit for their own accounts.
Use the active assistant. No particular provider, payment or API key is required to start.

**Offer Gauntlet by itself or the full kit** when the user shares just the link.
If they want Gauntlet alone, skip provider installation and the full preset.
After step 1, run `python3 install.py --gauntlet-only` (Windows `python install.py --gauntlet-only`).
For a requested upgrade from Dualcheck, append `--replace-dualcheck` to archive the old entries.
Verify autocomplete in a new thread, report missing providers and stop. Never run the full
installer as a follow-up to a standalone request.

1. Check Git and Python 3. Help install missing prerequisites from the official links in
   [README.md](README.md). Clone this repository into a new folder or reuse its checkout.
   For an existing clean checkout, update with `git pull --ff-only`. Preserve local edits.
2. Run `python3 install.py --doctor` (Windows `python install.py --doctor`). Report detected
   clients and sign-ins. Never read credential stores, infer a paid tier or ask for secrets in chat.
3. If the user already named their tools, use that selection. Otherwise ask once which tools to
   add. Offer T3 Code desktop with existing providers, Codex for ChatGPT, Claude Code for
   Claude or Console, and Antigravity for Google. Allow any combination, including existing tools
   only. Explain that the setup uses official installers and writes user-level configuration.
4. Run `python3 install.py --setup t3,codex` with the actual comma-separated selection.
   For existing tools only, use `python3 install.py --all`. Both include the portable commands,
   skills and supported hooks. Use `--guided` when the user is driving the terminal.
   No purchase or automatic acceptance of permission prompts. If a package manager is missing,
   guide the user through the official download linked in README.md and recheck detection.
5. Help finish provider sign-in in the provider’s own UI using the README table. Rerun
   `--doctor`. If a new CLI appeared only after reopening the shell, rerun `--all`.
   Open T3 Code, add a project and select a signed-in provider. Verify the new thread’s
   autocomplete for `/handoff`, `/cleanup` and `/gauntlet`. In Codex look for `/skill:name`.
   Do not invoke the review or merge workflow as a smoke test.

### What `install.py` does automatically

1. Detects OS (`macos`, `windows`, `linux`) and installed tools (T3 Code, `codex`, `claude`, `agy`, `node`).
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

8. Codex discovers installed commands and skills through `~/.codex/skills/`. Existing user skills are preserved.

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
