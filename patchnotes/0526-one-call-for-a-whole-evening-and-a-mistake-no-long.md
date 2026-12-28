# Update 526: One call for a whole evening, and a mistake no longer stops the rest

2026-12-28 · follows [update 525](0525-clearing-a-crypt-is-a-hunt-and-a-place-without-a-f.md)

## What changed

- **An agent sends a whole evening in one call:** an inn with its people, a sword, a forest with a camp, a crypt and the quest that leads there. The module is opened once for all of it.
- **One step that can't be done no longer stops the others.** You read which one it was and why, and only that one is sent again.
- **Nothing is taken away after something went wrong.** When a chest shall move and the copy fails, the chest stays where it is.
- **Long answers are a fifth shorter**, so a small local model has more room for your wish.

## What it does for you

You wait less, and a slip in the seventh thing doesn't cost you the three after it.

## Good to know

- A new inside without rooms gets an empty hall when something shall stand in it. Before, there was only wall.
- To understand what somebody shall do (*"the cook stands at the stove"*) takes less time in an area with many things.
- You say something while it works? It stops after the step that is at work, as before.
- **Local agents** read `9 of 10 steps done. NOT DONE: step 3.` and send that one again. The local agent does it by itself. A library says in its `asides.txt` what is only an aside in the answers of its tools.
- **Pitfalls** four new ones: a step that cost all the others, a new inside that was all wall, patterns that were built anew after each chest, and ten answers that all said the same.
- **Wiki** system: a new part "All of it in one call" in [A long wish, made whole](../aurora_mcp/study/long_wish.md)

## Commits in it

- A step that fails no longer stops the others of do_steps
- Many tools at once answer in short, and a sentence about people is understood sooner
- The wiki tells how a whole evening goes into one call
