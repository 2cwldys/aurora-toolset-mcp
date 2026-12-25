# Update 69: Parts of a module for another one

2026-12-25 · follows [update 68](0068-races-classes-and-feats-of-your-own.md)

## What changed

- **An area, a person or a thing with all that belongs to it goes into one .erf file:** blueprints, conversations, scripts and own items. "Write the Old Mill and Bob into mill.erf."
- **And from there into another module.** What is there already stays as it is, and is named.

## What it does for you

Reuse a finished house, a shopkeeper or a whole village in your next module, or give it to a friend.

## Good to know

- The .erf is the game's own format. The toolset's menu Import reads it, too.
- What a part needs from a hak isn't in the file: the other module needs that hak as well.
- **Local agents** use the same two tools, `make_hak` and `install_custom_content`.

## Commits in it

- Parts of a module as an .erf with all that belongs to them
