"""Build the kit overview page from INVENTORY.md.

Usage:
    python site/build.py            -> writes site/dist/index.html
Publish (Git Bash; on Windows Claude Code keep the env -u):
    env -u MSYS_NO_PATHCONV bash ~/.claude/skills/here-now/scripts/publish.sh site/dist --slug "$(cat site/SLUG)" --client claude-code
Rebuild and republish after every kit change that touches INVENTORY.md, README.md or START-HERE.md.
"""
import html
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
    missing = [k for k in ALL if k not in on]
    if not missing:
        return ""
    if missing == ["win"]:
        return "Mac only"
    if missing == ["mac"]:
        return "Windows only"
    if missing == ["agy"]:
        return "Claude Code only"
    return " · ".join(LABEL[k] for k in on)


def row(name, what, tags=(), needs=""):
    tag_html = "".join(f'<span class="tag">{e(t)}</span>' for t in tags if t)
    needs_html = f'<span class="needs">Needs: {e(needs)}</span>' if needs and needs not in ("-", "—") else ""
    return (f'<li class="row"><code class="name" title="{e(name)}">{e(name)}</code>'
            f'<p class="what">{e(what)}{needs_html}</p><span class="tags">{tag_html}</span></li>')


def section(sid, title, rows, note=""):
    note_html = f'<p class="note">{e(note)}</p>' if note else ""
    return (f'<section class="group" id="{sid}" aria-labelledby="{sid}-h"><h3 id="{sid}-h">{e(title)}'
            f' <span class="count">{len(rows)}</span></h3>{note_html}<ul class="rows">{"".join(rows)}</ul></section>')


def build():
    d = inventory.load()
    commit, when = git("rev-parse", "--short", "HEAD") or "local", date.today().isoformat()
    groups = [
        ("commands", "Slash commands", [row(c["name"], c["what"], [where(c["on"]), "optional" if c["group"] == "optional" else ""], c["needs"]) for c in d["commands"]],
         "Mac twins (sp, triplecheck, dualcheck, analyze-codebase) install under the same name on a Mac."),
        ("skills", "Skills", [row(s["name"], s["what"], [where(s["on"]), "install from source" if s["source"].startswith(("not in public", "install fresh")) else ""], s["needs"]) for s in d["skills"]],
         "In agy, every skill is also a /name command."),
        ("hooks", "Agent, hooks and scripts", [row(h["name"], h["what"], [where(h["on"])]) for h in d["hooks"]], ""),
        ("plugins", "Claude Code plugins", [row(p["name"], p["what"], [where(p["on"])]) for p in d["plugins"]], ""),
        ("mcp", "MCP servers", [row(m["name"], m["what"], [where(m["on"])], m["needs"]) for m in d["mcp"]], "Bring your own keys. The kit holds none."),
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
