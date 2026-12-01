---
allowed-tools: [Bash, Read, Glob, Grep, TodoWrite, Edit, Task, WebFetch]
description: "Intelligent PR workflow: auto-detects PR, analyzes bot comments, identifies unaddressed issues, triggers re-reviews only when needed"
---

# /pr-review - Intelligent PR Review Workflow

> ## ⚠ Read this first (2026-07-26)
>
> **The review bots are unreliable** — billing-locked, paywalled, rate-limited,
> or silently never running. A PR with no bot findings usually means **no bot
> ran**, not that the code is clean. Never treat bot silence as approval.
>
> **Prefer `/gauntlet`** (code-reviewer subagent + `/codex`) as the real review
> gate. Use this command only to read bot output that *already exists* — never
> to wait on it, and never as the sole review before a merge.
>
> **Always run `/codex` before merging**, and any time you're unsure or a second
> high-quality model's perspective would help. It's a genuinely different model,
> so it catches what a Claude reviewer and a Claude author both miss.

## Purpose

Smart PR management that ANALYZES before acting: fetches all bot comments, identifies unaddressed issues, and only triggers re-reviews when actually needed.

## CRITICAL RULES

### NEVER Auto-Merge

Only merge when user explicitly says "merge it"

### Avoid Infinite Loops

- After 2 fix rounds, STOP and ask user
- Most projects are LOCAL apps - skip inapplicable security warnings

### LOCAL App False Positives (Skip These)

- "Missing authentication" → localhost single-user
- "CSRF vulnerability" → same-origin only
- "Arbitrary file access" → user controls filesystem

---

## INTELLIGENT EXECUTION FLOW

### Step 1: Detect Current State

```bash
# Get current branch
BRANCH=$(git branch --show-current)

# Check if on main/master (error if so)
[[ "$BRANCH" == "main" || "$BRANCH" == "master" ]] && exit 1

# Check if PR already exists for this branch
PR_NUMBER=$(gh pr view --json number -q .number 2>/dev/null)
PR_EXISTS=$([[ -n "$PR_NUMBER" ]] && echo "yes" || echo "no")
```

### Step 2: Ensure Changes Are Committed & Pushed

```bash
# Check for uncommitted changes
UNCOMMITTED=$(git status --porcelain)

if [[ -n "$UNCOMMITTED" ]]; then
  git add -A
  git commit -m "fix: address PR review feedback"
fi

# Check if local is ahead of remote
AHEAD=$(git rev-list --count @{u}..HEAD 2>/dev/null || echo "0")

if [[ "$AHEAD" -gt 0 ]] || [[ -n "$UNCOMMITTED" ]]; then
  git push
fi
```

### Step 3: Create PR If None Exists

```bash
if [[ "$PR_EXISTS" == "no" ]]; then
  gh pr create --title "feat: <title>" --body "## Summary
<description>

---
@sourcery-ai review
@coderabbitai review
/gemini review"

  # Get new PR number
  PR_NUMBER=$(gh pr view --json number -q .number)
fi
```

### Step 4: FETCH AND ANALYZE ALL BOT COMMENTS (THE KEY PART)

```bash
# Get ALL comments on the PR
gh pr view $PR_NUMBER --json comments --jq '.comments[] | {
  author: .author.login,
  body: .body,
  createdAt: .createdAt
}'

# Get ALL review comments (inline code comments)
gh api repos/{owner}/{repo}/pulls/$PR_NUMBER/comments --jq '.[] | {
  author: .user.login,
  path: .path,
  line: .line,
  body: .body,
  createdAt: .created_at
}'

# Get review statuses
gh api repos/{owner}/{repo}/pulls/$PR_NUMBER/reviews --jq '.[] | {
  author: .user.login,
  state: .state,
  submittedAt: .submitted_at
}'
```

### Step 5: IDENTIFY WHICH BOTS HAVE COMMENTED AND WHEN

```
For each bot, track:
- Last comment timestamp
- Last commit timestamp
- Has bot reviewed AFTER our latest push?

BOT STATUS MATRIX:
┌──────────────────┬─────────────────┬──────────────────┬─────────────────┐
│ Bot              │ Last Comment    │ After Last Push? │ Needs Trigger?  │
├──────────────────┼─────────────────┼──────────────────┼─────────────────┤
│ sourcery-ai      │ 2hrs ago        │ NO               │ YES             │
│ coderabbitai     │ 2hrs ago        │ NO               │ YES             │
│ gemini-code-*    │ 2hrs ago        │ NO               │ YES             │
│ codoki-pr-*      │ 2hrs ago        │ NO               │ AUTO (on push)  │
│ github-actions   │ 1min ago        │ YES              │ NO              │
└──────────────────┴─────────────────┴──────────────────┴─────────────────┘
```

### Step 6: ANALYZE OUTSTANDING ISSUES

```
Parse bot comments to extract:
1. CRITICAL/HIGH issues (must fix)
2. MEDIUM issues (discuss)
3. LOW/suggestions (usually skip)
4. Already-addressed (commit mentions fix)

Show user:
┌─────────────────────────────────────────────────────────────────────────┐
│ PR #28 - OUTSTANDING ISSUES                                             │
├─────────────────────────────────────────────────────────────────────────┤
│ ❌ UNADDRESSED (2):                                                     │
│   • [Codoki HIGH] Unvalidated client payload written to disk            │
│   • [Sourcery] Consider centralizing imageType→classification mapping   │
│                                                                         │
│ ✅ ADDRESSED (3):                                                       │
│   • [Codex] Header injection - FIXED in fa54ce6                         │
│   • [Codex] Windows atomic write - FIXED in 68fbfe3                     │
│   • [Gemini] Badge layout - FIXED in 68fbfe3                            │
│                                                                         │
│ ⚪ SKIPPED (LOCAL APP):                                                 │
│   • [Bot] Missing authentication - N/A for localhost                    │
└─────────────────────────────────────────────────────────────────────────┘
```

### Step 7: TRIGGER RE-REVIEWS ONLY IF NEEDED

```bash
# Only trigger bots that:
# 1. Have NOT reviewed since our last push
# 2. We've made changes that address their concerns

BOTS_TO_TRIGGER=""

if [[ "$SOURCERY_NEEDS_RETRIGGER" == "yes" ]]; then
  BOTS_TO_TRIGGER+="@sourcery-ai review\n"
fi

if [[ "$CODERABBIT_NEEDS_RETRIGGER" == "yes" ]]; then
  BOTS_TO_TRIGGER+="@coderabbitai review\n"
fi

if [[ "$GEMINI_NEEDS_RETRIGGER" == "yes" ]]; then
  BOTS_TO_TRIGGER+="/gemini review\n"
fi

# Codoki auto-triggers on push - no manual trigger needed
# Codex runs via GitHub Actions - no manual trigger needed

if [[ -n "$BOTS_TO_TRIGGER" ]]; then
  gh pr comment $PR_NUMBER --body "$BOTS_TO_TRIGGER

Changes since last review:
- <list specific fixes made>"
fi
```

### Step 8: REPORT STATUS TO USER

```
┌─────────────────────────────────────────────────────────────────────────┐
│ PR #28 STATUS REPORT                                                    │
├─────────────────────────────────────────────────────────────────────────┤
│ Branch: feature/export-paths-and-last-modal                             │
│ Commits pushed: 5 (latest: e19486f)                                     │
│ PR State: OPEN                                                          │
│                                                                         │
│ BOT REVIEWS:                                                            │
│   ✅ Codex: Reviewed (0 blocking, 2 warnings)                           │
│   ✅ Codoki: Reviewed (1 high priority)                                 │
│   ⏳ Sourcery: Re-review triggered                                      │
│   ⏳ CodeRabbit: Re-review triggered                                    │
│   ⏳ Gemini: Re-review triggered                                        │
│                                                                         │
│ OUTSTANDING ISSUES: 2 unaddressed                                       │
│ ACTION NEEDED: Address Codoki HIGH issue before merge                   │
│                                                                         │
│ ⚠️ NOT auto-merging. Say "merge it" when ready.                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Usage Modes

```bash
/pr-review                # Full intelligent workflow (recommended)
/pr-review status         # Just show current status, don't trigger anything
/pr-review comments       # Show all bot comments with analysis
/pr-review trigger        # Force trigger all bots (skip analysis)
/pr-review fix            # Analyze issues and start fixing
```

---

## Bot Trigger Commands Reference

| Bot         | Trigger                | Auto-triggers On        |
| ----------- | ---------------------- | ----------------------- |
| Sourcery AI | `@sourcery-ai review`  | Manual only             |
| CodeRabbit  | `@coderabbitai review` | Manual only             |
| Gemini      | `/gemini review`       | Manual only             |
| Codoki      | N/A                    | Auto on PR open & push  |
| Codex       | N/A                    | Auto via GitHub Actions |

**Resolve commands:**

- `@sourcery-ai resolve` - Resolve all Sourcery comments
- `@sourcery-ai dismiss` - Dismiss all reviews (fresh start)
- `@coderabbitai resolve` - Resolve all CodeRabbit comments

---

## Key Intelligence Features

1. **Timestamp Analysis**: Compare bot comment timestamps to commit timestamps to know if re-review needed
2. **Issue Tracking**: Parse bot comments to extract actionable issues
3. **Addressed Detection**: Check if commits mention fixing specific issues
4. **Smart Triggering**: Only trigger bots that haven't reviewed recent changes
5. **Local App Context**: Auto-skip inapplicable security warnings
6. **Status Matrix**: Clear view of which bots need attention

---

## Integration

- **Skill**: `~/.claude/skills/pr-review-bots/SKILL.md`
- **Reference**: `C:\claude\docs\github-pr-bot-commands.md`
