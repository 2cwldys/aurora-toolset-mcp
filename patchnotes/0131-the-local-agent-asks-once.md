# Update 131: The local agent asks once

2026-12-25 · follows [update 130](0130-what-is-new-is-shown-first.md)

## What changed

- **It shows all of your wish first, asks "Shall I make it as the preview shows it?" once, and makes it after your yes.** The program does that, not the model, so no model can forget it.
- **Your yes goes in the window or on the page,** whichever you are at.
- **Anything else you say is a change of the wish.** It goes on from what is shown.
- **What couldn't be made** is given back to the model, and only that.

## What it does for you

With a small model a whole room is right or wrong on one page, before anything of it is in your module.

## Good to know

- "Forget it" drops what is shown. `/new` and `/quit` do, too, and say so.
- **Local agents** gain the most here: the model has fewer steps to think of, and no more questions in the middle of a wish.

## Commits in it

- The local agent shows a whole wish, asks once and makes it after the yes
