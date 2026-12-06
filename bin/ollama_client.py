#!/usr/bin/env python3
"""Shared client for the local Ollama models of the qwen-writer pipeline.

The corpus never leaves the machine, so every model call in the pipeline is
sent to a local Ollama model: the base model for fact extraction and
self-replay, and the two de-styler models for the rewrite drafts. Thinking
is disabled in every call, per the kickoff, and each call retries once.
"""

import json
import time
import urllib.error
import urllib.request

BASE = "http://localhost:11434/api/generate"
BASE_MODEL = "qwen3.8:27b-q4_K_M"
DESTYLERS = ["muse-glimmer:30b-q4_K_M", "gemma4:31b-it-q4_K_M"]


def generate(model, prompt, num_predict=800, temperature=0.3, retries=2):
    """Returns the response text of one generation with thinking disabled."""
    body = json.dumps(
        {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": {"num_predict": num_predict, "temperature": temperature},
        }
    ).encode()
    for attempt in range(retries + 1):
        try:
            request = urllib.request.Request(
                BASE, data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(request, timeout=600) as response:
                return json.loads(response.read())["response"]
        except (urllib.error.URLError, TimeoutError, KeyError) as error:
            if attempt == retries:
                raise
            time.sleep(5 * (attempt + 1))
    return ""


def load_json(path, default):
    """Returns the parsed JSON of a resume file, or the default value."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
