# Update 40: Fewer tokens

2026-12-24 · follows [update 39](0039-people-from-one-sentence.md)

## What changed

- **Pictures show only what is new.** After an action the agent gets the window that opened or the parts that changed, not the whole toolset each time. `look` still shows everything.
- **No picture of a half loaded area.** The picture waits until the toolset is done.
- **Shorter descriptions of the tools.** What only matters for some jobs is read when it is needed, with `guide` and the tool's name.
- **Saving answers in one line:** what is new, changed or gone. Before, it listed every area and every script each time.
- **Lists are small tables:** objects of an area, monsters, chests, links and door slots.
- **"Tom the miller, fat, with a gray beard"** is now called Tom the Miller. "Tom, a fat miller" works, too.
- **The local agent** sees all new parts of a picture, not only the first one.

## What it does for you

Your agent gets further before it reaches a limit, and it answers sooner. Working step by step in the toolset's windows costs about a third of the tokens for pictures that it cost before, and a talk starts about 15 percent lighter.

## Good to know

- Nothing is checked less than before. The checks read the saved module, not the pictures.
- In fast mode answers come without pictures, as before.
