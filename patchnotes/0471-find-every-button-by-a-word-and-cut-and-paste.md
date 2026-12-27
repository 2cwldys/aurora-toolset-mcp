# Update 471: Find every button by a word, and cut and paste

2026-12-27 · follows [update 470](0470-the-tables-of-the-game-in-our-toolset-and-a-look-i.md)

## What changed

- **Ctrl+K** opens one list of all that you can do right now. Type a word such as "night" or "compile", and Enter does it. What fits the thing you have chosen stands first, each with its key.
- **Ctrl+X** cuts, and **Ctrl+V** puts it down elsewhere, also in another area and also several things at once. A chest keeps its lock and all that lies in it.
- A door has the button *Turn around*: its other side comes to the front.


## What it does for you

You no longer need to know where a button is, only what you want. And whatever stands in the wrong room moves to the right one with two keys.


## Good to know

- What you cut stays where it is until you have put it down, so nothing is lost if you change your mind. One *Undo* brings it back.
- By hand our toolset now does 72 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- **Local agents** move things between areas with `do_steps` and two `set_properties`, and turn a door with `Facing`.
- **Pitfalls** one new: what was cut out could have been lost.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- All that one can do in one list, cut and paste, and a door that opens to its other side
