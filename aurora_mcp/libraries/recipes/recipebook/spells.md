# From which level on somebody can cast a spell
example: Fireball only from level 7 | haste not before level 9 | time stop at level 20
say: from level, not before, before level, at level, only from, level, get*, learn*, cast*, know*
weak: spell*, cast*, only, level*, learn*, can, get*, circle*, earliest
not: circle*, scroll*
of: spell
table: spells
takes: level
set: Bard Cleric Druid Paladin Ranger Wiz_Sorc = circle if filled
told: {books}
sure: as in the game's own tables
sources: spells.2da, cls_spgn_wiz.2da

## Know
- The game knows spell levels, no levels of the caster: it gets the spell level that nobody of the class has before that level.
- Did you mean the spell level itself? Say "spell level 7".
- Who knows the spell already keeps it, in its new place. Scrolls, wands and monsters aren't touched.

## See
The spell book: the spell lies in another level.

# From which level on a class can cast a spell
example: clerics get fireball from level 5 on | bards can cast haste only from level 10
say: from level, not before, before level, at level, only from
weak: spell*, cast*, only, level*, learn*, can, get*, earliest
not: circle*, scroll*
of: class, spell
table: spells
takes: level
set: {class.SpellTableColumn} = circle
called: {spell}
told: {books}
sure: as in the game's own tables
sources: spells.2da, cls_spgn_wiz.2da

## Know
- The game knows spell levels, no levels of the caster: it gets the spell level that nobody of the class has before that level. Wizards and sorcerers share a column.
- Scrolls, wands and monsters aren't touched.

## See
The spell book of somebody of that class.

# The spell level of a spell
example: fireball is a level 4 spell | haste has spell level 5 | magic missile as spell level 0 | raise the spell level of harm to 7
say: circle*
weak: spell*, level*, circle*, is
not: scroll*, wand*
of: spell
table: spells
takes: number 0 to 9
set: Bard Cleric Druid Paladin Ranger Wiz_Sorc = n if filled
told: {books}
step: 1
sure: as in the game's own tables
sources: spells.2da

## Know
- It is for every class that has the spell. For one class alone name it: "clerics get harm as a level 7 spell".
- The higher the spell level, the harder the spell is to resist. Scrolls, wands and monsters aren't touched.

## See
The spell book: the spell lies in another level.

# A spell for a class
example: clerics get fireball as a level 3 spell | give druids haste | bards can cast magic missile as spell level 1 | wizards learn cure light wounds
say: get*, give*, learn*, can cast, can have, know*, have, has, circle*, cast*, use*
weak: spell*, level*, circle*, book*, as, cast*
not: no, not, never, without, lose*, nobody, from level, before level, at level, arcane spell failure
of: class, spell
table: spells
takes: number 0 to 9, unsaid = spell.Innate
set: {class.SpellTableColumn} = n
called: {spell}
told: {books}
sure: as in the game's own tables
sources: spells.2da

## Know
- Classes that share a column of the table get it together: wizards and sorcerers. Without a spell level it gets the one it has for creatures.
- Clerics and druids know it at once. Wizards have to learn it at a level-up or from a scroll, bards and sorcerers at a level-up.

## See
The spell book of somebody of that class.

# A spell that a class loses
example: wizards can not cast time stop | bards lose haste | clerics have no harm | rangers without cure light wounds
say: can not cast, can not learn, lose*, have no, get* no, without, not get, no longer*, not have, remove*, take* away
weak: spell*, cast*, learn*, get*, have, longer, any
of: class, spell
table: spells
takes: nothing
set: {class.SpellTableColumn} = ****
called: {spell}
told: {books}
sure: as in the game's own tables
sources: spells.2da

## Know
- Classes that share a column of the table lose it together: wizards and sorcerers. Scrolls, wands and monsters aren't touched.

## See
The spell book of somebody of that class.

# Nobody can cast a spell
example: nobody can cast time stop | ban the spell harm | no implosion in my world | disable gate
say: nobody can (cast|learn|use), not be cast, ban*, banned, forbid*, forbidden, disable*, remove*, no more, take away, no, not allowed, never, no longer
weak: spell*, cast*, learn*, use*, world, module, game, anymore
not: class*
of: spell
table: spells
takes: nothing
set: Bard Cleric Druid Paladin Ranger Wiz_Sorc = ****
told: {books}
sure: as in the game's own tables
sources: spells.2da

## Know
- Scrolls, wands and other items with it still work, and so do monsters that have it as an ability of their own. A switch in a script is the way for those.

## See
The spell book: the spell isn't there.

# How far a spell reaches
example: fireball has a short range | haste can be cast from far away | cure light wounds at medium range
say: range*, reach*, distance*, from far, from afar, far away
weak: range*, cast*, spell*, away, distance*
not: weapon*
of: spell
table: spells
takes: one of, on oneself | personal | oneself = P, touch | touching = T, short | near | close = S, medium | middle = M, long | far | far away | afar = L
set: Range = n
told: P = only on oneself | T = by touch | S = short, 8 metres | M = medium, 20 metres | L = long, 40 metres | {n}
sure: as in the game's own tables
sources: spells.2da

## Know
- How large the area is that it hits stands in its script and in the columns for the circle on the ground.

## See
Cast it from farther away: the caster walks nearer first.
