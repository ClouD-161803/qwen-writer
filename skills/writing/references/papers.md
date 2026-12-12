# Papers card

Read these rules together with the core rules in `SKILL.md` (cited as "core rule N") and `notation.md`. The LaTeX mechanics, coauthor rules, builds, and git are covered in the general paper tier, and per-paper conventions are in the tier of each paper. Inside a paper, follow the tier of the paper where it differs from this card or `notation.md`.

These rules adapt the Boyd, Ryu, and Parikh *LaTeX Style Guide*. Break any rule rather than write something unclear. Apply them only to prose you write, leaving coauthors' passages in the conventions the coauthor uses per the Coauthors section of the general paper tier.

## Before the first sentence

Settle the notation, index ranges, section structure, and what each section must establish before drafting prose. Keep track of what the reader knows at each point and what they expect next.

## Sentences

- Write in the active voice ("We show", not "It is shown"). Use the editorial "we" (author and reader) to avoid an awkward passive without leaning on it ("Theorem 1 implies Corollary 2", not "We can see that Theorem 1 implies Corollary 2").
- Replace inflated words (leverage, utilize, delve, endeavor) with plain ones.
- Report other authors' work in the past tense ("Bauschke et al. showed that") and mathematical truths in the present ("the theorem does not give a rate").
- Apply the 2-3-4 rule: consider splitting a sentence longer than two lines, a sentence with more than three verbs, or a paragraph with more than four long sentences.
- Omit needless words ("If $x = 2y$, then $2x = 4y$" instead of "If we define $x = 2y$, we have that $2x = 4y$").
- Keep text readable if every nontrivial formula is replaced by "blah", which rules out unintroduced chains of displayed equations.

## Structure

Write the abstract as a short, declarative account of what was done, not of increased interest in the topic. Give each introduction paragraph one job: framing, motivation, background, preview of results, contributions (separated with firstly, secondly, and so on), or outline. Write the problem setup for a reader with general applied-mathematics training, without domain jargon. Preliminaries are optional, and results occupy one to four sections. Write section titles of at most four words, with only the first word capitalized ("Problem formulation"). In numerical experiments, state instance generation, algorithm and solver settings, tolerances, the error metric, timing method and hardware, and baselines, without restating the problem. Keep conclusions brief, and put proofs, background, and long derivations in an appendix or supplement as set in the tier of the paper. Open each proved result with "we prove that" or a verb of equal weight so readers do not mistake a proved claim for a stated one.

## Segments

Organize prose into half-page to three-page segments, each with a clear beginning, end, transitions, and opening roadmap stating what it will show. Never string statements together and surprise the reader with "we have thus shown". Order material linearly, placing definitions and lemmas near their use and moving repeated results into a separate segment.

## Proofs and derivations

Discover a proof backwards, outline its structure, and write it forwards. Announce the intention before the steps ("it turns out that X. To see this, note..."), and state explicitly whenever a step is skipped. Keep the main text self-contained without relying on appendix-only notation, and extract shared derivation blocks into lemmas. State parallel results in consistent hypothesis-and-conclusion order. Keep one target reader level throughout, moving unfamiliar background into a separate segment.

## Mathematics in prose

Core rules 5, 6, and 16 and `notation.md` already govern articles, pointers, word-before-symbol naming, definitions, punctuation, and "where" clauses. Follow these paper-specific rules as well:

- Do not open a sentence with a bare equation reference ("Equation (3) shows", not "(3) shows").
- Distinguish uniqueness with articles: "the solution" claims uniqueness, whereas "a solution" allows several.
- Match verbs to mathematical objects: solve an equation, evaluate an expression, check an inequality, and note that an algorithm or trajectory converges while a problem does not.
- Separate symbols from distinct formulas with words ("The sequences $(x_i)$ and $(y_i)$ are Cauchy").
- Keep every equation part of its sentence, with no blank line between a display and its "where" clause.
- Avoid logic quantifiers in prose ("for all $x$ in $S$", not "$\forall x \in S$").
- Separate a function $f$ from its value $f(x)$ ("the function $f$ is convex", reserving $f(x)$ for anonymous expressions).
- State quantifier order explicitly ("For every $n$ there is a $c$" vs "there is a $c$ such that for every $n$").
- Under core rule 7, keep bare only the field terms of the venue, defining or dropping terms borrowed from neighboring fields (control, dynamics, estimation, convex optimization).
- Give each symbol one meaning and each quantity one notation throughout the paper, keeping index ranges consistent (e.g. $i$ for rows, $j$ for columns).
- Define every symbol in the text at or before first use even when a notation table is present.
- Follow mnemonic conventions: capitals for matrices, sets, and random variables, lowercase for vectors and values, Greek for duals, $i, j, k$ for indices, $x$ to $z$ for variables, and $a$ to $d$ for constants.
- Do not name a set, space, or concept you will not refer to again ("A continuous real-valued function attains a minimum over a compact set").
- Take vector/matrix typefaces, transpose, definition sign, and reals from the venue column in `notation.md` unless overridden by the paper tier (`\boldsymbol` in astrodynamics, plain in optimization), keeping one bold command per paper.
- Use the project's macro layer consistently instead of mixing it with raw commands.
- Avoid excessive subscripts, preferring $x_{mn}$ over $x(m,n)$.
- Set multi-letter English subscripts and superscripts upright with one command per project (`\mathrm` or `\text`, e.g. `$f_\mathrm{best}$`), leaving single-letter mnemonics like $x_c$ italic.
- Use operator commands (`\sin`, `\log`, `\exp`, `\operatorname*{arg\,min}`) for standard functions.

### Problem, method, and result

Separate variables and state variables from problem data (parameters, initial conditions, constants). Keep the problem or system, the solution method (including any reformulation, linearization, or relaxation), and the result in separate paragraphs or sections. Pause periodically to interpret mathematical results in application-domain terms.

## Figures, tables, and examples

Caption placement, labels, file formats, and provenance live in the Figures section of the general paper tier.

- Use sharp examples, counterexamples, and edge cases to illustrate ideas and show why assumptions are needed.
- Keep figures simple, using captions to reinforce and augment the text rather than repeating it or acting as a title.
- Prefer a graph to a table whenever a graph can show the data.
- Call out every float in the text and follow one placement convention (inline near first mention or gathered at the end).
- Ensure every figure is legible in grayscale.
- Match figure labels (letters, accents, case) to the LaTeX text, rendering them through the LaTeX support of the plotting library.
