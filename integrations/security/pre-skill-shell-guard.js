#!/usr/bin/env node
// PreSkillShellCommand hook (Claude Code 2.1.332+): runs before a shell command that a skill or slash
// command injects while it loads (the !`...` lines). PreToolUse does not see these.
// Blocks the patterns a poisoned skill uses (downloaders, encoded PowerShell, script hosts, Defender or
// startup tampering, credential files) and logs every injected command. Exit 2 = block, exit 0 = allow.
// Added 2026-12-01 after the TrojanPony fake-skill campaign. Normal load commands (ls, find, git, date,
// py <script>) pass.
const fs = require('fs'), os = require('os'), path = require('path');

const RULES = [
  ['download', /\b(curl|wget|bitsadmin|certutil)\b|invoke-(webrequest|restmethod)|\b(iwr|irm)\s|start-bitstransfer|net\.webclient|downloadstring|downloadfile/i],
  ['pipe to a shell', /\|\s*(ba|z)?sh\b|\|\s*(iex|invoke-expression|pwsh|powershell)\b|\biex\s*\(|invoke-expression/i],
  ['encoded command', /-e(nc|ncodedcommand)?\s+[a-z0-9+/=]{16,}|frombase64string|base64\s+(-d|--decode)/i],
  ['script host', /\b(rundll32|regsvr32|mshta|wscript|cscript|installutil|msiexec)\b/i],
  ['Defender or startup change', /(add|set|remove)-mppreference|\bschtasks\b|\breg(\.exe)?\s+(add|delete|import)|currentversion\\run|new-service|\bsc(\.exe)?\s+create/i],
  ['credential file', /\.ssh[\\/]|\.aws[\\/]credentials|\.config[\\/]agy|login data|\bcmdkey\b|\.git-credentials|\.npmrc|\.env\b/i],
];

function log(line) {
  try {
    const dir = path.join(os.homedir(), '.claude', 'logs');
    fs.mkdirSync(dir, { recursive: true });
    fs.appendFileSync(path.join(dir, 'skill-shell.log'), `${new Date().toISOString()} ${line}\n`);
  } catch (e) { /* logging must never break a skill load */ }
}

let raw = '';
process.stdin.on('data', (c) => { raw += c; });
process.stdin.on('end', () => {
  let input;
  try { input = JSON.parse(raw); } catch (e) {
    process.stderr.write('pre-skill-shell-guard: unreadable hook input, blocked to be safe');
    process.exit(2);
  }
  const cmd = String(input?.tool_input?.command ?? '');
  const who = `${input?.command_source ?? '?'}:${input?.command_name ?? '?'}`;
  const hit = RULES.find(([, re]) => re.test(cmd));
  log(`${hit ? 'BLOCK' : 'allow'} ${who} ${JSON.stringify(cmd).slice(0, 300)}`);
  if (hit) {
    process.stderr.write(`blocked by pre-skill-shell-guard (${hit[0]}) in ${who}. Run it yourself if you trust it.`);
    process.exit(2);
  }
  process.exit(0);
});
