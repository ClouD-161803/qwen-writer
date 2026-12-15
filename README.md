# qwen-writer

Good models suck at writing.

I conjecture this is due to the amount of fine-tuning that gets hammered into their weights to make them good at code.

I have invested a disgusting amount of time into trying to fight against this on the frontier models I use in my day to day work.

I have failed. And I think this is a loosing battle.

Instead, I have taken examples of _my_ writing, and fine tuned a small Qwen model to be good at this one job.

## Is this even a good idea?

Yes.

I believe humans should write prose meant to be read by other humans by hand. I hope it is clear this is my practice, too.

I also tend to write out my AGENTS.md files by hand, in hope they will positively influence the writing style of my agents (or at least not make it worse). I have also [banned code comments](https://x.com/poteto/status/2110149626133438732) across all of my repositories.

However, as projects scale, there is an increasing number of text that is required in unexpected places, such as UI readouts, various AI-facing markdown files, docstrings, PR bodies, issue bodies, _et cetera_.

It is not realistic to expect a single human to keep writing all of this by hand. And if you think it _is_ realistic, you are likely not shipping enough code.

I have tried to let frontier models draft this prose, and found myself constantly deleting and rewriting everything from scratch. That means I spent more time on the task than if I had written it myself in the first place.

This is why I started this project. I believe you should at least be able to have an admissible first draft.

And, if you are lucky (or use this project), you might even be happy with it.


_Claudio_
