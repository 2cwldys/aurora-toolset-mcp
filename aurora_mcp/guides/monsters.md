# Creatures by level, encounters and equipment
Choosing
1. Ask for the party's level and size if it isn't known.
2. Level is the sum of the creature's class levels. Challenge rating (CR) is what the toolset works out from everything it
   has. Compare CR, not level, with the party. For four players of level L, one creature of CR L is a fair fight. For a
   lone player start near CR L minus 2 or lower. Two equal creatures count roughly as CR + 2, four as CR + 4.
3. Go up through the area: easy near the entrance, hardest at the end, with room to rest between.

Changing level: make a copy of the blueprint first (never edit a standard one). Set class levels in its properties, then
look at hit points, feats, skills and spells again, since those don't always follow. Read the new CR.

Placing
- Fixed creature: place it from the palette (objects guide). It is always there and doesn't come back by itself.
- Encounter: draw its shape where players will walk INTO it, add the creatures, set difficulty, minimum and maximum. Place
  its spawn points on walkable ground, out of sight. The game picks from the list by party level, so include weaker
  and stronger kinds. For it to repeat, turn on respawn and set the time.
- Hostile creatures need the Hostile faction. Guards and townsfolk must not have it.

Equipment
1. In the creature's Inventory, drag items to the slots. An item it can't use won't go in: it needs the proficiency feat
   for that weapon, armor or shield, and may be too small for the weapon.
2. A two-handed weapon leaves no room for a shield. Bows need arrows, crossbows bolts, slings bullets, in their own slots.
3. Animals and monsters use creature weapon and creature hide slots. Don't remove those.
4. Items are only dropped on death if marked Droppable. Leave strong gear undroppable unless the user wants it as loot.
5. Changing the blueprint doesn't change creatures already placed. Place them again, or update the instances.

`save_module`, then `inspect_monsters` for the area, and `verify_creature` with the level, CR range and gear you were asked
for. That shows what is saved, not how the fight feels: say it still needs a play test.
