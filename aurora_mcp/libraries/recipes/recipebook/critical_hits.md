# On which rolls a weapon hits critically
example: scimitars crit on 18-20 | longswords threaten on 18-20 | a rapier crits only on 20
say: crit*, threat*, threaten*, keen
weak: hit*, roll*, range*, on, natural
of: item
table: baseitems
takes: one of, only 20 | only on 20 | on 20 | a 20 = 1, 19-20 = 2, 18-20 = 3, 17-20 = 4, 16-20 = 5, 15-20 = 6, 14-20 = 7, 13-20 = 8, 12-20 = 9, 11-20 = 10
set: CritThreat = n
told: 1 = a critical hit on 20 | a critical hit on {n}
sure: as in the game's own tables
sources: baseitems.2da

## Know
- "Keen" and the feat Improved Critical double the range, so 18-20 becomes 15-20. From 15-20 on every second hit is critical then.

## See
The combat log says "threat" for such a roll.

# How much worse a critical hit is
example: a great axe crits x4 | critical hits with daggers do triple damage | battleaxes multiply crits by 4
say: crit*
unit: times
weak: multipl*, damage, hit*, times
of: item
table: baseitems
takes: times 1 to 10
set: CritHitMult = n
told: a critical hit does x{n} damage
step: 1
sure: as in the game's own tables
sources: baseitems.2da

## Know
- The game's own weapons have x2 to x4.

## See
The combat log shows the damage of a critical hit.
