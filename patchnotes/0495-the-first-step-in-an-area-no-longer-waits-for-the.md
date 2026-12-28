# Update 495: The first step in an area no longer waits for the game's tables

2026-12-28 · follows [update 494](0494-the-options-stand-in-a-window-of-our-toolset.md)

## What changed

- While you only look at an area, our toolset reads what your next step will need: the tables of the game, the ground, and the creatures of an encounter that is in your hand. So the first thing you put somewhere no longer waits for that.
- The game's tables are read faster in all that this project does, for agents too.
- If the engine behind the window ends by itself, the next one opens the same module again, and you go on where you were.

## What it does for you

Steps in the toolset feel even from the very first one on.

## Good to know

- It gives way as soon as you click or type, and it rests while a game runs or your agent builds.
- If a module makes the engine end each time, the next one begins without it, so it doesn't go round in circles.
- **Local agents** need nothing new.
- **Pitfalls** two: the graphics card has to be made ready for the way something is really drawn, and tests that were only green while nobody played.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: A table of the game is read five times as quick, and gives the same
- Engine: What the next change will need is got ready in small pieces, for a window that asks while nobody clicks
- Work in progress: the window gets the first change ready while somebody only looks
- The test of the window clicks on a part of the page, for whoever listens there asks what was clicked
- Work in progress: the graphics card is ready for the pale creatures of an encounter, too (not run yet)
- When the engine of the toolset dies, the next one has the same module and is ready again by itself
