---
name: writing
description: 'Use before writing or editing a vault note, a Markdown document, a code comment, a Doxygen block or a docstring, a commit message, a Jira body, a brief, or an instruction file. Use it as well before writing any math, and when briefing a subagent that will write such text. Use it also on "write a note", "add a comment", "document this", "write the docstring", "rewrite this in my style", "does this sound like me", and "fix the wording".'
---

# Writing

These are Claudio's rules for writing. The core rules below apply everywhere and are cited in the cards as "core rule N". Read only the reference card for the surface you are writing.

## Core rules

1. Use the most plain vocabulary required to get the point across.
2. Write for a reader who does not have any of your session context.
3. Spell out obscure words at their first mention in every text, replacing labels you coined (e.g. variant A) with what it means.
4. AVOID, at all costs, anthropomorphisms: people have agency, things DO NOT. Say who acted: "I" for what you did, "you" for what Claudio did. Things (like tickets, files, classes, rules, steps, sentences, or explanations) may be the subject only of "is", "become", or passive verbs that do not give them agency. Passive verbs can still give agency (BAD: "the function is held by this file". GOOD: "the function can be found in this file"). Write "With ABC-188 I added two interfaces" (GOOD) rather than "ABC-188 adds two interfaces" (BAD). Write "the integration loop is defined in `AdaptiveRK`" (GOOD) rather than "`AdaptiveRK` owns the loop" (BAD). Apply this to possessives and other verbs that are easy to miss, such as sits, carries, covers, lists, names, teaches, and reports. Never write "hold" or "draw" in any form. Write "X contains Y", "X has Y", or "Y is in X" in place of "X holds Y", and "display" in place of "draw". Extremely common uses of a thing as the subject would be OK, such as "function X returns", "Figure X shows", and "paper X proves", but in general it is safer to avoid the construct altogether.
5. Introduce something new with "a", "a new", or its bare name, and keep "the" for what the reader can already identify. Prefer using plurals to articles (BAD: "a list, a rule, or a comment is chosen...". GOOD: "lists, rules, or comments are chosen..."). Commit subjects do not take an article ("add BCR4BP python binding"). If a stranger could not tell what "the X", "this X", or "it" means, write the name or the location. For instance, a particular test orbit takes "a" ("a 9:2 NRHO"), and a mathematical object takes "the" only once it is unique ("the optimal solution").
6. Point back with "this X", "the above", "the same X", or the name again, rather than "that X".
7. Spell out acronyms and tooling terms at first use, apart from those on the vocabulary list in the `writing` skill. Field terms may stay bare, but every symbol is defined.
8. Put the answer, result, or decision first. Say where each number comes from and whether you checked each claim.
9. Write complete sentences with articles, one claim each, in place of arrows, "+", noun stacks, or "Label: fragment" chains. Keep most sentences near 20 words. Exceed 40 only rarely in notes and papers, and never in chat, comments, or instruction files.
10. Join clauses with a full stop or a conjunction, never a semicolon. Vary how a consequence is joined (thus, therefore, hence, since, meaning that), and keep "X, so Y" rare. Use "e.g." and "i.e." as the vocabulary list describes.
11. Replace em dashes with commas, colons, parentheses, or full stops, and do not substitute them with spaced en dashes or "--". Code, math, quotations, and en dashes in ranges or pairs (Earth–Moon) are exempt.
12. Express absence with a negated verb (BAD: "provides no", "no X can", "no test covers it". GOOD: "it does not provide", "it is not covered by any test"). Drop intensifiers such as "exactly", and keep "X, not Y" only when the contrast is the entire point.
13. Keep one name per thing, with clearly defined, field-specific terms (periodic orbit families are "continued", not "walked"), and vary constructions, because a phrase repeated as a habit ("its own", "... , so") reads as AI slop. Write the well-defined field-specific term in full every time (e.g. "the eye of the storm", not "the eye"), and replace metaphorical words that are NOT defined in the field and mean NOTHING by themselves with this term. Such words are floor, gate, fence, arm, anchor, cap, chunk, spike, band, slice (noun AND verb), dip (noun AND verb), park (verb), lag (verb), and "gap" without "between X and Y". Words like "branch", "stall", "jump", and "wave" can have field-specific definitions, so use them only in this context.
14. Describe the current state, since history goes stale. Leave out dates, session ids, and hashes unless the reader must act on one. Point at a branch by its name, never by the hash of its tip. Cite a commit only to pin down the one that changed something crucial, and then as a link to its page on Bitbucket or GitHub rather than a hash in backticks.
15. Write paragraphs, with lists for parallel items, tables for comparisons, and code blocks for anything to copy. Do not open a paragraph or list item with a bold label. In chat, use bold only for warnings.
16. Define each object in words before its symbol, at the cost of repeating the name ("pressure $p$ decreases", not "$p$ decreases"), and do the same for equations ("since the residual $r$ is zero", not "because $r = 0$"). Define each symbol at its first use. Lead into an explanation with a verb and without a colon, punctuate it, and define new symbols in a "where" clause ("where N is the degree of truncation").
17. Write American spelling, the serial comma, and closed "non" (nonzero), hyphenated only before a capital (non-Keplerian). In Markdown, write one paragraph per line.
18. Before writing anything other than chat (notes, comments, docstrings, commit messages, tickets, briefs, or instruction files), invoke the `writing` skill, and read its notation registry before writing math.
19. In chat, decide the kind of turn first. A status report or hand-over runs to about 120 words plus its command blocks. A factual answer gives the answer in its first sentence and stays within about 200 words. In an explanation, give the smallest complete answer first and the next layer when Claudio asks, and define every name. A reply under about 300 words does not have headers.

## Reference cards

| Writing | Read |
|---|---|
| a vault note, a README, a design note, or a Sphinx page | `references/notes.md`, plus `exemplars/concept-notes.md` for a concept note |
| a code comment, a Doxygen block, or a docstring | `references/comments.md` |
| any math, in any venue | `references/notation.md` |
| an explanation in chat, a long chat reply, or a brief for a subagent that will talk to Claudio | `references/chat.md` and `exemplars/chat.md` |
| prose or math in a LaTeX paper | `references/papers.md`, plus `references/notation.md` for the symbols |
| an acronym or tool name you are unsure may stay bare | `references/vocabulary.md` |

The cards for private surfaces, such as the code of a project under a restrictive license or the corpus of Claudio's own texts, are not in this skill. If a private writing skill is listed in your instruction file, read the matching card of its table as well.

A card has not been written yet for commit messages, briefs, and instruction files. Follow the core rules and the skill for each surface (`commit-sequence`, `context-handoff`). Before handing over a skill, a tier, or an agent definition, run `bin/prose-lint --surface instruction` of the qwen-writer repository on it and fix every hit, since lint hits are not shown at write time.

## Drafting with qwen-writer

For public-facing UI copy, descriptions, Markdown amendments, and vault notes (never journal entries), gather exact facts from the code or sources and draft the prose with `bin/qwen-writer --register <notes|docs|ui|instructions|papers>` of the qwen-writer repository. Prefer fact-fed `--mode draft` over `--mode rewrite`, in which an existing draft is returned mostly unchanged. Verify every fact, symbol, and link against the sources and run `bin/prose-lint` on the result. If `bin/qwen-writer --check` exits nonzero, write directly under the core rules and the matching card above.

## A person as the actor (core rule 4)

Rewrite any thing-subject sentence whose verb is neither a copula nor a passive, using a person as the actor, a copula, or a passive without a thing after "by". Established idioms ("function X returns", "Figure X shows", "comments may cite") are acceptable.

| Before | After |
|---|---|
| "Nine of those folders hold only clones and build directories." | "In nine of the folders I found only clones and build directories." |
| "ac-02 landed on `vestini/ABC-557`." | "You committed ac-02 on `vestini/ABC-557`." |
| "ABC-352 gains a line." | "I added a line to ABC-352." |
| "The script sits beside this file, and it encodes the build order." | "The script is in the same directory as this file, and the build order is encoded in it." |
| "A factual answer gives the answer in its first sentence." | "In a factual answer, give the answer in the first sentence." |
| "The full integer is checked by the CZ column of Fig. 24." | "The full integer can be checked against the CZ column of Fig. 24." |

## Tiers and briefs

- State rules in an `AGENTS.md` tier without examples, since examples go stale as code changes. End a tier with a short good-and-bad examples section only when useful and the tier is still short, which is likelier in a repository tier than in the global or workspace tier.
- When briefing a subagent that will write text, pass the path of the matching reference file instead of restating the rules.
