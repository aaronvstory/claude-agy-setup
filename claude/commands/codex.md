---
name: codex
description: Request a read-only GPT-6.3 Astra review through signed-in Codex.
---

# /codex

Review the requested scope using a fresh gpt-6.3-astra reviewer. Follow host delegation rules. Where CLI reviews are supported, pass the user’s task as one quoted prompt to codex exec --ephemeral --sandbox read-only --model gpt-6.3-astra from the repository root. Return verified findings with file and line references. Report missing model access or authentication. Do not merge or edit.

Use the arguments after the command as task input. Report missing prerequisites without installing or purchasing anything.
