"""Tests for install.py (zero-prompt cross-platform installer)."""
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import io
import contextlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install as installer  # noqa: E402


class InstallTest(unittest.TestCase):
    def test_command_upgrade_and_local_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            opts = dict(home=home, minimal=True, has_codex=True)
            dest = home / ".claude/commands/cleanup.md"
            dest.parent.mkdir(parents=True)
            dest.write_bytes(b"")
            installer.install(**opts)
            self.assertEqual(dest.read_bytes(), b"")
            skill = home / ".codex/skills/cleanup/SKILL.md"
            self.assertIn('description: "cleanup"', skill.read_text())
            dest.unlink()
            installer.install(**opts)
            self.assertIn("Repository cleanup", dest.read_text(encoding="utf-8"))
            stamp = home / ".claude/.setup-kit/cleanup.md.sha256"
            self.assertTrue(stamp.is_file())
            dest.write_bytes(b"old version")
            stamp.write_text(installer.hashlib.sha256(dest.read_bytes()).hexdigest())
            installer.install(**opts)
            self.assertIn("Repository cleanup", dest.read_text(encoding="utf-8"))
            dest.write_bytes(b"local edit")
            installer.install(**opts)
            self.assertEqual(dest.read_bytes(), b"local edit")

    def test_t3_without_standalone_clis(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".t3").mkdir()
            (home / ".codex/skills/handoff").mkdir(parents=True)
            with patch("shutil.which", return_value=None):
                installer.install(home=home, plat="windows", no_plugins=True, has_agy=False)
            for root in (".codex", ".gemini"):
                for name in ("cleanup", "gauntlet", "handoff", "recap"):
                    self.assertTrue((home / root / "skills" / name / "SKILL.md").is_file())

    def test_shell_scripts_use_lf(self):
        for path in [installer.ROOT / "agy/agydsp", *installer.ROOT.glob("claude/**/*.sh")]:
            self.assertNotIn(b"\r\n", path.read_bytes(), path.name)

    def test_gauntlet_only_upgrade(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp)
            old = home / ".agents/skills/dualcheck/SKILL.md"
            old.parent.mkdir(parents=True)
            old.write_text("legacy")
            profile = home / ".t3/userdata/providers/antigravity/test"
            (profile / "antigravity-acp").mkdir(parents=True)
            legacy = profile / "skills/dualcheck/SKILL.md"
            legacy.parent.mkdir(parents=True)
            legacy.write_text("legacy")
            args = ["--home", tmp, "--gauntlet-only", "--replace-dualcheck"]
            installer.main(args + ["--dry-run"])
            self.assertTrue(old.exists())
            self.assertFalse((home / ".claude").exists())
            with patch("builtins.input", side_effect=["G", "y"]):
                installer.main(["--home", tmp, "--guided"])
            self.assertFalse(old.exists())
            self.assertFalse(legacy.exists())
            self.assertEqual((home / ".review-backups/.agents/skills/dualcheck/SKILL.md").read_text(), "legacy")
            for root in (home / ".codex", home / ".gemini", home / ".gemini/config"):
                body = (root / "skills/gauntlet/SKILL.md").read_text(encoding="utf-8")
                self.assertIn("~/.claude/commands/gauntlet.md", body)
            command = (home / ".claude/commands/gauntlet.md").read_text(encoding="utf-8")
            self.assertIn("gpt-6.3-astra", command)
            self.assertIn("Review only", command)
            self.assertIn("$ARGUMENTS", command)
            self.assertEqual(list((home / ".claude/commands").iterdir()), [home / ".claude/commands/gauntlet.md"])
            for rel in (".claude/settings.json", ".claude/CLAUDE.md", ".claude/skills", ".codex/AGENTS.md"):
                self.assertFalse((home / rel).exists())
            helper = home / ".config/gauntlet/glm-review.sh"
            self.assertIn("$HOME/.config/gauntlet/glm_call.py", helper.read_text(encoding="utf-8"))
            self.assertTrue(helper.with_name("glm_call.py").exists())
            installer.main(args)
            self.assertFalse((home / ".review-backups/.codex").exists())

    def test_upgrade_keeps_skipped_providers_and_custom_skills(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            home = Path(tmp)
            old = home / ".gemini/skills/dualcheck/SKILL.md"
            old.parent.mkdir(parents=True)
            old.write_text("old")
            installer.main(["--home", tmp, "--gauntlet-only", "--replace-dualcheck", "--no-agy"])
            self.assertTrue(old.exists())
            shared = home / ".agents/skills/gauntlet/SKILL.md"
            shared.parent.mkdir(parents=True)
            shared.write_text("mine")
            with self.assertRaises(SystemExit):
                installer.install_gauntlet(home)
            self.assertEqual(shared.read_text(), "mine")

    def test_setup_selection_and_dry_run(self):
        tools = installer.setup_tools
        self.assertEqual(tools.selection("codex, T3,codex"), ["t3", "codex"])
        with self.assertRaises(ValueError):
            tools.selection("codex,other")
        found = dict(t3=True, codex=False, claude=False, agy=False)
        with patch("subprocess.run") as run, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(tools.provision(["t3", "codex"], found, "windows", True), [])
            run.assert_not_called()
            self.assertIn("codex/install.ps1", output.getvalue())
            self.assertNotIn("winget", output.getvalue())
            run.return_value.returncode = 1
            self.assertEqual(tools.provision(["t3", "agy"], found, "macos", False), ["agy"])
            self.assertEqual(run.call_count, 1)

    def test_guided_existing_accounts_and_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            found = dict(t3=True, codex=True, claude=False, agy=False)
            custom = home / ".claude/commands/a0.md"
            custom.parent.mkdir(parents=True)
            custom.write_text("local launcher")
            with patch.object(Path, "home", return_value=home), patch("builtins.input", return_value=""), \
                    patch("setup_tools.discover", return_value=found), patch("shutil.which", return_value=None), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(installer.main(["--guided", "--no-plugins", "--no-agy"]), 0)
            self.assertEqual(custom.read_text(), "local launcher")
            for command in installer.CORE_COMMANDS + installer.OPTIONAL_COMMANDS:
                skill = home / ".codex/skills" / Path(command).stem / "SKILL.md"
                self.assertTrue(skill.is_file(), command)
                self.assertIn(f"~/.claude/commands/{command}", skill.read_text(encoding="utf-8"))

    def test_doctor_and_desktop_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            exe = home / "AppData/Local/Programs/T3Code/T3 Code (Nightly).exe"
            exe.parent.mkdir(parents=True)
            exe.touch()
            self.assertTrue(installer.setup_tools.desktop_present(home, "windows"))
            desktop = home / ".local/share/applications/t3-code.desktop"
            desktop.parent.mkdir(parents=True)
            desktop.touch()
            self.assertTrue(installer.setup_tools.desktop_present(home, "linux"))
            with patch.object(installer, "install") as install, patch("shutil.which", return_value=None), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(installer.main(["--doctor", "--home", tmp]), 0)
                install.assert_not_called()

    def test_codex_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            root = home / ".codex" / "skills"
            existing = root / "deep" / "SKILL.md"
            existing.parent.mkdir(parents=True)
            existing.write_text("custom")
            shared = home / ".agents" / "skills" / "catchup" / "SKILL.md"
            shared.parent.mkdir(parents=True)
            shared.write_text("shared")
            opts = dict(home=home, plat="macos", no_plugins=True, no_agy=True)
            installer.install(**opts, minimal=True, dry_run=True)
            self.assertFalse((root / "gauntlet").exists())
            installer.install(**opts, minimal=True)
            for name in ("gauntlet", "handoff", "afk", "recap", "analyze-codebase"):
                body = (root / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"name: {name}\n", body)
                self.assertIn(f"~/.claude/commands/{name}.md", body)
            self.assertFalse((root / "glm").exists())
            self.assertFalse((root / "investigate").exists())
            installer.install(**opts, include_all=True)
            self.assertTrue((root / "investigate" / "SKILL.md").exists())
            self.assertTrue((root / "glm" / "SKILL.md").exists())
            self.assertTrue((root / "zoom-out" / "SKILL.md").exists())
            self.assertEqual(existing.read_text(), "custom")
            self.assertFalse((root / "catchup").exists())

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
            # --no-plugins omits enabledPlugins and extraKnownMarketplaces
            self.assertNotIn("enabledPlugins", cfg)
            self.assertNotIn("extraKnownMarketplaces", cfg)
            # Dead Bash(node ...enhanced-statusline.js:*) allow rule is not added
            self.assertFalse(any("enhanced-statusline.js" in r for r in cfg["permissions"]["allow"]))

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

    def test_virgin_windows_and_all_and_auto_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            res = installer.install(
                home=home,
                plat="windows",
                include_all=True,
                auto_yes=True,
                no_plugins=False,
                has_claude=False,
                no_agy=True,
                has_node=True,
                today="2026-12-09",
            )
            self.assertEqual(res["warnings"], [])
            self.assertFalse((home / ".claude" / "skills" / "mactuneup").exists())
            self.assertTrue((home / ".claude" / "skills" / "wintuneup" / "SKILL.md").is_file())
            self.assertTrue((home / ".claude" / "hooks" / "pre-bash-msys-path.js").is_file())
            self.assertTrue((home / ".claude" / "hooks" / "permission-autoyes.js").is_file())
            self.assertTrue((home / ".claude" / "commands" / "organize.md").is_file())
            self.assertTrue((home / ".claude" / "commands" / "contextListFolders.ps1").is_file())

            cfg = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
            raw = json.dumps(cfg)
            self.assertIn("pre-bash-msys-path.js", raw)
            self.assertIn("PermissionRequest", cfg["hooks"])
            self.assertIn("claude-reflect@claude-reflect-marketplace", cfg["enabledPlugins"])
            self.assertNotIn("osascript", raw)
            self.assertNotIn("<you>", raw)
            self.assertNotIn("\\.claude", raw)

    def test_linux_skips_macos_and_windows_specifics(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            res = installer.install(
                home=home, plat="linux", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(res["warnings"], [])
            self.assertFalse((home / ".claude" / "skills" / "mactuneup").exists())
            self.assertFalse((home / ".claude" / "skills" / "wintuneup").exists())
            cfg = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
            self.assertNotIn("Notification", cfg["hooks"])
            self.assertNotIn("Stop", cfg["hooks"])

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
            # Pre-existing customized command and skill should be backed up outside scanned dirs
            (cdir / "commands").mkdir()
            (cdir / "commands" / "handoff.md").write_text("my custom handoff\n", encoding="utf-8")
            (cdir / "skills" / "unslop").mkdir(parents=True)
            (cdir / "skills" / "unslop" / "SKILL.md").write_text("my custom unslop\n", encoding="utf-8")

            res1 = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertTrue((cdir / "CLAUDE.md.bak-2026-12-09").is_file())
            self.assertTrue((cdir / "settings.json.bak-2026-12-09").is_file())
            self.assertTrue((cdir / "backups" / "2026-12-09" / "commands" / "handoff.md").is_file())
            self.assertTrue((cdir / "backups" / "2026-12-09" / "skills" / "unslop" / "SKILL.md").is_file())
            # No .bak-* left inside commands/ or skills/ where Claude Code would load them
            self.assertFalse(list((cdir / "commands").glob("*.bak-*")))
            self.assertFalse(list((cdir / "skills").glob("*.bak-*")))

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

            # Same-day edit + re-run creates a numbered second backup instead of losing edits
            (cdir / "commands" / "handoff.md").write_text("second edit\n", encoding="utf-8")
            res3 = installer.install(
                home=home, plat="macos", no_plugins=True, no_agy=True, has_node=True, today="2026-12-09"
            )
            self.assertEqual(len(res3["backups"]), 1)
            self.assertEqual(res3["backups"][0].name, "handoff.md-1")
            self.assertEqual(res3["backups"][0].read_text(encoding="utf-8"), "second edit\n")

    def test_merge_hook_list_scopes_dedup_by_matcher(self):
        existing = [{"matcher": "OtherTool", "hooks": [{"type": "command", "command": "node ~/.claude/hooks/design-gate.js"}]}]
        desired = [{"matcher": "Write|Edit|MultiEdit", "hooks": [{"type": "command", "command": "node ~/.claude/hooks/design-gate.js"}]}]
        merged = installer.merge_hook_list(existing, desired)
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[1]["matcher"], "Write|Edit|MultiEdit")

    def test_lone_begin_marker_recovers_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cdir = home / ".claude"
            cdir.mkdir(parents=True)
            (cdir / "CLAUDE.md").write_text(f"# Mine\n\n{installer.RULES_BEGIN}\ntruncated", encoding="utf-8")
            state = installer.merge_rules(installer.ROOT / "CLAUDE.md", cdir / "CLAUDE.md", "2026-12-09", False, [])
            self.assertEqual(state, "updated")
            text = (cdir / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertEqual(text.count(installer.RULES_BEGIN), 1)
            self.assertEqual(text.count(installer.RULES_END), 1)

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
                home=home, plat="macos", minimal=True, no_plugins=True, has_agy=True, dry_run=True, today="2026-12-09"
            )
            self.assertFalse((home / ".claude").exists())
            self.assertFalse((home / ".gemini").exists())

            installer.install(
                home=home, plat="macos", minimal=True, no_plugins=True, has_agy=True, dry_run=False, today="2026-12-09"
            )
            self.assertTrue((home / ".claude" / "CLAUDE.md").is_file())
            self.assertTrue((home / ".claude" / "commands" / "gauntlet.md").is_file())
            self.assertTrue((home / ".claude" / "agents" / "code-reviewer.md").is_file())
            self.assertFalse((home / ".claude" / "skills").exists())
            self.assertFalse((home / ".claude" / "settings.json").exists())
            self.assertFalse((home / ".gemini").exists())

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
