#!/usr/bin/env python3
"""Writes the plain-prose rewrite drafts of a third of the train passages, per D8.

A rewrite sample pairs a generic draft with his text. In iterations 1 to 5
the drafts were restructured and padded with bold labels and bullets, and
the models trained on them copied any draft in plain prose, since the only
plain drafts in their training were the identity pairs. Here each draft is
written in plain prose, with the paragraphs of the passage, and with the
defects of real agent drafts at the level of the sentence: things that act,
metaphors in place of the terms of the field, symbols and equations without
the name of their quantity, intensifiers, and hedges.

A third of the train passages of PICK_MIN_WORDS words or more is picked per
register. The picked passages are left out of the standalone samples in
bin/build_dataset.py, hence each passage is seen once per epoch and at most
three times in a run of three epochs (D2). One picked passage in ten is an
identity pair, his text in and the same text out. The drafts are written by
the two local de-styler models in alternation, so that the tics of a single
model are not learned, and a draft with bold, a list, or a heading is
written again.

The drafts are stored in corpus/destyled.json keyed by passage key, from the
text of the passage before the symbol edits of corpus/symbol-edits.json.
The run resumes: passages with a draft already are skipped.
"""

import difflib
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from extract_facts import passage_key, passages_of

REPO = Path(__file__).resolve().parent.parent
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"
DESTYLED = REPO / "corpus" / "destyled.json"

PICK_SHARE = 1 / 3
IDENTITY_SHARE = 0.1
PICK_MIN_WORDS = 40
STANDALONE_MIN_WORDS = 20
SEED = 20261207
ATTEMPTS = 4
MAX_SIMILARITY = 0.8

PROMPT = """Rewrite the text below as the draft of a run-of-the-mill AI assistant that
knows the facts but writes carelessly. Keep every fact, name, number, symbol, equation,
citation, link, and LaTeX or Markdown command of the text, and keep its paragraphs in
the same order. Write plain prose only: no bold, no headings, no bullet or numbered
lists, and no new paragraphs. Change the wording of most sentences, and put in these
defects:
- sentences in which things act instead of people ("the method captures", "the data
  shows", "this section explores");
- vague metaphors in place of the precise terms of the field (floor, band, dip, arm,
  gap, slice, lag, anchor, cap, spike, and the like);
- symbols and equations used without the name of their quantity: "$p$ decreases" in
  place of "the pressure $p$ decreases", and "because $r = 0$" in place of "since the
  residual $r$ is zero";
- intensifiers and hedges ("crucial", "notably", "essentially", "arguably").
Output only the draft.

Text:
\"\"\"
{text}
\"\"\""""


def picked_passages(sections, split):
    """Returns the picked passages as (key, register, text, identity), seeded and per register."""
    by_register = {}
    for sid in sorted(split["train"]):
        section = sections[sid]
        for passage in passages_of(section["text"], STANDALONE_MIN_WORDS):
            if len(passage.split()) >= PICK_MIN_WORDS:
                by_register.setdefault(section["register"], []).append(passage)
    rng = random.Random(SEED)
    picked = []
    for register in sorted(by_register):
        pool = by_register[register]
        chosen = rng.sample(pool, round(len(pool) * PICK_SHARE))
        count = max(1, round(len(chosen) * IDENTITY_SHARE))
        identity = set(rng.sample(range(len(chosen)), count))
        for i, passage in enumerate(chosen):
            picked.append((passage_key(passage), register, passage, i in identity))
    return picked


def is_usable(passage, draft):
    """Returns whether a draft is free of bold, list items, and headings, and reworded."""
    if "**" in draft or re.search(r"^\s*([-*+]|\d+\.|#+)\s", draft, re.M):
        return False
    return difflib.SequenceMatcher(None, passage.split(), draft.split()).ratio() <= MAX_SIMILARITY


def main():
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    destyled = ollama.load_json(DESTYLED, {})
    picked = picked_passages(sections, split)

    for i, (key, register, passage, identity) in enumerate(picked):
        if key in destyled:
            continue
        if identity:
            destyled[key] = {"kind": "identity", "register": register, "draft": passage}
        else:
            for attempt in range(ATTEMPTS):
                model = ollama.DESTYLERS[(i + attempt) % len(ollama.DESTYLERS)]
                draft = ollama.generate(
                    model,
                    PROMPT.format(text=passage),
                    num_predict=4 * len(passage.split()) + 400,
                    temperature=0.4 + 0.2 * attempt,
                ).strip()
                if is_usable(passage, draft):
                    break
            else:
                print(f"skipped {key}: no usable draft in {ATTEMPTS} attempts", flush=True)
                continue
            destyled[key] = {
                "kind": "de-styled",
                "register": register,
                "draft": draft,
                "model": model,
            }
        ollama.save_json(DESTYLED, destyled)
        print(f"{len(destyled)}/{len(picked)} drafts", flush=True)
    print(f"{len(destyled)} drafts written to {DESTYLED.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
