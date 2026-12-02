#!/usr/bin/env node
// here.now PII guard for Claude Code (PreToolUse, Bash|PowerShell).
// Owner's words (2026-12-02): "never publish any pii, no usernames of my win or mac boxes or overall".
// A here.now Site is public. Before a publish command runs, this scans every file or folder the command
// names and denies the publish when a text file holds: the OS username or hostname, a term from
// ~/.herenow/pii-terms.txt (one per line: other machines' usernames, real names, handles), a home-folder
// path, an email address, a Tailscale IP (100.64.0.0/10) or an API-key-shaped string.
// Binary files (images, PDF, video) are not scanned: check those by eye.
// Off switch: HERENOW_PII_GUARD=off. Install: START-HERE.md step 6.
const fs = require('fs');
const os = require('os');
const path = require('path');

const PUBLISH = /here-now[\\/]scripts[\\/](publish|drive)\.sh|here\.now\/api\/v1\/(publish|drives)/i;
const TEXT_EXT = /\.(html?|css|m?js|cjs|ts|tsx|jsx|json|md|txt|csv|tsv|xml|svg|ya?ml|toml|ini|log|map|vue|svelte)$/i;
const MAX_FILES = 2000;
const MAX_BYTES = 4 * 1024 * 1024;
const SAFE_EMAIL = /@(example\.(com|org|net)|here\.now)$/i;

function terms() {
  const t = new Set();
  const add = (s) => { s = String(s || '').trim(); if (s.length >= 2) t.add(s); };
  try { add(os.userInfo().username); } catch (_) { /* no user info */ }
  add(os.hostname());
  try {
    fs.readFileSync(path.join(os.homedir(), '.herenow', 'pii-terms.txt'), 'utf8')
      .split(/\r?\n/).forEach((l) => { if (!l.startsWith('#')) add(l); });
  } catch (_) { /* optional file */ }
  return [...t];
}

function patterns() {
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return [
    ...terms().map((t) => [`name "${t}"`, new RegExp(`(^|[^A-Za-z0-9])${esc(t)}([^A-Za-z0-9]|$)`, 'i')]),
    ['home-folder path', /[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s"'<>]+|\/(Users|home)\/[^\/\s"'<>]+/],
    ['email address', /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g],
    ['Tailscale IP', /\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b/],
    ['API key', /\b(hnk_[A-Za-z0-9]{16,}|sk-[A-Za-z0-9_-]{20,}|pplx-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|xox[bpa]-[A-Za-z0-9-]{10,})\b/],
  ];
}

function tokens(cmd) {
  const out = [];
  const re = /"([^"]*)"|'([^']*)'|(\S+)/g;
  let m;
  while ((m = re.exec(cmd))) out.push(m[1] ?? m[2] ?? m[3]);
  return out;
}

function expand(p) {
  return p.replace(/^~(?=$|[\\/])/, os.homedir()).replace(/^\$HOME(?=$|[\\/])/, os.homedir());
}

// Bases a relative path can resolve against: the hook cwd and every `cd <dir>` in the command.
function bases(cmd, cwd) {
  const b = [cwd];
  const t = tokens(cmd);
  t.forEach((x, i) => { if ((x === 'cd' || x === 'Set-Location') && t[i + 1]) b.push(path.resolve(cwd, expand(t[i + 1]))); });
  return b;
}

function targets(cmd, cwd) {
  const found = new Set();
  const t = tokens(cmd);
  for (const [i, raw] of t.entries()) {
    if (t[i - 1] === 'cd' || t[i - 1] === 'Set-Location') continue; // a working folder, not a publish target
    if (raw.startsWith('-') || /^https?:/i.test(raw) || raw.length < 2) continue;
    const tok = expand(raw.replace(/^@/, ''));
    for (const base of bases(cmd, cwd)) {
      const p = path.resolve(base, tok);
      if (/here-now[\\/]scripts/i.test(p)) break; // the skill's own scripts
      if (fs.existsSync(p)) { found.add(p); break; }
    }
  }
  return [...found];
}

function files(p, acc = []) {
  if (acc.length >= MAX_FILES) return acc;
  let st;
  try { st = fs.statSync(p); } catch (_) { return acc; }
  if (st.isDirectory()) {
    for (const n of fs.readdirSync(p)) if (n !== '.git' && n !== 'node_modules' && n !== '.herenow') files(path.join(p, n), acc);
  } else if (TEXT_EXT.test(p) && st.size <= MAX_BYTES) acc.push(p);
  return acc;
}

function scan(paths) {
  const hits = [];
  const pats = patterns();
  for (const f of paths.flatMap((p) => files(p))) {
    let text;
    try { text = fs.readFileSync(f, 'utf8'); } catch (_) { continue; }
    for (const [label, re] of pats) {
      const ms = label === 'email address' ? (text.match(re) || []).filter((e) => !SAFE_EMAIL.test(e)) : (re.test(text) ? [1] : []);
      if (ms.length) hits.push(`${path.basename(f)}: ${label}`);
    }
  }
  return hits;
}

function handle(input) {
  if ((process.env.HERENOW_PII_GUARD || '').toLowerCase() === 'off') return null;
  const cmd = String((input.tool_input || {}).command || '');
  if (!PUBLISH.test(cmd)) return null;
  const hits = scan(targets(cmd, input.cwd || process.cwd()));
  if (!hits.length) return null;
  return {
    hookSpecificOutput: {
      hookEventName: 'PreToolUse',
      permissionDecision: 'deny',
      permissionDecisionReason: `[here.now PII guard] A here.now Site is public. The owner's rule: never publish PII, no usernames of their machines. Found:\n- ${[...new Set(hits)].slice(0, 20).join('\n- ')}\nRemove or replace these in the files, then publish again. Do not rename them into hints (initials, partial names).`,
    },
  };
}

if (require.main === module) {
  let raw = '';
  process.stdin.on('data', (c) => { raw += c; });
  process.stdin.on('end', () => {
    let out = null;
    try { out = handle(JSON.parse(raw)); } catch (_) { out = null; }
    if (out) process.stdout.write(JSON.stringify(out));
    process.exit(0);
  });
}

module.exports = { handle, scan, targets, patterns };
