# Creatures by level, encounters and equipment
Choosing
1. Ask for the party's level and size if it isn't known.
2. Level is the sum of the creature's class levels. Challenge rating (CR) is what the toolset works out from everything it
   has. Compare CR, not level, with the party. As rules of thumb: for four players of level L, one creature of CR L
   is a fair fight; for a lone player start near CR L minus 2 or lower. More creatures at once are much harder than one.
3. Go up through the area: easy near the entrance, hardest at the end, with room to rest between.

Changing level: `edit_blueprint` with copy_of and values {"Classes": "Ranger 7"}, or "7" for the class it has: hit points, feats, skills and spells come with it.
Read the new CR.

Placing
- Fixed creature: place it from the palette (objects guide). It is always there and doesn't come back by itself.
- Encounter: draw its shape where players will walk INTO it, add the creatures, set difficulty, minimum and maximum. Place
  its spawn points on walkable ground, out of sight. The game picks from the list by party level, so include weaker
  and stronger kinds. For it to repeat, turn on respawn, set the time and Spawn Option Continuous.
- Hostile creatures need the Hostile faction. Guards and townsfolk must not have it.

Equipment
0. `edit_blueprint` or `set_properties` with wears does it all: ["black full plate", "Longsword", "left hand: Large Shield"]. The steps by hand:
1. `press_button` Inventory, find the item with `read_lists` under=["Weapons"] and so on, then `choose_item` with its path and
   drag_onto the slot in the picture (weapon left, armor, shield, helmet and cloak on the right, small slots below). If the
   creature lacks the proficiency feat, the toolset offers to add it: Yes. What was in the slot moves to its contents.
   A weapon can also be too big for the creature.
2. A two-handed weapon leaves no room for a shield. Bows need arrows, crossbows bolts, slings bullets, in their own slots.
3. Animals and monsters use creature weapon and creature hide slots. Don't remove those.
4. The standard AI script also drops random treasure; local int X2_L_NOTREASURE = 1 on the creature stops that. Items are only dropped on death if marked Droppable. Leave strong gear undroppable unless the user wants it as loot.
5. OK may warn about spells or feats of a standard creature. That is the original creature's own data: Yes keeps it.
6. Changing the blueprint doesn't change creatures already placed. Place them again, or right-click the
   blueprint and update the instances, which also overwrites their individual changes.
All fields and scripts are in the creatures guide, balance and spawn settings in the encounters guide, custom gear in items.

`save_module`, then `inspect_monsters` for the area, and `verify_creature` with the level, CR range and gear you were asked
for. That shows what is saved, not how the fight feels: say it still needs a play test.
