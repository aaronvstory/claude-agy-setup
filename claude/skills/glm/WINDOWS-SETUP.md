# /glm on Windows (the Windows box) — setup and the 300s timeout

Written from the Mac on 2026-09-04. This box is **Windows**; commands below are for
**PowerShell** unless a block says Git Bash. `glm-review.sh` is a bash script, so it is
always *invoked* through Git Bash — but everything you set up is native Windows.

Paths on this box: `%USERPROFILE%` = `%USERPROFILE%`, which Git Bash sees as `~`.

---

## THE 300s TIMEOUT — root cause, read this first

`%USERPROFILE%\.claude\settings.json` on this box contains:

```json
"BASH_DEFAULT_TIMEOUT_MS": "300000"
```

**That is the 300 seconds.** When a session runs `glm-review.sh` in the FOREGROUND,
Claude Code's Bash tool kills it at that cap — every run, at the same number. A network
stall or an upstream cut would vary; a constant 300s is a harness cap.

The Mac never hit it because it sets no `BASH_DEFAULT_TIMEOUT_MS` and always backgrounds
the call. Its two apikey.fun runs took **345s and 395s and both succeeded** — both would
have been killed here while working perfectly. Nothing was ever wrong with the gateway.

**The fix: `run_in_background: true`.** SKILL.md says this twice. A backgrounded command
is not subject to the Bash tool timeout — launch it, keep working, read the output file
when it lands. Do NOT raise `BASH_DEFAULT_TIMEOUT_MS`; that papers over every other long
command on this box.

Switching to OpenRouter also makes the symptom vanish (61-149s fits under 300s) but that
is luck, not a fix. A bigger repo puts you straight back over the line. Background it.

---

## What OpenRouter is, since this box has never used it

`/glm` used to call `api.apikey.fun`. It now calls **OpenRouter**
(`https://openrouter.ai/api/v1`), which is a router in front of ~23 different companies
that all host the same model. You pick the model (`z-ai/glm-5.4`) and OpenRouter
picks the host, or you pin which hosts are allowed.

That matters because the hosts differ by **4x in speed** for identical output. Measured
here on a 466 KB payload:

| host | wall clock | tok/s | cost |
|---|---|---|---|
| BaseTen | 61s | 144.5 | $0.0245 |
| Friendli | 87s | 81.9 | $0.0236 |
| Makora | 149s | 79.4 | $0.0243 |
| apikey.fun (old default) | 345s | 69.9 | — |
| GMICloud (50% off) | **returned nothing at all** after 100s | | |

So `/glm` pins a pool of fast hosts for `z-ai/glm-5.4`: `baseten,modal,friendli,crusoe,primeintellect`,
falling back to `z-ai,inferact-vllm` on retry. On apikey.fun (`-b apikeyfun`), `glm-5.4` is $0.60/$2.10 per 1M credit (~$0.03 real on a 30 KB diff).

**`/codex` is unchanged and stays on apikey.fun** (`gpt-5.6-sol`, effort low). That model
is full price on OpenRouter and apikey.fun is better for it. Only `/glm` moved.

---

## Install

### 1. Pull (you already have the files if you ran `git pull` in `~/.claude`)

```powershell
cd $env:USERPROFILE\.claude
git pull
```

### 2. Put the OpenRouter key in place

The key is **not** in this repo, on purpose. Get it from the zip that came with this
handoff, or from https://openrouter.ai/settings/keys.

PowerShell — note `-NoNewline`, a trailing newline breaks the auth header:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.config\glm" | Out-Null
Set-Content -NoNewline -Path "$env:USERPROFILE\.config\glm\openrouter.key" `
            -Value 'sk-or-v1-PASTE_YOURS_HERE'
```

Lock it down to your account only:

```powershell
icacls "$env:USERPROFILE\.config\glm\openrouter.key" /inheritance:r /grant:r "$env:USERNAME:(F)"
```

Confirm it is one line with no trailing newline:

```powershell
(Get-Item "$env:USERPROFILE\.config\glm\openrouter.key").Length   # 73 for a standard key
```

### 3. Make the wrapper executable (Git Bash)

```bash
chmod +x ~/.claude/skills/glm/glm-review.sh
```

The old apikey.fun key still works via `-b apikeyfun` and lives at
`~/.config/glm/apikey`. It is a **different key** — apikey.fun scopes models per account
group, so the two are not interchangeable. Keep both.

On this box that file did not exist until 2026-09-04: the apikey.fun key had been
hardcoded in the old `glm-review.sh`, so `-b apikeyfun` would have exited 3. It is in
place now, one line, no trailing newline, ACL locked to this account.

---

## Verify

Git Bash, from any repo:

```bash
# 1. smoke test — should print "served by BaseTen" (or Makora/Friendli)
printf 'def f(a,b):\n    return a/b\n' > /tmp/tiny.py
bash ~/.claude/skills/glm/glm-review.sh -C /tmp --file /tmp/tiny.py -o /dev/null "one finding max"

# 2. a real branch diff — BACKGROUND THIS from Claude Code
bash ~/.claude/skills/glm/glm-review.sh -C "$(git rev-parse --show-toplevel)" \
  --diff main...HEAD -o glm_out.txt \
  "Review this diff for correctness, regressions, security and missing tests."
```

A healthy run prints on start:

```
glm-review: context 24480 bytes -> openrouter (z-ai/glm-5.4)
```

and on finish:

```
glm-review: 87s, 2026 reasoning chunks, 9428 answer chars, served by Friendli,
            7082 completion tokens (4775 reasoning), 81.9 tok/s, $0.02361
```

If the context line says a tiny number like `64 bytes`, your `--file` arguments did not
reach it — the wrapper now refuses to send in that case rather than "reviewing" nothing.

---

## Windows-specific notes

- **`cygpath -w` is load-bearing on this box and must stay.** Windows python cannot open
  a Git-Bash path; `$HOME/...` reaches it as `F:\cygdrive\c\...` otherwise. On macOS the
  same helper falls through to `echo`, so the file is byte-identical on both machines.
  Do not "clean it up".
- `python3` usually does not exist here; the wrapper falls back to `python`.
- Git Bash ships **GNU** mktemp, so the concurrency bug fixed on 2026-09-04 (BSD mktemp
  only substitutes *trailing* X's, which broke every concurrent `/glm` on macOS) never
  affected this box. The fix is harmless here.
- **Never run `/glm` inside a Task subagent** — the subagent exits before the HTTPS call
  returns.
- **`bash skills/glm/selftest.sh` after any edit to this skill.** No API call, no cost.
  It covers the argument guards and, through `stubtest.py`, drives `glm_call.py` against a
  loopback SSE stream to prove every "stream stopped early" path exits non-zero. Both were
  written after a fix round on this box found six real defects, four of which returned a
  confident wrong answer with exit 0 rather than an error.

## Flags

`--fast` (default) · `--cheap` (the slow 50%-off pool, for re-measuring only)
· `--provider baseten,makora` · `--sort throughput|latency|price` · `--no-fallback`
· `-b apikeyfun` (old gateway) · `--stall N` (silence after the stream starts, default 180)
· `--ttfb N` (wait for the FIRST byte, default 60) · `--attempts N` (default 3)
· `--budget N` (absolute wall-clock cap) · `-m MODEL`

**Never raise `--stall` because a run timed out.** The two timeouts exist because the model's
shared upstream pool can hand you a host that accepts the job and streams nothing; a longer stall
just lengthens a dead wait. The wrapper fails over to another host by itself. Measured 2026-09-08.

Two things measured the hard way: `--sort throughput` **alone is not enough** — twice it
served Venice (31 tok/s) over BaseTen (99), which is why an explicit pool is pinned. And
**keep fallback on** — a single pinned host died on an upstream HTTP 429 in seven seconds.
