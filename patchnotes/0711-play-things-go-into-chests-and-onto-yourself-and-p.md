# Update 711: Play: things go into chests and onto yourself, and prices are right

2026-12-31 · follows [update 710](0710-crystals-that-remember-a-spot-and-lead-back-to-it.md)

## What changed

- **Put something into a chest:** the button *Put in*, or "put the rope into the chest".
- **Use a thing of the bag on yourself or on the ground.** Both stand in the list beside everything around you.
- **Shops ask the right price.** A book for 7 gold was sold for 13.
- **A chest whose script asks who opened it** no longer breaks off.

## What it does for you

Press **Play** in our own toolset, open a chest, and put something in.

## Good to know

- Every function that Play knows is compared with what the game hands to it from now on.
- **Local agents** `inspect_module("play: use Crystal of Return on the ground; use Crystal of Return on myself")`
- **Pitfalls** [A chest whose script asks who opened it broke off in Play](../docs/PITFALLS.md), and [a thing for 7 gold that was sold for 13](../docs/PITFALLS.md)
- **Wiki** none: the page about the toolset says already that one plays the module there

## Commits in it

- Play: things can be put into a chest, and a script may ask who opened it
- Play: a thing of the bag is used on oneself or on the ground, and shops ask the right price

<!-- together: a chest with a memory and a crystal were played, and what was in their way is mended here -->
