#!/usr/bin/env python3
"""Self-check for sync-agy.py's T3 Code skill index. Runs in a throwaway home folder.

    python3 claude/scripts/sync-agy.test.py
"""
import os, subprocess, sys, tempfile

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sync-agy.py")

with tempfile.TemporaryDirectory() as H:
    os.makedirs(f"{H}/.claude/skills/blocky")
    os.makedirs(f"{H}/.claude/skills/bommy")
    os.makedirs(f"{H}/.claude/skills/plain")
    os.makedirs(f"{H}/.claude/commands")
    open(f"{H}/.claude/skills/plain/SKILL.md", "w").write(
        "---\nname: plain\ndescription: Use for charts, e.g. a\n  dashboard. More later.\n---\nbody\n")
    open(f"{H}/.claude/CLAUDE.md", "w").write("# Rules\n\n## A\nhello\n")
    open(f"{H}/.claude/skills/blocky/SKILL.md", "w").write(
        "---\nname: blocky\ndescription: >-2\n  Folded line one. Second sentence.\nlicense: x\n---\nbody\n")
    open(f"{H}/.claude/skills/bommy/SKILL.md", "w", encoding="utf-8-sig").write(
        "---\nname: bommy\ndescription: Has a BOM.\n---\nbody\n")
    os.makedirs(f"{H}/.claude/rules")
    open(f"{H}/.claude/rules/shared.md", "w").write("## Shared\nkeep in sync\n")
    open(f"{H}/.claude/rules/scoped.md", "w", encoding="utf-8-sig", newline="\r\n").write(
        "---\npaths:\n  - src/**\n---\n## Scoped\nrule body\n")
    os.makedirs(f"{H}/.gemini/config/plugins/claude-reflect/skills/claude-reflect-cmd-reflect")
    open(f"{H}/.gemini/config/plugins/claude-reflect/skills/claude-reflect-cmd-reflect/SKILL.md", "w").write(
        "---\nname: reflect\ndescription: Bank learnings from queues.\n---\nbody\n")
    prof = f"{H}/.t3/userdata/providers/antigravity/abc123"
    os.makedirs(f"{prof}/antigravity-acp")
    env = dict(os.environ, HOME=H, USERPROFILE=H)

    def run(*args):
        r = subprocess.run([sys.executable, S, *args], env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr

    run()
    idx = open(f"{prof}/config/rules/t3-skill-index.md", encoding="utf-8").read()
    assert "- `blocky`: Folded line one." in idx, idx  # block value, stops at the next key
    assert "- `bommy`: Has a BOM." in idx, idx         # BOM-prefixed SKILL.md
    assert "- `plain`: Use for charts, e.g. a dashboard.\n" in idx, idx  # continuation, no cut at e.g.
    assert "claude-reflect-cmd-reflect" in idx, idx    # plugin skill indexed
    assert "~/.gemini/skills/<name>/SKILL.md" in idx, idx
    assert H.replace("\\", "/") not in idx, idx  # never leak expanded home path
    assert os.path.isfile(f"{prof}/config/rules/00-claude-rule-shared.md")  # modular rule synced
    scoped = open(f"{prof}/config/rules/00-claude-rule-scoped.md", encoding="utf-8").read()
    assert scoped.startswith("---\ntrigger: always_on\n---\n## Scoped"), scoped  # BOM+CRLF+paths normalized

    open(f"{prof}/config/rules/mine.md", "w").write("a rule the user added")
    run("--remove")
    left = sorted(os.listdir(f"{prof}/config/rules"))
    assert left == ["mine.md"], left  # --remove drops our copies and the index, keeps the user's file

print("sync-agy.test.py: ok")
