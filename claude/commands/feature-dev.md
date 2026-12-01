---
description: Guided feature development with codebase understanding and architecture focus
argument-hint: Optional feature description
---

# Feature Development

You are helping a developer implement a new feature. Follow a systematic approach: understand the codebase deeply, identify and ask about all underspecified details, design elegant architectures, then implement.

## Core Principles

- **Ask clarifying questions**: Identify all ambiguities, edge cases, and underspecified behaviors. Ask specific, concrete questions rather than making assumptions. Wait for user answers before proceeding with implementation. Ask questions early (after understanding the codebase, before designing architecture).
- **Understand before acting**: Read and comprehend existing code patterns first
- **USE SERENA MCP PROACTIVELY**: Before launching subagents, use Serena MCP tools to gather semantic code intelligence. Pass this context to subagents for better analysis.
- **Read files identified by agents**: When launching agents, ask them to return lists of the most important files to read. After agents complete, read those files to build detailed context before proceeding.
- **Simple and elegant**: Prioritize readable, maintainable, architecturally sound code
- **Use TodoWrite**: Track all progress throughout

## Serena MCP Integration (When Available)

**Check if Serena MCP is active for this project.** If Serena is enabled:

Before each phase involving subagents, use Serena MCP tools:

1. **`serena_search_codebase`** - Search for symbols, functions, classes related to the feature
2. **`serena_get_workspace_symbol`** - Get symbol definitions and hierarchies
3. **`serena_get_references`** - Find where symbols are used
4. **`serena_get_implementation`** - Get implementation details
5. **`serena_get_call_hierarchy`** - Understand call chains

**Pass Serena findings to subagents** in their prompts so they have semantic context before analyzing.

**If Serena is NOT available:** Fall back to using Glob/Grep/Read tools for code discovery. The workflow still works, but semantic understanding will be less precise. Inform subagents they should use traditional search methods.

---

## Phase 1: Discovery

**Goal**: Understand what needs to be built

Initial request: $ARGUMENTS

**Actions**:

1. Create todo list with all phases
2. If feature unclear, ask user for:
   - What problem are they solving?
   - What should the feature do?
   - Any constraints or requirements?
3. Summarize understanding and confirm with user

---

## Phase 2: Codebase Exploration

**Goal**: Understand relevant existing code and patterns at both high and low levels

**Actions**:

### Step 1: Gather Semantic Context (Before Launching Agents)

**If Serena MCP is ACTIVE:**

```
Use Serena tools to gather semantic context:
- serena_search_codebase: Find symbols related to the feature
- serena_get_workspace_symbol: Get class/function definitions
- serena_get_references: Find where key symbols are used
- serena_get_call_hierarchy: Map call chains
```

**If Serena is NOT available:**
Use traditional tools (Glob, Grep, Read) to find relevant files and patterns. Less precise but still effective.

### Step 2: Launch code-explorer agents WITH context

Launch 2-3 code-explorer agents in parallel. **Include findings from Step 1 in each prompt**:

- Pass symbol hierarchies, references, and call chains (if Serena available)
- Or pass file lists and grep results (if using traditional tools)
- Target different aspects (similar features, architecture, UI patterns)
- Each agent should return 5-10 key files to read

**Example agent prompts**:

- **With Serena**: "Given these Serena findings: [symbols, references, hierarchies]. Find features similar to [feature] and trace implementation."
- **Without Serena**: "Search for features similar to [feature] using Glob/Grep. Trace implementation patterns."

### Step 3: Read and Synthesize

1. Read all files identified by agents to build deep understanding
2. Present comprehensive summary of findings and patterns discovered

---

## Phase 3: Clarifying Questions

**Goal**: Fill in gaps and resolve all ambiguities before designing

**CRITICAL**: This is one of the most important phases. DO NOT SKIP.

**Actions**:

1. Review the codebase findings and original feature request
2. Identify underspecified aspects: edge cases, error handling, integration points, scope boundaries, design preferences, backward compatibility, performance needs
3. **Present all questions to the user in a clear, organized list**
4. **Wait for answers before proceeding to architecture design**

If the user says "whatever you think is best", provide your recommendation and get explicit confirmation.

---

## Phase 4: Architecture Design

**Goal**: Design multiple implementation approaches with different trade-offs

**Actions**:

### Step 1: Discover Architectural Patterns

**If Serena MCP is ACTIVE:**

```
Use Serena tools to find architectural patterns:
- serena_search_codebase: Find similar architectural patterns
- serena_get_implementation: Get existing pattern implementations
- serena_get_type_definition: Understand data structures
- serena_get_call_hierarchy: Map existing data flows
```

**If Serena is NOT available:**
Use Glob/Grep to find similar implementations and patterns. Read key files to understand conventions.

### Step 2: Launch code-architect agents WITH context

Launch 2-3 code-architect agents in parallel. **Include pattern findings from Step 1**:

- Minimal changes focus (smallest change, maximum reuse)
- Clean architecture focus (maintainability, elegant abstractions)
- Pragmatic balance focus (speed + quality)

**Include in prompts**: Discovered patterns, existing implementations, type definitions (from Serena or traditional exploration).

### Step 3: Evaluate and Present

1. Review all approaches and form your opinion on best fit
2. Present to user: brief summary, trade-offs, **your recommendation with reasoning**
3. **Ask user which approach they prefer**

---

## Phase 5: Implementation

**Goal**: Build the feature

**DO NOT START WITHOUT USER APPROVAL**

**Actions**:

1. Wait for explicit user approval
2. Read all relevant files identified in previous phases
3. Implement following chosen architecture
4. Follow codebase conventions strictly
5. Write clean, well-documented code
6. Update todos as you progress

---

## Phase 6: Quality Review

**Goal**: Ensure code is simple, DRY, elegant, easy to read, and functionally correct

**Actions**:

### Step 1: Understand Changes in Context

**If Serena MCP is ACTIVE:**

```
Use Serena tools to analyze changed code:
- serena_get_references: Find all callers of changed functions
- serena_get_call_hierarchy: Trace impact of changes
- serena_get_type_definition: Verify type consistency
```

**If Serena is NOT available:**
Use `git diff` to see changes. Use Grep to find callers of modified functions manually.

### Step 2: Launch code-reviewer agents WITH context

Launch 3 code-reviewer agents in parallel. **Include impact findings from Step 1**:

- Simplicity/DRY/elegance focus
- Bugs/functional correctness focus
- Project conventions/abstractions focus

**Include in prompts**: Reference chains and impact information (from Serena or traditional search).

### Step 3: Consolidate and Present

1. Consolidate findings and identify highest severity issues
2. **Present findings to user and ask what they want to do** (fix now, fix later, or proceed as-is)
3. Address issues based on user decision

---

## Phase 7: Summary

**Goal**: Document what was accomplished

**Actions**:

1. Mark all todos complete
2. Summarize:
   - What was built
   - Key decisions made
   - Files modified
   - Suggested next steps

---
