# Update 155: A skull on the chest is no person

2026-12-25 · follows [update 154](0154-smaller-models.md)

## What changed

- **"A knight with a skull on the chest"** is one knight. The skull was taken for somebody of its own.
- **`preview` understands "give the guard a spiked tail",** as `make_person` does.
- **`make_thing` says that it makes armor and whole sets, too.** Agents took another way, for they didn't know.
- **The guide about pitfalls says why a head or a piece of armor looks like chrome** in the toolset: its picture has another name than its model.

## What it does for you

Fewer wishes go wrong because of one word.

## Good to know

- **Local agents** read the same guides and the same descriptions of the tools.

## Commits in it

- Engine: somebody with a skull "on the chest" is still a person, and the preview knows "give the guard a spiked tail"
- make_thing names armor and whole sets in its description, too, and got shorter
- The guide of pitfalls says why a head or a piece of armor looks like chrome in the toolset
