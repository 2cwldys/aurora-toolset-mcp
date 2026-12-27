# Update 444: Properties of your own bring all they do, also in the Aurora toolset

2026-12-27 · follows [update 443](0443-try-a-script-at-once-without-the-game.md)

## What changed

- **`edit_blueprint` through the real Aurora toolset puts all of a property on the item.** "Bone Splitter" is cold damage and healing, and before, only its name was there.
- **Taking it away takes all of it,** and leaves what belongs to other properties.
- An effect that you name yourself wins over the one that a property would bring.

## What it does for you

A weapon does what its properties say, whichever way it was made.

## Good to know

- Seen in the real toolset: skills, feats and properties of your own stand in its windows, are saved, and are there after opening again. The running game wasn't tried yet.
- **Local agents** use it with the same tool, `edit_blueprint`.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): what a window does is only known after the thing was read back from the saved file.
- **Wiki** feature: [Properties of your own](../aurora_mcp/libraries/weapons/study/properties.md)

## Commits in it

- A property of your own brings its damage and its healing along in the Aurora toolset, too
