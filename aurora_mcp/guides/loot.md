# Chests and other loot
Placing: choose a container from the placeables palette, then place it like any object (objects guide), against a wall and
facing the room.

It must have Has Inventory and Usable on, and Static off, or nobody can open it.

Fixed loot: open its Inventory and add the items. Every player finds the same things, once.
Random loot: use a standard treasure script on BOTH OnOpen and OnDeath, so bashing the chest open gives loot too. Each
fills the chest once.
| Script | Gives |
|---|---|
| nw_o2_generallow, nw_o2_generalmed, nw_o2_generalhig | general treasure |
| nw_o2_classlow, nw_o2_classmed, nw_o2_classhig | treasure suited to the opener's class |
| nw_o2_bookshelf | scrolls and books |
The standard chests in the palette often have one already: read OnOpen before adding loot by hand, or it gives both.
As a starting point, low fits party levels 1 to 5, medium 6 to 10, high above that. Ask what the user wants on a server:
these scripts don't refill, so respawning loot needs a custom script (scripts guide).

Lock: turn on Locked, set the open lock DC. For a key, set the key TAG to the tag of a key item, and make sure that item
exists somewhere players can reach. Key required means it can't be picked.
Trap: turn on Trapped, choose the type, set detect and disarm DC. Match them to the party's level.

`save_module`, then `verify_loot` for the area. Better chests belong behind harder fights or locks, not by the entrance.
