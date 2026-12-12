#!/usr/bin/env python3
"""Word inventory of the qwen-writer corpus for the Phase 1 register report.

The inventory counts the verified words per register, prints the per-note
checklist of the vault sets Claudio has not confirmed, and lists the
candidate private names for the fictitious-name mapping of the grill record
(decision D12 of 2026-12-05). The sources are the vault, the dotfiles
checkout, and the two paper checkouts, and nothing is written outside the
gitignored corpus/ directory of this repository.

A raw word is any whitespace-separated token of the note body, with the YAML
frontmatter stripped. A prose word is measured by prose-lint, which counts
the running text only and skips code, math, and markup.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

VAULT = Path("/Users/claudiovestini/vault")
DOTFILES = Path("/Users/claudiovestini/git/dotfiles")
REPO = Path(__file__).resolve().parent.parent
CORPUS = REPO / "corpus" / "inventory"
PROSE_LINT = Path(__file__).resolve().parent / "prose-lint"

TYCHO_PROPOSAL = Path("/Users/claudiovestini/git/tycho/report/proposal.tex")
DYKSTRA_SECTIONS = Path(
    "/Users/claudiovestini/git/dykstra/materials/preprint-version/"
    "67115023c77809a3dba049d2/Latex/Current Version/Sections"
)
# the only preprint passages Idris Kempf wrote, per references/voice-corpus.md of
# the writing skill. each pair is the file and the line the passage starts at
KEMPF_PASSAGES = [
    ("2-Dykstra Background.tex", 48),
    ("1-Introduction.tex", 18),
    ("4-Numerical Example.tex", 138),
]
# the sections of the MAE 541 paper that are Claudio's alone, per
# references/voice-corpus.md: three whole sections and the appendix up to
# line 568, with the section of Jack Schwartz after it excluded. each tuple
# is the file, its first line, and its last line, with None for the end
MAE541_SECTIONS = Path.home() / "Software/Projects/cr3bp-periodic-orbits/sections"
MAE541_HIS = [
    ("Cr3bp.tex", 1, None),
    ("EquilibriumPoints.tex", 1, None),
    ("InvariantManifolds.tex", 1, None),
    ("Appendix.tex", 2, 568),
]
MAE546_MAIN = Path.home() / "Software/Projects/conformal-certificates/main.tex"

ANCHOR_COMMIT = "40aa98a"
ANCHOR_DIR = "02-concepts"
# pasted chatbot output per references/voice-corpus.md, never voice evidence
WEDGE_NOTE = 'exterior product (or "wedge product").md'
# references/voice-corpus.md names 22 imported notes but lists none, while
# exemplars/concept-notes.md puts the nonempty notes at 5 to 193 body words.
# at the anchor commit, 34 notes are at or above this threshold. their total
# matches the about 2,200 anchor words of the grill record, hence the
# threshold defines the anchor set and the count of 22 is a discrepancy
ANCHOR_MIN_WORDS = 5
CONFIRMED_SINCE = "2026-09-26"
CHECKLIST_FROM = "2026-08-18"
CHECKLIST_TO = "2026-09-25"
IMPORT_DAY = "2026-08-17"
# the anchor note was renamed after the anchor commit, and the renamed copy
# stays excluded as well, for the same reason as WEDGE_NOTE
WEDGE_NOTE_TODAY = "exterior product (or wedge product).md"
GLOBAL_AGENTS_MD = DOTFILES / "instructions" / "global" / "AGENTS.md"


def git(repo, *args):
    """Runs one git command in the repo and returns its stdout."""
    result = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    )
    return result.stdout


def strip_frontmatter(text):
    """Returns the text without its YAML frontmatter, when it has one."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def raw_words(text):
    """Returns the number of whitespace-separated tokens of the body."""
    return len(strip_frontmatter(text).split())


def is_unmarked(text):
    """Returns True when a vault note is free of the ai marker and of robot callouts."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        frontmatter = text[4 : end if end != -1 else len(text)]
        if re.search(r"^ai:\s*\S", frontmatter, re.M):
            return False
    return "[!robot]" not in text


def prose_words(paths):
    """Returns the prose word count of the paths, as measured by prose-lint."""
    if not paths:
        return 0
    result = subprocess.run(
        [str(PROSE_LINT), "--total", "--format", "tsv", *[str(p) for p in paths]],
        capture_output=True,
        text=True,
    )
    row = result.stdout.strip().splitlines()[-1].split("\t")
    return int(row[2])


def prose_words_of_texts(texts, slug):
    """Returns the prose word count of texts held in git, not on disk.

    The texts are written under corpus/inventory/<slug>/ first, because
    prose-lint reads files only.
    """
    outdir = CORPUS / slug
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    paths = []
    for i, (name, text) in enumerate(texts):
        path = outdir / f"{i:03d} {name}"
        path.write_text(text)
        paths.append(path)
    return prose_words(paths)


def first_commit_date(path):
    """Returns the date the vault file was first committed, as YYYY-MM-DD.

    The return value is None for a file that was never committed.
    """
    log = git(
        VAULT,
        "log",
        "--follow",
        "--diff-filter=A",
        "--format=%as",
        "--",
        path,
    )
    dates = log.strip().splitlines()
    return dates[-1] if dates else None


def anchor_note_names():
    """Returns the nonempty concept note names at the anchor commit, minus the wedge note.

    A note counts as nonempty from ANCHOR_MIN_WORDS body words up, which is
    the range of exemplars/concept-notes.md.
    """
    listing = git(
        VAULT, "-c", "core.quotepath=off", "ls-tree", "-r", "-z", "--name-only",
        ANCHOR_COMMIT, "--", ANCHOR_DIR,
    )
    names = []
    for raw in listing.split("\0"):
        if not raw.endswith(".md"):
            continue
        text = git(VAULT, "show", f"{ANCHOR_COMMIT}:{raw}")
        if raw == f"{ANCHOR_DIR}/{WEDGE_NOTE}":
            continue
        if len(strip_frontmatter(text).split()) >= ANCHOR_MIN_WORDS:
            names.append(Path(raw).name)
    return names


def kempf_stripped_sections():
    """Returns the preprint sections as text, with the Kempf passages removed.

    A passage is the line that references/voice-corpus.md names, together
    with the comment lines around it. Prose lines around the named line
    stay, because they belong to the displays of the same paragraph.
    """
    texts = []
    for section in sorted(DYKSTRA_SECTIONS.glob("*.tex")):
        lines = section.read_text().splitlines(keepends=True)
        drop = set()
        for filename, lineno in KEMPF_PASSAGES:
            if section.name != filename:
                continue
            drop.add(lineno - 1)
            i = lineno - 1
            while i > 0 and lines[i - 1].lstrip().startswith("%"):
                drop.add(i - 1)
                i -= 1
            i = lineno - 1
            while i < len(lines) - 1 and lines[i + 1].lstrip().startswith("%"):
                drop.add(i + 1)
                i += 1
        text = "".join(line for i, line in enumerate(lines) if i not in drop)
        texts.append((section.name, text))
    return texts


def mae541_texts():
    """Returns the MAE 541 sections that are Claudio's alone, as texts.

    The line ranges come from references/voice-corpus.md.
    """
    texts = []
    for name, first, last in MAE541_HIS:
        lines = (MAE541_SECTIONS / name).read_text().splitlines(keepends=True)
        text = "".join(lines[first - 1 : last])
        texts.append((name, text))
    return texts


NAME_STOP = set(
    (
        "January February March April May June July August September October November December "
        "Monday Tuesday Wednesday Thursday Friday Saturday Sunday "
        "Earth Moon Sun Mars Mercury Venus Jupiter Saturn Titan Europa Luna "
        "Princeton Texas California Italy Germany England Britain Europe America "
        "DyLAN Qwen Ollama Della Github GitHub Bitbucket Jira Confluence Slack Python Conda "
        "Pip Cmake Sphinx Doxygen Markdown Latex LaTeX Obsidian Git Overleaf Keychain Apple "
        "Microsoft Windows Linux Unix Darwin Fish Zsh Bash Tmux Homebrew Xcode Claude Codex "
        "OpenAI Anthropic Google Nvidia CUDA MPI Slurm Docker Mathematica Matlab Julia Rust "
        "Antigravity Rex T3 YOLO "
        "CR3BP BCR4BP ER3BP PCR3BP NRHO STM DRO ADMM DLS HTML SRKN BCR "
        "Lyapunov Lagrange Hamilton Hamiltonian Jacobi Kepler Newton Euler Cauchy Runge Kutta "
        "Broucke Henon Poincare Arnold Tisserand Gauss Taylor Fourier Chebyshev Banach Hilbert "
        "Riemann Lebesgue Haar Krylov Schur Wilkinson Moore Penrose Fibonacci Laplace "
        "Dykstra Boyle Floquet Weyl Brahe "
        "Invariant Manifolds Quasi-Bicircular Linearized Approximation "
        "It Thus One To A An Let Consider Recall Define Both Each Every Some Any All No Not "
        "Only Also Finally First Second Third Where Hence Therefore Mathematical Lie Poisson "
        "Jacobian DU MU TU SU NU RKN SRKN MAP AC DC ODE PDE FFT API CLI GUI IDE CPU GPU RAM "
        "SSD USB PDF CSV JSON YAML XML SQL "
        "Figure Table Section Appendix The This That These Those There Then In On At We I "
        "With Without If When While Since Although Because Before After During By For Against "
        "Methods Methodology Version Current Problem Problems Theory Theories Note Notes "
        "Practical Design Mission Space Introduction Conclusion Algorithm Example Examples "
        "Results Proof Chapter Case Stalling Forwarding Fast Model Dynamically Automated "
        "Multibody Trajectory Optimization Nonlinear Oscillations Analysis Theorem Definition "
        "Perspective Guidelines Patterns Language Compiler Collection Markup Interactive "
        "Visualization Toolkit Modern Modified Orbit Orbits Capacity Solar System Systems "
        "State Team Members Technicalities Writing Alternating Direction Center Manifold "
        "Dynamics Euclidean First Integrals Core Additional Old Notation Code Config Draft "
        "Preprint Fenchel Dual Final Project Proposal Typed Celestial Observer Quasi "
        "Bicircular Numerical "
    ).split()
)


def candidate_names(texts):
    """Returns the capitalized name candidates found in the texts, most frequent first.

    A candidate is a run of capitalized words on one line, or a capitalized
    word that appears at least three times. Any word of the stoplist
    NAME_STOP, matched without regard to case, and any token with a digit or
    an underscore, drops the candidate. Claudio prunes the list.
    """
    stop = {word.lower() for word in NAME_STOP}
    runs = {}
    singles = {}
    run_pattern = re.compile(
        r"\b([A-Z][A-Za-zäöüßéèáàíóú'’-]+(?:[ \t]+[A-Z][A-Za-zäöüßéèáàíóú'’-]+)+)"
    )
    single_pattern = re.compile(r"\b([A-Z][A-Za-zäöüßéèáàíóú'’-]+)\b")
    for text in texts:
        for line in strip_frontmatter(text).splitlines():
            if line.lstrip().startswith("%"):
                continue
            for match in run_pattern.finditer(line):
                name = " ".join(match.group(1).split())
                words = [word.removesuffix("'s").removesuffix("’s") for word in name.split()]
                if any(word.lower() in stop for word in words):
                    continue
                if any(re.search(r"[\d_]", word) for word in words):
                    continue
                runs[name] = runs.get(name, 0) + 1
            for match in single_pattern.finditer(line):
                word = match.group(1).removesuffix("'s").removesuffix("’s")
                if word.lower() in stop or re.search(r"[\d_]", word):
                    continue
                singles[word] = singles.get(word, 0) + 1
    ranked_runs = sorted(runs.items(), key=lambda item: (-item[1], item[0]))[:40]
    ranked_singles = sorted(singles.items(), key=lambda item: (-item[1], item[0]))
    ranked_singles = [(w, c) for w, c in ranked_singles if c >= 3][:20]
    return ranked_runs, ranked_singles


def main():
    CORPUS.mkdir(parents=True, exist_ok=True)

    # Voice anchors: the two papers that resolve on this machine.
    tycho_text = TYCHO_PROPOSAL.read_text()
    dykstra_texts = kempf_stripped_sections()
    dykstra_words = sum(raw_words(text) for _, text in dykstra_texts)
    mae541 = mae541_texts()
    mae541_words = sum(raw_words(text) for _, text in mae541)
    mae546_text = MAE546_MAIN.read_text()

    # Voice anchors: the concept notes as they were at the anchor commit.
    anchor_names = anchor_note_names()
    anchor_texts = []
    for name in anchor_names:
        text = git(VAULT, "show", f"{ANCHOR_COMMIT}:{ANCHOR_DIR}/{name}")
        anchor_texts.append((name, text))

    # The vault concept notes of today, by marker and first commit.
    concepts = sorted((VAULT / "atlas" / "concepts").glob("*.md"))
    unmarked = {}
    for note in concepts:
        text = note.read_text()
        if is_unmarked(text):
            unmarked[note.name] = text

    buckets = {"confirmed": [], "checklist": [], "import_other": [], "anchors_today": [], "untracked": []}
    details = {}
    for name, text in unmarked.items():
        rel = str(Path("atlas") / "concepts" / name)
        date = first_commit_date(rel)
        words = raw_words(text)
        details[name] = (date, words)
        if name in anchor_names:
            buckets["anchors_today"].append(name)
        elif date is None:
            buckets["untracked"].append(name)
        elif date >= CONFIRMED_SINCE:
            buckets["confirmed"].append(name)
        elif CHECKLIST_FROM <= date <= CHECKLIST_TO:
            buckets["checklist"].append(name)
        elif date == IMPORT_DAY:
            buckets["import_other"].append(name)

    # The unmarked project notes outside projects/dylan, for the checklist.
    project_notes = []
    for note in sorted((VAULT / "projects").glob("*/*.md")):
        rel = note.relative_to(VAULT)
        if rel.parts[1] == "dylan":
            continue
        text = note.read_text()
        if is_unmarked(text):
            project_notes.append((str(rel), raw_words(text), first_commit_date(str(rel))))

    # Unmarked sets on no list, counted for the report only.
    unlisted = 0
    for folder in ("atlas/references", "atlas/entities", "_inbox"):
        for note in (VAULT / folder).glob("**/*.md"):
            if is_unmarked(note.read_text()):
                unlisted += raw_words(note.read_text())

    # The verified registers.
    confirmed_names = buckets["confirmed"]
    confirmed_raw = sum(details[n][1] for n in confirmed_names)
    anchor_raw = sum(raw_words(text) for _, text in anchor_texts)

    print("== Register counts ==")
    print(f"papers/tycho: raw {raw_words(tycho_text)}, prose {prose_words([TYCHO_PROPOSAL])}")
    print(
        f"papers/dykstra (Kempf passages removed): raw {dykstra_words}, "
        f"prose {prose_words_of_texts(dykstra_texts, 'dykstra')}"
    )
    print(
        f"notes/anchors at {ANCHOR_COMMIT} ({len(anchor_texts)} notes): "
        f"raw {anchor_raw}, prose {prose_words_of_texts(anchor_texts, 'anchors')}"
    )
    confirmed_paths = [VAULT / "atlas" / "concepts" / n for n in confirmed_names]
    print(
        f"notes/confirmed concept notes since {CONFIRMED_SINCE} ({len(confirmed_names)} notes): "
        f"raw {confirmed_raw}, prose {prose_words(confirmed_paths)}"
    )
    print(
        f"instructions/global AGENTS.md: raw {raw_words(GLOBAL_AGENTS_MD.read_text())}, "
        f"prose {prose_words([GLOBAL_AGENTS_MD])}"
    )
    print(
        f"papers/MAE 541, his sections ({len(mae541)} files): "
        f"raw {mae541_words}, prose {prose_words_of_texts(mae541, 'mae541')}"
    )
    print(
        f"papers/MAE 546, main.tex: raw {raw_words(mae546_text)}, "
        f"prose {prose_words([MAE546_MAIN])}"
    )
    print(f"unmarked and on no list (references, entities, inbox): {unlisted} raw words")

    print()
    print("== Buckets of the unmarked concept notes ==")
    print(f"anchor notes still unmarked today: {len(buckets['anchors_today'])} of {len(anchor_names)}")
    print(f"confirmed (first commit on or after {CONFIRMED_SINCE}): {len(confirmed_names)}")
    print(f"checklist ({CHECKLIST_FROM} to {CHECKLIST_TO}): {len(buckets['checklist'])}")
    print(f"import of {IMPORT_DAY} outside the anchors: {len(buckets['import_other'])}")
    print(f"never committed: {len(buckets['untracked'])}")

    print()
    print(f"== Checklist: concept notes first committed {CHECKLIST_FROM} to {CHECKLIST_TO} ==")
    printed = 0
    for name in sorted(buckets["checklist"], key=lambda n: (details[n][0], n)):
        date, words = details[name]
        if words == 0 or name == WEDGE_NOTE_TODAY:
            continue
        printed += 1
        print(f"- [ ] [[{name[:-3]}]] ({words} words, {date})")
    print(f"({len(buckets['checklist']) - printed} empty or excluded stubs skipped)")
    print(f"== Checklist: concept notes of the {IMPORT_DAY} import outside the anchors ==")
    printed = 0
    for name in sorted(buckets["import_other"], key=lambda n: n):
        date, words = details[name]
        if words == 0 or name == WEDGE_NOTE_TODAY:
            continue
        printed += 1
        print(f"- [ ] [[{name[:-3]}]] ({words} words, {date})")
    print(f"({len(buckets['import_other']) - printed} empty or excluded stubs skipped)")
    print("== Checklist: concept notes never committed ==")
    for name in sorted(buckets["untracked"], key=lambda n: n):
        _, words = details[name]
        if words == 0:
            continue
        print(f"- [ ] [[{name[:-3]}]] ({words} words, never committed)")

    print()
    print("== Checklist: project notes outside projects/dylan ==")
    for rel, words, date in project_notes:
        print(f"- [ ] [[{rel[:-3]}]] ({words} words, {date})")

    print()
    print("== Candidate names for D12, name runs (Claudio prunes) ==")
    confirmed_texts = [unmarked[n] for n in confirmed_names]
    name_texts = confirmed_texts + [text for _, text in anchor_texts]
    name_texts += [GLOBAL_AGENTS_MD.read_text(), tycho_text]
    name_texts += [text for _, text in dykstra_texts]
    runs, singles = candidate_names(name_texts)
    for name, count in runs:
        print(f"{count:4d}  {name}")
    print("== Candidate names for D12, frequent single words ==")
    for word, count in singles:
        print(f"{count:4d}  {word}")


if __name__ == "__main__":
    sys.exit(main())
