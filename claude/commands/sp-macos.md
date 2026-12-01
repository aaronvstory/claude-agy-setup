---
name: sp-macos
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
    SlashCommand,
    MCPSearch,
    mcp__sequential-thinking,
    mcp__serena,
    mcp__desktop-commander,
    mcp__memory,
    mcp__brave-search,
    mcp__github,
    mcp__perplexity,
    mcp__playwright,
    mcp__puppeteer,
    mcp__exa-search,
  ]
description: "SuperPower command - Intelligent orchestration of ALL agents, MCPs, and automatic cleanups (macOS)"
---

> macOS note: This file is the macOS-friendly variant. Any Windows-only examples (e.g., `C:\...`, `F:\...`, `powershell`, or `pwd -W`) have been removed or replaced with portable equivalents. Use POSIX paths like `/Users/<you>/...`.

name: sp-macos

# 🚀 before u start and after u finish, ask yourself:

Before I review this, I want you to critique your own work. Where did you make assumptions or overlook important details? Be brutally honest.

revise your original output based on your critique. Eliminate weak assumptions, fill in the missing details, and ensure the result withstands a deeper level of scrutiny. Think like an expert reviewing their own work.

# 🚀 /sp - SuperPower Command

## ⚠️ A0/TASK SAFETY RULES (NON-NEGOTIABLE)

**NEVER scan `/a0/claude/` recursively** - it contains 200+ projects with node_modules!

**⚠️ CRITICAL: What A0 CAN and CANNOT Access (Windows A0 setups only)**

| Windows Path           | A0 Docker Path | Accessible?       |
| ---------------------- | -------------- | ----------------- |
| `C:\claude\*`          | `/a0/claude/*` | ✅ YES            |
| `F:\claude\*`          | `/a0/claude/*` | ✅ YES (junction) |
| `~/.claude/*`          | ❌ NOT MOUNTED | ❌ NO             |
| `C:\Users\*\.claude\*` | ❌ NOT MOUNTED | ❌ NO             |


> On macOS, you typically work directly in your local repo path (e.g., `/Users/<you>/code/<repo>`). If you are not using the Windows A0 Docker mount, ignore the `/a0/...` mapping table.

When delegating to A0 or launching Task agents:

- Specify EXACT project path (e.g., `/a0/claude/<project-name>/`)
- Use `project=` parameter to isolate A0 context
- NEVER use Task/Explore agents with broad paths like `/a0/claude/`
- Limit searches to the specific project directory
- **A0 CANNOT access `~/.claude` or user home directories!**

---
name: sp-macos

## 🚨 A0 Project Activation (DO THIS FIRST)

**Before ANY A0 task, verify the correct project exists and is active:**

```python
# Step 1: Check if project activates
mcp__agent-zero__send_message(
    message="What project is active for this chat? Reply with just the project name or 'none'.",
    persistent_chat=true,
    project="<folder-name>"
)

# Step 2: If "none" - project doesn't exist, CREATE IT:
mcp__agent-zero__send_message(
    message="""Create a new project named '<folder-name>' with:
- Title: <Human readable name>
- Instructions: Working directory is /a0/claude/<folder-name>

Use file system tools to create it at /a0/usr/projects/<folder-name>/""",
    persistent_chat=true
)

# Step 3: NOW send actual task with project=
```

**Key:** `project=` only ACTIVATES existing projects. A0 must CREATE non-existent projects first!

---
name: sp-macos

## 🔴 MANDATORY SERENA USAGE RULES

**CRITICAL**: For ANY code-related task, you MUST:

1. **ALWAYS** use `mcp__serena__get_symbols_overview` before reading code files
2. **ALWAYS** use `mcp__serena__search_for_pattern` instead of Grep for code search
3. **ALWAYS** use `mcp__serena__find_symbol` to locate functions/classes/methods
4. **ALWAYS** use `mcp__serena__find_referencing_symbols` to track usage
5. **ALWAYS** use `mcp__serena__replace_symbol_body` for code modifications
6. **NEVER** use Read tool for code files - use `mcp__serena__read_file` instead
7. **NEVER** use Edit tool for code - use Serena's semantic editing tools

**When /sp detects ANY of these keywords, Serena is MANDATORY:**

- "code", "function", "class", "method", "variable", "import", "export"
- "bug", "error", "fix", "refactor", "optimize", "analyze"
- "component", "API", "database", "query", "schema"
- File extensions: .js, .ts, .tsx, .py, .go, .rs, .java, .cpp, .cs

**Serena Dashboard**: http://127.0.0.1:24282/dashboard/index.html (show this link when using Serena)

### ⚡ Why Serena is MANDATORY (Efficiency Comparison)

**WITHOUT Serena (SLOW & WASTEFUL):**

```javascript
// ❌ Read entire file (wastes tokens)
Read("src/auth/login.ts") // 500+ lines, 10K+ tokens

// ❌ Grep for pattern (text-only, no semantic understanding)
Grep("loginUser") // Returns text snippets, no structure

// ❌ Edit blind (can break code, no cross-references)
Edit("src/auth/login.ts", old, new) // Might break callers
```

**Result**: 10K+ tokens used, no semantic understanding, risky edits

**WITH Serena (FAST & SMART):**

```javascript
// ✅ Get only the symbol overview (50-100 tokens)
mcp__serena__get_symbols_overview("src/auth/login.ts")

// ✅ Find exact symbol with semantic understanding
mcp__serena__find_symbol("loginUser", include_body: true) // Returns just that function

// ✅ Track all references before editing
mcp__serena__find_referencing_symbols("loginUser") // Shows all callers

// ✅ Safe semantic edit
mcp__serena__replace_symbol_body("loginUser", newCode) // Updates symbol cleanly
```

**Result**: ~500 tokens used (95% reduction), semantic understanding, safe edits

## 🧠 Deep Think Boot Sequence

1. **Start with structured reasoning** – launch `mcp__sequential-thinking__sequentialthinking` with a minimum of 6 planned thoughts (increase as needed) to map scope, risks, and desired artifacts before touching files.
2. **Bind Serena immediately** – call `mcp__serena__activate_project` (or confirm active project) and pull `mcp__serena__get_current_config` so every subsequent code touch uses semantic workflows (overview → find_symbol → find_referencing_symbols → replace_symbol_body).
3. **Fan out the expert cohort** – use the Task tool to spawn `frontend-expert`, `backend-expert`, `testing-expert`, `devops-expert`, `research-expert`, `memory-expert`, and `workspace-organizer` in parallel; each expert must persist findings under `.claude/research/`.
4. **Prime the full MCP mesh** – activate Context7 for framework intelligence, Shadcn-UI for UI scaffolding, Desktop Commander for workspace scans/cleanup, Memory for knowledge graph updates, GitHub for VCS actions, and Brave/Perplexity/Exa for external research (all in parallel to minimize latency).
5. **Establish guardrails** – ensure Desktop Commander runs reserved-file cleanup checks, Memory records key decisions, and Serena Diff/validation steps are lined up before edits are applied.

---
name: sp-macos

## 🤖 AI Tool Orchestration (Critical Distinction)

| AI Tool             | Type                       | When to Use                                                | How                                                          |
| ------------------- | -------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------ |
| **Agent Zero (A0)** | Collaborative Live Partner | Heavy lifting, parallel work, code execution, web browsing | `mcp__agent-zero__send_message()` - interactive, poll status |
| **Gemini CLI**      | One-Shot Reviewer          | Quick best practices, current standards check              | `gemini "question" --yolo` - fire and get answer             |
| **Codex CLI**       | One-Shot Reasoner          | Deep logic analysis, architecture review                   | `codex exec "task"` - single deep analysis                   |

### A0 is UNIQUE - Collaborative Live Partner

Unlike Gemini/Codex (one-shot Q&A), A0 is for **ongoing collaboration**:

```python
# 1. Send task with working directory context
mcp__agent-zero__send_message(
    message="""Working directory: /a0/claude/<project-name>

    <your task here>""",
    persistent_chat=true,
    project="project-name"  # Isolated memory per project
)

# 2. Continue other work while A0 runs
# ... do Gemini check, file edits, etc ...

# 3. Poll A0 status
python3 /path/to/a0-claude-bridge/a0_status.py <context_id>
# Output: Items:95 Active:🔄 Yes - terminal [4] Installing...

# 4. Interactive follow-up when ready
mcp__agent-zero__send_message(
    message="How did it go? What did you find?",
    chat_id="<previous-context-id>"  # Continue conversation
)
```

### A0 Polling/Heartbeat (for parallel work)

```bash
# Quick alive check
python3 /path/to/a0-claude-bridge/a0_heartbeat.py
# {"alive": true, "contexts": 5}

# Status of specific task
python C:/claude/a0-claude-bridge/a0_status.py <ctx_id>
# Items:95 Active:🔄 Yes - what A0 is doing

# Wait for completion (blocking)
python3 /path/to/a0-claude-bridge/a0_wait.py <ctx_id> --response
```

**Key status fields:**

- `progress_active` - bool, is A0 still working?
- `progress` - string, what's it doing?
- `total_items` - int, increases as A0 works

---
name: sp-macos

## Overview

The `/sp` command is your MASTER CONTROL for intelligent orchestration of the entire Claude Code ecosystem. With access to **129 tools across 11 MCP servers**, it automatically coordinates all 7 research experts, activates relevant MCPs, performs cleanups, and delivers optimal solutions.

### Available MCP Tools (129 Total)

- **Serena**: 26 semantic code intelligence tools
- **Desktop Commander**: 24 file system & process tools
- **chrome-devtools**: browser automation & testing tools
- **Memory**: 9 knowledge graph tools
- **Exa Search**: 2 deep web research tools
- **Perplexity**: 1 quick search tool
- **Sequential Thinking**: 1 complex analysis tool
- **Base Tools**: 10 core Claude Code tools

## Syntax

```
/sp [task/question/command]
```

## 🧠 Intelligent Orchestration Flow

### Phase 1: Analysis & Planning (0-5 seconds)

1. **Sequential Thinking** → `mcp__sequential-thinking__sequentialthinking` for deep analysis
2. **Serena Check** → If ANY code keyword detected, IMMEDIATELY use Serena tools
3. **Context Detection** → Identify task domains using all available MCPs
4. **Agent Selection** → Spawn relevant experts via `Task` tool
5. **MCP Activation** → Proactively enable ALL needed servers (no permission needed)
6. **Workspace Scan** → `mcp__desktop-commander__list_directory` for cleanup check

### 🎯 Mandatory Serena Workflow Examples

**Example 1: "Fix bug in authentication"**

```javascript
// STEP 1: Find the code
await mcp__serena__search_for_pattern({
  substring_pattern: "authentication|auth",
  restrict_search_to_code_files: true,
});

// STEP 2: Get symbol overview
await mcp__serena__get_symbols_overview({
  relative_path: "auth/login.ts",
});

// STEP 3: Find specific function
await mcp__serena__find_symbol({
  name_path: "loginUser",
  include_body: true,
});

// STEP 4: Find all usages
await mcp__serena__find_referencing_symbols({
  name_path: "loginUser",
  relative_path: "auth/login.ts",
});

// STEP 5: Apply fix
await mcp__serena__replace_symbol_body({
  name_path: "loginUser",
  relative_path: "auth/login.ts",
  body: "// fixed code here",
});
```

**Example 2: "Analyze codebase structure"**

```javascript
// STEP 1: List project files
await mcp__serena__list_dir({
  relative_path: ".",
  recursive: true,
});

// STEP 2: Get overview of main files
await mcp__serena__get_symbols_overview({
  relative_path: "src/index.ts",
});

// STEP 3: Search for patterns
await mcp__serena__search_for_pattern({
  substring_pattern: "export.*class|export.*function",
  restrict_search_to_code_files: true,
});
```

### Phase 2: Research & Coordination (5-30 seconds)

1. **Delegate Heavy Work to A0** (if applicable):

   ```python
   # For tasks involving: large codebase analysis, web research, code execution, data processing
   mcp__agent-zero__send_message(
       message="""Working directory: /a0/claude/<project>

       <task description>

       Save findings to /a0/claude/<project>/docs/FINDINGS.md""",
       persistent_chat=true,
       project="<project>"
   )
   # Continue with other experts while A0 works...
   ```

2. **Spawn Research Experts** (Parallel):
   - `1-problem-solver-specialist` → Complex debugging, mysterious errors, integration issues
   - `frontend-expert` → UI/UX patterns
   - `backend-expert` → API/DB design
   - `testing-expert` → Test strategies
   - `devops-expert` → Deployment plans
   - `research-expert` → External knowledge
   - `memory-expert` → Context preservation
   - `workspace-organizer` → File cleanup

3. **MCP Integration** (Automatic):
   - **Serena** → AUTO-ACTIVATED for code tasks (runs silently)
     - If project has code: `mcp__serena__activate_project` runs first
     - Dashboard: http://127.0.0.1:24282/dashboard/index.html
     - All code operations use `mcp__serena__*` tools
   - **Ref MCP** → Framework docs
   - **Exa/Perplexity** → Web research
   - **Chrome-Devtools** → UI testing
   - **Supabase** → Database operations
   - **Shadcn-UI** → Component library

### Phase 3: Implementation (30+ seconds)

1. **Consolidate Research** → Merge expert findings
2. **Generate Solution** → Create implementation plan
3. **Execute Changes** → Apply modifications
4. **Validate Results** → Test and verify
5. **Clean Workspace** → Archive temporary files

## 🎯 Auto-Detection Triggers

### Heavy Lifting → Delegate to A0:

- **Keywords**: "run tests", "execute", "build", "browse", "scrape", "analyze entire", "process data"
- A0 can ACTUALLY RUN code (tests, builds, scripts) - Claude cannot
- A0 can browse the web with full browser
- A0 has 1M-2M context window for large codebase analysis
- **Pattern**: Send to A0 → Continue other work → Poll status → Fetch results

### Debugging & Problem-Solving → Activates:

- `1-problem-solver-specialist` for complex/mysterious issues
- `mcp__agent-zero__send_message` for executing debug scripts
- `mcp__sequential-thinking__*` for structured analysis
- `mcp__perplexity__*` / `mcp__exa-search__*` / `mcp__brave-search__*` (agent chooses best for situation)
- `mcp__github__*` for GitHub issues mining
- `mcp__serena__*` for code tracing
- **Keywords**: "bug", "error", "crash", "mysterious", "intermittent", "integration issue", "not working", "performance degradation"

### Code Tasks → Activates:

- `mcp__serena__*` for semantic analysis
- `frontend-expert` for UI components
- `backend-expert` for API design
- `testing-expert` for test coverage
- Dashboard: http://127.0.0.1:24282/dashboard/index.html

### Research Tasks → Activates:

- `mcp__exa-search__*` for deep research
- `mcp__perplexity__*` for current info
- `mcp__brave-search__*` for web search
- `research-expert` for synthesis

### File Operations → Activates:

- `mcp__desktop-commander__*` for file ops
- `mcp__filesystem__*` for directory trees
- `workspace-organizer` for cleanup
- Auto-removal of Windows reserved files

### UI Development → Activates:

- `mcp__shadcn-ui__*` for components
- `frontend-expert` for accessibility

## 📋 Automatic Workflows

### For "Debug X" / "Investigate X" / "Why is X happening" requests:

1. Structured analysis (sequential-thinking MCP)
2. Multi-source research (1-problem-solver-specialist intelligently uses: GitHub, Perplexity/Exa, Brave, Context7)
3. Code tracing (Serena MCP for symbol analysis)
4. Root cause identification (problem-solver with evidence synthesis across sources)
5. Solution validation (testing-expert)
6. Save findings to `.claude/research/problem-solver/`

**Note**: Agent uses Perplexity OR Exa (or both) based on what provides best results for the specific problem type.

### For "Build X" requests:

1. Research best practices (research-expert)
2. Design architecture (backend/frontend experts)
3. Plan testing strategy (testing-expert)
4. Create implementation (parent agent)
5. Clean workspace (workspace-organizer)

### For "Fix X" requests:

1. Analyze problem (sequential-thinking)
2. Search codebase (Serena MCP)
3. Research solutions:
   - Simple fixes: Direct Context7 lookup
   - Complex/mysterious issues: 1-problem-solver-specialist (uses Context7, Perplexity, Exa, GitHub, Brave)
4. Apply fixes (parent agent)
5. Validate changes (testing-expert)

### For "Optimize X" requests:

1. Profile current state (Playwright)
2. Research optimizations (research-expert)
3. Plan improvements (relevant experts)
4. Implement changes (parent agent)
5. Measure results (testing-expert)

## 🔄 Research File Management

All experts save detailed research to:

```
.claude/
├── research/
│   ├── problem-solver/    # Debug investigations, root cause analysis
│   ├── code-explorer/     # Feature flow analysis (from earlier updates)
│   ├── architecture/      # Architecture blueprints (from earlier updates)
│   ├── frontend/          # UI/UX research
│   ├── backend/           # API/DB research
│   ├── testing/           # Test strategies
│   ├── devops/            # Deployment plans
│   ├── external/          # Web research
│   └── memory/            # Context graphs
└── tasks/                # Session contexts
```

## ⚡ Performance Optimizations

- **Parallel Expert Spawning**: All experts work simultaneously
- **Token Efficiency**: 87% reduction via file-based research
- **Smart Caching**: Reuses recent research when applicable
- **Cleanup Integration**: Removes temp files automatically
- **MCP Coordination**: Prevents duplicate API calls

## 🛡️ Safety Features

- **Never kills node.exe globally** - Only PID-specific
- **Preserves critical files** - CLAUDE.md, package.json
- **Creates backups** - Before major operations
- **Windows compatibility** - Handles reserved files
- **Validation steps** - Tests before deployment

## 📊 Example Usage

### Simple Request:

```
/sp create a dashboard with real-time updates
```

**Orchestrates:**

- frontend-expert → Component research
- backend-expert → WebSocket design
- testing-expert → E2E test plan
- Shadcn-UI MCP → Component selection
- Ref MCP → React patterns
- Creates implementation with all findings

### Complex Request:

```
/sp refactor authentication system for better security
```

**Orchestrates:**

- Sequential thinking → Security analysis
- Serena MCP → Current auth code analysis
- backend-expert → Security patterns
- research-expert → Latest auth standards
- testing-expert → Security test coverage
- devops-expert → Deployment security
- Implements comprehensive security upgrade

## 🎨 Visual Feedback

During execution, you'll see:

```
🔍 Analyzing request...
🧠 Spawning experts: [frontend, backend, testing]
🔌 Activating MCPs: [serena, context7, shadcn-ui]
📚 Research in progress...
💾 Saving to .claude/research/
🔨 Implementing solution...
✅ Complete! Research saved, solution implemented.
```

## 🚦 Status Indicators

- ⏳ **Thinking** - Sequential analysis active
- 🔬 **Researching** - Experts gathering information
- 💡 **Planning** - Consolidating findings
- ⚙️ **Implementing** - Applying changes
- ✅ **Complete** - Task finished successfully

## 🔴 Automatic Serena Integration

When `/sp` detects code-related tasks, it automatically:

1. Activates Serena silently if not already running
2. Uses `mcp__serena__activate_project` to bind to current project
3. Employs semantic tools for all code operations
4. Shows dashboard link when performing code analysis
5. No manual `/serena` command needed - fully automatic!

## Related Commands

- `/serena` - Manual Serena activation (optional, /sp handles it)
- `/analyze` - Deep code analysis
- `/test` - Comprehensive testing
- `/clean` - Workspace cleanup only

## 💪 Full MCP Arsenal

`/sp` has **UNRESTRICTED ACCESS** to all tools:

### Code Analysis & Modification

✅ All 26 Serena tools (`mcp__serena__*`)
✅ All 24 Desktop Commander tools (`mcp__desktop-commander__*`)
✅ Sequential thinking for complex analysis

### Research & Information Gathering

✅ Exa deep research (`mcp__exa-search__*`)
✅ Perplexity quick search (`mcp__perplexity__*`)
✅ Brave web & local search (`mcp__brave-search__*`)

### Testing & Validation

✅ All 21 Playwright tools (`mcp__playwright__*`)
✅ All 7 Puppeteer tools (`mcp__puppeteer__*`)
✅ Browser automation, screenshots, E2E testing

### Knowledge Management

✅ All 9 Memory tools (`mcp__memory__*`)
✅ Entity graphs, relations, observations

## Benefits

- 🧠 **Intelligent** - Auto-activates optimal tool combinations
- ⚡ **Fast** - Parallel processing across all MCPs
- 📚 **Comprehensive** - 129 tools at your disposal
- 💾 **Efficient** - 87% token reduction via research files
- 🔄 **Automatic** - Zero manual MCP coordination
- 🔓 **Unrestricted** - No permission prompts, instant execution

Use `/sp` for ANY task - it intelligently orchestrates everything!

# 🚀 before u start and after u finish, ask yourself:

Before I review this, I want you to critique your own work. Where did you make assumptions or overlook important details? Be brutally honest.

revise your original output based on your critique. Eliminate weak assumptions, fill in the missing details, and ensure the result withstands a deeper level of scrutiny. Think like an expert reviewing their own work.
