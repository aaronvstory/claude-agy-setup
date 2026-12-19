# /deep - Deep Dive Mode for Current Session

Activate deep thinking mode for a complex task. This biases the current session toward thoroughness over speed.

**Task:** $ARGUMENTS

---

## ⚠️ A0 Safety Rules (NON-NEGOTIABLE)

**NEVER scan `/a0/claude/` recursively** - it contains 200+ projects with node_modules!

When delegating to A0:

- Specify EXACT project path (e.g., `/a0/claude/<project-name>/`)
- Use `project=` parameter to isolate context
- Limit searches to the specific project directory
- Verify files exist after A0 claims to save them

---

## 🚨 A0 Project Activation (DO THIS FIRST)

**Before ANY A0 task, verify the correct project is active:**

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

## AI Tool Roles (Critical Distinction)

| AI Tool             | Type                       | Role                                      | Use For                                              |
| ------------------- | -------------------------- | ----------------------------------------- | ---------------------------------------------------- |
| **Agent Zero (A0)** | Collaborative Live Partner | Interactive, parallel work, executes code | Heavy lifting, long tasks, browsing, data processing |
| **Gemini CLI**      | One-Shot Reviewer          | Single question/answer                    | Quick best practices check, current knowledge        |
| **Codex CLI** (`--model gpt-6.3-astra`)       | One-Shot Reasoner          | Single deep analysis                      | Logic verification, architecture review              |

**A0 is UNIQUE** - it's for ongoing collaboration, not fire-and-forget. You can:

- Work in parallel while A0 runs (check back with polling)
- Have interactive back-and-forth conversations
- Let it execute/test code you can't

---

## A0 Polling & Heartbeat (CRITICAL for parallel work)

Before delegating to A0, know how to monitor it:

```bash
# Quick health check - is A0 alive?
python C:/claude/a0-claude-bridge/a0_heartbeat.py
# Returns: {"alive": true, "contexts": 5, "url": "http://localhost:5080"}

# Detailed status of specific context
python C:/claude/a0-claude-bridge/a0_status.py <context_id>
# Shows: Items:95 Active:🔄 Yes - what A0 is doing

# Wait for completion (blocking)
python C:/claude/a0-claude-bridge/a0_wait.py <context_id> --response
```

**Key status fields for efficient polling:**

```python
log.get('progress_active')  # bool - is A0 still working?
log.get('progress')[:50]    # str - what's it doing now?
log.get('total_items')      # int - increases as A0 works
```

**Parallel work pattern:**

1. Send task to A0 via MCP
2. Continue other work (Gemini check, file edits, etc.)
3. Poll A0 status periodically
4. Fetch full response only when `progress_active=False`

---

## Mode Activation

You are now in **DEEP DIVE MODE**. This means:

1. **No rushing** - Take the time needed to do this excellently
2. **Research first** - Understand before acting
3. **Question assumptions** - Don't accept the obvious path without verification
4. **Root cause focus** - Look for underlying issues, not just symptoms
5. **Comprehensive scope** - Find ALL affected areas, not just the first match

---

## Execution Framework

### Phase 1: Deep Understanding (Do NOT skip)

Before any code changes or solutions:

1. **Delegate heavy research to A0** (for large codebases)

   ```python
   # Tell A0 exactly where the project is
   mcp__agent-zero__send_message(
       message="""DEEP ANALYSIS of /a0/claude/<project-name>.

       Working directory: /a0/claude/<project-name>

       This is NOT a quick task. Take 10-15 minutes.
       1. Read the ENTIRE codebase - use your 1M context window
       2. Map architecture and data flows
       3. Identify key patterns and abstractions
       4. Save analysis to /a0/claude/<project-name>/docs/ARCHITECTURE.md

       Don't skim - give me the complete picture.""",
       persistent_chat=true,
       project="<project-name>"  # Isolated memory for this project
   )
   # Then continue working while A0 researches...
   ```

2. **Read all relevant context**
   - CLAUDE.md and project docs
   - Related code files (use Grep and Read)
   - Recent git history for this area
   - Any existing tests or specs

3. **Map the territory**
   - What components are involved?
   - What are the dependencies?
   - What could break if we change things?
   - Are there similar patterns elsewhere we should follow?

4. **Identify the TRUE problem**
   - Is the stated problem the real problem?
   - What's the root cause vs symptoms?
   - Have we seen this before? Check memories and past solutions.

5. **Document your understanding**
   Use `mcp__sequential-thinking__sequentialthinking` to work through complex analysis.
   Write notes to yourself about what you've learned.

### Phase 2: Strategic Planning

Before implementing:

1. **Consider multiple approaches**
   - What are 2-3 ways to solve this?
   - What are the tradeoffs of each?
   - Which aligns best with existing patterns?

2. **Identify risks**
   - What could go wrong?
   - What should we test?
   - Are there edge cases to handle?

3. **Plan the sequence**
   - What order should changes happen?
   - Are there dependencies between steps?
   - Where should we checkpoint with the user?

4. **Get user buy-in** (if significant)
   - Present your understanding and plan
   - Wait for confirmation before major changes

### Phase 3: Thorough Execution

When implementing:

1. **Small, verified steps**
   - Make one change at a time
   - Verify each change works before proceeding
   - Run relevant tests after each significant change

2. **Search for related instances**
   - Use `rg` and `fd` to find ALL occurrences
   - Don't just fix the first match
   - Consider: "Where else might this pattern exist?"

3. **Maintain consistency**
   - Follow existing code style
   - Use existing patterns and utilities
   - Don't introduce new abstractions unless necessary

### Phase 4: Verification & Hardening

Before declaring done:

1. **Run all relevant tests**
2. **Manually verify the fix works**
3. **Check for regressions**
4. **Consider: What tests should we ADD?**
5. **Update documentation if needed**

---

## Deep Dive Mindset Reminders

- "What am I missing?"
- "Is there a simpler way?"
- "What would break this?"
- "Have I checked everywhere this applies?"
- "Would I be confident shipping this?"

---

## Output Expectations

Throughout this deep dive:

- Share your research findings
- Explain your reasoning
- Flag uncertainties and get clarification
- Provide progress updates on complex tasks

---

Now begin the deep dive on the specified task. Start with Phase 1: Deep Understanding.
