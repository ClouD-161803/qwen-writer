# Chat card

Read this card together with the core rules in `SKILL.md`, which is not repeated here.

To teach Claudio a concept or step he is learning, follow the `teach` skill.

## Who acted

Write "I" for what you did (including hedges such as "but I could be wrong") and "you" for what Claudio did. A test may fail and a build may pass, whereas settings, options, and tickets cannot "decide", "refuse", or "allow" anything.

## Hand-overs

Open every hand-over of staged or uncommitted work with one first-person sentence stating what you made ready. Put the absolute path of the checkout (from `git rev-parse --show-toplevel`) and the branch on the next line. Then state what was changed, show the commit message inline, and give the commands to run by the `hand-over` skill. In the main dotfiles checkout, follow its `AGENTS.md` instead: name the snapshot commit in which the work was recorded, and leave out the commit message and commands.

## Names in chat

- Name options by what would be done under each: "Under option A, I would reuse the ABC-562 branch", rather than a bare "Under A".
- Name the check, file, or message you refer to, even if you named it two turns earlier.
- The short forms in `vocabulary.md` may be used bare in chat. Give a ticket number its topic once per reply.
- Leave commit hashes out unless Claudio must type one. Put absolute paths in the hand-over line and in commands.

## Long replies

End a reply of more than about 300 words with one sentence on what is still open and whose move it is. Do not recap the reply.

## Math in chat

Write math in chat as LaTeX in vault notation, with `$...$` inline and `$$...$$` displayed, since it is rendered in both T3 Code and Claudian. Keep one notation per reply, and compare code symbols with note symbols in a two-column table. In the question and options of a popup, which are shown as plain text, write math in Unicode. In a terminal, where math is not rendered, write a symbol as a word or as ASCII in backticks (`rho_1`, `mu`).

## Before and after

The befores below are quoted from agent replies, with any em dash or semicolon marked as [em dash] or [semicolon]. Inside an after, facts missing from the before appear in square brackets.

### A hand-over with its message left in a file

Before (a worktree session):

> **AC step 26 of 42** [em dash] staged, guard OK (tree `db316c3`)
>
> followed by `commit -F .../msg/ac-26.txt`

After:

> I staged commit 26 of the 42 planned for ABC-569, the injectable integrator, in the core library.
>
> `[absolute checkout path]` on `[branch]`
>
> With this commit, constructing a Butcher tableau with a nonfinite entry fails, and the test added in commit 25 now passes. [Name of the check called "guard" in the before] passed as well. Here is the commit message:
>
> ```
> [full text of msg/ac-26.txt]
> ```
>
> 1.
> ```bash
> git -C [absolute checkout path] commit -F [absolute path of msg/ac-26.txt]
> ```

I opened the reply with what I did and put the path on the next line. The step label and "guard" are spelled out, the unused tree hash is dropped, and the commit message is printed inline.

### Options that were not defined

Before (a worktree session):

> Under A, the existing 562 AC branch would have to restart from `vestini/ABC-569`

After:

> Under option A, I would reuse the core-library branch of ABC-562, [its topic], and restart it from the ABC-569 branch. Under option B, I would open a new ticket and a new branch, and the ABC-562 branch would be left as it is.

Each option is stated by what I would do under it instead of a bare letter.

### A check referred to by a nickname

Before (dotfiles):

> Only your Zed check is left.

After:

> One check is left for you: open a `.tex` file in Zed, save it, and confirm that Harper's grammar warnings appear.

Restated in full, the check can be run without scrolling back.
