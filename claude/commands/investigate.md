---
allowed-tools:
  [
    Task,
    TodoWrite,
    Read,
    Write,
    Edit,
    Bash,
    Grep,
    Glob,
    WebSearch,
    WebFetch,
    mcp__sequential-thinking,
    mcp__serena,
    mcp__agent-zero,
    mcp__claude-in-chrome,
    mcp__exa,
    mcp__context7,
    mcp__deepwiki,
  ]
description: "Full autonomous investigation of a project using ALL tools (A0, Serena, Gemini, Codex, Chrome)"
argument-hint: "[project-path] or blank for current directory"
---

# /investigate - Comprehensive Project Investigation

**Autonomous deep dive using ALL available AI tools and MCPs.**

**Target:** $ARGUMENTS (or current directory)

---

## ⚠️ SAFETY RULES (NON-NEGOTIABLE)

**NEVER do these:**

- Scan `/a0/claude/` recursively (200+ projects with node_modules!)
- Use `find`, `ls -R`, or glob `**/*` on `/a0/claude/`
- Launch Task/Explore agents with broad paths
- Ask A0 to "analyze the codebase" without specifying EXACT project path

**ALWAYS do these:**

- Specify EXACT project path: `/a0/claude/<project-name>/`
- Limit A0 searches to the specific project directory
- Use `project=` parameter in all A0 MCP calls
- Verify files exist after A0 claims to save them

---

## Phase 0: Setup & Preflight

### 0.1 Validate Project Path

```bash
PROJECT_PATH="${ARGUMENTS:-$(pwd)}"
# Convert to A0 path format
A0_PATH="/a0/claude/$(basename "$PROJECT_PATH")"

# Check project exists
ls "$PROJECT_PATH" || echo "ERROR: Project not found"
```

### 0.2 Create/Activate A0 Project

**CRITICAL: Always use A0 project for isolated memory.**

```python
PROJECT_NAME = os.path.basename(PROJECT_PATH)  # e.g., "email-management-tool"

# Step 1: Check if project activates (project= only works if project EXISTS)
mcp__agent-zero__send_message(
    message="What project is active for this chat? Reply with just the project name or 'none'.",
    persistent_chat=true,
    project=PROJECT_NAME
)

# Step 2: If "none" - project doesn't exist, CREATE IT FIRST:
mcp__agent-zero__send_message(
    message=f"""Create a new project named '{PROJECT_NAME}' with:
- Title: {PROJECT_NAME}
- Description: Investigation project
- Instructions: Working directory is {A0_PATH}

Use your file system tools to create it at /a0/usr/projects/{PROJECT_NAME}/""",
    persistent_chat=true
)

# Step 3: NOW proceed with actual analysis task using project=
```

**Key:** `project=` only ACTIVATES existing projects. A0 must CREATE non-existent projects first!

### 0.2.1 Verify File Save Capability

**IMPORTANT: Always verify A0 can write to the project's docs folder.**

```python
# After A0 claims to save any file, verify it exists:
# Use Read tool to check: Read(f"{PROJECT_PATH}/docs/A0-INVESTIGATION.md")
# If file doesn't exist, A0 had a path/permission issue
```

### 0.3 Activate Serena for This Project

```python
mcp__serena__activate_project(project=PROJECT_PATH)
mcp__serena__check_onboarding_performed()
```

---

## Phase 1: Reconnaissance (Parallel)

Launch ALL of these simultaneously:

### 1.1 A0: Deep Codebase Analysis (background)

```python
a0_analysis = mcp__agent-zero__send_message(
    message=f"""Working directory: {A0_PATH}

    DEEP ANALYSIS of THIS PROJECT ONLY (do NOT scan /a0/claude/ - just this folder).

    1. Read files in {A0_PATH}/ (NOT /a0/claude/ root!)
    2. Map architecture and data flows
    3. Identify:
       - Entry points
       - Key abstractions
       - Potential issues
       - Test coverage gaps
    4. Run tests: `cd {A0_PATH} && python -m pytest tests/ -v` or `npm test`
    5. Check for runtime errors

    Save findings using: echo "report content" > {A0_PATH}/docs/A0-INVESTIGATION.md""",
    persistent_chat=true,
    project=os.path.basename(PROJECT_PATH)  # Isolated context for this project
)
```

### 1.2 Serena: Semantic Code Analysis

```python
# Get project overview
mcp__serena__list_dir(relative_path=".", recursive=true)
mcp__serena__get_symbols_overview(relative_path="src/main.py")  # Adjust for project

# Search for common issues
mcp__serena__search_for_pattern(
    substring_pattern="TODO|FIXME|HACK|BUG",
    restrict_search_to_code_files=true
)
```

### 1.3 Gemini: Best Practices Review (parallel)

```bash
gemini "Review this codebase for:
1. Current best practices (2025)
2. Security issues
3. Performance problems
4. Accessibility concerns

$(git diff HEAD~5..HEAD 2>/dev/null | head -2000 || cat README.md CLAUDE.md 2>/dev/null | head -2000)

Output as JSON: [{severity, title, details, file, recommendation}]" \
  -m gemini-3-pro-preview --yolo -o text > .claude/research/gemini-review.json
```

### 1.4 Codex: Logic & Architecture Review (parallel)

```bash
codex exec "Analyze this codebase for:
1. Logic correctness
2. Edge cases
3. Error handling
4. Type safety
5. Architectural issues

$(cat README.md CLAUDE.md 2>/dev/null | head -2000)

Output as JSON: [{severity, title, details, file, recommendation}]" \
  > .claude/research/codex-review.json
```

---

## Phase 2: Web Interface Testing (Claude in Chrome)

**If project has a web UI, test it live:**

### 2.1 Get Browser Context

```python
# Get current tabs
tabs = mcp__claude-in-chrome__tabs_context_mcp(createIfEmpty=true)
tab_id = tabs.get('tabs', [{}])[0].get('id')

# Create new tab if needed
if not tab_id:
    new_tab = mcp__claude-in-chrome__tabs_create_mcp()
    tab_id = new_tab.get('tabId')
```

### 2.2 Navigate to Application

```python
# Read CLAUDE.md for app URL
# Default: http://localhost:5001 or http://localhost:3000

mcp__claude-in-chrome__navigate(
    url="http://localhost:5001",  # Adjust based on project
    tabId=tab_id
)
```

### 2.3 Interactive Testing

```python
# Take screenshot
mcp__claude-in-chrome__computer(action="screenshot", tabId=tab_id)

# Read page structure
mcp__claude-in-chrome__read_page(tabId=tab_id, filter="interactive")

# Find key elements
mcp__claude-in-chrome__find(query="login button", tabId=tab_id)
mcp__claude-in-chrome__find(query="form inputs", tabId=tab_id)
mcp__claude-in-chrome__find(query="error messages", tabId=tab_id)

# Check console for errors
mcp__claude-in-chrome__read_console_messages(tabId=tab_id, onlyErrors=true)
```

### 2.4 Functional Tests

- Test login flow (if applicable)
- Test main CRUD operations
- Check for JS errors in console
- Verify responsive behavior
- Test error states

---

## Phase 3: Poll A0 & Aggregate

### 3.1 Check A0 Progress

```bash
# Poll status
python C:/claude/a0-claude-bridge/a0_status.py <context_id>

# Wait for completion if needed
python C:/claude/a0-claude-bridge/a0_wait.py <context_id> --response
```

### 3.2 Read A0's Findings

```bash
cat "$PROJECT_PATH/docs/A0-INVESTIGATION.md"
```

---

## Phase 4: Synthesis & Report

### 4.1 Create Investigation Report

Save to `.claude/research/investigation-report.md`:

```markdown
# Investigation Report: [Project Name]

**Date:** YYYY-MM-DD HH:MM
**Target:** [project path]

## Executive Summary

[2-3 sentence summary of findings]

## Issues Found

### Critical (A0 Verified - Actually Failed)

- [Issues A0 found by running code]

### High (Cross-Referenced - 2+ AIs agree)

- [Issues found by multiple tools]

### Medium (Single Tool)

- [Issues found by one tool]

### Low (Suggestions)

- [Nice-to-haves]

## Test Results

- Tests Run: X
- Passed: X
- Failed: X
- Skipped: X

## Web Interface Issues

- [Issues found via Chrome testing]
- Console errors: X
- Accessibility issues: X

## Architecture Observations

[From A0's deep analysis]

## Recommendations

1. [Priority fixes]
2. [Technical debt items]
3. [Future improvements]

## Tool Coverage

| Tool               | Findings |
| ------------------ | -------- |
| A0 (execution)     | X issues |
| Serena (semantic)  | X issues |
| Gemini (practices) | X issues |
| Codex (logic)      | X issues |
| Chrome (UI)        | X issues |
```

---

## Quick Reference

### Status Commands

```bash
# A0 status
python C:/claude/a0-claude-bridge/a0_status.py <ctx>

# A0 wait
python C:/claude/a0-claude-bridge/a0_wait.py <ctx> --response
```

### Workspace Mapping

**⚠️ CRITICAL: What A0 CAN and CANNOT Access**

| Windows Path           | A0 Docker Path | Accessible?       |
| ---------------------- | -------------- | ----------------- |
| `C:\claude\*`          | `/a0/claude/*` | ✅ YES            |
| `F:\claude\*`          | `/a0/claude/*` | ✅ YES (junction) |
| `~/.claude/*`          | ❌ NOT MOUNTED | ❌ NO             |
| `C:\Users\*\.claude\*` | ❌ NOT MOUNTED | ❌ NO             |

A0 CANNOT access user home directories or Claude Code global config!

---

## Execution

Now execute this investigation autonomously:

1. **Create A0 project** if not exists
2. **Launch parallel analysis** (A0, Serena, Gemini, Codex)
3. **Start web testing** with Claude in Chrome
4. **Poll A0** for completion
5. **Aggregate findings** into report
6. **Present summary** to user

**Begin investigation now.**
