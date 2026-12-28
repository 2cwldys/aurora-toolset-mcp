# Chests and other loot
**Rare things with a name and a story, now and then:** `make_finds(what="the chests in the Old Crypt hand out three rare finds")`, guide `rarities`.
Placing: choose a container from the placeables palette, then place it like any object (objects guide), against a wall and
facing the room.

It must have Has Inventory and Usable on, and Static off, or nobody can open it.

Fixed loot: open its Inventory and add the items. Every player finds the same things, once.
Random loot: easiest is a chest from the palette's Treasure > Low, Medium or High. Its scripts (x0_o2_anylow and so on, on
OnOpen and OnDeath) are already right. For another container, set one of these on OnOpen:
| Script | Gives |
|---|---|
| nw_o2_generallow, nw_o2_generalmed, nw_o2_generalhig | treasure by the opener's class (nw_o2_class* are identical) |
| nw_o2_bookshelf | scrolls and books |
Those nw_o2 scripts fill the chest once, for whoever opened it. On OnDeath they give nothing if the chest is smashed without
ever being opened, because there was no opener. If bashing should pay too, use a small own OnDeath script (recipes guide).
Read OnOpen before adding loot by hand, or it gives both.
**A list of your own, drawn by chance:** `set_properties("Cave > CHEST", {"By Chance": "2 of: Ruby x3, Healing Potion; in 50 %; up to 100 gold; again after 20 minutes"})`. `x3` comes three times as often,
"in 50 %": each draw stays empty half of the time, "again" fills it anew once it is empty. All parts but the names may be left out; "none" takes it off. For a creature, too: it leaves that behind.
As a starting point, low fits party levels 1 to 5, medium 6 to 10, high above that. Ask what the user wants on a server:
these scripts don't refill, so respawning loot needs a custom script.
In its Inventory window, `choose_item` with drag_onto a spot in the empty Contents list.

Lock: turn on Locked, set the open lock DC. For a key, set the key TAG to the tag of a key item, and make sure that item
exists somewhere players can reach. Key required means it can't be picked.
Trap: turn on Trapped, choose the type, set detect and disarm DC. Match them to the party's level.

`save_module`, then `verify_loot` for the area. Better chests belong behind harder fights or locks, not by the entrance.
