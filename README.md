# Claude Code + Antigravity setup kit

A tested setup for [Claude Code](https://claude.com/claude-code) and the Antigravity CLI (`agy`):
slash commands, skills, a multi-model code review "gauntlet", hooks, a status line, global rules,
plugins and MCP servers. Works on Windows and macOS.

Your own AI agent installs it for you. It asks what you want through short menus and installs only
what you pick.

Overview page: https://mindful-fennel-tq8q.here.now/

## Quick start: paste one line

Open Claude Code (or `agy`) in any folder and paste this:

```
Set me up from https://github.com/aaronvstory/claude-agy-setup : clone it, read START-HERE.md, then walk me through the menus and install only what I pick.
```

The agent then:

1. Clones this repo to `~/claude-agy-setup`.
2. Checks what you already have (tools, config, existing commands), so it asks only what it cannot see.
3. Shows menus: a recommended preset, or pick group by group.
4. Shows the plan and waits for your "go".
5. Backs up anything it touches, installs, and checks that it works.
6. Tells you what it installed and how to undo it.

## Or clone it yourself

```
git clone https://github.com/aaronvstory/claude-agy-setup
cd claude-agy-setup
claude        # or: agy
```

Then say: `Read START-HERE.md and set me up.`

## What you can pick

| Group | What you get | Needs |
|---|---|---|
| Rules | Global working rules (`CLAUDE.md`). You keep or drop each section. | - |
| Slash commands | `/catchup`, `/handoff`, `/gauntlet`, `/afk`, `/sp` and about 30 more | Some need `gh` or other CLIs |
| Skills | Design, writing, PR review, browser automation and more | Some need a CLI |
| Review gauntlet | Claude, GLM, DeepSeek and Gemini review your branch in parallel before a merge | An OpenRouter or apikey.fun key; Gemini is free with Google AI Pro/Ultra |
| Status line | Model, folder, git, context bar, cost. In agy it also shows the plan quota. | Node |
| Plugins | claude-reflect, ponytail, last30days, vercel | - |
| MCP servers | Exa web search, REA reverse engineering | Exa key; REA engines optional |
| Antigravity sync | The same rules, commands and skills in `agy`, on your Google plan | agy, Python 3 |
| Windows right-click | "Open with Claude Code / Antigravity" in Explorer | Windows |

The full list, item by item: [INVENTORY.md](INVENTORY.md).

## What you need

- Claude Code, agy, or both. Git. On Windows, Git for Windows.
- No API keys are required. Each key only unlocks one optional part. None are included: bring your own.

## Safe by default

- The agent asks before each group and shows the plan before it writes anything.
- It backs up every file it changes (`*.bak-<date>`) and never overwrites your config.
- It never prints a key back to you.
- At the end it lists the backups, so you can undo everything.

## Files

| File | What |
|---|---|
| [START-HERE.md](START-HERE.md) | Instructions for the installing agent |
| [INVENTORY.md](INVENTORY.md) | Every command, skill, plugin and MCP server, with what each needs |
| [CLAUDE.md](CLAUDE.md) | The global working rules |
| [GAUNTLET-SETUP.md](GAUNTLET-SETUP.md) | Multi-model code review: OpenRouter / apikey.fun options and prices |
| [agy/AGY-SETUP.md](agy/AGY-SETUP.md) | Bringing the same setup to Antigravity |
| [integrations/windows/](integrations/windows/) | Optional: Explorer right-click "Open with Claude Code / Antigravity" |
| [site/](site/) | The overview page, built from INVENTORY.md. After any kit change: `python site/build.py`, then publish `site/dist` to the slug in `site/SLUG` (command in `site/build.py`) |

Third-party skills keep their own LICENSE files. Skills without a license that allows
redistribution are listed in INVENTORY.md with their source instead of included.
