---
name: codex-auto
description: Autonomous Codex execution without user prompts. Pre-configured with gpt-5.1-codex-max and high reasoning effort for workflow integration.
---

# Codex Auto-Execute Mode

This is the **autonomous execution mode** for Codex integration. No user prompts for model/config selection - all settings are pre-configured for optimal performance.

## Pre-Configured Settings

| Setting          | Value                      |
| ---------------- | -------------------------- |
| Model            | `gpt-5.1-codex-max`        |
| Reasoning Effort | `high`                     |
| Mode             | `--full-auto`              |
| Git Check        | `--skip-git-repo-check`    |
| Stderr           | Suppressed (`2>/dev/null`) |

## Execution Protocol

### 1. Assess Task & Select Sandbox

- **Analysis/Review**: `--sandbox read-only`
- **Code Changes**: `--sandbox workspace-write`
- **Network/System**: `--sandbox danger-full-access`

### 2. Build Command

```bash
codex exec \
  -m gpt-5.1-codex-max \
  --config model_reasoning_effort="high" \
  --sandbox <selected_mode> \
  --full-auto \
  --skip-git-repo-check \
  -C "<working_directory>" \
  "<task_prompt>" 2>/dev/null
```

### 3. Execute & Report

Run via Bash, capture output, summarize results.

### 4. Resume Sessions

```bash
echo "<continuation>" | codex exec --skip-git-repo-check resume --last 2>/dev/null
```

## Quick Reference

| Task              | Sandbox              | Command Suffix            |
| ----------------- | -------------------- | ------------------------- |
| Analyze code      | `read-only`          | `2>/dev/null`             |
| Fix bugs          | `workspace-write`    | `--full-auto 2>/dev/null` |
| Implement feature | `workspace-write`    | `--full-auto 2>/dev/null` |
| API work          | `danger-full-access` | `--full-auto 2>/dev/null` |

## Notes

- This mode is designed for **workflow integration** (TaskMaster, orchestrators)
- No AskUserQuestion prompts - fully autonomous
- Thinking tokens suppressed to preserve context window
- Use standard `codex` skill if user interaction is preferred
