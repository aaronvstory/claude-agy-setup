# Set up T3 Code, Codex, Claude Code and Antigravity

**Got this link from a friend?** Pick the tools you use. One provider is enough.
The guided installer checks this computer, installs missing tools you select, backs up
configuration and adds the full portable command and skill collection.

[Browse the setup and command catalog](https://mindful-fennel-tq8q.here.now/)

## Just want Gauntlet?

Paste this with the repo link into your coding assistant.

> Install only /gauntlet from this repo. Archive my old /dualcheck, keep my other settings,
> and verify /gauntlet appears in T3 Code without starting a review.

Or run `python3 install.py --gauntlet-only --replace-dualcheck` from the checkout
(Windows `python install.py --gauntlet-only --replace-dualcheck`). For an older clone,
run `git pull --ff-only` first. Without an old command, `--gauntlet-only` is enough.
The replacement moves legacy entries to `~/.review-backups/`. No global rules, hooks or plugins change.

Start a fresh thread, type `/gauntlet` and select the matching skill. The
[standalone skill](skills/gauntlet/SKILL.md) only reviews. It uses available Claude,
Codex GPT-6.3 Astra, Gemini, GLM and DeepSeek access and reports skipped reviewers.
The last two need an OpenRouter key. Use Git Bash on Windows for the review helpers.
The full kit also includes automatic fixes and merge steps.

## Have an AI coding assistant already?

Paste this with the repository link into your assistant.

> Read START-HERE.md in this repository. Check my installed tools. Help me set up T3 Code
> with my existing accounts and all the custom commands. Verify the installation.

## Starting from scratch?

Install [Git](https://git-scm.com/downloads) and [Python 3](https://www.python.org/downloads/)
if missing. On Windows enable Python on PATH. Open a new terminal. Alternatively download
the repository ZIP, extract it, open a terminal there and run `python install.py --guided`
(`python3` on macOS).

**macOS / Linux:**

```bash
git clone https://github.com/aaronvstory/claude-agy-setup ~/claude-agy-setup && python3 ~/claude-agy-setup/install.py --guided
```

**Windows (PowerShell):**

```powershell
git clone https://github.com/aaronvstory/claude-agy-setup "$HOME\claude-agy-setup"; if ($LASTEXITCODE -eq 0) { python "$HOME\claude-agy-setup\install.py" --guided }
```

Choose **G** for Gauntlet alone or **Enter** for the full kit. For the full kit, enter a comma-separated list like `t3,codex` or `t3,claude,agy`.
Press Enter to keep just the tools already installed. Existing providers remain available.
The installer never buys a subscription or asks you to paste passwords or tokens.

| What you use | Choose | Finish in the provider’s own window |
|---|---|---|
| [T3 Code desktop](https://t3.codes/docs/install) | `t3` | Open a project and select a provider. Uses Homebrew on Mac, WinGet on Windows, otherwise [download the app](https://t3.codes/download). |
| [Codex](https://developers.openai.com/codex/cli/) | `codex` | Run `codex login` and choose your ChatGPT account or supported alternative. |
| [Claude Code](https://code.claude.com/docs/en/setup) | `claude` | Run `claude auth login` with Claude or Console access. |
| [Google Antigravity](https://antigravity.google/docs/getting-started/) | `agy` | Run `agy login` with your Google account. |

Reopen the terminal after installing new tools so it picks up changes to PATH.
Provider access and model availability depend on your account. API billing can be separate.
The installer checks executables and sign-in status, never your subscription tier.
Optional GLM and DeepSeek reviews use a separate provider key. Missing reviewers are reported.
Extra commands for external apps require those apps to be installed and configured.

Run `python3 install.py --doctor` to check detection again. In T3 Code start a fresh thread,
type `/handoff` and check suggestions before running anything. See [all commands](INVENTORY.md).
Update from the checkout with `git pull --ff-only` then `python3 install.py --all`.
Use `python` on Windows.

## Already configured?

Run `python3 install.py` for the original zero-question preset, or use these options.

```bash
python3 install.py --setup t3,codex  # selected tools plus all portable commands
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
| Review gauntlet | Claude, GLM, DeepSeek, Gemini and Codex GPT-6.3 Astra review your branch in parallel before a merge | OpenRouter or apikey.fun key (add later); Gemini is free with Google AI Pro/Ultra |
| Status line | Model, folder, git, context bar, cost. In agy it also shows the plan quota. | Node |
| Hooks & scripts | Security skill guard, design gate, PII publish guard, slow-suite guard, reflect boost | Node / Python 3 |
| Plugins | `claude-reflect`, `ponytail`, `last30days`, `vercel` | `claude` CLI |
| Antigravity sync | The same rules, commands, skills, status line and `agydsp` launcher in `agy` | `agy`, Python 3 |
| Optional extras | Exa & REA MCP servers, Windows Explorer right-click, `here-now` skill | See `INVENTORY.md` |

The full list, item by item: [INVENTORY.md](INVENTORY.md).

## Codex and T3 Code

With Codex installed, the installer adds missing skills in `~/.codex/skills/` that read the
installed Claude command or skill at invocation time. Existing Codex and shared
`~/.agents/skills/` entries take precedence. A pre-existing `cleanup` skill wins over the bundled cleanup command.

Open a fresh Codex thread in T3 Code. Type `/gauntlet` or `/handoff` and select the
matching `/skill:gauntlet` or `/skill:handoff` entry. Codex also accepts `$gauntlet`
and `$handoff`. Run `codex login` for the GPT-6.3 Astra review.

## What you need

- Codex, Claude Code, `agy`, or any combination. Git and Python 3. On Windows, Git for Windows.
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
