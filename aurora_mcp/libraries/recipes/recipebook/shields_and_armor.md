# How much a shield protects
example: large shields give 3 armor class | tower shields give 4 ac
say: ac, ac, protect*
of: item
table: baseitems
takes: number 0 to 20
set: BaseAC = n
told: armor class +{n}
step: 1
sure: as in the game's own tables
sources: baseitems.2da

## Know
- It is the armor class of a plain one. A bonus on a magic shield comes on top as before.
- Only shields go by this number. For armor the class of its chest piece counts: change_armor.

## See
Put it on and look at the armor class on the character sheet.

# Spell failure of shields
example: small shields have no spell failure | tower shields have 30% spell failure
unit: %
say: arcane spell failure, spell failure, arcane failure, asf, cast* ... with, hinder* ... (cast*|spell*|magic)
weak: spell*, chance*
of: item
table: baseitems
takes: number 0 to 100
set: ArcaneSpellFailure = n if filled
told: 0 = no spell fails for it | **** = no spell fails for it | {n}% of the arcane spells fail
step: 50%
sure: as in the game's own tables
sources: baseitems.2da

## Know
- It counts for wizards, sorcerers and bards, and only for spells with gestures.

## See
Put it on: the character sheet shows the spell failure.

# Spell failure of armor
example: leather armor has no spell failure | halve the spell failure of full plate
unit: %
say: arcane spell failure, spell failure, arcane failure, asf, cast* ... in, hinder* ... (cast*|spell*|magic)
weak: spell*, chance*
of: armor
table: armor
takes: number 0 to 100
set: ARCANEFAILURE% = n
told: 0 = no spell fails in it | {n}% of the arcane spells fail
step: 50%
sure: as in the game's own tables
sources: armor.2da

## Know
- It counts for wizards, sorcerers and bards, and only for spells with gestures.

## See
Put it on: the character sheet shows the spell failure.

# How agile one stays in armor
example: full plate allows 3 dexterity bonus | the maximum dexterity bonus of chainmail is 4
say: dexterity bonus, max dexterity, maximum dexterity, dexterity, dex bonus, dex, agil*
weak: allow*, bonus*, limit*, max
of: armor
table: armor
takes: number 0 to 100, unlimited = 100
set: DEXBONUS = n
told: 100 = no limit for the dexterity bonus | at most +{n} from dexterity
step: 1
sure: as in the game's own tables
sources: armor.2da

## Know
- It limits how much a high dexterity adds to the armor class, and nothing else.

## See
Put it on with a dexterity of 18: the armor class says how much still counts.

# How much armor hinders skills
example: full plate has a check penalty of 4 | leather armor has no armor check penalty
say: armor check penalty, check penalty, armor check, penalty, hinder* ... skill*
weak: skill*, armor
of: armor
table: armor
takes: number 0 to 40
set: ACCHECK = n * -1
told: 0 = hinders no skill | -{n} on Hide, Move Silently, Tumble and others
step: 1
sure: as in the game's own tables
sources: armor.2da

## Know
- Which skills it touches stands in another table: "armor doesn't hinder Hide" changes that.

## See
Put it on and look at the skill Hide on the character sheet.

# How much shields hinder skills
example: tower shields have a check penalty of 5 | small shields have no check penalty
say: armor check penalty, check penalty, armor check, penalty, hinder* ... skill*
weak: skill*, armor
of: item
table: baseitems
takes: number 0 to 40
set: ArmorCheckPen = n * -1
told: 0 = hinders no skill | -{n} on Hide, Move Silently, Tumble and others
step: 1
sure: as in the game's own tables
sources: baseitems.2da

## Know
- It comes on top of the penalty of the armor.

## See
Put it on and look at the skill Hide on the character sheet.
