# What a race adds to an ability
example: elves get +2 charisma | dwarves have no charisma penalty | half-orcs get +4 strength | give halflings 2 more dexterity | humans get +1 to all abilities
say: bonus, penalty, get*, have, has, gain*, lose*, receive*, give*, start* with, malus
weak: bonus, penalty, malus, ability, abilities, score*, points, point, racial, more
not: feat*, skill*, item*, level*, spell*, weapon*, save*, ac, hit point*
of: race, ability
table: racialtypes
takes: number -20 to 20 signed
bounds: the game's own races have -2 to 2
set: {ability}Adjust = n
told: 0 = no bonus and no penalty | {plus}
step: 2
sure: as in the game's own tables
sources: racialtypes.2da

## Know
- It is for characters that are newly made. Those that are there keep the abilities they began with.
- The description of the race on that page still tells the old numbers: it is a text of the game.

## See
Make a new character of the race, and look at the page with the abilities.

# The favored class of a race
example: elves have fighter as favored class | the favored class of dwarves is cleric | any class is favored for elves
say: favored class*, favored
weak: class*, count*
of: race
table: racialtypes
takes: class, any = ****, everybody = ****, nothing = ****
set: Favored = n
told: **** = whichever class is the highest | {n}
sure: as in the game's own tables
sources: racialtypes.2da

## Know
- The favored class doesn't count for the experience penalty of several classes.

## See
Somebody of that race with this class far ahead of the other gets the whole experience.

# Which races players can choose
example: nobody can be a half-orc | players can not choose gnomes | no halflings in my world | forbid half-elves
say: can be, be chosen, choos*, choice, pick*, play*, playable, available, forbid*, forbidden, ban*, banned, disable*, remove*, no more, exist*, allow*, no, become*
weak: race*, new, world, module, game
not: alignment, lawful, chaotic, evil, neutral, spell*, cast*, weapon*, skill*, feat*, armor, level*, class*, favored, nobody can (use|cast|wield)
of: race
table: racialtypes
takes: yes = 1, no = 0
set: PlayerRace = n
told: 0 = nobody can choose it | 1 = players can choose it
sure: as in the game's own tables
sources: racialtypes.2da

## Know
- Characters that are there keep their race, and the people of the module, too. At least one race has to be left.

## See
Make a new character: the race isn't in the list.

# A feat that a race gets
example: elves get toughness | humans have darkvision | half-elves start with the feat stealthy
say: get*, gain*, receive*, start* with, begin* with, for free, have, has, given
weak: feat*, free, start*, begin*, level*, first
not: need*, requir*, choos*, no, not, never, without, lose*, bonus feat*, skill point*
of: race, feat
first: feat
table: race.FeatsTable
rows: FeatIndex = feat
takes: yes = 1
set: FeatIndex = feat
new: FeatLabel = feat.LABEL, FeatIndex = feat
told: **** = doesn't have it | has it from the first level on
sure: as in the game's own tables
sources: race_feat_elf.2da

## Know
- It is for characters that are newly made. What the feat needs isn't asked for.

## See
Make a new character of the race: the feat is on the character sheet.

# A feat that a race loses
example: elves lose low-light vision | dwarves do not get stonecunning | gnomes have no small stature
say: (do|does) not get, (do|does) not have, get* no, have no, has no, no longer (get|have), lose*, without, take* away, remove*
weak: feat*, get*, have, longer
of: race, feat
table: race.FeatsTable
rows: FeatIndex = feat
takes: nothing
set: FeatIndex = another
none: that race doesn't have the feat, so there is nothing to take away
told: {feat} = has it from the first level on | doesn't have it
sure: as in the game's own tables
sources: race_feat_elf.2da

## Know
- No row is taken out: the place gets a feat that the race has anyway, and having one twice does nothing. The game's own lists do that, too.

## See
Make a new character of the race: the feat isn't there.

# Feats that a race gets at the first level
example: elves get an extra feat at the first level | humans get no extra feat at first level | half-orcs get 2 more feats at level 1
say: extra feat*, bonus feat*, more feat*, additional feat*, another feat
weak: feat*, first, level #, level*, get*
of: race
table: racialtypes
takes: number 0 to 20
set: ExtraFeatsAtFirstLevel = n
told: 0 = no more feats than others | **** = no more feats than others | {n} more at the first level than others
step: 1
sure: as in the game's own tables
sources: racialtypes.2da

## Know
- It is for characters that are newly made.

## See
Make a new character of the race: so many more feats can be chosen.

# Skill points that a race gets on top
example: elves get 1 extra skill point per level | humans get no extra skill points | humans get 2 extra skill points a level
say: extra skill points, more skill points, additional skill points, bonus skill points, skill points
weak: level*, each, per, get*, extra, additional, bonus
of: race
table: racialtypes
takes: number 0 to 20
set: ExtraSkillPointsPerLevel = n
told: 0 = none on top | **** = none on top | {n} on top at each level
step: 1
sure: as in the game's own tables
sources: racialtypes.2da

## Know
- It counts from the next level-up on, and four times as much at the first level.

## See
Level up a character of the race, and look at the points on the page of the skills.

# How often characters get a feat
example: players get a feat every 2 levels | a feat at every level | elves get a new feat every second level
say: feat* ... every, feat* ... each, every ... level* ... feat*, feat* per level, a new feat, feat* ... all
weak: feat*, level*, every, each, new, other, get*
not: level \d*, bonus feat*, class*, extra
of: race
else: race
table: racialtypes
takes: number 1 to 40, every level | each level | per level | at each level | every single level = 1, every other level | every second level | every 2nd level = 2, every third level | every 3rd level = 3
set: NormalFeatEveryNthLevel = n
told: 1 = a feat at every level | a feat every {n} levels
sure: only read
sources: racialtypes.2da

## Know
- It is for every character of the race, and counts from the next level-up on. Feats that a class gives come on top.

## See
Level up: the page for a feat comes at those levels.

# Points for the abilities of new characters
example: players get 35 points for their abilities | 32 point buy | elves have 28 ability points
say: point buy, pointbuy, points for ... (abilities|ability), ability points, attribute points, points ... (abilities|attributes), points to spend
unit: point buy, points
weak: point*, abilit*, attribut*, score*, spend, buy
not: skill point*, hit point*, ac
of: race
else: race
table: racialtypes
takes: number 0 to 200
bounds: the game gives 30
set: AbilitiesPointBuyNumber = n
told: {n} points for the abilities
step: 5
sure: as in the game's own tables
sources: racialtypes.2da

## Know
- It is for characters that are newly made. Each ability still ends at 18 before the bonus of the race: "the highest ability of a new character is 20" is another change.
- The button "Recommended" may leave points over.

## See
Make a new character: so many points are there on the page with the abilities.
