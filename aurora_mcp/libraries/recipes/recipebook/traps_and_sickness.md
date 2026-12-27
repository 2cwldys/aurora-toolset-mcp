# How hard a trap is to disarm
example: spike traps are harder to disarm | the disarm dc of deadly fire traps is 40 | all traps are easier to disarm
say: disarm*
weak: trap*, dc, difficult*, hard, make
of: trap
table: traps
takes: number 0 to 250
set: DisarmDCMod = n
told: disarmed against {n}
step: 5
sure: as in the game's own tables
sources: traps.2da

## Know
- It is for traps that are laid or made new. A trap that stands in an area has numbers of its own in its properties.

## See
Lay one in the game, and disarm it with the combat log open.

# How hard a trap is to find
example: spike traps are harder to find | the detect dc of minor gas traps is 25
say: detect*, find*, notice*, spot*, see*
weak: trap*, dc, difficult*, hard, make
of: trap
table: traps
takes: number 0 to 250
set: DetectDCMod = n
told: found against {n}
step: 5
sure: as in the game's own tables
sources: traps.2da

## Know
- It is for traps that are laid or made new. A trap that stands in an area has numbers of its own in its properties.

## See
Lay one in the game, and look for it with somebody else.

# How hard a trap is to lay
example: setting deadly traps is easier | the set dc of minor spike traps is 10
say: setting, set dc, lay*, set trap*, plac*
weak: trap*, dc, difficult*, hard, make
of: trap
table: traps
takes: number 0 to 250
set: SetDC = n
told: laid against {n}
step: 5
sure: as in the game's own tables
sources: traps.2da

## Know
- The skill Set Trap rolls against it.

## See
Lay one in the game, with the combat log open.

# How hard a poison is to resist
example: nightshade is harder to resist | the dc of arsenic is 20 | all poisons are easier to resist
say: resist*, dc, save*, difficult*, stronger, weaker, harder, easier
weak: poison*, save*, resist*, against, difficult*
of: poison
table: poison
takes: number 0 to 250
set: Save_DC = n
told: resisted against {n}
step: 4
sure: as in the game's own tables
sources: poison.2da

## Know
- It is for items and monsters that use the poison. What it does to the ability stays.

## See
The combat log shows the fortitude save against it.

# How hard a disease is to resist
example: filth fever is harder to resist | the dc of mummy rot is 15 | diseases are easier to resist
say: resist*, dc, save*, difficult*, stronger, weaker, harder, easier
weak: disease*, save*, resist*, against, difficult*
of: disease
table: disease
takes: number 0 to 250
set: First_Save = n, Subs_Save = n
show: First_Save
told: resisted against {n}
step: 4
sure: as in the game's own tables
sources: disease.2da

## Know
- The first save and those of the days after get the same number, or change by as much.

## See
The combat log shows the fortitude save against it.
