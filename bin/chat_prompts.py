#!/usr/bin/env python3
"""Synthesizes the agent turns that the approved chat messages reply to.

A chat sample pairs the instruction or question of the agent with his
message. Per decision D11, the user turn of a sample is written from the
substance of its target. The base model writes the agent turn locally, from his
message alone, and the run resumes: messages with a turn already are
skipped. The turns are stored in corpus/chat-prompts.json keyed by index
into corpus/chat-sample.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama

REPO = Path(__file__).resolve().parent.parent
SAMPLE = REPO / "corpus" / "chat-sample.json"
PROMPTS = REPO / "corpus" / "chat-prompts.json"

TASK = """Below is one message that Claudio sent to an AI coding agent. Write the short
instruction, question, or report of the agent that his message replies to. Output
only that agent turn, in one to three sentences, without preamble.

His message:
"""


def main():
    sample = ollama.load_json(SAMPLE, [])
    prompts = ollama.load_json(PROMPTS, {})
    made = 0
    for i, turn in enumerate(sample):
        if turn.get("flagged") or str(i) in prompts:
            continue
        answer = ollama.generate(
            ollama.BASE_MODEL, TASK + turn["text"], num_predict=120, temperature=0.4
        )
        prompts[str(i)] = answer.strip()
        ollama.save_json(PROMPTS, prompts)
        made += 1
        if made % 10 == 0:
            print(f"{made} agent turns", flush=True)
    print(f"agent turns for {len(prompts)} messages in {PROMPTS.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
