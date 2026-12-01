---
name: pr-export
description: Export GitHub PR review bot feedback to a focused Markdown bundle
---

# PR Export Skill

Export GitHub PR review bot feedback (CodeRabbit, Codoki, Greptile, GitGuardian, Copilot, etc.) to a paste-friendly Markdown bundle for AI-assisted code review fixes.

## What It Exports (Default - Focused Mode)

- **Header** - PR title, author, branch, file stats
- **Changed Files Table** - File paths with +/- counts (no full diff)
- **Conversation Comments** - All discussion including bot summaries
- **Inline Review Comments** - Grouped by file with line numbers and links
- **Reviews** - Approvals, change requests, comment summaries

**Bots are INCLUDED by default** - that's the main point!

## What It Excludes (By Default)

- Full diff (huge, use `--include-diff` if needed)
- Raw JSON appendices (huge, use `--include-json` to write separate files)
- Diff hunks in review comments (use `--include-diff` for context)

## Usage

```bash
# Focused export (75KB vs 1.2MB) - default
/pr-export 71

# With full URL
/pr-export https://github.com/owner/repo/pull/71

# Full bundle with diff + JSON files
/pr-export 71 --mode full

# Just add the diff
/pr-export 71 --include-diff

# Exclude bot comments (humans only)
/pr-export 71 --exclude-bots
```

## Flags

| Flag                   | Default | Description                                    |
| ---------------------- | ------- | ---------------------------------------------- |
| `--mode focused\|full` | focused | Full mode includes diff + JSON + no truncation |
| `--include-diff`       | off     | Add full diff section                          |
| `--include-json`       | off     | Write pr.json, review_comments.json, etc.      |
| `--exclude-bots`       | off     | Remove bot comments (bots INCLUDED by default) |
| `--max-body N`         | 3000    | Truncate long comments (0=unlimited)           |

## Output

```
pr-<N>-export/
  PR-<N>-BUNDLE.md          # Main export
  pr.json                   # (if --include-json)
  issue_comments.json       # (if --include-json)
  review_comments.json      # (if --include-json)
  reviews.json              # (if --include-json)
```

## Dependencies

- Python 3.x (`py -3 --version`)
- GitHub CLI (`gh --version`)
- GitHub auth (`gh auth status -h github.com`)

## Files

- `~/.claude/commands/pr-export.md` - Slash command
- `~/.claude/skills/pr-export/SKILL.md` - This doc
- `~/.claude/skills/pr-export/export_pr.py` - Exporter script
