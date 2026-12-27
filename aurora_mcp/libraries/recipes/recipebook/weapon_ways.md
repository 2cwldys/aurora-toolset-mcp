# What kind of damage a weapon does
example: clubs do piercing damage | rapiers slash instead of pierce | morningstars do bludgeoning damage
say: pierc*, bludgeon*, blunt, slash*
weak: damage, do, does, deal*, kind*, type*
of: item
table: baseitems
takes: one of, slashing and piercing | piercing and slashing = 4, bludgeoning and piercing | piercing and bludgeoning = 5, piercing | pierce | pierces = 1, bludgeoning | bludgeon | blunt = 2, slashing | slash | slashes = 3
set: WeaponType = n
told: {n} damage
sure: as in the game's own tables
sources: baseitems.2da

## Know
- It decides which damage reduction counts, such as that of skeletons against blades. The dice stay.
- Weapons that shoot take the kind of damage from their ammunition.

## See
The combat log names the kind of damage.

# Which weapons are light enough for Weapon Finesse
example: longswords can be used with weapon finesse | weapon finesse works with scimitars | no weapon finesse for rapiers
say: finesse
weak: weapon, feat, light, dexterity
of: item
table: baseitems
takes: yes = 3, no = ****
set: WeaponFinesseMinimumCreatureSize = n
told: **** = no Weapon Finesse with it | works with Weapon Finesse
sure: as in the game's own tables
sources: baseitems.2da

## Know
- The feat is still needed. In the table stands from which size on somebody is large enough: 3 is a human, 2 a halfling, and the rapier has 3.

## See
A character with the feat and more dexterity than strength gets the better attack bonus with it.

# Weapons for the quick fists of monks
example: monks can use quarterstaffs as monk weapons | the short sword is a monk weapon | kamas are no monk weapon
say: monk weapon*, weapon* (for|of) monk*, flurry
weak: monk*, weapon*, use*
of: item
table: baseitems
takes: yes = 1, no = ****
set: IsMonkWeapon = n
told: **** = no weapon for monks | 1 = monks keep all their attacks with it | {n}
sure: as in the game's own tables
sources: baseitems.2da

## Know
- With such a weapon a monk keeps the attacks of the open hand. In the game's own table the kama and the torch are such weapons.

## See
Look at the attacks of a high monk on the character sheet with it in the hand.
