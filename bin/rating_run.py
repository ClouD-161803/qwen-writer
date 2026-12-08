#!/usr/bin/env python3
"""Runs the rating tasks through one served model and stores its passages.

Every writing task is sent with its register system prompt, the same one
used in training, and every general prompt with the plain self-replay
prompt, both with thinking off (D11, D9). With --control, the writing
tasks are sent with the control prompt of T8 instead, meaning the rules and
the three anchor exemplars, since the control is the untrained base. The
outputs are written to corpus/rating-outputs/<name>.json keyed by task id,
and the run resumes: tasks with a passage already are skipped.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from build_dataset import SELF_SYSTEM

REPO = Path(__file__).resolve().parent.parent
TASKS = REPO / "corpus" / "rating-tasks.json"
OUTPUTS = REPO / "corpus" / "rating-outputs"
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"

CHAT = "http://localhost:11434/api/chat"
NUM_PREDICT = 900
TEMPERATURE = 0.3


def control_system(task):
    """Returns the control prompt of T8: the rules and three anchor exemplars.

    The rules are those of the register system prompt of the task. Rule 18 of
    the rules asks for the `writing` skill, and with the rules alone the base
    model refused 11 of 32 tasks for the lack of it, hence the line that asks
    for the text itself.
    """
    sections = {s["id"]: s for s in json.loads(SECTIONS.read_text())}
    split = json.loads(SPLIT.read_text())
    exemplars = "\n\n".join(sections[sid]["text"] for sid in split["control_exemplars"])
    return (
        f"{task['system']}\n\n"
        "Write the requested text itself, directly, without mentioning skills or tools. "
        "Three passages by Claudio follow, as examples of his voice only. "
        "Their subjects are unrelated to the task.\n\n"
        f"{exemplars}"
    )


def chat(model, system, user, num_predict=NUM_PREDICT):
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
            "options": {"num_predict": num_predict, "temperature": TEMPERATURE},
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
    control = "--control" in sys.argv[3:]
    tasks = ollama.load_json(TASKS, {})
    OUTPUTS.mkdir(exist_ok=True)
    outputs = ollama.load_json(OUTPUTS / f"{name}.json", {})

    for task in tasks.get("writing", []):
        if task["id"] in outputs:
            continue
        system = control_system(task) if control else task["system"]
        outputs[task["id"]] = chat(model, system, task["user"])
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
