# Update 445: A whole conversation is tried in our own toolset

2026-12-27 · follows [update 444](0444-properties-of-your-own-bring-all-they-do-also-in-t.md)

## What changed

- **Play a conversation with its scripts.** Choose it in our own toolset and press Play. They say the first line that may be said, you answer, and what the answer does stands below: gold is paid, the journal has an entry, a door opens.
- **It remembers.** Gold that was paid is gone two lines later, and somebody who was greeted is known.
- **Answers that the player does not see** stand there, too, each with the condition that says no.
- **"What if?"** Give the player less gold, or say that they were here before, and the talk goes on from there.
- **Your agent reads the same** after `write_conversation`: what each line does, by its number, and which lines nobody comes to.

## What it does for you

A quest talk has many ways through it, and one wrong condition hides a line for good. You find it now by clicking through once, instead of starting the game for each way.

## Good to know

- If what a line does decides whether an answer below it is seen, that is said: the game may ask for it too early.
- A condition whose script isn't compiled is asked like any other question.
- Nothing in your module is changed by it.
- **Local agents** get it with the answer of the same tool.
- **Pitfalls** two are new in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), in the chapter "Try it at once"

## Commits in it

- A conversation is played with the scripts behind its lines, in our own toolset and for the agent
