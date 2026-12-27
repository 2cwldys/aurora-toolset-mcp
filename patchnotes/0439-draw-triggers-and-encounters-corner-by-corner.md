# Update 439: Draw triggers and encounters corner by corner

2026-12-27 · follows [update 438](0438-building-is-a-quarter-faster.md)

<!-- together: the window draws what the engine lays, and neither can be tried without the other -->

## What changed

- **Choose a trigger or an encounter in the palette and click its corners on the ground.** A line follows the mouse and the place of each corner is written beside it. Enter or a double click closes it, Backspace takes the last corner back, Esc puts it away. A line that would cross itself is refused at once.
- **For an encounter you click where its creatures shall appear after that.** Each spot is a square on the ground. If nobody can stand there, it says so.
- **What is there already can be drawn anew**: choose it and press "Draw it anew". Its scripts, its creatures and its name stay.
- **Encounters of the palette can be laid by words, too**, by every agent: `place` with kind "encounter", its corners and `spawns`. So far they stood where they were put, without an outline.
- A copy of a trigger or an encounter goes where you click. Before, it was refused.

## What it does for you

"Goblins come out of the woods when somebody walks down to the water" is seven clicks: four corners, Enter, two spots. You see both on the ground before anything is written, and one Undo takes all of it back.

## Good to know

- Of the spots where creatures appear, the game takes the one that is farthest from whoever walks in.
- What a step on it runs stands in its tab Scripts, as before. New blueprints of triggers and encounters can't be made in the window yet.
- **How long it takes:** a change is on the screen after about 0.2 to 0.4 seconds. The very first one after a module was opened takes about 1 to 1.5 seconds, for then the engine reads the tiles and the tables of the game.
- **Not seen yet:** the drawn ones in the Aurora toolset and in the game, and Linux. In the window they were drawn with the installed game in a real browser, also in a slowed one, and by a test.
- **Local agents** lay encounters with `place`, as every agent.
- **Pitfalls** one, with a test, in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), "Draw a trigger or an encounter"

## Commits in it

- Engine: Encounters of the palette are laid corner by corner like triggers, and both can be drawn anew
- Draw triggers and encounters corner by corner in our own toolset, and click where creatures shall appear
