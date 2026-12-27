# How fast a kind of creature walks
example: make goblins walk faster | zombies are very slow | ogres run fast | skeletons do not move at all | wolves are slower
say: walk*, run*, move*, movement, speed*, slow*, fast*, quick*
weak: walk*, run*, move*, speed*, creature*, monster*, much, a lot, legs
not: player*, everybody, attack*, cast*, haste*, all creature*, every creature, all monster*, every monster, everything
of: creature
table: appearance
takes: one of, not move | do not move | can not move | immobile | rooted | stand still = NOMOVE, very slow | very slowly = VSLOW, slow | slowly = SLOW, normal | normally | usual = NORM, fast | quick | quickly = FAST, very fast | very quick = VFAST
set: MOVERATE = n
told: NOMOVE = doesn't move | VSLOW = very slow, 1.5 metres a second | SLOW = slow, 2.5 metres a second | NORM = as fast as usual, 3.5 metres a second | FAST = fast, 4.5 metres a second | VFAST = very fast, 5.5 metres a second | {n}
sure: as in the game's own tables
sources: appearance.2da, creaturespeed.2da

## Know
- It is for every creature with that look, also for those that stand in the module already. The numbers are for running.
- A blueprint with a speed of its own keeps it: only those with "Default" as movement rate go by their look. For one creature alone say so to edit_blueprint.

## See
Let one run after you.

# How fast players walk
example: players walk faster | player characters run 20% faster | characters are a bit slower
say: walk*, run*, move*, movement, speed*, slow*, fast*, quick*
weak: walk*, run*, move*, speed*, much
not: goblin*, monk*, horse*, attack*, cast*, haste*, level*, monster*, creature*
table: creaturespeed
rows: 2DAName = PLAYER
takes: number 0.1 to 20
set: RUNRATE = n, WALKRATE = along
show: RUNRATE
called: Players
told: run {n} metres a second
step: 20%
sure: as in the game's own tables
sources: creaturespeed.2da

## Know
- It is for everybody whose speed is "player": characters and what is made with that speed. Their steps look faster or slower, too.
- Every player needs the hak, or their game draws them at another place than the server has them.

## See
Run beside a creature with the speed "Fast": it makes 4.5 metres a second.

# How fast all creatures walk
example: all creatures move 10% slower | everything walks faster | all monsters are faster
say: walk*, run*, move*, movement, speed*, slow*, fast*, quick*, faster, slower
weak: walk*, run*, move*, speed*, creature*, monster*, everything, much
not: player*, monk*, horse*, attack*, cast*, haste*, level*
of: allcreatures
table: creaturespeed
rows: 2DAName = something and 2DAName = not PLAYER and 2DAName = not DFAST and 2DAName = not NOMOVE and 2DAName = not DEFAULT
takes: number 0.1 to 20
set: RUNRATE = n, WALKRATE = along
show: RUNRATE
called: Speed {Label}
told: {n} metres a second
step: 20%
sure: as in the game's own tables
sources: creaturespeed.2da

## Know
- The names of the speeds stay, and what they mean changes: everything in the module that walks "slow" or "fast" goes with it. Players have a line of their own.

## See
Let something run after you.

# How fast monks can get
example: monks walk slower | the speed of monks is capped at 1.5 | monks run as fast as others
say: monk* ... (walk|run|move|speed|slow|fast|quick)*, speed ... monk*, movement ... monk*
weak: monk*, walk*, run*, move*, speed*, cap*, top, highest, times
table: ruleset
rows: Label = MOVEMENT_SPEED_BONUS_MONK_CAP
takes: times 1 to 5, as fast as others | like others | like everybody else | as fast as everybody | normal = 1
set: Value = n
called: Monks
told: 1 = are never faster than others | get up to {n} times as fast as others
step: 50%
sure: only read
sources: ruleset.2da

## Know
- It is the upper end of all that makes a monk faster, such as the feat Monk Endurance and Haste. How much the feat gives with each level stands in no table.
- For everybody else the upper end is 1.5. To take the feat itself away: "monks don't get monk endurance", which counts for new characters.

## See
Run beside another character with a monk of a high level.

# The upper end for speed
example: nobody gets faster than twice the normal speed | the speed cap is 2
say: speed cap, speed limit, nobody ... faster than, not faster than, max* speed, top speed
weak: speed, cap, limit, times, normal, get*
not: monk*
table: ruleset
rows: Label = MOVEMENT_SPEED_BONUS_DEFAULT_CAP
takes: times 1 to 5
set: Value = n
called: Everybody but monks
told: gets up to {n} times as fast as normal
step: 20%
sure: only read
sources: ruleset.2da

## Know
- Haste alone gives half as much again and is at that end already.

## See
Drink a potion of speed, and run beside somebody else.
