---
allowed-tools:
  [
    Bash,
    BashOutput,
    Read,
    Write,
    Glob,
    Grep,
    Edit,
    Skill,
    Task,
    TodoWrite,
    AskUserQuestion,
    MCPSearch,
    mcp__serena,
    mcp__desktop-commander,
  ]
description: "Dual-AI analysis (Gemini + Droid) - FAST code review OR custom prompts for any task"
argument-hint: '["custom prompt" | files... | blank for auto-detect]'
---

## ⛔ ABSOLUTE NON-NEGOTIABLE RULE (READ FIRST)

**NEVER substitute your own analysis for external AI output.**

If the external CLIs (Gemini, Droid) fail to produce output:

1. **STOP** - Do NOT perform your own code review
2. **REPORT** - Tell the user which CLI(s) failed and why (show tail of .raw.txt)
3. **SKIP OR ABORT** - Either skip the failed CLI(s) or abort entirely

**Why this matters:**

- The ENTIRE PURPOSE of this command is to get EXTERNAL AI perspectives
- Claude's own review is NOT what the user wants - they have Claude already
- If Claude does its own review, this command has FAILED completely

**Examples of WRONG behavior:**
❌ "The external CLIs aren't producing output. Let me perform a manual review instead."
❌ "I'll analyze the code myself since Gemini/Droid failed."
❌ "Since the output was empty, here's my analysis..."

**Examples of CORRECT behavior:**
✅ "Gemini CLI returned empty output - likely timeout or quota. Continuing with Droid only."
✅ "Both CLIs failed. Cannot proceed with dualcheck. Error details: [show errors]"
✅ "Droid timed out (0 bytes after 5 minutes). Skipping Droid, proceeding with Gemini only."

---

# /dualcheck - Dual AI Analysis (FAST)

Invoke **both** Gemini CLI and Droid CLI to analyze work. Supports TWO modes:

## Modes

### Mode 1: Code Review (Default)

When arguments are files or empty → runs standard code review with auto-fix.

```bash
/dualcheck                     # Review git diff
/dualcheck src/auth/login.ts   # Review specific files
```

### Mode 2: Custom Prompt (Any Task)

When arguments start with a quoted string → passes that prompt to BOTH AIs.

```bash
/dualcheck "analyze the performance bottlenecks in this codebase"
/dualcheck "summarize all errors in @logfile.txt and suggest fixes"
/dualcheck "compare architecture of modules A and B"
```

**Custom Prompt Mode:**

- Both Gemini and Droid receive the EXACT same prompt
- Each AI's response is saved and displayed
- No auto-fix phase (user decides what to do with results)

---

## Non-Negotiables

1. **IMMEDIATELY invoke the CLIs** - Do NOT try to analyze first, then delegate. Go straight to CLI after preflight.
2. Always load both skills at the start:
   - `Skill(skill: "gemini-cli")`
   - `Skill(skill: "droid")`
3. Save a report every run: `.claude/research/dualcheck/<timestamp>.md`.
4. **ALWAYS display results** from both AIs in the console after completion.
5. **🚨 MANDATORY: Use AskUserQuestion tool** for Phase 5.5 - NEVER ask questions in plain text.
6. For code review mode: fix issues based on user selection from Phase 5.5.

### ⛔ ENFORCEMENT: End-of-Command Checklist

**Before responding to user after analysis is complete, VERIFY:**

- [ ] Did I use `AskUserQuestion` tool (NOT plain text) to present options?
- [ ] Did I give user choices for what to fix?
- [ ] Did I wait for user's selection before proceeding?

**If ANY checkbox is unchecked → STOP and use AskUserQuestion NOW.**

---

## Execution Flow

Initial request: $ARGUMENTS

---

## Phase 0: Mode Detection

**FIRST, determine which mode to use:**

```python
# Detect mode from $ARGUMENTS
if ARGUMENTS.strip().startswith('"') or ARGUMENTS.strip().startswith("'"):
    MODE = "custom_prompt"
    CUSTOM_PROMPT = ARGUMENTS.strip().strip('"').strip("'")
else:
    MODE = "code_review"  # Default
```

**If MODE == "custom_prompt":**

- Skip Phases 1-2 (scope detection, payload building)
- Jump directly to Phase 3 with user's custom prompt
- Skip Phase 6 (auto-fix) - user decides what to do

**If MODE == "code_review":**

- Execute all phases as normal

---

## Phase 0.5: Preflight

0. Platform detection and hygiene:

   ```bash
   # Detect platform
   if [[ "$OSTYPE" == "darwin"* ]]; then
       PLATFORM="macos"
   elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]] || [[ -n "$WINDIR" ]]; then
       PLATFORM="windows"
       # Windows Git Bash `nul` bug cleanup
       rm -f nul 2>&1 && echo "✓ nul removed" || echo "✓ nul doesn't exist"
   else
       PLATFORM="linux"
   fi
   echo "✓ Platform: $PLATFORM"
   ```

1. Verify CLIs are available (do not proceed silently if missing):

   ```bash
   # Check Gemini CLI
   if ! command -v gemini &> /dev/null; then
       echo "❌ ERROR: gemini CLI not found in PATH"
       echo "Install: npm install -g @google/generative-ai-cli"
       exit 1
   fi

   # Check Droid CLI
   if ! command -v droid &> /dev/null; then
       echo "❌ ERROR: droid CLI not found in PATH"
       echo "Install from: https://github.com/factory-ai/droid"
       exit 1
   fi

   echo "✓ Gemini CLI: $(gemini --version 2>&1 | head -1)"
   echo "✓ Droid CLI: $(droid --version 2>&1 | head -1)"
   ```

2. Ensure report directory exists in the **LOCAL PROJECT** (not global ~/.claude):

   ```bash
   # CRITICAL: Use relative path .claude/ which is LOCAL to the current project
   # Archive old artifacts before creating new ones
   if [ -d .claude/research/dualcheck ]; then
       echo "Archiving old research artifacts..."
       mkdir -p .claude/research/dualcheck/archive
       mv .claude/research/dualcheck/*.{txt,diff,md,raw.txt,log,current_ts.txt} .claude/research/dualcheck/archive/ 2>/dev/null
   fi
   mkdir -p .claude/research/dualcheck && echo "✓ Report directory ready"
   ```

   **Path Clarification:**
   - `.claude/research/dualcheck/` = LOCAL project folder (CORRECT)
   - `~/.claude/research/dualcheck/` = Global user folder (WRONG - never use this)

## Phase 0.6: VibeProxy Preflight (for Droid CLI)

**Required before Droid CLI can work. Droid uses VibeProxy models via localhost:8317.**

1. **Check if VibeProxy is running:**

   ```bash
   curl -s --max-time 3 http://localhost:8317/v1/models | grep -q '"id"' && echo "VIBEPROXY_OK" || echo "VIBEPROXY_DOWN"
   ```

2. **If VIBEPROXY_DOWN:**

   **On Windows:** Start the SSH tunnel
   ```bash
   if [[ "$PLATFORM" == "windows" ]]; then
       powershell -Command "Start-Process python -ArgumentList 'F:\\claude\\VibeProxy\\ssh-tunnel-intelligent.py', '--monitor' -WindowStyle Normal"
       for i in {1..30}; do
         curl -s --max-time 2 http://localhost:8317/v1/models | grep -q '"id"' && echo "Tunnel started!" && break
         echo "Waiting for tunnel... ($i/30)"
         sleep 1
       done
   fi
   ```

   **On macOS:** Open VibeProxy app
   ```bash
   if [[ "$PLATFORM" == "macos" ]]; then
       echo "❌ ERROR: VibeProxy is not responding on http://localhost:8317/v1"
       echo "➡️  Open the VibeProxy app on macOS and ensure it shows 'Server: Running (port 8317)'."
       exit 1
   fi
   ```

   **On Linux (VPS):** VibeProxy should already be running
   ```bash
   if [[ "$PLATFORM" == "linux" ]]; then
       echo "❌ ERROR: VibeProxy is not responding on http://localhost:8317/v1"
       echo "➡️  VibeProxy should be running on this VPS. Check with: curl -s http://localhost:8317/v1/models"
       exit 1
   fi
   ```

3. **Verify VibeProxy with API test:**

   ```bash
   if ! curl -s --max-time 5 http://localhost:8317/v1/models | grep -q '"id"'; then
       echo "❌ VIBEPROXY_FAIL - Cannot proceed"
       exit 1
   fi
   MODELS_JSON="$(curl -s --max-time 5 http://localhost:8317/v1/models 2>/dev/null)"
   COUNT="$(echo "$MODELS_JSON" | jq '.data | length' 2>/dev/null || echo 0)"
   echo "✓ VibeProxy OK – $COUNT models available"
   ```

## Phase 1: Scope Detection (what to verify)

Determine verification scope using this priority:

```
1. EXPLICIT: If $ARGUMENTS contains one or more existing file paths
   - Verify exactly those files.
   - Also include the current git diff for those files (if in a git repo).

2. GIT DIFF (PRIMARY): If $ARGUMENTS is empty or doesn't contain file paths
   - Use staged + unstaged files:
     - `git diff --name-only`
     - `git diff --cached --name-only`

3. FALLBACK (when git diff is empty / not a git repo): use last-modified files
   - Choose a small set (e.g. 5–15) of recently modified *source* files.
   - Exclude: `.git/`, `node_modules/`, build outputs, and binary files.
```

If scope is still empty, stop and ask the user to provide either files or a description.

---

## Phase 2: Build Review Payload (prefer diffs)

In a git repo, gather:

```bash
TS=$(date +%Y-%m-%d_%H%M%S)
OUT_DIR=".claude/research/dualcheck"
mkdir -p "$OUT_DIR"
DIFF_FILE="$OUT_DIR/${TS}.diff"

git status --porcelain
git diff --stat
git diff --cached --stat

# Full review payload (limit if huge)
git diff --patch --unified=5 > "$DIFF_FILE" 2>/dev/null || true
git diff --cached --patch --unified=5 >> "$DIFF_FILE" 2>/dev/null || true

# If the diff is huge, cap it to keep prompts manageable
python3 - "$DIFF_FILE" <<'PY'
import os, sys

path = sys.argv[1] if len(sys.argv) > 1 else ''
if not path or not os.path.exists(path):
  raise SystemExit(0)

cap = 160_000  # chars
data = open(path, 'r', encoding='utf-8', errors='replace').read()
if len(data) <= cap:
  raise SystemExit(0)

open(path, 'w', encoding='utf-8').write(data[:cap] + "\n\n[TRUNCATED]\n")
print(f"Truncated diff to {cap} chars: {path}")
PY
```

If not a git repo (or no diff), include excerpts instead (cap to keep prompts small):

```bash
# Example: first 200 lines per file (repeat for scope files)
sed -n '1,200p' path/to/file
```

## Phase 3: Parallel AI Execution

### CUSTOM PROMPT MODE (if MODE == "custom_prompt")

**Use direct Bash commands with output redirection (NOT Task subagents):**

1. **Setup timestamp and directory:**

   ```bash
   TS=$(date +%Y-%m-%d_%H%M%S) && echo "$TS" && mkdir -p .claude/research/dualcheck
   ```

2. **Save the custom prompt to a file (prevents shell injection):**

   ```bash
   cat > ".claude/research/dualcheck/${TS}.custom-prompt.txt" <<'PROMPT_EOF'
   ${USER_CUSTOM_PROMPT}
   PROMPT_EOF
   ```

3. **Run both AI analyses IN PARALLEL using direct Bash with `| tee`:**

**⚠️ IMPORTANT: Do NOT use Task subagents for agentic CLIs!**

Gemini and Droid are **agentic CLIs** that load MCP servers and tools before producing output.
Task subagents only capture startup logs, not the actual analysis.

**Run BOTH in parallel using `run_in_background: true` on Bash tool:**

**⚠️ CRITICAL: Hardcode the timestamp - do NOT use shell variables with `run_in_background`!**

Shell variables like `${TS}` don't expand in background processes. You must substitute the actual timestamp value.

```typescript
// WRONG - ${TS} won't expand in background
Bash({ command: `cat "${TS}.txt" ...`, run_in_background: true }); // ❌

// CORRECT - hardcode the timestamp value
Bash({ command: `cat "2026-01-10_174820.txt" ...`, run_in_background: true }); // ✅
```

**Launch BOTH in a SINGLE message (Two-Stage Output Capture):**

**Timeout Note:** First CLI invocation may take 2-3 minutes to load extensions. Default timeout is 5 minutes per CLI.

```typescript
// Replace TIMESTAMP with actual value like "2026-01-10_174820"
// Stage 1: Capture EVERYTHING to .raw.txt (keeps stream open for delayed output)
// Stage 2: Extract JSON to .txt (runs after stream completes)

Bash({
  // Model fallback cascade: 3-pro → 3-flash → 2.5-pro → 2.5-flash
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues in background mode
  command: `# Gemini CLI - use 'gemini' directly (must be in PATH); for MODEL in gemini-3-flash-preview gemini-3-pro-preview gemini-2.5-flash gemini-2.5-pro gemini-2.0-flash; do echo "[Gemini] Trying $MODEL..."; gemini "Read and analyze the prompt in @.claude/research/dualcheck/TIMESTAMP.custom-prompt.txt - provide detailed findings" -m "$MODEL" --yolo -o text 2>&1 | tee ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt"; if grep -q '"severity"' ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Success with $MODEL (got JSON)"; break; fi; if grep -qE '"code":\\s*429|"status":\\s*"RESOURCE_EXHAUSTED"|"reason":\\s*"rateLimitExceeded"' ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Quota error on $MODEL, trying next..."; else echo "[Gemini] No JSON output on $MODEL, trying next..."; fi; done; python3 - ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" ".claude/research/dualcheck/TIMESTAMP.gemini.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/dualcheck/TIMESTAMP.gemini.txt" ]; then tail -n 300 ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" > ".claude/research/dualcheck/TIMESTAMP.gemini.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes - will kill if CLI hangs, but CLI that fails fast will exit immediately
});

Bash({
  // Droid CLI via VibeProxy (Claude Opus 4.5) - FAST!
  // Uses --skip-permissions-unsafe for background execution
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues
  command: `droid exec --model custom:claude-opus-4-5-20251101 --output-format json --skip-permissions-unsafe --cwd "$(pwd)" -f ".claude/research/dualcheck/TIMESTAMP.custom-prompt.txt" 2>&1 | tee ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt"; python3 - ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt" ".claude/research/dualcheck/TIMESTAMP.droid.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/dualcheck/TIMESTAMP.droid.txt" ]; then jq -r '.result // .' ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt" 2>/dev/null > ".claude/research/dualcheck/TIMESTAMP.droid.txt" || tail -n 300 ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt" > ".claude/research/dualcheck/TIMESTAMP.droid.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes
});
```

**Then wait for BOTH to complete before proceeding to Phase 4:**

```bash
# Poll until both files exist and are non-empty (minimum 500 bytes indicates real content)
while true; do
    GEM_SIZE=$(wc -c < ".claude/research/dualcheck/TIMESTAMP.gemini.txt" 2>/dev/null || echo 0)
    DROID_SIZE=$(wc -c < ".claude/research/dualcheck/TIMESTAMP.droid.txt" 2>/dev/null || echo 0)

    if [ "$GEM_SIZE" -gt 500 ] && [ "$DROID_SIZE" -gt 500 ]; then
        echo "✓ Both outputs ready (Gemini: ${GEM_SIZE}B, Droid: ${DROID_SIZE}B)"
        break
    fi

    echo "Waiting... Gemini: ${GEM_SIZE}B, Droid: ${DROID_SIZE}B"
    sleep 5
done
```

Or use `TaskOutput` to check background task completion status.

**Why `| tee` instead of `>` redirection:**

- Agentic CLIs buffer output through MCP tool responses
- `>` only captures early stdout (startup logs)
- `| tee` keeps stream open and captures the full analysis including delayed output

**Why NOT Task subagents:**

- Task subagents complete before the agentic CLI finishes "thinking"
- The actual analysis appears AFTER MCP tool calls complete
- Subagents return early with only startup noise

**Why direct Bash with `run_in_background` DOES work:**

- Bash tool keeps the process running until completion
- `| tee` captures the full stream
- Both run truly in parallel, saving time

4. **Verify outputs after each command:**

   ```bash
   wc -c ".claude/research/dualcheck/${TS}.gemini.txt"  # Should be 2KB+ with actual analysis
   wc -c ".claude/research/dualcheck/${TS}.droid.txt"   # Should be 5KB+ with analysis
   ```

5. **Display both outputs** (Phase 4)

6. **Skip auto-fix** (Phase 6) - let user decide what to do

---

### CODE REVIEW MODE (if MODE == "code_review")

**Use direct Bash commands with output redirection (NOT Task subagents):**

### Execution Steps

1. **Setup and create diff file:**

   ```bash
   TS=$(date +%Y-%m-%d_%H%M%S) && echo "$TS" && mkdir -p .claude/research/dualcheck && git diff --patch --unified=5 > ".claude/research/dualcheck/${TS}.diff" 2>/dev/null && git diff --cached --patch --unified=5 >> ".claude/research/dualcheck/${TS}.diff" 2>/dev/null
   ```

   Save the echoed timestamp for later use.

2. **Read the diff file into context:**

   ```typescript
   Read(file_path: ".claude/research/dualcheck/${TS}.diff")
   ```

3. **Create review prompts for each AI:**

   **Gemini review prompt (save to file for piping):**

   ````bash
   cat > ".claude/research/dualcheck/${TS}.gemini-prompt.txt" <<'PROMPT_EOF'
   Review this code diff for:
   1. Visual polish & UI consistency (spacing, colors, typography)
   2. UX patterns & usability (confusing flows, missing feedback)
   3. Functional correctness (logic errors, edge cases)
   4. Code clarity & maintainability

   OUTPUT: JSON array in ```json block. Each item: {severity: 'CRITICAL|HIGH|MEDIUM|LOW', title, details, file, line, recommendation}
   Then a short summary.
   PROMPT_EOF
   ````

   **Droid review prompt (Claude Opus 4.5 via VibeProxy - appends diff):**

   ````bash
   cat > ".claude/research/dualcheck/${TS}.droid-prompt.txt" <<'PROMPT_EOF'
   Review this code diff for:
   1. Code quality & architectural consistency
   2. Security concerns (injection, auth bypass, data exposure)
   3. Performance implications (N+1 queries, memory leaks)
   4. Error handling completeness
   5. Type safety & null handling
   6. Test coverage gaps

   OUTPUT: JSON array in ```json block. Each item: {severity: 'CRITICAL|HIGH|MEDIUM|LOW', title, details, file, line, recommendation}
   Then provide a synthesis summary.
   PROMPT_EOF
   cat ".claude/research/dualcheck/${TS}.diff" >> ".claude/research/dualcheck/${TS}.droid-prompt.txt"
   ````

4. **Run both AI reviews IN PARALLEL using direct Bash with `| tee`:**

**⚠️ IMPORTANT: Do NOT use Task subagents for agentic CLIs!**

Gemini and Droid are **agentic CLIs** that load MCP servers and tools before producing output.
Task subagents only capture startup logs, not the actual analysis.

**Run BOTH in parallel using `run_in_background: true` on Bash tool:**

**⚠️ CRITICAL: Hardcode the timestamp - do NOT use shell variables with `run_in_background`!**

Shell variables like `${TS}` don't expand in background processes. You must substitute the actual timestamp value.

```typescript
// WRONG - ${TS} won't expand in background
Bash({ command: `cat "${TS}.diff" ...`, run_in_background: true }); // ❌

// CORRECT - hardcode the timestamp value
Bash({ command: `cat "2026-01-10_174820.diff" ...`, run_in_background: true }); // ✅
```

**Launch BOTH in a SINGLE message (Two-Stage Output Capture):**

**Timeout Note:** First CLI invocation may take 2-3 minutes to load extensions. Default timeout is 5 minutes per CLI.

```typescript
// Replace TIMESTAMP with actual value like "2026-01-10_174820"
// Stage 1: Capture EVERYTHING to .raw.txt (keeps stream open for delayed output)
// Stage 2: Extract JSON to .txt (runs after stream completes)

Bash({
  // Model fallback cascade: 3-pro → 3-flash → 2.5-pro → 2.5-flash
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues in background mode
  command: `# Gemini CLI - use 'gemini' directly (must be in PATH); for MODEL in gemini-3-flash-preview gemini-3-pro-preview gemini-2.5-flash gemini-2.5-pro gemini-2.0-flash; do echo "[Gemini] Trying $MODEL..."; gemini "Review the code diff in @.claude/research/dualcheck/TIMESTAMP.diff according to criteria in @.claude/research/dualcheck/TIMESTAMP.gemini-prompt.txt - OUTPUT JSON array with severity, title, details, file, line, recommendation" -m "$MODEL" --yolo -o text 2>&1 | tee ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt"; if grep -q '"severity"' ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Success with $MODEL (got JSON)"; break; fi; if grep -qE '"code":\\s*429|"status":\\s*"RESOURCE_EXHAUSTED"|"reason":\\s*"rateLimitExceeded"' ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Quota error on $MODEL, trying next..."; else echo "[Gemini] No JSON output on $MODEL, trying next..."; fi; done; python3 - ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" ".claude/research/dualcheck/TIMESTAMP.gemini.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/dualcheck/TIMESTAMP.gemini.txt" ]; then tail -n 300 ".claude/research/dualcheck/TIMESTAMP.gemini.raw.txt" > ".claude/research/dualcheck/TIMESTAMP.gemini.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes - will kill if CLI hangs, but CLI that fails fast will exit immediately
});

Bash({
  // Droid CLI via VibeProxy (Claude Opus 4.5) - FAST!
  // The droid-prompt.txt already includes the diff content (appended during prompt creation)
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues
  command: `droid exec --model custom:claude-opus-4-5-20251101 --output-format json --skip-permissions-unsafe --cwd "$(pwd)" -f ".claude/research/dualcheck/TIMESTAMP.droid-prompt.txt" 2>&1 | tee ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt"; python3 - ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt" ".claude/research/dualcheck/TIMESTAMP.droid.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/dualcheck/TIMESTAMP.droid.txt" ]; then jq -r '.result // .' ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt" 2>/dev/null > ".claude/research/dualcheck/TIMESTAMP.droid.txt" || tail -n 300 ".claude/research/dualcheck/TIMESTAMP.droid.raw.txt" > ".claude/research/dualcheck/TIMESTAMP.droid.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes
});
```

**Then wait for BOTH to complete before proceeding to Phase 4:**

```bash
# Poll until both files exist and are non-empty (minimum 500 bytes indicates real content)
while true; do
    GEM_SIZE=$(wc -c < ".claude/research/dualcheck/TIMESTAMP.gemini.txt" 2>/dev/null || echo 0)
    DROID_SIZE=$(wc -c < ".claude/research/dualcheck/TIMESTAMP.droid.txt" 2>/dev/null || echo 0)

    if [ "$GEM_SIZE" -gt 500 ] && [ "$DROID_SIZE" -gt 500 ]; then
        echo "✓ Both outputs ready (Gemini: ${GEM_SIZE}B, Droid: ${DROID_SIZE}B)"
        break
    fi

    echo "Waiting... Gemini: ${GEM_SIZE}B, Droid: ${DROID_SIZE}B"
    sleep 5
done
```

Or use `TaskOutput` to check background task completion status.

**Why `| tee` instead of `>` redirection:**

- Agentic CLIs buffer output through MCP tool responses
- `>` only captures early stdout (startup logs)
- `| tee` keeps stream open and captures the full analysis including delayed output

**Why NOT Task subagents:**

- Task subagents complete before the agentic CLI finishes "thinking"
- The actual analysis appears AFTER MCP tool calls complete
- Subagents return early with only startup noise

**Why direct Bash with `run_in_background` DOES work:**

- Bash tool keeps the process running until completion
- `| tee` captures the full stream
- Both run truly in parallel, saving time

5. **Verify outputs after each command:**

   ```bash
   wc -c ".claude/research/dualcheck/${TS}.gemini.txt"  # Should be 2KB+ with actual analysis
   wc -c ".claude/research/dualcheck/${TS}.droid.txt"   # Should be 5KB+ with analysis
   ```

6. **Validate outputs exist and are non-empty:**

   ```bash
   # Check Gemini output
   if [ ! -f ".claude/research/dualcheck/${TIMESTAMP}.gemini.txt" ]; then
       echo "❌ ERROR: Gemini output file not created"
       echo "Check agent logs for errors"
       exit 1
   fi

   GEMINI_SIZE=$(wc -c < ".claude/research/dualcheck/${TIMESTAMP}.gemini.txt")
   if [ "$GEMINI_SIZE" -lt 100 ]; then
       echo "⚠️  WARNING: Gemini output suspiciously small (${GEMINI_SIZE} bytes)"
   else
       echo "✓ Gemini output: ${GEMINI_SIZE} bytes"
   fi

   # Check Droid output
   if [ ! -f ".claude/research/dualcheck/${TIMESTAMP}.droid.txt" ]; then
       echo "❌ ERROR: Droid output file not created"
       echo "Check agent logs for errors"
       exit 1
   fi

   DROID_SIZE=$(wc -c < ".claude/research/dualcheck/${TIMESTAMP}.droid.txt")
   if [ "$DROID_SIZE" -lt 100 ]; then
       echo "⚠️  WARNING: Droid output suspiciously small (${DROID_SIZE} bytes)"
   else
       echo "✓ Droid output: ${DROID_SIZE} bytes"
   fi
   ```

7. **Proceed to Phase 4** to read and display results

---

## Phase 4: Read & Display Results (MANDATORY - NEVER SKIP)

**⚠️ Droid outputs can be large due to JSON structure!**

The actual JSON analysis is typically in the `.result` field or embedded in the output.

### Step 4.1: Check File Sizes First

```bash
wc -c ".claude/research/dualcheck/TIMESTAMP.gemini.txt"  # Usually 2-10KB
wc -c ".claude/research/dualcheck/TIMESTAMP.droid.txt"   # Usually 5-20KB
```

### Step 4.2: Handle Based on Size

**For small files (<100KB / ~25K tokens):** Use Read tool directly

```
Read(file_path=".claude/research/dualcheck/TIMESTAMP.gemini.txt")
```

**For large files (>100KB):** Use Grep to extract JSON blocks only

````bash
# Extract JSON blocks from large output
grep -Pzo '```json\s*\[[\s\S]*?\]\s*```' ".claude/research/dualcheck/TIMESTAMP.droid.txt" || \
grep -A 100 '```json' ".claude/research/dualcheck/TIMESTAMP.droid.txt" | head -150
````

**Alternative: Read just the last portion** (JSON is usually near the end)

```
Read(file_path="...droid.txt", offset=800, limit=200)  # Last ~200 lines
```

### Step 4.3: Droid Output Structure

Droid CLI outputs JSON format with a `.result` field containing the analysis.
The extraction step already handles this via `jq -r '.result // .'`.

**Example Droid structure:**

````
{
  "result": "Analysis prose and ```json [...issues...] ``` block",
  "toolCalls": [...],
  "usage": {...}
}
````

### Step 4.4: Extract and Parse JSON

For BOTH outputs, extract ``json [...] ` ` blocks:

````bash
# Quick extraction with grep (works for most cases)
grep -Pzo '```json\s*\[[\s\S]*?\]\s*```' output.txt

# Or use Python for robust parsing
python3 -c "
import re, json, sys
content = open(sys.argv[1], 'r', errors='ignore').read()
for m in re.finditer(r'\`\`\`json\s*(\[.*?\])\s*\`\`\`', content, re.DOTALL):
    try:
        issues = json.loads(m.group(1))
        print(f'Found {len(issues)} issues')
        for i in issues: print(f\"  [{i.get('severity','?')}] {i.get('title','?')}\")
    except: pass
" output.txt
````

### Step 4.4: Display Summary to User

After reading both files with Read tool, present:

- Issue count from each AI (even if JSON was empty, note any prose findings)
- Severity breakdown: CRITICAL/HIGH/MEDIUM/LOW
- Key differences in analysis
- Consensus issues (flagged by both)

**If an AI returned `[]` JSON but had prose analysis, STILL REPORT THE PROSE FINDINGS.**

### Anti-Pattern Checklist (NEVER do these)

❌ Using `cat file.txt` and trusting the terminal output is complete
❌ Stopping at the first empty `[]` without checking for prose
❌ Declaring "no issues found" without reading the FULL file with Read tool
❌ Truncating analysis because "the file is too long"

✅ ALWAYS use Read tool for the full .txt files (prefer .txt over .raw.txt to save context)
✅ Search the ENTIRE file for JSON blocks
✅ Report prose findings even if structured JSON is empty
✅ Note file sizes so future runs know what to expect

---

## Phase 5: Synthesis & Unified Report

After displaying results to the console:

1. Extract the JSON issue arrays from each output.
2. Normalize and deduplicate (same file+title → single issue; mark as cross-referenced if both flagged it).
3. Sort by severity: CRITICAL → HIGH → MEDIUM → LOW.
4. Write a single markdown report:
   - Summary counts
   - Cross-referenced issues
   - Full issue list with file/line/recommendation
   - Raw Gemini output (verbatim)
   - Raw Droid output (verbatim)

**Report Template:**

```markdown
## /dualcheck - Dual-AI Verification Report

**Timestamp:** [YYYY-MM-DD HH:MM:SS]
**Scope:** [N files from git diff, M from session, K user-specified]
**Files Checked:**

- file1.ts
- file2.py

---

### Gemini Findings (Best Practices & UX)

- [HIGH] Missing input validation (auth/login.ts:45)
- [MEDIUM] Consider lazy loading for large components

### Droid Findings (Security & Architecture)

- [CRITICAL] SQL injection risk in query builder (db/query.ts:78)
- [HIGH] Missing authentication check before data access

### Cross-Referenced Issues (Both AIs Flagged)

- Missing error handling in async operations

### Summary

| Severity  | Count |
| --------- | ----- |
| Critical  | 1     |
| High      | 2     |
| Medium    | 1     |
| Low       | 0     |
| **Total** | **4** |
```

Save report to: `.claude/research/dualcheck/<timestamp>.md`

### Concrete synthesis script

After the two outputs exist (`$GEM_OUT` and `$DROID_OUT`), generate a unified report:

````bash
python3 - "$TS" "$GEM_OUT" "$DROID_OUT" "$DIFF_FILE" <<'PY'
import json, os, re, sys
from datetime import datetime

out_dir = '.claude/research/dualcheck'
ts = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else datetime.now().strftime('%Y-%m-%d_%H%M%S')
gem_out = sys.argv[2] if len(sys.argv) > 2 else ''
droid_out = sys.argv[3] if len(sys.argv) > 3 else ''
diff_file = sys.argv[4] if len(sys.argv) > 4 else ''

def read(p):
  if not p or not os.path.exists(p):
    return ''
  return open(p, 'r', encoding='utf-8', errors='replace').read()

def extract_json_array(text: str):
  # Prefer a fenced ```json ... ``` block that contains a JSON array.
  for m in re.finditer(r"```json\s*(\[.*?\])\s*```", text, flags=re.S|re.I):
    try:
      val = json.loads(m.group(1))
      if isinstance(val, list):
        return val
    except Exception:
      pass
  return []

def norm_sev(s: str):
  s = (s or '').strip().upper()
  return s if s in {'CRITICAL','HIGH','MEDIUM','LOW'} else 'LOW'

def normalize_title(t):
  # Normalize title for better deduplication across AIs
  import re
  t = (t or '').strip().lower()
  # Remove common prefixes/suffixes that vary
  t = re.sub(r'^(missing|add|fix|consider|should|could|need to)\s+', '', t)
  t = re.sub(r'\s+(missing|needed|required)$', '', t)
  # Normalize whitespace
  t = re.sub(r'\s+', ' ', t)
  return t

def key(issue):
  # Use file + line range + normalized title for robust deduplication
  # Line range: group nearby lines (within 5) as same issue
  line = issue.get('line', '')
  try:
    line_bucket = (int(line) // 5) * 5  # Group lines 0-4, 5-9, etc.
  except (ValueError, TypeError):
    line_bucket = 0
  return (
    issue.get('file','').strip().lower(),
    line_bucket,
    normalize_title(issue.get('title',''))
  )

gem_text = read(gem_out)
droid_text = read(droid_out)

gem_issues = extract_json_array(gem_text)
droid_issues = extract_json_array(droid_text)

merged = {}
cross = set()

for src, issues in [('gemini', gem_issues), ('droid', droid_issues)]:
  for it in issues or []:
    if not isinstance(it, dict):
      continue
    it = dict(it)
    it['severity'] = norm_sev(it.get('severity'))
    it.setdefault('title', 'Untitled issue')
    it.setdefault('details', '')
    it.setdefault('file', '')
    it.setdefault('line', '')
    it.setdefault('recommendation', '')
    k = key(it)
    if k in merged:
      cross.add(k)
      # keep highest severity
      order = {'CRITICAL':0,'HIGH':1,'MEDIUM':2,'LOW':3}
      if order[it['severity']] < order[merged[k]['severity']]:
        merged[k]['severity'] = it['severity']
      merged[k]['sources'].add(src)
    else:
      it['sources'] = {src}
      merged[k] = it

order = {'CRITICAL':0,'HIGH':1,'MEDIUM':2,'LOW':3}
items = sorted(merged.values(), key=lambda x: (order.get(x['severity'], 9), x.get('file',''), str(x.get('line',''))))

counts = {k:0 for k in ['CRITICAL','HIGH','MEDIUM','LOW']}
for it in items:
  counts[it['severity']] += 1

os.makedirs(out_dir, exist_ok=True)
report_path = os.path.join(out_dir, f"{ts}.md")

def md_escape(s):
  return (s or '').replace('\r','')

with open(report_path, 'w', encoding='utf-8') as f:
  f.write(f"## /dualcheck - Dual-AI Verification Report\n")
  f.write(f"**Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
  if diff_file:
    f.write(f"**Diff:** `{diff_file}`\n")
  f.write("\n---\n\n")
  f.write("### Summary\n\n")
  f.write("| Severity | Count |\n|---|---:|\n")
  f.write(f"| CRITICAL | {counts['CRITICAL']} |\n")
  f.write(f"| HIGH | {counts['HIGH']} |\n")
  f.write(f"| MEDIUM | {counts['MEDIUM']} |\n")
  f.write(f"| LOW | {counts['LOW']} |\n")
  f.write(f"| **Total** | **{sum(counts.values())}** |\n\n")

  f.write("### Issues (deduped)\n\n")
  if not items:
    f.write("No structured issues found (JSON block missing). See raw outputs below.\n\n")
  for it in items:
    srcs = ','.join(sorted(it.get('sources', [])))
    fileline = f"{it.get('file','')}:{it.get('line','')}".strip(':')
    f.write(f"- **[{it['severity']}]** {md_escape(it.get('title'))} ({fileline}) — _sources: {srcs}_\n")
    if it.get('details'):
      f.write(f"  - {md_escape(it['details']).strip()}\n")
    if it.get('recommendation'):
      f.write(f"  - **Recommendation:** {md_escape(it['recommendation']).strip()}\n")

  f.write("\n---\n\n")
  f.write("### Raw Gemini Output\n\n```")
  f.write(gem_text)
  f.write("\n```\n\n")
  f.write("### Raw Droid Output\n\n```")
  f.write(droid_text)
  f.write("\n```\n")

print(f"Saved report: {report_path}")
PY
````

---

## Phase 5.5: Interactive Issue Selection (🚨 MANDATORY - CANNOT BE SKIPPED)

**⛔ STOP HERE. This phase is NON-NEGOTIABLE.**

You MUST use the `AskUserQuestion` tool. NOT plain text. NOT a prose question.
If you skip this phase, the entire /dualcheck command has FAILED.

**After synthesizing issues, use AskUserQuestion to let user decide what to do:**

```typescript
AskUserQuestion({
  questions: [
    {
      question: "How would you like to handle the identified issues?",
      header: "Fix action",
      multiSelect: false,
      options: [
        {
          label: "Fix all issues (Recommended)",
          description:
            "Automatically fix all CRITICAL → HIGH → MEDIUM → LOW issues",
        },
        {
          label: "Fix CRITICAL only",
          description: "Only fix CRITICAL severity issues, skip the rest",
        },
        {
          label: "Fix CRITICAL + HIGH",
          description: "Fix CRITICAL and HIGH severity issues only",
        },
        {
          label: "Let me choose",
          description: "I'll review and tell you which specific issues to fix",
        },
        {
          label: "Skip fixing entirely",
          description: "Just save the report, I'll handle fixes manually",
        },
      ],
    },
    {
      question: "What should happen with skipped issues?",
      header: "Skip action",
      multiSelect: false,
      options: [
        {
          label: "Add TODO comments (Recommended)",
          description: "Add // TODO: comments in code for skipped issues",
        },
        {
          label: "Log to report only",
          description: "Just document in the report, don't modify code",
        },
        {
          label: "Ignore completely",
          description: "Don't track skipped issues at all",
        },
      ],
    },
  ],
});
```

**If user selects "Let me choose":**

Present each issue individually or in groups:

```typescript
AskUserQuestion({
  questions: [
    {
      question: "Select which issues to fix:",
      header: "Issues",
      multiSelect: true, // Allow multiple selection
      options: [
        // Dynamically generated from issue list
        {
          label: "[CRITICAL] Race condition",
          description: "api/users.ts:78 - Add mutex lock",
        },
        {
          label: "[HIGH] Missing validation",
          description: "auth/login.ts:45 - Add Zod schema",
        },
        {
          label: "[HIGH] Null check missing",
          description: "data/processor.ts:23 - Add guard",
        },
        {
          label: "[MEDIUM] Lazy loading",
          description: "components/Dashboard.tsx:12",
        },
      ],
    },
  ],
});
```

**Based on user's selection:**

- Proceed to Phase 6 with only the selected issues
- Mark unselected issues as "skipped" in the report

---

## Phase 6: Fix Selected Issues

Fix issues based on user selection from Phase 5.5, in priority order: CRITICAL → HIGH → MEDIUM → LOW.

For each issue:

1. Open the relevant code (prefer Serena for semantic edits):
   - `mcp__serena__get_symbols_overview`
   - `mcp__serena__find_symbol` / `mcp__serena__search_for_pattern`
2. Apply the smallest safe change that resolves the issue.
3. Rerun the most relevant validator(s) after each severity tier.
4. Append a “Fix Log” section to the report describing what changed.

### Practical auto-fix loop

1. Fix CRITICAL issues first (repeat for HIGH, MEDIUM, LOW):
   - For each issue, open the file and fix directly.
   - Prefer Serena semantic tools when available.

2. After each severity tier:
   - Run validators (see below).
   - If validators fail, fix failures immediately before moving to the next tier.

3. Append to the report:
   - What you changed (file + brief description)
   - What validator(s) you ran and results

**Fix Progress Template:**

```
## Auto-Fixing All Issues...

[CRITICAL] Race condition in async handler (api/users.ts:78)
  ✅ Added mutex lock around shared state access

[HIGH] Missing input validation (auth/login.ts:45)
  ✅ Added Zod schema validation

[HIGH] Null check missing (data/processor.ts:23)
  ✅ Added optional chaining and null guard

[MEDIUM] Consider lazy loading (components/Dashboard.tsx:12)
  ✅ Wrapped component with React.lazy()

## Fix Summary
- Issues identified: 4
- Issues fixed: 4
- Issues remaining: 0
```

---

## Error Handling (STRICT - NO FALLBACKS TO MANUAL REVIEW)

### Partial Failure (1 CLI fails)

- **Action:** Continue with remaining CLI
- **Report:** Note which CLI failed (show tail of .raw.txt file for debugging)
- **DO NOT:** Substitute Claude's own analysis

**Example:**

```
⚠️ GEMINI FAILED: .raw.txt is 0 bytes after timeout
Raw file tail: [nothing to show - file empty]
→ Continuing with Droid only
```

### Complete Failure (Both CLIs fail)

- **Action:** STOP completely
- **Report:** Show tail of all .raw.txt files for debugging
- **DO NOT:** Perform manual review

**Example:**

```
❌ BOTH CLIs FAILED
- Gemini: 0 bytes (timeout)
- Droid: 0 bytes (timeout or VibeProxy tunnel down)
Cannot proceed with dualcheck. Please verify:
1. CLIs are installed and authenticated
2. VibeProxy tunnel is running (for Droid): curl -s http://localhost:8317/v1/models
3. Network connectivity
4. API quota not exceeded
```

### Timeout Issues

- **Detection:** .raw.txt file exists but is small (<500 bytes) or empty
- **Action:** Report timeout, suggest running command again
- **Note:** First launch of CLIs takes 2-3 minutes (extension loading)

### ⛔ NEVER DO THIS (CRITICAL)

Under NO circumstances should you:

1. Say "Let me perform a manual code review instead"
2. Write your own analysis in place of external AI output
3. Assume empty output means "no issues found"
4. Generate synthetic findings to "fill in" for a failed CLI

**If tempted to do your own review → STOP and report failure instead.**

This is the ENTIRE PURPOSE of these commands - getting EXTERNAL perspectives.
If you do your own review, you have DEFEATED the purpose completely.

**Note:** For a more thorough analysis with three AIs (Gemini + Codex + Droid), use `/triplecheck` instead. Dualcheck is optimized for speed (~1-2 min) while triplecheck provides deeper analysis (~5-10 min).

---

## Usage Examples

```bash
# Auto-detect from git changes
/dualcheck

# Specific files
/dualcheck src/auth/login.ts src/api/users.ts

# Description-based
/dualcheck "the new payment processing feature"

# After completing a task
/dualcheck "verify the changes I just made to the dashboard component"
```

---

## Validators (run before declaring done)

Detect and run the repo’s standard validators. Examples (choose those that exist):

- Node: `npm run lint`, `npm run typecheck`, `npm test`
- Python: `python -m pytest`, `python -m ruff check .`, `python -m mypy .`
- Go: `go test ./...`
- Rust: `cargo test`

If unsure, search the repo for CI config (`.github/workflows/*`) or Makefiles and follow them.

---

## 🚨 FINAL ENFORCEMENT (READ THIS LAST - CANNOT BE SKIPPED)

**BEFORE you finish responding to the user after /dualcheck analysis:**

### STOP. CHECK. ASK.

1. **STOP**: Do not write a conclusion or summary yet.

2. **CHECK**: Have you used the `AskUserQuestion` tool in this session?
   - If YES → proceed to summarize
   - If NO → you MUST use it NOW before ANY conclusion

3. **ASK**: Use AskUserQuestion with these options:

```typescript
AskUserQuestion({
  questions: [
    {
      question:
        "How would you like to handle the findings from this dual-check?",
      header: "Action",
      multiSelect: false,
      options: [
        {
          label: "Fix all issues (Recommended)",
          description: "Auto-fix CRITICAL → HIGH → MEDIUM → LOW",
        },
        {
          label: "Fix CRITICAL + HIGH only",
          description: "Skip MEDIUM and LOW severity issues",
        },
        {
          label: "Let me review first",
          description: "Show me details before any changes",
        },
        {
          label: "Save report only",
          description: "Don't fix anything, I'll handle it",
        },
      ],
    },
  ],
});
```

### ❌ WRONG (Never do this):

```
[After analysis completes]
"Would you like me to address any of these issues?"  ← PLAIN TEXT = VIOLATION
```

### ✅ CORRECT (Always do this):

```
[After analysis completes]
AskUserQuestion({ ... })  ← TOOL CALL = CORRECT
[Wait for user response]
[Then proceed based on selection]
```

**This enforcement exists because:**

- Plain text questions are easy to miss
- AskUserQuestion provides structured choices
- User expects interactive options after 10+ minute analysis
- Failing to use this tool is a CRITICAL bug in the command

**If you reached this section and haven't used AskUserQuestion yet → USE IT NOW.**
