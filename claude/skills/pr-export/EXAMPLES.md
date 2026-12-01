# PR Export Tool - Usage Examples

## Quick Start

```bash
# From any GitHub repo directory
/pr-export 71                    # Creates pr-71-export/PR-71-BUNDLE.md (75KB)
```

## All Usage Patterns

### 1. Basic Export (Focused Mode - Default)

```bash
/pr-export 71
```

**Output:** `pr-71-export/PR-71-BUNDLE.md` (~75KB)
**Contains:** PR metadata, changed files table, bot comments (CodeRabbit, Greptile, etc.)
**Excludes:** Full diff, raw JSON

### 2. Full GitHub URL

```bash
/pr-export https://github.com/owner/repo/pull/71
```

**Same as:** `/pr-export 71` (detects repo automatically)

### 3. Exclude Bot Comments (Humans Only)

```bash
/pr-export 71 --exclude-bots
```

**Output:** ~3-5KB (dramatically smaller)
**Contains:** Only human review comments and discussions

### 4. Include Full Diff

```bash
/pr-export 71 --include-diff
```

**Output:** ~100-200KB (depends on PR size)
**Adds:**

- Complete diff section at end of bundle
- `diff_hunk` snippets in each review comment

### 5. Include Raw JSON Files

```bash
/pr-export 71 --include-json
```

**Output:** 5 files in `pr-71-export/`:

- `PR-71-BUNDLE.md` - Same focused bundle
- `pr.json` - Raw PR metadata
- `issue_comments.json` - All issue comments
- `review_comments.json` - Line-specific review comments
- `reviews.json` - Review summaries

### 6. Full Mode (Everything)

```bash
/pr-export 71 --mode full
```

**Equivalent to:** `--include-diff --include-json`
**Output:** ~1.2MB total (all files + diff + JSON)

### 7. Custom Comment Length

```bash
/pr-export 71 --max-body 1000    # Truncate at 1000 chars
/pr-export 71 --max-body 0       # Unlimited (use with caution)
```

**Default:** 3000 characters per comment body

## Output Structure

### Focused Mode (Default)

```
pr-71-export/
└── PR-71-BUNDLE.md          # Single 75KB file

Contents:
  - PR metadata (title, author, branch, stats)
  - Changed files table (path, status, +/-)
  - Bot review comments grouped by file
  - Human comments (if any)
```

### Full Mode

```
pr-71-export/
├── PR-71-BUNDLE.md          # 559KB with diff
├── pr.json                  # 22KB raw PR data
├── issue_comments.json      # 107KB all comments
├── review_comments.json     # 359KB review threads
└── reviews.json             # 481B review summaries
```

## Common Workflows

### For Addressing Review Feedback

```bash
# Get all bot comments in one file
/pr-export 71

# Read pr-71-export/PR-71-BUNDLE.md
# Address issues listed in comments
# Push fixes
```

### For Code Review Preparation

```bash
# Include diff to see actual changes
/pr-export 71 --include-diff

# Review both comments and code in single file
```

### For Archiving/Documentation

```bash
# Save everything for future reference
/pr-export 71 --mode full

# Compress entire directory
zip -r pr-71-archive.zip pr-71-export/
```

### For Sharing with Non-GitHub Users

```bash
# Humans-only version (cleaner for external sharing)
/pr-export 71 --exclude-bots

# Result: Compact file without AI review noise
```

## File Size Comparison (PR #71)

| Mode                  | Size         | Files | Use Case                                |
| --------------------- | ------------ | ----- | --------------------------------------- |
| **Focused (default)** | 75KB         | 1     | Daily workflow, addressing bot feedback |
| `--exclude-bots`      | 3.2KB        | 1     | Human discussions only                  |
| `--include-diff`      | 100KB        | 1     | Code review with context                |
| `--include-json`      | 75KB + 489KB | 5     | Programmatic parsing                    |
| `--mode full`         | 1.2MB        | 5     | Complete archive                        |

## Bot Comments Captured

Automatically extracts comments from:

- **CodeRabbit** - AI code review
- **Greptile** - Codebase-aware suggestions
- **Codoki PR Review** - Code quality analysis
- **GitHub Copilot** - AI assistant comments (triggered via `@copilot`)
- **GitGuardian** - Security scanning alerts
- **Sourcery** - Python refactoring suggestions
- **Claude Code Review** - Claude-based review

Plus all human comments and discussions.

## Tips & Best Practices

### 1. Start with Default Mode

```bash
/pr-export 71  # Always works, good balance
```

### 2. Add Diff Only When Needed

```bash
# Diff adds significant size - use sparingly
/pr-export 71 --include-diff  # Only when you need code context
```

### 3. JSON for Automation

```bash
# For scripts/tools that parse PR data
/pr-export 71 --include-json
python process_reviews.py pr-71-export/*.json
```

### 4. Exclude Bots for Clean Reports

```bash
# For status updates to stakeholders
/pr-export 71 --exclude-bots  # Human insights only
```

### 5. Use Full Mode for Historical Archives

```bash
# Before closing major PRs
/pr-export 71 --mode full
mv pr-71-export/ ../pr-archives/
```

## Troubleshooting

### "gh: command not found"

Install GitHub CLI:

```bash
scoop install gh
gh auth login
```

### "Repository not found"

Ensure you're in a git repository with GitHub remote:

```bash
git remote -v  # Should show github.com URLs
```

### Output directory already exists

```bash
# Clean up old exports
rm -rf pr-*-export/

# Or rename existing
mv pr-71-export pr-71-export.bak
```

### File too large / context limits

```bash
# Use focused mode without diff
/pr-export 71  # Default, already optimized

# Or reduce comment length
/pr-export 71 --max-body 1000
```

## Integration Examples

### With Claude Code

```bash
# 1. Export PR feedback
/pr-export 71

# 2. Read bundle
Read pr-71-export/PR-71-BUNDLE.md

# 3. Address issues
Edit src/components/StatusModel.tsx

# 4. Push and check
git push
gh pr view 71 --web
```

### With Shell Scripts

```bash
# Export all open PRs
gh pr list --state open --json number --jq '.[].number' | while read pr; do
  /pr-export $pr
done
```

### With CI/CD

```yaml
# .github/workflows/pr-export.yml
- name: Export PR for review
  run: |
    py -3 ~/.claude/skills/pr-export/export_pr.py ${{ github.event.pull_request.number }}
    cat pr-*/PR-*-BUNDLE.md >> $GITHUB_STEP_SUMMARY
```

## Output Format Details

### Markdown Sections

```markdown
# PR #71: Title

**Repository:** owner/repo
**URL:** https://...
**State:** open
**Changes:** 35 files (+4759 / -161)

## Changed Files

| File | Status | +/- |
| ---- | ------ | --- |

...

## Review Comments by File

### path/to/file.ts

**@coderabbitai (Bot)** • Line 42

> Suggestion text here...

### Another file

...

## Issue Comments

**@username** • 2026-01-11

> Discussion comment...
```

## Performance

- **Default mode:** ~2-3 seconds
- **With diff:** ~3-5 seconds
- **Full mode:** ~5-8 seconds

Timing depends on PR size and network speed.
