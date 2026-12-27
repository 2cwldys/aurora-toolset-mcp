# Skills without training
example: everybody can use tumble untrained | open lock works without training | use magic device can not be used untrained | pick pocket needs no ranks
say: untrained, without training, without ranks, need* no (rank*|training), needs training, need training, without a rank
weak: rank*, train*, use*, skill*, work*, everybody, everyone, anybody
of: skill
table: skills
takes: one of, can not be used untrained | not untrained | needs training | need training | must be trained = 0, untrained | without training | without ranks | without a rank | no ranks | no rank | no training = 1
set: Untrained = n
told: 0 = only with at least one rank | 1 = also without a single rank
sure: as in the game's own tables
sources: skills.2da

## Know
- The ability and items count for it even then.

## See
The skill on the character sheet of somebody without a rank in it.

# Skills for all classes
example: everybody can learn use magic device | all classes can take perform | animal empathy is only for its classes
say: everybody can*, everyone can*, all classes can*, any class can*, for (everybody|everyone|all classes|all), only for ... class*, only ... class*
weak: skill*, learn*, take*, use*, class*, rank*
not: untrained, class skill*, training
of: skill
table: skills
takes: everybody, everybody = 1, only = 0
set: AllClassesCanUse = n
told: 1 = every class can learn it | 0 = only classes that have it in their list
sure: as in the game's own tables
sources: skills.2da

## Know
- For a class that doesn't have it in its list it costs two points for each rank. "Fighters get perform as a class skill" is another change.

## See
Level up somebody of another class: the skill is in the list.

# Whether armor hinders a skill
example: armor does not hinder hide | tumble has no armor check penalty | open lock gets an armor check penalty
say: armor check*, armor penalty, armor ... hinder*, hinder* ... armor, in heavy armor, armor doesn't matter
weak: armor, penalty, hinder*, check*, skill*, heavy
of: skill
table: skills
takes: yes = 1, no = 0
set: ArmorCheckPenalty = n
told: 0 = as good in armor as without | 1 = armor makes it harder
sure: as in the game's own tables
sources: skills.2da

## Know
- How much an armor or a shield hinders stands with them: "full plate has a check penalty of 3".

## See
Put on heavy armor and look at the skill on the character sheet.

# Which ability a skill goes by
example: intimidate goes by strength | the key ability of heal is intelligence | use dexterity for disable trap
say: go* by, key ability, depend* on, based on, use* ... for, ability of, uses
weak: key, ability, use*, base*, skill*, modifier
of: skill
table: skills
takes: one of, strength | str = STR, dexterity | dex = DEX, constitution | con = CON, intelligence | int = INT, wisdom | wis = WIS, charisma | cha = CHA
set: KeyAbility = n
told: STR = strength | DEX = dexterity | CON = constitution | INT = intelligence | WIS = wisdom | CHA = charisma | {n}
sure: as in the game's own tables
sources: skills.2da

## Know
- It counts at once for everybody who has the skill, monsters as well.

## See
The skill on the character sheet: its part from the ability is another.
