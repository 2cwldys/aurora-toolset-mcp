# Update 550: You choose the spells of a mage yourself

2026-12-28 · follows [update 549](0549-play-it-with-others-from-our-own-toolset.md)

## What changed

- **You choose the spells of a mage, a priest or a bard yourself.** In our own toolset *Feats and Spells > Spells* has a list with all that the class casts at its level. Say it, and your agent does the same: "give the old mage two fireballs and take his sleep spell away".
- **Stronger spells, too.** *Empowered Fireball* or *Extended Haste* takes a higher place, and the feat for it comes along.
- **You see how many places there are,** for each level, and how many of them are taken.

## What it does for you

Until now the levels chose for you, and changing that took the toolset's own window, one class and one level at a time.

## Good to know

- All places are taken as a rule. So a new spell takes the place of another, and the answer says of which. *Undo* brings it back.
- What the class can't cast is refused with the reason, and nothing is changed. As a *Special Ability* anybody can do it.
- If somebody isn't clever enough for a spell, you hear that, and which number would do.
- **Local agents** `{"Spells": "Fireball 2, Empowered Magic Missile, no Haste"}` in `edit_blueprint` and `set_properties`. "only ..." takes all others away, "as Cleric" names one of two classes.
- **Pitfalls** two new ones: what is full by itself can't be filled by a wish, and a field that is only shown counts as something that can't be changed.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Choose the spells of a mage"

## Commits in it

- The spells of a creature are chosen from what its classes cast
