# Update 234: A module without an area no longer brings the same window again and again

2026-12-25 · follows [update 233](0233-a-building-for-your-tileset-is-shown-again-before.md)

## What changed

The toolset never saves a module that has no area yet. It only shows "A module must have at least one area to be valid", and that window came back 55 times in a row while an agent kept trying.

- **Things of your own may come before the first area.** A chest, a sword or a hak goes straight into the module file while the toolset is closed for a moment. Nothing waits for a save that can't work.
- **A save that was refused for this reason is not pressed again.** The answer says what comes first: make an area. The save that happens by itself every two minutes waits for the first area, too.
- **Settings of the module are refused before its first area,** with the call that has to come first. Before, the window was filled in, and nothing was kept.
- **A wish whose area can't be made ends after the second try.** The agent tells you in one sentence what stands in the way. It tries again as soon as something has changed or you say so.

## What it does for you

"Make a new module with a storeroom and a black iron chest of its own" works in any order, and no window comes back again and again.

## Good to know

- What was changed by hand in windows of the toolset before there is an area can't be kept, for the toolset doesn't write it anywhere.
- **Local agents** get the same words, and what to do instead. They followed the old advice "goes on with step 1" to the letter, so that advice has an end now.
- **Pitfalls** two new ones in [the list](../docs/PITFALLS.md), about the module without an area and about advice without an end, and both stand in the agents' own guide, too.

## Commits in it

- A module without an area is never saved over and over: what is new goes into it while the toolset is closed
- An area that can't be made ends the wish after the second time, instead of "goes on with step 1" for ever
