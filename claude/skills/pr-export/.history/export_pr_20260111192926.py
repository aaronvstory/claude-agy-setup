#!/usr/bin/env python3
"""
PR Export Tool - Export GitHub PR data to a focused Markdown bundle.

Usage:

  py -3 export_pr.py 71                      # focused mode (default)
  py -3 export_pr.py 71 --mode full          # full bundle with diff + JSON
  py -3 export_pr.py 71 --exclude-bots       # humans only (bots included by default)
  py -3 export_pr.py 71 --include-diff       # add full diff section (also includes diff hunks in review comments)
  py -3 export_pr.py 71 --include-json       # write JSON to separate files
  py -3 export_pr.py 71 --out-dir exports/   # custom output directory
  py -3 export_pr.py 71 --no-details         # remove <details> blocks for LLM readability
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone


def run_cmd(cmd: list[str], check: bool = True) -> str:
    """Run a command and return stdout."""
    result = subprocess.run(cmd, capture_output=True, text=True, check=check)
    return result.stdout


def parse_pr_input(arg: str) -> tuple[str, str, str]:
    """Parse PR number or URL to extract owner, repo, PR number."""
    # Full URL
    url_match = re.match(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)", arg)
    if url_match:
        return url_match.group(1), url_match.group(2), url_match.group(3)

    # PR number - infer from git remote
    if not arg.isdigit():
        print(
            f"ERROR: Invalid input '{arg}'. Provide PR number or GitHub PR URL.",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        remote_url = run_cmd(["git", "remote", "get-url", "origin"]).strip()
    except subprocess.CalledProcessError:
        print("ERROR: Not in a git repository or no 'origin' remote.", file=sys.stderr)
        sys.exit(1)

    # Parse HTTPS or SSH remote
    https_match = re.match(
        r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?$", remote_url
    )
    ssh_match = re.match(r"git@github\.com:([^/]+)/([^/]+?)(?:\.git)?$", remote_url)

    if https_match:
        return https_match.group(1), https_match.group(2), arg
    if ssh_match:
        return ssh_match.group(1), ssh_match.group(2), arg

    print(f"ERROR: Cannot parse git remote: {remote_url}", file=sys.stderr)
    sys.exit(1)


def fetch_json_list(endpoint: str) -> list[dict]:
    """Fetch paginated JSON list from gh api."""
    try:
        output = run_cmd(
            ["gh", "api", endpoint, "--paginate", "--jq", ".[]"], check=False
        )
        items: list[dict] = []

        for line in output.strip().split("\n"):
            if not line.strip():
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                # Best-effort: skip bad lines rather than failing export
                pass

        return items
    except Exception as e:
        print(f"WARNING: Could not fetch {endpoint}: {e}", file=sys.stderr)
        return []


def fetch_json_single(endpoint: str) -> dict:
    """Fetch single JSON object from gh api."""
    try:
        return json.loads(run_cmd(["gh", "api", endpoint]))
    except Exception as e:
        print(f"WARNING: Could not fetch {endpoint}: {e}", file=sys.stderr)
        return {}


def fetch_diff(owner: str, repo: str, pr: str) -> str:
    """Fetch PR diff."""
    try:
        return run_cmd(["gh", "pr", "diff", pr, "-R", f"{owner}/{repo}"])
    except subprocess.CalledProcessError:
        return "(diff unavailable)"


def is_bot(user: dict) -> bool:
    """Check if user is a bot."""
    return user.get("type") == "Bot"


def truncate(text: str, max_chars: int) -> str:
    """Truncate text with indicator."""
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n_(truncated)_"


def strip_html_comments(text: str) -> str:
    """Remove HTML comment blocks like <!-- ... -->."""
    # Non-greedy so each comment is removed without consuming surrounding content.
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)


def strip_details_blocks(text: str) -> str:
    """Remove <details>...</details> blocks for LLM readability."""
    # Non-greedy and case-insensitive to handle bot-generated markup variations.
    return re.sub(r"<details>.*?</details>", "", text, flags=re.DOTALL | re.IGNORECASE)


def filter_comments(items: list[dict], include_bots: bool) -> list[dict]:
    """Filter out bot comments if requested."""
    if include_bots:
        return items
    return [c for c in items if not is_bot(c.get("user", {}))]


def render_header(pr_meta: dict, owner: str, repo: str, pr: str) -> list[str]:
    """Render PR header with stats."""
    title = pr_meta.get("title", f"PR #{pr}")
    url = pr_meta.get("html_url", f"https://github.com/{owner}/{repo}/pull/{pr}")
    author = pr_meta.get("user", {}).get("login", "unknown")
    head = pr_meta.get("head", {}).get("ref", "?")
    base = pr_meta.get("base", {}).get("ref", "?")
    state = pr_meta.get("state", "unknown")
    additions = pr_meta.get("additions", 0)
    deletions = pr_meta.get("deletions", 0)
    changed_files = pr_meta.get("changed_files", 0)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    return [
        f"# PR #{pr}: {title}",
        "",
        f"**Repository:** {owner}/{repo}",
        f"**URL:** [{url}]({url})",
        f"**Author:** {author}",
        f"**Branch:** `{head}` → `{base}`",
        f"**State:** {state}",
        f"**Changes:** {changed_files} files (+{additions} / -{deletions})",
        f"**Exported:** {now}",
        "",
    ]


def render_files_summary(owner: str, repo: str, pr: str) -> list[str]:
    """Render changed files summary table."""
    files = fetch_json_list(f"repos/{owner}/{repo}/pulls/{pr}/files")
    if not files:
        return ["## Changed Files", "", "_No files data available._", ""]

    lines = [
        "## Changed Files",
        "",
        "| File | Status | +/- |",
        "|------|--------|-----|",
    ]
    for f in files:
        path = f.get("filename", "?")
        status = f.get("status", "?")
        adds = f.get("additions", 0)
        dels = f.get("deletions", 0)
        lines.append(f"| `{path}` | {status} | +{adds}/-{dels} |")

    lines.append("")
    return lines


def render_conversation(comments: list[dict], max_body: int) -> list[str]:
    """Render conversation comments."""
    if not comments:
        return ["## Conversation", "", "_No conversation comments._", ""]

    lines = ["## Conversation", ""]
    for c in comments:
        author = c.get("user", {}).get("login", "unknown")
        created = c.get("created_at", "")[:10]  # date
        url = c.get("html_url", "")
        body = truncate((c.get("body") or "").strip(), max_body)

        lines.append(f"### {author} ({created})")
        if url:
            lines.append(f"[View]({url})")
        lines.append("")
        lines.append(body)
        lines.append("")
        lines.append("---")
        lines.append("")

    return lines


def render_review_comments(
    comments: list[dict], max_body: int, include_hunks: bool = False
) -> list[str]:
    """Render inline review comments grouped by file."""
    if not comments:
        return ["## Review Comments", "", "_No inline review comments._", ""]

    by_file: dict[str, list[dict]] = defaultdict(list)
    for c in comments:
        by_file[c.get("path", "unknown")].append(c)

    lines = ["## Review Comments", ""]
    for path in sorted(by_file.keys()):
        lines.append(f"### `{path}`")
        lines.append("")

        for c in by_file[path]:
            author = c.get("user", {}).get("login", "unknown")
            created = c.get("created_at", "")[:10]
            line_num = (
                c.get("line") or c.get("original_line") or c.get("position") or "?"
            )
            url = c.get("html_url", "")
            body = truncate((c.get("body") or "").strip(), max_body)

            header = f"**{author}** @ L{line_num} ({created})"
            if url:
                header += f" [View]({url})"

            lines.append(header)
            lines.append("")

            if include_hunks:
                hunk = (c.get("diff_hunk") or "").rstrip()
                if hunk:
                    lines.append("```diff")
                    lines.append(hunk)
                    lines.append("```")
                    lines.append("")

            lines.append(body)
            lines.append("")
            lines.append("---")
            lines.append("")

    return lines


def render_reviews(reviews: list[dict], max_body: int) -> list[str]:
    """Render review summaries."""
    if not reviews:
        return ["## Reviews", "", "_No reviews._", ""]

    lines = ["## Reviews", ""]
    for r in reviews:
        author = r.get("user", {}).get("login", "unknown")
        submitted = (r.get("submitted_at") or "")[:10]
        state = r.get("state", "UNKNOWN")
        body = truncate((r.get("body") or "").strip(), max_body)
        url = r.get("html_url", "")

        state_icon = {
            "APPROVED": "✅",
            "CHANGES_REQUESTED": "❌",
            "COMMENTED": "💬",
        }.get(state, "❓")
        lines.append(f"### {state_icon} {author} - {state} ({submitted})")

        if url:
            lines.append(f"[View]({url})")
        lines.append("")

        if body:
            lines.append(body)
        else:
            lines.append(f"_({state} with no body)_")

        lines.append("")
        lines.append("---")
        lines.append("")

    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Export GitHub PR to Markdown")
    parser.add_argument("pr", help="PR number or full GitHub PR URL")
    parser.add_argument(
        "--mode",
        choices=["focused", "full"],
        default="focused",
        help="Export mode (default: focused)",
    )
    parser.add_argument(
        "--exclude-bots",
        action="store_true",
        help="Exclude bot comments (bots INCLUDED by default)",
    )
    parser.add_argument(
        "--include-diff", action="store_true", help="Include full diff section"
    )
    parser.add_argument(
        "--include-json", action="store_true", help="Write raw JSON to separate files"
    )
    parser.add_argument(
        "--max-body",
        type=int,
        default=3000,
        help="Max chars per comment body (0=unlimited, default=3000)",
    )
    parser.add_argument("--out-dir", help="Output directory (default: pr-<N>-export)")
    parser.add_argument(
        "--no-details",
        action="store_true",
        help="Remove <details> blocks for LLM readability",
    )
    args = parser.parse_args()

    # Full mode implies all includes
    if args.mode == "full":
        args.include_diff = True
        args.include_json = True
        args.max_body = 0  # No truncation

    # Bots are INCLUDED by default (they're the main content!)
    include_bots = not args.exclude_bots

    owner, repo, pr = parse_pr_input(args.pr)

    # Fetch data
    pr_meta = fetch_json_single(f"repos/{owner}/{repo}/pulls/{pr}")
    issue_comments = fetch_json_list(f"repos/{owner}/{repo}/issues/{pr}/comments")
    review_comments = fetch_json_list(f"repos/{owner}/{repo}/pulls/{pr}/comments")
    reviews = fetch_json_list(f"repos/{owner}/{repo}/pulls/{pr}/reviews")

    # Filter bots only if explicitly excluded
    issue_comments = filter_comments(issue_comments, include_bots)
    review_comments = filter_comments(review_comments, include_bots)
    reviews = filter_comments(reviews, include_bots)

    # Build output
    output: list[str] = []
    output.extend(render_header(pr_meta, owner, repo, pr))
    output.extend(render_files_summary(owner, repo, pr))

    # Full diff (only if requested)
    if args.include_diff:
        diff = fetch_diff(owner, repo, pr)
        output.append("## Diff")
        output.append("")
        output.append("```diff")
        output.append(diff.strip())
        output.append("```")
        output.append("")

    output.extend(render_conversation(issue_comments, args.max_body))
    output.extend(
        render_review_comments(
            review_comments, args.max_body, include_hunks=args.include_diff
        )
    )
    output.extend(render_reviews(reviews, args.max_body))

    # Footer with upgrade hint
    if args.mode == "focused":
        output.append("---")
        output.append("")
        output.append("_Focused export. For full bundle with diff + JSON:_")
        output.append("```")
        output.append(f"py -3 export_pr.py {pr} --mode full")
        output.append("```")

    # Write output
    out_dir = args.out_dir or f"pr-{pr}-export"
    out_file = f"PR-{pr}-BUNDLE.md"
    out_path = os.path.join(out_dir, out_file)
    os.makedirs(out_dir, exist_ok=True)

    # Build final content
    final_content = "\n".join(output)

    # Clean up HTML comments (CodeRabbit markers, etc.)
    final_content = strip_html_comments(final_content)

    # Remove <details> blocks if requested
    if args.no_details:
        final_content = strip_details_blocks(final_content)

    # Write with LF normalization
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(final_content)

    # Write JSON files if requested (with LF normalization)
    if args.include_json:
        with open(
            os.path.join(out_dir, "pr.json"), "w", encoding="utf-8", newline="\n"
        ) as f:
            json.dump(pr_meta, f, indent=2)
        with open(
            os.path.join(out_dir, "issue_comments.json"),
            "w",
            encoding="utf-8",
            newline="\n",
        ) as f:
            json.dump(issue_comments, f, indent=2)
        with open(
            os.path.join(out_dir, "review_comments.json"),
            "w",
            encoding="utf-8",
            newline="\n",
        ) as f:
            json.dump(review_comments, f, indent=2)
        with open(
            os.path.join(out_dir, "reviews.json"), "w", encoding="utf-8", newline="\n"
        ) as f:
            json.dump(reviews, f, indent=2)

    # Print ONLY the output path
    print(out_path)


if __name__ == "__main__":
    main()
