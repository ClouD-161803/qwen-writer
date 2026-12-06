#!/usr/bin/env python3
"""Assembles the 20 blind pairs for Claudio's reading, per the human bar of T9.

Each pair is a passage that a person published before 2020 and a passage
of the tuned model on the same facts (T6). The facts are taken from the
passage of the person, as terse notes in neutral wording, and the model
writes from them under the system prompt of the register. A pair is
therefore of similar length and on one subject, and neither passage is a
text of Claudio, which he would recognize.

The passages of the people in corpus/human-passages.json are text extracted
from PDF files, with the mathematics flattened to Unicode. The judge model
transcribes each of them with the mathematics in LaTeX, and a transcription
is accepted only if the words outside the mathematics are unchanged. Both
passages of a pair are then rendered in the same way: the mathematics by
KaTeX, and the markup of the vault and of LaTeX reduced to plain text.

The sides are drawn from a seed. The page is written to
corpus/rating-pairs.html, the answer key to corpus/rating-pairs-key.json,
and the intermediate texts to corpus/rating-pairs-work.json, from which a
run resumes. The model is the first argument, qwen-writer:27b by default.
"""

import html
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ollama_client as ollama
from build_dataset import REGISTER_TASKS, rules_text
from rating_run import chat
from extract_facts import neutral_facts

REPO = Path(__file__).resolve().parent.parent
HUMAN = REPO / "corpus" / "human-passages.json"
WORK = REPO / "corpus" / "rating-pairs-work.json"
PAGE = REPO / "corpus" / "rating-pairs.html"
KEY = REPO / "corpus" / "rating-pairs-key.json"

SEED = 20261207
TRANSCRIBER = "gpt-oss:120b"
PAPER_TOPICS = {13, 14, 15, 16, 17, 18}

SUBJECT_PROMPT = """Name the subject of the text below as a noun phrase of at most five words,
in lowercase apart from proper names. Output only the phrase.

Text:
"""

TRANSCRIBE_PROMPT = """Transcribe the text below. Change only the mathematics: write every
mathematical expression in LaTeX, between $...$ inline and between $$...$$ when it
is long. Keep every word, number, and punctuation mark outside the mathematics
exactly as it is, in the same order. Start a new paragraph only where the text
clearly starts a definition, a theorem, or a proof. Output only the transcription.

Text:
"""

USER_TURNS = {
    "notes": 'Write the vault concept note "{subject}". It must cover:\n{facts}',
    "papers": 'Write the section "{subject}" of the paper on {paper}. The section must cover:\n{facts}',
}

PAGE_HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>qwen-writer blind pairs</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<style>
:root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a65;--line:#d9d6cc;--card:#fff;--pick:#1f5f8b;--pickbg:#e8f1f7}
@media (prefers-color-scheme: dark){:root{--bg:#161614;--fg:#e9e7e0;--muted:#9a978d;--line:#3a3934;--card:#1f1f1c;--pick:#8fc3e6;--pickbg:#1d3140}}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font-family:Georgia,"Times New Roman",serif;line-height:1.55;margin:0;padding:0 16px 7rem}
main{max-width:76rem;margin:0 auto}
h1{font-size:1.5rem;margin:2rem 0 .5rem}
.lede{max-width:44rem;color:var(--muted)}
.pair{border-top:1px solid var(--line);margin-top:2.5rem;padding-top:1rem}
h2{font-size:1rem;font-family:system-ui,sans-serif;font-weight:600;margin:0 0 .75rem}
.sides{display:grid;grid-template-columns:1fr;gap:1rem}
@media (min-width:60rem){.sides{grid-template-columns:1fr 1fr}}
.side{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:.25rem 1rem 1rem;cursor:pointer;min-width:0}
.side.picked{border-color:var(--pick);background:var(--pickbg)}
.side header{display:flex;justify-content:space-between;align-items:center;font-family:system-ui,sans-serif;font-size:.85rem;color:var(--muted);padding:.5rem 0}
.side header b{font-size:1rem;color:var(--fg)}
.side p{margin:.6rem 0}
.side ul{padding-left:1.2rem}
.side code{font-size:.88em;overflow-wrap:anywhere}
.katex-display{overflow-x:auto;overflow-y:hidden;padding:.2rem 0}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:.6rem 16px;font-family:system-ui,sans-serif;font-size:.9rem}
.bar div{max-width:76rem;margin:0 auto;display:flex;gap:.75rem;align-items:center}
.bar code{flex:1;overflow-x:auto;white-space:nowrap}
.bar button{font:inherit;padding:.3rem .8rem;border:1px solid var(--line);border-radius:4px;background:var(--bg);color:var(--fg);cursor:pointer}
</style></head><body><main>
<h1>Blind pairs</h1>
<p class="lede">In each pair, a person wrote one passage, published before 2020, and the
fine-tuned model wrote the other from the same facts. Click the passage that the person wrote.
The line at the bottom collects the picks: copy it into the thread when all 20 are made.</p>
"""

PAGE_TAIL = """</main>
<div class="bar"><div><span id="count">0 of 20</span><code id="picks"></code><button id="copy">Copy</button></div></div>
<script>
const KEY = "qwen-writer-pairs-__SEED__";
let picks = {};
try { picks = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
function show() {
  document.querySelectorAll(".side").forEach(s => s.classList.toggle("picked", picks[s.dataset.pair] === s.dataset.side));
  const pairs = [...document.querySelectorAll(".pair")].map(p => p.dataset.pair);
  document.getElementById("picks").textContent = pairs.filter(p => picks[p]).map(p => p + picks[p]).join(" ");
  document.getElementById("count").textContent = pairs.filter(p => picks[p]).length + " of " + pairs.length;
}
document.querySelectorAll(".side").forEach(s => s.addEventListener("click", () => {
  picks[s.dataset.pair] = s.dataset.side;
  try { localStorage.setItem(KEY, JSON.stringify(picks)); } catch (e) {}
  show();
}));
document.getElementById("copy").addEventListener("click", () => navigator.clipboard.writeText(document.getElementById("picks").textContent));
document.addEventListener("DOMContentLoaded", () => {
  renderMathInElement(document.body, {
    delimiters: [{left: "$$", right: "$$", display: true}, {left: "$", right: "$", display: false}],
    macros: {"\\\\set": "\\\\left\\\\{#1\\\\right\\\\}", "\\\\coloneqq": "\\\\mathrel{:=}"},
    throwOnError: false
  });
  show();
});
</script></body></html>
"""

MATH = re.compile(r"\$\$.+?\$\$|\$[^$\n]+?\$", re.S)


def plain_words(text):
    """Returns the lowercase words of four letters or more outside the mathematics."""
    return re.findall(r"[a-zà-ÿ]{4,}", MATH.sub(" ", text).lower())


def transcription_holds(original, transcription):
    """Returns whether the words outside the mathematics are those of the original, in order."""
    source = re.findall(r"[a-zà-ÿ]{4,}", original.lower())
    position = 0
    for word in plain_words(transcription):
        try:
            position = source.index(word, position) + 1
        except ValueError:
            return False
    return len(plain_words(transcription)) >= 0.7 * len(source)


def transcribe(passage):
    """Returns the passage of a person with its mathematics in LaTeX, or None."""
    for _ in range(3):
        answer = chat(TRANSCRIBER, "You are a careful typesetter.", TRANSCRIBE_PROMPT + passage)
        if transcription_holds(passage, answer):
            return answer.strip()
    return None


def numbered(text, pattern, form):
    """Returns the text with each reference replaced by its number, as a compiled paper shows it."""
    numbers = {}

    def number(match):
        return form.format(numbers.setdefault(match.group(1), len(numbers) + 1))

    return re.sub(pattern, number, text)


def reduce_markup(text):
    """Returns a passage with the markup of the vault and of LaTeX reduced to Markdown."""
    text = re.sub(r"^```\w*\n|\n```\s*$", "", text.strip())
    text = re.sub(r"^\s*#{1,6} .*\n+", "", text)
    text = re.sub(r"\\(?:sub)*section\*?\{[^}]*\}\s*", "", text)
    text = re.sub(r"\\label\{[^}]*\}\s*", "", text)
    text = re.sub(r"^> \[![^\]]*\][^\n]*\n", "", text, flags=re.M)
    text = re.sub(r"^> ?", "", text, flags=re.M)
    text = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\\begin\{(?:equation|align|gather)\*?\}", "$$\\\\begin{aligned}", text)
    text = re.sub(r"\\end\{(?:equation|align|gather)\*?\}", "\\\\end{aligned}$$", text)
    text = re.sub(r"\$\$\s*\$\$\\begin\{aligned\}", "$$\\\\begin{aligned}", text)
    text = re.sub(r"\\end\{aligned\}\$\$\s*\$\$", "\\\\end{aligned}$$", text)
    text = re.sub(r"\\\[(.+?)\\\]", r"$$\1$$", text, flags=re.S)
    text = re.sub(r"\\\((.+?)\\\)", r"$\1$", text, flags=re.S)
    text = re.sub(r"\\(?:emph|textit)\{([^{}]*)\}", r"*\1*", text)
    text = re.sub(r"\\textbf\{([^{}]*)\}", r"**\1**", text)
    text = re.sub(r"\\texttt\{([^{}]*)\}", r"`\1`", text)
    text = re.sub(r"\\begin\{(figure|table)\*?\}.*?\\end\{\1\*?\}\s*", "", text, flags=re.S)
    text = numbered(text, r"\\cite[tp]?\{([^}]*)\}", "[{}]")
    text = numbered(text, r"\\eqref\{([^}]*)\}", "({})")
    text = numbered(text, r"\\ref\{([^}]*)\}", "{}")
    text = text.replace("``", "“").replace("''", "”").replace("---", "—").replace("~", " ")
    return text.strip()


def to_html(text):
    """Returns the HTML of a passage in light Markdown, with the mathematics left for KaTeX."""
    kept = []

    def keep(match):
        kept.append(match.group(0))
        return f"\x00{len(kept) - 1}\x00"

    text = re.sub(r"\$\$.+?\$\$|\$[^$\n]+?\$|`[^`\n]+`", keep, text, flags=re.S)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])[*_]([^*_\n]+)[*_](?![\w*])", r"<em>\1</em>", text)
    blocks = []
    for block in re.split(r"\n\s*\n", text):
        lines = [line for line in block.splitlines() if line.strip()]
        if lines and all(re.match(r"\s*[-*] ", line) for line in lines):
            items = "".join(f"<li>{line.lstrip()[2:]}</li>" for line in lines)
            blocks.append(f"<ul>{items}</ul>")
        elif lines:
            blocks.append(f"<p>{' '.join(lines)}</p>")
    out = "".join(blocks)

    def restore(match):
        span = kept[int(match.group(1))]
        if span.startswith("`"):
            return f"<code>{html.escape(span[1:-1], quote=False)}</code>"
        return html.escape(span, quote=False)

    return re.sub("\x00(\\d+)\x00", restore, out)


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "qwen-writer:27b"
    human = ollama.load_json(HUMAN, [])
    work = ollama.load_json(WORK, {})
    rules = rules_text()
    rng = random.Random(SEED)

    pairs = []
    key = []
    for entry in human:
        topic = str(entry["topic"])
        item = work.setdefault(topic, {})
        register = "papers" if entry["topic"] in PAPER_TOPICS else "notes"
        if "facts" not in item:
            item["facts"] = neutral_facts(entry["passage"])
            item["subject"] = ollama.generate(
                ollama.BASE_MODEL, SUBJECT_PROMPT + entry["passage"], num_predict=30
            ).strip().strip('."')
        if item.get("model") != model or "passage" not in item:
            user = USER_TURNS[register].format(
                subject=item["subject"],
                paper=entry["title"],
                facts="\n".join(f"- {fact}" for fact in item["facts"]),
            )
            item["passage"] = chat(model, f"{REGISTER_TASKS[register]}\n\n{rules}", user)
            item["model"] = model
        if "person" not in item:
            item["person"] = transcribe(entry["passage"])
        ollama.save_json(WORK, work)
        model_is_a = rng.random() < 0.5
        if not item["person"]:
            print(f"warning: the transcription of topic {topic} failed, and the pair is left out")
            continue
        ours, theirs = reduce_markup(item["passage"]), reduce_markup(item["person"])
        pairs.append({"topic": topic, "a": ours if model_is_a else theirs, "b": theirs if model_is_a else ours})
        key.append({"topic": entry["topic"], "model_is_a": model_is_a})
        print(f"pair {topic}: {len(ours.split())} words by the model, {len(theirs.split())} by the person")

    parts = [PAGE_HEAD]
    for pair in pairs:
        sides = "".join(
            f"<div class='side' data-pair='{pair['topic']}' data-side='{side.upper()}'>"
            f"<header><b>{side.upper()}</b><span>click to pick</span></header>{to_html(pair[side])}</div>"
            for side in ("a", "b")
        )
        parts.append(
            f"<section class='pair' data-pair='{pair['topic']}'><h2>Pair {pair['topic']}</h2>"
            f"<div class='sides'>{sides}</div></section>"
        )
    parts.append(PAGE_TAIL.replace("__SEED__", f"{SEED}-{model}"))
    PAGE.write_text("".join(parts))
    ollama.save_json(KEY, key)
    print(f"{len(pairs)} pairs in {PAGE.relative_to(REPO)}, key in {KEY.relative_to(REPO)}")


if __name__ == "__main__":
    sys.exit(main())
