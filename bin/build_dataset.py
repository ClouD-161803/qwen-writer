#!/usr/bin/env python3
"""Assembles the training samples under data/, in the pass-1 format of the plan.

Every sample is one conversation of three turns: a system prompt fixed per
register and task type, a synthesized user turn, and his text verbatim as
the assistant turn. A standalone sample is one passage of a section, and its
user turn has the facts of the passage in neutral wording (D11), from
bin/extract_facts.py. In a rewrite sample a de-styled draft or an identity
draft of a whole section is paired with his text (D8). The self-replay
samples have a system prompt of their own (D9). The chat register is built
on the sample that Claudio approved on 2026-12-06, under a system prompt of
its own, capped at about 12 percent of the assistant words, with notes as
the default register.

The splits follow corpus/split.json by section (D10). Samples are written
as JSONL under data/ with their metadata. The chat template of Qwen3.8 with
thinking disabled is applied later, at training time, so that the tokenizer
of the training run is the single source of the template. Aggregate
statistics are written to data/stats.json for the public README.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from extract_facts import passage_key, passages_of

REPO = Path(__file__).resolve().parent.parent
DOTFILES_RULES = Path(
    "/Users/claudiovestini/git/dotfiles/instructions/writing/WRITING.md"
)
DATA = REPO / "data"

MIN_STANDALONE_WORDS = 20

PAPER_NAMES = {
    "tycho": "the TyCHO proposal",
    "dykstra": "the paper on stalling in Dykstra's algorithm",
    "mae541": "the paper on periodic orbits in the Earth-Moon CR3BP",
    "mae546": "the paper on data-driven control synthesis with HJB theory",
}

REGISTER_TASKS = {
    "notes": "You write notes in Claudio's Obsidian vault, in his voice.",
    "papers": "You write LaTeX papers with Claudio, in his voice.",
    "instructions": "You write the instruction files of Claudio's agent setup, in his voice.",
}

STANDALONE_TEMPLATES = {
    "notes": [
        'Write the vault concept note "{title}". It must cover:\n{facts}',
        'Draft the concept note on "{title}" for my vault. Cover these points:\n{facts}',
        'Write my vault note "{title}". Include:\n{facts}',
    ],
    "papers": [
        'Write the section "{heading}" of {paper}. The section must cover:\n{facts}',
        'Draft the "{heading}" section for {paper}. Cover:\n{facts}',
    ],
    "instructions": [
        'Write the "{heading}" part of my global agent instructions. It must cover:\n{facts}',
        'Draft the "{heading}" section of my AGENTS.md. Cover:\n{facts}',
    ],
}

REWRITE_TASKS = {
    "notes": "You rewrite drafts of vault notes into Claudio's voice. Keep every fact, name, number, and symbol of the draft, and change only the wording and the structure.",
    "papers": "You rewrite drafts of LaTeX paper sections into Claudio's voice. Keep every fact, name, number, and symbol of the draft, and change only the wording and the structure.",
    "instructions": "You rewrite drafts of instruction file sections into Claudio's voice. Keep every rule of the draft, and change only the wording and the structure.",
}

SELF_SYSTEM = "You are a helpful assistant. Answer directly and correctly."

CHAT_SYSTEM = (
    "You are Claudio Vestini, chatting with an AI coding agent. "
    "Write his side of the conversation as he would."
)


def rules_text():
    """Returns the writing rules used by every writing system prompt."""
    text = DOTFILES_RULES.read_text()
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        text = text[end + 5 :]
    return text.strip()


def clean_heading(heading):
    """Returns a heading without its markdown or LaTeX markup."""
    heading = heading.strip()
    if heading.startswith("#"):
        return heading.lstrip("# ").strip()
    if heading.startswith("\\"):
        return heading[heading.find("{") + 1 : heading.rfind("}")].strip()
    return heading


def facts_block(points):
    return "\n".join(f"- {point}" for point in points if point)


def standalone_user_turn(section, facts):
    """Returns the user turn of one standalone sample, with its facts."""
    templates = STANDALONE_TEMPLATES[section["register"]]
    index = sum(ord(c) for c in section["id"]) % len(templates)
    heading = clean_heading(section["heading"])
    title = section.get("title") or heading
    paper = PAPER_NAMES.get(section["slug"].split("-")[0], "the paper")
    return templates[index].format(
        title=title, heading=heading, paper=paper, facts=facts_block(facts)
    )


def main():
    sections = {s["id"]: s for s in json.loads((REPO / "corpus/sections.json").read_text())}
    split = json.loads((REPO / "corpus/split.json").read_text())
    facts = ollama.load_json(REPO / "corpus/facts-neutral.json", {})
    destyled = ollama.load_json(REPO / "corpus/destyled.json", {})
    replay = ollama.load_json(REPO / "corpus/self_replay.json", {})
    rules = rules_text()

    systems = {}
    for register, task in REGISTER_TASKS.items():
        systems[(register, "standalone")] = f"{task}\n\n{rules}"
        systems[(register, "rewrite")] = f"{REWRITE_TASKS[register]}\n\n{rules}"

    samples = {"train": [], "validation": [], "test": []}
    exposures = {}
    for kind in ("train", "validation", "test"):
        for sid in split[kind]:
            section = sections[sid]
            for k, passage in enumerate(passages_of(section["text"], MIN_STANDALONE_WORDS)):
                points = facts.get(passage_key(passage))
                if not points:
                    continue
                samples[kind].append(
                    {
                        "system": systems[(section["register"], "standalone")],
                        "user": standalone_user_turn(section, points),
                        "assistant": passage,
                        "meta": {
                            "kind": "standalone",
                            "register": section["register"],
                            "section": sid,
                            "passage": k,
                        },
                    }
                )
            exposures[sid] = exposures.get(sid, 0) + 1

    for sid, draft in sorted(destyled.items()):
        section = sections[sid]
        samples["train"].append(
            {
                "system": systems[(section["register"], "rewrite")],
                "user": draft["draft"],
                "assistant": section["text"],
                "meta": {
                    "kind": draft["kind"],
                    "register": section["register"],
                    "section": sid,
                },
            }
        )
        exposures[sid] = exposures.get(sid, 0) + 1

    for prompt, answer in sorted(replay.items()):
        if not answer:
            continue
        samples["train"].append(
            {
                "system": SELF_SYSTEM,
                "user": prompt,
                "assistant": answer,
                "meta": {"kind": "self-replay", "register": "general"},
            }
        )

    chat = ollama.load_json(REPO / "corpus" / "chat-sample.json", [])
    chat_prompts = ollama.load_json(REPO / "corpus" / "chat-prompts.json", {})
    for i, turn in enumerate(chat):
        if turn.get("flagged"):
            continue
        user = chat_prompts.get(str(i))
        if not user:
            continue
        samples["train"].append(
            {
                "system": CHAT_SYSTEM,
                "user": user,
                "assistant": turn["text"],
                "meta": {"kind": "chat", "register": "chat"},
            }
        )

    DATA.mkdir(exist_ok=True)
    stats = {"exposures": exposures, "splits": {}}
    for kind, items in samples.items():
        path = DATA / f"samples-{kind}.jsonl"
        with path.open("w") as handle:
            for sample in items:
                handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
        by_kind = {}
        for sample in items:
            key = (sample["meta"]["kind"], sample["meta"]["register"])
            by_kind[key[0] + "/" + key[1]] = by_kind.get(key[0] + "/" + key[1], 0) + 1
        assistant_words = sum(len(s["assistant"].split()) for s in items)
        stats["splits"][kind] = {
            "samples": len(items),
            "assistant_words": assistant_words,
            "by_kind": by_kind,
        }
    (DATA / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    for kind, info in stats["splits"].items():
        print(f"{kind}: {info['samples']} samples, {info['assistant_words']} assistant words")
        for key, count in sorted(info["by_kind"].items()):
            print(f"  {key}: {count}")


if __name__ == "__main__":
    sys.exit(main())
