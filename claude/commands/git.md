---
allowed-tools: [Bash, Read, Glob, TodoWrite, Edit]
description: "Git operations with intelligent commit messages and branch management"
---

# /git - Git Operations

## Purpose

Execute Git operations with intelligent commit messages, branch management, and workflow optimization using our configured GitHub Personal Access Token.

## Usage

```
/git [operation] [args] [--smart-commit] [--branch-strategy]
```

## Authentication Configuration

- **GitHub PAT**: read from the GITHUB_TOKEN env var or `gh auth` (never paste a token here)
- **Environment Variable**: `GITHUB_PAT` (automatically loaded)
- **Usage**: For all GitHub operations, repository creation, and API interactions

## Arguments

- `operation` - Git operation (add, commit, push, pull, merge, branch, status, create-repo)
- `args` - Operation-specific arguments
- `--smart-commit` - Generate intelligent commit messages
- `--branch-strategy` - Apply branch naming conventions
- `--interactive` - Interactive mode for complex operations
- `--github` - Use GitHub API for advanced operations

## Execution

1. Analyze current Git state and repository context
2. Load GitHub PAT from environment (GITHUB_PAT)
3. Execute requested Git operations with validation
4. Apply intelligent commit message generation
5. Handle merge conflicts and branch management
6. Use GitHub API for repository operations when needed
7. Provide clear feedback and next steps

## Claude Code Integration

- Uses Bash for Git command execution via C:\Windows\System32\git.bat wrapper
- Leverages Read for repository analysis
- Applies TodoWrite for operation tracking
- Maintains Git best practices and conventions
- GitHub API integration with PAT authentication
- Git executable path: C:\Program Files\Git\cmd\git.exe (via system wrapper)
