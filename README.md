# Claude Code + Antigravity setup kit

A tested setup for [Claude Code](https://claude.com/claude-code) and the Antigravity CLI (`agy`):
slash commands, skills, a multi-model code review "gauntlet", hooks, a status line, global rules,
plugins and MCP servers. Works on Windows and macOS.

Your own AI agent installs it for you. It asks what you want through short menus and installs only
what you pick.

Overview page: https://mindful-fennel-tq8q.here.now/

## For AI agents reading this repo

If a user shared this repo link with you, do not install everything blindly. Read [START-HERE.md](START-HERE.md) and [INVENTORY.md](INVENTORY.md), inspect their OS and existing tools first, then walk them through interactive pick-and-choose menus (recommended preset, group by group, or individual items like just `mactuneup` or `wintuneup`). Back up anything you touch and wait for their "Go" before writing files.

## Quick start: just share the repo link

Paste this into Claude Code, `agy`, or any coding agent:

```
Set me up from https://github.com/aaronvstory/claude-agy-setup : clone it, read START-HERE.md, walk me through the pick-and-choose menus, and install only what I pick.
```

You can also just drop `https://github.com/aaronvstory/claude-agy-setup` into your agent and tell it what you want (for example "grab wintuneup" or "show me what's in here"); this README directs agents to `START-HERE.md` automatically. The agent then:

1. Clones this repo to `~/claude-agy-setup` and reads [START-HERE.md](START-HERE.md).
2. Checks what you already have (OS, tools, config, existing commands), so it asks only what it cannot see.
3. Shows menus: a recommended preset, group by group, or pick individual skills and commands only (for example just `mactuneup` or `wintuneup`).
4. Shows the plan and waits for your "Go".
5. Backs up anything it touches, installs only what you picked, and checks that it works.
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
| Slash commands | `/catchup`, `/handoff`, `/gauntlet`, `/afk` and about 10 more | Some need `gh` or other CLIs |
| Skills | Design, writing, Mac/Windows tune-up (`mactuneup`, `wintuneup`), browser automation and more | Some need a CLI |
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
