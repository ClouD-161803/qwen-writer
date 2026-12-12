# Chat exemplars

Three agent replies that Claudio approved as models of a clear chat reply (C1 and C3 on 2026-10-13, C4 on 2026-10-15), each conformed to the writing rules, with a list of what was changed from the original after it. C4 is the model for an explanation, the kind of reply in which every name is defined and the length is not capped.

## C1. An order of work, with its reason first

Source: dotfiles session `2486f2ab`, 2026-09-17, answering whether a janitor upgrade should come before or after moving the vault and dotfiles.

> Before, and for a specific reason: I would use the upgraded janitor as the acceptance test for the moves.
>
> Both moves fail in the same way, silently. A symlink dangles, a path string in a script goes stale, a launchd job reads a folder that has been removed, or state keyed to the old path is kept by a harness. Today such failures are caught only by a one-off verification agent, like the one I ran after the cutover of [date and what moved]. If these checks are added to the janitor first, each move ends with one repeatable command instead of another bespoke sweep, and the result is checked again by the same command afterward.
>
> The order I would use:
>
> 1. Add the health checks that do not depend on paths. With them I would confirm that every instruction link resolves, the three repo excludes are present, vault-side links are gitignored, a retired path is not named in any tracked file, dotfiles and the vault are pushed, same-day files were not deleted by a tablet commit, and backup directories are not left over.
> 2. Generalize the janitor beyond one project with a small projects registry, i.e. one file listing each project's name, repo paths, vault folder, and journal heading, read by the janitor, the link script, and the journal script. With the registry in place the moves become cheap, because the vault path and the dotfiles path each become one line in one file instead of strings scattered across fifteen call sites.
> 3. Move dotfiles, then the vault, one at a time, running the janitor after each.
>
> In [the audit of date], the opposite order was argued for the registry, on the grounds that it should be written once against final paths. I think the audit's reasoning is backward. A registry exists so that paths are final in one place only, and writing it after the moves means doing both moves the hard way first.
>
> Keep out of step 2 the repo layout change floated in the same audit, i.e. folding `repos/`, `workspace/`, and `worktrees/` under a folder per project. With it, the wipe list of the snapshot script (the most dangerous code in the repo) would have to be rewritten, and the moves would not be helped. Leave it until after the moves, or skip it.

Changes from the original:

- The bold lead-ins on the three steps were removed, and the fragment list of step 1 was rewritten as a sentence in the first person.
- Things that acted like people ("the only thing that catches those", "the janitor owns those checks", "the same command keeps guarding", "the audit argued") were put in the passive or given "I".
- "No tracked file names a retired path" and the two other "no" clauses were rewritten with negated verbs, and "that reasoning" became "the audit's reasoning".
- The registry and the layout change are each restated exactly after an "i.e.", and "backwards" and "afterwards" were changed to American "backward" and "afterward".

Still doubtful: "the cutover" and "the audit" can only be understood from earlier turns, and the brackets are where I would date and name each one in a stricter version. "The three repo excludes" is not defined either.

## C3. A staged test commit in a hand-over

Source: a dykstra session, 2026-09-25, one of a run of commit-by-commit hand-overs of about 70 words each.

> I staged commit 5, three failing tests for the closed-form solves.
>
> `[absolute checkout path]` on `lti-solvers`
>
> In it I added 60 lines to `tests/test_lti_solvers.py`, in three tests:
>
> - `test_closed_form_stays_on_the_dykstra_path_when_the_resolvent_is_ill_conditioned`
> - `test_closed_form_fixed_point_is_solved_rather_than_inverted`
> - `test_oracle_jump_matches_dykstra_when_the_resolvent_is_ill_conditioned`
>
> They fail on the current code, with 17 failing subtests, as expected until the fix is in. Here is the commit message:
>
> ```
> test the closed forms and the oracle on Dykstra's path when I - A_m is ill-conditioned
> ```
>
> Commit 6 comes next. In it I will solve for the closed-form fixed point and resolvent instead of inverting I - A_m, and these three tests should then pass.

Changes from the original:

- In the opening I now say what I did, and the path was moved onto a separate line.
- The bold "Staged:" and "Next:" labels were removed, and "It adds" and "which turns these tests green" were given "I" as their actor.
- The hash of Claudio's previous commit was dropped, because he did not need to type it.

Still doubtful: I did not find anything doubtful in it.

## C4. An explanation that says what I will do

Source: a writing-style session, 2026-10-14, explaining why LaTeX did not render in T3 Code. It was one of two versions of the same reply, written under two drafts of the core, and Claudio picked it because in it the agent states what it will do instead of handing him the choice. Its facts are out of date, since T3 Code renders LaTeX in chat, and it is kept only for its voice.

> LaTeX does not render in T3 Code because neither of its chat views has math rendering turned on. From now on I will write symbols as words or as backticked ASCII in all chat.
>
> I checked both T3 Code views. The desktop app, version 0.0.46-nightly.20261013.3053, renders chat with react-markdown and its GitHub-flavored Markdown plugin, remark-gfm, but without a math plugin. It does bundle KaTeX, a library for typesetting math, but uses it only to draw Mermaid diagrams (charts written as text). The T3 phone app renders chat through a separate native Markdown component, and that component's math option is set to `enableMath: false`.
>
> The Claude desktop app works differently. Its ordinary chat renders `$...$` and `$$...$$` with KaTeX. Its Code tab always renders `$$` blocks, but it renders inline `$...$` only when a remote feature flag is on.
>
> I cannot tell which app will show a given reply, and LaTeX source would therefore reach you raw in some of them. Hence I write each symbol as a word or as backticked ASCII in every chat reply, e.g. "the mass ratio `mu`" or "the distance to the primary, `rho_1`".

Changes from the original:

- The closing offer to add a chat rule to the draft of the core was dropped, since it was relevant to the drafts only.
- "I recommend writing each symbol" became "I write each symbol", in line with the opening, where I already say what I will do.
- The two sentences on which app shows a reply were joined, and "Mermaid diagrams" was given a gloss.

Still doubtful: the second paragraph is dense for chat, because of the version number and the library names. The claim is based on them, however, and in an explanation every fact is to be kept.
