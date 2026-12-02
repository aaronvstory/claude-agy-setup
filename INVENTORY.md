# Inventory

Core = the friend uses it a lot or it carries the workflow. Optional = niche or needs extra tools.
Friend's most-used: `/catchup` (83x), `/handoff`, `/sp`, `/triplecheck`, `/afk`, `/gauntlet`, `/mactuneup`, `/analyze-codebase`, `/reflect`.

## Slash commands (`claude/commands/` -> `~/.claude/commands/`)

| Command | Group | What it does | Needs |
|---|---|---|---|
| `/afk` | core | AFK autopilot: push branch, open PR, run code-reviewer subagent + /codex + /glm, address findings in a self-scheduled loop. No questions until I'm back. | gh CLI; calls /codex (swap for /gauntlet if no Codex) |
| `/analyze-codebase-macos` | core | Generate comprehensive analysis and documentation of entire codebase (macOS optimized) | - |
| `/analyze-codebase` | core | Generate comprehensive analysis and documentation of entire codebase | - |
| `/analyze` | core | Analyze code quality, security, performance, and architecture | - |
| `/browser` | optional | Browser-based testing and documentation - NO CODE FIXING | agent-browser CLI; Windows paths inside |
| `/build` | core | Build, compile, and package projects with error handling and optimization | - |
| `/catchup` | core | Reconcile this box with the remote (intelligent merge), light cross-OS sanity check, then relaunch the app | git; written for 2 machines, adapt |
| `/deep` | core | /deep - Deep Dive Mode for Current Session | - |
| `/design` | core | Design system architecture, APIs, and component interfaces | - |
| `/disable-all-mcps` | optional | Disable all MCPs except desktop-commander for this project | - |
| `/document` | core | /document - Document Progress & Findings | - |
| `/dualcheck-macos` | optional | Dual-AI analysis (Gemini + Droid) - FAST code review OR custom prompts for any task (macOS) | Gemini CLI + Droid |
| `/dualcheck` | optional | Dual-AI analysis (Gemini + Droid) - FAST code review OR custom prompts for any task | Gemini CLI + Droid |
| `/enhance` | core | /enhance - Prompt Enhancement for Fresh Sessions | - |
| `/explain` | core | Explanatory Mode | - |
| `/feature-dev` | core | Guided feature development with codebase understanding and architecture focus | - |
| `/gauntlet` | core | Run the review gauntlet on the current branch: a code-reviewer subagent + /glm + /deepseek through OpenRouter + /gemini (Gemini 4 Neon, high) through agy on ... | glm skill + keys, code-reviewer agent |
| `/git` | core | Git operations with intelligent commit messages and branch management | - |
| `/handoff` | core | Create session handoff before context limit - preserves full work state for fresh session | - |
| `/investigate` | optional | Full autonomous investigation of a project using ALL tools (A0, Gemini, Codex, Chrome) | several MCPs/CLIs, adapt |
| `/organize` | optional | Intelligently organize projects: archive clutter, consolidate redundant files, verify usage. Single comprehensive plan, minimal back-and-forth. | PowerShell helper (Windows) |
| `/pr-review` | core | Intelligent PR workflow: auto-detects PR, analyzes bot comments, identifies unaddressed issues, triggers re-reviews only when needed | gh CLI |
| `/project` | optional | Project directory management with border validation integration | - |
| `/reflect` | core | Shortcut for /claude-reflect:reflect. Process queued corrections into CLAUDE.md (with review). | - |
| `/sp-macos` | optional | SuperPower command - Intelligent orchestration of ALL agents, MCPs, and automatic cleanups (macOS) | macOS variant, install as sp |
| `/sp` | optional | SuperPower command - Intelligent orchestration of ALL agents, MCPs, and automatic cleanups | Windows variant |
| `/superpowers-brainstorm` | core | Interactive design refinement using Socratic method | - |
| `/superpowers-execute-plan` | core | Execute plan in batches with review checkpoints | - |
| `/superpowers-write-plan` | core | Create detailed implementation plan with bite-sized tasks | - |
| `/task` | core | Execute complex tasks with intelligent workflow management and cross-session persistence | - |
| `/triplecheck-macos` | optional | Triple-AI analysis (Gemini + Codex + Droid) - code review OR custom prompts for any task (macOS) | Gemini CLI + Codex + Droid CLIs |
| `/triplecheck` | optional | Triple-AI analysis (Gemini + Codex + Droid) - code review OR custom prompts for any task | Gemini CLI + Codex + Droid CLIs |
| `/troubleshoot` | core | Diagnose and resolve issues in code, builds, or system behavior | - |
| `/ui` | optional | Ultra Improve Command (/ui) | - |

## Skills (`claude/skills/` -> `~/.claude/skills/`)

Each skill also becomes a `/name` command in agy. Rows marked "not in public repo" have no license that allows redistribution: install them from the source named, or skip them. Source = install fresh from there to get updates; otherwise copy.

| Skill | What it does | Needs | Source |
|---|---|---|---|
| `agent-browser` | Automates browser interactions for web testing, form filling, screenshots, and data extraction. Use when the user needs to navigate websites, interact with w... | npm i -g agent-browser | copied as-is |
| `agentation` | Add Agentation visual feedback toolbar to a Next.js project | - | not in public repo: github.com/benjitaylor/agentation |
| `better-accessibility` | Reviews and fixes keyboard and focus behavior, ARIA, accessible names, forms, screen-reader announcements, motion and zoom against WCAG 2.2. | - | copied as-is |
| `better-colors` | Builds and checks color systems by generating palettes, naming semantic tokens, converting between formats and measuring contrast. | - | copied as-is |
| `better-interface` | Reviews a screen, flow or whole interface across accessibility, layout, writing, typography, color and UI polish, and returns one ranked report. | - | copied as-is |
| `better-layout` | Sets grouping, alignment, reading order, responsive structure and room for translated text, so a layout holds up when it is resized, translated or mirrored. | - | copied as-is |
| `better-typography` | Sets and reviews how text renders, from the type scale and spacing to font features, wrapping, truncation and punctuation. | - | copied as-is |
| `better-ui` | Polishes surfaces, icons and motion with exact values for border radius, optical alignment, shadows, icon states and animation. | - | copied as-is |
| `better-writing` | Writes and reviews interface copy, from labels and errors to empty states and confirmations, so it matches the product's voice and tells people what to do next. | - | copied as-is |
| `brainstorming` | You MUST use this before any creative work - creating features, building components, adding functionality, or modifying behavior. Explores user intent, requi... | - | obra/superpowers |
| `break` | Renders a component you choose under every scenario that can reach it on a temporary page and stress tests it. | - | copied as-is |
| `codex` | Use Codex CLI for deep reasoning, code analysis, and refactoring. | Codex CLI | github.com/skills-directory/skill-codex |
| `explain-interface` | Explains how a website, a visual effect or an animation was built, from a live URL or a screenshot. | - | copied as-is |
| `file-cleanup` | Intelligently manage files and folders across the system by understanding context, identifying duplicates, suggesting better structures, and automating clean... | - | not in public repo: ask the repo owner |
| `gemini` | Run Google Gemini 4 Neon at high reasoning effort for a model-diverse, read-only code review or analysis, through agy on the user's Google Ultra plan (never ... | agy signed in | copied as-is |
| `gemini-cli` | Use Gemini CLI for analysis, code review, web research. Invoke when user says "use gemini" or needs Gemini's 1M context window. | Gemini CLI | not in public repo: github.com/forayconsulting/gemini_cli_skill |
| `glm` | Run Zhipu GLM-5.3-Flash via OpenRouter (fast-provider pool; -b apikeyfun for the old gateway) for a model-diverse, read-only code review or analysis. | OpenRouter/apikey.fun key; see GAUNTLET-SETUP.md | copied as-is |
| `here-now` | Publishes a file or folder to a live URL at `{slug}.here.now` (static Sites, Drive storage, access control). Without a key a Site expires in 24 h. | `curl`, `file`, `jq`; a here.now API key in `~/.herenow/credentials` (chmod 600) for permanent Sites, from the skill's agent sign-in flow | install fresh: `npx skills add heredotnow/skill --skill here-now -g -a claude-code -y` (it installs into `$CLAUDE_CONFIG_DIR` when that is set) |
| `reverse-engineer-anything` | Reverse engineer native, managed, Electron/JavaScript, packaged, firmware and browser targets with REA: explain features, compare versions, decompile. | the `rea` MCP server (see MCP servers) | install fresh: comes with `rea setup` (npm `rea-agents`, github.com/morluto/rea) |
| `impeccable` | Use when the user wants to design, redesign, shape, critique, audit, polish, simplify, harden, animate, or otherwise improve a frontend interface: websites, ... | - | copied as-is |
| `interface-review` | Reviews a branch, pull request or uncommitted change for the interface problems it introduced or regressed, across accessibility, layout, writing, typography... | - | copied as-is |
| `mactuneup` | Full read-only health scan of this Mac — performance, memory, startup cruft, network, disk, audio, DNS — delivered as a polished HTML report saved locally to... | macOS only | copied as-is |
| `pr-export` | Export GitHub PR review bot feedback to a focused Markdown bundle | gh CLI | copied as-is |
| `pr-review-bots` | Automate PR workflow with GitHub review bots - ensures changes are on work branch, creates PR, monitors for bot comments, and triggers reviews/re-reviews usi... | gh CLI | copied as-is |
| `reverse-engineer-anything` | Reverse engineer native, managed, Electron/JavaScript, packaged, firmware, and browser targets with REA. Use shipped-artifact or requested runtime evidence t... | REA MCP (optional, heavy) | not in public repo: github.com/morluto/rea |
| `seleniumbase` | Advanced browser automation with undetected Chromium for bypassing bot detection (Cloudflare, DataDome, reCAPTCHA). Use when basic browser automation fails d... | pip seleniumbase | not in public repo: github.com/seleniumbase/SeleniumBase |
| `state-machine` | Renders every state of a component you choose on a throwaway page, with mock data and a switcher, so you can work on each state. | - | copied as-is |
| `ste` | Write or rewrite text in ASD-STE100 Simplified Technical English. ONLY use this skill when the user explicitly invokes it by name — i.e. they type "/ste" or ... | - | copied as-is |
| `supacode-cli` | Control Supacode from the terminal. Use when running Supacode CLI commands, managing worktrees, panes, and tabs programmatically, or when inside a Supacode t... | Supacode app | not in public repo: ships with the Supacode app |
| `supacode-deeplinks` | Control Supacode with supacode:// URLs. Always prefer the supacode CLI when it is available; use deeplinks only from scripts, other apps, or terminals where ... | Supacode app | not in public repo: ships with the Supacode app |
| `tailwind-design-system` | Build scalable design systems with Tailwind CSS v4, design tokens, component libraries, and responsive patterns. Use when creating component libraries, imple... | - | wshobson/agents |
| `teardown` | Creates technical illustrations of physical objects and of how things work, such as display pixels or interface layers, with coherent views, fine linework an... | - | copied as-is |
| `unslop` | Cut AI tells from any writing. Must always apply. | - | copied as-is |
| `variant` | Builds multiple variants of a component you're working on and helps you iterate and pick one. | - | copied as-is |
| `vercel-react-best-practices` | React and Next.js performance optimization guidelines from Vercel Engineering. This skill should be used when writing, reviewing, or refactoring React/Next.j... | - | vercel-labs/agent-skills |
| `writing-clearly-and-concisely` | Use when writing prose humans will read—documentation, commit messages, error messages, explanations, reports, or UI text. Applies Strunk's timeless rules fo... | - | softaworks/agent-toolkit |

## Agent, hooks, scripts, statusline

| Item | Install to | What it does |
|---|---|---|
| `claude/agents/code-reviewer.md` | `~/.claude/agents/` | Read-only adversarial reviewer. The Claude leg of `/gauntlet`. |
| `claude/hooks/block-slow-full-suite.sh` | `~/.claude/hooks/` | PreToolUse hook: blocks a bare full `pytest` run unless `FINAL_GATE=1`. |
| `claude/scripts/sync-agy.py` | `~/.claude/scripts/` | Copies CLAUDE.md, skills and commands into Antigravity. See `agy/AGY-SETUP.md`. |
| `claude/scripts/gauntlet-stats.py` | `~/.claude/scripts/` | Gauntlet scoreboard ledger (`/gauntlet` logs to it). |
| `claude/scripts/cli-autoupdate.sh` | `~/.claude/scripts/` | SessionStart hook: updates the npm AI CLIs (codex, opencode) every 12 h in the background. Edit its `PKGS` list. Optional. |
| `claude/statusline/enhanced-statusline.js` | `~/.claude/statusline/` | Status line: model, dir, git, context bar, cost, weather, BTC. Set weather in `config.local.json` next to it: `{"cityName":"Berlin,DE","latitude":52.52,"longitude":13.40,"defaultLocation":"Berlin"}`. Needs Node. |
| `claude/windows/pre-bash-msys-path.js` | `%USERPROFILE%\.claude\hooks\` | Windows only. PreToolUse hook: blocks `/c/...` paths that native Windows tools can't open. |
| `claude/commands/contextListFolders.ps1` | `~/.claude/commands/` | PowerShell helper used by `/organize`. |
| `integrations/security/pre-skill-shell-guard.js` | `~/.claude/hooks/` | Recommended. PreSkillShellCommand hook (Claude Code 2.1.332+, Node): blocks the shell commands a poisoned skill or command runs as it loads (downloads, encoded PowerShell, script hosts, Defender or startup changes, credential files). Logs every one to `~/.claude/logs/skill-shell.log`. Normal ones (`git status`, `ls`, `date`) pass. |
| `integrations/reflect/reflect_boost.py` | `~/.claude/scripts/` + a `UserPromptSubmit` hook | Recommended with claude-reflect. Catches the corrections claude-reflect's own detector misses ("i told u not to...", "dont keep...", "u forgot...", "from now on...", "dont ever...", "always run..."), measured 6 of 15 real corrections caught before and 15 of 15 after, with no false alarms on 22 ordinary requests. Writes to the same queue, so `/reflect` sees one list. |
| `integrations/reflect/agy-reflect-capture.py` | `~/.claude/scripts/` + `~/.gemini/config/hooks.json` | Recommended with agy. Lets agy capture corrections into claude-reflect's queue (with `reflect_boost.py`), so `/reflect` learns from both tools. See `agy/AGY-SETUP.md` "Learning in agy". |
| `integrations/herenow/herenow-pii-guard.js` | `~/.claude/hooks/` + a `PreToolUse` (`Bash\|PowerShell`) hook | With `here-now`. Before a here.now publish runs, scans the text files it names and blocks the publish on: the OS username or hostname, a term from `~/.herenow/pii-terms.txt` (other machines, real names, handles), a home-folder path, an email, a Tailscale IP or an API key. Binary files are not scanned. Off switch: `HERENOW_PII_GUARD=off`. |
| `integrations/design/design-gate.js` | `~/.claude/hooks/` + a `UserPromptSubmit` and a `PreToolUse` (`Write\|Edit\|MultiEdit`) hook | Recommended with the design skills. A prompt about UI work gets the design workflow (`impeccable` first, `better-*` while building, `better-interface` review last). The first writes to a UI file (`.tsx`, `.css`, `.html`...) are denied until a design skill is loaded, at most twice per session. Measured: an app build with no gate called zero skills. With the gate, a test build loaded `impeccable` before it wrote any HTML. Off switch: `DESIGN_GATE=off`. |
| `integrations/permissions/permission-autoyes.js` | `~/.claude/hooks/` + a `PermissionRequest` hook | Optional, ask first. Answers permission prompts: allows all in bypass mode, allows all but destructive commands (`rm -rf`, `git reset --hard`, force push, DROP) in auto mode, and leaves other modes and all questions and plan approvals alone. Project `ask` rules prompt even in bypass mode, and auto mode ignores a `Bash(*)` allow rule. This hook stops both. Logs each prompt to `~/.claude/logs/permission-requests.log`. |
| `integrations/windows/install.ps1` | run it, nothing to copy | Windows only, optional. Explorer right-click "Open with Claude Code" and "Open with Antigravity" (HKCU, no admin). Icons come from `claude.exe` and the Antigravity app. `uninstall.ps1` removes them. |

The status line also works in agy: see `agy/AGY-SETUP.md` section 6. In agy it adds the Google plan quota (`5h: 78% left │ wk: 94% left`).

Wiring for all of these: `claude/settings.example.json` (macOS/Linux) or `claude/settings.windows.example.json`.

## Claude Code plugins

Run inside Claude Code:

```
/plugin marketplace add bayramannakov/claude-reflect
/plugin install claude-reflect@claude-reflect-marketplace     # captures corrections, /reflect folds them into CLAUDE.md
/plugin marketplace add DietrichGebert/ponytail
/plugin install ponytail@ponytail                            # minimal-code mode (lazy senior dev)
/plugin marketplace add mvanhorn/last30days-skill
/plugin install last30days@last30days-skill                  # research what people said about a topic in the last 30 days
/plugin install vercel@claude-plugins-official               # Vercel skills, /vercel:deploy, /vercel:env, MCP
/plugin install superdesign@anthropic-plugin-directory       # design on the Superdesign canvas (optional, needs a Superdesign account)
/plugin install clangd-lsp@claude-plugins-official           # C/C++ LSP (optional, only for C/C++ work)
```

If a marketplace name is not found, run `/plugin` and search by plugin name.

## Vercel

1. `npm i -g vercel@latest`, then `vercel login` (your own account).
2. Install the `vercel` plugin (above). Its MCP asks you to authenticate on first use.
3. Per project: `vercel link`, then `vercel env pull` for env vars.

## MCP servers

See `claude/mcp-servers.example.json`.

| Server | What | Needs |
|---|---|---|
| `exa` | Web search and page fetch | Exa API key (exa.ai) |
| `rea` | Reverse-engineering toolkit (207 tools) behind the `reverse-engineer-anything` skill. Claude Code: `npx -y rea-agents@6.5.0 setup --client claude_code --yes` (registers the server and installs the skill; run it once per `CLAUDE_CONFIG_DIR` profile). agy: `agy mcp add rea <same command>`, not `--client antigravity` (that adds a second skill copy in `~/.gemini/config/skills`). Check: `npx -y rea-agents@6.5.0 doctor --client claude_code --json`. | Node. Engines are separate: JADX (Android, needs a JDK), Ghidra 12.1.x with a 64-bit JDK 21+ (native binaries; REA 6.5.0 rejects Ghidra 12.2, so install 12.1.4 next to it and point `GHIDRA_INSTALL_DIR` at it), IDA optional. |

## Not included (and why)

- Built-in Claude Code commands (`/usage`, `/model`, `/clear`, `/resume`, `/compact`): they ship with Claude Code.
- GSD: the friend asked to leave it out.
- The ECC plugin profile: the friend trialled it and never used its commands.
- Skills tied to the friend's own devices or servers (jailbroken iPhone SSH, OpenClaw gateway, Agent Zero, Droid/VibeProxy proxy) and two very large ones (`droid-browser`, `web-artifacts-builder`: get the latter from github.com/anthropics/skills).
- claude.ai account skills (docx, pdf, xlsx, pptx, skill-creator): these come with a claude.ai account, not this folder.
