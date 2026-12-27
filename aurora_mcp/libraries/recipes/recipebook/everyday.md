# How long resting takes
example: resting takes half as long | rest three times longer | resting takes 10 seconds
say: rest*
unit: seconds
weak: rest*, take*, long, time, second*, last*, need*, as
not: enem*, near*, monster*, distance*, hit point*, wherever, everywhere, anywhere, (not|nobody|never|forbid*|disallow*|prevent*) ... rest*, no rest*, no more rest*
table: restduration
rows: DURATION = something
takes: number 0.1 to 3600
set: DURATION = n * 1000
called: At level {row}
told: {n} seconds
step: 50%
sure: as in the game's own tables
sources: restduration.2da

## Know
- As the game is, it takes ten seconds and half a second more for each level.

## See
Rest, and count.

# How far away enemies have to be for resting
example: one can rest with enemies nearby | enemies have to be 10 metres away for resting
say: rest* ... enem*, enem* ... rest*, rest* ... monster*, monster* ... rest*
unit: metres, meters, m
weak: rest*, enem*, monster*, near*, away, distance*, metre*, meter*, have
table: ruleset
rows: Label = REST_ENEMY_CHECK_DISTANCE
takes: number 0 to 200, nearby | near | close | around = 0.0f
set: Value = n
called: Enemies
told: 0 = may stand right beside somebody who rests | have to be {n} metres away from somebody who rests
sure: only read
sources: ruleset.2da

## Know
- Scripts of the module can forbid resting for reasons of their own.

## See
Rest with an enemy in sight.

# How much somebody can carry
example: characters can carry twice as much | strength 10 carries 200 pounds | double the carrying capacity
say: carry*, carries, carrying, encumb*, capacity, burden*, load*
unit: pounds, pound, lbs, lb
weak: capacity, limit*, weight*, strength, with, encumb*
table: encumbrance
rows: row = strengths
takes: number 0 to 1000000
set: Normal = n * 10, Heavy = along
show: Normal
called: Strength {row}
told: {n} pounds without being slowed down
step: 25%
sure: as in the game's own tables
sources: encumbrance.2da

## Know
- Twice as much makes somebody slow, and what is more than that very slow, as before.

## See
The number at the bottom of the inventory.

# From which level on items can be used
example: items worth 5000 gold from level 3 on | at level 1 items up to 2000 gold can be used
say: items ... (worth|up to|costing), value of items, item level*, worth of items
unit: gold pieces, gold, gp, coins
weak: item*, worth, use*, gold, value*, level restriction*, cost*, up
table: itemvalue
rows: LABEL = low
takes: number 0 to 2000000000
set: MAXSINGLEITEMVALUE = n
rising: MAXSINGLEITEMVALUE lifts
called: At level {LABEL}
told: items up to {n} gold
step: 50%
sure: as in the game's own tables
sources: itemvalue.2da

## Know
- Levels after it that allowed less go up to the same.
- The game asks for it only if the server has "Item Level Restrictions" switched on.

## See
Look at an item: its description says from which level on it can be used.

# What a metamagic feat costs
example: maximize spell costs only 2 levels | empowered spells are one level higher | quicken costs 3 spell levels
say: cost*, circle*, level* higher, levels, level*
weak: spell*, level*, circle*, cost*, feat*, metamagic, higher, more
of: metamagic
table: metamagic
takes: number 0 to 9
set: LevelAdjustment = n
also: ruleset where Label = SPELL_METAMAGIC_{METAMAGIC.Label}_COST: Value = n
told: {n} levels higher
step: 1
sure: as in the game's own tables
sources: metamagic.2da, ruleset.2da

## Know
- It stands in two tables, and both change. Every player needs the hak.

## See
The spell book: the changed spell lies so many levels higher.
