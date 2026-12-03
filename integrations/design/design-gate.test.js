// Self-check for design-gate.js. Run: node integrations/design/design-gate.test.js
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { handle, missingDesignSkills } = require('./design-gate');

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dg-'));
const t = (name, body) => { const f = path.join(tmp, name); fs.writeFileSync(f, body); return f; };
const none = t('none.jsonl', '{"type":"user"}');
const imp = t('imp.jsonl', '{"name":"Skill","input":{"skill":"impeccable"}}');
const both = t('both.jsonl', '{"skill":"impeccable"}\n{"skill": "better-layout"}');
const typed = t('typed.jsonl', '<command-name>/impeccable</command-name> {"skill":"plugin:better-ui"}');

assert.strictEqual(missingDesignSkills(none).length, 2);
assert.deepStrictEqual(missingDesignSkills(imp).map((m) => m.slice(0, 8)), ['a better']);
assert.deepStrictEqual(missingDesignSkills(both), []);
assert.deepStrictEqual(missingDesignSkills(typed), []);

const ui = path.join(tmp, 'src', 'App.tsx');
const write = (tp, sid) => handle({ hook_event_name: 'PreToolUse', session_id: sid, transcript_path: tp, tool_input: { file_path: ui } });
assert.match(write(imp, 'dg-test-1-' + Date.now()).hookSpecificOutput.permissionDecisionReason, /better-\*/);
assert.strictEqual(write(both, 'dg-test-2-' + Date.now()), null);
const sid = 'dg-test-3-' + Date.now(); // escape hatch: at most 2 denials, then writes pass
assert.ok(write(none, sid)); assert.ok(write(none, sid)); assert.strictEqual(write(none, sid), null);
fs.rmSync(tmp, { recursive: true, force: true });
console.log('design-gate: ok');
