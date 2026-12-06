#!/usr/bin/env python3
"""Sections the collected passages and holds out about 15 percent, per D2 and D10.

A section is the unit of training and of hold-out. In notes and
instructions it is a markdown heading with its text, and in papers a LaTeX
section or subsection. Sections are split further into chunks of at most
600 words, so that every passage fits one sample. The hold-out is drawn per
register, so validation and test see every register, and each keeps at
least 3,000 raw words. Sections never repeat across splits, and the seed is
fixed, so a re-run on a grown corpus keeps the same sections in the same
splits wherever possible.

The outputs are corpus/sections.json and corpus/split.json. Three short
anchor sections from the train split are named as exemplars for the control
prompt of the evaluation (term T8).
"""

import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PASSAGES = REPO / "corpus" / "passages"
SECTIONS = REPO / "corpus" / "sections.json"
SPLIT = REPO / "corpus" / "split.json"

MAX_WORDS = 600
HOLDOUT_SHARE = 0.15
VAL_MIN_WORDS = 3000
SEED = 20261205


def chunks(paragraphs, max_words):
    """Returns paragraph groups of at most max_words, keeping order."""
    groups = []
    current = []
    words = 0
    for paragraph in paragraphs:
        count = len(paragraph.split())
        if current and words + count > max_words:
            groups.append("".join(current))
            current = []
            words = 0
        current.append(paragraph)
        words += count
    if current:
        groups.append("".join(current))
    return groups


def paragraphs_of(text):
    """Returns the text as a list of paragraphs, keeping the line breaks."""
    parts = re.split(r"\n\s*\n", text)
    return [part + "\n\n" for part in parts if part.strip()]


def md_sections(text):
    """Returns the (heading, text) pairs of a markdown file."""
    parts = re.split(r"(?m)^(#{1,3} .*)$", text)
    heading = "opening"
    sections = []
    for part in parts:
        if re.match(r"^#{1,3} ", part):
            heading = part.strip()
        elif part.strip():
            body = part if heading == "opening" else "\n" + part
            sections.append((heading, body))
    merged = {}
    for heading, body in sections:
        merged[heading] = merged.get(heading, "") + body
    return list(merged.items())


def tex_sections(text):
    """Returns the (heading, text) pairs of a LaTeX file by sectioning command."""
    parts = re.split(r"(?m)^(\\(?:sub)*section\*?\{.*\})$", text)
    heading = "opening"
    sections = []
    for part in parts:
        if re.match(r"^\\(?:sub)*section\*?\{", part):
            heading = part.strip()
        elif part.strip():
            body = part if heading == "opening" else "\n" + part
            sections.append((heading, body))
    merged = {}
    for heading, body in sections:
        merged[heading] = merged.get(heading, "") + body
    return list(merged.items())


def section_passage(entry, text):
    """Returns the sections of one passage as index entries."""
    register = entry["register"]
    if register == "papers":
        units = tex_sections(text)
    else:
        units = md_sections(text)
    made = []
    for heading, body in units:
        for i, chunk in enumerate(chunks(paragraphs_of(body.strip("\n")), MAX_WORDS)):
            made.append(
                {
                    "id": f"{entry['slug']}#{heading}#{i}".replace(" ", "-"),
                    "register": register,
                    "slug": entry["slug"],
                    "source": entry["source"],
                    "heading": heading,
                    "title": entry.get("title"),
                    "anchor": entry.get("anchor", False),
                    "words": len(chunk.split()),
                    "text": chunk,
                }
            )
    return made


def main():
    index = json.loads((PASSAGES / "index.json").read_text())
    sections = []
    for entry in index:
        text = (REPO / entry["path"]).read_text()
        sections.extend(section_passage(entry, text))

    rng = random.Random(SEED)
    by_register = {}
    for section in sections:
        by_register.setdefault(section["register"], []).append(section)

    split = {"train": [], "validation": [], "test": []}
    totals = {"train": 0, "validation": 0, "test": 0}
    for register, items in sorted(by_register.items()):
        items = sorted(items, key=lambda s: s["id"])
        rng.shuffle(items)
        target = sum(s["words"] for s in items) * HOLDOUT_SHARE / 2
        taken = {"validation": [], "test": []}
        counts = {"validation": 0, "test": 0}
        pool = [s for s in items]
        for kind in ("validation", "test"):
            while pool and counts[kind] < target:
                section = pool.pop()
                taken[kind].append(section["id"])
                counts[kind] += section["words"]
        for section in items:
            if section["id"] in taken["validation"]:
                split["validation"].append(section["id"])
                totals["validation"] += section["words"]
            elif section["id"] in taken["test"]:
                split["test"].append(section["id"])
                totals["test"] += section["words"]
            else:
                split["train"].append(section["id"])
                totals["train"] += section["words"]

    for kind in ("validation", "test"):
        if totals[kind] < VAL_MIN_WORDS:
            print(f"warning: {kind} holds only {totals[kind]} words, below {VAL_MIN_WORDS}")

    anchors = [
        s["id"]
        for s in sorted(sections, key=lambda s: (-s["words"], s["id"]))
        if s["anchor"] and 100 <= s["words"] <= 350 and s["id"] in split["train"]
    ]
    split["control_exemplars"] = sorted(set(anchors))[:3]

    SECTIONS.write_text(json.dumps(sections, indent=2, ensure_ascii=False) + "\n")
    SPLIT.write_text(json.dumps(split, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(sections)} sections from {len(index)} passages")
    for kind in ("train", "validation", "test"):
        print(f"  {kind}: {len(split[kind])} sections, {totals[kind]} words")
    print(f"  control exemplars: {split['control_exemplars']}")


if __name__ == "__main__":
    sys.exit(main())
