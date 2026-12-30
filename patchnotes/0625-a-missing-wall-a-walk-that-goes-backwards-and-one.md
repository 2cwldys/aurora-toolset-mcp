# Update 625: A missing wall, a walk that goes backwards and one that stands still are told

2026-12-29 · follows [update 624](0624-the-toolset-on-your-phone-scan-a-code-at-home-and.md)

## What changed

- **A model with one wall missing is told**, and only the side that is open. Before, a cube without its front got no word, and a deep house was called open on two sides.
- **A walk that would go backwards is told.** The feet of a new movement push the wrong way there, and nobody saw it before the game.
- **A creature no longer walks on the spot.** If its own walk has no real steps, it keeps the way of the creature it moves like.

## What it does for you

Ask for a monster with a walk of its own. If its feet push the wrong way, the answer says so with *CHECK*.

## Good to know

- Measured on 1162 walks and runs of the game's own creatures: none of them gets that word.
- An open shelf or a flat cabinet stays without a word, for it is meant to be open.
- **Local agents** read the lines that begin with CHECK in the answer of `make_monster` and `make_placeable`, and mend the model before you show it
- **Pitfalls** [A monster walks on the spot](../docs/PITFALLS.md)
- **Wiki** none: these are checks behind what the page about monsters shows already

## Commits in it

- A model with one wall missing is told, and only the side that is open
- A walk whose feet push the wrong way is told
- A walk without steps keeps the way of the creature it moves like
