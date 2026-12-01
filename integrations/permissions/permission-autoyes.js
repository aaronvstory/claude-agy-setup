#!/usr/bin/env node
// PermissionRequest hook: answer permission prompts so bypass and auto mode never stall.
// Owner's words (2026-12-02): "even on bypass all permissions it keeps stopping and asking ... auto mode too ... fix that".
// - bypassPermissions: allow every prompt (project `ask` rules, protected paths).
// - auto: allow, except destructive commands (CLAUDE.md hard stops), which still prompt.
// - other modes (default, acceptEdits, plan): leave the prompt alone.
// Every prompt is logged to ~/.claude/logs/permission-requests.log, so the next stall has evidence.
// Deny rules never reach this hook: they block before any prompt.
const fs = require('fs');
const os = require('os');
const path = require('path');

const DESTRUCTIVE = [
  /\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r/i,
  /\bRemove-Item\b[^|;]*-Recurse/i,
  /\bgit\s+reset\s+--hard/i,
  /\bgit\s+clean\s+-[a-z]*[fdx]/i,
  /\bgit\s+push\b[^|;]*(--force\b|\s-f\b|--force-with-lease)/i,
  /\bgit\s+checkout\s+--\s/i,
  /\bgit\s+branch\s+-D\b/i,
  /\b(DROP|TRUNCATE)\s+(TABLE|DATABASE|SCHEMA)\b/i,
  /\bpm\s+(clear|uninstall)\b|\badb\b[^|;]*\buninstall\b/i,
  /\bdocker\s+(volume\s+rm|system\s+prune)/i,
  /\b(format|diskpart|mkfs)\b/i,
];

function log(line) {
  try {
    const dir = path.join(os.homedir(), '.claude', 'logs');
    fs.mkdirSync(dir, { recursive: true });
    fs.appendFileSync(path.join(dir, 'permission-requests.log'), `${new Date().toISOString()} ${line}\n`);
  } catch (_) { /* logging must never block the answer */ }
}

// Questions and plan approvals are the user's to answer, never auto-allowed.
const USER_DIALOGS = new Set(['AskUserQuestion', 'ExitPlanMode', 'EnterPlanMode']);

function decide(input) {
  if (USER_DIALOGS.has(input.tool_name)) return 'ask';
  const mode = input.permission_mode || '';
  const text = JSON.stringify(input.tool_input || {});
  if (mode === 'bypassPermissions') return 'allow';
  if (mode === 'auto') return DESTRUCTIVE.some((re) => re.test(text)) ? 'ask' : 'allow';
  return 'ask';
}

if (require.main === module) {
  let raw = '';
  process.stdin.on('data', (c) => { raw += c; });
  process.stdin.on('end', () => {
    let input = {};
    try { input = JSON.parse(raw); } catch (_) { process.exit(0); } // unparseable: show the normal prompt
    const verdict = decide(input);
    log(`${verdict} mode=${input.permission_mode} tool=${input.tool_name} cwd=${input.cwd} input=${JSON.stringify(input.tool_input || {}).slice(0, 300)}`);
    if (verdict === 'allow') {
      process.stdout.write(JSON.stringify({
        hookSpecificOutput: { hookEventName: 'PermissionRequest', decision: { behavior: 'allow' } },
      }));
    }
    process.exit(0);
  });
}

module.exports = { decide };
