# Product

<!-- impeccable:product-schema 1 -->

Scope: the public kit page in `site/` (published to here.now). The kit itself is documented in README.md and START-HERE.md.

## Platform

web

## Stack

Static HTML/CSS in one file, published to here.now (static hosting only). No build step, no framework.

## Users

Technical friends of the kit's owner. They got the link from the owner and decide whether to let their own AI agent (Claude Code or Antigravity) install the kit.

## Product Purpose

The kit is the owner's working Claude Code + Antigravity (agy) setup, packaged so another person's agent can install it: global rules, slash commands, skills, hooks, plugins, MCP servers and the review gauntlet. The page tells a friend what they get and how install works, and lists every item. Success: a friend understands the offer in one screen and can find any item in the list.

## Positioning

- One-command install: run `install.py` in a terminal or paste the GitHub link into Claude Code or agy. It installs the recommended preset with zero interview questions, adapts paths to the OS, and backs up any existing files first. Menus only appear if a friend explicitly asks to customize.
- Daily-driven: it is the owner's real setup, used every day in Claude Code and agy on a Windows PC and a Mac.
- Review gauntlet: Claude code-reviewer + GLM + DeepSeek + Gemini + Codex GPT-6.3 Astra review every change in parallel before a merge.

## Operating Context

A friend opens the link from a chat message, reads the top, scans the contents list, then pastes the repo link into their agent. Desktop first, phone often.

## Capabilities and Constraints

- Content comes from the kit's own files (INVENTORY.md, README.md, START-HERE.md). The page is regenerated whenever the kit changes, so the contents list must be generated, not hand-kept.
- No PII: no usernames, machine names, home paths, emails or IPs. The GitHub repo link is allowed (owner, 2026-12-02).
- All API keys were removed from the kit. Friends bring their own.

## Evidence on Hand

- Repo: https://github.com/aaronvstory/claude-agy-setup (public).
- Real contents in INVENTORY.md. No testimonials, user counts or metrics exist: do not invent any.

## Product Principles

1. The list is the product: every item findable, nothing padded.
2. Say what install does, step by step, so a friend trusts the agent with it.
3. Plain words, no hype. Concrete counts and names over adjectives.
