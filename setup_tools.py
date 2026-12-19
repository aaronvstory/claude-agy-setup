"""Discover local clients and install only tools selected by the user."""
import os
import shutil
import subprocess
from pathlib import Path

TOOLS = {
    "t3": ("T3 Code desktop", "https://t3.codes/download"),
    "codex": ("Codex / ChatGPT", "https://chatgpt.com/codex/install"),
    "claude": ("Claude Code / Anthropic", "https://claude.ai/install"),
    "agy": ("Antigravity / Google", "https://antigravity.google/cli/install"),
}


def desktop_present(home, platform):
    if platform == "macos":
        roots = [Path("/Applications"), home / "Applications"]
        return any(list(root.glob("T3 Code*.app")) for root in roots)
    if platform == "windows":
        roots = [home / "AppData/Local/Programs", home / "AppData/Local"]
        roots.extend(Path(os.environ[key]) for key in ("ProgramFiles", "LOCALAPPDATA") if key in os.environ)
        return any(list(root.glob("[Tt]3*[Cc]ode*/[Tt]3*[Cc]ode*.exe")) for root in roots)
    entries = [home / ".local/share/applications", Path("/usr/share/applications"),
               Path("/usr/local/share/applications")]
    return bool(shutil.which("t3-code") or shutil.which("t3code") or
                any(list(folder.glob("*[Tt]3*[Cc]ode*.desktop")) for folder in entries) or
                list((home / "Applications").glob("[Tt]3*[Cc]ode*.AppImage")))


def discover(home, platform):
    return {"t3": desktop_present(home, platform),
            **{name: bool(shutil.which(name)) for name in ("codex", "claude", "agy")}}


def report(found, check_login=False):
    for name, present in found.items():
        status = "installed" if present else "not detected"
        if present and check_login and name in ("codex", "claude", "agy"):
            args = {"codex": ["login", "status"], "claude": ["auth", "status"], "agy": ["login", "--status"]}[name]
            try:
                proc = subprocess.run([shutil.which(name), *args], stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
                status += ", signed in" if proc.returncode == 0 else ", sign-in unverified"
            except (OSError, subprocess.TimeoutExpired):
                status += ", sign-in unverified"
        print(f"  {name}  {TOOLS[name][0]} - {status}")


def selection(value):
    names = {item.strip().lower() for item in value.split(",") if item.strip()}
    unknown = names.difference(TOOLS)
    if unknown:
        raise ValueError("Choose from t3, codex, claude, agy.")
    return [key for key in TOOLS if key in names]


def installer(name, platform):
    if name == "t3":
        if platform == "macos" and shutil.which("brew"):
            return ["brew", "install", "--cask", "t3-code"]
        if platform == "windows" and shutil.which("winget"):
            return ["winget", "install", "--id", "T3Tools.T3Code", "--exact"]
        return None
    url = TOOLS[name][1]
    if platform == "windows":
        return ["powershell.exe", "-NoProfile", "-Command",
                f"$ErrorActionPreference='Stop'; irm '{url}.ps1' | iex"]
    shell = "sh" if name == "codex" else "bash"
    return ["bash", "-o", "pipefail", "-c", f"curl -fsSL {url}.sh | {shell}"]


def provision(names, found, platform, dry_run):
    failed = []
    for name in names:
        if found[name]:
            continue
        cmd = installer(name, platform)
        if cmd is None:
            print("Install T3 Code desktop from https://t3.codes/download then reopen the app.")
            failed.append(name)
            continue
        print(("Would run " if dry_run else "Running ") + " ".join(cmd), flush=True)
        if dry_run:
            continue
        try:
            if subprocess.run(cmd, timeout=900).returncode:
                failed.append(name)
        except (OSError, subprocess.TimeoutExpired):
            failed.append(name)
    return failed


def prepare_path(home):
    # Standalone installers may change only the next shell's PATH.
    for folder in (home / ".local/bin", home / ".antigravity/bin", home / ".agy/bin"):
        if folder.is_dir() and str(folder) not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + str(folder)


def next_steps(found):
    if found["codex"]:
        print("Codex: run codex login if needed. Choose ChatGPT or your configured account.")
    if found["claude"]:
        print("Claude Code: run claude auth login if needed. Select your Claude account or Console.")
    if found["agy"]:
        print("Antigravity: run agy login and finish Google sign-in if needed.")
    if not any(found[k] for k in ("codex", "claude", "agy")):
        print("No provider CLI detected. Run install.py --guided to choose one.")
    print("T3 Code: open a project, select a signed-in provider, then start a fresh thread.")
    print("Type /handoff, /cleanup or /gauntlet. Codex lists /skill:name and also accepts $name.")
