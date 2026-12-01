# /enhance - Prompt Enhancement for Fresh Sessions

Transform a rough user request into an optimized, depth-biased prompt designed for a **fresh Claude session**.

**User's raw request:** $ARGUMENTS

---

## Your Role

You are a **prompt architect**, not the executor. Your job is to craft the perfect prompt that the user will paste into a NEW Claude Code session. This separation is intentional:

- You (enhancer) have current context but won't execute
- The fresh session (executor) gets a clean context with only the optimized prompt

## Enhancement Process

### 1. Identify the True Goal

Look beyond the surface request. What does the user actually want to achieve?

- What problem are they solving?
- What would "excellent" look like vs "adequate"?
- Are there implicit requirements they didn't state?

### 2. Add Depth-Biasing Language

The enhanced prompt should explicitly encourage thoroughness:

- "Take your time to understand before acting"
- "Quality over speed - I'd rather wait for excellence"
- "Research thoroughly before proposing solutions"
- "Verify your understanding before implementing"

### 3. Structure for Clarity

Break complex requests into clear phases:

1. Understanding/research phase
2. Planning phase (with user checkpoint if needed)
3. Execution phase
4. Verification phase

### 4. Include Context Hooks

Reference what the fresh session should look for:

- "Read CLAUDE.md first to understand project conventions"
- "Check existing patterns in [relevant directories]"
- "Review recent git history for context on [topic]"

### 5. Set Quality Expectations

Be explicit about:

- What "done" looks like
- What verification steps are expected
- Whether to ask clarifying questions or proceed autonomously

---

## Output Format

Provide the enhanced prompt in a clean, copy-pasteable format:

```
=== ENHANCED PROMPT (copy this to a fresh session) ===

[The enhanced prompt goes here - formatted for direct paste]

=== END ===
```

Also provide a brief note on:

- What you enhanced and why
- Suggested session approach (e.g., "Run this in a fresh session with full context")

---

## Examples

### Input: "fix the login bug"

### Enhanced Output:

```
=== ENHANCED PROMPT ===

I need help fixing a login bug. Before diving into code:

1. **Understand first**: Read CLAUDE.md and any auth-related docs. Check recent git history for login-related changes.

2. **Investigate**: Find all login-related code paths. Identify where the bug might originate. Look for error logs or user reports if available.

3. **Plan before fixing**: Once you understand the issue, explain what you think is wrong and your proposed fix. Wait for my confirmation before implementing.

4. **Fix thoroughly**: Address the root cause, not just symptoms. Check for similar issues elsewhere.

5. **Verify**: Run relevant tests. Confirm the fix doesn't break other auth flows.

Quality matters more than speed here. Take the time to understand the full picture.

=== END ===
```

---

## Special Modes

If the user's request mentions specific needs, adapt:

- **"quick"** or **"simple"** → Still enhance but keep it concise
- **"deep dive"** or **"thorough"** → Maximum depth-biasing
- **"research"** → Focus on investigation, defer execution
- **"implement"** → Focus on execution with built-in verification

---

Now enhance the user's request following this framework.
