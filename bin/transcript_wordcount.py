#!/usr/bin/env python3
"""Word counts of Claudio's own turns in the agent session transcripts.

The three transcript stores on this machine are counted: the Claude Code
logs under ~/.claude/projects, the Codex logs under ~/.codex/sessions, and
the OpenCode database. A turn counts as his when a human typed it: tool
outputs, harness injections, slash-command wrappers, and agent-to-agent
messages are skipped by their markers. The transcripts are read for
counting only, and the script does not print any turn text.
"""

import json
import re
import sqlite3
import sys
from pathlib import Path

CLAUDE_DIR = Path.home() / ".claude" / "projects"
CODEX_DIR = Path.home() / ".codex" / "sessions"
OPENCODE_DB = Path.home() / ".local/share/opencode/opencode.db"

# A turn starting with one of these markers was not typed by Claudio: tool
# outputs, harness injections, session continuations, slash-command wrappers,
# and agent-to-agent briefs
SKIP_PREFIXES = (
    "<command",
    "<local-command",
    "<bash-",
    "<system",
    "<user_instructions>",
    "<environment_context>",
    "<turn_context>",
    "<permissions",
    "<skill",
    "<background",
    "<task",
    "Caveat:",
    "[Request interrupted",
    "[T3 Code:",
    "[Assistant quote]",
    "User: ",
    "This session is being continued",
    "Delegated task ",
    "Context handoff",
    "Act as the implementation sub-agent",
    "Act as the review sub-agent",
    "Act as the research sub-agent",
    "From the thread ",
    "Background (from the session",
    "You are taking over as",
    "A note from the integrator",
    "You are an agent",
    "Update on pull request",
    "The following is the Codex agent history",
    "Assess the exact planned action",
    ">>>",
    "The active permission profile",
    "The Codex agent has requested",
    "<guardian_tool_descriptions>",
    "DYLAN SPIN-OFF BRIEF",
    "HANDOFF",
    "# AGENTS.md instructions",
    "{",
)

# Numbered harness injections such as "[4] tool exec result:" or
# "[1] Retained source order:"
NUMBERED = re.compile(r"^\[\d+\]\s")


def kept_text(text):
    """Returns the turn text when a human typed it, and an empty string otherwise."""
    text = text.strip()
    if not text or text.startswith(SKIP_PREFIXES) or NUMBERED.match(text):
        return ""
    return text


def claude_turns():
    """Yields the word counts of the human turns across the Claude Code logs."""
    for path in sorted(CLAUDE_DIR.rglob("*.jsonl")):
        try:
            with path.open(errors="replace") as handle:
                for line in handle:
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    if entry.get("type") != "user":
                        continue
                    if entry.get("isMeta") or entry.get("isSidechain"):
                        continue
                    content = (entry.get("message") or {}).get("content")
                    if isinstance(content, str):
                        texts = [content]
                    elif isinstance(content, list):
                        texts = [
                            block.get("text", "")
                            for block in content
                            if isinstance(block, dict) and block.get("type") == "text"
                        ]
                    else:
                        continue
                    for text in texts:
                        text = kept_text(text)
                        if text:
                            yield len(text.split())
        except OSError:
            continue


def codex_turns():
    """Yields the word counts of the human turns across the Codex logs."""
    for path in sorted(CODEX_DIR.rglob("*.jsonl")):
        try:
            with path.open(errors="replace") as handle:
                for line in handle:
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    payload = entry.get("payload") or {}
                    if entry.get("type") == "event_msg" and payload.get("type") == "user_message":
                        texts = [payload.get("message", "")]
                    elif entry.get("type") == "response_item" and payload.get("type") == "message":
                        if payload.get("role") != "user":
                            continue
                        blocks = payload.get("content") or []
                        texts = [
                            block.get("text", "")
                            for block in blocks
                            if isinstance(block, dict) and block.get("type") in ("input_text", "text")
                        ]
                    else:
                        continue
                    for text in texts:
                        text = kept_text(text)
                        if text:
                            yield len(text.split())
        except OSError:
            continue


def opencode_turns():
    """Yields the word counts of the human turns in the OpenCode database."""
    if not OPENCODE_DB.exists():
        return
    connection = sqlite3.connect(f"file:{OPENCODE_DB}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            "SELECT p.data FROM part p JOIN message m ON p.message_id = m.id "
            "WHERE json_extract(m.data, '$.role') = 'user' "
            "AND json_extract(p.data, '$.type') = 'text'"
        ).fetchall()
    finally:
        connection.close()
    for (data,) in rows:
        try:
            text = json.loads(data).get("text", "")
        except ValueError:
            continue
        text = kept_text(text)
        if text:
            yield len(text.split())


def main():
    stores = [
        ("claude", claude_turns()),
        ("codex", codex_turns()),
        ("opencode", opencode_turns()),
    ]
    total_turns = 0
    total_words = 0
    for name, turns in stores:
        turns = list(turns)
        total_turns += len(turns)
        total_words += sum(turns)
        print(f"{name}: {len(turns)} turns, {sum(turns)} words")
    print(f"total: {total_turns} turns, {total_words} words")


if __name__ == "__main__":
    sys.exit(main())
