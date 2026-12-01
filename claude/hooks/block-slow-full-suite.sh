#!/bin/bash
# PreToolUse(Bash): refuse a full-suite pytest run unless it is explicitly the
# final gate. Enforced by the harness, not by Claude's judgement, because
# "I'll be faster next time" demonstrably does not hold.
#
# Allowed:  targeted files, a `-k` keyword sweep, or an explicit FINAL_GATE=1.
# Blocked:  bare `pytest tests/` and friends.
#
# `-k` is allowed because the project CLAUDE.md documents a keyword sweep over
# the touched surfaces ("pytest tests/ -q -k 'expand or queue'") as the thorough
# targeted option. It selects a subset, so it is not the thing this hook exists
# to stop, and blocking it left the documented advice unusable.
input=$(cat)
cmd=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))' 2>/dev/null)

case "$cmd" in
  *FINAL_GATE=1*) exit 0 ;;
esac

# A -k / --deselect selector makes this a filtered subset, not the full suite.
#
# grep, not a case glob: the shell-quoting variants of `-k "a or b"` cannot be
# written as case patterns without unbalancing a quote.
#
# NOT -m. pytest's marker flag shares its spelling with python's module flag, so
# allowing it whitelisted every `python -m pytest tests/` — i.e. the exact
# command this hook exists to block.
if printf '%s' "$cmd" | grep -qE '(^|[[:space:]])(-k|--deselect)([[:space:]]|=)'; then
  exit 0
fi

# A pytest invocation whose target is a whole directory (no specific test file).
if printf '%s' "$cmd" | grep -qE 'pytest([^|;&]*)[[:space:]](tests|similarity/tests)/?([[:space:]]|$)' \
   && ! printf '%s' "$cmd" | grep -qE 'tests/test_[A-Za-z0-9_]+\.py'; then
  cat <<'MSG' >&2
BLOCKED: full-suite pytest run.

Run only the test files your diff touches:
    .venv311/bin/python -m pytest tests/test_<touched>.py -q

Or sweep the affected surfaces by keyword (allowed, and usually enough):
    .venv311/bin/python -m pytest tests/ -q -k "expand or queue or provider"

The full suite is the FINAL gate before a merge, not a step between edits.
When it genuinely is that gate, prefix the command:
    FINAL_GATE=1 .venv311/bin/python -m pytest tests/ -q

Never pass -o addopts="" — it disables the parallel config and triples runtime.
MSG
  exit 2
fi
exit 0
