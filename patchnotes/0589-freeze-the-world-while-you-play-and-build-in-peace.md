# Update 589: Freeze the world while you play, and build in peace

2026-12-29 · follows [update 588](0588-you-are-asked-whether-you-want-to-speak.md)

## What changed

- **Freeze the world while you play, and build in peace.** *Freeze* at the top of the picture, or the key **F**: nobody moves, nobody attacks and no script runs, as in any toolset. You walk about, look at everything and go on building. **F** once more, and all of it goes on from there.
- **Enemies can come at you by themselves now.** Until now they only waited. Under *Behind it* stands the question *Do enemies attack you by themselves?*. With a tick whoever sees you comes running and fights.

## What it does for you

You can build beside a dragon, and try the same dragon a moment later.

## Good to know

- At first the world is calm: people live their day, and a fight begins only when you attack.
- How a game begins is one of the options, below *File*: calm, frozen, or as in the game.
- **Local agents** `prefer("play", "frozen")` stops the world at once in the window where somebody plays, `"calm"` lets it go on, `"as in the game"` lets enemies attack. Set it back when you are done
- **Pitfalls** none: it is new, and nothing was broken
- **Wiki** small: [Play it while it is still being built](../aurora_mcp/study/toolset.md#play-it-while-it-is-still-being-built) tells of both

## Commits in it

- Whoever plays while building can freeze the world
