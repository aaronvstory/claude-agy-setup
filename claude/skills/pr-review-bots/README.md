# PR Review Bots Skill for Claude Code

A Claude Code skill that automates the PR workflow with GitHub code review bots (CodeRabbit, Sourcery AI, Gemini Code Assist, Codoki, and Codex).

## What This Skill Does

This skill teaches Claude Code how to:

- **Verify branch state** - Ensure you're on a feature branch, not main/master
- **Create PRs** - Push changes and create pull requests with proper formatting
- **Trigger bot reviews** - Request reviews from all configured bots
- **Monitor feedback** - Track bot comments and review status
- **Handle re-reviews** - Request new reviews after addressing feedback

## Installation

The skill is installed at `~/.claude/skills/pr-review-bots/`.

## Prerequisites

- GitHub CLI (`gh`) installed and authenticated
- Git configured with push access to repositories
- Review bots installed on your GitHub repositories:
  - [CodeRabbit](https://github.com/apps/coderabbitai)
  - [Sourcery AI](https://github.com/apps/sourcery-ai)
  - [Gemini Code Assist](https://github.com/apps/gemini-code-assist)
  - [Codoki](https://github.com/apps/codoki)
  - Codex (via GitHub Actions workflow)

## Files

| File        | Purpose                                      |
| ----------- | -------------------------------------------- |
| `SKILL.md`  | Main skill definition with complete workflow |
| `README.md` | This file - overview and usage               |

## Usage

Once installed, Claude Code automatically uses this skill when appropriate. Ask:

```
"Create a PR for my changes"
"Push this branch and trigger review bots"
"Request re-review from the bots"
"What commands trigger CodeRabbit?"
```

## Quick Reference

### Trigger All Bots

Post this comment on any PR:

```
@coderabbitai review
@sourcery-ai review
/gemini review
```

### Individual Bot Commands

| Bot         | Review                 | Summary                 | Help                 |
| ----------- | ---------------------- | ----------------------- | -------------------- |
| CodeRabbit  | `@coderabbitai review` | `@coderabbitai summary` | `@coderabbitai help` |
| Sourcery AI | `@sourcery-ai review`  | `@sourcery-ai summary`  | `@sourcery-ai help`  |
| Gemini      | `/gemini review`       | `/gemini summary`       | `/gemini help`       |

### Re-review After Fixes

```
@coderabbitai review
@sourcery-ai review
/gemini review

Changes made:
- Fixed security issue
- Added input validation
- Updated tests
```

## Workflow

1. **Develop** on feature branch
2. **Commit** all changes
3. **Push** to remote
4. **Create PR** with bot trigger commands
5. **Wait** for bot reviews (30-120 seconds)
6. **Address** feedback
7. **Re-request** reviews
8. **Merge** when approved

## Related Documentation

See also:

- `~/.claude/docs/github-pr-bot-commands.md` - Full reference for all bot commands
- `~/.claude/skills/gemini-cli/` - Local Gemini analysis
- `~/.claude/skills/codex/` - Local Codex analysis

## License

MIT
