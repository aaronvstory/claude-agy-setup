"""Read INVENTORY.md into plain data for the kit page. The page is built from this, never hand-kept.

Usage: python site/inventory.py  -> prints the parsed sections as JSON (a quick check).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def clean(cell):
    cell = cell.strip()
    cell = re.sub(r"`([^`]*)`", r"\1", cell)
    cell = re.sub(r"\*\*([^*]*)\*\*", r"\1", cell)
    return cell.replace("\\|", "|").strip()


def first_sentence(text, limit=150):
    text = text.replace("...", "").strip()
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    s = m.group(1) if m else text
    return s if len(s) <= limit else s[: limit - 1].rsplit(" ", 1)[0] + "…"


def sections(md):
    """{heading: [lines]} for every '## ' heading."""
    out, cur = {}, None
    for line in md.splitlines():
        if line.startswith("## "):
            cur = re.sub(r"\s*\(.*$", "", line[3:]).strip()
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return out


def table(lines):
    rows = [l for l in lines if l.startswith("| ") and not l.startswith("|---")]
    if not rows:
        return []
    split = lambda l: [clean(c) for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))]
    head = [h.lower() for h in split(rows[0])]
    return [dict(zip(head, split(r))) for r in rows[1:]]


def platforms(text, default=("cc", "agy", "win", "mac")):
    """Which of Claude Code, agy, Windows, Mac an item serves. Read from its Needs/notes text."""
    t = text.lower()
    p = set(default)
    if "macos only" in t or "mac only" in t:
        p -= {"win"}
    if "windows only" in t:
        p -= {"mac"}
    return [k for k in ("cc", "agy", "win", "mac") if k in p]


def load():
    s = sections((ROOT / "INVENTORY.md").read_text(encoding="utf-8"))
    commands = []
    for r in table(s.get("Slash commands", [])):
        name = r["command"]
        if name.endswith("-macos"):
            continue  # the Mac twin of a command listed under its plain name
        commands.append({"name": name, "group": r.get("group", ""), "what": first_sentence(r.get("what it does", "")),
                         "needs": r.get("needs", "-"), "on": platforms(r.get("needs", "") + " " + r.get("what it does", ""))})
    skills = [{"name": r["skill"], "what": first_sentence(r.get("what it does", "")), "needs": r.get("needs", "-"),
               "source": r.get("source", ""), "on": platforms(r.get("needs", ""))}
              for r in table(s.get("Skills", []))]
    hooks = []
    for r in table(s.get("Agent, hooks, scripts, statusline", [])):
        item = r.get("item", "")
        what = first_sentence(r.get("what it does", ""))
        on = ["cc", "win", "mac"]
        if "agy" in (item + what).lower():
            on.insert(1, "agy")
        if "macos" in what.lower() and "windows" not in what.lower():
            on.remove("win")
        hooks.append({"name": item.split("/")[-1], "path": item, "what": what, "on": on})
    plugins = []
    for line in s.get("Claude Code plugins", []):
        m = re.match(r"/plugin install (\S+?)@\S+\s*(?:#\s*(.*))?$", line.strip())
        if m:
            plugins.append({"name": m.group(1), "what": first_sentence((m.group(2) or "")[:1].upper() + (m.group(2) or "")[1:]), "on": ["cc", "win", "mac"]})
    mcp = [{"name": r["server"], "what": first_sentence(r.get("what", "")), "needs": first_sentence(r.get("needs", "-")),
            "on": ["cc", "agy", "win", "mac"]} for r in table(s.get("MCP servers", []))]
    return {"commands": commands, "skills": skills, "hooks": hooks, "plugins": plugins, "mcp": mcp}


if __name__ == "__main__":
    d = load()
    print(json.dumps({k: len(v) for k, v in d.items()}))
    print(json.dumps(d["hooks"][:3], indent=1))
