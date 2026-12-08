#!/usr/bin/env python3
"""Rates the rewrite mode of one served model on agent-written paper prose.

The held-out tasks of bin/rating_tasks.py are written from facts, hence a
model that hands a draft back unchanged passes them. The drafts here are the
prose paragraphs of the ORF 570 term paper before its rewrite, which an agent
wrote in plain prose with the defects Claudio listed in review: things that
act, metaphors in place of field terms, and symbols without their name. Each
paragraph is sent with the rewrite system prompt of the papers register, the
one used in training, with thinking off.

Two measures are stored under the key "rewrite" of the model in
corpus/rating-report.json. The first is the number of copies, i.e. outputs
whose word sequence matches the draft at COPY_SIMILARITY or more. The second
is the findings of prose-lint per rule id in TIP_IDS, for the drafts and for
the outputs. An id that prose-lint does not know yet counts as zero. The
outputs are stored in corpus/rating-outputs/<name>-rewrite.json, and the run
resumes.

The first argument is the name of the outputs and the second the Ollama tag
of the model, "tuned" and qwen-writer:27b by default.
"""

import difflib
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from build_dataset import REWRITE_TASKS, rules_text
from rating_run import chat

REPO = Path(__file__).resolve().parent.parent
PAPER_REPO = "/Users/claudiovestini/git/pinn/orf570-paper"
PAPER_BEFORE = "f82c388:paper.tex"
PROSE_LINT = "/Users/claudiovestini/git/dotfiles/bin/prose-lint"
TASKS = REPO / "corpus" / "rewrite-tasks.json"
OUTPUTS = REPO / "corpus" / "rating-outputs"
REPORT = REPO / "corpus" / "rating-report.json"

MIN_WORDS = 40
# the longest draft has 262 words, and its LaTeX math takes about four tokens per word
NUM_PREDICT = 1600
COPY_SIMILARITY = 0.95
TIP_IDS = (
    "thing-subject",
    "thing-possessive",
    "symbol-start",
    "bare-symbol",
    "vague-word",
    "heading-case",
)


def paragraphs_of(tex):
    """Returns the prose paragraphs of a LaTeX source with one paragraph per line.

    A paragraph is a line of MIN_WORDS words or more that does not open with a
    command or a comment, which leaves out headings, captions, and table rows.
    """
    paragraphs = []
    for line in tex.splitlines():
        text = line.strip()
        if text and text[0] not in "\\%" and len(text.split()) >= MIN_WORDS:
            paragraphs.append(text)
    return paragraphs


def similarity(draft, output):
    """Returns the similarity of two texts as word sequences, from 0 to 1."""
    return difflib.SequenceMatcher(None, draft.split(), output.split()).ratio()


def is_copy(draft, output):
    return similarity(draft, output) >= COPY_SIMILARITY


def tip_counts(name, passages):
    """Returns the words of a set of LaTeX passages and their prose-lint findings per tip id."""
    with tempfile.TemporaryDirectory() as outdir:
        paths = []
        for i, passage in enumerate(passages):
            path = Path(outdir) / f"{name}-{i:02d}.tex"
            path.write_text(passage + "\n")
            paths.append(str(path))
        result = subprocess.run(
            [PROSE_LINT, "--surface", "note", "--total", "--format", "json", *paths],
            capture_output=True,
            text=True,
        )
    total = json.loads(result.stdout)["total"]
    return {"words": total["words"], **{i: total.get(f"n_{i}", 0) for i in TIP_IDS}}


def load_tasks():
    """Returns the drafts keyed by task id, built once from the paper before its rewrite."""
    tasks = ollama.load_json(TASKS, {})
    if not tasks:
        tex = subprocess.run(
            ["git", "-C", PAPER_REPO, "show", PAPER_BEFORE],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        tasks = {f"orf570-{i:02d}": p for i, p in enumerate(paragraphs_of(tex))}
        ollama.save_json(TASKS, tasks)
    return tasks


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "tuned"
    model = sys.argv[2] if len(sys.argv) > 2 else "qwen-writer:27b"
    tasks = load_tasks()
    system = f"{REWRITE_TASKS['papers']}\n\n{rules_text()}"
    OUTPUTS.mkdir(exist_ok=True)
    path = OUTPUTS / f"{name}-rewrite.json"
    outputs = ollama.load_json(path, {})
    for key, draft in tasks.items():
        if key in outputs:
            continue
        outputs[key] = chat(model, system, draft, NUM_PREDICT)
        ollama.save_json(path, outputs)

    scores = [similarity(tasks[k], outputs[k]) for k in tasks]
    report = {
        "tasks": len(tasks),
        "copies": sum(is_copy(tasks[k], outputs[k]) for k in tasks),
        "median_similarity": round(statistics.median(scores), 2),
        "drafts": tip_counts("drafts", list(tasks.values())),
        "outputs": tip_counts(name, [outputs[k] for k in tasks]),
    }
    reports = ollama.load_json(REPORT, {})
    reports.setdefault(name, {})["rewrite"] = report
    ollama.save_json(REPORT, reports)
    print(f"{name}: {report['copies']} of {report['tasks']} drafts returned as copies, "
          f"median similarity {report['median_similarity']}")
    for label in ("drafts", "outputs"):
        counts = report[label]
        found = ", ".join(f"{counts[i]} {i}" for i in TIP_IDS)
        print(f"{label}: {found} over {counts['words']} words")


if __name__ == "__main__":
    sys.exit(main())
