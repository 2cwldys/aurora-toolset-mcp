# What an item costs
example: a longsword costs 10 gold | swords are 20% cheaper | double the price of shields | healer's kits for 5 gp
say: cost*, price*, worth, cheap*, expensive, dear(er|est), sold for, sell* for, bought for, buy* for, pay for, free of charge
unit: gold pieces, gold, gp, coins, gold coins
of: item
table: baseitems
takes: number 0 to 1000000
set: BaseCost = n / ItemMultiplier
told: 0 = costs nothing | {n} gold for a plain one
step: 25%
sure: as in the game's own tables
sources: baseitems.2da

## Know
- That is one plain piece. Magic on it costs what it did before, and each shop adds or takes its own share (its mark-up, and the Appraise skill of the player).
- Weapons have a factor of 2 in that table, so the cell itself is half of the price.

## See
Open a shop that has a plain one, with a mark-up of 100.

# What armor costs
example: full plate costs 3000 gold | leather armor is half the price
say: cost*, price*, worth, cheap*, expensive, dear(er|est), sold for, sell* for, bought for, buy* for
unit: gold pieces, gold, gp, coins, gold coins
of: armor
table: armor
takes: number 0 to 1000000
set: COST = n
told: 0 = costs nothing | {n} gold for a plain one
step: 25%
sure: as in the game's own tables
sources: armor.2da

## Know
- All armors with the same base armor class cost the same as long as no magic is on them.

## See
Open a shop that has a plain one, with a mark-up of 100.
