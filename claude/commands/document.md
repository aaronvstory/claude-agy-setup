# /document - Document Progress & Findings

**Purpose:** Save current progress and findings before context fills up.

**When to use:**

- After completing a major test/debug step
- When context feels "heavy" (lots of output processed)
- Before starting a new investigation direction
- When instructed by handoff documents
- **PROACTIVELY** every 3-5 significant operations

---

## Execution

### Step 1: Identify Output Location

```bash
# Find or create artifacts directory
if [ -d ".claude/artifacts" ]; then
  LATEST_DIR=$(ls -td .claude/artifacts/validation-* 2>/dev/null | head -1)
  if [ -z "$LATEST_DIR" ]; then
    LATEST_DIR=".claude/artifacts/document-$(date +%Y-%m-%d-%H%M%S)"
    mkdir -p "$LATEST_DIR"
  fi
else
  LATEST_DIR=".claude/artifacts/document-$(date +%Y-%m-%d-%H%M%S)"
  mkdir -p "$LATEST_DIR"
fi
CHECKPOINT_FILE="$LATEST_DIR/CHECKPOINT-$(date +%H%M%S).md"
echo "📍 Checkpoint file: $CHECKPOINT_FILE"
```

### Step 2: Write Current State

**Create a checkpoint document with this structure:**

```markdown
# Checkpoint - [TIME]

## Current Task

[What you're working on]

## Progress So Far

- [Step 1 completed]
- [Step 2 completed]
- [Current step in progress]

## Findings

### Issue/Discovery 1

- **What:** [description]
- **Location:** [file/function]
- **Evidence:** [error message, screenshot path, etc.]

### Issue/Discovery 2

- ...

## Next Steps

1. [What to do next]
2. [Then this]

## Key Context

- [Important variable values]
- [Element references that might be lost]
- [Error messages verbatim]

## Files Modified

- [file1.py] - [what changed]
- [file2.js] - [what changed]
```

### Step 3: Update TodoWrite

After writing checkpoint, update todos to reflect current state:

```
TodoWrite([
  { content: "Checkpoint written at [TIME]", status: "completed", activeForm: "..." },
  { content: "[Next task]", status: "in_progress", activeForm: "..." },
  ...
])
```

---

## Quick Checkpoint (Minimal)

For fast checkpoints when time-pressed:

```markdown
# Quick Checkpoint - [TIME]

**Task:** [one line]
**Found:** [bullet list of findings]
**Next:** [what to do next]
**Files:** [modified files]
```

---

## Auto-Checkpoint Rule

**IMPORTANT:** When working on complex multi-step tasks:

1. After **every 3-5 tool uses** with significant output, consider a checkpoint
2. **Before any context-heavy operation** (large file reads, long evals), checkpoint first
3. **After finding any bug/issue**, immediately document it
4. **Before changing investigation direction**, checkpoint current findings

---

## Integration with Browser Testing

When using `/browser` for testing, checkpoint after:

- Completing a test flow
- Finding a bug
- Before running design analysis
- Before closing browser session

Example:

```
/document
# Writes current browser test findings

/browser close
# Now safe to close, findings preserved
```

---

## Recovery

If context compacts, start with:

```
Read the latest checkpoint file in .claude/artifacts/ and continue from there.
```

---

_This skill helps preserve investigation context across compaction events._
