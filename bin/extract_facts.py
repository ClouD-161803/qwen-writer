#!/usr/bin/env python3
"""Extracts the facts of every passage with the base model, for the user turns.

Decision D11 puts the facts of each target into the user turn of its
standalone sample, so that the model writes from facts and does not invent
them. A target is one passage of a section, of at most 220 words where the
paragraphs allow it, and its facts are terse notes in neutral wording that
cover the whole passage.

In the first iteration the facts were three to six sentences per section of
up to 600 words, worded as the text is. With those samples the model learned
to join the lines of the user turn, and 79 percent of the five-word
sequences in its rating passages were copied from them. The prompt here
therefore forbids the phrases of the text, and the share of the five-word
sequences of the facts that are found in the passages is printed at the
end, as the check.

The facts are extracted locally and stored in corpus/facts-neutral.json,
keyed by a hash of the passage, so that the dataset and the rating tasks
read the same facts for the same passage. The run resumes.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama

REPO = Path(__file__).resolve().parent.parent
SECTIONS = REPO / "corpus" / "sections.json"
FACTS = REPO / "corpus" / "facts-neutral.json"

MIN_WORDS = 20
MAX_WORDS = 220

PROMPT = """List every factual point of the text below as terse notes, one per line.

- Write fragments in your own plain words, as a person jotting notes would, and never full sentences.
- Never reuse four or more consecutive words of the text.
- Copy names, numbers, symbols, formulas, and code exactly.
- Leave out the markup: no links, no callouts, no headings, no labels.
- Cover every point, in the order of the text. No numbering and no preamble.

Text:
"""


def passages_of(text, min_words=MIN_WORDS):
    """Returns the paragraph groups of a section, of at most MAX_WORDS where possible.

    A paragraph longer than MAX_WORDS is a passage by itself, and passages
    shorter than min_words are left out.
    """
    groups = []
    current = []
    words = 0
    for paragraph in re.split(r"\n\s*\n", text):
        if not paragraph.strip():
            continue
        count = len(paragraph.split())
        if current and words + count > MAX_WORDS:
            groups.append("\n\n".join(current))
            current = []
            words = 0
        current.append(paragraph.strip("\n"))
        words += count
    if current:
        groups.append("\n\n".join(current))
    return [g for g in groups if len(g.split()) >= min_words]


def passage_key(passage):
    return hashlib.sha1(passage.encode()).hexdigest()[:16]


def five_grams(text):
    tokens = re.findall(r"\w+", text.lower())
    return {tuple(tokens[i : i + 5]) for i in range(len(tokens) - 4)}


def copied_share(text, source):
    """Returns the share of the five-word sequences of text found in source."""
    grams = five_grams(text)
    return len(grams & five_grams(source)) / len(grams) if grams else 0.0


def neutral_facts(passage, store=None):
    """Returns the facts of a passage as terse notes in neutral wording."""
    key = passage_key(passage)
    if store is not None and store.get(key):
        return store[key]
    words = len(passage.split())
    answer = ollama.generate(
        ollama.BASE_MODEL, PROMPT + passage, num_predict=max(300, 3 * words), temperature=0.2
    )
    points = [line.strip().lstrip("-*• ").strip() for line in answer.splitlines()]
    points = [p for p in points if p]
    if store is not None:
        store[key] = points
        ollama.save_json(FACTS, store)
    return points


def main():
    sections = json.loads(SECTIONS.read_text())
    store = ollama.load_json(FACTS, {})
    shares = []
    for i, section in enumerate(sections):
        for passage in passages_of(section["text"]):
            facts = neutral_facts(passage, store)
            shares.append(copied_share(" ".join(facts), passage))
        if (i + 1) % 20 == 0:
            print(f"{i + 1}/{len(sections)} sections", flush=True)
    print(f"facts for {len(store)} passages in {FACTS.relative_to(REPO)}")
    print(f"five-word sequences of the facts found in the passages: "
          f"{sum(shares) / len(shares) * 100:.0f}% on average")


if __name__ == "__main__":
    sys.exit(main())
