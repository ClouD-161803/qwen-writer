# Comments card

Read this card together with the core rules in `SKILL.md` for code comments, Doxygen blocks, and docstrings in C++, Python, pybind11 bindings, and TypeScript. Write tests by the same rules as the code under test.

## What goes in a comment

- Say what cannot be read from the code, e.g. why it does something, the units, the frame, the valid range, an invariant, or the source equation or paper. Leave out comments that restate the code.
- In Doxygen and docstrings, state the contract (preconditions, return value, units, frame, and failure modes) and leave the mechanism to the code.
- Name the variable or function a comment is about: "// divisor_guard must be a positive absolute bound on |delta|", rather than "// the guard is".
- Give an off-screen referent its location: "the zero-radicand branch in RK54's step-size update".
- In API documentation, name the owner or caller: "which the owning integrator adds to its count of equation-of-motion evaluations".
- Keep history and ticket narration out. Write a ticket ID only in `TODO(ABC-NNN)` with its removal condition, or in a regression test to identify the report it reproduces. Write a commit hash only in a regression test, to pin a value to the commit it was taken from.
- Spell out repository names and tooling terms. Field acronyms such as CR3BP and STM are left bare per `vocabulary.md`.
- Use field verbs ("continue" a family, not "walk") and name a check by what it tests rather than calling it a "guard".

## Form

- In a one-line `//` comment, split clauses with a full stop and continue in lowercase (`// a. b`). Start a continuation line with `// ` exactly. Doxygen blocks and docstrings use capitalized sentences.
- Write `@brief` as one line in the third person or as a noun phrase, in about 15 words at most.
- Write math as `\f$ ... \f$` and `\f[ ... \f]` in Doxygen, and as `:math:` in pybind11 and Sphinx docstrings. In `//` and `#` comments, use code names or words. Do not write Unicode Greek letters or symbols in any comment.
- State units in prose after "in" ("in km", "in rad", "nondimensional"), never "(km)" or "[km]".
- Cite a paper at first mention in a file as a Markdown link to its DOI with a bare year, `[Jorba et al. 2020](https://doi.org/10.1007/s10569-019-9940-2)`, and as plain text afterward without parentheses around the year. In Sphinx docstrings, use reStructuredText: `` `Jorba et al. 2020 <url>`_ ``.
- Wrap comments, Doxygen, and docstrings at about 100 columns. One paragraph per line applies to Markdown, not code.
- Keep the article at the start of a docstring summary ("The bundled browser runtime."). Use the serial comma in lists of words, not in lists of numbers ("families 7, 8 and 11").
- Take symbols from `notation.md` (primary and secondary, $\rho_1$ and $\rho_2$, the mass ratio $\mu$, and $\mathcal{L}_1$ to $\mathcal{L}_5$).
- Do not write banner lines of repeated characters.
- Leave existing comments alone unless you rewrite the code they describe.

## Before and after

Each before below is paraphrased from a comment in an astrodynamics library with its defects kept and wording changed, and identifiers in the afters are invented. Any semicolon in an original is shown as [semicolon].

### A one-line comment leaning on "the"

Before:

```cpp
// fill the recorded family (half-orbit corrector, hence the 2 [semicolon] no first integral)
```

After:

```cpp
// full periods are stored in member_periods_. the corrector stops at the half period, thus each
// period is twice its time of flight. the ER3BP does not have a first integral, hence
// member_energies_ is left as NaN
```

The two members written on the next lines are named directly, each telegraphic parenthetical is expanded into its reason, and the semicolon becomes a full stop with lowercase continuation.

### A Doxygen brief built on a coined word

Before:

```cpp
/**
 * @brief Internal helper applying the jump guard to a converged step, rejected as a leap to another arm
 */
```

After:

```cpp
/**
 * @brief Tests whether a converged continuation step changed the state far more than the previous step.
 *
 * A step counts as a jump, and is rejected, when its largest state change exceeds
 * jump_ratio_limit times that of the previous step. It is not part of the public interface.
 *
 * @return true if the step jumped
 */
```

"Jump guard" and the duplicate term "arm" are replaced with what the function tests, and "Internal" becomes a full sentence.

### A docstring with ASCII math

Before:

```text
Returns a1, a2 of s^4 + a1 s^3 + a2 s^2 + a1 s + 1 = 0. A PCR3BP orbit sits on a2 = -2 a1 - 2.
```

After:

```text
Returns Broucke's stability coefficients :math:`a_1` and :math:`a_2`, i.e. the coefficients of
the characteristic polynomial :math:`s^4 + a_1 s^3 + a_2 s^2 + a_1 s + 1`. A periodic orbit of the
PCR3BP lies on the line :math:`a_2 = -2 a_1 - 2`.
```

The math uses `:math:` with real subscripts, the coefficients are named in words before their symbols, and PCR3BP stays bare.
