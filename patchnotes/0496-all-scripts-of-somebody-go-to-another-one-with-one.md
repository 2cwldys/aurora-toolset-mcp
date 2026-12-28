# Update 496: All scripts of somebody go to another one with one click

2026-12-28 · follows [update 495](0495-the-first-step-in-an-area-no-longer-waits-for-the.md)

## What changed

- In the tab with the scripts of a guard, a chest, a door, an area or the module, *Keep these as a set, called* keeps all of them under a name. *Take all from a kept set* gives them to another one, or to many at once, in this module and in every other.
- A script of the game can be read where it hangs, with *Open* beside its name. *Make my own copy* puts it into your module under a name of its own, hangs it there and opens it in the editor.

## What it does for you

Ten guards with the same five scripts are ten clicks now, and not fifty names to type. And beside a script of the game stood *Edit*, which only ended in a fault.

## Good to know

- If nobody has written a script yet, *Open* begins it under its name.
- A new script no longer takes the place of one that has the same name. The window says that the name is taken.
- A set is a small `.ini` in `workspace/script_sets`, with the event names of the Aurora toolset.
- When a browser test waits in vain, it says what for.
- **Local agents** `set_properties("Hall > GUARD", {"Keep Script Set": "Town guards"})` keeps them, `{"Script Set": "Town guards"}` gives them. `edit_blueprint` takes both, too.
- **Pitfalls** three: a button beside a name has to know where that can be from, something new asks whether its name is taken, and a report asks for nothing that may be missing.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- All scripts of somebody are kept as a set and given to others, and a script of the game is read where it hangs
- A browser test says why its page doesn't come
