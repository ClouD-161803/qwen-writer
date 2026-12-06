#!/usr/bin/env python3
"""Builds the self-replay samples: general prompts answered by the base model, per D9.

Self-replay anchors the general behavior of the base model, so the tuned
model keeps its ability outside the writing tasks. The prompts are written
by the base model itself across fixed categories, deduplicated, and then
answered by it under a system prompt of its own, separate from the writing
prompts. At least 150 samples are stored in corpus/self_replay.json, and
the run resumes: answered prompts are skipped.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama

REPO = Path(__file__).resolve().parent.parent
SELF_REPLAY = REPO / "corpus" / "self_replay.json"
MIN_SAMPLES = 150

CATEGORIES = [
    "everyday coding in Python, C++, or the shell",
    "explaining a math or physics concept",
    "practical computer and tooling questions",
    "general knowledge and science",
    "writing a short email, summary, or documentation snippet",
    "reasoning about a small everyday problem",
]

PROMPT_TASK = """Write {count} diverse, self-contained instruction prompts about {category}.
Each prompt is one line, addressed to an assistant, without an answer and without
numbering. Output only the prompts, one per line.
"""

SELF_SYSTEM = "You are a helpful assistant. Answer directly and correctly."

ANSWER_TASK = """Answer the request below directly and correctly, in at most 150 words,
without preamble.

Request:
"""


def main():
    replay = ollama.load_json(SELF_REPLAY, {})
    prompts = sorted(replay)
    if len(prompts) < MIN_SAMPLES:
        per_category = MIN_SAMPLES // len(CATEGORIES) + 2
        for category in CATEGORIES:
            answer = ollama.generate(
                ollama.BASE_MODEL,
                PROMPT_TASK.format(count=per_category, category=category),
                num_predict=600,
                temperature=0.8,
            )
            for line in answer.splitlines():
                line = line.strip().lstrip("- ").strip()
                if line and line not in replay:
                    prompts.append(line)
        prompts = sorted(set(prompts))
        ollama.save_json(SELF_REPLAY, replay)

    answered = 0
    for prompt in prompts:
        if prompt in replay and replay[prompt]:
            continue
        replay[prompt] = ollama.generate(
            ollama.BASE_MODEL,
            ANSWER_TASK + prompt,
            num_predict=400,
            temperature=0.3,
        )
        ollama.save_json(SELF_REPLAY, replay)
        answered += 1
        if answered % 10 == 0:
            print(f"{answered} answers", flush=True)
    filled = sum(1 for p in replay if replay[p])
    print(f"{filled} self-replay samples in {SELF_REPLAY.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
