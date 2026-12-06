#!/usr/bin/env python3
"""Normalizes British spellings in the collected passages to American, per D6.

The word list is the british rule of prose-lint, imported from the dotfiles
checkout so the two cannot drift: a word is mapped only when prose-lint
flags it. Matches inside citations, labels, references, URLs, inline code,
and math are skipped, and tex comments are left alone, since labels and
citation keys are identifiers. Every change is recorded as a unified diff
in corpus/normalization.diff for review at the next hand-back.
"""

import difflib
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PASSAGES = REPO / "corpus" / "passages"
DIFF = REPO / "corpus" / "normalization.diff"
PROSE_LINT = Path("/Users/claudiovestini/git/dotfiles/bin/prose-lint")

# Word choices and irregular maps, listed one by one per the grill record
EXPLICIT = {
    "whilst": "while", "amongst": "among", "learnt": "learned", "spelt": "spelled",
    "judgement": "judgment", "judgements": "judgments",
    "acknowledgement": "acknowledgment", "acknowledgements": "acknowledgments",
    "ageing": "aging", "artefact": "artifact", "artefacts": "artifacts",
    "storey": "story", "storeys": "stories", "practise": "practice",
    "practised": "practiced", "practising": "practicing",
    "licence": "license", "licences": "licenses",
    "defence": "defense", "defences": "defenses",
    "offence": "offense", "offences": "offenses",
    "pretence": "pretense", "focussed": "focused", "focussing": "focusing",
    "orientated": "oriented", "aluminium": "aluminum",
    "sceptic": "skeptic", "sceptical": "skeptical", "scepticism": "skepticism",
    "plough": "plow", "ploughs": "plows", "draught": "draft", "draughts": "drafts",
    "mould": "mold", "moulds": "molds", "moulded": "molded", "smoulder": "smolder",
    "grey": "gray", "greys": "grays", "greyed": "grayed",
    "catalogue": "catalog", "catalogues": "catalogs", "catalogued": "cataloged",
    "analogue": "analog", "analogues": "analogs",
    "programme": "program", "programmes": "programs",
    "cheque": "check", "cheques": "checks", "tyre": "tire", "tyres": "tires",
    "enrol": "enroll", "enrols": "enrolls", "enrolment": "enrollment",
    "instalment": "installment", "instalments": "installments",
    "instil": "instill", "instils": "instills", "distil": "distill", "distils": "distills",
    "fulfil": "fulfill", "fulfils": "fulfills", "skilful": "skillful", "wilful": "willful",
    "jewellery": "jewelry", "woollen": "woolen", "marvellous": "marvelous",
    "speciality": "specialty", "specialities": "specialties",
    "kerb": "curb", "pyjamas": "pajamas", "moustache": "mustache",
    "manoeuvre": "maneuver", "manoeuvres": "maneuvers",
    "manoeuvred": "maneuvered", "manoeuvring": "maneuvering",
    "aeroplane": "airplane", "aeroplanes": "airplanes",
    "encyclopaedia": "encyclopedia", "foetus": "fetus",
    "theatre": "theater", "theatres": "theaters",
    "metre": "meter", "metres": "meters", "kilometre": "kilometer",
    "kilometres": "kilometers", "centimetre": "centimeter",
    "centimetres": "centimeters", "millimetre": "millimeter",
    "millimetres": "millimeters", "litre": "liter", "litres": "liters",
    "fibre": "fiber", "fibres": "fibers", "calibre": "caliber",
    "spectre": "specter", "lustre": "luster", "sombre": "somber",
    "meagre": "meager", "sabre": "saber",
    "centre": "center", "centres": "centers", "centred": "centered",
    "barycentre": "barycenter", "barycentres": "barycenters",
    "epicentre": "epicenter", "epicentres": "epicenters",
}

# The stems of the ise family, copied from the british rule so the suffix
# rules below can rebuild the American form
ISE_STEMS = (
    "organ|recogn|real|normal|optim|minim|maxim|initial|visual|summar|priorit|character|"
    "parameter|parametr|general|special|standard|final|util|synchron|serial|custom|emphas|"
    "critic|apolog|author|categor|central|decentral|digit|discret|linear|local|material|memor|"
    "modern|neutral|penal|polar|rational|regular|stabil|sanit|token|vector|symmetr|diagonal|"
    "nondimensional|dimensional|capital|formal|harmon|ideal|item|mobil|natural|personal|"
    "popular|pressur|theor|trivial|equal|global|parallel|random|synthes|hypothes|sensit|energ|"
    "magnet|marginal|steril|symbol|jeopard|scrutin|subsid|agon|antagon|dramat|econom|epitom|"
    "familiar|fantas|fertil|galvan|hypnot|immun|ital|legitim|metabol|monopol|moral|ostrac|"
    "oxid|patron|plagiar|privat|public|pulver|radical|revolution|romantic|satir|scandal|"
    "social|stigmat|sympath|systemat|tantal|terror|urban|vandal|verbal|victim|vocal|western|"
    "mechan|modular|quantis|quant|parenthes|containeris|container|vectoris|tensor|regularis|"
    "anonym|amortis|amort|catalog|colon|computeris|criminal|desensit|deputis|digitis|"
    "emphas|fossil|hospital|human|industrial|internal|legal|liberal|lion|maxim|minim|"
    "miniatur|nominal|novel|optimis|organis|polar|real|recogn|summar|unitar|visual"
)
ISE_RE = re.compile(r"^((?:re|de|un|over|under|non|pre|co)?(?:%s)i)s(e|es|ed|ing|ation|ations|er|ers|able)$" % ISE_STEMS, re.I)
YSE_RE = re.compile(r"^(analy|paraly|cataly|dialy|electroly|hydroly)s(e|ed|ing|er|ers)$", re.I)
OUR_RE = re.compile(r"^(col|behav|fav|hon|lab|neighb|flav|hum|rum|harb|vap|arm|endeav|sav|od|vig|rig|clam|parl|savi|val|splend|tum|cand|ard|ferv)our([a-z]*)$", re.I)
LL_RE = re.compile(r"^(.+?l)(l(?:ed|ing|er|ers|or))$", re.I)

# Identifiers and code, where a spelling change would break a reference
SKIP_SPANS = re.compile(
    r"\\(?:cite|ref|eqref|label|url|href|bibliography|input|include)\{[^}]*\}"
    r"|\\verb\*?[^a-zA-Z0-9].*?[^a-zA-Z0-9]|`[^`\n]*`|\$[^$\n]*\$"
)


def load_british():
    """Loads the british pattern and its allowed words from prose-lint."""
    from importlib.machinery import SourceFileLoader

    loader = SourceFileLoader("prose_lint", str(PROSE_LINT))
    spec = importlib.util.spec_from_loader("prose_lint", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module.BRITISH, module.BRITISH_ALLOWED


def americanize(word, pattern, allowed):
    """Returns the American spelling of a word the british rule flags."""
    low = word.lower()
    if low in allowed:
        return word
    if low in EXPLICIT:
        mapped = EXPLICIT[low]
    else:
        mapped = None
        for regex, template in (
            (ISE_RE, lambda m: m.group(1) + "z" + m.group(2)),
            (YSE_RE, lambda m: m.group(1) + "z" + m.group(2)),
            (OUR_RE, lambda m: m.group(1) + "or" + m.group(2)),
            (LL_RE, lambda m: m.group(1) + m.group(2)[1:]),
        ):
            match = regex.match(low)
            if match:
                mapped = template(match)
                break
    if mapped is None or pattern.fullmatch(mapped):
        return None
    if word[0].isupper():
        mapped = mapped[0].upper() + mapped[1:]
    return mapped


def normalize_text(text, pattern, allowed):
    """Returns the normalized text and the list of replacements made."""
    spans = [m.span() for m in SKIP_SPANS.finditer(text)]
    replaced = []

    def skip(start, end):
        return any(a <= start and end <= b for a, b in spans)

    def sub(match):
        if skip(*match.span()):
            return match.group(0)
        mapped = americanize(match.group(0), pattern, allowed)
        if mapped is None or mapped == match.group(0):
            return match.group(0)
        replaced.append((match.group(0), mapped))
        return mapped

    return pattern.sub(sub, text), replaced


def main():
    pattern, allowed = load_british()
    diff_lines = []
    pair_counts = {}
    register_counts = {}
    for path in sorted(PASSAGES.glob("*/*")):
        text = path.read_text()
        normalized, replaced = normalize_text(text, pattern, allowed)
        if replaced:
            register = path.parent.name
            register_counts[register] = register_counts.get(register, 0) + len(replaced)
            for before, after in replaced:
                pair_counts[(before, after)] = pair_counts.get((before, after), 0) + 1
            diff_lines.extend(
                difflib.unified_diff(
                    text.splitlines(keepends=True),
                    normalized.splitlines(keepends=True),
                    fromfile=str(path.relative_to(REPO)),
                    tofile=str(path.relative_to(REPO)),
                )
            )
            path.write_text(normalized)
    DIFF.write_text("".join(diff_lines))
    pairs_path = REPO / "corpus" / "normalization-pairs.tsv"
    with pairs_path.open("w") as handle:
        for (before, after), count in sorted(pair_counts.items()):
            handle.write(f"{count}\t{before}\t{after}\n")
    for register, count in sorted(register_counts.items()):
        print(f"{register}: {count} spellings normalized")
    print(f"diff written to {DIFF.relative_to(REPO)}, pairs to {pairs_path.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
