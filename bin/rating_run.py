#!/usr/bin/env python3
"""Runs the rating tasks through one served model and stores its passages.

Every writing task is sent with its register system prompt, the same one
used in training, and every general prompt with the plain self-replay
prompt, both with thinking off (D11, D9). The outputs are written to
corpus/rating-outputs/<name>.json keyed by task id, and the run resumes:
tasks with a passage already are skipped.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama
from build_dataset import SELF_SYSTEM

REPO = Path(__file__).resolve().parent.parent
TASKS = REPO / "corpus" / "rating-tasks.json"
OUTPUTS = REPO / "corpus" / "rating-outputs"

CHAT = "http://localhost:11434/api/chat"
NUM_PREDICT = 900
TEMPERATURE = 0.3


def chat(model, system, user):
    """Returns the answer of one chat turn with thinking disabled."""
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "think": False,
            "options": {"num_predict": NUM_PREDICT, "temperature": TEMPERATURE},
        }
    ).encode()
    for attempt in range(3):
        try:
            request = urllib.request.Request(
                CHAT, data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(request, timeout=900) as response:
                answer = json.loads(response.read())["message"]["content"]
            return answer
        except (urllib.error.URLError, TimeoutError, KeyError) as error:
            if attempt == 2:
                raise
    return ""


def main():
    name = sys.argv[1]
    model = sys.argv[2]
    tasks = ollama.load_json(TASKS, {})
    OUTPUTS.mkdir(exist_ok=True)
    outputs = ollama.load_json(OUTPUTS / f"{name}.json", {})

    for task in tasks.get("writing", []):
        if task["id"] in outputs:
            continue
        outputs[task["id"]] = chat(model, task["system"], task["user"])
        ollama.save_json(OUTPUTS / f"{name}.json", outputs)
    for i, prompt in enumerate(tasks.get("general", [])):
        key = f"general-{i}"
        if key in outputs:
            continue
        outputs[key] = chat(model, SELF_SYSTEM, prompt)
        ollama.save_json(OUTPUTS / f"{name}.json", outputs)
    print(f"{len(outputs)} passages in {OUTPUTS.relative_to(REPO)}/{name}.json")


if __name__ == "__main__":
    sys.exit(main())
