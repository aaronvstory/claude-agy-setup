#!/usr/bin/env node
// PreToolUse(Bash): block MSYS drive paths (/c/Users/..., /f/claude/...).
// Why: the Claude Code harness sets MSYS_NO_PATHCONV=1 for the Bash tool (it keeps adb device paths such as
// /data/local/tmp from being mangled). So Git Bash never converts /c/... for native Windows programs
// (curl, java, javac, python, node), and they fail with "file not found". The C:/... form works in BOTH
// bash builtins and native tools, so it is the one form to use. Recurring failure, user asked for a
// permanent fix on 2026-09-26.
let raw = '';
process.stdin.on('data', d => { raw += d; });
process.stdin.on('end', () => {
  let cmd = '';
  try { cmd = (JSON.parse(raw).tool_input || {}).command || ''; } catch (e) { process.exit(0); }
  // A single drive letter as the FIRST path segment, at a token start (space, quote, =, :, (, or line start).
  const m = cmd.match(/(^|[\s"'=(:])\/([a-zA-Z])\/[^\s"']*/m);
  if (!m) process.exit(0);
  const bad = m[0].slice(m[1].length);
  const good = m[2].toUpperCase() + ':/' + bad.slice(3);
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: {
      hookEventName: 'PreToolUse',
      permissionDecision: 'deny',
      permissionDecisionReason:
        `MSYS drive path "${bad}" found. MSYS_NO_PATHCONV=1 is set, so native Windows tools (curl, java, ` +
        `javac, python, node) receive it literally and fail. Use the Windows form "${good}" (forward ` +
        `slashes). It also works for cd, ls and every bash builtin.`,
    },
  }));
  process.exit(0);
});
