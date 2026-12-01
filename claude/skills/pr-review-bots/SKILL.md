---
name: pr-review-bots
description: Automate PR workflow with GitHub review bots - ensures changes are on work branch, creates PR, monitors for bot comments, and triggers reviews/re-reviews using proper @ phrases
---

# PR Review Bots Skill

## Overview

Automates the complete PR workflow with GitHub code review bots. Handles branch verification, PR creation, bot monitoring, and review triggering.

**Announce at start:** "I'm using the pr-review-bots skill to manage the PR workflow."

## CRITICAL GUARDRAILS

### NEVER Auto-Merge

**Claude Code MUST NOT merge PRs automatically.** Only merge when the user explicitly instructs:

- "merge it"
- "merge the PR"
- "go ahead and merge"

Without explicit instruction, leave the PR open for user review.

### Avoid Infinite Review Loops

Bot comments can create endless cycles. Apply intelligent analysis:

1. **Categorize feedback by severity:**
   - **Critical/High**: Security vulnerabilities, data loss risks, crashes → Must fix
   - **Medium**: Code quality, performance (non-blocking for local apps) → Discuss with user
   - **Low/Suggestions**: Style, documentation, minor refactors → Usually skip

2. **Context matters - LOCAL vs PRODUCTION:**
   - Most of our projects are **LOCAL/PERSONAL** desktop apps
   - Security concerns like "missing authentication", "CSRF", "path traversal" are often **irrelevant**
   - Don't over-engineer fixes for threats that don't apply

3. **After 2 rounds of fixes, STOP and consult user:**
   - "The bots have raised additional comments. Should I continue addressing them or is this sufficient for a local app?"

4. **Acceptable to ignore:**
   - "Missing authentication" on localhost-only apps
   - "Arbitrary file access" when USER controls filesystem
   - "CSRF vulnerabilities" on same-origin localhost
   - Performance optimizations for small datasets
   - Documentation suggestions

### When to Stop Iterating

- All **Critical/High** issues addressed
- User approves current state
- 2+ rounds completed without critical issues
- Bot comments are about style/preferences, not bugs

---

## Verified Bot Commands (from actual PR #28)

### Sourcery AI (@sourcery-ai)

| Command                | Description                                |
| ---------------------- | ------------------------------------------ |
| `@sourcery-ai review`  | Trigger a new review                       |
| `@sourcery-ai summary` | Generate PR summary                        |
| `@sourcery-ai title`   | Suggest a PR title                         |
| `@sourcery-ai guide`   | Generate reviewer's guide                  |
| `@sourcery-ai resolve` | Resolve all Sourcery comments              |
| `@sourcery-ai dismiss` | Dismiss all existing reviews (fresh start) |
| `@sourcery-ai issue`   | Create GitHub issue from review comment    |
| `@sourcery-ai help`    | Show help                                  |

**Reply to comments:** Just reply directly to Sourcery's review comments for discussion.

### CodeRabbit (@coderabbitai)

| Command                 | Description                     |
| ----------------------- | ------------------------------- |
| `@coderabbitai review`  | Request full PR review          |
| `@coderabbitai help`    | Show available commands         |
| `@coderabbitai summary` | Generate PR summary             |
| `@coderabbitai resolve` | Resolve all CodeRabbit comments |
| `@coderabbitai pause`   | Pause reviews on this PR        |
| `@coderabbitai resume`  | Resume reviews                  |

**Interactive checkboxes in CodeRabbit comments:**

- Generate docstrings
- Generate unit tests (creates PR, posts comment, or commits to branch)

**Reply to comments:** Tag `@coderabbitai` followed by your question.

### Gemini Code Assist

| Command                          | Description              |
| -------------------------------- | ------------------------ |
| `/gemini review`                 | Request code review      |
| `/gemini summary`                | Generate PR summary      |
| `/gemini help`                   | Show available commands  |
| `@gemini-code-assist <question>` | Ask questions about code |

**Note:** Commands use `/` prefix, mentions use `@`.

### Codoki (codoki-pr-intelligence)

- **Auto-triggers** on PR open - no manual command
- **Re-review**: Push new commits
- **Feedback**: React with 👍 or 👎 on their comments

### GitHub Copilot (@copilot)

**IMPORTANT:** Copilot creates a **SUB-PR targeting YOUR branch**, not main!

```
Your PR (#N): your-feature-branch → main
         ↑
Copilot PR (#M): copilot/sub-pr-N → your-feature-branch
```

| Command                       | Description                                          |
| ----------------------------- | ---------------------------------------------------- |
| `@copilot`                    | Trigger Copilot to analyze and create improvement PR |
| `@copilot <specific request>` | Ask for specific improvements                        |

**Workflow:**

1. Comment `@copilot` on your PR
2. Copilot creates `copilot/sub-pr-{YOUR_PR_NUMBER}` branch
3. Copilot opens a **draft PR** targeting YOUR branch (not main)
4. Review Copilot's sub-PR
5. Merge sub-PR into your branch (or cherry-pick)
6. Your PR now includes Copilot's changes
7. Merge your PR to main

**Check for Copilot's sub-PR:**

```bash
gh pr list --head "copilot/sub-pr-$PR_NUMBER"
```

**Merge Copilot's improvements:**

```bash
COPILOT_PR=$(gh pr list --head "copilot/sub-pr-$PR_NUMBER" --json number -q '.[0].number')
[[ -n "$COPILOT_PR" ]] && gh pr merge "$COPILOT_PR" --squash
```

---

## Quick Reference: Trigger All Bots

**Copy-paste this to trigger available bots:**

```
@sourcery-ai review
@coderabbitai review
/gemini review
@copilot please review and suggest improvements
```

**With context for re-reviews:**

```
@sourcery-ai review
@coderabbitai review
/gemini review

Changes since last review:
- Fixed [specific issue]
- Added [specific change]
```

**Note:** `@copilot` creates a separate sub-PR - check `gh pr list` after triggering.

---

## The Workflow

### Step 1: Verify Branch State

```bash
BRANCH=$(git branch --show-current)
if [[ "$BRANCH" == "main" || "$BRANCH" == "master" ]]; then
  echo "ERROR: Cannot create PR from $BRANCH. Create a feature branch first."
  exit 1
fi
```

### Step 2: Commit & Push

```bash
# Stage and commit if needed
[[ -n "$(git status --porcelain)" ]] && git add -A && git commit -m "feat: description"

# Push with upstream tracking
git push -u origin "$BRANCH"
```

### Step 3: Create or Update PR

```bash
PR=$(gh pr view --json number -q .number 2>/dev/null)

if [[ -z "$PR" ]]; then
  # Create new PR with bot triggers in body
  gh pr create --title "<title>" --body "## Summary
<description>

---
@sourcery-ai review
@coderabbitai review
/gemini review"
else
  # Trigger reviews on existing PR
  gh pr comment "$PR" --body "@sourcery-ai review
@coderabbitai review
/gemini review"
fi
```

### Step 4: Monitor Bot Comments

```bash
# List comments
gh pr view "$PR" --comments --json comments \
  -q '.comments[] | "\(.author.login): \(.body | split("\n")[0])"'
```

**Look for:**

- `sourcery-ai` / `sourcery-ai[bot]`
- `coderabbitai`
- `gemini-code-assist[bot]`
- `codoki-pr-intelligence`
- `Copilot` - Creates sub-PR, check `gh pr list --head "copilot/sub-pr-$PR"`

### Step 5: Analyze Feedback (IMPORTANT)

**Before fixing anything, categorize:**

1. **Is this a LOCAL app?** Most security concerns don't apply
2. **Is this Critical/High?** Only fix if genuinely impacts functionality
3. **Is this round 3+?** Stop and ask user

**Example triage:**

```
Bot says: "Missing authentication on API endpoint"
Analysis: This is a localhost desktop app. User IS the only user.
Action: SKIP - not applicable to local apps
```

```
Bot says: "Header injection vulnerability via user input"
Analysis: Even local apps shouldn't have injection bugs
Action: FIX - legitimate security issue
```

### Step 6: Address Feedback (If Needed)

```bash
git add -A
git commit -m "fix: address review feedback"
git push
```

Request re-review:

```bash
gh pr comment "$PR" --body "@sourcery-ai review
@coderabbitai review
/gemini review

Fixed:
- [specific fix]"
```

### Step 7: Wait for User to Merge

**NEVER auto-merge.** Report status and wait:

```
PR #28 is ready. Bot reviews complete:
- Sourcery: No critical issues
- CodeRabbit: Passed checks
- Codex: 0 blocking issues

Awaiting your approval to merge.
```

---

## Integration with Claude Code

This skill integrates with:

- **git skill** - Branch management
- **finishing-a-development-branch** - PR creation option
- **codex skill** - Local Codex CLI analysis
- **gemini-cli skill** - Local Gemini analysis
- **GitHub Copilot** - Creates sub-PRs with improvements (merge into your branch)

---

## Common Bot False Positives for Local Apps

| Bot Complaint            | Why It's Often OK for Local Apps   |
| ------------------------ | ---------------------------------- |
| "Missing authentication" | Single-user localhost app          |
| "CSRF vulnerability"     | Same-origin only                   |
| "Arbitrary file access"  | User controls their own filesystem |
| "Path traversal"         | User intentionally sets paths      |
| "No rate limiting"       | Single user, no abuse vector       |
| "Hardcoded credentials"  | Local dev credentials only         |
| "Missing HTTPS"          | localhost doesn't need TLS         |

**Always ask yourself:** "Does this threat model apply to a desktop app running on localhost for one user?"
