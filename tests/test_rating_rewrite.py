"""Tests of the paragraph selection and the copy measure of bin/rating_rewrite.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import rating_rewrite as rr

LONG = " ".join(["word"] * 45)


class ParagraphsTest(unittest.TestCase):
    def test_keeps_prose_and_drops_markup_and_short_lines(self):
        tex = "\n".join(
            [
                "\\section{Problem Formulation}\\label{sec:problem}",
                "",
                f"We study {LONG}.",
                "  \\caption{" + LONG + "}",
                "% " + LONG,
                "A short line.",
                f"where $x$ is {LONG}.",
            ]
        )
        self.assertEqual(rr.paragraphs_of(tex), [f"We study {LONG}.", f"where $x$ is {LONG}."])


class CopyTest(unittest.TestCase):
    def test_a_draft_returned_word_for_word_is_a_copy(self):
        draft = f"Intensity forecasts still lag. {LONG}"
        self.assertEqual(rr.similarity(draft, draft), 1.0)
        self.assertTrue(rr.is_copy(draft, draft.replace("lag", "underperform")))

    def test_a_rewritten_draft_is_not_a_copy(self):
        draft = "Intensity forecasts still lag during rapid intensification of the storm."
        rewrite = "During rapid intensification, forecasters still predict the intensity of a storm poorly."
        self.assertFalse(rr.is_copy(draft, rewrite))


if __name__ == "__main__":
    unittest.main()
