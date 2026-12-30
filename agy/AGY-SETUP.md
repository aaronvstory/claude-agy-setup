# Antigravity CLI (agy) setup

Goal: agy gets the same rules, slash commands, skills, plugins and status line as Claude Code, and
always runs on the Google sign-in (the Google AI plan), never a Gemini API key.

Tested with agy 1.5.20-1.5.21 on macOS and Windows 11, December 2026.

## 1. Install and sign in

- Install from the official page, antigravity.google/cli. macOS/Linux installs to
  `~/.local/bin/agy`. Windows installs to `%LOCALAPPDATA%\agy\bin\agy.exe`.
- Run `agy` once and sign in with Google. The banner should show your account and plan, for example
  "(Google AI Ultra)".
- **Stay on the sign-in.** Open `~/.gemini/antigravity-cli/settings.json`. If it has
  `"modelProvider": "gemini"`, remove that line: it switches agy to API-key mode, which bills
  credits. A window started in API-key mode keeps it until you close the window.
- **Out of plan quota for a few days?** agy can run on a Gemini API key meanwhile. It bills per
  use. Add `"modelProvider": "gemini"` to that settings.json and set `GEMINI_API_KEY` as a user
  environment variable, then open a new terminal. `agydsp` keeps the key only while
  `modelProvider` is set. To go back, remove both; the Google sign-in stays in the keyring
  the whole time. In T3 Code use Settings > Providers > Antigravity > Sign-in method instead:
  T3 strips `GEMINI_API_KEY` from the agy it starts.
- Windows: agy keeps the login in Credential Manager, so it works in the desktop session but
  asks to log in again over SSH.

## 2. Install the launcher

| OS | Copy | To |
|---|---|---|
| macOS / Linux | `agy/agydsp` | `~/.local/bin/agydsp` (`chmod +x`) |
| Windows, Git Bash | `agy/agydsp` | `~/.local/bin/agydsp` (on PATH in Git Bash) |
| Windows, cmd / PowerShell | `agy/agydsp.cmd` | `%USERPROFILE%\.local\bin\agydsp.cmd` (add that folder to the user PATH) |

`agydsp` does three things: it syncs the Claude setup into agy, clears `GEMINI_API_KEY`, and starts
agy with permission prompts skipped. Plain `agy` still works, with prompts.

## 3. Rules, commands and skills: `sync-agy.py`

`~/.claude/scripts/sync-agy.py` (in `claude/scripts/`) maps the Claude setup onto agy:

| Claude Code | agy |
|---|---|
| `~/.claude/CLAUDE.md` | `~/.gemini/config/rules/claude-md-NN.md` (always-on rules, split under agy's 24 KB per-file limit) |
| `~/.claude/skills/<name>/` | `~/.gemini/skills/<name>` (symlink; a copy on Windows without Developer Mode) |
| `~/.claude/commands/*.md` | `~/.gemini/skills/<name>/SKILL.md` (agy turns every skill into a `/name` command) |

It only touches files it created. `--dry-run` shows what it would do, `--remove` undoes it.
`agydsp` runs it on every start (0.1 s), so new commands show up in the next window. Python 3
required (`python3` or `python`).

**agy reads all of this only at startup.** A window that is already open never sees new
commands. Close it and open a new one.

Commands over 24 KB (`browser`) are cut at 24 KB by agy. The sync
prints a note for each one.

## 4. Plugins

agy can import the Claude Code plugins you installed:

```
agy plugin import claude      # copies installed Claude Code plugins (skills, commands, hooks) into agy
agy plugin list
```

Install the Claude plugins first (INVENTORY.md). Re-run the import after you add more.

The import copies skills and commands, but agy does not add a plugin's startup hook output to the
session, so "always-on" modes do not carry over (tested 2026-12-02). Plugins that ship their own agy
support install better from their repo. Check a plugin's README for an Antigravity section first.

```
agy plugin uninstall ponytail
agy plugin install https://github.com/DietrichGebert/ponytail     # skills + commands
agy plugin uninstall i-have-adhd
agy plugin install https://github.com/ayghri/i-have-adhd          # skill
```

Always-on, as each README documents:

- ponytail: put its ruleset in agy's rules folder: `~/.gemini/config/rules/ponytail.md` = a
  `---\ntrigger: always_on\n---` header followed by the plugin's `AGENTS.md`.
- i-have-adhd: add the "Output style" block from its `INSTALL.md` (Antigravity section) to
  `~/.gemini/GEMINI.md`. Keep it aligned with `~/.claude/CLAUDE.md` (for example, allow short recaps
  if your `CLAUDE.md` keeps them) and do not duplicate full rules that `sync-agy.py` already copies
  into `~/.gemini/config/rules/`.

Check: `agy -p "List every always-on mode active in this session."` names both.

### Learning in agy (claude-reflect)

The import brings `/reflect` and its reminders into agy, but not the hook that captures your
corrections: agy hooks get no prompt text. `integrations/reflect/` closes that gap.

1. Copy `integrations/reflect/agy-reflect-capture.py`, `reflect_boost.py`, and `t3-reflect-harvest.py` to `~/.claude/scripts/`.
2. Copy `hooks.windows.json` or `hooks.macos.json` to `~/.gemini/config/hooks.json` (merge it if
   that file exists).
3. Open a new agy window. T3 Code stores messages in a separate local database on each device.
   Schedule steps 3 and 4 together every six hours per device. Start with the queue capture command
   `python3 ~/.claude/scripts/t3-reflect-harvest.py --since-hours 24`. Use `python` on Windows.
4. Pull shared rules before staging. Run the script with
   `--stage-review --shared-rules ~/.agent-rules/shared-rules.md` to capture the starting document.
   Review the prompts and queues. Save durable rules and finish syncing. Acknowledge with
   `--ack-review TOKEN --queue-items N` using the printed token. Shared edits are detected automatically.
   For each project or machine-local rule include `--saved "path/to/CLAUDE.md#L3-L5"` with the
   final line range. Use one source for mirrored edits. Acknowledge empty checks too. Repeat for
   deferred batches. On failure, retry from staging. Legacy `--dump-recent` advances on output
   unless paired with `--dry-run`.
5. Use `--report` for a read-only daily summary per device. It separates the last 24 hours of
   eligible messages from confirmed reviews, outstanding prompts and gaps in older history.
   An outage can leave pending prompts older than 24 hours. A failed command means unavailable
   data. Report it separately. Include each edit's full text and link to its document.
6. Designate one device to compact the shared document when weekly maintenance is due or
   it exceeds 12,000 bytes. Combine duplicates and preserve distinct preferences. Pass
   `--prune-checked` at acknowledgement only after reviewing the document.

Before each model call the hook reads the prompts agy logged in
`~/.gemini/antigravity-cli/history.jsonl` since its last run. It gives each one to claude-reflect's
own capture script, then to `reflect_boost.py` for the forms claude-reflect misses. A correction such as "no, always use exa, not WebFetch. remember that" then
lands in the same per-project queue that Claude Code fills. `/reflect`, in either tool, banks the
queue into `~/.claude/CLAUDE.md` after you approve it. `sync-agy.py` copies that file into agy's
rules, so both tools learn the same lesson once.

Only interactive prompts are captured: `agy -p` does not log to `history.jsonl`. The first run starts
from the current prompt and does not replay old history.

Keep agy's skill count low. agy drops skills past its context budget without a warning (measured:
251 of 259 loaded), so a large command pack can push out the skills you need.

### T3 Code (optional GUI for Claude Code and agy)

T3 Code (github.com/pingdotgg/t3code) drives your installed Claude Code with your full `~/.claude`
setup. For agy it uses a private profile per instance (`~/.t3/userdata/providers/antigravity/<id>/`)
that keeps its own login, hooks and MCP servers, on purpose. Checked 2026-12-02 on agy 1.5.22:

1. Settings → Providers → Antigravity: set **Binary path** to `agy`.
2. Run `sync-agy.py`. It copies your agy rules into each T3 Code profile and points the profile's
   `config/skills.json` at `~/.gemini/skills`. Run it again after you add an instance.
   - T3 Code gives agy its own MCP server with about 90 tools, loaded up front. They share agy's
     skill budget, so agy drops most skill descriptions in T3 (measured 2026-12-05: 44 of 68
     dropped, `impeccable` and every `better-*` among them). Plain agy is not affected.
   - So `sync-agy.py` also writes `t3-skill-index.md` into each profile: an always-on rule with
     every skill's path and one line on when to use it. Rules have their own budget, so it gets
     through, and agy reads the skill file itself when a task matches.
   - Plugins and hooks stay out of the T3 profile on purpose: T3 turns off its title generation for
     profiles with hooks or MCP. ponytail and the ADHD style still arrive as rules.
3. Login without a browser: write your existing agy login JSON (OS keyring item `gemini` /
   `antigravity`; on macOS strip the `go-keyring-base64:` prefix and decode) to
   `<profile>/antigravity-acp/antigravity-oauth-token`. agy does not read `acp_token.json`.
4. Two machines: Settings → Labs → **Linked environments** on both, then link them (LAN or
   Tailscale). Agents on one machine can then start and message threads on the other.

## 5. MCP servers

`agy mcp add [flags] <name> <command> [args...]` takes the same servers as Claude Code
(`claude/mcp-servers.example.json`):

```
agy mcp add -e EXA_API_KEY=YOUR_EXA_KEY exa npx --yes exa-mcp-server
agy mcp list
```

## 6. Status line (the same one as Claude Code)

agy gives a status-line command the same kind of JSON that Claude Code does (model, folder, context
window), plus its Google plan quota. `enhanced-statusline.js` shows that quota as `5h: 78% left │
wk: 94% left`. Add this to `~/.gemini/antigravity-cli/settings.json`:

```json
"statusLine": { "type": "command", "command": "node /full/path/to/.claude/statusline/enhanced-statusline.js" }
```

Use the full path (on Windows `C:/Users/<you>/.claude/statusline/enhanced-statusline.js`). Or type
`/statusline node <path>` inside agy. `/statusline delete` goes back to the default.

## 7. Check

1. Open a new `agydsp` window. The banner shows your Google account and plan.
2. Type `/catch`: `/catchup` should autocomplete. Try `/handoff` and `/gauntlet` too.
3. The status line shows the model, folder, context bar and quota.
4. Headless check (no permission skip, read-only):
   `agy -p="List the names of your skills, comma separated."`
