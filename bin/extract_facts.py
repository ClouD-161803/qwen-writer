#!/usr/bin/env python3
"""Extracts the facts of every section with the base model, for the user turns.

Decision D11 puts the facts of each target into the user turn of its
standalone sample, so the model writes from facts instead of inventing them.
The facts are extracted locally by the base model, three to six points per
section, and are stored in corpus/facts.json keyed by section id. The run
resumes: sections that already have facts are skipped.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama

REPO = Path(__file__).resolve().parent.parent
SECTIONS = REPO / "corpus" / "sections.json"
FACTS = REPO / "corpus" / "facts.json"

PROMPT = """List the factual points that this text makes, as three to six short lines.
Each line is one point in plain words, with no numbering and no preamble. Name the
objects and the numbers exactly as the text does.

Text:
"""


def main():
    import json

    sections = json.loads(SECTIONS.read_text())
    facts = ollama.load_json(FACTS, {})
    for i, section in enumerate(sections):
        if section["words"] < 20:
            continue
        if section["id"] in facts:
            continue
        prompt = PROMPT + section["text"]
        answer = ollama.generate(
            ollama.BASE_MODEL, prompt, num_predict=250, temperature=0.2
        )
        points = [line.strip("- ").strip() for line in answer.splitlines()]
        points = [p for p in points if p][:6]
        facts[section["id"]] = points
        ollama.save_json(FACTS, facts)
        if (i + 1) % 10 == 0:
            print(f"{i + 1}/{len(sections)} sections", flush=True)
    print(f"facts for {len(facts)} sections written to {FACTS.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
