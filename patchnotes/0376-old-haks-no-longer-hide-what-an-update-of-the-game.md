# Update 376: Old haks no longer hide what an update of the game brought

2026-12-27 · follows [update 375](0375-arrows-stack-to-500-the-game-s-own-numbers-change.md)

## What changed

- **`check_haks` holds each table of a hak against the game's own one.** A pack from before an update of the game has the table as it was then. The game takes it whole, and all that came later is gone. Nobody told you so far.
- **`merge_2da` puts both together,** also if only one hak has the table. The rows of the pack stay as they are, and those that it lacks come from the game.
- Also told: rows that are empty where the game has something, columns that only the game's table has, a new row with the name of another one, and new rows in places where the game's next update may put its own.

## What it does for you

"Half of the new placeables are missing since I took this hak" has an answer: which table it is, at which row it ends, and the call that mends it.

## Good to know

- The hak of somebody else stays as it is. What is put together goes into one of your own, above it.
- Which rows the makers of other packs use by habit isn't known here. Only what the game's own tables keep free is.
- **Local agents** have both tools, and the answer names the call to make next.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md), under "Files and haks": "Nothing is broken", and the things of the last update are gone.
- **Wiki** small: [Haks, your own and others'](../aurora_mcp/study/haks.md) says what `check_haks` holds against the game's own tables

## Commits in it

- Engine: check_haks finds tables that hide what an update of the game brought, and merge_2da mends them
