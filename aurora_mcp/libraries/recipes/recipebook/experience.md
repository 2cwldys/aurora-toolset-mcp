# Experience for monsters
example: half of the experience up to level 10 | double experience for monsters | monsters give 20% less xp | no experience for kills | three times the xp from level 20 on
say: experience
weak: everybody, everyone, all, people, experience, monster*, kill*, killing, fight*, enem*, gain*, get*, earn*, reward*, points
not: penalty, next level, reach level, need*, quest*, death, dying, die*, each level, multiclass*, item*
table: xptable
rows: Level = levels
takes: number 0 to 100000
set: C* = n
show: C{level}
called: At level {Level}
told: 0 = no experience for a monster of the same strength | {n} experience for a monster of the same strength
step: 25%
sure: as in the game's own tables
sources: xptable.2da

## Know
- It is the experience that the game itself gives for monsters. What a script gives, such as for a quest, isn't touched.
- The number is for one character alone. A party shares it, and the slider of the module (Module Properties, Advanced, "Experience Scale") works on top of it.
- The levels go up to 40 in the table, and so does the strength of the monsters.

## See
Kill a monster of your own level: the combat log says how much it was.

# Experience that a level needs
example: level 2 needs 2000 experience | leveling takes twice as long | every level needs half the experience | the next level takes 50% more xp from level 10 on
say: (level|levels|leveling) ... need* ... experience, level* need*, leveling*, leveling up, level up, next level, to reach level, experience ... for level, experience to level
weak: experience, level*, need*, take*, long, each, every, next, reach*, points, fast*, slow*
not: monster*, kill*, skill point*, feat*, class*, cast*, spell*
table: exptable
rows: Level = levels and XP = not 0xFFFFFFFF and Level = not 1
takes: number 0 to 4000000000
set: XP = n
rising: XP
called: Level {Level}
told: needs {n} experience
step: 25%
sure: as in the game's own tables
sources: exptable.2da

## Know
- It is all the experience together, from the first level on. Each level has to need more than the one before.
- Who has enough for a level keeps it. Who has a level already and too little for it now can't gain the next one until it is enough.

## See
The character sheet says how much the next level needs.

# The highest level of the game
example: level cap 20 | nobody gets beyond level 20 | the highest level is 30 | the level cap is 25
say: level cap*, highest level, max* level*, level limit*, beyond level, above level, no further than, capped at, end* at level, levels only up to
weak: level*, cap, highest, limit, most, only, can, get*, nobody, reach*, ever
not: class*, feat*, spell*, skill*, item*
table: exptable
rows: Level = above
takes: level
set: XP = 0xFFFFFFFF
also: exptable where Level = upto and XP = 0xFFFFFFFF: XP = game
called: Level {Level}
told: 0xFFFFFFFF = can't be reached | needs {n} experience
sure: as in the game's own tables
sources: exptable.2da

## Know
- That is how the game itself ends at 40: the level after it needs more experience than there is.
- Who is above it already stays there. The table xptable still gives experience at the last level.

## See
Give a character of that level very much experience: no level-up comes.
