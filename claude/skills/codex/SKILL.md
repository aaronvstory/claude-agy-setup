---
name: codex
description: Use Codex CLI for deep reasoning, code analysis, and refactoring.
allowed-tools:
  - Bash
  - BashOutput
  - Read
  - Write
  - Glob
  - Grep
  - MCPSearch
---

# Codex CLI Skill

## 🚨 CRITICAL INVOCATION RULES

**1. ALWAYS use Piped Input (`-`)**
Never pass the prompt as a command argument. It breaks on quotes/special characters.

- ❌ WRONG: `codex exec "Analyze 'User' class"`
- ✅ CORRECT: `echo "Analyze 'User' class" | codex exec -`
- ✅ CORRECT: `cat context.txt | codex exec -`

**2. ALWAYS use `tee` for Output**
Codex is an agentic CLI that loads MCP tools. Stdout buffering behaves oddly in non-interactive shells.

- ❌ WRONG: `codex ... > output.txt` (Captures only startup logs)
- ✅ CORRECT: `codex ... 2>&1 | tee output.txt` (Captures full analysis)

**3. Background Execution**
If running with `run_in_background: true`, you MUST use `--yolo` to bypass confirmation prompts.

---

## 🚨 FIRST ACTION: RUN CODEX COMMAND

**When this skill is invoked, your FIRST tool call must be Bash running codex.**

**No pre-reading. No pre-analysis. Just run Codex.**

---

## Usage Patterns

### Interactive Mode (Standard)

Use this for active troubleshooting or single questions.

```bash
# Analyze a specific file
echo "Analyze @src/auth/login.ts for bugs" | codex exec - --sandbox read-only 2>&1 | tee codex.log

# Analyze a complex prompt (safe from quote escaping issues)
echo "Refactor the 'User' class to use the Singleton pattern" | codex exec - --sandbox workspace-write 2>&1 | tee codex.log
```

### Background / Automated Mode (CI & Dualcheck)

Use this for `dualcheck`, `triplecheck`, or any non-interactive task.

**Required Flags:**

- `-` : Read from stdin (mandatory)
- `--yolo` : Bypass all approvals (mandatory for background)
- `--skip-git-repo-check` : Run anywhere
- `2>&1 | tee file` : Capture all output

```bash
# Example background command
cat context.txt | codex exec - --yolo --skip-git-repo-check 2>&1 | tee output.txt
```

### Windows Background Execution (CRITICAL)

**The `codex` wrapper script fails silently in background Bash tasks on Windows!**

For background/agentic execution, use direct Node.js invocation:

```bash
# ❌ WRONG - wrapper script fails in background on Windows
cat context.txt | codex exec - --yolo --skip-git-repo-check

# ✅ CORRECT - direct Node.js invocation works
cat context.txt | node "$(dirname $(which codex | sed 's|^/\\([a-z]\\)/|\\1:/|'))/node_modules/@openai/codex/bin/codex.js" exec - --yolo --skip-git-repo-check 2>&1 | tee output.txt
```

**For `run_in_background: true` Bash tasks:**

```typescript
Bash({
  command:
    'cat context.txt | node "$(dirname $(which codex | sed 's|^/\\([a-z]\\)/|\\1:/|'))/node_modules/@openai/codex/bin/codex.js" exec - --yolo --skip-git-repo-check 2>&1 | tee codex.txt',
  run_in_background: true,
  description: "Running Codex analysis in background",
});
```

---

## Example Commands

### Analyze code for bugs

```bash
echo "Analyze @app/services/imap_watcher.py for logic errors, race conditions, and edge cases" | codex exec - --sandbox read-only 2>&1 | tee codex.log
```

### Review a plan

```bash
echo "Review @docs/FIX_PLAN.md for logical completeness. Are there edge cases the fixes don't handle?" | codex exec - --sandbox read-only 2>&1 | tee codex.log
```

### Architecture review

```bash
echo "Review the architecture of @src/auth/ and @src/middleware/. Identify issues and improvements." | codex exec - --sandbox read-only 2>&1 | tee codex.log
```

### Deep debugging

```bash
echo "Debug the race condition causing duplicate inserts in @app/models.py. What's the root cause?" | codex exec - --sandbox read-only 2>&1 | tee codex.log
```

### With file edits (use workspace-write)

```bash
echo "Fix the null check bug in @utils/parser.ts" | codex exec - --sandbox workspace-write --full-auto 2>&1 | tee codex.log
```

### Background/Automated Analysis

For non-interactive contexts, use `--yolo`:

```bash
# Automated code review
cat diff.txt | codex exec - --yolo --skip-git-repo-check 2>&1 | tee output.txt

# CI/CD validation
echo "Review @docs/FIX_PLAN.md for logical completeness" | codex exec - --yolo --skip-git-repo-check 2>&1 | tee output.txt
```

**Note:** `--yolo` removes ALL safety checks. Only use when:

- Running in isolated/sandboxed environment
- Analysis only (no file edits needed)
- Trust the input sources completely

---

## Sandbox Modes

| Mode                 | Use Case                              |
| -------------------- | ------------------------------------- |
| `read-only`          | Analysis, review, debugging (DEFAULT) |
| `workspace-write`    | Apply edits, refactoring              |
| `danger-full-access` | Network access, system operations     |

---

## When Reading First IS Okay

- You need to find the file path (glob/search)
- User asks YOU to analyze, then verify with Codex
- You need to construct a very specific prompt

## When to Go Straight to Codex

- User says "use Codex to..."
- Complex logic/algorithm analysis
- Stuck after 2+ attempts on same problem
- Need "second opinion" on approach
- Deep reasoning required

---

## Output Parsing

Codex output files are large (50kb+) because they contain tool logs.
**The actual JSON analysis is usually at the end.**

To extract JSON findings:

````bash
# Extract Markdown JSON block
grep -Pzo '(?s)```json\s*\[.*?\]\s*```' output.txt > findings.json
````

**⚠️ Output files can be HUGE (50-200KB)** because they include:

- MCP server logs and tool call responses
- Internal reasoning/thinking tokens
- Actual analysis (only ~5% of file, near the end)

**Do NOT use Task subagents** to run Codex in background - they complete before analysis finishes.

**For parallel execution**, use `Bash` with `run_in_background: true` - this works correctly.

**⚠️ CRITICAL: Hardcode values when using `run_in_background: true`!**

Shell variables don't expand in background processes:

```bash
# ❌ WRONG - ${TS} becomes empty in background
TS="2026-01-10" && codex exec "..." 2>&1 | tee "${TS}.txt"

# ✅ CORRECT - hardcode the value
codex exec "..." 2>&1 | tee "2026-01-10.codex.txt"
```

---

## Model Info

- Model is read from `~/.codex/config.toml` (`model = ...`), NOT hard-coded here.
  As of 2026-07, that is `gpt-5.5` (the newest model this ChatGPT-account Codex can
  use — `gpt-5.6`/`-codex` variants return "not supported when using Codex with a
  ChatGPT account", and `gpt-5.2*`/`5.3` are retired → auto-migrated to `gpt-5.4`).
  Do NOT claim a specific default from memory; check the config. Override per-run
  with `-m <model>` only if you've verified the account can use it.
- Deep reasoning capabilities
- Best for logic, architecture, edge cases
- **Agentic** - Loads MCP servers, calls tools (serena, etc.) internally

---

## Resuming Sessions

```bash
echo "Continue analyzing and fix the remaining issues" | codex exec - resume --last --skip-git-repo-check 2>&1 | tee codex.log
```

---

## MCP Tool Access (if needed)

If you need to call MCP tools directly (e.g., for file access, web research):

1. **Load the tool first** with MCPSearch:

   ```typescript
   MCPSearch({ query: "select:mcp__exa__web_search_exa" });
   ```

2. **Read the schema** for required parameters

3. **Call the tool** with all required parameters

**Common tools**: Serena (code analysis), Exa (web research), DeepWiki (repo docs)
