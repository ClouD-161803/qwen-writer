#!/usr/bin/env python3
"""Samples Claudio's chat turns for the chat register, pending his review.

He decided on 2026-12-05 that his turns train after sanitization, capped in
share, with notes as the default register. The capped sample is built here.
Only his short prose turns are kept, every turn with code, paths, links, or
DyLAN ticket markers is dropped, the total is capped at about 12,000 words,
and the name candidates are collected for the fictitious-name map. In a
local pass with the base model, the turns with a possible private name or
licensed content are flagged. The sample is written to
corpus/chat-sample.json and is added to the dataset only after his review
at the next hand-back.
"""

import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
import transcript_wordcount as transcripts

REPO = Path(__file__).resolve().parent.parent
SAMPLE = REPO / "corpus" / "chat-sample.json"
NAME_CANDIDATES = REPO / "corpus" / "chat-name-candidates.tsv"
CAP_WORDS = 12000
MIN_WORDS = 20
MAX_WORDS = 250
SEED = 20261205

DROP = re.compile(
    r"```|https?://|/\w+/|DYLAN-\d+|astrodynamics-core|dylan-core",
    re.I,
)


def candidate_turns():
    """Returns his prose turns of the three transcript stores, with store labels."""
    for name, texts in (
        ("claude", claude_texts()),
        ("codex", codex_texts()),
        ("opencode", opencode_texts()),
    ):
        for text in texts:
            words = len(text.split())
            if MIN_WORDS <= words <= MAX_WORDS and not DROP.search(text):
                yield {"store": name, "text": text, "words": words}


def claude_texts():
    """Yields the kept human turns of the Claude Code logs as texts."""
    for path in sorted(transcripts.CLAUDE_DIR.rglob("*.jsonl")):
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
                        text = transcripts.kept_text(text)
                        if text:
                            yield text
        except OSError:
            continue


def codex_texts():
    """Yields the kept human turns of the Codex logs as texts."""
    for path in sorted(transcripts.CODEX_DIR.rglob("*.jsonl")):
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
                    elif (
                        entry.get("type") == "response_item"
                        and payload.get("type") == "message"
                        and payload.get("role") == "user"
                    ):
                        texts = [
                            block.get("text", "")
                            for block in payload.get("content") or []
                            if isinstance(block, dict)
                            and block.get("type") in ("input_text", "text")
                        ]
                    else:
                        continue
                    for text in texts:
                        text = transcripts.kept_text(text)
                        if text:
                            yield text
        except OSError:
            continue


def opencode_texts():
    """Yields the kept human turns of the OpenCode database as texts."""
    import sqlite3

    if not transcripts.OPENCODE_DB.exists():
        return
    connection = sqlite3.connect(f"file:{transcripts.OPENCODE_DB}?mode=ro", uri=True)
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
        text = transcripts.kept_text(text)
        if text:
            yield text


FLAG_PROMPT = """Does the message below name a specific private person (someone who is not a
public figure), or quote content from a licensed codebase, or contain anything that
must not be published? Answer with one word: yes or no.

Message:
"""


def main():
    turns = list(candidate_turns())
    rng = random.Random(SEED)
    rng.shuffle(turns)
    sample = []
    total = 0
    for turn in turns:
        if total + turn["words"] > CAP_WORDS:
            continue
        sample.append(turn)
        total += turn["words"]

    flagged = ollama.load_json(REPO / "corpus" / "chat-flags.json", {})
    for i, turn in enumerate(sample):
        if str(i) in flagged:
            continue
        answer = ollama.generate(
            ollama.BASE_MODEL, FLAG_PROMPT + turn["text"], num_predict=5, temperature=0.0
        )
        flagged[str(i)] = answer.strip().lower().startswith("y")
        ollama.save_json(REPO / "corpus" / "chat-flags.json", flagged)
        if (i + 1) % 20 == 0:
            print(f"{i + 1}/{len(sample)} turns flagged-checked", flush=True)

    pattern = re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b")
    names = {}
    for i, turn in enumerate(sample):
        if flagged.get(str(i)):
            continue
        for match in pattern.finditer(turn["text"]):
            names[match.group(1)] = names.get(match.group(1), 0) + 1
    with NAME_CANDIDATES.open("w") as handle:
        for name, count in sorted(names.items(), key=lambda item: (-item[1], item[0]))[:80]:
            handle.write(f"{count}\t{name}\n")

    for i, turn in enumerate(sample):
        turn["flagged"] = flagged.get(str(i), False)
    ollama.save_json(SAMPLE, sample)
    kept = [t for t in sample if not t["flagged"]]
    print(
        f"{len(sample)} turns sampled ({total} words), "
        f"{len(sample) - len(kept)} flagged, {sum(t['words'] for t in kept)} words kept"
    )
    print(f"sample in {SAMPLE.relative_to(REPO)}, names in {NAME_CANDIDATES.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
