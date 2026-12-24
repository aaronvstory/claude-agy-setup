---
name: glm
description: Run Zhipu GLM-5.4 via OpenRouter (fast-provider pool) or apikey.fun (`-b apikeyfun`, $0.60/$2.10 credit) for a model-diverse, read-only code review or analysis.
allowed-tools:
  - Bash
  - BashOutput
  - Read
  - Glob
  - Grep
---

# GLM review (Zhipu GLM-5.4)

Run the wrapper and return its findings. Do not print or summarize this `SKILL.md`.

GLM is a different model family from Claude and from Codex/GPT, so it is a genuine
third opinion, not a second copy of the same reasoning.

## Key and setup

Two backends, two DIFFERENT keys, neither of them in this directory —
`skills/glm/` is a shareable bundle that ships keyless, and a key placed here
leaks the moment the directory is zipped or synced.

| backend | key file (wins) | env fallback |
|---|---|---|
| `openrouter` (default) | `~/.config/glm/openrouter.key` | `$OPENROUTER_API_KEY` |
| `apikeyfun` (`-b apikeyfun`, GLM) | `~/.config/glm/apikey` | `$GLM_API_KEY` |
| `apikeyfun` (`-b apikeyfun`, DeepSeek 1214) | `~/.config/glm/apikey-deepseek` (fallback: `apikey`) | `$GLM_DEEPSEEK_API_KEY` (fallback: `$GLM_API_KEY`) |

All key files are one line with **no trailing newline** — a newline rides into the
`Authorization` header and 401s. Lock them to your account (`chmod 600`, or
`icacls <file> /inheritance:r /grant:r "$env:USERNAME:(F)"` on Windows). With
neither key set the wrapper exits 3 immediately rather than earning a 401 slowly.

GLM has its **own** apikey.fun key. The codex key does not work on `glm-*` models
— apikey.fun scopes models per account group, and the wrong key returns
`HTTP 404 Model "glm-5.4" is not supported by any configured account in this group`,
which reads like a missing model but is a wrong-key error.

## Use it like this

```bash
S="{SCRATCHPAD}"   # the session scratchpad dir from your system prompt, not /tmp

# a branch diff
bash ~/.claude/skills/glm/glm-review.sh -C "$(git rev-parse --show-toplevel)" \
  --diff main...HEAD -o "$S/glm_review.txt" \
  "Review this diff for correctness, regressions, security and missing tests."
# defaults to OpenRouter + the fast pool; add -b apikeyfun to use the old gateway

# one or more specific files
bash ~/.claude/skills/glm/glm-review.sh -C <repo> --file src/pump.py --file src/sock.py \
  -o "$S/glm_review.txt" "Focus on the threading model and socket error handling."
```

`run_in_background: true`, then read the output file. Never inside a Task subagent.

**You choose what it sees.** Pass `--diff` and/or `--file`; the wrapper reads them
and embeds them with line numbers, so `file:line` citations are real. Give it the
changed files plus any caller the change plausibly breaks.

## It is a SINGLE API call, not an agentic loop — and that was a deliberate fix

The first version drove the **opencode** CLI so the model could explore the repo
itself. That is lovely on a small repo and unusable on a real one.

Measured 2026-08-29 on `F:/claude/specter`, by capturing opencode's own HTTP
requests through a logging proxy:

- ONE agentic turn on a ~47 KB context cost **220-270s**, of which 8,000-10,000
  tokens were reasoning and about **thirty** were actual content. The turn ended
  with "now verifying my claims" — it only wanted another tool call. Five such
  turns is twenty minutes and an empty report.
- That is exactly the **"stuck at the opencode banner"** and the **"89 bytes, no
  findings"** that two sessions independently hit.
- It also explains why it looked excellent on a tiny repo and on `ios frida`, and
  died on a big one: fewer, cheaper turns.

The same review as ONE request with the source embedded: **real findings in
minutes, not turns.** So the wrapper reads the files in bash and makes one call.

The agentic driver is **gone**, not parked behind a flag — a path measured to hang
on real repos is not worth keeping as an option someone will reach for later.
opencode itself stays installed and the `zhipu` provider is registered, so GLM is
still available interactively with plain `opencode`.

## Backend and provider — measured on glm-5.3-flash (2026-09-04), pools updated for glm-5.4 (2026-12-06)

**Default OpenRouter model:** `z-ai/glm-5.4`, fast pool `baseten,modal,friendli,crusoe,primeintellect` (live endpoints verified via OpenRouter `/models/z-ai/glm-5.4/endpoints`), retrying disjoint hosts `z-ai,inferact-vllm` first. On apikey.fun (`-b apikeyfun`), model is `glm-5.4` ($0.60 / 1M input, $2.10 / 1M output, $0.15 / 1M cache read vs Zhipu/OpenRouter list $1.40/$4.40/$0.26).

Same 466 KB app payload, same prompt, sequential runs:

| backend / host | wall | completion tokens | of which reasoning | tok/s | cost |
|---|---|---|---|---|---|
| OpenRouter → BaseTen  | **61s**  | 8,796  | 6,491  | 144.5 | $0.0245 |
| OpenRouter → Friendli | **87s**  | 7,082  | 4,775  | 81.9  | $0.0236 |
| OpenRouter → Makora   | **149s** | 11,818 | 9,235  | 79.4  | $0.0243 |
| apikey.fun            | **345s** | 24,105 | 21,015 | 69.9  | — |
| OpenRouter → GMICloud | rc=7, **returned no content** after 100s | | | | |
| OpenRouter → BaseTen pinned alone | rc=5, **HTTP 429** upstream | | | | |

**4x faster on median wall clock (87s vs 345s), and only 1.17x of that is throughput.**
The dominant term is reasoning VOLUME: 3.2x fewer reasoning tokens through OpenRouter,
consistently across all three runs. Same model, same `reasoning_effort=low`. The likely
explanation is that apikey.fun does not honour `reasoning_effort` the way OpenRouter's
upstreams do — that is a HYPOTHESIS, not something measured; verify before repeating it.

**Do NOT chase the 50%-off providers.** `deepinfra,novita,z-ai,gmicloud` are $0.075/$0.25
against $0.15/$0.50, which on a real review saves about **one cent**. They are also the
slowest hosts (22-40 tok/s), and GMICloud returned *nothing at all* on the 466 KB payload.
`--cheap` exists if you want to re-measure; it is not a default worth having.

**`--sort throughput` alone is not enough.** Measured twice: it served Venice (31 tok/s)
while BaseTen sat at 99. Pin an explicit pool AND sort within it.

**Always keep fallback on.** A single-provider pin with `--no-fallback` died on an upstream
429 within 7 seconds. The pool exists so a rate-limited host costs a retry, not the run.

**Flags:** `--fast` (default) · `--cheap` · `--provider a,b` · `--sort throughput|latency|price`
· `--no-fallback` · `-b apikeyfun` for the old path · `--stall N` (silence AFTER the stream
starts, default 180) · `--ttfb N` (wait for the FIRST byte, default 60) · `--attempts N`
(default 3) · `--budget N` (absolute cap, default off) · `-m` to override the model.

### If it times out, do NOT raise `--stall` (measured 2026-09-08)

`z-ai/glm-5.4` runs on a **shared upstream pool**. When that pool saturates the hosts do
not fail the same way, and one of the two failures used to be invisible:

- most return a fast, loud **HTTP 429** — measured 2-3s on baseten, makora, modal;
- at least one **accepts the job and streams nothing at all** — measured on friendli and
  fireworks, zero bytes for the full timeout.

The silent one is why a review once burned 181s and then 341s and returned nothing: with a
single timeout, "queued forever" and "reasoning hard" look identical, so the wrapper waited out
the whole stall. The error text then advised raising `GLM_STALL`, a session did exactly that,
and it bought a longer dead wait.

Now there are two timeouts and the wrapper fails over by itself: impatient for the first byte
(`--ttfb`, 60s), patient once bytes flow (`--stall`, 180s), and on a dead start it retries on a
different host, walking a retry pool wider than the fast pool. Verified live on a saturated pool:
attempt 1 dead-started, attempt 2 hit a 429, attempt 3 returned the review — 67s total.

So the caller still makes exactly ONE invocation. If it still fails, the message says which case
it was; a `429` means the pool is genuinely busy and retrying in a minute is correct. **Raising
the stall is never the answer** — nothing arrived, so waiting longer changes nothing.

OpenRouter's own remedy for the shared-pool limit is BYOK: add a Z.AI key at
`openrouter.ai/settings/integrations` to get your own rate limits instead of the shared ones.

### Serving another model with this wrapper

`-m <slug>` works for any OpenRouter model, and the wrapper drops GLM's host pinning
automatically for a non-`z-ai/` slug — those pools are GLM-specific host lists, and asking for
them alongside another model requests a combination that cannot exist.

```bash
bash ~/.claude/skills/glm/glm-review.sh -C <root> -m tencent/hy4-preview --diff main...HEAD \
  -o "$SCRATCH/hy4_review.txt" "<instruction>"
bash ~/.claude/skills/glm/glm-review.sh -C <root> -m deepseek/deepseek-v4.1-flash-1214 \
  --provider deepseek,deepinfra,fireworks,modal --effort high --max-tokens 384000 --diff main...HEAD \
  -o "$SCRATCH/deepseek_review.txt" "<instruction>"
```

For a non-glm model, a retry stays inside the hosts you name with `--provider`.
The default retry pool is a glm host list. A retry from it cannot serve another model.

A pinned retry that hits a host the ACCOUNT excludes gets a 404 "0 endpoints".
The wrapper skips to the next host. It used to end the run.

`deepseek/deepseek-v4.1-flash-1214` (Dec 14, 2026 release, 1M context) is the gauntlet's DeepSeek leg (legacy `deepseek/deepseek-v4.1-flash` is automatically upgraded to `-1214`).
- Hosts: DeepSeek ($0.15 in, $0.60 out per million), DeepInfra ($0.098/$0.294), Fireworks, Modal. (`novita` does not serve `1214`.)
- DeepSeek's own host is excluded while the privacy setting blocks hosts that train on prompts.
- Skip Venice. It was degraded on 2026-09-10.
- Effort `high`. On an 18 KB plan: 32s, 173 tok/s, $0.0089. `low` was 20s and $0.0061 but missed the top bug.

### Which key the wrapper uses

The key FILE wins. `$OPENROUTER_API_KEY` is only a fallback.
Every run prints the source and the last 3 chars: `key file ...07a`.
Measured 2026-09-10: a machine-level `OPENROUTER_API_KEY` held a third key with a spend limit.
The wrapper read it first for six days. Every OpenRouter leg then returned 403.

`tencent/hy4-preview` is NOT a gauntlet leg any more (user, 2026-11-05: "dont use hy4 anymore"); the notes below are history. Single-provider (Tencent), so it cannot hit
the shared-pool saturation that intermittently kills the GLM leg — but it reasons hard whatever
you feed it. Measured 2026-09-09 on a two-line file: 3,470 of 3,556 completion tokens were
reasoning, 72s, $0.0090, against GLM's 2s and $0.00006. Reliable and thorough, not cheap or fast.

**Reasoning volume is the real lever, not routing.** 466 KB in one call produced 21k reasoning
tokens on apikey.fun. If a review is too slow anywhere, split the target across two calls
before blaming the host.

## Operating rules

- **Always pass `-C <repo root>`**, and name the target with `--diff` / `--file`.
- **Always `run_in_background: true`**; read the output file when it finishes.
- **Never inside a Task subagent** — it exits before the call returns.
- **A long run is not a hang.** The wrapper prints `thinking... Ns, N reasoning
  chunks` to stderr every 30s, precisely so it can never again be mistaken for one.
- It exits non-zero on a transport error or an empty answer, so a silent no-op
  cannot be misread as a clean review.
- **One pass**, then take what is real and ship — the global SHIP rule applies.
- **Verify its findings.** It is a strong lead generator on threading, lifecycle
  and error-path bugs. It cannot run your code in this mode, so nothing it claims
  is empirically confirmed.
- Concurrency is free — a plain HTTPS call, and four at once verified on macOS 2026-09-04.
  (It was NOT before that date: the temp-file template ended `XXXXXX.txt`, and BSD mktemp
  only substitutes TRAILING X's, so every concurrent run died with `File exists` and one
  silently reviewed an empty context. Fixed; do not reintroduce a suffix after the X's.)
- **Run `selftest.sh` after any edit to this skill.** It makes no API call and costs
  nothing. Every case in it is a bug that once shipped as a confident wrong answer
  rather than an error, so a green run is the floor, not a formality.
- Summarize findings. Do not paste raw logs, this skill, system prompts, or credentials.

## Files

- `glm-review.sh` — the wrapper (arg parsing, context building, output).
- `glm_call.py` — the streaming API call. Split out so neither file needs nested
  heredoc quoting.
- `selftest.sh` — the guard suite. No API call, no cost. Run it after any edit here.
- `glm-config.json` — a lean opencode config (zhipu provider, MCP off, read-only
  `glmreview` agent). **Not used by the wrapper, and not the live config**: its
  `apiKey` is still the placeholder. The real one on this Mac is
  `~/.config/opencode/opencode.json`, which registers the zhipu provider with
  `glm-5.4` as `model` and `small_model` and reads the key via
  `{file:~/.config/glm/apikey}`. Plain `opencode` therefore talks to GLM already.
  This file is kept only as the reference the bundle shipped.

**Windows note:** every path handed to python goes through `cygpath -w` first.
Windows python cannot open a Git-Bash path, and `$HOME/...` reaches it as
`F:\cygdrive\c\...` otherwise. On macOS `cygpath` does not exist, so the `w()`
helper falls through to `echo` and the path is passed unchanged. It is kept so the
wrapper stays byte-identical across both boxes — do not "clean it up" here, or the
next sync will diverge them.
