#!/usr/bin/env python3
"""Assembles the 20 blind pairs for Claudio's reading, per the human bar.

Each pair puts the tuned model's passage on a rating task beside a human
passage published before 2020 on the same subject, with the sides fixed by
a seed. The pairs are written to an HTML page for his reading, and the
answer key is kept apart in corpus/rating-pairs-key.json, so his picks can
be scored without the key being in sight. The human passages come from
corpus/human-passages.json, collected from open sources with authors and
years.
"""

import html
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama

REPO = Path(__file__).resolve().parent.parent
TASKS = REPO / "corpus" / "rating-tasks.json"
OUTPUTS = REPO / "corpus" / "rating-outputs"
HUMAN = REPO / "corpus" / "human-passages.json"
PAGE = REPO / "corpus" / "rating-pairs.html"
KEY = REPO / "corpus" / "rating-pairs-key.json"

SEED = 20261207

# The topic numbers of the human passages, mapped to the rating task ids
TOPIC_TASKS = {
    1: "anchor-Floquet-multiplier#opening#0",
    2: "anchor-monodromy-matrix####-Monodromy-matrix-for-the-[[circular-restricted-three-body-problem-(CR3BP)|CR3BP]]#0",
    3: "anchor-symplectic-matrix#opening#0",
    4: "anchor-canonical-symplectic-matrix#opening#0",
    5: "anchor-identity-matrix#opening#0",
    6: "anchor-conservative-system#opening#0",
    7: "concept-Legendre-polynomials#opening#0",
    8: "concept-Lie-series#opening#0",
    9: "concept-Lindstedt-Poincaré-method#opening#0",
    10: "concept-Richardson-approximation###-Why-a-seed-is-needed#0",
    11: "concept-action-angle-variables#opening#0",
    12: "concept-Routh-mass-parameter#opening#0",
    13: "mae541-Appendix#\\section{Stability-Analysis}-\\label{subsec:appendix_stability_analysis}#0",
    14: "mae541-Appendix#\\subsection*{Synodic-Frame}-\\label{subsubsec:-synodic-frame}#1",
    15: "dykstra-The-Polyhedral-Case#opening#0",
    16: "dykstra-The-Polyhedral-Case#\\subsection{Stalling}#0",
    17: "mae546-main#\\section{Control-Perspective}-\\label{sec:control}#0",
    18: "mae546-main#\\subsection{Loss-function}#0",
    19: "concept-C++-integer-types###-Implicit-conversions-and-mixed-signedness#1",
    20: "concept-Blanes-Moan-SRKN11b-rotating-frame-splitting###-Time-dependent-forcing-in-the-ER3BP-and-the-BCR4BP#0",
}


def resolve_task_id(wanted, task_ids):
    """Returns the task id that matches the wanted key, by prefix."""
    for task_id in task_ids:
        if task_id == wanted:
            return task_id
    for task_id in task_ids:
        if task_id.split("#")[0] == wanted.split("#")[0]:
            return task_id
    return None


def main():
    tasks = {t["id"]: t for t in ollama.load_json(TASKS, {})["writing"]}
    tuned = ollama.load_json(OUTPUTS / "tuned.json", {})
    human = ollama.load_json(HUMAN, [])
    rng = random.Random(SEED)

    pairs = []
    key = []
    for entry in human:
        task_id = resolve_task_id(TOPIC_TASKS[entry["topic"]], tasks)
        if task_id is None:
            print(f"warning: no task for topic {entry['topic']}")
            continue
        model_passage = tuned.get(task_id)
        if not model_passage:
            print(f"warning: no tuned passage for {task_id}")
            continue
        model_is_a = rng.random() < 0.5
        pairs.append(
            {
                "topic": entry["topic"],
                "title": tasks[task_id]["user"].splitlines()[0].strip('"'),
                "a": model_passage if model_is_a else entry["passage"],
                "b": entry["passage"] if model_is_a else model_passage,
            }
        )
        key.append({"topic": entry["topic"], "model_is_a": model_is_a})

    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>qwen-writer blind pairs</title>",
        "<style>body{font-family:Georgia,serif;max-width:46rem;margin:2rem auto;"
        "padding:0 1rem;line-height:1.5}.pair{margin:2.5rem 0;padding-top:1rem;"
        "border-top:1px solid #ccc}h2{font-size:1.05rem}.passage{white-space:pre-wrap}"
        ".label{font-weight:bold;margin-top:1rem}</style></head><body>",
        "<h1>Blind pairs</h1>",
        "<p>One passage in each pair is by a person, published before 2020. "
        "The other is by the fine-tuned model. Pick the person's. "
        "Reply with your picks, for example: 1A 2B 3A ...</p>",
    ]
    for pair in pairs:
        parts.append(
            f"<div class='pair'><h2>Pair {pair['topic']}: {html.escape(pair['title'])}</h2>"
            f"<div class='label'>A</div><div class='passage'>{html.escape(pair['a'])}</div>"
            f"<div class='label'>B</div><div class='passage'>{html.escape(pair['b'])}</div>"
            "</div>"
        )
    parts.append("</body></html>")
    PAGE.write_text("".join(parts))
    ollama.save_json(KEY, key)
    print(f"{len(pairs)} pairs in {PAGE.relative_to(REPO)}, key in {KEY.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
