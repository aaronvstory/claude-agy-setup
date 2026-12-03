"""Build the kit overview page from INVENTORY.md.

Usage:
    python site/build.py            -> writes site/dist/index.html
Publish (Git Bash; on Windows Claude Code keep the env -u):
    env -u MSYS_NO_PATHCONV bash ~/.claude/skills/here-now/scripts/publish.sh site/dist --slug "$(cat site/SLUG)" --client claude-code
Rebuild and republish after every kit change that touches INVENTORY.md, README.md or START-HERE.md.
"""
import html
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/aaronvstory/claude-agy-setup"
ALL = ["cc", "agy", "win", "mac"]
LABEL = {"cc": "Claude Code", "agy": "agy", "win": "Windows", "mac": "Mac"}
e = html.escape


def git(*args):
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def where(on):
    """A short tag only when an item is not on every platform."""
    on = set(on)
    if "rule" in on:
        return "agy: as a rule"
    if on == {"cc"}:
        return "Claude Code only"
    if on == {"agy"}:
        return "agy only"
    if on == {"win"} or on == {"cc", "win"}:
        return "Windows only"
    if "win" not in on:
        return "Mac only"
    if "mac" not in on:
        return "Windows only"
    return ""


def row(item, tags=(), needs=""):
    name, what = item["name"], item["what"]
    what = re.sub(r"^" + re.escape(name) + r"\s*-\s*", "", what)  # "/deep - Deep Dive Mode" -> "Deep Dive Mode"
    tag_html = "".join(f'<span class="tag">{e(t)}</span>' for t in tags if t)
    extra = ""
    if item.get("members"):
        names = ", ".join(f'<span style="white-space:nowrap">{e(m)}</span>' for m in item["members"])  # no break inside a name
        extra = f'<span class="needs">Includes: {names}</span>'
    elif needs and needs not in ("-", "—"):
        extra = f'<span class="needs">Needs: {e(needs)}</span>'
    return (f'<li class="row"><div class="top"><code class="name" title="{e(name)}">{e(name)}</code>{tag_html}</div>'
            f'<p class="what">{e(what)}{extra}</p></li>')


def section(sid, title, rows, note=""):
    note_html = f'<p class="note">{e(note)}</p>' if note else ""
    return (f'<details class="group" id="{sid}" open><summary><h3>{e(title)}</h3><span class="count">{len(rows)}</span></summary>'
            f'{note_html}<ul class="rows">{"".join(rows)}</ul></details>')


def build():
    d = inventory.load()
    commit, when = git("rev-parse", "--short", "HEAD") or "local", date.today().isoformat()
    groups = [
        ("commands", "Slash commands", [row(c, [where(c["on"]), "optional" if c["group"] == "optional" else ""], c["needs"]) for c in d["commands"]],
         "agy gets every command as a skill of the same name."),
        ("skills", "Skills", [row(s, ["required for UI" if s.get("core") else "", where(s["on"]), "install from source" if s["source"].startswith(("not in public", "install fresh")) else ""], s["needs"]) for s in d["skills"]],
         "Shared by Claude Code and agy."),
        ("hooks", "Agent, hooks and scripts", [row(h, [where(h["on"])]) for h in d["hooks"]],
         "agy has no tool hooks: where a hook guards something, agy follows the same rule from its synced rules."),
        ("plugins", "Plugins", [row(p, [where(p["on"])]) for p in d["plugins"]],
         "Claude Code installs them; agy imports them or installs them from their repo (AGY-SETUP.md)."),
        ("mcp", "MCP servers", [row(m, [where(m["on"])], m["needs"]) for m in d["mcp"]], "Bring your own keys. The kit holds none."),
    ]
    jump = "".join(f'<a href="#{sid}">{e(t)} <span class="count">{len(r)}</span></a>' for sid, t, r, _ in groups)
    body = "".join(section(*g) for g in groups)
    page = (Path(__file__).resolve().parent / "template.html").read_text(encoding="utf-8")
    for k, v in {"{{REPO}}": REPO, "{{JUMP}}": jump, "{{GROUPS}}": body, "{{COMMIT}}": e(commit), "{{DATE}}": when,
                 "{{TOTAL}}": str(sum(len(r) for _, _, r, _ in groups))}.items():
        page = page.replace(k, v)
    assert "{{" not in page, "unfilled placeholder in template"
    out = ROOT / "site" / "dist" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(page)} bytes, {sum(len(r) for _, _, r, _ in groups)} items, commit {commit})")


if __name__ == "__main__":
    build()
