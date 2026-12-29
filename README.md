# qwen-writer

Good models suck at writing.

I conjecture this is due to the amount of fine-tuning that gets hammered into their weights to make them good at code.  
I have invested a disgusting amount of time into trying to fight against this on the frontier models I use in my day to day work.

I have failed. And I think this is a loosing battle.

Instead, I have taken examples of _my_ writing, and fine tuned a small Qwen model to be good at this one job.

## Is this even a good idea?

Yes.

I believe humans should write prose meant to be read by other humans by hand.

I hope it is clear this is my practice, too. I also tend to write out most of my AGENTS.md files by hand, in hope they will positively influence the writing style of my agents (or at least not make it worse). I have also [banned code comments](https://x.com/poteto/status/2110149626133438732) across all of my repositories.

However, as projects scale, it would be nice to at least have a good starting first draft from agent-written text in places such as UI readouts, tooltips, various markdown files, docstrings, PR bodies, issue bodies, _et cetera_. I have tried to let frontier models draft this prose, and found myself constantly deleting and rewriting everything from scratch. That means spending more time on the task than if I had written it myself in the first place.

This is why I started this project.

_Claudio_
