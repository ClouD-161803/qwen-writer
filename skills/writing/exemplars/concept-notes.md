# Exemplars from Claudio's concept notes

These are three of the 33 nonempty concept notes Claudio imported into the vault on 2026-08-17, taken as they were in vault commit `40aa98a` (the folder was `02-concepts/` then and is `atlas/concepts/` now). Since 2026-10-13 they are treated as his note-writing voice, and they are his only samples of Markdown with MathJax. Agents extended some of these notes later, hence only the versions at that commit are used. The note on the exterior product is left out, because it resembles pasted chatbot output.

The three below are quoted exactly as he wrote them, frontmatter included, since there is not an em dash, a semicolon, or a colon before a display in any of them.


## N1. time-invariant (autonomous) dynamical system

A definition in one sentence, with the term in italics where it is defined ("is said to be _time-invariant_ if"), the condition stated with a negated verb ("do not depend on"), and its consequence joined with "Thus" and led into the display with "can be reformulated as".

```markdown
---
aliases:
  - autonomous
  - time-invariant
---
A [[dynamical system]] $\dot{\boldsymbol{x}}(t) = \boldsymbol{f}(\boldsymbol{x}(t), t)$ is said to be _time-invariant_ if the dynamics $\boldsymbol{f}(\boldsymbol{x}(t), \cdot)$ do not depend on the time variable $t$. Thus, the system can be reformulated as
$$
\begin{equation}
	\dot{\boldsymbol{x}}(t) = \boldsymbol{f}(\boldsymbol{x}(t)).
\end{equation}
$$
```

## N2. identity matrix

A matrix defined with its property first and its form second, with "thus" mid-clause between the two displays and `^T` for the transpose.

```markdown
The $n\times n$ identity matrix $\boldsymbol{I}_n$ is such that, for any vector $\boldsymbol{v} \in \mathbb{R}^n$
$$
\begin{equation}
	\boldsymbol{I} \boldsymbol{v} = \boldsymbol{v}, \qquad \boldsymbol{v}^T\boldsymbol{I} = \boldsymbol{v}^T.
\end{equation}
$$
The $n\times n$ identity matrix thus takes the form
$$
\begin{equation}
    \boldsymbol{I}_n =
    \begin{pmatrix}
        1 & 0 & \cdots & 0 \\
        0 & 1 & \cdots & 0 \\
        \vdots & \vdots & \ddots & \vdots \\
        0 & 0 & \cdots & 1
    \end{pmatrix}.
\end{equation}
$$
```

## N3. monodromy matrix

A definition tied to the concepts on which it is based, then a subsection for the case that is important in his work. In the subsection the reasoning is joined with "since" and "hence", and each claim is linked to its proof note.

```markdown
The _monodromy matrix_ of a [[periodic orbit]] is equal to the underlying system's [[state transition matrix (STM)]] $\boldsymbol{\Phi}(t, t_0)$ evaluated over one full [[orbital period]] $T$, written as
$$
\begin{equation}
	\boldsymbol{M} \coloneqq \boldsymbol{\Phi}(t_0+T, t_0).
\end{equation}
$$
### Monodromy matrix for the [[circular restricted three-body problem (CR3BP)|CR3BP]]
In the [[circular restricted three-body problem (CR3BP)|CR3BP]], since the [[dynamical system|system]] is [[Hamiltonian system|Hamiltonian]] (and also [[conservative system|conservative]]), the [[state transition matrix (STM)]] is [[symplectic matrix|symplectic]] ([[proof hamiltonian implies symplectic stm|proof]]), and hence so is the monodromy matrix.
```

## What the 33 notes show against the notes card

I read every nonempty note at the same commit, apart from the exterior product, and compared them with `references/notes.md` and `references/notation.md`. Where his notes and those rules differed, I changed the rules to follow his notes, except in the last item, which is in conflict with a decision he has already made.

- Length. The nonempty notes are 5 to 193 words long, and most of them 30 to 90. On his decision of 2026-10-13, the cap on a new concept note was lowered from 300 to about 150 words, and his range is now given in the card.
- The defining sentence. In his definitional notes (seven of them), he opens with "A ... is said to be _X_ if", with the term in italics where it is defined, and he closes the definition with "Thus" before the reformulated display. Both are now required in the card.
- Displays. Each display is on separate lines, as `$$`, then `\begin{equation}`, the formula with its punctuation, `\end{equation}`, and `$$`. This form is now written out in the card.
- Definition sign and transpose. He writes `\coloneqq` (eight notes) and `^T` (two notes). In the registry, `:=` and `^\top` were set for vault notes, on the claim in the audit that `\coloneqq` is missing from MathJax, which I did not check and which is at odds with his notes. The transpose is now set to his `^T`. For the definition sign he chose to check the rendering first.
- Bold. He bolds a single key word for emphasis ("If **any** Floquet exponent has **positive** real part", "its **total energy**"). Under core rule 14 bold had been limited to warnings everywhere, while in his decision of 2026-10-11 he set that limit for chat. Under the rule bold is now limited in chat only, and bold labels are banned everywhere.
- Opening glosses. In about a dozen notes he opens with a noun phrase rather than a sentence ("The larger body in the CR3BP.", "Constants used to normalize the equations of motion for the CR3BP."), in the manner of a glossary. On his decision of 2026-10-13, this opener is now permitted in the notes card for concept notes, while elsewhere core rule 8 is still in force.
- A colon before a display. In his note on conservative systems he leads into a display with a colon, in "doesn't vary over time:". He banned this in his decision of 2026-10-11, and the rule is kept.

Two smaller observations, left as they are: "whilst" is still in one note next to American "analyzed", and in one note "secondary" is defined as "the larger body", a slip copied from the note on the primary.
