#!/usr/bin/env python3
"""Collects the verified corpus into corpus/passages/ with a provenance index.

Pass 1 is built on the four registers that Claudio confirmed on 2026-12-05:
papers, notes, instructions, and chat. The first three are written here,
plus the notes he confirms by checking boxes in the corpus checklist note
of the vault. The chat register is sampled and sanitized by
bin/chat_sample.py and lands here as well. Every passage keeps its source
in index.json: the file path for working-tree texts, or the vault commit
for notes read as they were at the anchor commit. Frontmatter is stripped
from the note targets, per decision D12, and its title and aliases are kept
in the index for the user-turn synthesis.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus_inventory as inv

REPO = inv.REPO
PASSAGES = REPO / "corpus" / "passages"
CHECKLIST = (
    inv.VAULT / "projects" / "qwen-writer"
    / "qwen-writer-corpus-checklist-2026-12-05.md"
)


def frontmatter_meta(text):
    """Returns the body, the title, and the aliases of a vault note."""
    title = None
    aliases = []
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            frontmatter = text[4:end]
            body = text[end + 5 :]
            for line in frontmatter.splitlines():
                if line.startswith("title:"):
                    title = line.split(":", 1)[1].strip()
                elif line.strip().startswith("- ") and aliases or (
                    line.startswith("aliases:")
                ):
                    item = line.strip().lstrip("-").strip()
                    if item and item != "aliases:":
                        aliases.append(item)
    return body, title, aliases


def write_passage(index, register, slug, text, source, meta=None):
    """Writes one passage file and its index entry."""
    path = PASSAGES / register / f"{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    entry = {
        "register": register,
        "slug": slug,
        "path": str(path.relative_to(REPO)),
        "source": source,
        "raw_words": len(text.split()),
    }
    if meta:
        entry.update(meta)
    index.append(entry)
    return path


def collect_papers(index):
    """Writes the paper passages, with the Kempf passages removed from the preprint."""
    tycho = inv.TYCHO_PROPOSAL.read_text()
    write_passage(index, "papers", "tycho-proposal", tycho, str(inv.TYCHO_PROPOSAL))
    for name, text in inv.kempf_stripped_sections():
        write_passage(
            index, "papers", f"dykstra-{name[:-4]}", text,
            f"{inv.DYKSTRA_SECTIONS}/{name}",
        )
    for name, first, last in inv.MAE541_HIS:
        lines = (inv.MAE541_SECTIONS / name).read_text().splitlines(keepends=True)
        text = "".join(lines[first - 1 : last])
        write_passage(
            index, "papers", f"mae541-{name[:-4]}", text,
            f"{inv.MAE541_SECTIONS}/{name}:{first}-{last or len(lines)}",
        )
    write_passage(
        index, "papers", "mae546-main", inv.MAE546_MAIN.read_text(), str(inv.MAE546_MAIN)
    )


def collect_notes(index):
    """Writes the anchor notes, the confirmed concept notes, and the checked checklist notes."""
    for name in inv.anchor_note_names():
        text = inv.git(inv.VAULT, "show", f"{inv.ANCHOR_COMMIT}:{inv.ANCHOR_DIR}/{name}")
        body, title, aliases = frontmatter_meta(text)
        write_passage(
            index, "notes", f"anchor-{name[:-3]}", body,
            f"vault {inv.ANCHOR_COMMIT}:{inv.ANCHOR_DIR}/{name}",
            {"title": title or name[:-3], "aliases": aliases, "anchor": True},
        )

    concepts = inv.VAULT / "atlas" / "concepts"
    for note in sorted(concepts.glob("*.md")):
        text = note.read_text()
        if not inv.is_unmarked(text):
            continue
        rel = str(Path("atlas") / "concepts" / note.name)
        if inv.first_commit_date(rel) is None or inv.first_commit_date(rel) < inv.CONFIRMED_SINCE:
            continue
        body, title, aliases = frontmatter_meta(text)
        write_passage(
            index, "notes", f"concept-{note.name[:-3]}", body,
            f"vault:{rel}",
            {"title": title or note.name[:-3], "aliases": aliases},
        )

    checked = checked_checklist_notes()
    for rel in checked:
        note = inv.VAULT / rel
        if not note.exists():
            continue
        body, title, aliases = frontmatter_meta(note.read_text())
        write_passage(
            index, "notes", f"confirmed-{note.stem}", body,
            f"vault:{rel}",
            {"title": title or note.stem, "aliases": aliases,
             "confirmed_from_checklist": True},
        )


def checked_checklist_notes():
    """Returns the vault paths of the notes Claudio checked in the checklist note."""
    if not CHECKLIST.exists():
        return []
    checked = []
    for line in CHECKLIST.read_text().splitlines():
        match = re.match(r"- \[x\] \[\[([^\]]+)\]\]", line.strip(), re.I)
        if match:
            target = match.group(1)
            path = inv.VAULT / (target + ".md")
            if path.exists():
                checked.append(str(path.relative_to(inv.VAULT)))
    return checked


def collect_instructions(index):
    """Writes the global AGENTS.md, the only instruction file that trains."""
    text = inv.GLOBAL_AGENTS_MD.read_text()
    body, _, _ = frontmatter_meta(text)
    write_passage(
        index, "instructions", "global-agents-md", body,
        str(inv.GLOBAL_AGENTS_MD),
    )


def main():
    if PASSAGES.exists():
        for child in PASSAGES.iterdir():
            if child.is_dir():
                for file in child.glob("*"):
                    file.unlink()
    index = []
    collect_papers(index)
    collect_notes(index)
    collect_instructions(index)
    index_path = PASSAGES / "index.json"
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
    by_register = {}
    for entry in index:
        by_register[entry["register"]] = by_register.get(entry["register"], 0) + entry["raw_words"]
    print(f"{len(index)} passages written under corpus/passages/")
    for register, words in sorted(by_register.items()):
        print(f"  {register}: {words} raw words")


if __name__ == "__main__":
    sys.exit(main())
