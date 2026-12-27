# Which feat an item needs
not: finesse, monk weapon*
example: small shields can be used by everybody | a katana needs no feat | rapiers need the feat Weapon Proficiency (martial) | everyone can use bows
say: us(e|es|ed|able) ... by, can ... use*, can be used, usable, need* ... feat*, requir* ... feat*, need* no, wield*, equip*, can be worn, can wear, proficiency
weak: feat*, wear*, worn, restriction*, requir*, usable, used
of: item
table: baseitems
takes: feat, everybody = ****, nothing = ****
set: ReqFeat# = n
told: **** = everybody can use it, no feat is needed | one needs {n}
sure: as in the game's own tables
sources: baseitems.2da

## Know
- One of up to five feats is enough. Blueprints with "Use Limitation" on them keep it.
- Armor is no part of this: it goes by its armor class, and the game asks for the three armor feats by itself.

## See
Give one to a character without that feat: the item is no longer red, and it can be put on.

# Nobody can put it on
example: nobody can use tower shields | nobody can wield a scythe
say: us(e|es|ed|able) ... by, can ... use*, can be used, usable, wield*, equip*, can be worn, can wear, put on
weak: wear*, worn, used
of: item
table: baseitems
takes: everybody, nobody = 0x00000
set: EquipableSlots = n
told: 0x00000 = nobody can put it on | can be put on
sure: only read
sources: baseitems.2da

## Know
- Monsters and people of the module can't put it on either, and who wears one in the toolset loses it from the hand.
- "back to how it was" gives the slots back.

## See
Try to put one on in the game.
