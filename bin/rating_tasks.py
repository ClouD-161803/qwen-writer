#!/usr/bin/env python3
"""Builds the rating tasks of the human bar, from the held-out sections.

The tasks are the writing prompts of the validation and test sections,
built the same way as the standalone samples of the training set. The
rating therefore compares the models on text they never trained on, and the
same tasks serve every iteration without ever entering training (D14).
Each task is stored with its register, its system prompt, and its
facts-based user turn. A second list of 15 general prompts serves the spot
check, drawn fresh from the base model, disjoint from the self-replay
pool. The outputs are written to corpus/rating-tasks.json.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from build_dataset import (
    REGISTER_TASKS,
    STANDALONE_TEMPLATES,
    PAPER_NAMES,
    clean_heading,
    facts_block,
    rules_text,
    SELF_SYSTEM,
    standalone_user_turn,
)

REPO = Path(__file__).resolve().parent.parent
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"
FACTS = REPO / "corpus" / "facts.json"
SELF_REPLAY = REPO / "corpus" / "self_replay.json"
TASKS = REPO / "corpus" / "rating-tasks.json"

MIN_WORDS = 30
GENERAL_COUNT = 15

GENERAL_PROMPT = """Write {count} diverse, self-contained general questions or small tasks for an
AI assistant, none about writing style and none about the following topics: {excluded}.
Each is one line, without an answer and without numbering. Output only the prompts.
"""


def main():
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    facts = ollama.load_json(FACTS, {})
    replay = ollama.load_json(SELF_REPLAY, {})
    rules = rules_text()

    systems = {}
    for register, task in REGISTER_TASKS.items():
        systems[register] = f"{task}\n\n{rules}"

    tasks = []
    for kind in ("validation", "test"):
        for sid in split[kind]:
            section = sections[sid]
            if section["words"] < MIN_WORDS or sid not in facts:
                continue
            tasks.append(
                {
                    "id": sid,
                    "register": section["register"],
                    "system": systems[section["register"]],
                    "user": standalone_user_turn(section, facts[sid]),
                    "facts": facts[sid],
                }
            )

    existing = ollama.load_json(TASKS, {})
    general = existing.get("general", [])
    if len(general) < GENERAL_COUNT:
        excluded = ", ".join(sorted(replay)[:40])
        answer = ollama.generate(
            ollama.BASE_MODEL,
            GENERAL_PROMPT.format(count=GENERAL_COUNT, excluded=excluded),
            num_predict=200,
            temperature=0.8,
        )
        seen = set(replay)
        general = [
            line.strip().lstrip("- ").strip()
            for line in answer.splitlines()
            if line.strip() and line.strip().lstrip("- ").strip() not in seen
        ][:GENERAL_COUNT]

    ollama.save_json(TASKS, {"writing": tasks, "general": general})
    by_register = {}
    for task in tasks:
        by_register[task["register"]] = by_register.get(task["register"], 0) + 1
    print(f"{len(tasks)} writing tasks: {by_register}, {len(general)} general prompts")


if __name__ == "__main__":
    sys.exit(main())
