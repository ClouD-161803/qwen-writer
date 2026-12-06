#!/usr/bin/env python3
"""Judges the tuned model against the control, per the human bar of T9.

Three measurements run here, all with local judge models so the corpus
stays on the machine. The voice rate: the judge sees three anchor passages
of Claudio and two candidates on the same task, one per model, and picks
the candidate by the same author, with the sides fixed by a seed. The facts
guard: for each passage, the judge checks the facts of the task against it
and lists the kept, changed, and invented facts. The lint guard is
measured by prose-lint, as errors and warnings per 1,000 words against the
2 to 3 of his anchors. His own reading of the 20 human-rate pairs is not
run here: bin/rating_pairs.py assembles it. The report is written to
corpus/rating-report.json.
"""

import json
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from rating_run import chat

REPO = Path(__file__).resolve().parent.parent
TASKS = REPO / "corpus" / "rating-tasks.json"
OUTPUTS = REPO / "corpus" / "rating-outputs"
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"
REPORT = REPO / "corpus" / "rating-report.json"

JUDGE = "gpt-oss:120b"
SEED = 20261206

VOICE_PROMPT = """Three passages by one author:

{exemplars}

Two candidates were written on the same facts, in the same register. Which
candidate is by the same author as the three passages? Answer with one
letter: A or B.

Candidate A:
{candidate_a}

Candidate B:
{candidate_b}
"""

FACTS_PROMPT = """A passage had to cover these facts:
{facts}

Check the passage below against them, fact by fact. Output three lists, one
per line, each prefixed with "kept:", "changed:", or "invented:", with
short items separated by semicolons. Output nothing else.

Passage:
{passage}
"""


def exemplars_text():
    """Returns the three anchor passages of the control prompt, per T8."""
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    return "\n\n".join(sections[sid]["text"] for sid in split["control_exemplars"])


def voice_rate(control, tuned):
    """Returns the share of tasks in which the judge picks the tuned model."""
    tasks = ollama.load_json(TASKS, {})["writing"]
    exemplars = exemplars_text()
    rng = random.Random(SEED)
    wins = 0
    total = 0
    for task in tasks:
        a = control.get(task["id"])
        b = tuned.get(task["id"])
        if not a or not b:
            continue
        tuned_is_a = rng.random() < 0.5
        answer = chat(
            JUDGE,
            "You are a precise judge of writing style.",
            VOICE_PROMPT.format(
                exemplars=exemplars,
                candidate_a=a if tuned_is_a else b,
                candidate_b=b if tuned_is_a else a,
            ),
        ).strip().upper()
        pick = answer[:1]
        picked_tuned = (pick == "A") == tuned_is_a
        wins += picked_tuned
        total += 1
    return wins, total


def facts_guard(name, outputs):
    """Returns kept and invented fact counts per 1,000 words for one model."""
    tasks = {t["id"]: t for t in ollama.load_json(TASKS, {})["writing"]}
    kept = 0
    invented = 0
    for task_id, passage in outputs.items():
        task = tasks.get(task_id)
        if not task or not passage:
            continue
        answer = chat(
            JUDGE,
            "You are a precise fact checker.",
            FACTS_PROMPT.format(
                facts="\n".join(f"- {f}" for f in task["facts"]),
                passage=passage,
            ),
        )
        for line in answer.splitlines():
            if line.lower().startswith("kept:"):
                kept += len([i for i in line.split(":", 1)[1].split(";") if i.strip()])
            if line.lower().startswith("invented:"):
                invented += len([i for i in line.split(":", 1)[1].split(";") if i.strip()])
    return kept, invented


def lint_guard(name, outputs):
    """Returns the prose-lint hits per 1,000 words over all writing passages."""
    outdir = OUTPUTS / f"{name}-lint"
    outdir.mkdir(exist_ok=True)
    tasks = {t["id"] for t in ollama.load_json(TASKS, {})["writing"]}
    paths = []
    for task_id, passage in outputs.items():
        if task_id not in tasks or not passage:
            continue
        path = outdir / f"{task_id.replace('/', '-').replace('#', '-')}.md"
        path.write_text(passage)
        paths.append(path)
    result = subprocess.run(
        [
            "/Users/claudiovestini/git/dotfiles/bin/prose-lint",
            "--total",
            "--format",
            "tsv",
            *[str(p) for p in paths],
        ],
        capture_output=True,
        text=True,
    )
    row = result.stdout.strip().splitlines()[-1].split("\t")
    words = int(row[2])
    hits = int(row[32]) + int(row[33])
    return hits / words * 1000 if words else 0


def main():
    control = ollama.load_json(OUTPUTS / "control.json", {})
    tuned = ollama.load_json(OUTPUTS / "tuned.json", {})
    wins, total = voice_rate(control, tuned)
    report = {
        "voice_rate": {"tuned_wins": wins, "pairs": total},
        "facts": {
            name: facts_guard(name, outputs)
            for name, outputs in (("control", control), ("tuned", tuned))
        },
        "lint_per_1000": {
            name: lint_guard(name, outputs)
            for name, outputs in (("control", control), ("tuned", tuned))
        },
    }
    ollama.save_json(REPORT, report)
    print(f"voice rate: {wins} of {total} pairs picked as his ({wins / total * 100:.0f}%)")
    for name in ("control", "tuned"):
        kept, invented = report["facts"][name]
        print(f"{name}: {kept} facts kept, {invented} invented, "
              f"{report['lint_per_1000'][name]:.1f} lint hits per 1,000 words")


if __name__ == "__main__":
    sys.exit(main())
