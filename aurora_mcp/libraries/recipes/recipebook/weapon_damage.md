# How much damage a weapon does
example: let the long sword do d10 | daggers do 1d6 damage | greataxes deal double damage | make clubs a little stronger
say: damage, strong(er|est), weak(er|est), hits? for, hits? harder, deadl(y|ier)
weak: do, does, deal*, die, dice, hit*, roll*
of: item
table: baseitems
takes: dice
set: NumDice = count, DieToRoll = die
told: {count}d{die} damage
sure: as in the game's own tables
sources: baseitems.2da

## Know
- Strength, magic and feats come on top as before. Creature weapons and gloves go by their own numbers.
- The description that a player reads in the inventory works out the dice from the table; a text that somebody wrote into a blueprint stays.

## See
Look at the weapon in the inventory, or hit something with the combat log open.
