# Update 580: Hear your module while you play it

2026-12-29 · follows [update 579](0579-play-your-module-while-it-is-still-being-built.md)

## What changed

- **Press *Sound* in the bar above the game, and the place comes alive.** Its music and its wind begin, a brook gets louder as you come closer, and all of it goes over into the next area when you walk through a door.
- **People greet you** in the voice they were given, and a line that has a recorded voice is spoken. Doors creak, chests open, coins fall into your purse, and a new page in your journal is heard, too.
- **It is off until you press it,** and the toolset remembers it for as long as its window is open.

## What it does for you

You notice at once that the tavern is silent, that the cave has the music of a temple, or that the innkeeper speaks with the voice of a giant.

## Good to know

- The sounds come out of your own game and your haks. One that a script asks for and nobody has is named in red.
- The toolset asks a second time before it says that it isn't there any more. One lost answer was enough for that until now.
- **Local agents** Nothing to do: whoever plays presses *Sound*. `inspect_module("play: ...")` names a sound that isn't there with WRONG. What an area sounds like is told by `review_area`
- **Pitfalls** none: what went wrong on the way was mended before it went out, and is under "A toolset of our own" and "The toolset's windows" already
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#play-it-while-it-is-still-being-built)

## Commits in it

- Whoever plays a module in the toolset hears it
