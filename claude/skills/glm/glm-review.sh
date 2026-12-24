#!/usr/bin/env bash
# glm-review.sh - model-diverse code review via Zhipu GLM, on OpenRouter by default.
#
# WHY THIS IS A SINGLE API CALL AND NOT THE AGENTIC opencode LOOP (root-caused 2026-08-29):
#   The first version drove opencode, which gives the model real read/grep/bash tools so it can explore
#   the repo itself. Lovely on a small repo, unusable on a real one. Measured against F:/claude/specter
#   by capturing opencode's own HTTP requests through a logging proxy:
#     - ONE agentic turn on a ~47 KB context = 220-270s, of which ~8,000-10,000 tokens are reasoning
#       and roughly THIRTY are actual content. The turn ends with "now verifying my claims" - i.e. it
#       only wants another tool call. Five such turns is twenty minutes and an empty report.
#     - That is the "stuck at the opencode banner" and the "89 bytes, no findings" both sessions hit.
#       It also explains why it looked great on a tiny repo and on ios-frida: fewer, cheaper turns.
#   The same review as ONE request with the source embedded: ~100s and a genuinely good findings list.
#   So we read the files here, in bash, and make one call. No tool loop, no exploration, no surprise.
#   The agentic driver is GONE, not hidden behind a flag: a path measured to hang on real repos is
#   not worth keeping as an option someone will eventually reach for. opencode itself stays installed
#   and the zhipu provider is registered, so GLM is still available interactively via `opencode`.
#
# DEFAULT MODEL: glm-5.4 (OpenRouter `z-ai/glm-5.4`, apikey.fun `glm-5.4`).
#   apikey.fun pricing: $0.60 / 1M input, $2.10 / 1M output, $0.15 / 1M cache read (vs official
#   Zhipu / OpenRouter $1.40 / $4.40 / $0.26).
#   reasoning_effort=low is honoured and is the default. thinking={"type":"disabled"} is IGNORED by
#   the gateway and reasoning_effort=minimal is REJECTED (accepts low/high/max). Do not re-try either.
#
# Usage:
#   glm-review.sh [-C REPO] [-o OUT] [--diff RANGE] [--file F]... [-m MODEL] [--effort E]
#                 [-b openrouter|apikeyfun|gemini] [--fast|--cheap] [--provider slug,slug]
#                 [--sort throughput|latency|price] [--no-fallback]
#                 [--stall SECS] [--ttfb SECS] [--attempts N] [--max-tokens N] [--budget SECS] "INSTRUCTION"
#   glm-review.sh [-C REPO] [-o OUT] -f PROMPT_FILE --file src.py
# Exit 0 on a real answer; non-zero on a transport error or an empty one.

set -uo pipefail

# Two backends, same wire format. openrouter additionally lets you pin WHICH host serves the
# request, which is the difference between a 2-minute review and a timeout - see --provider.
# SPEED IS THE POINT, not the sticker price (user directive 2026-09-04).
#
# GLM-5.4 spends much of its budget on reasoning tokens, so wall clock is throughput-bound.
# Pin an explicit fast pool for z-ai/glm-5.4 and let it fall back within the live hosts.
FAST_POOL="baseten,modal,friendli,crusoe,primeintellect"
CHEAP_POOL="primeintellect,inferact-vllm,z-ai"
# Put disjoint hosts (z-ai, inferact-vllm) first so retries 2 and 3 escape a saturated FAST_POOL.
RETRY_POOL="${GLM_OR_RETRY_POOL:-z-ai,inferact-vllm,$FAST_POOL}"

BACKEND="${GLM_BACKEND:-openrouter}"
MODEL="" ; EFFORT="${GLM_REVIEW_EFFORT:-}" ; EFFORT_SET=0
[[ -n "$EFFORT" ]] && EFFORT_SET=1
OR_PROVIDERS="${GLM_OR_PROVIDERS:-$FAST_POOL}" ; OR_SORT="${GLM_OR_SORT:-throughput}"
OR_FALLBACK="${GLM_OR_FALLBACK:-1}"   # fall back within the pinned pool, never outside it
STALL="${GLM_STALL:-180}" ; BUDGET="${GLM_BUDGET:-0}"
# TTFB guards the FIRST byte; STALL guards silence after the stream has started. One number could
# not do both: a host that accepts and never streams looked exactly like deep reasoning, so the
# wrapper waited out the whole stall and returned nothing. See the header of glm_call.py.
TTFB="${GLM_TTFB:-60}" ; ATTEMPTS="${GLM_OR_ATTEMPTS:-3}"
MAXTOK="${GLM_MAX_TOKENS:-}"   # completion budget, reasoning included; per-model default set below
REPO="$PWD" ; OUT="" ; DIFF="" ; PROMPT="" ; PROMPT_FILE=""
PROVIDER_SET=0   # did the caller name hosts explicitly via CLI flags?
SORT_SET=0       # did the caller set --sort explicitly via CLI flags?
FILES=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -C|--repo)        REPO="$2";        shift 2 ;;
    -o|--out)         OUT="$2";         shift 2 ;;
    -m|--model)       MODEL="$2";       shift 2 ;;
    --effort)         EFFORT="$2";      EFFORT_SET=1; shift 2 ;;
    -b|--backend)     BACKEND="$2";     shift 2 ;;
    --provider)       OR_PROVIDERS="$2"; BACKEND="openrouter"; PROVIDER_SET=1; shift 2 ;;
    --sort)           OR_SORT="$2";     BACKEND="openrouter"; SORT_SET=1; shift 2 ;;
    --fast)           OR_PROVIDERS="$FAST_POOL";  BACKEND="openrouter"; PROVIDER_SET=1; shift ;;
    --cheap)          OR_PROVIDERS="$CHEAP_POOL"; BACKEND="openrouter"; PROVIDER_SET=1; shift ;;
    --no-fallback)    OR_FALLBACK=0;    shift ;;
    --stall)          STALL="$2";       shift 2 ;;
    --ttfb)           TTFB="$2";        shift 2 ;;
    --attempts)       ATTEMPTS="$2";    shift 2 ;;
    --max-tokens)     MAXTOK="$2";      shift 2 ;;
    --budget)         BUDGET="$2";      shift 2 ;;
    --diff)           DIFF="$2";        shift 2 ;;
    --file)           FILES+=("$2");    shift 2 ;;
    -f|--prompt-file) PROMPT_FILE="$2"; shift 2 ;;
    -h|--help)        sed -n "2,40p" "$0"; exit 0 ;;
    *)  [[ -z "$PROMPT" ]] || { echo "glm-review: two instructions given ('$PROMPT' then '$1')." >&2
                                echo "glm-review: quote the whole instruction as ONE argument." >&2
                                exit 2; }
        PROMPT="$1"; shift ;;
  esac
done


KEY_FILE_FALLBACK="" ; KEY_ENV_FALLBACK=""
case "$BACKEND" in
  apikeyfun)
    BASE="${GLM_BASE_URL:-https://api.apikey.fun/v1}"
    MODEL="${MODEL:-${GLM_REVIEW_MODEL:-glm-5.4}}"
    MODEL_LOWER="$(printf '%s' "$MODEL" | tr '[:upper:]' '[:lower:]')"
    MODEL_BASE="${MODEL_LOWER%%:*}"
    case "$MODEL_BASE" in
      deepseek-flash|deepseek-v4.1-flash|deepseek-v4.1-flash-1017|deepseek-v4.1-flash-1214|deepseek/deepseek-v4.1-flash|deepseek/deepseek-v4.1-flash-1017|deepseek/deepseek-v4.1-flash-1214)
        MODEL="deepseek-v4.1-flash-1214" ;;
    esac
    if [[ "$(printf '%s' "$MODEL" | tr '[:upper:]' '[:lower:]')" == deepseek* ]]; then
      if [[ -n "${GLM_KEY_FILE:-}" ]]; then
        KEY_FILE="$GLM_KEY_FILE"
        KEY_ENV=""
      else
        KEY_FILE="$HOME/.config/glm/apikey-deepseek"
        KEY_ENV="GLM_DEEPSEEK_API_KEY"
        KEY_FILE_FALLBACK="$HOME/.config/glm/apikey"
        KEY_ENV_FALLBACK="GLM_API_KEY"
      fi
    else
      KEY_FILE="${GLM_KEY_FILE:-$HOME/.config/glm/apikey}"
      KEY_ENV="GLM_API_KEY"
    fi ;;
  openrouter|or)
    BACKEND=openrouter
    BASE="${GLM_BASE_URL:-https://openrouter.ai/api/v1}"
    # Same model, different slug namespace.
    MODEL="${MODEL:-${GLM_REVIEW_MODEL:-z-ai/glm-5.4}}"
    MODEL_LOWER="$(printf '%s' "$MODEL" | tr '[:upper:]' '[:lower:]')"
    MODEL_BASE="${MODEL_LOWER%%:*}"
    MODEL_SUFFIX="${MODEL_LOWER#"$MODEL_BASE"}"
    case "$MODEL_BASE" in
      deepseek-flash|deepseek-v4.1-flash|deepseek-v4.1-flash-1017|deepseek-v4.1-flash-1214|deepseek/deepseek-v4.1-flash|deepseek/deepseek-v4.1-flash-1017|deepseek/deepseek-v4.1-flash-1214)
        MODEL="deepseek/deepseek-v4.1-flash-1214${MODEL_SUFFIX}" ;;
    esac
    KEY_FILE="${GLM_KEY_FILE:-$HOME/.config/glm/openrouter.key}"
    KEY_ENV="OPENROUTER_API_KEY" ;;
  gemini)
    # Gemini runs through agy on the user's Google sign-in (Ultra plan), never the API key.
    # User, 2026-11-30: "it all needs to be on the ultra plan everywhere for gauntlet and for the windows box".
    # Read-only by --mode plan (see run_agy). Default headless mode stopped denying edits in agy
    # 1.5.21: it created a file when asked (tested 2026-12-01, Mac and the Windows box).
    AGY="$(command -v agy || echo "$HOME/.local/bin/agy")"
    # agy model ids carry the effort: gemini-4-neon-low|medium|high|xhigh (`agy models`).
    case "$EFFORT" in low|medium|high|xhigh) ;; *) EFFORT=high ;; esac
    MODEL="${MODEL:-gemini-4-neon-$EFFORT}"
    KEY_FILE=/dev/null ; KEY_ENV=UNUSED_AGY_SIGNIN
    ;;
  *) echo "glm-review: unknown backend '$BACKEND' (apikeyfun | openrouter | gemini = agy sign-in)" >&2; exit 2 ;;
esac
# head -n1: a key file with a trailing comment line would otherwise be concatenated INTO the key
# and spend a round-trip earning a 401.
# The fast/retry pools are GLM-specific HOST lists. A different model lives on different hosts
# entirely - tencent/hy4-preview is served by exactly one (Tencent) - so pinning glm's pool would
# ask OpenRouter for a combination that cannot exist, and every request would fail. Drop the pins
# for a non-z-ai model unless the caller named hosts on purpose.
MODEL_LOWER="$(printf '%s' "$MODEL" | tr '[:upper:]' '[:lower:]')"
MODEL_BASE="${MODEL_LOWER%%:*}"
MODEL_SUFFIX="${MODEL_LOWER#"$MODEL_BASE"}"
if [[ "$BACKEND" == openrouter && -n "$MODEL" && "$MODEL_BASE" != z-ai/* ]]; then
  if [[ "$MODEL_BASE" == "deepseek/deepseek-v4.1-flash-1214" ]] && \
     [[ -z "$MODEL_SUFFIX" || "$MODEL_SUFFIX" == ":nitro" || "$MODEL_SUFFIX" == ":floor" ]]; then
    [[ "$PROVIDER_SET" == 0 ]] && OR_PROVIDERS="deepseek,deepinfra,fireworks,modal"
    [[ "$SORT_SET" == 0 ]] && OR_SORT="throughput"
  else
    [[ "$PROVIDER_SET" == 0 ]] && OR_PROVIDERS=""
    [[ "$SORT_SET" == 0 ]] && OR_SORT=""
  fi
  # The default retry pool is ALSO a glm host list. Without this, a retry for another model pins
  # a glm host (baseten, makora...) that does not serve it, and the retry cannot succeed.
  # For a non-glm model, retry only inside the hosts named for that model.
  [[ -z "${GLM_OR_RETRY_POOL:-}" ]] && RETRY_POOL="$OR_PROVIDERS"
fi

# Completion budget (reasoning included) + default reasoning effort per model.
# Keep caps high enough that reasoning never exhausts the budget or forces an effort downgrade:
# - DeepSeek V4.1 Flash 1214 supports 393,216 completion tokens across all four pool hosts
#   (deepseek, deepinfra, fireworks, modal) -> default 384000 + effort high.
# - Zhipu GLM-5.4 supports 131,072+ across every endpoint (incl. z-ai/fp8 retry host) -> default 131072.
if [[ -z "$MAXTOK" ]]; then
  case "$MODEL_BASE" in
    deepseek/deepseek-v4.1-flash-1214|deepseek-v4.1-flash-1214) MAXTOK="384000" ;;
    *) MAXTOK="131072" ;;
  esac
fi
if [[ "$EFFORT_SET" == 0 && -z "$EFFORT" ]]; then
  case "$MODEL_BASE" in
    deepseek/deepseek-v4.1-flash-1214|deepseek-v4.1-flash-1214) EFFORT="high" ;;
    *) EFFORT="low" ;;
  esac
fi

# The dedicated key FILE wins. The env var is only a fallback.
# Measured 2026-09-10: OPENROUTER_API_KEY is a GENERIC name, and a machine-level copy on this box
# held a third key set for some other tool. The wrapper read it first, so every run for six days
# used that key - until its spend limit made every OpenRouter leg return 403. The key file, and a
# fresh key the user made, were never touched. Specific config must beat a generic env var.
KEY="" ; KEY_SRC=""
if [[ -r "$KEY_FILE" ]]; then
  KEY="$(head -n1 "$KEY_FILE" | tr -d "[:space:]")" ; KEY_SRC="file"
fi
if [[ -z "$KEY" && -n "${KEY_ENV:-}" && -n "${!KEY_ENV:-}" ]]; then
  KEY="${!KEY_ENV}" ; KEY_SRC="env \$$KEY_ENV"
fi
if [[ -z "$KEY" && -n "${KEY_FILE_FALLBACK:-}" && -r "$KEY_FILE_FALLBACK" ]]; then
  KEY="$(head -n1 "$KEY_FILE_FALLBACK" | tr -d "[:space:]")" ; KEY_SRC="file (fallback)"
fi
if [[ -z "$KEY" && -n "${KEY_ENV_FALLBACK:-}" && -n "${!KEY_ENV_FALLBACK:-}" ]]; then
  KEY="${!KEY_ENV_FALLBACK}" ; KEY_SRC="env \$$KEY_ENV_FALLBACK"
fi

[[ -d "$REPO" ]] || { echo "glm-review: not a directory: $REPO" >&2; exit 2; }
if [[ -n "$PROMPT_FILE" ]]; then
  [[ -r "$PROMPT_FILE" ]] || { echo "glm-review: cannot read $PROMPT_FILE" >&2; exit 2; }
  PROMPT="$(cat "$PROMPT_FILE")"
fi
[[ -n "$PROMPT" ]] || { echo "glm-review: no instruction given" >&2; exit 2; }
[[ "$BACKEND" == gemini ]] && { KEY="agy-signin" ; KEY_SRC="agy Google sign-in (Ultra), no API key"; }
case "$KEY" in
  ""|PUT-YOUR-APIKEY-FUN-KEY-HERE)
    echo "glm-review: no API key for backend '$BACKEND'. Put it in $KEY_FILE" >&2; exit 3 ;;
esac
PY="$(command -v python3 || command -v python)"
[[ -n "$PY" ]] || { echo "glm-review: python not found" >&2; exit 4; }

ORIG_PWD="$PWD"
cd "$REPO" || exit 2

# Build the context: the diff, and/or whole files WITH LINE NUMBERS so file:line citations are real.
# BSD mktemp (macOS) only substitutes TRAILING X's, so a "...XXXXXX.txt" template creates a file
# named literally that -- and every CONCURRENT run then dies with "File exists". Measured here
# 2026-09-04 when three reviews launched together: two aborted and one silently reviewed nothing.
# Keep the X's last, and add the pid so a collision is impossible either way.
CTX="$(mktemp "${TMPDIR:-/tmp}/glm-ctx-$$-XXXXXXXX")" || {
  echo "glm-review: could not create a temp file in ${TMPDIR:-/tmp}" >&2; exit 2; }
trap 'rm -f "$CTX"' EXIT INT TERM
if [[ -n "$DIFF" ]]; then
  # Appending the header and the diff TOGETHER, with 2>/dev/null, hid two failures at once: a bad
  # range or a non-repo $REPO produced no diff, yet the header alone made $CTX non-empty, so the
  # guard below passed and the model was asked to review one line of text. It answers anyway.
  # stdout ONLY. Merging stderr in (2>&1) made a stderr-only warning - submodule notices, pathspec
  # warnings - count as diff content, so the empty test below passed and the model was billed to
  # review one line of warning text. On failure, re-run just for the message; that path is rare.
  if ! DIFF_OUT="$(git diff "$DIFF" 2>/dev/null)"; then
    echo "glm-review: 'git diff $DIFF' failed in $REPO: $(git diff "$DIFF" 2>&1 >/dev/null)" >&2
    exit 2
  fi
  if [[ -z "$DIFF_OUT" ]]; then
    echo "glm-review: 'git diff $DIFF' is empty - nothing to review" >&2; exit 2
  fi
  # A commit touching only binaries diffs to "Binary files a/x and b/x differ" - non-empty, so the
  # test above passes, and the model is billed to review one notice line. No @@ hunk anywhere means
  # there is no source text in this diff at all, whatever else it says.
  # Herestring, NOT `printf ... | grep -q`. Under `set -o pipefail` grep -q exits on the first
  # match and SIGPIPEs the still-writing printf, so the PIPELINE reports 141 even though the
  # match succeeded -- and `if !` then fires this guard. It only bites when the input is big
  # enough that printf is still writing when grep quits, i.e. exactly the large diffs that
  # matter. Measured 2026-09-04: a 166 KB diff with 24 hunks reported "no text hunks".
  if ! grep -q '^@@' <<<"$DIFF_OUT"; then
    echo "glm-review: 'git diff $DIFF' has no text hunks (binary or rename-only) - nothing to review" >&2
    exit 2
  fi
  { echo "=== git diff $DIFF ==="; printf '%s

' "$DIFF_OUT"; } >> "$CTX"
fi
if (( ${#FILES[@]} )); then
  for f in "${FILES[@]}"; do
    # Paths are repo-relative because we already cd'd into $REPO. A path the CALLER wrote
    # relative to its own cwd would otherwise die here (or, worse, silently match a same-named
    # file inside the repo). Try the repo first, then the original cwd, then give up loudly.
    [[ -r "$f" ]] || [[ ! -r "$ORIG_PWD/$f" ]] || f="$ORIG_PWD/$f"
    [[ -r "$f" ]] || { echo "glm-review: cannot read $f (tried $REPO and $ORIG_PWD)" >&2; exit 2; }
    # awk line-numbers a .pyc as cheerfully as a .py. If stripping NULs changes the size, it is
    # binary, and sending it buys a confident review of nothing.
    if [[ "$(LC_ALL=C tr -d '\0' < "$f" | wc -c)" != "$(wc -c < "$f")" ]]; then
      echo "glm-review: $f contains NUL bytes (binary) - refusing to send it as source" >&2; exit 2
    fi
    { echo "=== $f ==="; awk '{printf "%5d  %s\n", NR, $0}' "$f"; echo; } >> "$CTX"
  done
fi
# If the caller named a target, an empty context is a BUG, not "answer from the instruction".
# Returning a plausible-looking review of nothing is the worst possible failure here.
if [[ -n "$DIFF" ]] || (( ${#FILES[@]} )); then
  [[ -s "$CTX" ]] || { echo "glm-review: context is EMPTY although --diff/--file was given." >&2
                       echo "glm-review: refusing to send a review request with no source." >&2
                       exit 2; }
else
  [[ -s "$CTX" ]] || echo "(no diff or files supplied - answer from the instruction alone)" >> "$CTX"
fi
# Name the key SOURCE and its last 3 chars on every run. Which key was in use stayed invisible
# for six days; this line makes a wrong key obvious on the very first run.
echo "glm-review: context $(wc -c < "$CTX" | tr -d ' ') bytes -> $BACKEND ($MODEL) · key ${KEY_SRC} ...${KEY: -3}" >&2

# Windows python cannot open a Git-Bash path (/cygdrive/c/..., /tmp/...), so every path handed to it
# must go through cygpath -w first. This bit us once: $HOME/... reached python as
# F:\cygdrive\c\... and it could not open the file.
w() { cygpath -w "$1" 2>/dev/null || echo "$1"; }

run() {
  if [[ "$BACKEND" == gemini ]]; then run_agy; return; fi
  GLM_PROMPT="$PROMPT" GLM_CTX_FILE="$(w "$CTX")" GLM_MODEL="$MODEL" GLM_EFFORT="$EFFORT" \
  GLM_KEY="$KEY" GLM_BASE="$BASE" GLM_OR_PROVIDERS="$OR_PROVIDERS" GLM_OR_SORT="$OR_SORT" \
  GLM_STALL="$STALL" GLM_BUDGET="$BUDGET" GLM_OR_FALLBACK="$OR_FALLBACK"   GLM_TTFB="$TTFB" GLM_OR_RETRY_POOL="$RETRY_POOL" GLM_OR_ATTEMPTS="$ATTEMPTS" GLM_MAX_TOKENS="$MAXTOK" \
  "$PY" "$(w "$HOME/.claude/skills/glm/glm_call.py")"
}

# agy takes the brief as an argument and reads the context from the file itself, so a big diff never
# hits the Windows 32 KB command-line limit. GEMINI_API_KEY is removed so agy cannot bill credits.
run_agy() {
  local out rc
  # --mode plan keeps it read-only: since agy 1.5.21 headless default mode WRITES files (tested
  # 2026-12-01). Plan mode is ignored under --disable-slash-commands, so that flag is gone; the fixed
  # first words keep a brief that starts with "/" from expanding as a slash command.
  out="$(env -u GEMINI_API_KEY "$AGY" --mode plan --model "$MODEL" \
           --add-dir "$(w "$(dirname "$CTX")")" --print-timeout 0 \
           -p="Read-only review task. $PROMPT

The material to review is in the file $(w "$CTX") (git diff and/or line-numbered files). Read that
whole file first. You may read other files in this repository. Do not edit files and do not run shell
commands: both are blocked here and a blocked tool ends the review with no output." 2>&1)"; rc=$?
  printf '%s\n' "$out"
  if (( rc != 0 )) || [[ -z "$out" ]] || grep -q '^jetski: no output produced' <<<"$out"; then
    echo "glm-review: agy review failed (exit $rc)" >&2; return 5
  fi
}

if [[ -n "$OUT" ]]; then
  # Check writability BEFORE spending the API call: a typo'd -o path used to mean billed, no file.
  # Check writability WITHOUT touching the file. `: > "$OUT"` truncated it first, so a run that then
  # failed (5/6/7/8) had already destroyed yesterday's good review at that path - a saved API call
  # paid for with the user's data. Note -e/-w rather than -f: `-o /dev/null` is a legitimate target
  # and is not a regular file.
  if [[ -d "$OUT" ]]; then
    echo "glm-review: -o $OUT is a directory" >&2; exit 2
  elif [[ -e "$OUT" ]]; then
    [[ -w "$OUT" ]] || { echo "glm-review: cannot write $OUT" >&2; exit 2; }
  else
    [[ -w "$(dirname "$OUT")" ]] || { echo "glm-review: cannot write $OUT - fix the path before spending a call" >&2
                                      exit 2; }
  fi
  # tee TRUNCATES its target the instant the pipeline opens, so writing straight to $OUT destroys a
  # previous report even on a run that fails before producing one byte. Stage the output, then move
  # it into place only once there is something worth keeping. A character device or fifo (-o
  # /dev/null, -o >(cmd)) is written through directly: moving over one would replace the node.
  if [[ -c "$OUT" || -p "$OUT" ]]; then
    STAGE="$OUT"
  else
    STAGE="$(mktemp "${TMPDIR:-/tmp}/glm-out-$$-XXXXXXXX")" || {
      echo "glm-review: could not stage output in ${TMPDIR:-/tmp}" >&2; exit 2; }
    trap 'rm -f "$CTX" "$STAGE"' EXIT INT TERM
  fi
  run | tee "$STAGE"
  # Copy the WHOLE array first: PIPESTATUS is rebuilt by the next command, and that next command is
  # the assignment itself - so reading [0] then [1] separately makes [1] unbound under `set -u`.
  PS=( "${PIPESTATUS[@]}" )
  rc="${PS[0]}" ; tee_rc="${PS[1]}"
  # PIPESTATUS[0] alone reported only glm_call.py, so a tee that died mid-write (disk full,
  # permissions revoked) lost the review and still exited 0. The caller read that as success.
  [[ "$tee_rc" -eq 0 ]] || { echo "glm-review: tee failed writing $OUT - the review is lost" >&2
                             exit 2; }
  if [[ "$STAGE" != "$OUT" ]]; then
    # rc 0 is a complete answer and rc 8 a marked-truncated one; both are worth keeping. Anything
    # else is a transport failure with nothing to say, so leave whatever was already at $OUT alone.
    if [[ "$rc" -eq 0 || "$rc" -eq 8 ]]; then
      mv -f "$STAGE" "$OUT" || { echo "glm-review: could not move the review to $OUT" >&2; exit 2; }
    else
      echo "glm-review: run failed (exit $rc) - left $OUT untouched" >&2
    fi
  fi
  exit "$rc"
else
  run
fi
