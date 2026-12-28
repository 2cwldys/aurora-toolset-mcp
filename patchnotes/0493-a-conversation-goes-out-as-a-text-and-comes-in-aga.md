# Update 493: A conversation goes out as a text and comes in again

2026-12-27 · follows [update 492](0492-a-script-is-chosen-from-a-list-instead-of-written.md)

## What changed

- *As a text*, above a conversation, writes all of it into a file that any program for texts opens. Each line stands behind its number, and colors have their names.
- Read in again, only what is other changes. A new number such as `[1.3]` becomes a new line, a line that is missing stays, and one *Undo* takes all of it back.
- What the window says after a step no longer names tools that only an agent can use.

## What it does for you

A long talk can be proofread in your word processor, or translated by a friend who has neither the game nor a toolset.

## Good to know

- Leave the numbers as they are: they say which line is meant.
- Scripts, sounds and journal entries of the lines aren't in the text, and stay where they are.
- **Local agents** read one in with `set_properties("conversation > NAME", {"Read In": text})`.
- **Pitfalls** one: a person read which tool an agent should take now.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A conversation goes out as a text and comes in again
