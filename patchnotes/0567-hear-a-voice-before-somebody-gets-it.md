# Update 567: Hear a voice before somebody gets it

2026-12-28 · follows [update 566](0566-a-map-to-hand-out-to-your-players.md)

## What changed

- **"Let me hear voices for a gruff dwarf"**: your agent puts the voices that fit on the preview page.
- You play the greeting, the battle cry, and what is heard when they strike, are hurt or die. Each has its own button.
- Press *Take it*, and your agent gives that voice to whom you meant.

## What it does for you

You choose a voice with your ears, and not from a list of names.

## Good to know

- If no voice fits all your words, those that fit best come, and the answer says so.
- By hand it is the round button in the list of a *Sound Set*, as before.
- **Local agents** call `find_sounds("voices of a gruff dwarf")`, or any words with `where="voices"`. What a line begins with goes into `{"Sound Set": "..."}`.
- **Pitfalls** none: nothing went wrong that others could run into
- **Wiki** feature: [Sounds from a sentence](../aurora_mcp/libraries/sounds/study/sounds.md), under "A voice for somebody"

## Commits in it

- A voice is heard before somebody gets it, for an agent, too
