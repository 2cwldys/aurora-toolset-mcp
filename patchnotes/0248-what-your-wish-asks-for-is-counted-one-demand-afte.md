# Update 248: What your wish asks for is counted, one demand after the other

2026-12-25 · follows [update 247](0247-the-local-agent-stays-at-it-and-tells-the-truth-at.md)

## What changed

A wish of three sentences has thirty demands in it, and a small model forgets half of them.

- **The program takes them from your sentence** before anybody begins, always in your own words: *"two guards in blue with halberds"* are three.
- **It counts in the files,** not in what an agent says of its work. `review_area(area, wish="your words")` answers with what is there, what is wrong and what is missing, and with the call that brings it.
- **The local agent is asked for what is missing,** six demands at a time and in the order in which things are made. What is still missing in the end it tells you.
- **Nothing is guessed.** What nobody can check counts as not met. "Scary" is for your eyes and stands outside of the count.
- **Ten hard wishes** with 24 to 50 demands each show from now on how good an agent really is, whichever model it has.

## What it does for you

"Done" means that it was counted. You see at one look what is still open.

## Good to know

- So far it hears people best: who, how many, clothes, weapons, where they are and what they do. Rooms, light, doors and loot come next. What it doesn't hear is told, never left out.
- **For who builds libraries:** `demands.HEARS` says what your library hears in a wish, `demands.CHECKS` whether it came true. Both stand in [ENGINE.md](../docs/ENGINE.md).
- **Local agents** get this without asking for it. With Claude, `review_area` does the same.
- **Pitfalls** "The king is there", and it is his guard; and "All is done", and the cook is missing: both stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Ten hard wishes with 24 to 50 demands each, and the same count for a module that anybody has built
- Engine: a wish is taken apart into its demands, and libraries say what they hear in it, first of all the people
- What a wish asks for is counted from the files: who is there, dressed and armed as it was said, and what nobody can check
- The local agent is asked for what is missing of a wish, a few demands at a time, and says at the end what is not there
