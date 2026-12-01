#!/usr/bin/env bash
# cli-autoupdate.sh - keep the AI CLIs we actually drive current, without ever asking.
#
# Wired to SessionStart. Two rules make "silent" safe rather than spooky:
#
#   1. It NEVER blocks the session. The whole thing is backgrounded and detached; Claude Code
#      does not wait for npm. A slow registry costs you nothing.
#   2. Silent means NO PROMPT, not NO RECORD. Every run appends to the log below, and a version
#      that actually moved is printed once so a behaviour change is never invisible. A CLI that
#      silently changed under a running project is exactly the kind of thing that wastes an
#      afternoon.
#
# Run it by hand any time: bash ~/.claude/scripts/cli-autoupdate.sh --now
LOG="$HOME/.claude/cli-autoupdate.log"
STAMP="$HOME/.claude/.cli-autoupdate-stamp"
INTERVAL=${CLI_UPDATE_INTERVAL_HOURS:-12}

# name:npm-package. opencode needs --allow-scripts or npm skips the postinstall that fetches the
# actual binary, leaving a package that installs "successfully" and cannot run.
PKGS="codex:@openai/codex opencode:opencode-ai"

log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" >> "$LOG"; }

# Once every INTERVAL hours, not on every single session start.
if [[ "${1:-}" != "--now" && -f "$STAMP" ]]; then
  last=$(cat "$STAMP" 2>/dev/null || echo 0)
  now=$(date +%s)
  (( now - last < INTERVAL * 3600 )) && exit 0
fi
date +%s > "$STAMP"

command -v npm >/dev/null 2>&1 || { log "npm not on PATH - skipped"; exit 0; }

changed=""
for entry in $PKGS; do
  bin="${entry%%:*}" ; pkg="${entry##*:}"
  command -v "$bin" >/dev/null 2>&1 || continue          # not installed here: not our business
  before="$("$bin" --version 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
  latest="$(npm view "$pkg" version 2>/dev/null)"
  [[ -n "$latest" && -n "$before" ]] || { log "$bin: version lookup failed - skipped"; continue; }
  [[ "$before" == "$latest" ]] && { log "$bin $before is current"; continue; }
  if npm i -g --allow-scripts="$pkg" "$pkg@latest" >>"$LOG" 2>&1; then
    after="$("$bin" --version 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
    # VERIFY, do not assume: npm exiting 0 is not the same as the new binary running.
    if [[ "$after" == "$latest" ]]; then
      log "$bin $before -> $after"
      changed="$changed $bin $before->$after"
    else
      log "$bin: npm reported success but --version still says ${after:-nothing} (wanted $latest)"
    fi
  else
    log "$bin: npm install failed, staying on $before"
  fi
done

[[ -n "$changed" ]] && echo "CLI updated:$changed"
exit 0
