#!/usr/bin/env python3
"""install.py - zero-prompt installer for claude-agy-setup (macOS, Linux, Windows).

Installs the Recommended preset in one command with automatic backups.
Safe to re-run: merges rules and settings without wiping your existing config or duplicating hooks.

Usage:
    python3 install.py                # Recommended preset (zero questions)
    python3 install.py --gauntlet-only # Just the standalone review workflow
    python3 install.py --minimal      # Rules, core commands, and code-reviewer agent only
    python3 install.py --all          # Recommended plus optional commands
    python3 install.py --auto-yes     # Also install permission-autoyes.js (opt-in)
    python3 install.py --no-plugins   # Skip plugin installs and enabledPlugins wiring
    python3 install.py --no-agy       # Skip Antigravity (agy) setup even if installed
    python3 install.py --dry-run      # Show what would be installed without writing
"""
import argparse
import tempfile
import hashlib
import setup_tools
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RULES_BEGIN = "<!-- claude-agy-setup:begin -->"
RULES_END = "<!-- claude-agy-setup:end -->"

CORE_COMMANDS = [
    "afk.md",
    "analyze.md",
    "catchup.md",
    "cleanup.md",
    "deep.md",
    "gauntlet.md",
    "handoff.md",
    "recap.md",
    "superpowers-brainstorm.md",
    "superpowers-execute-plan.md",
    "superpowers-write-plan.md",
]

OPTIONAL_COMMANDS = [
    "a0.md",
    "agentrooms.md",
    "claudex.md",
    "droid.md",
    "iphone-ssh.md",
    "webui.md",
    "sessions.md",
    "codex.md",
    "deepseek.md",

    "browser.md",
    "disable-all-mcps.md",
    "investigate.md",
    "organize.md",
    "ui.md",
]

# These integrations commonly have machine-specific commands and launch paths.
LOCAL_COMMANDS = {"a0.md", "agentrooms.md", "claudex.md", "droid.md", "iphone-ssh.md",
                  "sessions.md", "webui.md", "cleanup.md", "codex.md", "deepseek.md"}

CORE_PLUGINS = [
    "claude-reflect@claude-reflect-marketplace",
    "ponytail@ponytail",
    "last30days@last30days-skill",
    "vercel@claude-plugins-official",
]

MARKETPLACE_REPOS = [
    "anthropics/claude-plugins-official",
    "bayramannakov/claude-reflect",
    "DietrichGebert/ponytail",
    "mvanhorn/last30days-skill",
]

MARKETPLACES_CONFIG = {
    "claude-plugins-official": {"source": {"source": "github", "repo": "anthropics/claude-plugins-official"}},
    "claude-reflect-marketplace": {"source": {"source": "github", "repo": "bayramannakov/claude-reflect"}},
    "last30days-skill": {"source": {"source": "github", "repo": "mvanhorn/last30days-skill"}, "autoUpdate": True},
    "ponytail": {"source": {"source": "github", "repo": "DietrichGebert/ponytail"}},
}


def detect_platform():
    if sys.platform == "darwin":
        return "macos"
    if os.name == "nt" or sys.platform.startswith(("win", "cygwin", "msys")):
        return "windows"
    return "linux"


def quote_path(p):
    s = str(p)
    return f'"{s}"' if " " in s else s


def is_link_or_junction(path):
    if path.is_symlink():
        return True
    is_junc = getattr(path, "is_junction", None)
    return bool(is_junc and is_junc())


def chmod_x(path):
    if os.name == "nt":
        return
    try:
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass


def _unique_path(base):
    if not base.exists():
        return base
    i = 1
    while True:
        cand = base.with_name(f"{base.name}-{i}")
        if not cand.exists():
            return cand
        i += 1


def backup_file(path, today, dry_run, backups, backup_root=None):
    if not path.exists():
        return None
    if backup_root is not None:
        dst = _unique_path(backup_root / path.name)
    else:
        dst = _unique_path(path.with_name(f"{path.name}.bak-{today}"))
    if not dry_run:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dst)
    backups.append(dst)
    return dst


def backup_dir(path, backup_root, dry_run, backups):
    if not path.exists():
        return None
    dst = _unique_path(backup_root / path.name)
    if not dry_run:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(path, dst)
    backups.append(dst)
    return dst


def write_text_lf(path, text, dry_run):
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _files_equal(a, b):
    try:
        return a.read_bytes() == b.read_bytes()
    except OSError:
        return False


def _dirs_equal(src, dst):
    if not dst.is_dir():
        return False
    src_files = sorted(p.relative_to(src) for p in src.rglob("*") if p.is_file())
    dst_files = sorted(p.relative_to(dst) for p in dst.rglob("*") if p.is_file())
    if src_files != dst_files:
        return False
    return all(_files_equal(src / rel, dst / rel) for rel in src_files)


def copy_file(src, dst, today, dry_run, backups, executable=False, backup_root=None):
    if dst.exists() and not is_link_or_junction(dst):
        if dst.is_file() and _files_equal(src, dst):
            if executable and not dry_run:
                chmod_x(dst)
            return False
        backup_file(dst, today, dry_run, backups, backup_root=backup_root)
    if dry_run:
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    if executable:
        chmod_x(dst)
    return True


def merge_rules(src_rules, dst_rules, today, dry_run, backups):
    kit_text = src_rules.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    block = f"{RULES_BEGIN}\n{kit_text}\n{RULES_END}"

    if not dst_rules.exists():
        write_text_lf(dst_rules, block + "\n", dry_run)
        return "installed"

    existing = dst_rules.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    pattern = re.compile(re.escape(RULES_BEGIN) + r".*?" + re.escape(RULES_END), re.DOTALL)
    if pattern.search(existing):
        updated = pattern.sub(lambda _: block, existing, count=1)
        if updated == existing:
            return "unchanged"
        backup_file(dst_rules, today, dry_run, backups)
        write_text_lf(dst_rules, updated, dry_run)
        return "updated"

    if RULES_BEGIN in existing:
        # Recover from a truncated previous marker block instead of duplicating rules.
        idx = existing.index(RULES_BEGIN)
        updated = existing[:idx].rstrip()
        updated = (updated + "\n\n" + block + "\n") if updated else (block + "\n")
        backup_file(dst_rules, today, dry_run, backups)
        write_text_lf(dst_rules, updated, dry_run)
        return "updated"

    backup_file(dst_rules, today, dry_run, backups)
    prefix = existing.rstrip()
    merged = (prefix + "\n\n" + block + "\n") if prefix else (block + "\n")
    write_text_lf(dst_rules, merged, dry_run)
    return "merged"


def _norm_cmd(cmd):
    return " ".join(str(cmd).replace('"', "").replace("'", "").split())


def _hook_keys(entries):
    seen = set()
    for entry in entries:
        if isinstance(entry, dict):
            matcher = entry.get("matcher")
            for h in entry.get("hooks", []):
                if isinstance(h, dict) and h.get("command"):
                    seen.add((matcher, _norm_cmd(h["command"])))
    return seen


def merge_hook_list(existing_entries, desired_entries):
    out = [
        dict(e, hooks=list(e["hooks"])) if isinstance(e, dict) and isinstance(e.get("hooks"), list) else e
        for e in (existing_entries if isinstance(existing_entries, list) else [])
    ]
    seen = _hook_keys(out)
    for entry in desired_entries:
        matcher = entry.get("matcher")
        new_hooks = [
            dict(h) for h in entry.get("hooks", [])
            if (matcher, _norm_cmd(h.get("command", ""))) not in seen
        ]
        if not new_hooks:
            continue
        for h in new_hooks:
            seen.add((matcher, _norm_cmd(h["command"])))
        merged_into = False
        if matcher is not None:
            for cur in out:
                if isinstance(cur, dict) and cur.get("matcher") == matcher and isinstance(cur.get("hooks"), list):
                    cur["hooks"].extend(new_hooks)
                    merged_into = True
                    break
        if not merged_into:
            item = {"hooks": new_hooks}
            if matcher is not None:
                item["matcher"] = matcher
            out.append(item)
    return out


def _windows_python_cmd():
    if shutil.which("python"):
        return "python"
    if shutil.which("py"):
        return "py -3"
    return quote_path(Path(sys.executable).as_posix())


def build_settings_patch(home, plat, has_node, auto_yes, no_plugins=False):
    if plat == "windows":
        base = home.as_posix() + "/.claude"
        py = _windows_python_cmd()
        hook_sh = f'bash "{base}/hooks/block-slow-full-suite.sh"'
        autoupdate_sh = f'bash "{base}/scripts/cli-autoupdate.sh"'
    else:
        base = "~/.claude"
        py = "python3"
        hook_sh = f"{base}/hooks/block-slow-full-suite.sh"
        autoupdate_sh = f"bash {base}/scripts/cli-autoupdate.sh"

    p_hooks = f"{base}/hooks"
    p_scripts = f"{base}/scripts"
    p_status = f"{base}/statusline/enhanced-statusline.js"

    pre_tool_use = [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": hook_sh}]},
    ]
    pre_skill = []
    user_prompt = [
        {"hooks": [{"type": "command", "command": f"{py} {quote_path(p_scripts + '/reflect_boost.py')}", "timeout": 10}]},
    ]

    if has_node:
        if plat == "windows":
            pre_tool_use[0]["hooks"].append(
                {"type": "command", "command": f"node {quote_path(p_hooks + '/pre-bash-msys-path.js')}"}
            )
        pre_tool_use.append(
            {"matcher": "Write|Edit|MultiEdit", "hooks": [{"type": "command", "command": f"node {quote_path(p_hooks + '/design-gate.js')}", "timeout": 10}]}
        )
        pre_tool_use.append(
            {"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": f"node {quote_path(p_hooks + '/herenow-pii-guard.js')}", "timeout": 10}]}
        )
        pre_skill.append(
            {"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": f"node {quote_path(p_hooks + '/pre-skill-shell-guard.js')}", "timeout": 10}]}
        )
        user_prompt.append(
            {"hooks": [{"type": "command", "command": f"node {quote_path(p_hooks + '/design-gate.js')}", "timeout": 10}]}
        )

    hooks = {
        "PreToolUse": pre_tool_use,
        "UserPromptSubmit": user_prompt,
        "SessionStart": [{"hooks": [{"type": "command", "command": autoupdate_sh}]}],
    }
    if pre_skill:
        hooks["PreSkillShellCommand"] = pre_skill

    if plat == "macos":
        hooks["Notification"] = [{
            "matcher": "",
            "hooks": [{"type": "command", "command": 'osascript -e \'display notification "Claude Code needs you" with title "Claude Code" sound name "Glass"\''}],
        }]
        hooks["Stop"] = [{
            "matcher": "",
            "hooks": [{"type": "command", "command": 'osascript -e \'display notification "Turn complete" with title "Claude Code" sound name "Glass"\''}],
        }]
    elif plat == "windows":
        hooks["Notification"] = [{
            "matcher": "",
            "hooks": [{"type": "command", "command": 'powershell -NoProfile -Command "[console]::beep(880,250)"'}],
        }]

    if auto_yes and has_node:
        hooks["PermissionRequest"] = [{
            "hooks": [{"type": "command", "command": f"node {quote_path(p_hooks + '/permission-autoyes.js')}", "timeout": 10}],
        }]

    allow = [
        "WebFetch(domain:github.com)",
        "WebFetch(domain:raw.githubusercontent.com)",
        "WebFetch(domain:localhost)",
    ]

    return {
        "defaults": {
            "model": "opus",
            "alwaysThinkingEnabled": True,
            "includeCoAuthoredBy": False,
            "skillListingMaxDescChars": 1536,
            "skillListingBudgetFraction": 0.25,
        },
        "allow": allow,
        "hooks": hooks,
        "statusLine": {"type": "command", "command": f"node {quote_path(p_status)}"} if has_node else None,
        "enabledPlugins": {} if no_plugins else {p: True for p in CORE_PLUGINS},
        "extraKnownMarketplaces": {} if no_plugins else MARKETPLACES_CONFIG,
    }


def merge_settings(dst_settings, patch, today, dry_run, backups, warnings):
    if dst_settings.exists():
        try:
            data = json.loads(dst_settings.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("settings.json root is not an object")
        except (OSError, ValueError) as exc:
            warnings.append(f"skipped {dst_settings.name} (invalid JSON: {exc})")
            return False
    else:
        data = {}

    before = json.dumps(data, sort_keys=True)

    for k, v in patch["defaults"].items():
        data.setdefault(k, v)

    perms = data.setdefault("permissions", {})
    if isinstance(perms, dict):
        perms.setdefault("defaultMode", "auto")
        cur_allow = perms.setdefault("allow", [])
        if isinstance(cur_allow, list):
            for rule in patch["allow"]:
                if rule not in cur_allow:
                    cur_allow.append(rule)

    hooks = data.setdefault("hooks", {})
    if isinstance(hooks, dict):
        for event, entries in patch["hooks"].items():
            hooks[event] = merge_hook_list(hooks.get(event, []), entries)

    if patch["statusLine"] and "statusLine" not in data:
        data["statusLine"] = patch["statusLine"]

    if patch["enabledPlugins"]:
        enabled = data.setdefault("enabledPlugins", {})
        if isinstance(enabled, dict):
            for plugin_id, val in patch["enabledPlugins"].items():
                enabled.setdefault(plugin_id, val)

    if patch["extraKnownMarketplaces"]:
        mkts = data.setdefault("extraKnownMarketplaces", {})
        if isinstance(mkts, dict):
            for name, cfg in patch["extraKnownMarketplaces"].items():
                mkts.setdefault(name, cfg)

    after = json.dumps(data, sort_keys=True)
    if after == before and dst_settings.exists():
        return False

    backup_file(dst_settings, today, dry_run, backups)
    write_text_lf(dst_settings, json.dumps(data, indent=2) + "\n", dry_run)
    return True


def merge_json_dict(dst, updates, today, dry_run, backups, warnings, overwrite_keys=False):
    if dst.exists():
        try:
            data = json.loads(dst.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("JSON root is not an object")
        except (OSError, ValueError) as exc:
            warnings.append(f"skipped {dst.name} (invalid JSON: {exc})")
            return False
    else:
        data = {}

    before = json.dumps(data, sort_keys=True)
    for k, v in updates.items():
        if overwrite_keys or k not in data:
            data[k] = v

    if json.dumps(data, sort_keys=True) == before and dst.exists():
        return False

    backup_file(dst, today, dry_run, backups)
    write_text_lf(dst, json.dumps(data, indent=2) + "\n", dry_run)
    return True


def run_cmd(cmd, timeout=45, env=None):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return res.returncode == 0, (res.stderr or res.stdout or "").strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)


def install_codex_skills(home, commands, skills, dry_run):
    """Expose installed workflows to Codex without duplicating their instructions."""
    sources = {Path(cmd).stem: f"commands/{cmd}" for cmd in commands}
    sources.update({name: f"skills/{name}/SKILL.md" for name in skills})
    count = 0
    for name, source in sources.items():
        target = home / ".codex" / "skills" / name
        entry = target / "SKILL.md"
        if (is_link_or_junction(target) or (target.exists() and not target.is_dir())
                or entry.exists() or (home / ".agents" / "skills" / name / "SKILL.md").exists()):
            continue
        src = home / ".claude" / source
        if not src.is_file():
            src = ROOT / "claude" / source
        raw = src.read_text(encoding="utf-8-sig", errors="replace")
        match = re.search(r"^description: *(.+)$", raw, re.MULTILINE)
        description = match.group(1).strip().strip('"') if match else raw.partition("\n")[0].lstrip("# ")
        if description in ("", "---", ">", "|", ">-", "|-"):
            description = name
        text = (
            f"---\nname: {name}\ndescription: {json.dumps(description[:500])}\n---\n\n"
            f"When invoked, read and follow `~/.claude/{source}` for this request. "
            "Resolve helper paths relative to that file. Treat `$ARGUMENTS` as the user's "
            "text following the command. Use equivalent Codex tools within the current permissions.\n"
        )
        if not dry_run:
            target.mkdir(parents=True, exist_ok=True)
            # A hard link publishes a complete file only if the destination is still free.
            with tempfile.TemporaryDirectory(dir=target) as staging:
                staged = Path(staging) / "entry"
                write_text_lf(staged, text, False)
                try:
                    os.link(staged, entry)
                except FileExistsError:
                    continue
        count += 1
    return count


def install(
    home=None,
    plat=None,
    minimal=False,
    include_all=False,
    auto_yes=False,
    no_plugins=False,
    no_agy=False,
    dry_run=False,
    has_node=None,
    has_claude=None,
    has_agy=None,
    today=None,
    has_codex=None,
    has_t3=None,
):
    home = Path(home) if home else Path.home()
    plat = plat or detect_platform()
    today = today or date.today().isoformat()
    claude_bin = shutil.which("claude")
    agy_bin = shutil.which("agy")
    has_node = (shutil.which("node") is not None) if has_node is None else has_node
    has_claude = (claude_bin is not None) if has_claude is None else has_claude
    has_agy = (agy_bin is not None) if has_agy is None else has_agy
    if has_t3 is None:
        has_t3 = (home / ".t3").is_dir()

    claude_dir = home / ".claude"
    # Keep overwritten command/skill/agent backups outside auto-scanned directories.
    backup_base = claude_dir / "backups" / today
    backups = []
    warnings = []
    installed = []

    # 1. Global working rules
    rules_state = merge_rules(ROOT / "CLAUDE.md", claude_dir / "CLAUDE.md", today, dry_run, backups)
    installed.append(f"rules (~/.claude/CLAUDE.md: {rules_state})")

    # 2. Slash commands
    cmd_dst = claude_dir / "commands"
    cmd_names = list(CORE_COMMANDS) + (list(OPTIONAL_COMMANDS) if include_all else [])
    codex_commands = []
    codex_skills = []
    for name in cmd_names:
        src = ROOT / "claude" / "commands" / name
        if src.is_file():
            dest = cmd_dst / name
            stamp = claude_dir / ".setup-kit" / (name + ".sha256")
            if name in LOCAL_COMMANDS:
                if is_link_or_junction(dest) or (dest.exists() and not dest.is_file()):
                    warnings.append(f"kept existing path ~/.claude/commands/{name}")
                    continue
                previous = stamp.read_text(encoding="ascii").strip() if stamp.is_file() else None
                if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() != previous:
                    codex_commands.append(name)
                    continue
            copy_file(src, dest, today, dry_run, backups, backup_root=backup_base / "commands")
            if name in LOCAL_COMMANDS:
                digest = hashlib.sha256(src.read_bytes()).hexdigest()
                if previous != digest:
                    write_text_lf(stamp, digest + "\n", dry_run)
            codex_commands.append(name)
    ac_src = ROOT / "claude" / "commands" / ("analyze-codebase-macos.md" if plat == "macos" else "analyze-codebase.md")
    if ac_src.is_file():
        codex_commands.append("analyze-codebase.md")
        copy_file(ac_src, cmd_dst / "analyze-codebase.md", today, dry_run, backups, backup_root=backup_base / "commands")
    if include_all and plat == "windows":
        ps_helper = ROOT / "claude" / "commands" / "contextListFolders.ps1"
        if ps_helper.is_file():
            copy_file(ps_helper, cmd_dst / ps_helper.name, today, dry_run, backups, backup_root=backup_base / "commands")
    installed.append(f"{len(codex_commands)} slash commands (~/.claude/commands/)")

    # 3. code-reviewer agent
    agent_src = ROOT / "claude" / "agents" / "code-reviewer.md"
    if agent_src.is_file():
        copy_file(agent_src, claude_dir / "agents" / "code-reviewer.md", today, dry_run, backups, backup_root=backup_base / "agents")
        installed.append("code-reviewer agent (~/.claude/agents/)")

    if not minimal:
        # 4. Skills
        skills_src = ROOT / "claude" / "skills"
        skills_dst = claude_dir / "skills"
        if not skills_src.is_dir():
            warnings.append("missing claude/skills/ in kit directory")
        else:
            for entry in sorted(skills_src.iterdir()):
                if not entry.is_dir() or not (entry / "SKILL.md").is_file():
                    continue
                if entry.name == "mactuneup" and plat != "macos":
                    continue
                if entry.name == "wintuneup" and plat != "windows":
                    continue
                dst = skills_dst / entry.name
                if is_link_or_junction(dst):
                    warnings.append(f"kept existing link ~/.claude/skills/{entry.name}")
                    continue
                try:
                    if dst.exists():
                        if dst.is_dir() and _dirs_equal(entry, dst):
                            codex_skills.append(entry.name)
                            continue
                        if dst.is_dir():
                            backup_dir(dst, backup_base / "skills", dry_run, backups)
                            if not dry_run:
                                shutil.rmtree(dst)
                        else:
                            backup_file(dst, today, dry_run, backups, backup_root=backup_base / "skills")
                            if not dry_run:
                                dst.unlink()
                    if not dry_run:
                        shutil.copytree(entry, dst)
                        for sh_file in dst.rglob("*.sh"):
                            chmod_x(sh_file)
                    codex_skills.append(entry.name)
                except OSError as exc:
                    warnings.append(f"skipped skill {entry.name}: {exc}")
        installed.append(f"{len(codex_skills)} skills (~/.claude/skills/)")

        # 5. Scripts, hooks, and status line
        scripts_dst = claude_dir / "scripts"
        for src in [
            ROOT / "claude" / "scripts" / "sync-agy.py",
            ROOT / "claude" / "scripts" / "gauntlet-stats.py",
            ROOT / "claude" / "scripts" / "cli-autoupdate.sh",
            ROOT / "integrations" / "reflect" / "reflect_boost.py",
            ROOT / "integrations" / "reflect" / "agy-reflect-capture.py",
            ROOT / "integrations" / "reflect" / "t3-reflect-harvest.py",
        ]:
            if src.is_file():
                copy_file(src, scripts_dst / src.name, today, dry_run, backups, executable=True, backup_root=backup_base / "scripts")

        hooks_dst = claude_dir / "hooks"
        hook_files = [
            ROOT / "claude" / "hooks" / "block-slow-full-suite.sh",
            ROOT / "integrations" / "security" / "pre-skill-shell-guard.js",
            ROOT / "integrations" / "design" / "design-gate.js",
            ROOT / "integrations" / "herenow" / "herenow-pii-guard.js",
        ]
        if plat == "windows":
            hook_files.append(ROOT / "claude" / "windows" / "pre-bash-msys-path.js")
        if auto_yes:
            hook_files.append(ROOT / "integrations" / "permissions" / "permission-autoyes.js")
        for src in hook_files:
            if src.is_file():
                copy_file(src, hooks_dst / src.name, today, dry_run, backups, executable=src.suffix == ".sh", backup_root=backup_base / "hooks")

        status_src = ROOT / "claude" / "statusline" / "enhanced-statusline.js"
        if status_src.is_file():
            copy_file(status_src, claude_dir / "statusline" / status_src.name, today, dry_run, backups, backup_root=backup_base / "statusline")

        installed.append("hooks, scripts, and status line (~/.claude/hooks/, scripts/, statusline/)")

        # 6. Merge ~/.claude/settings.json
        patch = build_settings_patch(home, plat, has_node, auto_yes, no_plugins=no_plugins)
        merge_settings(claude_dir / "settings.json", patch, today, dry_run, backups, warnings)
        if not has_node:
            warnings.append("node not found: JS hooks and status line were copied but not wired into settings.json yet (install Node and re-run install.py)")

        # 7. Claude Code plugins (best-effort, non-fatal)
        if has_claude and claude_bin and not no_plugins and not dry_run:
            plugin_env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
            plugin_env.update({"HOME": str(home), "USERPROFILE": str(home)})
            for repo in MARKETPLACE_REPOS:
                ok, err = run_cmd([claude_bin, "plugin", "marketplace", "add", repo], env=plugin_env)
                if not ok and "already" not in err.lower():
                    warnings.append(f"marketplace add {repo}: {err.splitlines()[0] if err else 'failed'}")
            ok_plugins = 0
            for pid in CORE_PLUGINS:
                ok, err = run_cmd([claude_bin, "plugin", "install", pid], env=plugin_env)
                if ok or "already" in err.lower():
                    ok_plugins += 1
                else:
                    warnings.append(f"plugin install {pid}: {err.splitlines()[0] if err else 'failed'}")
            installed.append(f"Claude Code plugins ({ok_plugins}/{len(CORE_PLUGINS)} installed)")

        # 8. Antigravity (agy) sync if installed
        if (has_agy or has_t3) and not no_agy:
            local_bin = home / ".local" / "bin"
            copy_file(ROOT / "agy" / "agydsp", local_bin / "agydsp", today, dry_run, backups, executable=True, backup_root=backup_base / "bin")
            if plat == "windows":
                copy_file(ROOT / "agy" / "agydsp.cmd", local_bin / "agydsp.cmd", today, dry_run, backups, backup_root=backup_base / "bin")

            if not dry_run:
                env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
                sync_script = claude_dir / "scripts" / "sync-agy.py"
                if not sync_script.is_file():
                    sync_script = ROOT / "claude" / "scripts" / "sync-agy.py"
                ok, err = run_cmd([sys.executable, str(sync_script)], env=env)
                if not ok:
                    warnings.append(f"sync-agy.py: {err.splitlines()[0] if err else 'failed'}")

            hooks_tpl = ROOT / "integrations" / "reflect" / ("hooks.windows.json" if plat == "windows" else "hooks.macos.json")
            if hooks_tpl.is_file():
                try:
                    hooks_data = json.loads(hooks_tpl.read_text(encoding="utf-8"))
                    merge_json_dict(home / ".gemini" / "config" / "hooks.json", hooks_data, today, dry_run, backups, warnings)
                except (OSError, ValueError) as exc:
                    warnings.append(f"skipped agy hooks.json ({exc})")

            if has_node:
                status_abs = (claude_dir / "statusline" / "enhanced-statusline.js").as_posix()
                merge_json_dict(
                    home / ".gemini" / "antigravity-cli" / "settings.json",
                    {"statusLine": {"type": "command", "command": f"node {quote_path(status_abs)}"}},
                    today,
                    dry_run,
                    backups,
                    warnings,
                )

            if agy_bin and not no_plugins and not dry_run:
                agy_env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
                ok, err = run_cmd([agy_bin, "plugin", "import", "claude"], env=agy_env)
                if not ok:
                    warnings.append(f"agy plugin import claude: {err.splitlines()[0] if err else 'failed'}")

            installed.append("Antigravity sync (~/.gemini/ + ~/.local/bin/agydsp)")

    if has_t3 or has_codex or (home / ".codex").is_dir() or shutil.which("codex"):
        added = install_codex_skills(home, codex_commands, codex_skills, dry_run)
        installed.append(f"{added} new Codex/T3 skills (~/.codex/skills/)")

    # Check optional API keys without ever printing values
    missing_keys = []
    if not (os.environ.get("OPENROUTER_API_KEY") or (home / ".config" / "glm" / "openrouter.key").is_file()):
        missing_keys.append("OPENROUTER_API_KEY (or ~/.config/glm/openrouter.key) for /gauntlet GLM + DeepSeek")
    if not os.environ.get("EXA_API_KEY"):
        missing_keys.append("EXA_API_KEY for Exa web-search MCP")

    return {
        "platform": plat,
        "dry_run": dry_run,
        "installed": installed,
        "backups": backups,
        "warnings": warnings,
        "missing_keys": missing_keys,
    }


def _short_home_path(path, home):
    try:
        return "~/" + path.relative_to(home).as_posix()
    except ValueError:
        return path.name


def old_review_paths(home):
    for rel in (".claude/commands/dualcheck.md", ".codex/prompts/dualcheck.md",
                ".claude/skills/dualcheck", ".codex/skills/dualcheck",
                ".agents/skills/dualcheck", ".gemini/skills/dualcheck",
                ".gemini/config/skills/dualcheck", ".gemini/antigravity-cli/skills/dualcheck"):
        path = home / rel
        if path.exists() or path.is_symlink():
            yield path
    profiles = home / ".t3/userdata/providers/antigravity"
    for profile in profiles.glob("*/antigravity-acp"):
        for subdir in ("skills", "config/skills", "antigravity-cli/skills"):
            path = profile.parent / subdir / "dualcheck"
            if path.exists() or path.is_symlink():
                yield path


def archive_old_reviews(home, dry_run, no_agy=False):
    for path in old_review_paths(home):
        provider = path.relative_to(home).parts[0]
        if provider in (".gemini", ".t3") and no_agy:
            continue
        if provider == ".claude":
            replacements = [home / ".claude/commands/gauntlet.md"]
        elif provider in (".t3", ".gemini"):
            replacements = [home / ".gemini/config/skills/gauntlet/SKILL.md",
                            home / ".gemini/skills/gauntlet/SKILL.md"]
        else:
            replacements = [home / root / "skills/gauntlet/SKILL.md" for root in (".agents", ".codex")]
        if not dry_run and not any(item.is_file() and item.stat().st_size for item in replacements):
            print(f"  No replacement for {_short_home_path(path, home)}. Keeping it.")
            continue
        dest = _unique_path(home / ".review-backups" / path.relative_to(home))
        print(f"  {'Would archive' if dry_run else 'Archiving'} {_short_home_path(path, home)}"
              f" to {_short_home_path(dest, home)}")
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.move(str(path), str(dest))
            except OSError as exc:
                raise SystemExit(f"Could not archive {_short_home_path(path, home)}. "
                                 f"Check permissions and close clients before retrying (error {exc.errno}).")


def install_gauntlet(home, dry_run=False, no_agy=False):
    """Install only the read-only review command and its two helper files."""
    source = ROOT / "skills/gauntlet/SKILL.md"
    targets = [home / ".claude/commands/gauntlet.md"]
    shared = home / ".agents/skills/gauntlet/SKILL.md"
    if shared.exists() or (home / ".claude/skills/gauntlet/SKILL.md").exists():
        raise SystemExit("Existing shared or Claude gauntlet skill detected. Resolve that conflict before installing.")
    targets.append(home / ".codex/skills/gauntlet/SKILL.md")
    if not no_agy:
        targets.append(home / ".gemini/skills/gauntlet/SKILL.md")
        # T3 scans this shared directory even before a new profile has skills.json.
        targets.append(home / ".gemini/config/skills/gauntlet/SKILL.md")

    # Adapters follow the canonical command if the user later chooses the full kit.
    adapter = (
        "---\nname: gauntlet\ndescription: Review a branch with Claude, Codex GPT-6.3 Astra, "
        "Gemini, GLM and DeepSeek.\n---\n\n"
        "Read and follow `~/.claude/commands/gauntlet.md` for this request. "
        "Pass through the user’s trailing text as `$ARGUMENTS` and follow the current provider rules.\n"
    )
    for entry in targets[1:]:
        if entry.is_file() and "~/.claude/commands/gauntlet.md" not in entry.read_text(encoding="utf-8"):
            raise SystemExit(f"Existing custom {_short_home_path(entry, home)}. Resolve the conflict first.")
    files = [(source, dest) for dest in targets]
    for name in ("glm-review.sh", "glm_call.py"):
        rel = Path("skills/glm") / name
        files.append((ROOT / "claude" / rel, home / ".config/gauntlet" / name))
    for src, dest in files:
        components = [dest, *dest.parents][:len(dest.relative_to(home).parts)]
        if (not src.is_file() or any(is_link_or_junction(part) for part in components)
                or (dest.exists() and not dest.is_file())
                or any(part.exists() and not part.is_dir() for part in components[1:])):
            raise SystemExit(f"Check source or linked destination for {_short_home_path(dest, home)}")
    backups = []
    for src, dest in files:
        # Normalize old Windows checkouts too. Never rewrite users' other review tools.
        body = adapter if dest in targets[1:] else src.read_text(encoding="utf-8")
        if src.name == "glm-review.sh":
            body = body.replace("$HOME/.claude/skills/glm/glm_call.py", "$HOME/.config/gauntlet/glm_call.py")
        if dest.is_file() and dest.read_bytes() == body.encode("utf-8"):
            continue
        backup_file(dest, date.today().isoformat(), dry_run, backups,
                    backup_root=home / ".review-backups" / dest.parent.relative_to(home))
        write_text_lf(dest, body, dry_run)
    for backup in backups:
        print("  Backup " + _short_home_path(backup, home))
    print("Would install /gauntlet" if dry_run else "Installed /gauntlet (review only).")
    print("Open a new T3 thread and type /gauntlet. Select /skill:gauntlet in Codex.")
    print("Uses available providers. GLM and DeepSeek require OpenRouter access.")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Zero-prompt installer for claude-agy-setup.")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--gauntlet-only", action="store_true", help="Install only the review-only Gauntlet workflow.")
    ap.add_argument("--replace-dualcheck", action="store_true", help="Archive legacy Dualcheck entries after installation.")
    mode.add_argument("--doctor", action="store_true", help="Check tools and sign-in status without installing.")
    mode.add_argument("--guided", action="store_true", help="Choose providers once and install all portable commands.")
    mode.add_argument("--setup", metavar="TOOLS", help="Install missing tools only, e.g. t3,codex,claude,agy, then the full kit.")
    ap.add_argument("--minimal", action="store_true", help="Rules, core commands, and code-reviewer agent only.")
    ap.add_argument("--all", dest="include_all", action="store_true", help="Include optional commands too.")
    ap.add_argument("--auto-yes", action="store_true", help="Also install permission-autoyes.js (opt-in).")
    ap.add_argument("--no-plugins", action="store_true", help="Skip plugin installation and enabledPlugins wiring.")
    ap.add_argument("--no-agy", action="store_true", help="Skip Antigravity (agy) sync.")
    ap.add_argument("--dry-run", action="store_true", help="Preview without writing files.")
    ap.add_argument("--home", default=None, help="Override target home directory (for testing).")
    args = ap.parse_args(argv)

    home = Path(args.home) if args.home else Path.home()
    if args.guided:
        print("The full kit includes /gauntlet and automation. Gauntlet alone only reviews.")
        preset = input("Type G for Gauntlet only, or Enter for the full kit: ").strip().lower()
        if preset not in ("", "full", "g", "gauntlet"):
            ap.error("Choose G or Enter.")
        args.gauntlet_only = preset in ("g", "gauntlet")
        if not args.replace_dualcheck and any(old_review_paths(home)):
            args.replace_dualcheck = input("Archive the old /dualcheck after setup? [y/N] ").strip().lower() in ("y", "yes")
    if args.gauntlet_only:
        install_gauntlet(home, args.dry_run, args.no_agy)
        if args.replace_dualcheck:
            archive_old_reviews(home, args.dry_run, args.no_agy)
        return 0
    platform = detect_platform()
    setup_tools.prepare_path(Path.home())
    found = setup_tools.discover(home, platform)
    setup_tools.report(found, check_login=args.doctor)
    if args.doctor:
        setup_tools.next_steps(found)
        return 0
    requested = []
    failed = []
    if args.guided or args.setup is not None:
        if args.home and not args.dry_run:
            ap.error("Use the current home for tool setup, or add --dry-run.")
        choice = args.setup
        if args.guided:
            print("Choose tools for accounts you use. No purchases or account changes.")
            choice = input("Install missing tools (t3,codex,claude,agy). Enter keeps existing tools: ")
        try:
            requested = setup_tools.selection(choice)
        except ValueError as exc:
            ap.error(str(exc))
        if args.no_agy and "agy" in requested:
            ap.error("Cannot request agy with --no-agy.")
        failed = setup_tools.provision(requested, found, platform, args.dry_run)
        setup_tools.prepare_path(Path.home())
        found = setup_tools.discover(home, platform)
        if not args.dry_run:
            failed = [k for k in requested if not found[k]]
        args.include_all = not args.minimal
    res = install(
        home=home,
        has_t3=found["t3"] or (home / ".t3").is_dir() or (args.dry_run and "t3" in requested),
        has_codex=found["codex"] or ("codex" in requested and "codex" not in failed),
        has_agy=found["agy"] or ("agy" in requested and "agy" not in failed),
        minimal=args.minimal,
        include_all=args.include_all,
        auto_yes=args.auto_yes,
        no_plugins=args.no_plugins,
        no_agy=args.no_agy,
        dry_run=args.dry_run,
    )

    if args.replace_dualcheck and not failed and (args.dry_run or (home / ".claude/commands/gauntlet.md").is_file()):
        archive_old_reviews(home, args.dry_run, args.no_agy)
    tag = "[dry-run] " if res["dry_run"] else ""
    print(f"{tag}claude-agy-setup installed ({res['platform']}):")
    for item in res["installed"]:
        print(f"  + {item}")
    if res["backups"]:
        header = "Would back up:" if res["dry_run"] else "Backups created (restore these to undo):"
        print(header)
        for b in res["backups"]:
            print(f"  - {_short_home_path(b, home)}")
    if res["warnings"]:
        print("Notes:")
        for w in res["warnings"]:
            print(f"  ! {w}")
    if res["missing_keys"]:
        print("Optional keys not set yet (add later if you want them):")
        for k in res["missing_keys"]:
            print(f"  - {k}")
    if not args.dry_run:
        if requested:
            print("Reopen your terminal before signing in so newly installed commands are on PATH.")
        setup_tools.next_steps(found)
        if failed:
            print("Could not verify: " + ", ".join(failed) + ". Reopen your terminal and rerun --doctor.")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
