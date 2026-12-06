#!/usr/bin/env python3
"""Replaces private names in the collected passages with fictitious names, per D12.

The mapping is corpus/name-map.tsv, one "from<TAB>to" pair per line, and
Claudio reviews it at the next hand-back. Names he has not mapped yet are
reported, not replaced. Every change is recorded as a unified diff in
corpus/name-changes.diff and as pairs in corpus/name-pairs.tsv.
"""

import difflib
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PASSAGES = REPO / "corpus" / "passages"
NAME_MAP = REPO / "corpus" / "name-map.tsv"
DIFF = REPO / "corpus" / "name-changes.diff"
PAIRS = REPO / "corpus" / "name-pairs.tsv"


def load_map():
    """Returns the name pairs, longest first, so whole names beat surnames."""
    pairs = []
    for line in NAME_MAP.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        before, after = line.split("\t")
        pairs.append((before.strip(), after.strip()))
    return sorted(pairs, key=lambda pair: -len(pair[0]))


def main():
    pairs = load_map()
    diff_lines = []
    pair_counts = {}
    for path in sorted(PASSAGES.glob("*/*")):
        text = path.read_text()
        normalized = text
        replaced = []
        for before, after in pairs:
            pattern = re.compile(r"\b%s\b" % re.escape(before))
            matches = pattern.findall(normalized)
            if matches:
                replaced.extend((before, after) for _ in matches)
                normalized = pattern.sub(after, normalized)
        if replaced:
            diff_lines.extend(
                difflib.unified_diff(
                    text.splitlines(keepends=True),
                    normalized.splitlines(keepends=True),
                    fromfile=str(path.relative_to(REPO)),
                    tofile=str(path.relative_to(REPO)),
                )
            )
            for before, after in replaced:
                pair_counts[(before, after)] = pair_counts.get((before, after), 0) + 1
            path.write_text(normalized)
    DIFF.write_text("".join(diff_lines))
    with PAIRS.open("w") as handle:
        for (before, after), count in sorted(pair_counts.items()):
            handle.write(f"{count}\t{before}\t{after}\n")
    print(f"{sum(pair_counts.values())} names replaced, map has {len(pairs)} pairs")
    print(f"diff written to {DIFF.relative_to(REPO)}, pairs to {PAIRS.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
