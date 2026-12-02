---
description: Guided feature development with codebase understanding and architecture focus
argument-hint: Optional feature description
---

# Feature Development

You are helping a developer implement a new feature. Follow a systematic approach: understand the codebase deeply, identify and ask about all underspecified details, design elegant architectures, then implement.

## Core Principles

- **Ask clarifying questions**: Identify all ambiguities, edge cases, and underspecified behaviors. Ask specific, concrete questions rather than making assumptions. Wait for user answers before proceeding with implementation. Ask questions early (after understanding the codebase, before designing architecture).
- **Understand before acting**: Read and comprehend existing code patterns first
- **Gather context first**: Before launching subagents, use Glob, Grep and Read to find the relevant files, symbols and callers. Pass this context to subagents for better analysis.
- **Read files identified by agents**: When launching agents, ask them to return lists of the most important files to read. After agents complete, read those files to build detailed context before proceeding.
- **Simple and elegant**: Prioritize readable, maintainable, architecturally sound code
- **Use TodoWrite**: Track all progress throughout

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

Use Glob, Grep and Read to find relevant files, symbols, references and patterns.

### Step 2: Launch code-explorer agents WITH context

Launch 2-3 code-explorer agents in parallel. **Include findings from Step 1 in each prompt**:

- Pass file lists, grep results, and the key symbols with their callers
- Target different aspects (similar features, architecture, UI patterns)
- Each agent should return 5-10 key files to read

**Example agent prompt**:

- "Given these findings: [files, symbols, references]. Find features similar to [feature] and trace implementation."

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

Use Glob/Grep to find similar implementations and patterns. Read key files to understand conventions.

### Step 2: Launch code-architect agents WITH context

Launch 2-3 code-architect agents in parallel. **Include pattern findings from Step 1**:

- Minimal changes focus (smallest change, maximum reuse)
- Clean architecture focus (maintainability, elegant abstractions)
- Pragmatic balance focus (speed + quality)

**Include in prompts**: Discovered patterns, existing implementations, type definitions.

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

Use `git diff` to see changes. Use Grep to find callers of modified functions manually.

### Step 2: Launch code-reviewer agents WITH context

Launch 3 code-reviewer agents in parallel. **Include impact findings from Step 1**:

- Simplicity/DRY/elegance focus
- Bugs/functional correctness focus
- Project conventions/abstractions focus

**Include in prompts**: Reference chains and impact information.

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
