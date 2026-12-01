---
name: gemini
description: Run Google Gemini 4 Neon at high reasoning effort for a model-diverse, read-only code review or analysis, through agy on the user's Google Ultra plan (never the API key). Part of /gauntlet.
---

# /gemini: Gemini 4 Neon review

Same wrapper as `/glm` and `/deepseek` (`~/.claude/skills/glm/glm-review.sh`, backend `gemini`), so
the flags and output file behave the same. The backend runs headless `agy -p` on the user's Google
sign-in (Ultra plan). It never uses the Gemini API key and never bills API credits: user, 2026-11-30,
"it all needs to be on the ultra plan everywhere for gauntlet and for the windows box".

- Model: `gemini-4-neon-<effort>` from `agy models`. `--effort high` gives `gemini-4-neon-high`.
- agy reads the context file itself, so big diffs are fine. The wrapper runs headless agy with
  `--mode plan`: it reads files and writes nothing. Default headless mode writes files since agy 1.5.21
  (tested 2026-12-01), and plan mode is ignored under `--disable-slash-commands`, so that flag is not used.
- agy not signed in: exit 5. On Windows over SSH agy cannot reach Credential Manager, so run it from
  a desktop Claude session on the Windows box.
- Run it with `run_in_background: true` and read the output file. Never inside a Task subagent.
- It cannot run code. Treat every finding as a lead and check it against the code.
- A real diff can take several minutes. Never call the leg dead early.

## Review the branch diff

```bash
bash ~/.claude/skills/glm/glm-review.sh -b gemini --effort high --max-tokens 65536 \
  -C "$(git rev-parse --show-toplevel)" --diff main...HEAD -o "$SCRATCH/gemini_review.txt" \
  "Review this diff for correctness, regressions, security and missing tests.
   Return ONLY actionable findings ranked CRITICAL/HIGH/MEDIUM/LOW, each with
   file:line, a concrete failure scenario, and the fix."
```

## Review files or ask a question

```bash
bash ~/.claude/skills/glm/glm-review.sh -b gemini --effort high --max-tokens 65536 \
  --file path/a.py --file path/b.py -o "$SCRATCH/gemini_review.txt" "<question or review brief>"
```

`$SCRATCH` must be set to the session scratchpad first. Pass the user's arguments as the brief.
