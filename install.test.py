"""Tests for install.py (zero-prompt cross-platform installer)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install as installer  # noqa: E402


class InstallTest(unittest.TestCase):
    def test_virgin_macos_with_node(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            res = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(res["backups"], [])
            self.assertEqual(res["warnings"], [])

            rules = (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertIn(installer.RULES_BEGIN, rules)
            self.assertIn(installer.RULES_END, rules)

            # macOS twin installed under plain name
            mac_src = (installer.ROOT / "claude" / "commands" / "analyze-codebase-macos.md").read_text(encoding="utf-8")
            self.assertEqual((home / ".claude" / "commands" / "analyze-codebase.md").read_text(encoding="utf-8"), mac_src)

            # macOS-only skill included, Windows-only skill skipped
            self.assertTrue((home / ".claude" / "skills" / "mactuneup" / "SKILL.md").is_file())
            self.assertFalse((home / ".claude" / "skills" / "wintuneup").exists())
            self.assertTrue((home / ".claude" / "agents" / "code-reviewer.md").is_file())
            self.assertFalse((home / ".claude" / "hooks" / "pre-bash-msys-path.js").exists())

            cfg = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg["permissions"]["defaultMode"], "auto")
            self.assertIn("statusLine", cfg)
            self.assertIn("Notification", cfg["hooks"])
            self.assertIn("Stop", cfg["hooks"])
            self.assertIn("PreSkillShellCommand", cfg["hooks"])
            self.assertIn("claude-reflect@claude-reflect-marketplace", cfg["enabledPlugins"])

    def test_virgin_macos_without_node_skips_js_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            res = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=False, today="2026-12-09"
            )
            self.assertTrue(any("node not found" in w for w in res["warnings"]))
            cfg = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
            self.assertNotIn("statusLine", cfg)
            self.assertNotIn("PreSkillShellCommand", cfg["hooks"])
            raw = json.dumps(cfg["hooks"])
            self.assertNotIn("design-gate.js", raw)
            self.assertNotIn("herenow-pii-guard.js", raw)

    def test_virgin_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            res = installer.install(
                home=home, plat="windows", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(res["warnings"], [])
            self.assertFalse((home / ".claude" / "skills" / "mactuneup").exists())
            self.assertTrue((home / ".claude" / "skills" / "wintuneup" / "SKILL.md").is_file())
            self.assertTrue((home / ".claude" / "hooks" / "pre-bash-msys-path.js").is_file())

            cfg = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
            raw = json.dumps(cfg)
            self.assertIn("pre-bash-msys-path.js", raw)
            self.assertIn("python ", raw)
            self.assertNotIn("osascript", raw)
            self.assertNotIn("<you>", raw)
            self.assertNotIn("\\.claude", raw)

    def test_merge_preserves_existing_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cdir = home / ".claude"
            cdir.mkdir(parents=True)
            (cdir / "CLAUDE.md").write_text("# My personal rules\nKeep this on top.\n", encoding="utf-8")
            (cdir / "settings.json").write_text(
                json.dumps(
                    {
                        "model": "sonnet",
                        "permissions": {"allow": ["Bash(git status)"], "defaultMode": "plan"},
                        "statusLine": {"type": "command", "command": "my-custom-status"},
                        "hooks": {
                            "PreToolUse": [
                                {"matcher": "Bash", "hooks": [{"type": "command", "command": "my-custom-hook.sh"}]}
                            ]
                        },
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

            res1 = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(len(res1["backups"]), 2)
            self.assertTrue((cdir / "CLAUDE.md.bak-2026-12-09").is_file())
            self.assertTrue((cdir / "settings.json.bak-2026-12-09").is_file())

            rules1 = (cdir / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertTrue(rules1.startswith("# My personal rules\nKeep this on top."))
            self.assertEqual(rules1.count(installer.RULES_BEGIN), 1)

            cfg1 = json.loads((cdir / "settings.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg1["model"], "sonnet")
            self.assertEqual(cfg1["permissions"]["defaultMode"], "plan")
            self.assertEqual(cfg1["statusLine"]["command"], "my-custom-status")
            self.assertIn("Bash(git status)", cfg1["permissions"]["allow"])
            bash_cmds = [h["command"] for e in cfg1["hooks"]["PreToolUse"] if e.get("matcher") == "Bash" for h in e["hooks"]]
            self.assertIn("my-custom-hook.sh", bash_cmds)
            self.assertIn("~/.claude/hooks/block-slow-full-suite.sh", bash_cmds)

            # Re-run must be idempotent: zero new backups, zero duplicate hooks/rules
            res2 = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(res2["backups"], [])
            self.assertEqual((cdir / "CLAUDE.md").read_text(encoding="utf-8"), rules1)
            cfg2 = json.loads((cdir / "settings.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg2, cfg1)

    def test_invalid_settings_json_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cdir = home / ".claude"
            cdir.mkdir(parents=True)
            (cdir / "settings.json").write_text("{not valid json", encoding="utf-8")

            res = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertTrue(any("invalid JSON" in w for w in res["warnings"]))
            self.assertEqual((cdir / "settings.json").read_text(encoding="utf-8"), "{not valid json")

    def test_minimal_and_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            installer.install(
                home=home, plat="macos", minimal=True, no_plugins=True, no_agy=True, dry_run=True, today="2026-12-09"
            )
            self.assertFalse((home / ".claude").exists())

            installer.install(
                home=home, plat="macos", minimal=True, no_plugins=True, no_agy=True, dry_run=False, today="2026-12-09"
            )
            self.assertTrue((home / ".claude" / "CLAUDE.md").is_file())
            self.assertTrue((home / ".claude" / "commands" / "gauntlet.md").is_file())
            self.assertTrue((home / ".claude" / "agents" / "code-reviewer.md").is_file())
            self.assertFalse((home / ".claude" / "skills").exists())
            self.assertFalse((home / ".claude" / "settings.json").exists())

    def test_agy_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            res = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=False, has_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(res["warnings"], [])
            self.assertTrue((home / ".local" / "bin" / "agydsp").is_file())
            self.assertTrue((home / ".gemini" / "config" / "rules" / "claude-md-01.md").is_file())
            self.assertTrue((home / ".gemini" / "config" / "hooks.json").is_file())
            agy_cfg = json.loads((home / ".gemini" / "antigravity-cli" / "settings.json").read_text(encoding="utf-8"))
            self.assertIn("enhanced-statusline.js", agy_cfg["statusLine"]["command"])
            self.assertNotIn("~", agy_cfg["statusLine"]["command"])


if __name__ == "__main__":
    unittest.main()
