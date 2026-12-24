# Set up T3 Code, Codex, Claude Code and Antigravity

**For code review alone, choose Gauntlet only.** To set up a development environment,
choose the full kit. Both work with your own accounts.

| Choose | What changes |
|---|---|
| **Gauntlet only** | Installs a read-only review command, skill entries and two local helpers. Leaves global rules, permission settings and plugins alone. |
| **Full kit** | Adds 26 commands, bundled skills, global working rules, hooks, plugins and a status line. Its Gauntlet workflow can fix code, push and merge. |
| **Check this computer** | `python3 install.py --doctor` reports detected tools and provider sign-in status without installing the kit. |

[Browse the setup and command catalog](https://mindful-fennel-tq8q.here.now/)

## Just want Gauntlet?

Paste this with the repo link into your coding assistant.

> Install only /gauntlet from this repo. Archive my old /dualcheck, keep my other settings,
> and verify /gauntlet appears in T3 Code without starting a review.

From a checkout or extracted repository ZIP, run the command for your system.

| System | Install only Gauntlet |
|---|---|
| macOS / Linux | `python3 install.py --gauntlet-only` |
| Windows | `python install.py --gauntlet-only` |

**Upgrading from Dualcheck?** Append `--replace-dualcheck` to move the old entries
to `~/.review-backups/` after installation. Add `--dry-run` to preview the changes.
If a custom Gauntlet skill already exists, check the reported path before replacing it.

Start a fresh thread, type `/gauntlet` and select the matching skill. The
[standalone skill](skills/gauntlet/SKILL.md) only reviews. It uses available Claude,
Codex GPT-6.3 Astra, Gemini, GLM and DeepSeek access and reports skipped reviewers.
The last two need an OpenRouter key. Use Git Bash on Windows for the review helpers.
One reviewer can still give feedback. Fewer than two independent results count as incomplete coverage.

**Before reviewing private code**, confirm that you can share the patch with the selected
providers. Reviews can send code outside your computer and incur charges. Never include
credentials in a patch or paste them into a chat. The public repository and setup page
identify the hosting account. A repository link is not anonymous.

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
To update a Git checkout, run `git pull --ff-only`, then rerun the preset you chose.
Keep `--gauntlet-only` for standalone review. Use `--all` only for the full kit.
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

## What the full kit includes

| Group | What you get | Needs |
|---|---|---|
| Rules | Global working rules (`CLAUDE.md`), merged below any rules you already have | - |
| Slash commands | `/catchup`, `/recap`, `/handoff`, `/gauntlet`, `/afk`, `/analyze-codebase`, `/deep`, `/superpowers-*` | 12 core and 14 optional commands. Some need `gh` |
| Skills | Design (`impeccable`, `better-*`), writing (`unslop`), PR review, browser automation, `mactuneup` (Mac), `wintuneup` (Windows) | Some need a CLI |
| Review gauntlet | Claude, GLM, DeepSeek, Gemini and Codex GPT-6.3 Astra review your branch in parallel before a merge | Configured provider accounts, model access and a key for GLM and DeepSeek |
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

## Settings and backups

- Preview changes with `--dry-run`. The full kit merges managed rules and settings into
  the Claude configuration. It sets the default permission mode to `auto` when unset.
  The separate `--auto-yes` permission hook is opt-in.
- Review [the global rules](CLAUDE.md) before installing the full kit. They include
  automatic merge and relaunch instructions. Even `--minimal` installs global rules.
- The installer prints backup paths for replaced files. Save that list for rollback.
  Standalone review backups live in `~/.review-backups/`. Full installs also use
  `~/.claude/backups/` and dated backups beside configuration files.

## Files

| File | What |
|---|---|
| [install.py](install.py) | Guided setup, review-only setup, diagnostics and presets for macOS, Linux and Windows |
| [START-HERE.md](START-HERE.md) | Instructions for the installing agent |
| [INVENTORY.md](INVENTORY.md) | Every command, skill, plugin and MCP server, with what each needs |
| [CLAUDE.md](CLAUDE.md) | The global working rules |
| [GAUNTLET-SETUP.md](GAUNTLET-SETUP.md) | Multi-model code review: OpenRouter / apikey.fun options and prices |
| [agy/AGY-SETUP.md](agy/AGY-SETUP.md) | Bringing the same setup to Antigravity |
| [integrations/windows/](integrations/windows/) | Optional: Explorer right-click "Open with Claude Code / Antigravity" |
| [site/](site/) | The overview page, built from INVENTORY.md. After any kit change: `python site/build.py`, then publish `site/dist` to the slug in `site/SLUG` (command in `site/build.py`) |

Third-party skills keep their own LICENSE files. Skills without a license that allows
redistribution are listed in INVENTORY.md with their source instead of included.
