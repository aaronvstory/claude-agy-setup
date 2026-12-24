#!/usr/bin/env bash
# selftest.sh - guards only. Makes NO API call and costs nothing, so it is safe to run any time.
# Every case here is a bug that once shipped and returned a confident wrong answer instead of an
# error: a bad --diff reviewed a one-line header, a typo'd -o was billed and wrote nothing, a
# reasoning chunk carrying content was dropped mid-report. Run it after any edit to this skill.
D="$(cd "$(dirname "$0")" && pwd)"
G="$D/glm-review.sh"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
printf 'def f(a,b):\n    return a/b\n' > "$TMP/tiny.py"
printf 'a\000b\n' > "$TMP/blob.bin"
DEAD="http://127.0.0.1:1/v1"        # connection refused instantly - a failure that costs nothing
# The --diff cases need a real repo. Build one here rather than assuming the skill was installed
# inside a working tree: extracted standalone, git would say "not a git repository" and the test
# would fail for the wrong reason, which teaches people to ignore a red self-test.
# cd, not `git -C`: native git.exe cannot resolve a Git-Bash /tmp path, the same reason the
# wrapper runs every path handed to python through cygpath.
( cd "$TMP" && git init -q && git -c user.email=t@t -c user.name=t commit -q --allow-empty -m base )
# A BIG diff, deliberately. Every guard below passed on small fixtures while silently rejecting
# real work: `printf "$BIG" | grep -q` under `set -o pipefail` returns 141 (SIGPIPE) because
# grep -q quits on the first match while printf is still writing. Small inputs finish writing
# first and never reproduce it. Measured on a 166 KB diff with 24 hunks that reported
# "no text hunks". Keep this fixture large enough to outrun the pipe buffer.
( cd "$TMP" && python3 - <<'PYGEN'
with open("big.py", "w") as f:
    for i in range(6000):
        f.write(f"def fn_{i}(a, b):\n    return a + b + {i}\n")
PYGEN
  git add big.py && git -c user.email=t@t -c user.name=t commit -q -m big )
fail=0

check() { # check <name> <expected-exit> <expected-substring> -- cmd...
  local name="$1" want="$2" msg="$3"; shift 4
  local out; out="$("$@" 2>&1)"; local got=$?
  if [[ "$got" == "$want" && "$out" == *"$msg"* ]]; then
    echo "ok   $name"
  else
    echo "FAIL $name (exit $got, wanted $want, looking for '$msg')"
    echo "$out" | head -3
    fail=1
  fi
}

# --- argument and context guards: every one must abort BEFORE a call is billed ---
check "bad --diff aborts"       2 "failed"           -- bash "$G" -C "$TMP" --diff no...pe     -o /dev/null x
check "empty --diff aborts"     2 "is empty"         -- bash "$G" -C "$TMP" --diff HEAD...HEAD -o /dev/null x
check "missing --file aborts"   2 "cannot read"      -- bash "$G" -C "$TMP" --file ghost.py    -o /dev/null x
check "binary --file aborts"    2 "NUL bytes"        -- bash "$G" -C "$TMP" --file blob.bin    -o /dev/null x
check "unwritable -o aborts"    2 "cannot write"     -- bash "$G" -C "$TMP" --file tiny.py -o /nope/x.md x
check "-o directory aborts"     2 "is a directory"   -- bash "$G" -C "$TMP" --file tiny.py -o "$TMP" x
check "no instruction aborts"   2 "no instruction"   -- bash "$G" -C "$TMP" --file tiny.py -o /dev/null
check "two instructions abort"  2 "two instructions" -- bash "$G" -C "$TMP" --file tiny.py -o /dev/null one two
check "bad backend aborts"      2 "unknown backend"  -- bash "$G" -C "$TMP" -b nope --file tiny.py x
check "missing key aborts"      3 "no API key"       -- env GLM_KEY_FILE=/nonexistent OPENROUTER_API_KEY= \
                                                          bash "$G" -C "$TMP" --file tiny.py x

# A large diff must survive the hunk check. This is the SIGPIPE regression: the guard reported
# "no text hunks" on a 166 KB diff that had 24 of them, blocking exactly the reviews that matter.
# It must reach the API call and fail at the DEAD endpoint (6), not abort as a bad diff (2).
check "big --diff passes hunk check" 6 "request failed" -- \
  env GLM_BASE_URL="$DEAD" bash "$G" -C "$TMP" --diff HEAD~1...HEAD -o /dev/null x

# A non-glm model must retry ONLY inside its own hosts. The default retry pool is a glm host list,
# so without the scoping a DeepSeek retry pinned baseten, which does not serve it. Read the pool
# the wrapper actually hands to python from a bash -x trace. No API call: the endpoint is dead.
check "non-glm model retries only its own hosts" 6 "GLM_OR_RETRY_POOL=deepseek,deepinfra" --   env GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214       --provider deepseek,deepinfra --file tiny.py -o /dev/null x
check "legacy deepseek-v4.1-flash upgrades to 1214" 6 "openrouter (deepseek/deepseek-v4.1-flash-1214)" --   env GLM_BASE_URL="$DEAD" bash "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash --file tiny.py -o /dev/null x
check "deepseek default pool and explicit --sort honoured" 6 "GLM_OR_SORT=price" --   env GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214 --sort price --file tiny.py -o /dev/null x
check "GLM_OR_PROVIDERS env does not leak into deepseek" 6 "GLM_OR_PROVIDERS=deepseek,deepinfra,fireworks,modal" --   env GLM_BASE_URL="$DEAD" GLM_OR_PROVIDERS=baseten,modal bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x
check "GLM_OR_PROVIDERS env does not leak into other models" 6 $'GLM_OR_PROVIDERS=\n+ GLM_OR_SORT=' --   env GLM_BASE_URL="$DEAD" GLM_OR_PROVIDERS=baseten,modal bash -x "$G" -C "$TMP" -m openai/gpt-4o --file tiny.py -o /dev/null x
check "explicit --provider beats env on other models" 6 "GLM_OR_PROVIDERS=openai" --   env GLM_BASE_URL="$DEAD" GLM_OR_PROVIDERS=baseten,modal bash -x "$G" -C "$TMP" -m openai/gpt-4o --provider openai --file tiny.py -o /dev/null x
check "deepseek mixed-case :nitro suffix keeps fast pool" 6 "GLM_OR_PROVIDERS=deepseek,deepinfra,fireworks,modal" --   env GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m DeepSeek/DeepSeek-V4.1-Flash-1214:nitro --file tiny.py -o /dev/null x
check "deepseek :free suffix clears paid host pool" 6 $'GLM_OR_PROVIDERS=\n+ GLM_OR_SORT=' --   env GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214:free --file tiny.py -o /dev/null x
check "apikeyfun mixed-case deepseek-v4.1-flash-1214 normalizes" 6 "apikeyfun (deepseek-v4.1-flash-1214)" --   env GLM_BASE_URL="$DEAD" GLM_API_KEY=sk-test-key bash "$G" -C "$TMP" -b apikeyfun -m DeepSeek-V4.1-Flash-1214 --file tiny.py -o /dev/null x
check "glm default max_tokens is 131072" 6 "GLM_MAX_TOKENS=131072" --   env -u GLM_MAX_TOKENS GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" --file tiny.py -o /dev/null x
check "deepseek default max_tokens is 384000" 6 "GLM_MAX_TOKENS=384000" --   env -u GLM_MAX_TOKENS -u GLM_REVIEW_EFFORT GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x
check "deepseek default effort is high" 6 "GLM_EFFORT=high" --   env -u GLM_MAX_TOKENS -u GLM_REVIEW_EFFORT GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x
check "explicit --max-tokens overrides default" 6 "GLM_MAX_TOKENS=200000" --   env -u GLM_MAX_TOKENS GLM_BASE_URL="$DEAD" bash -x "$G" -C "$TMP" -m deepseek/deepseek-v4.1-flash-1214 --max-tokens 200000 --file tiny.py -o /dev/null x

# The dedicated key FILE must beat the generic OPENROUTER_API_KEY env var. A machine-level copy
# of that env var once held a different key with a spend limit, and it silently won for six days.
# The context line names the source and the last 3 chars, so read the winner from there.
printf 'sk-or-v1-FILEKEYfff' > "$TMP/or.key"
check "key file beats a stray env var" 6 "key file ...fff" --   env GLM_BASE_URL="$DEAD" GLM_KEY_FILE="$TMP/or.key" OPENROUTER_API_KEY=sk-or-v1-ENVKEYeee       bash "$G" -C "$TMP" --file tiny.py -o /dev/null x
check "env var still works with no key file" 6 "key env" --   env GLM_BASE_URL="$DEAD" GLM_KEY_FILE=/nonexistent OPENROUTER_API_KEY=sk-or-v1-ENVKEYeee       bash "$G" -C "$TMP" --file tiny.py -o /dev/null x

# DeepSeek on apikeyfun prefers ~/.config/glm/apikey-deepseek (then GLM_DEEPSEEK_API_KEY),
# falling back to shared apikey / GLM_API_KEY; an explicit GLM_KEY_FILE disables env/file fallbacks.
mkdir -p "$TMP/fakehome/.config/glm" "$TMP/fallbackhome/.config/glm" "$TMP/fakehome/.claude/skills/glm" "$TMP/fallbackhome/.claude/skills/glm"
cp "$D/glm_call.py" "$TMP/fakehome/.claude/skills/glm/glm_call.py"
cp "$D/glm_call.py" "$TMP/fallbackhome/.claude/skills/glm/glm_call.py"
printf 'sk-glm-key-111' > "$TMP/fakehome/.config/glm/apikey"
printf 'sk-ds-key-222'  > "$TMP/fakehome/.config/glm/apikey-deepseek"
printf 'sk-shared-333'  > "$TMP/fallbackhome/.config/glm/apikey"
check "apikeyfun deepseek uses apikey-deepseek over apikey" 6 "key file ...222" -- \
  env -u GLM_KEY_FILE -u GLM_DEEPSEEK_API_KEY -u GLM_API_KEY HOME="$TMP/fakehome" GLM_BASE_URL="$DEAD" \
  bash "$G" -C "$TMP" -b apikeyfun -m deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x
check "apikeyfun glm still uses apikey (not apikey-deepseek)" 6 "key file ...111" -- \
  env -u GLM_KEY_FILE -u GLM_DEEPSEEK_API_KEY -u GLM_API_KEY HOME="$TMP/fakehome" GLM_BASE_URL="$DEAD" \
  bash "$G" -C "$TMP" -b apikeyfun -m glm-5.4 --file tiny.py -o /dev/null x
check "apikeyfun deepseek GLM_DEEPSEEK_API_KEY beats fallback apikey" 6 'key env $GLM_DEEPSEEK_API_KEY ...444' -- \
  env -u GLM_KEY_FILE -u GLM_API_KEY HOME="$TMP/fallbackhome" GLM_DEEPSEEK_API_KEY=sk-env-ds-444 GLM_BASE_URL="$DEAD" \
  bash "$G" -C "$TMP" -b apikeyfun -m deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x
check "apikeyfun deepseek falls back to shared apikey when dedicated missing" 6 "key file (fallback) ...333" -- \
  env -u GLM_KEY_FILE -u GLM_DEEPSEEK_API_KEY -u GLM_API_KEY HOME="$TMP/fallbackhome" GLM_BASE_URL="$DEAD" \
  bash "$G" -C "$TMP" -b apikeyfun -m deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x
check "apikeyfun deepseek explicit GLM_KEY_FILE does not fall back to env" 3 "no API key" -- \
  env HOME="$TMP/fakehome" GLM_KEY_FILE=/nonexistent GLM_DEEPSEEK_API_KEY=sk-env-ds-444 GLM_API_KEY=sk-env-glm-555 GLM_BASE_URL="$DEAD" \
  bash "$G" -C "$TMP" -b apikeyfun -m deepseek-v4.1-flash-1214 --file tiny.py -o /dev/null x

# --- a failed run must not cost the user the report already sitting at -o ---
# tee truncates its target the moment the pipeline opens, so the output is staged and moved into
# place only on a real answer. Without that, one refused connection wipes yesterday's review.
echo "PREVIOUS REVIEW" > "$TMP/keep.md"
env GLM_BASE_URL="$DEAD" bash "$G" -C "$TMP" --file tiny.py -o "$TMP/keep.md" x >/dev/null 2>&1
if [[ "$(cat "$TMP/keep.md")" == "PREVIOUS REVIEW" ]]; then
  echo "ok   a failed run leaves the existing -o file intact"
else
  echo "FAIL a failed run destroyed the existing -o file"; fail=1
fi

# --- syntax ---
# cygpath -w for the same reason the wrapper needs it: Windows python cannot open a Git-Bash path.
PY="$(command -v python3 || command -v python)"
PYF="$(cygpath -w "$D/glm_call.py" 2>/dev/null || echo "$D/glm_call.py")"
if "$PY" -c "import ast,io,sys; ast.parse(io.open(sys.argv[1],encoding='utf-8').read())" "$PYF"; then
  echo "ok   glm_call.py parses"
else
  echo "FAIL glm_call.py syntax"; fail=1
fi

if bash -n "$G"; then echo "ok   glm-review.sh parses"; else echo "FAIL glm-review.sh syntax"; fail=1; fi

# The streaming stop-detection, against a loopback SSE stub. Still no API call and no cost, and it
# is the only way to reproduce "the stream stopped early but the report reads finished" on demand.
"$PY" "$(cygpath -w "$D/stubtest.py" 2>/dev/null || echo "$D/stubtest.py")" || fail=1

[[ $fail == 0 ]] && echo "--- all guards ok ---" || echo "--- FAILURES above ---"
exit $fail
