#!/usr/bin/env python3
"""UserPromptSubmit hook: catch the corrections claude-reflect's own detector misses.

claude-reflect (capture_learning.py) queues corrections it recognises, such as "no, use X not Y" or
"remember: ...". Measured 2026-12-01 on the user's real phrasing it caught 6 of 15: it missed
"i told u not to idle ever", "dont keep rerunning it", "u forgot to back it up", "from now on ...",
"dont ever ...", "always run ...", "they should be gone everywhere". This hook adds those forms.
It runs next to claude-reflect, skips any prompt claude-reflect already queues, and writes to the
same per-project queue with claude-reflect's own functions, so /reflect sees one list.
Usage: Claude Code UserPromptSubmit hook (stdin = hook JSON). agy-reflect-capture.py also calls it.
"""
import json
import re
import sys
from pathlib import Path

STRONG = [  # a correction no matter how it is phrased
    ("told-before", r"\bi (told|asked|said)( to)? (u|you)\b|\bi (already )?(said|told)\b.{0,40}\b(before|already|many times|times|again)\b|\bthought i told\b|\bhow many times\b|\bi (said|asked) (this|that|it) (before|already)\b|\b(like|as) i (already )?(said|told|mentioned)\b"),
    ("dont-keep", r"\b(dont|don'?t|do not|stop|quit) (keep(ing)?|always) \w+|\bstop (\w+ing)\b"),
    ("dont-ever", r"\b(dont|don'?t|do not) ever\b|\bnever ever\b|\bshould never\b|\b(never|can'?t|cannot) happen\b|\bnever (?!mind\b|said\b|told\b|thought\b|came\b)[^.!?;,\n]{0,25}\bagain\b"),
    ("you-forgot", r"\b(u|you) (forgot|missed|ignored|skipped|didn'?t|did not|keep forgetting)\b"),
    ("from-now-on", r"\b(from now on|going forward|in (the )?future|next time|every time|each time)\b"),
    ("why-again", r"\bwhy (do|does|did|r|are|is) (u|you|it|we)\b.{0,40}\b(keep|keeps|keeping|again|still)\b"),
    ("why-instead", r"\bwhy (r|are|do|did) (we|u|you)\b.{0,60}\binstead of\b"),
    ("clarify-rule", r"\b(is|was) meant (for|to)\b.{0,50}\b(not|only|via|talking about|instead)\b|\bi meant\b.{0,50}\b(not|instead|only|via)\b"),
    ("keeps-happening", r"\bkeeps? (happening|breaking|failing|opening|messing up|reverting|falling back)\b"),
    ("frustrated", r"\b(omfg|wtf|ffs|smh)\b"),
]
WEAK = [  # a rule only when it is a statement, not a question
    ("always-never", r"^\s*(?:always\b|never (?!mind\b|said\b|told\b|thought\b))|\b(always|never) (run|use|do|put|keep|ask|check|back ?up|make|open|send|test|merge|push|commit|install|delete|kill|skip|drop|wait|lock|happen)\b"),
    ("must-be", r"\b(must|needs? to|should|has to|have to) (be|stay|go|run|use|update|switch|change|always|never)\b.{0,60}\b(everywhere|always|never|every|all|both|mac|win|windows|harnesses|repo|default)\b"),
    ("make-sure", r"\b(make sure|be sure to|remember to)\b.{0,60}\b(every|all|both|mac|windows|pc|always|never|again|same|before calling|clean|overall|everywhere|default)\b"),
    ("dont-do", r"(?:^|[.!,;]\s*|\b(?:u|you|we|pls|please|also|and|just|no)\s+)(?:dont|don'?t|do not|shouldn'?t|should not)\s+(?!(?:really|actually|quite|even|honestly|personally|ever)\s+)?(?!(?:know|think|care|mind|need|have|want|see|get|mean|remember|understand|worry|hesitate|feel|happen)\b)\w+"),
    ("switch-all", r"\b(switch to|not use|stop using|instead of)\b.{0,50}\b(everywhere|throughout|by default|in (the )?gauntlet|for all (repos|projects|sessions|machines)|cheaper|faster)\b"),
    ("rather-want", r"\b(i'?d|i) (kinda |kind of )?rather\b"),
    ("recurring", r"\b(happen(s|ed|ing)?|broke(n)?|fail(s|ed|ing)?) again\b|\brecurring (issue|bug|problem)\b"),
]
MAX_LEN = 600  # long pastes are not corrections (claude-reflect uses a similar cap)
# Harness text that arrives as a "prompt" and that claude-reflect queues when it contains "remember"
# (measured 2026-12-02: the compaction prompt and a side-agent note were the only 2 items in a queue).
NOISE = re.compile(r"\s*(Below is a conversation log|Here is a note offered by a side agent|<task-notification>"
                   r"|<cross-session-message|Another Claude session sent a message|This session is being continued"
                   r"|\[Artifact comment|Caveat: The messages below|<command-(name|message)>|<local-command)", re.I)


def is_noise(text):
    return bool(NOISE.match(text or ""))


def detect(text):
    """Return the matched pattern names joined by commas, or "" for no correction."""
    t = (text or "").strip()
    if not t or t.startswith("/") or is_noise(t) or (len(t) > MAX_LEN and "remember" not in t.lower()):
        return ""
    low = t.lower()
    hits = [name for name, rx in STRONG if re.search(rx, low, re.M)]
    if not t.rstrip().endswith("?") and len(t.split()) >= 4:
        hits += [name for name, rx in WEAK if re.search(rx, low, re.M)]
    return ",".join(hits)


def reflect_lib():
    for root in (Path.home() / ".claude", Path.home() / ".claude-ecc"):
        found = sorted((root / "plugins" / "cache" / "claude-reflect-marketplace" / "claude-reflect")
                       .glob("*/scripts/lib/reflect_utils.py"))
        if found:
            return found[-1].parent.parent
    return None


def main():
    data = json.loads(sys.stdin.read() or "{}")
    prompt = data.get("prompt") or data.get("message") or ""
    names = detect(prompt)
    lib = reflect_lib()
    if not lib:
        return
    sys.path.insert(0, str(lib))
    from lib import reflect_utils as ru
    project = ru.project_dir_from_transcript(data.get("transcript_path"))
    path = ru.queue_path_for_folder(project) if project else ru.get_queue_path()
    items = ru.load_queue_at(path) if path.exists() else []
    kept = [i for i in items if not is_noise(i.get("message", ""))]
    if len(kept) != len(items):  # write only when junk was found
        ru.save_queue_at(path, kept)
    items = kept
    if not names or not ru.should_include_message(prompt) or ru.detect_patterns(prompt)[0]:
        return  # no correction, not user text, or claude-reflect queues it itself
    path.parent.mkdir(parents=True, exist_ok=True)
    items.append(ru.create_queue_item(message=prompt, item_type="auto", patterns="boost:" + names,
                                      confidence=0.7, sentiment="correction", decay_days=90))
    ru.save_queue_at(path, items)
    preview = prompt[:40] + "..." if len(prompt) > 40 else prompt
    print(f"[reflect] Learning captured: '{preview}' (boost: {names})")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a learning hook must never block a prompt
        print(f"reflect_boost: {e}", file=sys.stderr)
    sys.exit(0)
