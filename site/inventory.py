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


PACKS = {  # skills or commands that ship together are one entry on the page
    "better-* design skills": ({"better-accessibility", "better-colors", "better-interface", "better-layout", "better-typography",
                                "better-ui", "better-writing"},
                               "Required for UI work, after impeccable. Build with layout, type, colour, UI, copy and accessibility; "
                               "review with better-interface. design-gate.js blocks UI file writes until impeccable and a better-* skill are loaded."),
    "Interface extras": ({"break", "explain-interface", "interface-review", "state-machine", "teardown", "variant"},
                         "Stress-test, explain, review, map states, illustrate and vary an interface. Same author as better-*."),
    "Supacode": ({"supacode-cli", "supacode-deeplinks"}, "Control the Supacode app from the terminal and with supacode:// links."),
    "/superpowers-*": ({"/superpowers-brainstorm", "/superpowers-write-plan", "/superpowers-execute-plan"},
                       "Brainstorm, write a plan, then execute it in reviewed batches."),
}
# Where each hook or script runs. Checked 2026-12-02; agy has no tool hooks, so some work there as a rule only.
HOOK_ON = {
    "block-slow-full-suite.sh": ("cc", "rule"), "cli-autoupdate.sh": ("cc",), "pre-bash-msys-path.js": ("cc", "win"),
    "contextListFolders.ps1": ("win",), "pre-skill-shell-guard.js": ("cc",), "agy-reflect-capture.py": ("agy",),
    "t3-reflect-harvest.py": ("cc", "agy", "win", "mac"),
    "herenow-pii-guard.js": ("cc", "rule"), "design-gate.js": ("cc", "rule"), "permission-autoyes.js": ("cc",),
    "install.ps1": ("win",),
}


def packed(items, key="name"):
    """Fold pack members into one entry; keep everything else in order and drop duplicates."""
    out, seen, done = [], set(), set()
    for it in items:
        name = it[key]
        pack = next((p for p, (members, _) in PACKS.items() if name in members), None)
        if pack:
            if pack not in done:
                members, what = PACKS[pack]
                out.append({**it, key: f"{pack} ({len(members)})", "what": what, "members": sorted(members)})
                done.add(pack)
            continue
        if name not in seen:
            seen.add(name)
            out.append(it)
    return out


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
        name = item.split("/")[-1]
        hooks.append({"name": name, "path": item, "what": first_sentence(r.get("what it does", "")),
                      "on": list(HOOK_ON.get(name, ("cc", "agy", "win", "mac")))})
    plugins = []
    for line in s.get("Claude Code plugins", []):
        m = re.match(r"/plugin install (\S+?)@\S+\s*(?:#\s*(.*))?$", line.strip())
        if m:
            w = m.group(2) or ""
            plugins.append({"name": m.group(1), "what": first_sentence(w[:1].upper() + w[1:]), "on": ["cc", "agy", "win", "mac"]})
    mcp = [{"name": r["server"], "what": first_sentence(r.get("what", "")), "needs": first_sentence(r.get("needs", "-")),
            "on": ["cc", "agy", "win", "mac"]} for r in table(s.get("MCP servers", []))]
    skills = packed(skills)
    for sk in skills:  # the required design pair goes first and is tagged on the page
        sk["core"] = sk["name"] == "impeccable" or sk["name"].startswith("better-* design skills")
    skills.sort(key=lambda sk: (not sk["core"], sk["name"] != "impeccable"))
    return {"commands": packed(commands), "skills": skills, "hooks": hooks, "plugins": plugins, "mcp": mcp}


if __name__ == "__main__":
    d = load()
    print(json.dumps({k: len(v) for k, v in d.items()}))
    print(json.dumps(d["hooks"][:3], indent=1))
