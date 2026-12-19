# Gauntlet setup: backends and prices

`/gauntlet` reviews the current branch with up to five reviewers in parallel, then fixes what they
find:

| Leg | Model family | Runs through | Needs |
|---|---|---|---|
| code-reviewer | Claude | a Claude Code subagent (`claude/agents/code-reviewer.md`) | your Claude plan, nothing else |
| Codex | GPT-6.3 Astra | `codex exec --sandbox read-only --model gpt-6.3-astra` | Codex CLI with `codex login` and model access |
| `/glm` | Zhipu GLM-5.4 | `claude/skills/glm/glm-review.sh` | OpenRouter (default) **or** apikey.fun key |
| `/deepseek` | DeepSeek V4.1 Flash 1214 | the same wrapper, `-m deepseek/deepseek-v4.1-flash-1214` | OpenRouter or apikey.fun key |
| `/gemini` | Gemini 4 Neon, high | the same wrapper, `-b gemini` (runs `agy -p`) | agy signed in with Google (AI Pro/Ultra plan) |

Astra uses your Codex account quota or billing, excluded from the price estimates below. Check `codex login status`. An unavailable leg counts as skipped.

The wrapper sends one HTTPS request per review (no agent loop) and has no write access to your repo.

## What it found (friend's real numbers, 9 gauntlet runs)

| Reviewer | Real findings | False positives | Unique catches | Avg time | Avg cost per review |
|---|---|---|---|---|---|
| code-reviewer (Claude) | 50 | 0 | 14 | 404 s | in your Claude plan |
| gemini (agy, Ultra plan) | 68 | 2 | 12 | 225 s | $0 (plan) |
| deepseek (OpenRouter) | 52 | 7 | 4 | 268 s | $0.019 |
| glm (OpenRouter) | 50 | 16 | 4 | 26 s | $0.004 |

"Unique" means only that reviewer caught it. Every leg found bugs the others missed. Your scoreboard:
`python3 ~/.claude/scripts/gauntlet-stats.py`.

## Pick a backend

Prices are what the friend measured or saw, late 2026. Check the provider's model page before
relying on them: they change.

| Option | Setup | Cost per gauntlet run | Notes |
|---|---|---|---|
| **A. OpenRouter only (recommended, the friend's choice)** | 1 key | about **$0.02-0.03** (glm $0.004-0.008 + deepseek $0.017-0.02) | Fastest. Pinned to fast hosts with fallback. GLM median 87 s on a 466 KB diff, 26 s on a typical one. |
| **B. apikey.fun only** | 1 key | glm about **$0.008** | Measured 3-4x slower than OpenRouter for the same model (345 s vs 87 s median on 466 KB), mostly from 3x more reasoning tokens. DeepSeek leg only if apikey.fun lists a DeepSeek model: check their model list. |
| **C. Mix** | 2 keys | about $0.025-0.03 | GLM on apikey.fun (`-b apikeyfun`), DeepSeek on OpenRouter. Useful if you already have apikey.fun credit. |
| **Gemini leg** | Google sign-in in agy | **$0** with Google AI Pro/Ultra | Without that plan: route Gemini through OpenRouter instead (`-b openrouter -m google/<gemini model id>`, billed per token: check openrouter.ai/models for the price) or skip the leg. |
| **Budget** | 1 key | about $0.005 | Claude + glm only. You lose DeepSeek's and Gemini's unique catches. |

Rough monthly totals with option A plus Gemini on a Google plan: 100 gauntlets ≈ $2-3. A full
OpenRouter top-up of $10 lasts a long time.

Lessons the friend paid for:
- **Avoid the "50% off" providers on OpenRouter.** They save about a cent and run at a quarter of
  the speed; one returned no content on a big diff. The wrapper pins a fast pool for that reason.
- **Reasoning volume is the real speed lever**, not the host. Split a huge diff before blaming
  the provider.
- **Never let agy use a Gemini API key by accident.** An agy window started in API-key mode keeps
  that mode until restarted and bills prepaid credits. The wrapper and `agydsp` unset
  `GEMINI_API_KEY` for that reason.

## Keys

The wrapper reads the key from a file first, then from an env var. Files are simplest:

```bash
mkdir -p ~/.config/glm && chmod 700 ~/.config/glm
# OpenRouter (options A, C, and Gemini-via-OpenRouter): https://openrouter.ai/keys
printf '%s\n' 'PASTE_OPENROUTER_KEY' > ~/.config/glm/openrouter.key   # or: export OPENROUTER_API_KEY=...
# apikey.fun (options B, C)
printf '%s\n' 'PASTE_APIKEYFUN_KEY' > ~/.config/glm/apikey             # or: export GLM_API_KEY=...
chmod 600 ~/.config/glm/*
```

AI agent: have the user paste the key into the file themselves (or type it into a command you
give them). Don't echo it back.

The default backend is OpenRouter. For option B, either pass `-b apikeyfun` in the `/glm` lines
of `~/.claude/commands/gauntlet.md` and `~/.claude/skills/glm/SKILL.md`, or edit the default in
`glm-review.sh`. Then rewrite the "no apikey.fun" quotes in `gauntlet.md` to match: those were the
friend's choice.

## Smoke test

```bash
cd "$(mktemp -d)" && git init -q && printf 'def add(a, b):\n    return a - b\n' > m.py && git add m.py && git commit -qm init
printf 'def add(a, b):\n    return a - b  # TODO\n\ndef div(a, b):\n    return a / b\n' > m.py
bash ~/.claude/skills/glm/glm-review.sh --diff HEAD "Review this diff for bugs."                        # glm
bash ~/.claude/skills/glm/glm-review.sh -m deepseek/deepseek-v4.1-flash-1214 --provider deepseek,deepinfra,fireworks,modal --effort high --diff HEAD "Review this diff for bugs."
bash ~/.claude/skills/glm/glm-review.sh -b gemini --effort high --diff HEAD "Review this diff for bugs." # needs agy signed in
```

Each should report the subtraction bug and print a `COST` line. Then run `/gauntlet` on a real
branch.

## Windows

`glm-review.sh` runs in Git Bash. See `claude/skills/glm/WINDOWS-SETUP.md`. On Windows, headless
agy needs the desktop session: over SSH it can't reach Credential Manager and asks to log in.
