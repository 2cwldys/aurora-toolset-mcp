# Update 94: Armor of your own, and whole sets

2026-12-25 · follows [update 93](0093-which-version-made-this.md)

## What changed

- **Armor and clothes in a shape of their own, from one sentence:** "spiked black plate with a red skull on the chest". Each piece is a new model around the body, for men and women of all races.
- **Whole sets:** "the Frostguard set: heavy ice blue plate with runes, for a paladin" makes suit, helmet, boots, gauntlets, belt, ring, weapon, shield and cloak that fit each other.
- **All six color fields of the toolset work on them:** metal 1 and 2, cloth 1 and 2, leather 1 and 2, as on the game's own armor. Another color later is only another number.
- **People can wear them right away:** "a knight in the full Frostguard set".

## What it does for you

You say how somebody shall look, and get armor that nobody else has, without Blender.

## Good to know

- Helmets are always closed.
- Boots, gauntlets, belt and ring are only seen as icons in this game. The colors of the set are painted into them.
- Not possible yet: cloaks and robes that move with the wind.
- Sets were made, worn and saved in the toolset. How they look in the running game is still to be seen.
- **Local agents** need nothing new for it: `make_thing` and `make_person` ask this library.

## Commits in it

- Armor of an own shape and whole sets from a sentence, in every color of the toolset
- Engine: several items that a library makes in one step each get a file name of their own
- People wear own armor and full sets from one sentence, in place of their usual clothes and weapons
- Engine: people are made whatever kind of gift a library has for them, also lists of wishes
- Own armor is shown from the front and from behind in the answer, with its icon
- Engine: own armor has its dyes on the left arm and leg, too, and two suits made in one step no longer share a number
