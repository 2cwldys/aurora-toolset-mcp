# Update 472: Doors, shops and traps of your own from a few questions, and a ruler

2026-12-27 · follows [update 471](0471-find-every-button-by-a-word-and-cut-and-paste.md)

## What changed

- The palettes of doors, shops, waypoints, sounds, triggers and encounters have a button below their list, such as **A new door of your own**. It asks a few questions, and what you answered hangs at your mouse, ready to be placed. A trigger is drawn, and an encounter is there at once.
- Choose somebody who stands in an area and press **Open a shop**: say what they sell, for which level, how dear and when it is open.
- **Show > Measure a way** tells how long a way is, corner by corner, and how many seconds somebody runs it.
- **Show > Map** gives you the whole area from above, with a button that saves it.

## What it does for you

The wizards that you know from the Aurora toolset are here now, too, and shorter. A locked vault, a trap in the corridor and a smith who sells healing potions no longer need an agent or a dozen settings.

## Good to know

- The ruler and what hangs at your mouse go along when the picture flies somewhere.
- A trigger and an encounter come into the area. How they get into the palette, too, is in [update 475](0475-triggers-and-encounters-are-blueprints-of-your-own.md).
- By hand our toolset now does 75 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- **Local agents** make the same with `edit_blueprint`, `make_sound`, `make_encounter` and `make_shop`, a call for each.
- **Pitfalls** two new: what the engine says to an agent isn't for a person, and a thing in the hand that hung in the wrong place.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Doors, shops, sounds and traps of one's own from a few questions, a ruler and a map from above
- What is in the hand goes along when the camera lands and the mouse lies still
