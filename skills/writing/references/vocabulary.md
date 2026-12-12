# Vocabulary list

The short forms that may stay bare by surface are listed below, referenced by core rule 7 of `SKILL.md`. Spell out any short form missing from these lists at first use.

## Bare in chat

Claudio uses or approves these short forms, which may stay bare in a reply to him:

| Short form | Meaning |
|---|---|
| CR3BP | circular restricted three-body problem |
| ER3BP | elliptic restricted three-body problem |
| BCR4BP | bicircular restricted four-body problem |
| STM | state transition matrix |
| EOM | equations of motion |
| DU | distance unit, the distance between the primary and the secondary |
| TU | time unit, their orbital period divided by $2\pi$ |
| VU | velocity unit, DU divided by TU |
| PR | pull request |
| NRHO | near-rectilinear halo orbit |
| SPICE, SNOPT, `GIT_TAG`, ctest | names of tools, left unexpanded |

In chat, give a ticket number its topic once per reply (e.g. "ABC-569, the injectable integrator") and leave it bare afterward. Write a commit hash only when Claudio must type it.

## Spelled out in shipped docs and comments

In shipped docs (Doxygen, docstrings, comments, READMEs, and Sphinx pages), write these out:

- PR is written as pull request at first use.
- Ticket numbers appear only in `TODO(ABC-NNN)` with a removal condition, or in a regression test identifying the report it reproduces.
- Commit hashes appear only in a regression test to pin a value to the commit it was taken from.
- DU and TU are defined once per file and used afterward after "in".

## In notes

Spell out each repository name and acronym at first use, then use the short form. Give a ticket number its topic at first mention in a project note, and keep ticket numbers out of `atlas/concepts`.

## Field acronyms

CR3BP, ER3BP, BCR4BP, PCR3BP, STM, and EOM are standard field terms. In notes and papers, spell each out once ("the circular restricted three-body problem (CR3BP)") and leave it bare afterward. In docstrings, Doxygen, and comments, leave them bare.

In TyCHO, the web terms HTML, CSS, JSON, API, URL, DOM, SVG, GPU, CPU, WebGL, MP4, and H.264, along with sdist and wheel, are field terms and stay bare in pages, comments, docstrings, messages, and commit subjects.

## e.g. and i.e.

Keep both bare on every surface, without a comma after either. Write "e.g." after a general claim before one or two concrete cases (a named system, test, source, number, or code token), and "i.e." to restate a loose phrase as the exact condition, set, or consequence.

They usually open a parenthesis, as in "(e.g. for close approaches, high eccentricity in inertial frames)" and "(i.e. how many half-spaces there are in total)", or follow a comma in running text, as in "for some $[m]$, i.e. the half-space associated with stalling becomes inactive." In a ticket body, you may open a sentence with lowercase "e.g." before output or a plot. Two paraphrased ticket examples:

- "There is more logic for orbital elements that should also be updated (e.g. singularity checks), but it is not part of this fix."
- "the error check runs on the squared relative error, i.e. a tolerance of 1e-10 behaves like 1e-5."

"For example" and "such as" are fine as well, without replacing every "e.g.".

## Always defined, everywhere

Tooling terms, session labels, and words coined by agents are defined at first use in every text, chat included, or replaced with what they mean.

- Tooling terms: harness (the program that runs a model, e.g. Claude Code, Codex, OpenCode, or Antigravity), worktree set, gate, hook, output style, Sandbox, NRP, and the snapshot daemon.
- Session labels: step numbers, option letters, plan item codes such as A4 or B8, and names of other sessions.
- Agent artifacts, i.e. the brief, the kit, the orchestrator, and the implementer. Do not mention these in a note at all.

## Words to replace

| Instead of | Write |
|---|---|
| walk (a family) | continue |
| guard (a check or a bound) | the name of the check, or what it tests |
| drain, park, land | the verb of the field, or merge for a branch |
| pin, for anything but the `GIT_TAG` line in `src/CMakeLists.txt` | set or fix |
| the primaries, the larger primary | the primary and the secondary |
| mass parameter (for $\mu$) | mass ratio |
| exactly, precisely, crucially | delete the word, and make the statement itself precise |

## Habits to vary

Each phrase below is fine once. Repeated across a text, it seems machine-made, and replacing it everywhere with one fixed substitute is not better either. Rotate among the alternatives, and pick the one that fits the sentence.

| Habit | Alternatives |
|---|---|
| ", so" for a consequence | thus (at the start, mid-clause, or "and thus"), therefore (usually mid-clause, "The CR3BP system is therefore Hamiltonian."), hence, consequently, meaning that, since or because before the cause, "For this reason", or a full stop |
| "that X" pointing back at the previous sentence | this X, these X, the above, the same X, the preceding two, or the name again |
| a bare "this" used for a ticket ("this lands first") | this ticket, this fix, or the ticket number |
| "its own", "X's own" | drop it, or name the owner ("the variable bounds of the Moon leg") |
| "no X", "none", "nothing" for absence | a negated verb: "it does not hold trajectories", "do not write Unicode", "I did not find either". In one Jira body the sentence was "so it amplifies the round-off of the new step and no pin covers it". Claudio would have written "so the round-off of the new step is amplified, which is not covered by any unit test assertion at this stage but was instead verified manually" |
| "X, never Y", "X, not Y" | state X, and add Y only when the contrast is the point |
| a thing doing a human act ("ABC-188 adds", "the README says", "`Body` gains", "the hook refuses") | the person who acted ("with ABC-188 I added"), the passive ("the request is refused"), or the literal act of the code (declares, returns, calls) |
| ownership given to a thing ("the loop and every default are `AdaptiveRK`'s") | the relation in the code: inherits from, is defined in, is set by |
| "names" meaning mentions, lists, or specifies | lists, gives, specifies, "is called", or the person ("I listed") |
| "sit", "sits", "live" for where a value or quantity is ("the errors sit at the rounding floor") | is, are, "are of the order of", or "lies at" for a point in a space ("the primary lies at $x = -\mu$") |
