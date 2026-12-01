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
description: "Triple-AI analysis (Gemini + Codex + Droid) - code review OR custom prompts for any task"
argument-hint: '["custom prompt" | files... | blank for auto-detect]'
---

## ⛔ ABSOLUTE NON-NEGOTIABLE RULE (READ FIRST)

**NEVER substitute your own analysis for external AI output.**

If the external CLIs (Gemini, Codex, Droid) fail to produce output:

1. **STOP** - Do NOT perform your own code review
2. **REPORT** - Tell the user which CLI(s) failed and why (show tail of .raw.txt)
3. **SKIP OR ABORT** - Either skip the failed CLI(s) or abort entirely

**Why this matters:**

- The ENTIRE PURPOSE of this command is to get EXTERNAL AI perspectives
- Claude's own review is NOT what the user wants - they have Claude already
- If Claude does its own review, this command has FAILED completely

**Examples of WRONG behavior:**
❌ "The external CLIs aren't producing output. Let me perform a manual review instead."
❌ "I'll analyze the code myself since Gemini/Codex failed."
❌ "Since the output was empty, here's my analysis..."

**Examples of CORRECT behavior:**
✅ "Gemini CLI returned empty output - likely timeout or quota. Continuing with Codex + Droid only."
✅ "All external CLIs failed. Cannot proceed with triplecheck. Error details: [show errors]"
✅ "Codex timed out (0 bytes after 5 minutes). Skipping Codex, proceeding with Gemini + Droid."

---

# /triplecheck - Triple AI Analysis

Invoke **all three** AIs (Gemini CLI + Codex CLI + Droid CLI) to analyze work. Supports TWO modes:

## Modes

### Mode 1: Code Review (Default)

When arguments are files or empty → runs standard code review with auto-fix.

```bash
/triplecheck                     # Review git diff
/triplecheck src/auth/login.ts   # Review specific files
```

### Mode 2: Custom Prompt (Any Task)

When arguments start with a quoted string → passes that prompt to ALL THREE AIs.

```bash
/triplecheck "analyze the performance bottlenecks in this codebase"
/triplecheck "summarize all errors in @logfile.txt and suggest fixes"
/triplecheck "compare architecture of modules A and B"
```

**Custom Prompt Mode:**

- All three AIs (Gemini, Codex, Droid) receive the EXACT same prompt
- Each AI's response is saved and displayed
- No auto-fix phase (user decides what to do with results)

---

## What Makes This Different from /dualcheck

**Three AI Perspectives:**

- **Gemini:** Visual polish, UX consistency, functional correctness, best practices (stdin piping works)
- **Codex:** Deep logic, edge cases, architecture, type safety (stdin piping works)
- **Droid (Claude Opus 4.5):** Security analysis, code quality, best practices, Serena MCP tools (via VibeProxy tunnel)

**Consensus = Confidence (NOT Severity):**

- **UNANIMOUS (3/3):** All AIs agree → Highest confidence (fix first)
- **CONSENSUS (2/3):** Two AIs agree → Good confidence (fix second)
- **SINGLE (1/3):** One AI only → Lower confidence (review with user)

**Note:** Consensus level indicates _confidence_, not severity. An issue can be UNANIMOUS + LOW severity (confident but minor) or SINGLE + CRITICAL severity (uncertain but potentially serious).

---

## Non-Negotiables

1. **IMMEDIATELY invoke the CLIs** - Do NOT try to analyze first, then delegate. Go straight to CLI after preflight.
2. Always load all three skills at the start:
   - `Skill(skill: "gemini-cli")`
   - `Skill(skill: "codex")`
   - `Skill(skill: "droid")`
3. Save a report every run: `.claude/research/triplecheck/<timestamp>.md`.
4. **ALWAYS display results** from all three AIs in the console after completion.
5. **MANDATORY: Use AskUserQuestion tool** for Phase 5.5 - NEVER ask questions in plain text.
6. For code review mode: fix issues based on user selection from Phase 5.5.

### ENFORCEMENT: End-of-Command Checklist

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
       exit 1
   fi

   # Check Codex CLI
   if ! command -v codex &> /dev/null; then
       echo "❌ ERROR: codex CLI not found in PATH"
       exit 1
   fi

   # Check Droid CLI
   if ! command -v droid &> /dev/null; then
       echo "❌ ERROR: droid CLI not found in PATH"
       exit 1
   fi

   echo "✓ Gemini CLI: $(gemini --version 2>&1 | head -1)"
   echo "✓ Codex CLI: $(codex --version 2>&1 | head -1)"
   echo "✓ Droid CLI: $(droid --version 2>&1 | head -1)"
   ```

2. Ensure report directory exists in the **LOCAL PROJECT** (not global ~/.claude):

   ```bash
   # CRITICAL: Use relative path .claude/ which is LOCAL to the current project
   # Archive old artifacts before creating new ones
   if [ -d .claude/research/triplecheck ]; then
       echo "Archiving old research artifacts..."
       mkdir -p .claude/research/triplecheck/archive
       mv .claude/research/triplecheck/*.{txt,diff,md,raw.txt,log,ps1,current_ts.txt} .claude/research/triplecheck/archive/ 2>/dev/null
   fi
   mkdir -p .claude/research/triplecheck && echo "✓ Report directory ready"
   ```

3. Get REPO_ROOT (platform-aware):

   ```bash
   # Get current repo root (platform-aware)
   # Used for logging and to ensure tools have correct working directory
   if [[ "$PLATFORM" == "windows" ]]; then
       # Convert Git Bash path to Windows format
       REPO_ROOT="$(pwd -W 2>/dev/null || pwd | sed 's|^/\([a-z]\)/|\1:/|' | tr '/' '\\')"
   else
       # macOS and Linux use standard pwd
       REPO_ROOT="$(pwd)"
   fi
   echo "✓ REPO_ROOT: $REPO_ROOT"
   ```

   **IMPORTANT:** When constructing prompt file paths, the REPO_ROOT is used for context. Droid runs via VibeProxy on localhost:8317.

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

---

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
OUT_DIR=".claude/research/triplecheck"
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
   TS=$(date +%Y-%m-%d_%H%M%S) && echo "$TS" && mkdir -p .claude/research/triplecheck
   ```

2. **Save the custom prompt to a file (prevents shell injection):**

   ```bash
   cat > ".claude/research/triplecheck/${TS}.custom-prompt.txt" <<'PROMPT_EOF'
   ${USER_CUSTOM_PROMPT}
   PROMPT_EOF
   ```

3. **Run all THREE AI analyses IN PARALLEL using direct Bash with `| tee`:**

**IMPORTANT: Do NOT use Task subagents for agentic CLIs!**

Gemini, Codex, and Droid are **agentic CLIs** that load MCP servers and tools before producing output.
Task subagents only capture startup logs, not the actual analysis.

**Run ALL THREE in parallel using `run_in_background: true` on Bash tool:**

**⚠️ CRITICAL: Hardcode the timestamp - do NOT use shell variables with `run_in_background`!**

**Two-Step Timestamp Handling:**

```bash
# Step 1: Capture timestamp FIRST (in foreground)
TS=$(date +%Y-%m-%d_%H%M%S) && echo "$TS"
# Outputs: 2026-01-22_143052

# Step 2: Use that LITERAL value in ALL background commands
# Replace "TIMESTAMP" with the actual value like "2026-01-22_143052"
```

```typescript
// WRONG - ${TS} won't expand in background
Bash({ command: `cat "${TS}.txt" ...`, run_in_background: true }); // ❌

// CORRECT - hardcode the timestamp value
Bash({ command: `cat "2026-01-22_143052.txt" ...`, run_in_background: true }); // ✅
```

**Launch ALL THREE in a SINGLE message (Two-Stage Output Capture):**

**Timeout Note:** First CLI invocation may take 2-3 minutes to load extensions. Default timeout is 5 minutes per CLI.

```typescript
// Replace TIMESTAMP with actual value like "2026-01-10_174820"
// Stage 1: Capture EVERYTHING to .raw.txt (keeps stream open for delayed output)
// Stage 2: Extract JSON to .txt (runs after stream completes)

Bash({
  // Model fallback cascade: 3-pro → 3-flash → 2.5-pro → 2.5-flash
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues in background mode
  command: `# Gemini CLI - use 'gemini' directly (must be in PATH); for MODEL in gemini-3-flash-preview gemini-3-pro-preview gemini-2.5-flash gemini-2.5-pro gemini-2.0-flash; do echo "[Gemini] Trying $MODEL..."; gemini "Read and analyze the prompt in @.claude/research/triplecheck/TIMESTAMP.custom-prompt.txt - provide detailed findings" -m "$MODEL" --yolo -o text 2>&1 | tee ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt"; if grep -q '"severity"' ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Success with $MODEL (got JSON)"; break; fi; if grep -qE '"code":\\s*429|"status":\\s*"RESOURCE_EXHAUSTED"|"reason":\\s*"rateLimitExceeded"' ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Quota error on $MODEL, trying next..."; else echo "[Gemini] No JSON output on $MODEL, trying next..."; fi; done; python3 - ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" ".claude/research/triplecheck/TIMESTAMP.gemini.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/triplecheck/TIMESTAMP.gemini.txt" ]; then tail -n 300 ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" > ".claude/research/triplecheck/TIMESTAMP.gemini.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes - will kill if CLI hangs, but CLI that fails fast will exit immediately
});

Bash({
  // CRITICAL: Use 'exec' subcommand + --full-auto for non-interactive mode
  // FIXED: Simplified codex invocation (it's in PATH) + heredoc for Python extraction
  command: `codex exec --full-auto "Read and analyze the prompt in @.claude/research/triplecheck/TIMESTAMP.custom-prompt.txt - provide detailed findings" 2>&1 | tee ".claude/research/triplecheck/TIMESTAMP.codex.raw.txt"; python3 - ".claude/research/triplecheck/TIMESTAMP.codex.raw.txt" ".claude/research/triplecheck/TIMESTAMP.codex.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/triplecheck/TIMESTAMP.codex.txt" ]; then tail -n 300 ".claude/research/triplecheck/TIMESTAMP.codex.raw.txt" > ".claude/research/triplecheck/TIMESTAMP.codex.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes
});

Bash({
  // Droid CLI via VibeProxy (Claude Opus 4.5)
  // Uses --skip-permissions-unsafe for background execution
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues
  command: `droid exec --model custom:claude-opus-4-5-20251101 --output-format json --skip-permissions-unsafe --cwd "$(pwd)" -f ".claude/research/triplecheck/TIMESTAMP.custom-prompt.txt" 2>&1 | tee ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt"; python3 - ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt" ".claude/research/triplecheck/TIMESTAMP.droid.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/triplecheck/TIMESTAMP.droid.txt" ]; then jq -r '.result // .' ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt" 2>/dev/null > ".claude/research/triplecheck/TIMESTAMP.droid.txt" || tail -n 300 ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt" > ".claude/research/triplecheck/TIMESTAMP.droid.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes
});
```

**Then wait for ALL THREE to complete with PROGRESS DISPLAY:**

```bash
# Poll with progress display - shows status for each AI
while true; do
    echo "=== Progress ==="
    for AI in gemini droid codex; do
        RAW=".claude/research/triplecheck/TIMESTAMP.${AI}.raw.txt"
        TXT=".claude/research/triplecheck/TIMESTAMP.${AI}.txt"
        if [ -s "$TXT" ]; then
            SIZE=$(wc -c < "$TXT")
            echo "✓ $AI: COMPLETE (${SIZE}B)"
        elif [ -f "$RAW" ]; then
            LINES=$(wc -l < "$RAW" 2>/dev/null || echo 0)
            echo "⏳ $AI: Running... (${LINES} lines)"
        else
            echo "⏳ $AI: Starting..."
        fi
    done

    # Check if all done
    GEM_DONE=$(test -s ".claude/research/triplecheck/TIMESTAMP.gemini.txt" && echo 1 || echo 0)
    DROID_DONE=$(test -s ".claude/research/triplecheck/TIMESTAMP.droid.txt" && echo 1 || echo 0)
    CODEX_DONE=$(test -s ".claude/research/triplecheck/TIMESTAMP.codex.txt" && echo 1 || echo 0)

    if [ "$GEM_DONE" = "1" ] && [ "$DROID_DONE" = "1" ] && [ "$CODEX_DONE" = "1" ]; then
        echo "✓ All complete!"
        break
    fi

    sleep 10
done
```

Or use `TaskOutput` to check background task completion status.

**Note:** Codex takes longer than Gemini/Droid (it reads many files). This is expected - wait for all to complete.

4. **Verify outputs after commands complete:**

   ```bash
   wc -c ".claude/research/triplecheck/${TS}.gemini.txt"   # Should be 2KB+ with actual analysis
   wc -c ".claude/research/triplecheck/${TS}.codex.txt"    # Should be 10KB+ with analysis
   wc -c ".claude/research/triplecheck/${TS}.droid.txt"    # Should be 5KB+ with analysis
   ```

5. **Display all three outputs** (Phase 4)

6. **Skip auto-fix** (Phase 6) - let user decide what to do

---

### CODE REVIEW MODE (if MODE == "code_review")

**Use direct Bash commands with output redirection (NOT Task subagents):**

### Execution Steps

1. **Setup and create diff file:**

   ```bash
   TS=$(date +%Y-%m-%d_%H%M%S) && echo "$TS" && mkdir -p .claude/research/triplecheck && git diff --patch --unified=5 > ".claude/research/triplecheck/${TS}.diff" 2>/dev/null && git diff --cached --patch --unified=5 >> ".claude/research/triplecheck/${TS}.diff" 2>/dev/null
   ```

   Save the echoed timestamp for later use.

2. **Read the diff file into context:**

   ```typescript
   Read(file_path: ".claude/research/triplecheck/${TS}.diff")
   ```

3. **Create review prompts for each AI:**

   **Gemini review prompt (save to file for piping):**

   ````bash
   cat > ".claude/research/triplecheck/${TS}.gemini-prompt.txt" <<'PROMPT_EOF'
   Review this code diff for:
   1. Visual polish & UI consistency (spacing, colors, typography)
   2. UX patterns & usability (confusing flows, missing feedback)
   3. Functional correctness (logic errors, edge cases)
   4. Code clarity & maintainability

   OUTPUT: JSON array in ```json block. Each item: {severity: 'CRITICAL|HIGH|MEDIUM|LOW', title, details, file, line, recommendation}
   Then a short summary.
   PROMPT_EOF
   ````

   **Codex review prompt (save to file for piping):**

   ````bash
   cat > ".claude/research/triplecheck/${TS}.codex-prompt.txt" <<'PROMPT_EOF'
   Review this code diff for:
   1. Logic correctness & edge cases
   2. Error handling completeness
   3. Type/null-safety
   4. Architectural consistency
   5. Test gaps
   6. Concurrency/race conditions
   7. Resource cleanup

   OUTPUT: JSON array in ```json block. Each item: {severity: 'CRITICAL|HIGH|MEDIUM|LOW', title, details, file, line, recommendation}
   Then a short summary.
   PROMPT_EOF
   ````

   **Droid review prompt (Claude Opus 4.5 via VibeProxy):**

   ````bash
   cat > ".claude/research/triplecheck/${TS}.droid-prompt.txt" <<'PROMPT_EOF'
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
   cat ".claude/research/triplecheck/${TS}.diff" >> ".claude/research/triplecheck/${TS}.droid-prompt.txt"
   ````

4. **Run all THREE AI reviews IN PARALLEL using direct Bash with `| tee`:**

**Launch ALL THREE in a SINGLE message (Two-Stage Output Capture):**

**Timeout Note:** First CLI invocation may take 2-3 minutes to load extensions. Default timeout is 5 minutes per CLI.

```typescript
// Replace TIMESTAMP with actual value like "2026-01-10_174820"
// Stage 1: Capture EVERYTHING to .raw.txt (keeps stream open for delayed output)
// Stage 2: Extract JSON to .txt (runs after stream completes)

Bash({
  // Model fallback cascade: 3-pro → 3-flash → 2.5-pro → 2.5-flash
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues in background mode
  command: `# Gemini CLI - use 'gemini' directly (must be in PATH); for MODEL in gemini-3-flash-preview gemini-3-pro-preview gemini-2.5-flash gemini-2.5-pro gemini-2.0-flash; do echo "[Gemini] Trying $MODEL..."; gemini "Review the code diff in @.claude/research/triplecheck/TIMESTAMP.diff according to criteria in @.claude/research/triplecheck/TIMESTAMP.gemini-prompt.txt - OUTPUT JSON array with severity, title, details, file, line, recommendation" -m "$MODEL" --yolo -o text 2>&1 | tee ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt"; if grep -q '"severity"' ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Success with $MODEL (got JSON)"; break; fi; if grep -qE '"code":\\s*429|"status":\\s*"RESOURCE_EXHAUSTED"|"reason":\\s*"rateLimitExceeded"' ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" 2>/dev/null; then echo "[Gemini] Quota error on $MODEL, trying next..."; else echo "[Gemini] No JSON output on $MODEL, trying next..."; fi; done; python3 - ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" ".claude/research/triplecheck/TIMESTAMP.gemini.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/triplecheck/TIMESTAMP.gemini.txt" ]; then tail -n 300 ".claude/research/triplecheck/TIMESTAMP.gemini.raw.txt" > ".claude/research/triplecheck/TIMESTAMP.gemini.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes - will kill if CLI hangs, but CLI that fails fast will exit immediately
});

Bash({
  // CRITICAL: Use 'exec' subcommand + --full-auto for non-interactive mode
  // FIXED: Simplified codex invocation (it's in PATH) + heredoc for Python extraction
  command: `codex exec --full-auto "Review the code diff in @.claude/research/triplecheck/TIMESTAMP.diff according to criteria in @.claude/research/triplecheck/TIMESTAMP.codex-prompt.txt - OUTPUT JSON array with severity, title, details, file, line, recommendation" 2>&1 | tee ".claude/research/triplecheck/TIMESTAMP.codex.raw.txt"; python3 - ".claude/research/triplecheck/TIMESTAMP.codex.raw.txt" ".claude/research/triplecheck/TIMESTAMP.codex.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/triplecheck/TIMESTAMP.codex.txt" ]; then tail -n 300 ".claude/research/triplecheck/TIMESTAMP.codex.raw.txt" > ".claude/research/triplecheck/TIMESTAMP.codex.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes
});

Bash({
  // Droid CLI via VibeProxy (Claude Opus 4.5)
  // The droid-prompt.txt already includes the diff content (appended during prompt creation)
  // FIXED: Uses heredoc for Python extraction to prevent shell escaping issues
  command: `droid exec --model custom:claude-opus-4-5-20251101 --output-format json --skip-permissions-unsafe --cwd "$(pwd)" -f ".claude/research/triplecheck/TIMESTAMP.droid-prompt.txt" 2>&1 | tee ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt"; python3 - ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt" ".claude/research/triplecheck/TIMESTAMP.droid.txt" <<'PYEXTRACT'
import re, sys
infile, outfile = sys.argv[1], sys.argv[2]
c = open(infile, 'r', errors='replace').read()
m = re.search(r'\x60\x60\x60json\s*\[[\s\S]*?\]\s*\x60\x60\x60', c)
open(outfile, 'w').write(m.group(0) if m else '')
PYEXTRACT
if [ ! -s ".claude/research/triplecheck/TIMESTAMP.droid.txt" ]; then jq -r '.result // .' ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt" 2>/dev/null > ".claude/research/triplecheck/TIMESTAMP.droid.txt" || tail -n 300 ".claude/research/triplecheck/TIMESTAMP.droid.raw.txt" > ".claude/research/triplecheck/TIMESTAMP.droid.txt"; fi`,
  run_in_background: true,
  timeout: 300000, // 5 minutes
});
```

5. **Validate outputs exist and are non-empty:**

   ```bash
   # Check all three outputs
   for AI in gemini codex droid; do
       FILE=".claude/research/triplecheck/${TIMESTAMP}.${AI}.txt"
       if [ ! -f "$FILE" ]; then
           echo "❌ ERROR: $AI output file not created"
           exit 1
       fi
       SIZE=$(wc -c < "$FILE")
       if [ "$SIZE" -lt 100 ]; then
           echo "⚠️  WARNING: $AI output suspiciously small (${SIZE} bytes)"
       else
           echo "✓ $AI output: ${SIZE} bytes"
       fi
   done
   ```

6. **Proceed to Phase 4** to read and display results

---

## Phase 4: Read & Display Results (MANDATORY - NEVER SKIP)

**⚠️ IMPORTANT: Read `.txt` files, NOT `.raw.txt` files to save context!**

The `.txt` files contain extracted JSON/content. Only read `.raw.txt` if debugging failures.

**Codex and Droid outputs can be HUGE (50-200KB) due to MCP logs and tool calls!**

### Step 4.1: Check File Sizes First

```bash
wc -c ".claude/research/triplecheck/TIMESTAMP.gemini.txt"   # Usually 2-10KB
wc -c ".claude/research/triplecheck/TIMESTAMP.codex.txt"    # Can be 50-200KB!
wc -c ".claude/research/triplecheck/TIMESTAMP.droid.txt"    # Can be 20-100KB
```

### Step 4.2: Handle Based on Size

**For small files (<100KB):** Use Read tool directly

```
Read(file_path=".claude/research/triplecheck/TIMESTAMP.gemini.txt")
```

**For large files (>100KB):** Use Grep to extract JSON blocks only

````bash
grep -Pzo '```json\s*\[[\s\S]*?\]\s*```' ".claude/research/triplecheck/TIMESTAMP.codex.txt" || \
grep -A 100 '```json' ".claude/research/triplecheck/TIMESTAMP.codex.txt" | head -150
````

### Step 4.3: Extract and Parse JSON

For ALL THREE outputs, extract ``json [...] ` ` blocks:

````bash
# Quick extraction with grep (works for most cases)
grep -Pzo '```json\s*\[[\s\S]*?\]\s*```' output.txt
````

### Step 4.4: Display Summary to User

After reading all three files, present:

- Issue count from each AI (even if JSON was empty, note any prose findings)
- Severity breakdown: CRITICAL/HIGH/MEDIUM/LOW
- **Consensus analysis:** UNANIMOUS / CONSENSUS / SINGLE
- Key differences in analysis

---

## Phase 5: Synthesis & Unified Report with Consensus Analysis

After displaying results to the console:

1. Extract the JSON issue arrays from each output (Gemini, Codex, Droid).
2. Normalize and deduplicate (same file+title → single issue).
3. **Consensus Analysis** - categorize each issue by confidence level:
   - **UNANIMOUS (3/3):** All three AIs flagged → Highest confidence (fix first)
   - **CONSENSUS (2/3):** Two AIs flagged → Good confidence (fix second)
   - **SINGLE (1/3):** One AI only → Review with user before fixing

   **Note:** Consensus indicates confidence, NOT severity. Sort by: Confidence → Severity.

4. Sort by: Consensus level → Severity → File → Line.
5. Write a single markdown report.

**Report Template:**

```markdown
## /triplecheck - Triple-AI Verification Report

**Timestamp:** [YYYY-MM-DD HH:MM:SS]
**Scope:** [N files from git diff]

---

### Consensus Analysis

**UNANIMOUS (3/3) - Highest Confidence:**

- [HIGH] Race condition (api/users.ts:78) — sources: gemini, codex, droid
- [MEDIUM] Missing null check (utils.ts:23) — sources: gemini, codex, droid

**CONSENSUS (2/3) - Good Confidence:**

- [CRITICAL] SQL injection risk (db/query.ts:45) — sources: codex, droid
- [LOW] Unused import (auth/login.ts:3) — sources: gemini, codex

**SINGLE (1/3) - Review Required:**

- [HIGH] Potential memory leak (Dashboard.tsx:12) — source: droid

### Summary

| Consensus Level | Count |
| --------------- | ----- |
| UNANIMOUS (3/3) | 1     |
| CONSENSUS (2/3) | 2     |
| SINGLE (1/3)    | 1     |
| **Total**       | **4** |
```

Save report to: `.claude/research/triplecheck/<timestamp>.md`

### Concrete synthesis script

````bash
python3 - "$TS" \
  ".claude/research/triplecheck/$TS.gemini.txt" \
  ".claude/research/triplecheck/$TS.codex.txt" \
  ".claude/research/triplecheck/$TS.droid.txt" \
  ".claude/research/triplecheck/$TS.diff" <<'PY'
import json, os, re, sys
from datetime import datetime

out_dir = '.claude/research/triplecheck'
ts = sys.argv[1] if len(sys.argv) > 1 else datetime.now().strftime('%Y-%m-%d_%H%M%S')
gem_out = sys.argv[2] if len(sys.argv) > 2 else ''
codex_out = sys.argv[3] if len(sys.argv) > 3 else ''
droid_out = sys.argv[4] if len(sys.argv) > 4 else ''
diff_file = sys.argv[5] if len(sys.argv) > 5 else ''

def read(p):
    if not p or not os.path.exists(p): return ''
    return open(p, 'r', encoding='utf-8', errors='replace').read()

def extract_json_array(text):
    for m in re.finditer(r"```json\s*(\[.*?\])\s*```", text, flags=re.S|re.I):
        try:
            val = json.loads(m.group(1))
            if isinstance(val, list): return val
        except: pass
    return []

def norm_sev(s):
    s = (s or '').strip().upper()
    return s if s in {'CRITICAL','HIGH','MEDIUM','LOW'} else 'LOW'

def normalize_title(t):
    # Normalize title for better deduplication across AIs
    t = (t or '').strip().lower()
    # Remove common prefixes/suffixes that vary between AIs
    t = re.sub(r'^(missing|add|fix|consider|should|could|need to)\s+', '', t)
    t = re.sub(r'\s+(missing|needed|required)$', '', t)
    t = re.sub(r'\s+', ' ', t)
    return t

def key(issue):
    # Use file + line bucket + normalized title for robust deduplication
    line = issue.get('line', '')
    try:
        line_bucket = (int(line) // 5) * 5  # Group nearby lines
    except (ValueError, TypeError):
        line_bucket = 0
    return (
        issue.get('file','').strip().lower(),
        line_bucket,
        normalize_title(issue.get('title',''))
    )

gem_text = read(gem_out)
codex_text = read(codex_out)
droid_text = read(droid_out)

gem_issues = extract_json_array(gem_text)
codex_issues = extract_json_array(codex_text)
droid_issues = extract_json_array(droid_text)

merged = {}
for src, issues in [('gemini', gem_issues), ('codex', codex_issues), ('droid', droid_issues)]:
    for it in issues or []:
        if not isinstance(it, dict): continue
        it = dict(it)
        it['severity'] = norm_sev(it.get('severity'))
        it.setdefault('title', 'Untitled')
        it.setdefault('details', '')
        it.setdefault('file', '')
        it.setdefault('line', '')
        it.setdefault('recommendation', '')
        k = key(it)
        if k in merged:
            order = {'CRITICAL':0,'HIGH':1,'MEDIUM':2,'LOW':3}
            if order[it['severity']] < order[merged[k]['severity']]:
                merged[k]['severity'] = it['severity']
            merged[k]['sources'].add(src)
        else:
            it['sources'] = {src}
            merged[k] = it

# Consensus analysis
unanimous, consensus, single = [], [], []
for item in merged.values():
    cnt = len(item.get('sources', set()))
    if cnt == 3: unanimous.append(item)
    elif cnt == 2: consensus.append(item)
    else: single.append(item)

order = {'CRITICAL':0,'HIGH':1,'MEDIUM':2,'LOW':3}
sort_key = lambda x: (order.get(x['severity'], 9), x.get('file',''))
unanimous.sort(key=sort_key)
consensus.sort(key=sort_key)
single.sort(key=sort_key)

items = unanimous + consensus + single
counts = {k:0 for k in ['CRITICAL','HIGH','MEDIUM','LOW']}
for it in items: counts[it['severity']] += 1

os.makedirs(out_dir, exist_ok=True)
report_path = os.path.join(out_dir, f"{ts}.md")

def render(issues, label):
    if not issues: return f"**{label}:** None\n\n"
    out = f"**{label}:**\n\n"
    for it in issues:
        srcs = ', '.join(sorted(it.get('sources', [])))
        loc = f"{it.get('file','')}:{it.get('line','')}".strip(':')
        out += f"- **[{it['severity']}]** {it.get('title','')} ({loc}) — sources: {srcs}\n"
        if it.get('recommendation'): out += f"  - **Fix:** {it['recommendation']}\n"
    return out + "\n"

with open(report_path, 'w', encoding='utf-8') as f:
    f.write(f"## /triplecheck - Triple-AI Verification Report\n\n")
    f.write(f"**Timestamp:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    if diff_file: f.write(f"**Diff:** `{diff_file}`\n")
    f.write("\n---\n\n### Consensus Analysis\n\n")
    f.write(render(unanimous, "UNANIMOUS (3/3) - All AIs Agree"))
    f.write(render(consensus, "CONSENSUS (2/3) - Two AIs Agree"))
    f.write(render(single, "SINGLE (1/3) - One AI Only"))
    f.write("### Summary\n\n| Consensus | Count |\n|---|---:|\n")
    f.write(f"| UNANIMOUS (3/3) | {len(unanimous)} |\n")
    f.write(f"| CONSENSUS (2/3) | {len(consensus)} |\n")
    f.write(f"| SINGLE (1/3) | {len(single)} |\n")
    f.write(f"| **Total** | **{len(items)}** |\n\n")
    f.write("| Severity | Count |\n|---|---:|\n")
    for sev in ['CRITICAL','HIGH','MEDIUM','LOW']:
        f.write(f"| {sev} | {counts[sev]} |\n")
    f.write("\n---\n\n### Raw Outputs\n\n")
    for name, txt in [('Gemini', gem_text), ('Codex', codex_text), ('Droid', droid_text)]:
        f.write(f"#### {name}\n\n```\n{txt or 'No output'}\n```\n\n")

print(f"Saved: {report_path}")
PY
````

---

## Phase 5.5: Interactive Issue Selection (MANDATORY - CANNOT BE SKIPPED)

**STOP HERE. This phase is NON-NEGOTIABLE.**

You MUST use the `AskUserQuestion` tool. NOT plain text.

```typescript
AskUserQuestion({
  questions: [
    {
      question: "How would you like to handle the identified issues?",
      header: "Fix action",
      multiSelect: false,
      options: [
        {
          label: "Fix high-confidence issues (Recommended)",
          description: "Auto-fix UNANIMOUS + CONSENSUS, review SINGLE",
        },
        {
          label: "Fix UNANIMOUS only",
          description:
            "Only fix issues all 3 AIs agree on (highest confidence)",
        },
        {
          label: "Fix by severity",
          description: "Fix CRITICAL/HIGH regardless of consensus, skip rest",
        },
        {
          label: "Let me choose",
          description: "I'll review and select specific issues",
        },
        { label: "Skip fixing entirely", description: "Save report only" },
      ],
    },
  ],
});
```

---

## Phase 6: Fix Selected Issues

Fix issues based on user selection, ordered by **confidence then severity**:

1. **UNANIMOUS (3/3)** → Fix first (highest confidence)
   - Within UNANIMOUS: CRITICAL → HIGH → MEDIUM → LOW
2. **CONSENSUS (2/3)** → Fix second (good confidence)
   - Within CONSENSUS: CRITICAL → HIGH → MEDIUM → LOW
3. **SINGLE (1/3)** → Confirm with user before each fix
   - Even CRITICAL single-source issues need user approval (lower confidence)

For each issue:

1. Open the relevant code (prefer Serena for semantic edits)
2. Apply the smallest safe change
3. Rerun validators after each tier
4. Append a "Fix Log" section to the report

---

## Error Handling (STRICT - NO FALLBACKS TO MANUAL REVIEW)

### Partial Failure (1 CLI fails)

- **Action:** Continue with remaining CLI(s)
- **Report:** Note which CLI failed (show tail of .raw.txt file for debugging)
- **DO NOT:** Substitute Claude's own analysis

**Example:**

```
⚠️ GEMINI FAILED: .raw.txt is 0 bytes after timeout
Raw file tail: [nothing to show - file empty]
→ Continuing with Codex + Droid only
```

### Complete Failure (All CLIs fail)

- **Action:** STOP completely
- **Report:** Show tail of all .raw.txt files for debugging
- **DO NOT:** Perform manual review

**Example:**

```
❌ ALL CLIs FAILED
- Gemini: 0 bytes (timeout)
- Codex: 0 bytes (timeout)
- Droid: 0 bytes (timeout)
Cannot proceed with triplecheck. Please verify:
1. CLIs are installed and authenticated
2. Network connectivity
3. API quota not exceeded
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

---

## Usage Examples

```bash
/triplecheck                     # Auto-detect from git changes
/triplecheck src/auth/login.ts   # Specific files
/triplecheck "analyze performance bottlenecks"  # Custom prompt to all 3 AIs
```

---

## FINAL ENFORCEMENT

**BEFORE finishing after /triplecheck analysis:**

1. **STOP**: Do not write a conclusion yet.
2. **CHECK**: Have you used `AskUserQuestion` tool?
3. **ASK**: If NO → use AskUserQuestion NOW

```typescript
AskUserQuestion({
  questions: [
    {
      question:
        "How would you like to handle the findings from this triple-check?",
      header: "Action",
      multiSelect: false,
      options: [
        {
          label: "Fix high-confidence issues (Recommended)",
          description: "Auto-fix UNANIMOUS + CONSENSUS, review SINGLE",
        },
        {
          label: "Fix by severity",
          description: "Fix CRITICAL/HIGH regardless of consensus",
        },
        {
          label: "Let me review first",
          description: "Show details before changes",
        },
        { label: "Save report only", description: "Don't fix anything" },
      ],
    },
  ],
});
```

**If you reached this section and haven't used AskUserQuestion yet → USE IT NOW.**
