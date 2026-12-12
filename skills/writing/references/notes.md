# Notes card

Read these rules together with the core rules in `SKILL.md` and `notation.md` for Obsidian vault notes and repository Markdown documents (e.g. a README, design note, or Sphinx page, without vault mechanics). Frontmatter, the AI marker, callouts, wikilinks, and the `obsidian` command are covered in the `vault-note` skill.

## Shape

- Keep one concept per note in `atlas/concepts`. Put ticket keys, dates, file and line references, and implementation details in project notes, linked to the concept.
- Keep a reference or project note to about 800 words unless a budget is given in the brief. Include the result, reasoning, and pointers to code and sources, and omit reading inventories, item counts, and per-line listings.
- Write a new concept note in about 150 words at most (most of Claudio's are 30 to 90 words). This limit applies to the initial version, which may grow as later work is added.
- You may open a concept note with a one-line noun-phrase gloss ("The larger body in the CR3BP."), followed by full sentences.
- Open a definitional note with the definition itself, italicizing the defined term ("A dynamical system ... is said to be _linear_ if"), and introduce the consequence with "Thus".
- Wikilink a term to its concept note at first use instead of redefining it. If there is not yet a concept note, either define the term in place or create a short note and link it, whichever is shorter, even for field terms.
- You may bold a single key word mid-sentence for emphasis ("If **any** Floquet exponent has **positive** real part"), while keeping bold out of paragraph and list-item openings.
- Open each paragraph by linking back to the previous one, and close on a short verdict ("The CR3BP system is therefore Hamiltonian."). Useful connectives include Thus, Instead, In addition, In particular, and Consequently.
- Write "we" in concept notes and "I" in implementation notes.
- Put a name in a code span only when the reader would search the code for it.
- Omit how the note was produced (the brief, kit, implementer, and session).
- Follow `exemplars/concept-notes.md` rather than sibling notes written by agents.

## Mathematics

- Display any formula with more than about three terms, a fraction, a matrix, a max, or nested brackets.
- Lead into a display with a verb or preposition and without a colon. Put the display on separate lines (`$$`, `\begin{equation}`, the formula with closing punctuation, `\end{equation}`, `$$`). Follow it on the next line, without a blank line, with a "where" clause giving each new symbol an "is the", joined by commas and a serial "and".
- Pair two lists with "respectively": "the primary and the secondary lie at $x = -\mu$ and $x = 1 - \mu$, respectively".
- Treat an equation link or number as a pointer rather than a noun: name the quantity in words, then point to where it is defined.
- Write `\boldsymbol` for vectors and matrices (not `\bm`), `^T` for transpose, `\coloneqq` for definition, and `\mathbb{R}`.
- Use one notation for small numbers in a note (e.g. $10^{-10}$ in prose), never mixing with `1e-10`.
- Move derivations longer than a handful of steps into `_support/_tex` and link the PDF, keeping the setup and result in the note.

## Before and after

### Formulas run together in one sentence

Before (`atlas/concepts/pseudo-arc-length continuation.md`):

> …a vector $\boldsymbol{v}$ with $\boldsymbol{DG}\,\boldsymbol{v} = \boldsymbol{0}$ satisfies $\boldsymbol{DF}\,\boldsymbol{v} = \boldsymbol{0}$, hence $\boldsymbol{v} = c\,\boldsymbol{\tau}(\boldsymbol{Y})$ with $\boldsymbol{\tau}(\boldsymbol{Y})$ the unit tangent at the iterate, and then $\boldsymbol{\tau}_k^{\top}\boldsymbol{v} = c\,\boldsymbol{\tau}_k^{\top}\boldsymbol{\tau}(\boldsymbol{Y}) = 0$ forces $c = 0$ whenever…

After:

> Suppose a vector $\boldsymbol{v}$ satisfies $\boldsymbol{DG}\,\boldsymbol{v} = \boldsymbol{0}$. The rows of the bordered matrix $\boldsymbol{DG}$ taken from the Jacobian $\boldsymbol{DF}$ give $\boldsymbol{DF}\,\boldsymbol{v} = \boldsymbol{0}$, and $\boldsymbol{v}$ is thus a multiple $c\,\boldsymbol{\tau}(\boldsymbol{Y})$ of the unit tangent $\boldsymbol{\tau}(\boldsymbol{Y})$ at the iterate $\boldsymbol{Y}$. From the last row of $\boldsymbol{DG}$ we then obtain
> $$\boldsymbol{\tau}_k^{T}\boldsymbol{v} = c\,\boldsymbol{\tau}_k^{T}\boldsymbol{\tau}(\boldsymbol{Y}) = 0,$$
> where $\boldsymbol{\tau}_k$ is the unit tangent at the last converged point $\boldsymbol{Y}_k$. Over a short step the product $\boldsymbol{\tau}_k^{T}\boldsymbol{\tau}(\boldsymbol{Y})$ remains close to 1, hence $c = 0$.

Eight inline formulas in one sentence become prose around one display led in by a verb, punctuated inside, and followed by a "where" clause, with "we" as the actor.

### A dash dodge, a contrast, and "primaries"

Before (two derivations in `_support/_tex`):

> For a \emph{planar} periodic orbit, $z(\theta) \equiv 0$, so the coupling vanishes identically -- not approximately, and independently of any integration tolerance -- and

> which rotates about the (fixed) normal to the orbital plane of the primaries at the variable angular rate of the true anomaly $\theta$

After:

> For a planar periodic orbit the out-of-plane coordinate satisfies $z(\theta) \equiv 0$, and every coupling entry thus vanishes identically, whatever the integration tolerance.

> which rotates about the fixed normal to the orbital plane of the primary and the secondary, at the rate of the true anomaly $\theta$

"Identically" already implies "not approximately", removing both the contrast and the spaced double hyphen, and "the primaries" becomes "the primary and the secondary".

### A bold label and a session artifact in a note

Before (paraphrased from two project notes):

> **The cache check, which is what lets the fix reach anyone at all.** A first cut trusted any cached file...
>
> The brief's python check prints 12 rows.

After:

> [Name of the fix] is applied in existing checkouts only if a version check on cached constants files passes. A cached file older than [current version] is skipped with a warning, and the built-in constants are used in its place.
>
> I ran a python check, [command and what it computes], which prints 12 rows.

The bold label becomes a sentence about the version check, and the session-only "brief" is replaced by the named check with "I" as the actor.
