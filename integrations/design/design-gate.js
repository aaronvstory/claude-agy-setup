#!/usr/bin/env node
// Design gate for Claude Code: make the installed design skills part of every UI job.
// Owner's words (2026-12-02): "i need the better design skill to be properly utilized for all design
// work ... im getting ai slop garbage.. what do we even ahve the skills for if they are not being used".
// Measured: a full app build in Claude Code called zero skills, so the UI came from model defaults.
//
// One script, two hook events (see settings.example.json):
// - UserPromptSubmit: a prompt about UI or design work gets the design workflow as context (once per session).
// - PreToolUse (Write|Edit|MultiEdit): the first writes to a UI file are denied until a design skill is
//   loaded in the session: impeccable AND a better-* skill. At most MAX_DENIALS denials per session, so a logic-only edit is never stuck.
// Off switch: DESIGN_GATE=off. Install: START-HERE.md step 6.
const fs = require('fs');
const os = require('os');
const path = require('path');

const MAX_DENIALS = 2;
const UI_FILE = /\.(tsx|jsx|vue|svelte|astro|html?|css|scss|sass|less)$/i;
const NOT_UI = /(node_modules|[\\/]dist[\\/]|[\\/]build[\\/]|\.test\.|\.spec\.|\.d\.ts$|\.min\.)/i;
const DESIGN_PROMPT = new RegExp([
  '\\b(re)?design', '\\bui\\b', '\\bux\\b', 'front-?end', 'landing', 'dashboard', 'website',
  'web ?app', 'interface', 'layout', 'styling', '\\bcss\\b', 'tailwind', 'shadcn', '\\bscreens?\\b',
  'looks? (bad|ugly|generic|cheap|better|nicer)', '\\bslop', '\\bpolish',
  '\\b(build|make|create|start|new)\\b[^.\\n]{0,40}\\b(app|site|page|tool|extension)\\b',
].join('|'), 'i');

// One tool set, no competing skills (owner, 2026-12-02: "too many skills they shouldnt be competing...
// main is the better-design tooling"). impeccable sets the direction, better-* builds and reviews.
// Only the ones installed on this machine are named.
const SKILLS = [
  ['impeccable', 'direction before the first UI file: hierarchy, type, colour, motion, states'],
  ['better-layout', 'while building: grouping, alignment, responsive structure'],
  ['better-typography', 'while building: type scale, spacing, wrapping'],
  ['better-colors', 'while building: palette, semantic tokens, contrast'],
  ['better-ui', 'while building: radius, shadows, icons, motion values'],
  ['better-writing', 'while building: labels, errors, empty states'],
  ['better-accessibility', 'while building: keyboard, focus, ARIA, contrast'],
  ['better-interface', 'after it renders: one ranked review across all of the above; fix what it finds'],
];
const DESIGN_SKILL_NAMES = SKILLS.map(([n]) => n);

function configDir() {
  return (process.env.CLAUDE_CONFIG_DIR || '').trim() || path.join(os.homedir(), '.claude');
}

function installed(name) {
  return [configDir(), path.join(os.homedir(), '.claude')]
    .some((d) => fs.existsSync(path.join(d, 'skills', name, 'SKILL.md')));
}

function workflowText() {
  const have = SKILLS.filter(([n]) => installed(n));
  if (!have.length) return '';
  return [
    'Design work: use the installed design skills. Do not build UI from model defaults (that is how AI slop happens).',
    '1. Before the first UI file, load impeccable with the Skill tool and follow it.',
    '2. Build with the better-* skill for each part (layout, type, colour, UI details). Render the UI and look at a screenshot.',
    '3. Run better-interface, fix its findings with the matching better-* skill, and check the screenshot again.',
    'Installed design skills:',
    ...have.map(([n, why]) => `- ${n}: ${why}`),
  ].join('\n');
}

function stateFile(sessionId) {
  const dir = path.join(os.tmpdir(), 'claude-design-gate');
  fs.mkdirSync(dir, { recursive: true });
  return path.join(dir, String(sessionId || 'nosession').replace(/[^\w-]/g, '_') + '.json');
}

function readState(sessionId) {
  try { return JSON.parse(fs.readFileSync(stateFile(sessionId), 'utf8')); } catch (_) { return {}; }
}

function writeState(sessionId, s) {
  try { fs.writeFileSync(stateFile(sessionId), JSON.stringify(s)); } catch (_) { /* never block on state */ }
}

// A skill counts as loaded when the transcript shows a Skill call or a typed /command for it.
// UI writes need BOTH impeccable (direction) and at least one better-* skill (owner, 2026-12-03: the better
// design skills "should be enforced for design work also"). Returns the missing names; [] = good to go.
function missingDesignSkills(transcriptPath) {
  let text = '';
  try { text = fs.readFileSync(transcriptPath, 'utf8'); } catch (_) { /* no transcript: everything missing */ }
  const loaded = (pat) => new RegExp(`"skill"\\s*:\\s*"(?:[\\w-]+:)?(${pat})"|<command-name>/?(?:[\\w-]+:)?(${pat})<`).test(text);
  const missing = [];
  if (installed('impeccable') && !loaded('impeccable')) missing.push('impeccable');
  const better = DESIGN_SKILL_NAMES.filter((n) => n.startsWith('better-') && installed(n));
  if (better.length && !loaded(better.join('|'))) missing.push('a better-* skill (better-layout, better-typography, ...)');
  return missing;
}

function onPrompt(input) {
  const prompt = String(input.prompt || '');
  if (!DESIGN_PROMPT.test(prompt)) return null;
  const st = readState(input.session_id);
  if (st.told) return null;
  const text = workflowText();
  if (!text) return null;
  writeState(input.session_id, { ...st, told: true });
  return { hookSpecificOutput: { hookEventName: 'UserPromptSubmit', additionalContext: text } };
}

function onWrite(input) {
  const file = String((input.tool_input || {}).file_path || '');
  if (!UI_FILE.test(file) || NOT_UI.test(file)) return null;
  const st = readState(input.session_id);
  if (st.ok || (st.denials || 0) >= MAX_DENIALS) return null;
  const missing = missingDesignSkills(input.transcript_path);
  if (!missing.length) { writeState(input.session_id, { ...st, ok: true }); return null; }
  const text = workflowText();
  if (!text) return null; // no design skills on this machine: nothing to enforce
  writeState(input.session_id, { ...st, denials: (st.denials || 0) + 1 });
  return {
    hookSpecificOutput: {
      hookEventName: 'PreToolUse',
      permissionDecision: 'deny',
      permissionDecisionReason: `[Design gate] ${path.basename(file)} is a UI file and this session has not loaded: ${missing.join(' and ')}.\n${text}\nLoad the direction skills now, apply them, then retry this write. A pure logic edit with no visual change: retry as is.`,
    },
  };
}

function handle(input) {
  if ((process.env.DESIGN_GATE || '').toLowerCase() === 'off') return null;
  if (input.hook_event_name === 'UserPromptSubmit') return onPrompt(input);
  if (input.hook_event_name === 'PreToolUse') return onWrite(input);
  return null;
}

if (require.main === module) {
  let raw = '';
  process.stdin.on('data', (c) => { raw += c; });
  process.stdin.on('end', () => {
    let out = null;
    try { out = handle(JSON.parse(raw)); } catch (_) { out = null; } // a broken payload never blocks work
    if (out) process.stdout.write(JSON.stringify(out));
    process.exit(0);
  });
}

module.exports = { handle, DESIGN_PROMPT, UI_FILE, NOT_UI, missingDesignSkills };
