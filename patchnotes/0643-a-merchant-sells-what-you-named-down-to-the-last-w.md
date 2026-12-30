# Update 643: A merchant sells what you named, down to the last word

2026-12-30 · follows [update 642](0642-the-dead-lie-dead-who-quarrels-stands-together-and.md)

## What changed

- **Wool, linen, apple pies and honey cakes** are goods of their own, with their own names. Wool was a "Bale of Cloth", and both pies were a "Sweet Pie".
- **"Sells wool, cheese and charms"** keeps the charms. The last word of such a row was lost before.
- **A quest for honey cakes gives out honey cakes**, and one for a wolf pelt a fur. They looked like a crystal and an arrow.

## What it does for you

Say *"A merchant sells wool, cheese and honey cakes"*, and click on the merchant: all three are there.

## Good to know

- What the game has nothing like is still named in the answer, so that you can have it made.
- **Local agents** `make_shop` takes the whole sentence. What stands behind "Not used" is missing in the shop: say so, or make it with `make_item`
- **Pitfalls** [Wool was sold as a "Bale of Cloth", and apple pies as "Sweet Pie"](../docs/PITFALLS.md), and three more about goods
- **Wiki** none: the page about shops got its line with update 641

## Commits in it

- Wool, linen, apple pies and honey cakes are sold under their own names
- A merchant's last goods are his goods, and the cloth for the wool is seen
- Honey cakes in a quest look like honey cakes
- A wolf pelt in a quest is a fur

<!-- together: shops, quests and jobs give out the same goods, so each of them gets the new names at once -->
