#!/usr/bin/env python3
"""Builds the rating tasks of the human bar, from the held-out sections.

A task is one passage of a held-out section, of at most 220 words, with
every fact of the passage restated in neutral wording. In the first rating
the facts were those of the training samples, in which his own phrases are
kept, and 79 percent of the five-word sequences in the passages of the tuned
model were copied from the user turn. With such facts the rating is a
measure of copying, and the passage of the model is close to his own text.
The facts here are therefore telegraphic notes with almost no phrase of the
passage in them. The share of copied five-word sequences is printed at the
end, as the check.

Each task is stored with its register, its system prompt, its user turn,
its facts, and the passage itself, which is needed for the human rate of
the judge. A second list of 15 general prompts is kept for the spot check,
drawn fresh from the base model and disjoint from the self-replay pool.
The outputs are written to corpus/rating-tasks.json, and the run resumes.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from build_dataset import REGISTER_TASKS, rules_text, standalone_user_turn
from extract_facts import FACTS, MAX_WORDS, copied_share, neutral_facts, passages_of

REPO = Path(__file__).resolve().parent.parent
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"
SELF_REPLAY = REPO / "corpus" / "self_replay.json"
TASKS = REPO / "corpus" / "rating-tasks.json"

MIN_WORDS = 40
PASSAGES_PER_SECTION = 2
GENERAL_COUNT = 15

GENERAL_PROMPT = """Write {count} diverse, self-contained general questions or small tasks for an
AI assistant, none about writing style and none about the following topics: {excluded}.
Each is one line, without an answer and without numbering. Output only the prompts.
"""


def main():
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    replay = ollama.load_json(SELF_REPLAY, {})
    rules = rules_text()
    systems = {r: f"{task}\n\n{rules}" for r, task in REGISTER_TASKS.items()}

    store = ollama.load_json(FACTS, {})
    existing = ollama.load_json(TASKS, {})
    done = {t["id"]: t for t in existing.get("writing", []) if "passage" in t}
    general = existing.get("general", [])

    tasks = []
    for kind in ("validation", "test"):
        for sid in split[kind]:
            section = sections[sid]
            passages = [
                p for p in passages_of(section["text"], MIN_WORDS) if len(p.split()) <= MAX_WORDS
            ]
            for k, passage in enumerate(passages[:PASSAGES_PER_SECTION]):
                task_id = f"{sid}@{k}"
                if task_id in done:
                    tasks.append(done[task_id])
                    continue
                facts = neutral_facts(passage, store)
                if not facts:
                    continue
                tasks.append(
                    {
                        "id": task_id,
                        "split": kind,
                        "register": section["register"],
                        "system": systems[section["register"]],
                        "user": standalone_user_turn(section, facts),
                        "facts": facts,
                        "passage": passage,
                    }
                )
                ollama.save_json(TASKS, {"writing": tasks, "general": general})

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
    shares = [copied_share(" ".join(t["facts"]), t["passage"]) for t in tasks]
    print(f"{len(tasks)} writing tasks: {by_register}, {len(general)} general prompts")
    print(f"five-word sequences of the facts found in the passage: "
          f"{sum(shares) / len(shares) * 100:.0f}% on average, {max(shares) * 100:.0f}% at most")


if __name__ == "__main__":
    sys.exit(main())
