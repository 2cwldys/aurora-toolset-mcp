# Hit points of a class at each level
example: wizards have a d6 | fighters get a d12 as hit die | rogues have 8 hit points per level | give bards a bigger hit die
say: hit die, hit points
weak: level*, each, per, gain*, roll*, at
of: class
table: classes
takes: die 1 to 100
bounds: the game's own classes have 4 to 12
set: HitDie = n
told: a d{n} at each level
sure: as in the game's own tables
sources: classes.2da

## Know
- Characters that are there already keep the hit points of the levels they have. The next levels go by the new die.
- Monsters and people with levels in this class are counted anew when somebody changes them in the toolset.

## See
Make a new character of the class: at the first level it has the whole die and its constitution.

# Skill points of a class
example: fighters get 4 skill points a level | wizards have 2 more skill points per level | double the skill points of clerics
say: skill points
weak: level*, each, per, gain*, base
of: class
table: classes
takes: number 0 to 50
bounds: the game's own classes have 2 to 8
set: SkillPointBase = n
told: {n} skill points at each level
step: 2
sure: as in the game's own tables
sources: classes.2da

## Know
- The bonus of intelligence comes on top, and at the first level there are four times as many.
- It counts from the next level-up on.

## See
Level up a character of the class, and look at the points on the page of the skills.

# How well a class hits
example: rogues hit like fighters | wizards get the attack bonus of clerics | give clerics a full attack bonus | bards hit better
say: attack bonus, base attack*, bab, hit* like, hit* as (well|good) as, (fight|fights) like, (fight|fights) as (well|good) as, hit* better, hit* worse, hit* (more|less) often
weak: hit*, fight, fights, fighting, attack*, bonus, good, well, table*, progression
not: need*, requir*, item*, weapon specialization
of: class
table: classes
takes: like, low | poor | bad | weak = CLS_ATK_3, middle | medium | average = CLS_ATK_2, full | high | best | good | warrior = CLS_ATK_1
set: AttackBonusTable = like.AttackBonusTable
told: CLS_ATK_1 = the full attack bonus, +1 at each level | CLS_ATK_2 = the middle attack bonus, +3 in four levels | CLS_ATK_3 = the low attack bonus, +1 in two levels | the attack bonus of the table {n}
sure: as in the game's own tables
sources: classes.2da

## Know
- It counts for characters that are there already, too, and for monsters with levels in that class.
- More attacks in a round come with it: one more for each 5 points.

## See
The attack bonus on the character sheet.

# The three saves of a class
example: rogues have the saves of monks | sorcerers save like clerics
say: saves, saving throws, save* like, save* as (well|good) as
weak: save*, throw*, good, table*
not: fortitude, reflex, will, dc
of: class
table: classes
takes: like
set: SavingThrowTable = like.SavingThrowTable
told: the saves of the table {n}
sure: as in the game's own tables
sources: classes.2da

## Know
- It counts for characters that are there already, too.

## See
The three saves on the character sheet.

# One save of a class
example: fighters have good reflex saves | rogues get a strong will save | paladins have weak will saves
say: fortitude, reflex, will save*, saves
weak: save*, saving, throw*
of: class, save
table: class.SavingThrowTable
rows: Level = something
takes: one of, weak | poor | bad | low = @cls_savthr_wiz.FortSave, good | strong | high | better | best = @cls_savthr_wiz.WillSave
set: {save}Save = n
called: {class.Label} at level {Level}: {save}
told: +{n}
sure: as in the game's own tables
sources: cls_savthr_fight.2da

## Know
- Good is what the will save of wizards is, weak is their fortitude. It counts for characters that are there already, too.

## See
The three saves on the character sheet.

# The experience penalty for several classes
example: no experience penalty for more than one class | no xp penalty for multiclassing | remove the multiclass penalty for rogues | multiclassing costs no experience
say: experience penalty, multiclass* ... penalty, penalty ... (multiclass*|classes|class), (multiclass*|classes) ... experience, experience ... multiclass*, favored class ... (matter*|count*)
weak: multiclass*, several, two, class*, penalt*, experience, favored, uneven, cost*
of: class
else: class
table: classes
takes: yes = 1, no = 0
set: XPPenalty = n
told: 0 = costs no experience, however uneven the levels are | 1 = counts for the experience penalty
sure: as in the game's own tables
sources: classes.2da

## Know
- As the game is, somebody whose classes are more than one level apart gets a fifth less experience for each of them, unless it is the favored class of the race. Prestige classes never counted.

## See
Somebody with uneven classes gets the whole experience for a monster.

# Which alignment a class needs
example: paladins can be of any alignment | monks do not have to be lawful | paladins can be of any good alignment | druids of any alignment | only chaotic people can become barbarians | bards can be lawful
say: alignment*, lawful*, chaotic*, evil, good (alignment*|character*|people|only), must be (good|neutral), nonlawful, nonevil, nongood, not have to be, not need to be, neutral
weak: be*, become*, restriction*, people, character*, needed
of: class
table: classes
takes: one of, lawful good only | lawful good | only lawful good = 0x15 0x3 0, any | anything | all alignments | every alignment | no alignment | not have to be | not need to be | no longer have to be | no longer need to be | alignment does not matter | whatever alignment | can be lawful | can be chaotic | can be evil | can be good | can be neutral | may be lawful | may be chaotic | may be evil | may be good | may be neutral | allowed to be lawful | allowed to be evil | allowed to be chaotic | also lawful | also evil | also chaotic = 0x00 0x0 0, any good | good = 0x11 0x2 0, any lawful | lawful = 0x05 0x1 0, chaotic | any chaotic = 0x03 0x1 0, evil | any evil = 0x09 0x2 0, not lawful | nonlawful | non-lawful = 0x02 0x1 0, not chaotic | nonchaotic | non-chaotic = 0x04 0x1 0, not evil | nonevil | non-evil | must not be evil = 0x10 0x2 0, not good | nongood | non-good = 0x08 0x2 0, partly neutral | neutral = 0x01 0x3 1
set: AlignRestrict AlignRstrctType InvertRestrict = n
told: 0x00 0x0 0 = any alignment | 0x02 0x1 0 = any alignment but lawful | 0x04 0x1 0 = any alignment but chaotic | 0x05 0x1 0 = lawful only | 0x03 0x1 0 = chaotic only | 0x15 0x3 0 = lawful good only | 0x11 0x2 0 = good only | 0x09 0x2 0 = evil only | 0x10 0x2 0 = any alignment but evil | 0x08 0x2 0 = any alignment but good | 0x01 0x3 1 = neutral in at least one of the two | 0x14 0x3 0 = neither chaotic nor evil | {n}
sure: as in the game's own tables
sources: classes.2da

## Know
- It is asked at the first level of the class and at each further one. Whoever changes sides later can't go on in it.
- What a paladin or a druid loses by a deed is done by scripts, not by this table.
- Texts of the game, such as the description of the class, still tell of the old rule.

## See
Make a new character with the other alignment: the class is no longer grey.

# Which classes players can choose
example: nobody can be a wizard | players can not choose druids | disable the shadowdancer | no assassins in my world, please
say: can be, be chosen, choos*, choice, pick*, play*, playable, available, forbid*, forbidden, ban*, banned, disable*, remove*, no more, exist*, allow*, no, take levels, become*
weak: class*, new, level*, world, module, game
not: alignment, lawful, chaotic, evil, neutral, spell*, cast*, weapon*, skill*, feat*, armor, level cap, race*, nobody can (use|cast|wield), experience
of: class
table: classes
takes: yes = 1, no = 0
set: PlayerClass = n
told: 0 = nobody can choose it | 1 = players can choose it
sure: as in the game's own tables
sources: classes.2da

## Know
- Characters that have levels in it keep them, and the people and monsters of the module, too.
- At least one class has to be left for new characters.

## See
Make a new character: the class isn't in the list.

# How far a class goes
example: dwarven defenders can reach level 20 at most | harper scouts go up to level 10 | rogues only to level 15 | no level limit for the pale master
say: max* level*, highest level*, level limit*, level cap*, up to level, reach* level, to level, go* to level, no further than, (levels|level) in total, levels at most, limit*
weak: class*, level*, most, further, limit*
not: experience, skill point*, spell*, cast*, feat*, use*, hit point*
of: class
table: classes
takes: level, nothing = 0, unlimited = 0
set: MaxLevel = last
told: 0 = as many levels as one likes | {n} levels at most
sure: as in the game's own tables
sources: classes.2da

## Know
- Prestige classes of the game stop at 40, the harper scout and the Purple Dragon Knight at 5. What a class gets at levels that it didn't have before stands in tables of its own, which end where they ended.

## See
Level up somebody who has as many levels in it: the class can't be chosen any more.

# Whether armor makes the spells of a class fail
example: wizards have no arcane spell failure | bards can cast in armor | sorcerers cast in any armor without failing
say: spell failure, cast* ... (armor|failing|failure), arcane failure
weak: armor, spell*, arcane, any, fail*, failure, chance, heavy, light, medium, suffer*, wear*, worn
not: %, percent
of: class
table: classes
takes: yes = 0, no = 0, still = 1, suffer = 1
set: ASF = n
told: 0 = casts in any armor without failing | 1 = armor can make its spells fail
sure: as in the game's own tables
sources: classes.2da

## Know
- It is for the whole class. "Leather armor has no spell failure" is for the armor, whoever wears it.
- Whether somebody can put the armor on is another matter: the feats for it stay as they are.

## See
Cast in full plate: the combat log has no line about arcane spell failure.

# Which ability a class casts with
example: sorcerers cast with intelligence | paladins use charisma for their spells
say: cast* ... with, for (their|its|his|her)? ?spells, (casting|spellcasting|spell) ability, spells ... (go|depend*) (by|on)
weak: spell*, cast*, ability, use*, base*
of: class
table: classes
takes: one of, intelligence | int = INT, wisdom | wis = WIS, charisma | cha = CHA, constitution | con = CON, dexterity | dex = DEX, strength | str = STR
set: SpellcastingAbil = n
told: INT = intelligence for its spells | WIS = wisdom for its spells | CHA = charisma for its spells | CON = constitution for its spells | DEX = dexterity for its spells | STR = strength for its spells | {n}
sure: only read
sources: classes.2da

## Know
- It decides which spells one can learn, how many a day come on top, and how hard they are to resist.

## See
The character sheet of somebody with a high score in it has more spells a day.

# With how much gold a class starts
example: fighters start with 500 gold | everybody starts with 50 gold | wizards begin with twice as much gold
say: start* ... gold, begin* ... gold, starting gold, starting money, start with, begin with
unit: gold pieces, gold, gp, coins
weak: gold, money, start*, begin*, new
not: hit point*, feat*, level*
of: class
else: class
table: packages
rows: ClassID = class and PlayerClass = 1 and Gold = something and Gold = not 0
takes: number 0 to 1000000
set: Gold = n
called: {class}
told: {n} gold at the start
sure: only read
sources: packages.2da

## Know
- It is for characters that are newly made. A script of the module that gives or takes gold when somebody enters for the first time still does so.

## See
Make a new character and look into the inventory.
