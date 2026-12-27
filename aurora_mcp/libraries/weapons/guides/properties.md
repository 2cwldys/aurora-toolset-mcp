<!-- wiki: 🗡️ | Properties of your own | What a sword, a ring or an armor does, under a name of its own | Rules and magic -->
# Properties of things, of your own

`make_rule("a weapon property called Soulbiting: +1d6 damage against elves, and it heals the wielder 3")` makes a property with a name that players read on the thing and builders find in the toolset. `preview` with the same sentence
shows it first. Several, or a property with a spell or skill that belongs to it: one in each line of one call.

Only one thing with one effect? That needs no property of its own: `edit_blueprint(..., effects=[{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}])`, guide items.

## For which things
"weapon property", "armor property", "for rings and amulets", "for bows", "a helmet property", "an item property" for all. The game only knows kinds of things: melee weapons, staves, bows and slings, throwing weapons, ammunition, gloves, armor and shields, helmets,
and all that is worn besides (rings, amulets, cloaks, boots, belts, bracers). "For swords" is for all melee weapons. What the game doesn't have on a kind of thing leaves that kind out, and the answer says so.

## What it does
- **Bonuses:** "+1d6 fire damage", "+2d6 damage against undead", "+2 enhancement", "+3 armor against evil", "+2 strength", "+4 hide and listen" (own skills, too), "+2 will saves", "+3 saves against poison", "1d8 damage on critical hits". With - it is a burden.
- **Protection:** "resist cold 10", "50% immune to fire", "immune to fear and poison", "damage reduction 10/+2", "spell resistance 18", "regenerates 1".
- **More:** "heals the wielder 3" (with each hit), "haste", "darkvision", "true seeing", "freedom of movement", "keen", "red light", "only for clerics".
- **On a hit:** "on a hit a chance of 25% to slow for 3 rounds, DC 16" is an effect of the game if it knows these numbers. All else that a spell can do to one or to all around comes with a script: "on a hit a chance of 10% to do 2d6 fire damage to all
  around, reflex half, DC 18", "on a hit the wielder gets haste for 2 rounds". On armor it means whoever strikes the wearer. Words: guide spells.
- **Strengths:** "1d4/1d6/2d6 fire damage", "+1/+2/+3 armor". **A choice:** "with a choice of fire, cold or acid, 1d6 damage".
- Words that no effect knows are refused by name, and nothing is made. What a PERSON can do is a feat: guide rules.

## Give it to things
- **A weapon or a shield from a sentence:** `make_thing("a longsword called Elfbane, +2, Soulbiting, with a red glow")`: its look and its magic in one call. With a choice and a strength: "Elemental Bane cold 1d6".
- `edit_blueprint(kind="item", name="Elfbane", copy_of="nw_wswls001", effects=[{"effect": "Soulbiting"}])`. With a choice "Elemental Bane > Cold", with strengths a value "1d6". `remove_effects=["Soulbiting"]` takes all of it away again.
- By hand in the toolset: it stands in the list of properties of an item. The thing then only has the name of it. When a player puts it on, the script `prop_put_on` gives it the rest, for good. A creature that carries such a thing doesn't start that script: give it to
  its things with `edit_blueprint`.
- In a script: `AddItemProperty(DURATION_TYPE_PERMANENT, ItemPropertyCustom(88), oItem);` and `ExecuteScript("prop_put_on", oItem);`. The number is in the answer.

## Change it
Things that have it keep what they got. So take it off them first (`remove_effects`), say the whole sentence again under the same name (the row stays), and give it to them again.

## What is written
In the hak: a row in itempropdef.2da and one in itemprops.2da, behind the last one of the game and of the user's own haks; tables for choices (ipx_) and strengths (ipc_); prop_parts.2da, which says what of the game belongs to it; for a hit a row in spells.2da and one in
iprp_onhitspell.2da. The names go into the .tlk. In the module: `prop_put_on`, `prop_on_equip` for the event OnPlayerEquipItem (it calls the script that was there before), and hit_ scripts.

In the toolset it was seen: in the list of an item, given with `edit_blueprint` and by hand. In the running game it wasn't tried yet: say so, and ask the user to put the thing on and strike once before players do.
