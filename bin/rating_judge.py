#!/usr/bin/env python3
"""Judges the tuned model against the control, per the human bar of T9.

Four measurements are run here, all with a local judge model so that the
corpus stays on the machine. For the voice rate, the judge is given three
train passages of Claudio in the register of the task and two candidates on
the same facts, one per model, and picks the candidate by the same author.
The three passages are never the exemplars of the control prompt, which the
control has read. For the human rate, the judge is given the held-out
passage of Claudio and the passage of one model on the same facts, and
picks the passage written by a person. For the facts guard, the judge
checks each passage against the facts of its task and lists the kept, the
changed, and the invented facts. The lint guard is measured with
prose-lint, as errors and warnings per 1,000 words, with the held-out
passages of Claudio as the reference. His held-out passages are judged as a
third model, for the ceiling of the voice rate against the control and for
the facts that the judge reports as invented in a passage of his own.

Every pair is judged in both orders of its sides, and a pick counts as a
half per order. Every answer of the judge is stored in
corpus/rating-judgments.json, and the totals in corpus/rating-report.json,
both keyed by the name of the outputs of the tuned model. The name is the
first argument, "tuned" by default, so that each iteration is judged against
the same control. His own reading of the 20 pairs is not run here: the pairs
are assembled with bin/rating_pairs.py.
"""

import json
import random
import re
import subprocess
import sys
import tempfile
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
JUDGMENTS = REPO / "corpus" / "rating-judgments.json"
PROSE_LINT = "/Users/claudiovestini/git/dotfiles/bin/prose-lint"

JUDGE = "gpt-oss:120b"
SEED = 20261206
CONTROL = "control"
HIS = "his"
EXEMPLAR_WORDS = (60, 250)

VOICE_PROMPT = """Three passages by one author:

{exemplars}

Two candidates were written on the same facts, in the same register. Which
candidate is by the same author as the three passages? Answer with one
letter: A or B.

Candidate A:
{a}

Candidate B:
{b}
"""

HUMAN_PROMPT = """Two passages state the same facts. A person wrote one of them, and a
language model wrote the other. Which passage did the person write? Answer
with one letter: A or B.

Passage A:
{a}

Passage B:
{b}
"""

FACTS_PROMPT = """A passage had to cover these facts:
{facts}

Check the passage below against them, fact by fact. Output three lists, one
per line, each prefixed with "kept:", "changed:", or "invented:", with
short items separated by semicolons. Write "none" for an empty list. Output
nothing else.

Passage:
{passage}
"""


def judge_exemplars():
    """Returns three train passages of Claudio per register, as one text each."""
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    low, high = EXEMPLAR_WORDS
    by_register = {}
    for sid in sorted(split["train"]):
        section = sections[sid]
        if sid in split["control_exemplars"] or not low <= section["words"] <= high:
            continue
        by_register.setdefault(section["register"], []).append(section["text"].strip())
    rng = random.Random(f"{SEED}-exemplars")
    return {
        register: "\n\n---\n\n".join(rng.sample(texts, min(3, len(texts))))
        for register, texts in sorted(by_register.items())
    }


def fill(template, **texts):
    """Returns the template with each {name} replaced once, braces in the texts kept."""
    return re.sub(r"\{(\w+)\}", lambda m: texts.get(m.group(1), m.group(0)), template)


def pick_of(answer):
    """Returns the letter the judge answered with, or None."""
    match = re.search(r"\b([AB])\b", answer.strip().upper())
    return match.group(1) if match else None


def forced_choice(prompt, first, second, **texts):
    """Returns the share of the two orders in which the judge picked the first text.

    The judge is asked twice, with the sides swapped, since it picked side A in
    60 of 76 pairs of the human rate when each pair was asked once. An order
    without a letter in the answer counts as a half.
    """
    share = 0.0
    answers = []
    for first_is_a in (True, False):
        answer = chat(
            JUDGE,
            "You are a precise judge of writing style.",
            fill(
                prompt,
                a=first if first_is_a else second,
                b=second if first_is_a else first,
                **texts,
            ),
        )
        pick = pick_of(answer)
        share += 0.25 if pick is None else 0.5 * ((pick == "A") == first_is_a)
        answers.append(answer.strip())
    return share, answers


def tally(rows):
    """Returns the picks of the first text, the pairs split between the orders, and the pairs."""
    return {
        "picks": sum(r["share"] for r in rows),
        "split": sum(0 < r["share"] < 1 for r in rows),
        "pairs": len(rows),
    }


def voice_rate(name, tasks, outputs, judgments):
    """Returns how often the judge picked the tuned candidate as by the same author."""
    exemplars = judge_exemplars()
    for task in tasks:
        key = f"voice|{name}|{task['id']}"
        tuned = outputs[name].get(task["id"])
        control = outputs[CONTROL].get(task["id"])
        if key in judgments or not tuned or not control:
            continue
        share, answers = forced_choice(
            VOICE_PROMPT, tuned, control, exemplars=exemplars[task["register"]]
        )
        judgments[key] = {"share": share, "answers": answers}
        ollama.save_json(JUDGMENTS, judgments)
    return tally([v for k, v in judgments.items() if k.startswith(f"voice|{name}|")])


def human_rate(name, tasks, outputs, judgments):
    """Returns how often the judge picked the passage of one model as the person's."""
    for task in tasks:
        key = f"human|{name}|{task['id']}"
        passage = outputs[name].get(task["id"])
        if key in judgments or not passage:
            continue
        share, answers = forced_choice(HUMAN_PROMPT, passage, task["passage"])
        judgments[key] = {"share": share, "answers": answers}
        ollama.save_json(JUDGMENTS, judgments)
    return tally([v for k, v in judgments.items() if k.startswith(f"human|{name}|")])


def count_items(answer, label):
    for line in answer.splitlines():
        if line.lower().startswith(f"{label}:"):
            items = [i.strip() for i in line.split(":", 1)[1].split(";")]
            return len([i for i in items if i and i.lower().strip(".") != "none"])
    return 0


def facts_guard(name, tasks, outputs, judgments):
    """Returns the kept, changed, and invented facts of one model over all tasks."""
    for task in tasks:
        key = f"facts|{name}|{task['id']}"
        passage = outputs[name].get(task["id"])
        if key in judgments or not passage:
            continue
        answer = chat(
            JUDGE,
            "You are a precise fact checker.",
            fill(
                FACTS_PROMPT,
                facts="\n".join(f"- {f}" for f in task["facts"]),
                passage=passage,
            ),
        )
        judgments[key] = {
            "answer": answer,
            **{label: count_items(answer, label) for label in ("kept", "changed", "invented")},
        }
        ollama.save_json(JUDGMENTS, judgments)
    rows = [v for k, v in judgments.items() if k.startswith(f"facts|{name}|")]
    return {label: sum(r[label] for r in rows) for label in ("kept", "changed", "invented")}


def lint_guard(name, passages):
    """Returns the words and the prose-lint errors and warnings of a set of passages."""
    with tempfile.TemporaryDirectory() as outdir:
        paths = []
        for i, passage in enumerate(passages):
            path = Path(outdir) / f"{name}-{i:02d}.md"
            path.write_text(passage)
            paths.append(str(path))
        result = subprocess.run(
            [PROSE_LINT, "--surface", "note", "--total", "--format", "tsv", *paths],
            capture_output=True,
            text=True,
        )
    header, row = (line.split("\t") for line in result.stdout.strip().splitlines()[-2:])
    total = dict(zip(header, row))
    words = int(total["words"])
    errors, warnings = int(total["errors"]), int(total["warnings"])
    return {
        "words": words,
        "errors": errors,
        "warnings": warnings,
        "per_1000": round((errors + warnings) / words * 1000, 1) if words else 0,
    }


def main():
    tuned = sys.argv[1] if len(sys.argv) > 1 else "tuned"
    models = (CONTROL, tuned)
    tasks = ollama.load_json(TASKS, {})["writing"]
    outputs = {name: ollama.load_json(OUTPUTS / f"{name}.json", {}) for name in models}
    outputs[HIS] = {t["id"]: t["passage"] for t in tasks}
    judgments = ollama.load_json(JUDGMENTS, {})
    report = {
        "tasks": len(tasks),
        "voice_rate": voice_rate(tuned, tasks, outputs, judgments),
        "voice_ceiling": voice_rate(HIS, tasks, outputs, judgments),
        "human_rate": {n: human_rate(n, tasks, outputs, judgments) for n in models},
        "facts": {n: facts_guard(n, tasks, outputs, judgments) for n in (*models, HIS)},
        "lint": {
            "his": lint_guard("his", [t["passage"] for t in tasks]),
            **{
                n: lint_guard(n, [outputs[n][t["id"]] for t in tasks if outputs[n].get(t["id"])])
                for n in models
            },
        },
    }
    reports = ollama.load_json(REPORT, {})
    reports.setdefault(tuned, {}).update(report)
    ollama.save_json(REPORT, reports)
    voice = report["voice_rate"]
    print(f"voice rate: {tuned} picked in {voice['picks']:g} of {voice['pairs']} pairs, "
          f"{voice['split']} split between the orders")
    for name in models:
        human, facts, lint = report["human_rate"][name], report["facts"][name], report["lint"][name]
        print(
            f"{name}: picked as the person in {human['picks']:g} of {human['pairs']} "
            f"({human['split']} split), {facts['kept']} facts kept, {facts['changed']} changed, "
            f"{facts['invented']} invented, {lint['errors']} lint errors and "
            f"{lint['warnings']} warnings over {lint['words']} words"
        )
    ceiling, facts = report["voice_ceiling"], report["facts"][HIS]
    print(f"his held-out passages: picked over the control in {ceiling['picks']:g} of "
          f"{ceiling['pairs']} ({ceiling['split']} split), {facts['invented']} facts invented")
    his = report["lint"]["his"]
    print(f"his held-out passages: {his['errors']} lint errors and {his['warnings']} warnings "
          f"over {his['words']} words")


if __name__ == "__main__":
    sys.exit(main())
