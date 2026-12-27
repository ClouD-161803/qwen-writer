import atexit
import contextlib
import difflib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin/prose-lint"
WRITING_RULES = ROOT / "skills/writing/SKILL.md"
PAPERS_CARD = ROOT / "skills/writing/references/papers.md"

NAMES_DIR = tempfile.TemporaryDirectory()
atexit.register(NAMES_DIR.cleanup)
NAMES = Path(NAMES_DIR.name, "names")
NAMES.write_text("# fixture names\n\nold-name Py[Ff]oo\nold-name Foo Talk(?! Authors)\nperson ada\n"
                 "ticket ABC-\\d+\nthing acme-core\nthing AC\n", encoding="utf-8")
os.environ["PROSE_LINT_NAMES"] = str(NAMES)

FORTY_ONE = " ".join(["word"] * 40) + " end."
FORTY = " ".join(["word"] * 39) + " end."
FILLER = ("The integrator advances the state over one step and reports the error estimate. " * 40).strip()


def load():
    loader = importlib.machinery.SourceFileLoader("prose_lint", str(SCRIPT))
    spec = importlib.util.spec_from_loader("prose_lint", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


PL = load()


def lint(text, surface="note", path="t.md", disabled=()):
    kind, ext = PL.kind_of(path)
    doc = PL.build(path, text.split("\n"), surface, kind, ext)
    findings, _ = PL.check(doc, set(disabled))
    return [(f.rule, f.severity, f.line) for f in findings]


def ids(text, **kw):
    return [r for r, _, _ in lint(text, **kw)]


def stats(text, surface="note", path="t.md"):
    kind, ext = PL.kind_of(path)
    doc = PL.build(path, text.split("\n"), surface, kind, ext)
    return PL.check(doc, set())[1]


CODE = compile(SCRIPT.read_bytes(), str(SCRIPT), "exec")


def run(args, stdin="", env=None):
    """Run the script as a program in this process, since the start of an interpreter takes seconds on a busy machine."""
    out, err, code = io.StringIO(), io.StringIO(), 0
    with mock.patch.dict(os.environ, env or {}), mock.patch.object(sys, "argv", [str(SCRIPT)] + args), \
            mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin.encode("utf-8")), encoding="utf-8")), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            exec(CODE, {"__name__": "__main__", "__file__": str(SCRIPT)})
        except SystemExit as e:
            code = e.code or 0
    return code, out.getvalue(), err.getvalue()


def run_process(args, stdin):
    p = subprocess.run([sys.executable, str(SCRIPT)] + args, input=stdin, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def without_names(test):
    PL.configure({})
    test.addCleanup(PL.configure, PL.read_names(str(NAMES)))


class RuleTests(unittest.TestCase):
    def test_semicolon(self):
        self.assertIn("semicolon", ids("The build passes; the test fails."))
        self.assertNotIn("semicolon", ids("Run `a; b`, see $x;y$, keep &amp; as is, and read \"a; b\"."))
        self.assertIn("semicolon", ids("(https://arc.aiaa.org/doi/10.2514/3.5267; see Section VI)"))

    def test_em_dash(self):
        self.assertIn("em-dash", ids("It works \u2014 mostly."))
        self.assertNotIn("em-dash", ids("The Earth\u2013Moon system, pages 10\u201320, and `a \u2014 b`."))
        self.assertNotIn("em-dash", ids("Full report: [[Broucke tables \u2014 codex verification]]."))

    def test_em_dash_in_latex(self):
        self.assertIn("em-dash", ids("It works---mostly.", path="p.tex"))
        self.assertEqual(ids("Stall theory --- Claudio. The value $x$---which is small.", path="p.tex"),
                         ["em-dash", "em-dash"])
        self.assertEqual(ids("They vanish if the index $k_v = 2$ -- a pair on the circle.", path="p.tex"), ["dash-dodge"])
        self.assertNotIn("em-dash", ids("The Earth--Moon system, pages 10--20.", path="p.tex"))

    def test_dash_dodge(self):
        self.assertEqual(ids("It works -- mostly."), ["dash-dodge"])
        self.assertEqual(ids("It works \u2013 mostly."), ["dash-dodge"])
        self.assertEqual(ids("Pass the --surface flag, pages 10\u201320, and x-ray."), [])
        self.assertEqual(ids("| evaluations | 0.48 \u2013 0.77 |\n\nIt ran from Jun 27 \u2013 Sep 13."), [])
        self.assertEqual(ids("Run git diff a b -- src/ to see it."), [])

    def test_sentence_length_by_surface(self):
        self.assertEqual(lint(FORTY_ONE, surface="instruction"), [("sentence-length", "error", 1)])
        self.assertEqual(lint(FORTY_ONE, surface="note"), [("sentence-length", "warn", 1)])
        self.assertEqual(ids(FORTY, surface="chat"), [])

    def test_sentence_ends_inside_a_quotation(self):
        text = ("Ask him: \"" + " ".join(["word"] * 22) + "?\" " + " ".join(["Then"] + ["word"] * 22) + ".")
        self.assertNotIn("sentence-length", ids(text, surface="chat"))

    def test_lowercase_sentence_start_ends_a_sentence(self):
        text = " ".join(["word"] * 25) + ". each " + " ".join(["word"] * 25) + "."
        self.assertNotIn("sentence-length", ids(text, surface="chat"))

    def test_middle_dots_separate_items(self):
        cell = " \u00b7 ".join("item %d of the release with its own owner" % k for k in range(8))
        self.assertNotIn("sentence-length", ids("| 0.1.0 | %s |" % cell, surface="chat"))

    def test_sentence_length_respects_abbreviations(self):
        text = " ".join(["word"] * 25) + " e.g. " + " ".join(["word"] * 25) + "."
        self.assertIn("sentence-length", ids(text, surface="chat"))
        text = " ".join(["word"] * 25) + ". Then " + " ".join(["word"] * 25) + "."
        self.assertNotIn("sentence-length", ids(text, surface="chat"))

    def test_arrow(self):
        self.assertIn("arrow", ids("The state goes to the map -> the corrector."))
        self.assertNotIn("arrow", ids("Call `a -> b` and read $x \\to y$."))
        self.assertNotIn("arrow", ids("The size (from eom->state_dimension in variational mode) is fixed."))
        self.assertNotIn("arrow", ids("Write logic symbols (\u2200, \u2203, \u21d2) as words."))
        self.assertNotIn("arrow", ids("- f(2) \u2265 0 \u2192 \u03b2 \u2265 -2\u03b1 - 2"))
        self.assertEqual(ids("The 537 \u2190 538 stack needs the mEqOE \u2194 state conversions.",
                             disabled=("thing-subject",)), ["arrow", "arrow"])
        self.assertNotIn("arrow", ids("The symmetry maps (X, PX) -> (X, -PX), i.e. y -> -y."))
        self.assertIn("plus", ids("It keeps a non-owning pointer + keep_alive, not a clone."))
        self.assertNotIn("plus", ids("The update is ax + vy, and master+489 builds."))
        self.assertNotIn("arrow", ids("| DRO | $2.5 \\times 10^{-14}$ \u2192 $9.6 \\times 10^{-13}$ | 3 \u2192 4 |"))
        self.assertEqual(ids("Follow chain order A \u2192 B \u2192 C."), ["arrow", "arrow"])
        self.assertEqual(ids("The hierarchy is StabilityAnalysis -> PeriodicOrbit -> ThreeBodyPeriodicOrbit."),
                         ["arrow", "arrow"])
        self.assertNotIn("arrow", ids("The flip sends x \u2192 y in the plane."))

    def test_absence(self):
        self.assertIn("absence", ids("No Claude Code setting can raise it."))
        self.assertIn("absence", ids("The file holds no keys."))
        self.assertIn("absence", ids("Write no Unicode characters."))
        self.assertIn("absence", ids("No later step touches that file, and no test writes it."))
        self.assertNotIn("absence", ids("It is no longer needed, and a file with no frontmatter is read."))
        self.assertNotIn("absence", ids("It moved files only (no DC changes, only AC)."))
        self.assertIn("absence", ids("No test calls it, and no hook uses the file."))
        self.assertIn("absence", ids("No hook checks em dashes."))
        self.assertNotIn("absence", ids("Start the service (plain `run`, no `--standalone`) or check `mcp list`."))
        self.assertEqual(ids("It has no `failed_c` check at all, and the frames have no active exception and "
                             "call `std::terminate`.").count("absence"), 2)
        self.assertIn("absence", ids("It notes that no flag sets settled_at here."))
        self.assertNotIn("absence", ids("No EOM binding changes. It has a fix (no vtable changes)."))
        self.assertNotIn("absence", ids("It runs twice (no EOM call for both loops), and the seat lacks "
                                        "Dispatch (no computer use / Dispatch)."))

    def test_absence_any_finite_verb(self):
        self.assertEqual(lint("No test covers it.", disabled=("thing-subject",)), [("absence", "error", 1)])
        self.assertEqual(lint("No reviewer flagged the change, and no script validates `x`."),
                         [("absence", "error", 1), ("absence", "error", 1)])
        self.assertEqual(lint("There were no unit tests this week, no build logs either, and no merge "
                              "conflicts all day."), [])
        self.assertEqual(lint("No integration tests ran."), [])

    def test_intensifier(self):
        self.assertIn("intensifier", ids("This is exactly the case."))
        self.assertNotIn("intensifier", ids("The pieces are exactly solvable, and the energy is conserved "
                                            "exactly, since the step is symplectic exactly."))
        self.assertNotIn("intensifier", ids("Import exactly one module, keep four of six exactly, and copy "
                                            "it byte-exactly."))
        self.assertNotIn("intensifier", ids("An exactly planar orbit has $k_1 = l_1$ exactly, and it rounds to 1 exactly."))
        self.assertNotIn("intensifier", ids("The two steps agree exactly, the identity holds exactly, and the visit "
                                            "is active exactly when the test value is positive."))
        self.assertNotIn("intensifier", ids("The exactness of the bound holds, and \"exactly\" is a word."))
        self.assertIn("intensifier", ids("Leave your staged commit 1 exactly as it is."))

    def test_so_density(self):
        text = "It fails, so we stop. It passes, so we go. It hangs, so we wait. " + FILLER[:400]
        self.assertEqual(ids(text).count("so-density"), 3)
        text = "We pad it so that it fits, so far so good, and it fails, so we stop. " + FILLER[:400]
        self.assertNotIn("so-density", ids(text))

    def test_eg_ie_form(self):
        self.assertIn("eg-ie", ids("Use a short form (e.g., AC)."))
        self.assertIn("eg-ie", ids("Use a short form, ie the bare one."))
        self.assertNotIn("eg-ie", ids("Use a short form (e.g. AC), i.e. the bare one."))
        self.assertNotIn("eg-ie", ids("The drafts added 5 e.g. and 3 i.e., and no comma follows either."))
        self.assertNotIn("eg-ie", ids("It scores markers (because, since, i.e., hence, thus)."))
        self.assertNotIn("eg-ie", ids("It checks the form of e.g. and i.e., and the rate of both."))

    def test_eg_ie_rate(self):
        examples = FILLER + " It runs at odd hours, such as at night. Some tests, for example the slow ones, wait."
        self.assertIn("eg-ie-rate", ids(examples))
        self.assertNotIn("eg-ie-rate", ids(examples + " It runs (e.g. at night)."))
        self.assertNotIn("eg-ie-rate", ids(FILLER))
        status = "\n".join("| ticket %d | merged into the base branch after review |" % k for k in range(60))
        self.assertNotIn("eg-ie-rate", ids(status, surface="chat"))

    def test_that_pointer(self):
        self.assertIn("that-pointer", ids("ER3BP implements that interface too."))
        self.assertIn("that-pointer", ids("I fixed it in that example."))
        self.assertIn("that-pointer", ids("That file is a symlink."))
        self.assertNotIn("that-pointer", ids("It says that the file exists, and the file that holds the key works."))
        self.assertNotIn("that-pointer", ids("That works. That is, the test passes."))
        self.assertNotIn("that-pointer", ids("From this data, we can see that activity changes occur early."))
        self.assertNotIn("that-pointer", ids("Jacob added that EMTG switched, rather than that SNOPT can find one."))
        self.assertNotIn("that-pointer", ids("Apply the first map, then the second, in that order."))
        self.assertIn("that-pointer", ids("Set REF to a branch to read that branch's pins instead."))

    def test_bold_lead_in(self):
        self.assertIn("bold-lead-in", ids("**Label.** Some text after it."))
        self.assertIn("bold-lead-in", ids("- **Label**: some text after it."))
        self.assertNotIn("bold-lead-in", ids("**Never** run it twice."))
        self.assertNotIn("bold-lead-in", ids("**Warning.** It deletes the folder."))
        self.assertNotIn("bold-lead-in", ids("**A whole bold line.**"))

    def test_bold_in_chat(self):
        self.assertIn("bold-chat", ids("It is **not autogenerated** by the harness.", surface="chat"))
        self.assertNotIn("bold-chat", ids("**Warning:** this deletes the folder, and it **cannot be undone**.",
                                          surface="chat"))
        self.assertNotIn("bold-chat", ids("It is **not autogenerated** by the harness.", surface="note"))

    def test_those_pointer(self):
        self.assertIn("that-pointer", ids("Whether any of those commits survive is unclear."))
        self.assertNotIn("that-pointer", ids("Say which of those you want, and those who ran it agree."))

    def test_hard_wrap(self):
        para = ("The integrator advances the state over one step and then reports the\n"
                "error estimate of the step to the controller, which compares it against\n"
                "the tolerance and either accepts the step or shrinks it before a retry\n"
                "of the same step from the same state.")
        for surface in ("note", "instruction"):
            self.assertIn(("hard-wrap", "error", 1), lint(para, surface=surface))
        self.assertNotIn("hard-wrap", ids(para.replace("\n", " "), surface="note"))
        journal = "add a test\nfix the crash in the continuation corrector when the step fails\nmove demo\nbump pin"
        self.assertNotIn("hard-wrap", ids(journal, surface="note"))

    def test_british(self):
        self.assertEqual(ids("We normalise the colour of the centre.").count("british"), 3)
        self.assertIn("british", ids("The index is parenthesised here."))
        self.assertIn("british", ids("Pick one sequential colourmap per frame."))
        self.assertEqual(ids("Equal masses put it at the barycentre of the diagonalising frame.").count("british"), 2)
        self.assertNotIn("british", ids("He joined the European Research Opportunities Programme (EUROP)."))
        self.assertNotIn("british", ids("We normalize the color, advise, exercise, and move toward the center."))

    def test_word_lists_are_mentions(self):
        self.assertEqual(ids("The spelling changed from normalised, normalise, and normalisation to "
                             "the American forms."), [])
        self.assertEqual(ids("| exactly, precisely, crucially | delete the word |"), [])
        self.assertEqual(ids("We normalise it, and the colour stays.").count("british"), 2)

    def test_british_can_be_disabled(self):
        self.assertNotIn("british", ids("We normalise it.", disabled=("british",)))

    def test_non_hyphen(self):
        self.assertIn("non-hyphen", ids("The entries are non-zero."))
        self.assertNotIn("non-hyphen", ids("The non-Keplerian orbit has nonzero entries."))
        self.assertNotIn("non-hyphen", ids("The push is rejected as non-fast-forward, and a non-time-invariant "
                                           "system follows."))
        self.assertNotIn("non-hyphen", ids("1. Jayawardana, B. and Ohsawa, T. (2023). Semiexplicit symplectic "
                                           "integrators for non-separable Hamiltonian systems. "
                                           "https://doi.org/10.1090/mcom/3778"))

    def test_commit_article(self):
        self.assertIn("commit-article", ids("add the bicircular test case", surface="commit"))
        self.assertIn("commit-article", ids("ABC-188: add a BCR4BP binding", surface="commit"))
        self.assertNotIn("commit-article", ids("add BCR4BP python binding", surface="commit"))
        self.assertNotIn("commit-article", ids("move demo to the shared plot style in demo_output.py",
                                               surface="commit"))

    def test_commit_article_only_in_the_subject(self):
        self.assertNotIn("commit-article", ids("add BCR4BP binding\n\nAdd a test for it.", surface="commit"))

    def test_commit_subject_length(self):
        self.assertIn("sentence-length", ids(" ".join(["word"] * 45), surface="commit"))

    def test_thing_subject(self):
        hits = [
            "The setting refuses the write.",
            "Settings allow it.",
            "So neither option reuses anything.",
            "The plan wants it, and the handoff forbids it.",
            "The vault names the type each time.",
            "The class names the parameters a family can be continued in.",
            "The vault follows Keller for the term, and the note adds a caveat.",
            "The README says that the build takes an hour.",
            "The ticket needs a parent, and the branch gains a test.",
            "A skill that only names another does not reliably load it.",
            "The notation registry calls $\\mu$ the mass ratio.",
            "The registry calls `mu` the mass ratio.",
            "The edits go into the vault note `_inbox/writing-harvest.md` and apply later.",
            "Nine of those folders hold only clones, build directories, and logs.",
            "ac-02 landed on the ticket branch.",
            "This note holds what I learn from working through it.",
            "The pin is read only when a `-dev.cmake` file does not supply the paths.",
            "The script sits beside this file, and it encodes the build order.",
            "In the commit sequence the fix follows as the next commit.",
            "`_support/_tex/preamble.tex` holds the packages shared by every derivation.",
            "ABC-188 adds two interfaces.",
            "`AdaptiveRK` owns the loop.",
            "The cluster skill holds the procedure.",
            "ABC-541 keeps the question open.",
            "The output directory therefore belongs in the exclude list.",
            "The fetch of the example pages lands with the gallery.",
            "Post a block that holds one line per decision.",
            "The journal is in the vault, which holds the notes of this chain.",
            "The second build on the machine belongs to another set.",
            "Core rule 5 refers to this file.",
            "The earlier moves came from the corrector alone.",
            "Two logs stayed on the old Mac.",
            "A source was flipped back by a stash.",
            "The write is refused by the setting, and the test fails.",
        ]
        for s in hits:
            self.assertIn("thing-subject", ids(s), s)
        quiet = [
            "`forcing_period()` returns the period.",
            "The class returns the period and throws on a bad input.",
            "The script adds a line to the log.",
            "The script refuses otherwise and prints the exact command.",
            "A hook refuses long unmarked ones, and the classifier refuses them.",
            "Figure 3 shows the family, and the table shows the counts.",
            "The bound holds for every step.",
            "All three tests fail for the reported reason, and the build passes.",
            "Comments may cite their sources.",
            "I listed the files in the note, and you committed the fix.",
            "Keller names the point a simple fold.",
            "The agent holds the lock until the session ends.",
            "Keep the note short, and list the files the reader needs.",
            "The request is refused, and the values are listed in the table.",
            "The type is listed in the file, and the parameters are named by the class.",
            "The function calls are listed in the table.",
            "The branch names are listed in the table.",
            "The file names in the kit follow the step number.",
            "Review the hook trust prompt and the file permit list.",
            "The phases reuse the last ones supplied.",
            "Return the sections added or changed, and the file kept.",
            "A branch point is where the family turns back.",
            "I lifted them into the base as a commit followed by a separate generalization.",
        ]
        for s in quiet:
            self.assertNotIn("thing-subject", ids(s), s)

    def test_thing_subject_accepts_have_and_contain(self):
        for s in ("The branch has the try block.", "The README of the folder has the details.",
                  "188 has its own port.", "ABC-188 has its own port.",
                  "The first integral of the table has the factor sigma.",
                  "The setting had a default.", "The folders contain a copy.", "The file contained the key.",
                  "The module does not have a test.", "The files did not contain the key.",
                  "The class does not provide a Hessian.", "The settings do not provide a default.",
                  "The library did not provide a solver.", "It does not provide a Hessian."):
            self.assertNotIn("thing-subject", ids(s), s)
        for s in ("The documentation says that the step is fixed.", "A lambda needs a capture.",
                  "The branch has gained a test.", "The class provides a Hessian.",
                  "The setting does not supply a default."):
            self.assertIn("thing-subject", ids(s), s)

    def test_thing_possessive(self):
        for s in ("The agent placed 573's branch inside the template.", "ABC-541's tests pass.",
                  "AC's loop is fixed.", "acme-core's loop is fixed.", "The loop is `AdaptiveRK`'s.", "The paper's prose is plain."):
            self.assertIn("thing-possessive", ids(s), s)
        for s in ("Claudio's note is short.", "Keller's definition and Dykstra's algorithm agree.",
                  "It's done, and today's run passed in the 1990s style."):
            self.assertNotIn("thing-possessive", ids(s), s)

    def test_own_habit(self):
        twice = "Each family has its own curve. The loop is `AdaptiveRK`'s own."
        self.assertEqual(ids(twice).count("own-habit"), 2)
        self.assertNotIn("own-habit", ids("Each family has its own curve."), "a single use is not the habit")
        self.assertNotIn("own-habit", ids("It loads on its own. The paper has a tier of its own. Run your own checks."))
        self.assertNotIn("own-habit", ids("The owner of the loop is the step class. We own the result."))
        self.assertNotIn("own-habit", ids(twice, surface="instruction"), "tiers and skills are exempt")

    def test_display_colon(self):
        self.assertIn("display-colon", ids("The map gives:\n\n$$\nf(x) = 0\n$$"))
        self.assertIn("display-colon", ids("The map gives:\n\\begin{equation}\nf(x) = 0\n\\end{equation}",
                                           path="p.tex"))
        self.assertNotIn("display-colon", ids("The map gives\n\n$$\nf(x) = 0,\n$$"))

    def test_bare_symbol_opening_a_sentence(self):
        self.assertEqual(lint("$x$ is the state."), [("bare-symbol", "warn", 1)])
        self.assertNotIn("bare-symbol", ids("The state $x$ is given. `x` is a variable."))
        self.assertNotIn("bare-symbol", ids("| Masses | $m_1$ and $m_2$ |"))

    def test_bare_symbol_after_a_connective(self):
        for lead in ("because", "since", "if", "when", "with", "for", "at", "in"):
            self.assertEqual(ids("We stop %s $r = 0$ on this axis." % lead), ["bare-symbol"], lead)
        self.assertEqual(ids("Because $\\sigma_t$ is small, we stop. If \\(k < N\\), we go on.", path="p.tex"),
                         ["bare-symbol", "bare-symbol"])
        self.assertEqual(ids("Since the residual $r$ is zero, we stop at the pressure $p = 0$."), [])
        self.assertEqual(ids("We stop for `x = 0` and in [the note](a.md)."), [])
        self.assertEqual(ids("// We stop if $r = 0$ here.", surface="comment", path="a.cpp"), [])

    def test_bare_symbol_passes_definitions_numbers_and_compounds(self):
        self.assertEqual(ids("The loss is $L$, where $N$ is the degree, $k$ is the index, and $m_i$ are the "
                             "masses."), [])
        self.assertEqual(ids("We sample at $850\\,\\mathrm{hPa}$ with $64$ columns in $3 \\times 3$ blocks for "
                             "$10^{-3}$ of the cost.", path="p.tex"), [])
        self.assertEqual(ids("The fibers live in $n$-dimensional space, with $x$--axis crossings near the "
                             "$\\mathcal{L}_1$ point.", path="p.tex"), [])

    def test_vague_word(self):
        for word in ("floor", "gates", "fence", "arms", "anchored", "cap", "chunks", "spike", "band",
                     "slices", "dip"):
            self.assertEqual(lint("We report the %s of this run." % word), [("vague-word", "warn", 1)], word)
        self.assertEqual(ids("We sliced the field, and the error dipped."), ["vague-word", "vague-word"])
        self.assertEqual(ids("\\section{The Loss Floor}\nThe loss has a floor.", path="p.tex").count("vague-word"), 2)

    def test_vague_word_reads_park_and_lag_as_verbs_only(self):
        self.assertEqual(ids("We parked this question. Intensity forecasts still lag."), ["vague-word", "vague-word"])
        self.assertEqual(ids("The forecast lags behind the truth, and we will park it."),
                         ["vague-word", "vague-word"])
        self.assertEqual(ids("The time lag is three steps, the lag of the filter is small, and lags of two "
                             "steps are common."), [])
        self.assertEqual(ids("The spacecraft waits in a parking orbit beside the national park."), [])

    def test_vague_word_gap_needs_its_two_ends(self):
        self.assertEqual(ids("We close the gap."), ["vague-word"])
        self.assertEqual(ids("The gap between the training loss and the test loss grows."), [])
        self.assertEqual(ids("Between the two losses, the gap grows."), [])

    def test_vague_word_near_misses(self):
        self.assertEqual(ids("Do not write \"gap\" or \"band\" alone."), [])
        self.assertEqual(ids("Replace floor, gate, fence, and arm with the term of the field."), [])
        self.assertEqual(ids("Call `floor(x)`, write $\\lfloor x \\rfloor$, and filter the band-limited signal."), [])
        self.assertEqual(ids("An ARM processor runs it under the CAP theorem."), [])
        self.assertEqual(ids("The sets meet in \\cap{} and \\spike{3} shows it.", path="p.tex"), [])
        self.assertEqual(ids("The farmer, the armor, the capital, and the bandwidth are unrelated."), [])
        self.assertEqual(ids("Wrap it in a fenced `fish` block, or in a fenced code block."), [])
        self.assertEqual(ids("// We slice the vector into chunks.", surface="comment", path="a.cpp"), [])

    def test_banned_verb(self):
        for word in ("hold", "holds", "holding", "held", "draw", "draws", "drew", "drawn"):
            self.assertEqual(lint("We %s it there." % word), [("banned-verb", "error", 1)], word)
        banned = lambda text, **kw: [r for r in ids(text, **kw) if r == "banned-verb"]
        self.assertEqual(banned("The folder holds the scripts, and the page draws them."), ["banned-verb"] * 2)
        self.assertEqual(banned("Hold the round until all three conditions hold."), ["banned-verb"] * 2)
        self.assertEqual(banned("The runtime is drawing the orbit, and we keep drawing the frame."), ["banned-verb"] * 2)
        self.assertEqual(banned("// The cache holds the last frame.", surface="comment", path="a.cpp"), ["banned-verb"])

    def test_banned_verb_near_misses(self):
        banned = lambda text, **kw: [r for r in ids(text, **kw) if r == "banned-verb"]
        self.assertEqual(banned("Write \"contains\" for \"holds\", and set `status: held` in the note."), [])
        self.assertEqual(banned("The threshold of the household was withdrawn, with its drawbacks."), [])
        self.assertEqual(banned("We test on a held-out set, i.e. the hold-out split."), [])
        self.assertEqual(banned("Open the drawing in Excalidraw, and export both drawings."), [])
        self.assertEqual(banned("Call `draw(scene)`, and never write HOLD in capitals."), [])

    def test_old_name(self):
        named = lambda text: [r for r in ids(text) if r == "old-name"]
        self.assertEqual(named("We computed it with PyFoo and showed it with Pyfoo in Foo Talk."), ["old-name"] * 3)
        self.assertEqual(named("The deck is made with Foo Talk."), ["old-name"])
        self.assertEqual(named("We computed it with pyfoo, and showed it in foo.talk."), [])
        self.assertEqual(named("Write \"pyfoo\", not \"PyFoo\", and import `PyFoo` as before."), [])
        self.assertEqual(named("The copyright is of the Foo Talk Authors, and Foo is the backend."), [])

    def test_heading_case(self):
        self.assertEqual(lint("\\section{Problem Formulation}\\label{sec:p}\nWe state it.", path="p.tex",
                              surface="paper"), [("heading-case", "warn", 1)])
        self.assertEqual(ids("\\section{Problem formulation}\nWe state it.", path="p.tex", surface="paper"), [])
        self.assertEqual(ids("\\subsection{Results of the sixth sampling experiment}\nWe state them.",
                             path="p.tex", surface="paper"), ["heading-case"])
        self.assertEqual(ids("\\section*{Random Fourier Features, Spectral Bias, and Temporal Aliasing}\nText.",
                             path="p.tex", surface="paper"), ["heading-case"])
        self.assertEqual(ids("## Problem Formulation\n\nWe state it.", surface="paper"), ["heading-case"])
        self.assertEqual(ids("## Problem formulation\n\nWe state it.", surface="paper"), [])

    def test_textual_cite_after_of_or_after(self):
        for text in ("We trained the PINN of \\citet{lovelace1843notes} on the fields.",
                     "We propose a multiscale network, after \\citet{wang2021on}.",
                     "We kept the loss of~\\citeauthor{wang2021on} and the code of \\citealt{wang2021on}."):
            self.assertIn("textual-cite", ids(text, path="p.tex", surface="paper"), text)
        self.assertEqual(ids("We use the network of Wang et al. (2021) and the solver of Boyd and Vandenberghe "
                             "(2004a)."), ["textual-cite", "textual-cite"])

    def test_textual_cite_passes_authors_as_actors_and_parenthetical_citations(self):
        self.assertEqual(ids("\\citet{wang2021on} proposed a network in which each scale has an embedding. We "
                             "use a multiscale Fourier feature network \\citep{wang2021on}. Following "
                             "\\citet{eusebi2024realistic}, we neglect friction.", path="p.tex", surface="paper"), [])
        self.assertEqual(ids("Wang et al. (2021) proposed it, and the error of Eq. (3) is small."), [])
        self.assertEqual(ids("The authors of~\\cite{xu2020a} proposed it, as Table~2 of \\citet{xu2020a} and Section 3 "
                             "of Xu (2020) show.", path="p.tex", surface="paper"), [])
        self.assertEqual(ids("// the solver of Boyd (2004) is used here", surface="comment", path="a.cpp"), [])

    def test_heading_case_only_in_a_paper(self):
        self.assertEqual(ids("## Problem Formulation\n\nWe state it."), [])
        self.assertEqual(ids("## A heading of more than four words\n\nWe state it.", surface="instruction"), [])
        self.assertEqual(ids("> [!note] Problem Formulation\n> We state it.", surface="paper"), [])

    def test_heading_case_keeps_names_and_acronyms(self):
        for title in ("Fourier scales and aliasing", "Comparison with Newton's method", "The PINN loss",
                      "Stage 1: Zeroing the frequencies", "Acknowledgments", "ACME and CR3BP models"):
            self.assertEqual(ids("\\section{%s}\nWe state it." % title, path="p.tex", surface="paper"), [], title)
        self.assertEqual(ids("\\section{Tracks near Bermuda}\nThe storm passed Bermuda and the Earth--Moon line.\n"
                             "\\section{The Earth--Moon system}\nText.", path="p.tex", surface="paper"), [])


class BorderlineLabelTests(unittest.TestCase):
    def test_1_lone_em_dash_in_a_cell_is_a_hit_and_a_hyphen_is_the_fix(self):
        self.assertIn("em-dash", ids("| Elicitation | \u2014 | notify.sh |"))
        self.assertEqual(ids("| Elicitation | - | notify.sh |"), [])

    def test_2_semicolon_ending_a_list_item_is_exempt(self):
        self.assertNotIn("semicolon", ids("- which branches, tickets and blockers are involved;"))
        self.assertNotIn("semicolon", ids("1. the cases switched to a single SNOPT solve; and"))
        self.assertIn("semicolon", ids("- the build passes; the test fails."))
        self.assertIn("semicolon", ids("The paragraph ends on a semicolon;"))

    def test_3_arrows_in_a_menu_path_are_exempt(self):
        self.assertNotIn("arrow", ids("The token is created in Overleaf \u2192 Account Settings \u2192 Git integration."))
        self.assertNotIn("arrow", ids("Under Settings \u2192 Web viewer \u2192 **Clear web viewer data**, "
                                      "Cookies is ticked."))
        self.assertNotIn("arrow", ids("Turn the snippet on in Appearance \u2192 CSS snippets."))
        self.assertIn("arrow", ids("The settings file goes to the map -> the corrector."))
        self.assertEqual(ids("Follow chain order A \u2192 B \u2192 C."), ["arrow", "arrow"])

    def test_4_plus_and_arrow_in_a_table_cell_are_exempt(self):
        self.assertNotIn("plus", ids("| method | Lyapunov + STM | 9:2 NRHO |"))
        self.assertNotIn("arrow", ids("| D #7 | `ada/ABC-450b` -> `master` | superseded |"))
        self.assertNotIn("arrow", ids("| PD 8(7)13M, first 10 \u2192 last 10 | 3 |"))
        self.assertIn("plus", ids("It keeps a non-owning pointer + keep_alive, not a clone."))
        self.assertIn("arrow", ids("The state goes to the map -> the corrector."))

    def test_5_a_code_font_keyword_keeps_the_hyphen(self):
        self.assertNotIn("non-hyphen", ids("It has them as non-`const` virtuals."))
        self.assertIn("non-hyphen", ids("It has them as non-const virtuals."))
        self.assertIn("code font", PL.RULE["non-hyphen"][3])

    def test_6_exactly_as_necessary_and_sufficient_is_exempt(self):
        self.assertNotIn("intensifier", ids("They are exactly the conditions under which that block form is "
                                            "symplectic."))
        self.assertNotIn("intensifier", ids("These are exactly the cases for which the map is singular."))
        self.assertIn("intensifier", ids("The corrector gives exactly the kick Jacobian."))
        self.assertIn("intensifier", ids("This is exactly the case."))

    def test_7_a_program_may_refuse(self):
        self.assertNotIn("thing-subject", ids("The script refuses otherwise and prints the exact command."))
        self.assertIn("thing-subject", ids("The setting refuses the write."))

    def test_8_a_long_text_without_examples_is_not_flagged(self):
        self.assertNotIn("eg-ie-rate", ids(FILLER))
        self.assertIn("eg-ie-rate", ids(FILLER + " It runs at odd hours, such as at night. Some tests, for "
                                        "example the slow ones, wait."))

    def test_9_a_list_item_opening_with_a_symbol_is_a_hit(self):
        self.assertIn("bare-symbol", ids("- $L_2$ and $L_3$, the center manifold, a declared resonance."))
        self.assertNotIn("bare-symbol", ids("- The libration points $L_2$ and $L_3$, and a declared resonance."))

    def test_10_the_standard_phrasing_of_a_polynomial_is_exempt(self):
        self.assertNotIn("absence", ids("It has no constant term and no linear term."))
        self.assertNotIn("absence", ids("The expansion contains no quadratic terms."))
        self.assertIn("absence", ids("It has no effect on the linear term."))
        self.assertIn("absence", ids("The file has no term list."))


class ExemptionTests(unittest.TestCase):
    def test_fenced_code_and_frontmatter(self):
        text = "---\ntitle: a; b \u2014 c\n---\n\n```\nx = 1; y = 2 \u2014 z\n```\n\nPlain text."
        self.assertEqual(ids(text), [])

    def test_inline_code_math_url_and_quotes(self):
        text = ("Run `a; b` with the pair $x; y$ at https://example.com/a;b and keep \"a; b \u2014 c\" "
                "and \u201cno setting can\u201d as quoted.")
        self.assertEqual(ids(text), [])

    def test_plain_blockquote_is_a_quotation(self):
        self.assertEqual(ids("> He wrote this; with a semicolon."), [])

    def test_callout_body_is_prose(self):
        self.assertIn("semicolon", ids("> [!note] Title\n> The body has one; here."))

    def test_robot_banner_is_skipped(self):
        self.assertEqual(ids("> [!robot] \U0001F916 Written by an agent \u2014 banner \U0001F916"), [])

    def test_wikilink_alias_and_link_target(self):
        self.assertEqual(ids("See [[target;x|the note]] and [the docs](https://a.b/c;d)."), [])

    def test_unwrapped_lines_are_separate_units(self):
        lines = "\n".join("add item number %d to the list of things" % k for k in range(12))
        self.assertEqual(ids(lines, surface="instruction"), [])

    def test_hard_wrapped_paragraph_is_joined(self):
        words = ["alpha"] * 44
        text = "\n".join(" ".join(words[k:k + 11]) for k in range(0, 44, 11)) + "."
        self.assertIn("sentence-length", ids(text, surface="instruction"))


def design_note(body_words, cap=None):
    front = "---\ntype: plan\n" + ("cap: %d\n" % cap if cap else "") + "ai: note\n---\n"
    return (front + "> [!robot] \U0001F916 Written by an agent \U0001F916\n\n# A title of five words\n\n"
            + " ".join("word." if k % 10 == 9 else "word" for k in range(body_words)) + "\n")


class DesignNoteTests(unittest.TestCase):
    def lint_file(self, name, text, *args):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, name)
            path.write_text(text, encoding="utf-8")
            return run(list(args) + [str(path)])

    def test_body_over_the_cap_is_a_warning(self):
        code, out, _ = self.lint_file("ABC-1-design-note.md", design_note(201))
        self.assertEqual(code, 0)
        self.assertRegex(out, r"ABC-1-design-note\.md:1: warn: design notes \(design-note-cap\): "
                              r"201 words of body, above the cap of 200\. ")

    def test_frontmatter_banner_and_title_are_not_body(self):
        self.assertNotIn("design-note-cap", self.lint_file("x-design-note.md", design_note(200))[1])

    def test_cap_in_the_frontmatter_replaces_200(self):
        self.assertNotIn("design-note-cap", self.lint_file("x-design-note.md", design_note(300, cap=300))[1])
        self.assertIn("301 words of body, above the cap of 300",
                      self.lint_file("x-design-note.md", design_note(301, cap=300))[1])

    def test_only_design_notes_are_capped(self):
        self.assertNotIn("design-note-cap", self.lint_file("x-notes.md", design_note(500))[1])

    def test_a_diff_is_never_capped(self):
        added = design_note(300).rstrip("\n").split("\n")
        diff = ("diff --git a/x-design-note.md b/x-design-note.md\n--- /dev/null\n+++ b/x-design-note.md\n"
                "@@ -0,0 +1,%d @@\n" % len(added)) + "".join("+" + l + "\n" for l in added)
        self.assertNotIn("design-note-cap", run(["--diff", "-"], diff)[1])

    def test_json_and_disable(self):
        code, out, _ = self.lint_file("x-design-note.md", design_note(250), "--format", "json")
        self.assertEqual([(f["id"], f["rule"], f["severity"]) for f in json.loads(out)["findings"]],
                         [("design-note-cap", "design notes", "warn")])
        self.assertEqual(self.lint_file("x-design-note.md", design_note(250), "--disable", "design-note-cap")[1], "")

def meeting_note(body_words, cap=None, kind="meeting"):
    front = "---\n" + ("type: %s\n" % kind if kind else "") + ("cap: %d\n" % cap if cap else "") + "status: held\n---\n"
    return (front + "\n## Notes\n\n"
            + " ".join("word." if k % 10 == 9 else "word" for k in range(body_words - 2)) + "\n")


def whole_diff(path, before, after):
    a, b = before.split("\n"), after.split("\n")
    return "\n".join(difflib.unified_diff(a, b, "a/" + path, "b/" + path, n=max(len(a), len(b)), lineterm="")) + "\n"


class MeetingNoteTests(unittest.TestCase):
    CAP = getattr(PL, "MEETING_NOTE_CAP", None)
    PATH = "calendar/meetings/2026-01-05 Release with Ada.md"

    def lint_file(self, name, text, *args):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            return run(list(args) + [str(path)])

    def lint_write(self, before, after, path=PATH):
        return run(["--diff", "-"], whole_diff(path, before, after))

    def test_body_over_the_cap_is_a_warning_in_a_file(self):
        code, out, _ = self.lint_file("meetings/a.md", meeting_note(self.CAP + 1))
        self.assertEqual(code, 0)
        self.assertRegex(out, r"meetings/a\.md:1: warn: meeting notes \(meeting-note-cap\): "
                              r"%d words of body, above the cap of %d\. " % (self.CAP + 1, self.CAP))
        self.assertNotIn("meeting-note-cap", self.lint_file("meetings/a.md", meeting_note(self.CAP))[1])

    def test_cap_in_the_frontmatter_replaces_the_default(self):
        over = self.CAP + 100
        self.assertNotIn("meeting-note-cap", self.lint_file("meetings/a.md", meeting_note(over, cap=over))[1])
        self.assertIn("%d words of body, above the cap of %d" % (over + 1, over),
                      self.lint_file("meetings/a.md", meeting_note(over + 1, cap=over))[1])

    def test_only_meeting_notes_are_capped(self):
        long = self.CAP * 3
        self.assertNotIn("meeting-note-cap", self.lint_file("notes/a.md", meeting_note(long))[1])
        self.assertNotIn("meeting-note-cap",
                         self.lint_file("meetings/a (packet).md", meeting_note(long, kind="meeting-supplement"))[1])
        self.assertNotIn("meeting-note-cap", self.lint_file("meetings/a.md", meeting_note(long, kind=None))[1])
        self.assertIn("meeting-note-cap", self.lint_file("meetings/2026/a.md", meeting_note(long))[1])

    def test_a_new_note_over_the_cap_is_an_error_in_a_diff(self):
        code, out, _ = self.lint_write("", meeting_note(self.CAP + 1))
        self.assertEqual(code, 1)
        self.assertRegex(out, r"with Ada\.md:1: error: meeting notes \(meeting-note-cap\): "
                              r"%d words of body, above the cap of %d\. " % (self.CAP + 1, self.CAP))
        self.assertEqual(self.lint_write("", meeting_note(self.CAP))[:2], (0, ""))

    def test_a_note_may_not_grow_past_its_cap(self):
        before = meeting_note(self.CAP - 6)
        self.assertEqual(self.lint_write(before, before + "\n## Actions\n\n- Ada sends it.\n")[:2], (0, ""))
        code, out, _ = self.lint_write(before, before + "\n## Actions\n\n- Ada sends the release by Friday.\n")
        self.assertEqual(code, 1)
        line = len(before.split("\n")) + 1
        self.assertRegex(out, r"with Ada\.md:%d: error: meeting notes \(meeting-note-cap\): %d words of body, above "
                              r"the cap of %d\. Keep the decisions, the actions with an owner" % (line, self.CAP + 3, self.CAP))

    def test_a_note_over_its_cap_is_held_and_not_rewritten(self):
        old = meeting_note(self.CAP * 5)
        self.assertEqual(self.lint_write(old, old.replace("status: held", "status: done"))[:2], (0, ""))
        self.assertEqual(self.lint_write(old, old.replace("## Notes", "## Outcome"))[:2], (0, ""))
        self.assertEqual(self.lint_write(old, old.replace("word word word.", "word.", 1))[:2], (0, ""))
        code, out, _ = self.lint_write(old, old + "\n- Ada sends it.\n")
        self.assertEqual(code, 1)
        self.assertIn("(meeting-note-cap): %d words of body, above the cap of %d. %d before this change. Remove as many "
                      "words as you add" % (self.CAP * 5 + 4, self.CAP, self.CAP * 5), out)

    def test_a_granted_cap_and_a_supplement_pass_in_a_diff(self):
        over = self.CAP * 2
        self.assertEqual(self.lint_write("", meeting_note(over, cap=over))[:2], (0, ""))
        self.assertEqual(self.lint_write("", meeting_note(over, kind="meeting-supplement"))[:2], (0, ""))
        self.assertEqual(self.lint_write("", meeting_note(over), path="notes/a.md")[:2], (0, ""))
        appended = "\n".join(meeting_note(over).split("\n")[4:])
        self.assertEqual(self.lint_write("", appended)[:2], (0, ""))

    def test_a_diff_without_the_first_line_is_not_measured(self):
        added = ["---", "type: meeting", "---"] + ["word"] * (self.CAP + 50)
        head = "diff --git a/meetings/a.md b/meetings/a.md\n--- a/meetings/a.md\n+++ b/meetings/a.md\n"
        body = "".join("+" + l + "\n" for l in added)
        self.assertNotIn("meeting-note-cap", run(["--diff", "-"], head + "@@ -40,0 +41,%d @@\n" % len(added) + body)[1])
        self.assertIn("meeting-note-cap", run(["--diff", "-"], head + "@@ -0,0 +1,%d @@\n" % len(added) + body)[1])

    def test_a_diff_of_several_hunks_is_not_measured(self):
        lines = ["---", "status: upcoming", "a: 1", "b: 2", "cap: %d" % (self.CAP * 3), "c: 3", "d: 4", "type: meeting",
                 "---", "## Agenda", "", " ".join(["word"] * (self.CAP * 2))]
        before = "\n".join(lines)
        after = before.replace("status: upcoming", "status: done").replace("## Agenda", "## Agenda and outcome")
        diff = "\n".join(difflib.unified_diff(before.split("\n"), after.split("\n"), "a/meetings/a.md", "b/meetings/a.md",
                                             n=2, lineterm="")) + "\n"
        self.assertEqual((diff.count("\n@@ "), "cap:" in diff, "\n@@ -1," in diff), (2, False, True))
        self.assertEqual(run(["--diff", "-"], diff)[:2], (0, ""))

    def test_a_type_added_to_a_long_body_is_an_error(self):
        note = meeting_note(self.CAP * 2)
        body = "\n".join(note.split("\n")[4:])
        for before in (body, note.replace("type: meeting", "type: meeting-supplement"), note.replace("type: meeting\n", "")):
            code, out, _ = self.lint_write(before, note)
            self.assertEqual(code, 1, before[:40])
            self.assertIn("meeting-note-cap", out)
        self.assertIn("meeting-note-cap", self.lint_write("", note.replace("type: meeting", 'type: "meeting"'))[1])

    def test_a_task_box_is_one_word_ticked_or_open(self):
        old = meeting_note(self.CAP * 2) + "\n- [x] Ada sends it.\n"
        self.assertEqual(self.lint_write(old, old.replace("[x]", "[ ]"))[:2], (0, ""))
        self.assertEqual(self.lint_write(old.replace("[x]", "[ ]"), old)[:2], (0, ""))

    def test_the_cap_is_the_one_of_the_usage(self):
        self.assertIn("at most %d words of body" % self.CAP, PL.RULE["meeting-note-cap"][2])

    def test_json_and_disable(self):
        code, out, _ = self.lint_file("meetings/a.md", meeting_note(self.CAP + 50), "--format", "json")
        self.assertEqual([(f["id"], f["rule"], f["severity"]) for f in json.loads(out)["findings"]],
                         [("meeting-note-cap", "meeting notes", "warn")])
        self.assertEqual(self.lint_file("meetings/a.md", meeting_note(self.CAP + 50), "--disable", "meeting-note-cap")[1], "")
        diff = whole_diff(self.PATH, "", meeting_note(self.CAP + 50))
        self.assertEqual(run(["--diff", "--disable", "meeting-note-cap", "-"], diff)[:2], (0, ""))


class GrillRecordTests(unittest.TestCase):
    RECORD = "# grill-me: a record\n\nThe answer was verbatim; with a semicolon \u2014 and a dash.\n"

    def test_a_record_in_a_grills_folder_is_not_linted(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "grills").mkdir()
            Path(d, "grills", "ABC-1.md").write_text(self.RECORD, encoding="utf-8")
            Path(d, "note.md").write_text(self.RECORD, encoding="utf-8")
            self.assertEqual(run([str(Path(d, "grills", "ABC-1.md"))]), (0, "", ""))
            out = run([d])[1]
            self.assertIn("note.md", out)
            self.assertNotIn("grills", out)

    def test_a_diff_of_a_record_is_not_linted(self):
        diff = ("diff --git a/p/grills/ABC-1.md b/p/grills/ABC-1.md\n--- /dev/null\n+++ b/p/grills/ABC-1.md\n"
                "@@ -0,0 +1,3 @@\n") + "".join("+" + l + "\n" for l in self.RECORD.rstrip("\n").split("\n"))
        self.assertEqual(run(["--diff", "-"], diff)[:2], (0, ""))
        self.assertIn("semicolon", run(["--diff", "-"], diff.replace("grills", "notes"))[1])

    def test_a_folder_named_like_grills_is_linted(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "grills-old").mkdir()
            Path(d, "grills-old", "a.md").write_text(self.RECORD, encoding="utf-8")
            self.assertIn("semicolon", run([d])[1])


class CommentTests(unittest.TestCase):
    def test_cpp_line_and_block_comments(self):
        src = ("int x = 1; // the step fails; it retries\n"
               "/**\n * @brief Advances the state \u2014 once.\n * @param dt the step in s\n */\n")
        self.assertEqual(sorted(ids(src, surface="comment", path="a.cpp")), ["em-dash", "semicolon"])

    def test_cpp_code_strings_and_commented_code_are_skipped(self):
        src = ('const char* s = "// not a comment; really";\n'
               "// x = foo(y);\n"
               "//   for (int i = 0; i < n; ++i) {\n"
               "/* \\f$ a; b \\f$ is masked */\n")
        self.assertEqual(ids(src, surface="comment", path="a.hpp"), [])

    def test_commented_out_declarations_are_skipped(self):
        src = ("// double y, yl, yu, val, xy;\n"
               "//delete ptr_hfrac;\n"
               "// RK54 rk54_earth_orbit;\n"
               "// the matrix is passed by reference; size it first\n"
               "/*\n"
               "double fuel_mass = 700.0;    // (kg)\n"
               "x *= 1.05; // at some point we want more\n"
               "*/\n")
        self.assertEqual(ids(src, surface="comment", path="a.cpp"), ["semicolon"])

    def test_list_bullets_in_comments_start_items(self):
        src = "/**\n * The inputs are\n * - first the matrix\n * - then the vector\n */\n"
        self.assertEqual(ids(src, surface="comment", path="a.hpp"), [])
        self.assertEqual(ids("// the step fails - it retries\n", surface="comment", path="a.cpp"),
                         ["dash-dodge"])

    def test_minus_in_ascii_math_is_not_a_dash(self):
        src = ("// the momenta follow dpx/dt = ax - vy and dpy/dt = ay + vx\n"
               "// with theta_S = pi - omega_S t, and the error of inf - inf\n")
        self.assertEqual(ids(src, surface="comment", path="a.cpp"), [])

    def test_cuda_sources_are_read_as_code(self):
        self.assertEqual(PL.kind_of("/x/src/kernel.cu"), ("source", ".cu"))
        self.assertEqual(ids("int x = 1; // the step fails; it retries\n", surface="comment",
                             path="k.cuh"), ["semicolon"])

    def test_doxygen_formula_block_is_skipped(self):
        src = "/**\n * The map is\n * \\f[\n *   a; b \u2014 c\n * \\f]\n */\n"
        self.assertEqual(ids(src, surface="comment", path="a.h"), [])

    def test_lowercase_continuation_ends_a_comment_sentence(self):
        src = "// " + " ".join(["word"] * 25) + ". " + " ".join(["word"] * 25) + "\n"
        self.assertEqual(ids(src, surface="comment", path="a.cpp"), [])

    def test_doxygen_tag_starts_a_sentence(self):
        src = "/**\n * " + " ".join(["word"] * 38) + ". @copyright (c) 2018-2026 CU Aerospace, L.L.C.\n */\n"
        self.assertEqual(ids(src, surface="comment", path="a.cpp"), [])

    def test_python_comments_and_docstrings(self):
        src = ('"""Module docstring; with a semicolon."""\n'
               "x = '# not a comment; here'\n"
               "def f():\n"
               "    '''Returns the colour.'''\n"
               "    return 1  # the step fails; it retries\n")
        found = ids(src, surface="comment", path="a.py")
        self.assertEqual(found.count("semicolon"), 2)
        self.assertIn("british", found)

    def test_pybind_docstring_is_prose(self):
        src = ('m.def("f", &f, R"pbdoc(\n'
               '    Advances the state; once.\n'
               ')pbdoc");\n'
               'auto s = R"(a; b — c)";\n')
        self.assertEqual(ids(src, surface="comment", path="a_api.hpp"), ["semicolon"])

    def test_rest_math_and_literal_blocks_are_skipped(self):
        src = ('def f():\n'
               '    """The map is\n\n'
               '    .. math::\n\n'
               '        a; b — c\n\n'
               '    Run it as::\n\n'
               '        x = 1; y = 2\n\n'
               '    The step fails; it retries.\n'
               '    """\n')
        self.assertEqual(ids(src, surface="comment", path="a.py"), ["semicolon"])

    def test_shell_hash_inside_a_word_is_code(self):
        src = 'n=${#items[@]}; echo "$#"  # count the items; then stop\n'
        self.assertEqual(ids(src, surface="comment", path="a.sh"), ["semicolon"])

    def test_comment_line_counts(self):
        src = "// one line; here\nint x;\n// and a long one " + "x" * 120 + "\n"
        row = stats(src, surface="comment", path="a.cpp")
        self.assertEqual((row["comment_lines"], row["semicolon_lines"], row["long_lines"]), (2, 1, 1))


class ModeTests(unittest.TestCase):
    def test_surface_inference(self):
        self.assertEqual(PL.infer_surface("/x/src/a.cpp"), "comment")
        self.assertEqual(PL.infer_surface("/x/AGENTS.md"), "instruction")
        self.assertEqual(PL.infer_surface("/x/config/skills/writing/references/chat.md"), "instruction")
        self.assertEqual(PL.infer_surface("/vault/atlas/note.md"), "note")
        self.assertEqual(PL.infer_surface("/x/paper.tex"), "paper")

    def test_stdin_is_chat_and_exit_codes(self):
        code, out, err = run_process(["-"], "The build passes; the test fails.\n")
        self.assertEqual((code, out, err), run(["-"], "The build passes; the test fails.\n"))
        self.assertEqual(code, 1)
        self.assertRegex(out, r'^<stdin>:1: error: rule 10 \(semicolon\) ".*": ')
        self.assertEqual(run(["-"], "The build passes.\n")[0], 0)
        self.assertEqual(run(["--surface", "poem", "-"], "x\n")[0], 2)
        self.assertEqual(run(["--disable", "semicolon", "-"], "a b; c d\n")[0], 0)

    def test_diff_checks_added_lines_only(self):
        diff = ("diff --git a/a.cpp b/a.cpp\n--- a/a.cpp\n+++ a/a.cpp\n@@ -1,3 +1,4 @@\n"
                " // old comment; kept\n-// removed; line\n+// new comment; added\n+// second added line\n"
                " int x = 1;\n")
        code, out, _ = run(["--diff", "-"], diff)
        self.assertEqual(out.count("semicolon"), 1)
        self.assertIn("a.cpp:2:", out)
        code, out, _ = run(["--diff", "--total", "--format", "json", "-"], diff)
        total = json.loads(out)["total"]
        self.assertEqual((total["comment_lines"], total["semicolon_lines"]), (2, 1))

    def test_diff_keeps_block_comment_state_from_context(self):
        diff = ("diff --git a/b.hpp b/b.hpp\n--- a/b.hpp\n+++ a/b.hpp\n@@ -1,2 +1,3 @@\n"
                " /**\n+ * an added line; in a block\n  */\n")
        self.assertIn("semicolon", run(["--diff", "-"], diff)[1])

    def test_total_row_in_json(self):
        code, out, _ = run(["--surface", "commit", "--total", "--format", "json", "-"], "fix a crash\n")
        total = json.loads(out)["total"]
        self.assertEqual((total["documents"], total["subject_article"], total["docs_commit-article"]), (1, 1, 1))

    def test_latex_environment_names_are_not_words(self):
        row = stats("A short claim holds here.\n\\begin{proof}\nIt follows from the i.i.d. draws.\n"
                    "\\end{proof}\n", path="p.tex")
        self.assertEqual((row["words"], row["sentences"]), (11, 2))

    def test_stats_columns(self):
        row = stats("A first sentence here. A second one; with a semicolon and a long tail of words.\n\n"
                    "- an item\n- another item\n")
        self.assertEqual((row["sentences"], row["semicolons"], row["list_items"], row["units"]), (4, 1, 2, 3))
        self.assertEqual(row["sent_max"], 12)

    def test_directory_walk(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.md").write_text("One; two.\n")
            Path(d, "b.cpp").write_text("// three; four\n")
            Path(d, "build").mkdir()
            Path(d, "build", "c.md").write_text("Five; six.\n")
            out = run([d])[1]
            self.assertEqual(out.count("semicolon"), 2)


class NamesTests(unittest.TestCase):
    def test_without_names_the_patterns_keep_only_their_generic_parts(self):
        without_names(self)
        self.assertEqual(ids("We computed it with PyFoo in Foo Talk."), [])
        self.assertIsNone(PL.OLD_NAME)
        for s in ("ABC-541's tests pass.", "acme-core's loop is fixed.", "AC's loop is fixed."):
            self.assertNotIn("thing-possessive", ids(s), s)
        self.assertNotIn("thing-subject", ids("ABC-541 keeps the question open."))
        self.assertIn("thing-subject", ids("Ada landed on the ticket branch."))
        self.assertIn("thing-possessive", ids("The agent placed 573's branch inside the template."))
        self.assertIn("thing-subject", ids("The branch 573 keeps the question open."))

    def test_each_kind_of_name(self):
        self.assertEqual(ids("It runs in PyFoo."), ["old-name"])
        self.assertEqual(ids("Ada landed on the ticket branch."), [])
        self.assertIn("thing-subject", ids("ABC-541 keeps the question open."))
        self.assertIn("thing-possessive", ids("ABC-541's tests pass."))
        self.assertIn("thing-possessive", ids("acme-core's loop is fixed."))
        self.assertNotIn("thing-possessive", ids("acme-cores's loop is fixed."))

    def test_names_file_ignores_comments_and_blank_lines(self):
        names = PL.read_names(str(NAMES))
        self.assertEqual(names["old-name"], ["Py[Ff]oo", "Foo Talk(?! Authors)"])
        self.assertEqual((names["person"], names["ticket"], names["thing"]), (["ada"], ["ABC-\\d+"], ["acme-core", "AC"]))
        self.assertEqual(PL.read_names(None), {k: [] for k in PL.NAME_KINDS})

    def test_names_option_and_variable(self):
        bar, foo = "We use Bar.\n", "We use PyFoo.\n"
        with tempfile.TemporaryDirectory() as d:
            other = Path(d, "names")
            other.write_text("old-name Bar\n", encoding="utf-8")
            self.assertEqual((run(["-"], bar)[0], run(["-"], foo)[0]), (0, 1))
            option = ["--names", str(other), "-"]
            self.assertEqual((run(option, bar)[0], run(option, foo)[0]), (1, 0))
            env = {"PROSE_LINT_NAMES": str(other)}
            self.assertEqual((run(["-"], bar, env=env)[0], run(["-"], foo, env=env)[0]), (1, 0))
            env = {"PROSE_LINT_NAMES": "", "HOME": d}
            self.assertEqual((run(["-"], bar, env=env)[0], run(["-"], foo, env=env)[0]), (0, 0))

    def test_default_names_file_in_the_home_directory(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, ".config", "prose-lint").mkdir(parents=True)
            Path(d, ".config", "prose-lint", "names").write_text("old-name Bar\n", encoding="utf-8")
            code, out, _ = run(["-"], "We use Bar.\n", env={"PROSE_LINT_NAMES": "", "HOME": d})
            self.assertEqual(code, 1)
            self.assertIn("old-name", out)

    def test_bad_names_file_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d, "names")
            bad.write_text("# fixture\nperson ada\nproject acme\n", encoding="utf-8")
            code, _, err = run(["--names", str(bad), "-"], "Text.\n")
            self.assertEqual(code, 2)
            self.assertIn("%s:3:" % bad, err)
            code, _, err = run(["-"], "Text.\n", env={"PROSE_LINT_NAMES": str(bad)})
            self.assertEqual(code, 2)
            self.assertIn("%s:3:" % bad, err)
            missing = str(Path(d, "missing"))
            self.assertEqual(run(["--names", missing, "-"], "Text.\n")[0], 2)
            code, _, err = run(["-"], "Text.\n", env={"PROSE_LINT_NAMES": missing})
            self.assertEqual(code, 2)
            self.assertIn("no such names file", err)
            with self.assertRaises(ValueError):
                PL.read_names(str(bad))


class RuleNumberTests(unittest.TestCase):
    def test_rule_numbers_match_the_writing_rules(self):
        text = WRITING_RULES.read_text(encoding="utf-8")
        rules = dict((int(m.group(1)), m.group(2)) for m in re.finditer(r"^(\d+)\. (.*)$", text, re.M))
        rules[PL.PAPERS] = PAPERS_CARD.read_text(encoding="utf-8")
        rules[PL.DESIGN] = rules[PL.MEETING] = PL.USAGE
        wrong = [(rid, n, phrase) for rid, n, phrase, _ in PL.RULES if phrase not in rules.get(n, "")]
        self.assertEqual(wrong, [], "rule numbers to update in bin/prose-lint")

    def test_a_finding_names_its_rule_or_its_card(self):
        code, out, _ = run(["--surface", "paper", "-"], "## Problem Formulation\n\nIf $r = 0$, we stop.\n")
        self.assertEqual(code, 0)
        self.assertIn("<stdin>:1: warn: papers card (heading-case)", out)
        self.assertIn("<stdin>:3: warn: rule 16 (bare-symbol)", out)
        code, out, _ = run(["--surface", "paper", "--format", "json", "-"], "## Problem Formulation\n")
        self.assertEqual([(f["id"], f["rule"]) for f in json.loads(out)["findings"]],
                         [("heading-case", "papers card")])
        self.assertIn("papers card  heading-case", run(["--rules"])[1])
        self.assertIn("--names FILE", run(["--help"])[1])
        self.assertIn("heading-case", run(["--surface", "paper", "--format", "tsv", "-"], "## Problem Formulation\n")[1])


if __name__ == "__main__":
    unittest.main()
