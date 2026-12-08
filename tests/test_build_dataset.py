"""Tests of the symbol edits that bin/build_dataset.py applies to the paper targets."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import build_dataset as bd

ORIGINAL = "If $p$ decreases, we stop.\n\nThe bound holds.\n\n  Because $r = 0$, the step is exact."
EDITED = (
    "If the pressure $p$ decreases, we stop.\n\nThe bound holds.\n\n"
    "  Since the residual $r$ is zero, the step is exact."
)


class SymbolEditsTest(unittest.TestCase):
    def test_a_passage_takes_the_edited_text_of_each_of_its_paragraphs(self):
        edits = bd.paragraph_edits(ORIGINAL, EDITED)
        passages = bd.passages_of(ORIGINAL, min_words=1)
        self.assertEqual([bd.edited(p, edits) for p in passages], [EDITED.strip()])

    def test_a_passage_without_edits_is_returned_unchanged(self):
        self.assertEqual(bd.edited("Some text.", {}), "Some text.")

    def test_an_edit_that_merges_or_splits_paragraphs_is_refused(self):
        with self.assertRaises(ValueError):
            bd.paragraph_edits(ORIGINAL, EDITED.replace("\n\nThe bound", " The bound"))


if __name__ == "__main__":
    unittest.main()
