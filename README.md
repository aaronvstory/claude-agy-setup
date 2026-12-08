# Claude Code + Antigravity setup kit

A tested setup for [Claude Code](https://claude.com/claude-code) and the Antigravity CLI (`agy`):
slash commands, skills, a multi-model code review "gauntlet", hooks, a status line, global rules,
plugins and MCP servers. Works on Windows and macOS.

Installs the recommended preset in one command with zero interview questions and automatic backups.

Overview page: https://mindful-fennel-tq8q.here.now/

## Quick start: one command in Terminal (zero prompts)

Fastest on a fresh Mac or PC. No menu quiz, no Claude permission popups:

**macOS / Linux:**

```bash
git clone https://github.com/aaronvstory/claude-agy-setup ~/claude-agy-setup && python3 ~/claude-agy-setup/install.py
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/aaronvstory/claude-agy-setup "$HOME\claude-agy-setup"; python "$HOME\claude-agy-setup\install.py"
```

Re-run `python3 ~/claude-agy-setup/install.py` anytime after `git pull` to update cleanly.

## Or paste one line into Claude Code / agy

Open Claude Code (or `agy`) in any folder and paste this:

```
Set me up from https://github.com/aaronvstory/claude-agy-setup : clone it, read START-HERE.md, and install it.
```

By default the agent runs `install.py` in one command with no questions. Want to pick piece by piece
instead? Add `let me customize the options` to the prompt, or pass flags directly to `install.py`:

```bash
python3 install.py --dry-run      # preview without writing
python3 install.py --minimal      # rules, core commands, and code-reviewer only
python3 install.py --all          # recommended plus optional commands
python3 install.py --no-agy       # skip Antigravity sync
python3 install.py --no-plugins   # skip plugin installs
python3 install.py --auto-yes     # opt in to permission-autoyes.js
```

## What gets installed

| Group | What you get | Needs |
|---|---|---|
| Rules | Global working rules (`CLAUDE.md`), merged below any rules you already have | - |
| Slash commands | `/catchup`, `/handoff`, `/gauntlet`, `/afk`, `/analyze-codebase`, `/deep`, `/superpowers-*` | Some need `gh` |
| Skills | Design (`impeccable`, `better-*`), writing (`unslop`), PR review, browser automation, `mactuneup` (Mac), `wintuneup` (Windows) | Some need a CLI |
| Review gauntlet | Claude, GLM, DeepSeek and Gemini review your branch in parallel before a merge | OpenRouter or apikey.fun key (add later); Gemini is free with Google AI Pro/Ultra |
| Status line | Model, folder, git, context bar, cost. In agy it also shows the plan quota. | Node |
| Hooks & scripts | Security skill guard, design gate, PII publish guard, slow-suite guard, reflect boost | Node / Python 3 |
| Plugins | `claude-reflect`, `ponytail`, `last30days`, `vercel` | `claude` CLI |
| Antigravity sync | The same rules, commands, skills, status line and `agydsp` launcher in `agy` | `agy`, Python 3 |
| Optional extras | Exa & REA MCP servers, Windows Explorer right-click, `here-now` skill | See `INVENTORY.md` |

The full list, item by item: [INVENTORY.md](INVENTORY.md).

## What you need

- Claude Code, `agy`, or both. Git and Python 3. On Windows, Git for Windows.
- Node.js is recommended (for JS hooks and the status line); if missing, `install.py` skips wiring
  the JS hooks cleanly until you install Node and re-run it.
- No API keys are required up front. Each key only unlocks one optional part. None are included.

## Safe by default

- Backs up every existing file it touches (`*.bak-YYYY-MM-DD`) and never overwrites your rules or
  settings.
- Safe to re-run: merges hooks and rules idempotently without duplicating entries.
- Never prints an API key back to you.
- Lists every backup at the end so you can undo everything cleanly.

## Files

| File | What |
|---|---|
| [install.py](install.py) | Zero-prompt cross-platform installer (macOS, Linux, Windows) |
| [START-HERE.md](START-HERE.md) | Instructions for the installing agent |
| [INVENTORY.md](INVENTORY.md) | Every command, skill, plugin and MCP server, with what each needs |
| [CLAUDE.md](CLAUDE.md) | The global working rules |
| [GAUNTLET-SETUP.md](GAUNTLET-SETUP.md) | Multi-model code review: OpenRouter / apikey.fun options and prices |
| [agy/AGY-SETUP.md](agy/AGY-SETUP.md) | Bringing the same setup to Antigravity |
| [integrations/windows/](integrations/windows/) | Optional: Explorer right-click "Open with Claude Code / Antigravity" |
| [site/](site/) | The overview page, built from INVENTORY.md. After any kit change: `python site/build.py`, then publish `site/dist` to the slug in `site/SLUG` (command in `site/build.py`) |

Third-party skills keep their own LICENSE files. Skills without a license that allows
redistribution are listed in INVENTORY.md with their source instead of included.
