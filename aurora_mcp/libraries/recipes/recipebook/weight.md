# How heavy an item is
example: potions weigh nothing | make great swords lighter | halberds weigh 8 pounds
say: weigh*, heavy, heavier, light(er|est), weightless, how heavy
unit: pounds, pound, lbs, lb
of: item
table: baseitems
takes: number 0 to 1000
set: TenthLBS = n * 10
told: 0 = weighs nothing | weighs {n} pounds
step: 50%
sure: as in the game's own tables
sources: baseitems.2da

## Know
- It is the weight of a plain one. "Weight reduction" and "weight increase" on a magic item still count on top.
- Gold and gems weigh nothing in the game as it is.

## See
Look at the item in the inventory: its description says the weight.

# How heavy armor is
example: full plate weighs 30 pounds | leather armor weighs nothing | armor weighs half as much
say: weigh*, heavy, heavier, light(er|est), weightless
unit: pounds, pound, lbs, lb
of: armor
table: armor
takes: number 0 to 1000
set: WEIGHT = n * 10
told: 0 = weighs nothing | weighs {n} pounds
step: 50%
sure: as in the game's own tables
sources: armor.2da

## Know
- All armors with the same base armor class weigh the same: the game goes by that number, not by how one looks. Hide counts with studded leather, a breastplate with chainmail.

## See
Look at such an armor in the inventory: its description says the weight.
