# Update 623: Play it in the game: Neverwinter Nights starts with your module at one press

2026-12-29 · follows [update 622](0622-no-throne-cart-or-well-has-a-piece-in-the-air-any.md)

## What changed

- ***File > Play it in the game*** starts Neverwinter Nights with your module as it is now, like *Test Module* in the Aurora toolset. It stands behind **Hand over**, too.
- **Play it** takes the first one of your characters. **Choose a character** shows you all of them first.
- **You go on building meanwhile.** What you change is in the game once it loads the module anew.

## What it does for you

Press **Hand over**, then **Play it in the game**. A small window says what will happen before anything starts.

## Good to know

- Is the game open already, no second one starts: you read where your module stands in it.
- A hak that is missing is named before the start, for the game would let nobody in without it.
- The game is never closed from here.
- **Local agents** `show_in_game("play")` or `show_in_game("choose")` starts it. The user is asked before each start
- **Pitfalls** [A test that starts the user's game](../docs/PITFALLS.md)
- **Wiki** feature: [Our own toolset](../aurora_mcp/study/toolset.md)

## Commits in it

- Play it in the game: one press, and Neverwinter Nights starts with the module
