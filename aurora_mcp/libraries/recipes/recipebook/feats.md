# Nobody can take a feat
example: nobody can take the feat Devastating Critical | no devastating critical in my world | ban epic dodge | disable the feat knockdown | epic warding is forbidden
say: nobody can (take|choose|learn|have|get|use), not take, not choose, no one can take, ban*, banned, forbid*, forbidden, disable*, remove*, disallow*, take away, no, not allowed, never
weak: feat*, take*, choos*, learn*, get*, world, module, game, anymore
of: feat
table: feat
takes: nothing
set: MinLevel = 99, MinLevelClass = ****
told: 99 = nobody can take it | **** = can be taken | 0 = can be taken | can be taken from level {n} on
sure: as in the game's own tables
sources: feat.2da

## Know
- The game itself keeps its tool feats away in the same way. A class that gives the feat by itself still gives it, and characters that have it keep it.
- A feat that is there for each weapon goes with all of them. For one weapon alone name it, such as Devastating Critical (longsword).

## See
Level up somebody who meets everything it needs: it stays grey.

# From which level on a feat can be taken
example: epic dodge only from level 25 | cleave from level 5 on | knockdown not before level 3
say: from level, only from, not before, before level, at level, level, take*
weak: feat*, take*, only, level*, earliest, choos*
not: spell*, class*, nobody, get*, give*, gain*, cast*, rank*
of: feat
table: feat
takes: level, nothing = ****
set: MinLevel = low
told: 99 = nobody can take it | **** = from the first level on | 0 = from the first level on | from level {n} on
sure: as in the game's own tables
sources: feat.2da

## Know
- It is asked at level-up. Where the table names a class for it, the level is that of the class.

## See
Level up somebody below that level: it is grey.

# Which ability a feat needs
example: power attack needs 15 strength | weapon finesse needs no dexterity | dodge requires dexterity 15 | expertise without intelligence | ambidexterity needs only 13 dex
say: need*, requir*, without, minimum, at least
weak: need*, requir*, feat*, abilit*, score*, only
not: level*, rank*, attack bonus
of: feat, ability
table: feat
takes: number 0 to 100, nothing = ****
set: MIN{ABILITY} = n
told: **** = not needed | needs {n}
step: 2
sure: as in the game's own tables
sources: feat.2da

## Know
- Without items and spells: the ability itself counts.

## See
Level up somebody with exactly that: the feat isn't grey.

# Which attack bonus a feat needs
example: weapon specialization needs an attack bonus of 6 | improved critical needs no attack bonus | improved critical from attack bonus 6
say: need* ... attack bonus, requir* ... attack bonus, attack bonus, base attack*, bab, need* ... bab
weak: attack*, bonus, base, need*, requir*, feat*
of: feat
table: feat
takes: number 0 to 40, nothing = ****
set: MINATTACKBONUS = n
told: **** = needs no attack bonus | needs an attack bonus of {n}
sure: as in the game's own tables
sources: feat.2da

## Know
- A feat that is there for each weapon changes for all of them.

## See
Level up somebody with exactly that attack bonus: the feat isn't grey.

# Which feats a feat needs
example: cleave needs no power attack | spring attack without mobility | rapid shot needs dodge
say: need*, requir*, without, prerequisite*
weak: need*, requir*, feat*, prerequisite*
not: level*, attack bonus
of: feat
table: feat
takes: feat, nothing = ****
set: PREREQFEAT# = n
told: **** = needs no other feat | needs {feats}
sure: as in the game's own tables
sources: feat.2da

## Know
- Two at most stand there. Where one of several others is enough (OrReqFeat), that stays.

## See
Level up somebody without the other feat: this one isn't grey.

# How often a day a feat can be used
example: stunning fist 10 times a day | wholeness of body can be used 3 times per day | knockdown at will
say: times a day, times per day, uses per day, per day, a day, use* ... day, a rest, per rest, at will, as often as, any number of times, unlimited, without limit
weak: use*, times, day, feat*
not: turn undead, turning undead
of: feat
table: feat
takes: number 1 to 100, unlimited = -1
set: USESPERDAY = n if filled
told: -1 = as often as one likes | **** = no number there | {n} times a day
step: 1
sure: only read
sources: feat.2da

## Know
- Where a class gets more of it with its levels, the game counts those by itself, and this number may not be asked at all. Try it.

## See
The number beside the feat in the quick slot.

# Everybody can take a feat of a class
example: everybody can take weapon specialization | all classes can choose skill mastery | weapon specialization is for everybody
say: everybody can (take|choose|learn), everyone can (take|choose|learn), all classes can*, any class can*, for (everybody|everyone|all|all classes), can be taken by*
weak: feat*, take*, choos*, class*, everybody, everyone
not: nobody, get*, need*, item*
of: feat
table: feat
takes: everybody, everybody = 1
set: ALLCLASSESCANUSE = 1, MinLevelClass = ****
told: 1 = every class can take it | 0 = only the classes that have it in their list
sure: as in the game's own tables
sources: feat.2da

## Know
- What else it needs stays: an attack bonus, another feat, an ability.

## See
Level up somebody of another class: it is in the list.
