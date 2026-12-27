# A number of the rules
example: 2 attacks of opportunity per round | haste gives 2 extra attacks | tumble gives armor class for every 10 ranks | turn undead 5 times a day | flanking gives +4 | the devastating critical dc is 15 | dodge gives 2 armor class
say: *
weak: bonus, number, give*, get*, amount*, per, round, day, every, each, one, times, rule*, has, have, rank*, ac, ac, attack*, hit*, damage, extra, point*, feat, dc, base, difficult*, chance, percent
of: rule
table: ruleset
takes: number -1000 to 100000 signed
set: Value = n
told: {n}
step: 1
sure: only read
sources: ruleset.2da

## Know
- These numbers are the game's own switches for its rules. Nobody promises how far each one can go: change it a little, and try it.
- Those from line 411 on have to be the same at the server and at every player, so every player needs the hak.

## See
Try the rule in the game: the combat log tells the numbers.

# How long something of the rules lasts
example: knockdown lasts 2 rounds | stunning fist stuns for 3 seconds | taunt lasts one minute | opening a lock takes 2 seconds
say: *
unit: seconds
weak: last*, for, take*, long, time, duration, second*, round*, minute*, turn*, stun*, longer, shorter
of: duration
table: ruleset
takes: number 0 to 86400
set: Value = n
told: {n} seconds
step: 50%
sure: only read
sources: ruleset.2da

## Know
- A round has six seconds.

## See
Try it in the game, with the combat log open.

# How soon something can be done again
example: pick pocket every 2 seconds | taunt again after 12 seconds | animal empathy has no waiting time
say: again after, cooldown*, waiting time, wait*, every ... second*, every ... round*
unit: seconds
weak: again, after, wait*, time, cooldown*, second*, every, has, have
of: pause
table: ruleset
takes: number 0 to 86400
set: Value = n * 1000
told: 0 = at once | after {n} seconds
step: 50%
sure: only read
sources: ruleset.2da

## Know
- It is for everybody who uses the skill.

## See
Use the skill twice in a row.

# How many classes a character can have
example: characters can have 4 classes | up to 8 classes per character | only one class per character
say: classes per character, class per character, can have ... classes, can have ... class, up to ... classes, multiclass* limit, number of classes, multiclass*
weak: class*, multiclass*, per, limit, most, up, different, character*
not: penalty, experience, skill*, feat*
table: ruleset
rows: Label = MULTICLASS_LIMIT
takes: number 1 to 8
bounds: more than 8 the game doesn't know
set: Value = n
called: Each character
told: 1 = one class, no multiclassing | up to {n} classes
step: 1
sure: only read
sources: ruleset.2da

## Know
- The server and every player need the same number, so every player needs the hak.
- Characters that have more classes already keep them.

## See
Level up somebody with that many classes: a new class can't be chosen.

# The abilities of a new character
example: the highest ability of a new character is 20 | new characters can have abilities up to 16
say: highest ability, max* ability, abilities up to, ability ... at the start, ability ... new character*, abilities ... new character*, new characters can have
weak: new, character*, abilit*, highest, start, score*, most
not: point*, need*, feat*, race*, lowest, min*
table: ruleset
rows: Label = CHARGEN_BASE_ABILITY_MAX
takes: number 8 to 100
set: Value = n
called: The highest ability of a new character
told: {n}, before the bonus of the race
step: 2
sure: only read
sources: ruleset.2da

## Know
- How many points there are for them is another change: "35 points for the abilities". Every player needs the hak.

## See
Make a new character, and raise an ability as far as it goes.

# Levels with full hit points
example: full hit points up to level 5 | always full hit points at level up | maximum hit points for the first 10 levels
say: full hit points, max* hit points, always ... hit points, maximal hit points
weak: hit points, level*, full, max*, first, always, get*
table: ruleset
rows: Label = MIN_LEVEL_FOR_MAX_HP
takes: level, always | every level | each level | at level up = 40
set: Value = last
called: The whole hit die at each level-up
told: up to level {n}
sure: only read
sources: ruleset.2da

## Know
- As the game is, the first three levels give the whole die, and after that it is rolled. A module can be set so that nobody ever rolls, and then this number isn't asked.

## See
Level up somebody: the hit points are the whole die and the constitution.
