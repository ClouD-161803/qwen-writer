#!/usr/bin/env python3
"""De-styles a share of the train sections into generic rewrite drafts, per D8.

A rewrite sample pairs a generic draft with his text, and the two local
de-styler models write the drafts in alternation, so the model does not
learn one agent's tics. Following the skeptic review, each draft is
restructured and padded with the defects that WRITING.md bans, the defects
of real agent drafts. One draft in ten is an identity pair, his
text in and the same text out, and his good text is then left unchanged.

The drafts are stored in corpus/destyled.json keyed by section id, and the
run is resumable: sections with a draft already are skipped.
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama

REPO = Path(__file__).resolve().parent.parent
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"
DESTYLED = REPO / "corpus" / "destyled.json"

IDENTITY_SHARE = 0.1
MIN_WORDS = 60
SEED = 20261205

PROMPT = """Rewrite the text below as a plain, generic draft that a run-of-the-mill AI
assistant would produce. Keep every fact, name, number, and symbol exactly as given,
but lose the author's voice entirely. Change the structure: reorder the paragraphs,
merge or split them differently, and pad the draft with the habits of generic AI
writing: em dashes instead of proper punctuation, bold labels opening paragraphs or
list items, sentences where things act instead of people ("the algorithm
demonstrates...", "this section explores..."), and intensifiers like "crucial" or
"delve". Do not add new facts and do not drop any. Output only the draft.

Text:
"""


def main():
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    destyled = ollama.load_json(DESTYLED, {})

    candidates = [
        sections[sid]
        for sid in split["train"]
        if sections[sid]["words"] >= MIN_WORDS
    ]
    candidates.sort(key=lambda s: s["id"])
    # the share is set for the rewrite samples to land at about a quarter of
    # the dataset, given the standalone and self-replay counts
    target = 104
    rng = random.Random(SEED)
    picked = set(rng.sample([s["id"] for s in candidates], min(target, len(candidates))))
    identity = set(sorted(picked)[: max(1, len(picked) // 10)])

    done = 0
    for i, sid in enumerate(sorted(picked)):
        if sid in destyled:
            continue
        section = sections[sid]
        if sid in identity:
            destyled[sid] = {"kind": "identity", "draft": section["text"]}
        else:
            model = ollama.DESTYLERS[i % len(ollama.DESTYLERS)]
            draft = ollama.generate(
                model, PROMPT + section["text"], num_predict=1200, temperature=0.4
            )
            destyled[sid] = {"kind": "de-styled", "draft": draft, "model": model}
        ollama.save_json(DESTYLED, destyled)
        done += 1
        if done % 5 == 0:
            print(f"{done}/{len(picked)} drafts", flush=True)
    print(f"{len(destyled)} drafts written to {DESTYLED.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
