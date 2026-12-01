#!/usr/bin/env node
// Design gate for Claude Code: make the installed design skills part of every UI job.
// Owner's words (2026-12-02): "i need the better design skill to be properly utilized for all design
// work ... im getting ai slop garbage.. what do we even ahve the skills for if they are not being used".
// Measured: a full app build in Claude Code called zero skills, so the UI came from model defaults.
//
// One script, two hook events (see settings.example.json):
// - UserPromptSubmit: a prompt about UI or design work gets the design workflow as context (once per session).
// - PreToolUse (Write|Edit|MultiEdit): the first writes to a UI file are denied until a design skill is
//   loaded in the session. At most MAX_DENIALS denials per session, so a logic-only edit is never stuck.
// Off switch: DESIGN_GATE=off. Install: integrations/design/README.md.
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

// Ordered by job. Only the ones installed on this machine are named.
const SKILLS = [
  ['impeccable', 'direction, hierarchy, type, colour, motion, states (load first)'],
  ['design-taste-frontend', 'anti-slop art direction and the look-and-fix screenshot loop'],
  ['ui-ux-pro-max', 'palettes, font pairs, chart and style choices'],
  ['ui-shadcn-pro', 'when the project uses shadcn/ui'],
  ['build-design', 'when there is a Figma file or a design image'],
  ['scroll-craft', 'scroll-driven or cinematic landing pages'],
  ['better-interface', 'ranked review after the UI renders; fix what it finds'],
  ['better-typography', 'type scale, spacing, wrapping'],
  ['better-layout', 'grouping, alignment, responsive structure'],
  ['better-colors', 'semantic tokens and contrast'],
  ['better-ui', 'radius, shadows, icons, motion values'],
];
const DESIGN_SKILL_NAMES = SKILLS.map(([n]) => n).concat(['frontend-design', 'tailwind-design-system',
  'better-accessibility', 'better-writing', 'teardown']);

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
    '1. Before the first UI file, load the direction skills with the Skill tool and follow them.',
    '2. Build. Then render the UI, take a screenshot and look at it.',
    '3. Run the review skill, fix its findings, and check the screenshot again.',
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

// A design skill counts as loaded when the transcript shows a Skill call or a typed /command for it.
function designSkillLoaded(transcriptPath) {
  let text = '';
  try { text = fs.readFileSync(transcriptPath, 'utf8'); } catch (_) { return false; }
  const names = DESIGN_SKILL_NAMES.join('|');
  return new RegExp(`"skill"\\s*:\\s*"(?:[\\w-]+:)?(${names})"|<command-name>/?(?:[\\w-]+:)?(${names})<`).test(text);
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
  if (designSkillLoaded(input.transcript_path)) { writeState(input.session_id, { ...st, ok: true }); return null; }
  const text = workflowText();
  if (!text) return null; // no design skills on this machine: nothing to enforce
  writeState(input.session_id, { ...st, denials: (st.denials || 0) + 1 });
  return {
    hookSpecificOutput: {
      hookEventName: 'PreToolUse',
      permissionDecision: 'deny',
      permissionDecisionReason: `[Design gate] ${path.basename(file)} is a UI file and no design skill is loaded in this session.\n${text}\nLoad the direction skills now, apply them, then retry this write. A pure logic edit with no visual change: retry as is.`,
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

module.exports = { handle, DESIGN_PROMPT, UI_FILE, NOT_UI, designSkillLoaded };
