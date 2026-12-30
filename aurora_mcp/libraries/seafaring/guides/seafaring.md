<!-- wiki: ⛵ | Ships that sail | From port to port, on a ship of one's own, and boarded at sea | seafaring -->
# Ships that sail

A captain in each port takes players to the others. They pay, stand on the deck while the ship is on its way, and go ashore where they wanted to go. Players can also buy a ship, sail it with their friends, meet pirates or merchants, and lay it alongside the ship of somebody else and cross over.

## How to build it

1. **Two ports at least.** Each is an area of its own, best one with a shore: `new_area(name="Port Elm", rooms="a harbor village by the sea")`.
2. **A ship with a deck**, if they shall see the voyage: `new_area(name="The Merry Gull", rooms="a merchant ship at anchor, with a cabin and a hold")`. The cabins below come with it, and they belong to the ship. Without a ship they close their eyes and are there.
3. **Say who sails where**: `make_system(what="a captain takes players between Millbrook and Port Elm for 50 gold. They travel on the Merry Gull")`. Who stands in the port already and looks like a sailor is asked. Else a captain comes, who waits near the water.
4. **Ships to buy**: `make_system(what="players can buy the Merry Gull for 5000 gold")`. One deck is enough for all: each owner gets a ship of their own that looks like it.
5. **What happens at sea**: a second ship with its crew, for example `new_area(name="The Black Wake", rooms="the deck of a pirate ship")` and `make_person(who="six pirates, hostile", area="The Black Wake")`. Then `make_system(what="the pirates of the Black Wake attack one voyage in four")`.
6. Read what the answer says, and tell the user what is STILL OPEN or NOT DONE.

## What can be said

- **Passages:** "a captain takes players from Millbrook to Port Elm for 50 gold", "a ferry between Millbrook, Port Elm and the Isle", "Captain Rolf in Millbrook sails to Port Elm on the Merry Gull", "no ship goes to the Isle any more"
- **What it costs, and how long it takes:** "a passage costs 20 gold", "the passage is free", "the voyage takes two minutes"
- **Ships of their own:** "players can buy the Merry Gull for 5000 gold", "players can own ships and travel the seas with them", "the Merry Gull is no longer for sale"
- **At sea:** "the pirates of the Black Wake attack one voyage in four", "pirates attack now and then", "no pirates any more", "every third voyage goes through a storm", "no storms"
- **Boarding:** "players can board each other's ships at sea", "nobody can board the ships of others"

"how do the ships sail?" tells what is there now. "take the ships away" takes off the rules, the lines in the talks and what stands in the module's scripts. The people and the ships stay.

## Try it

`inspect_module("play: in Millbrook, with 1000 gold, talk to the captain, say travel by ship, say Port Elm, wait two minutes")` plays the voyage to its end. On the way they can talk to the helmsman, `use Over to the Black Wake` when pirates are alongside, and `attack all enemies`.

## What comes by itself

- **A ship on the water of each port**, the largest that has room near the captain, or a boat. None where a ship lies already. It is only a sight, and goes with the ferry.
- **A helmsman at the wheel** of each ship with a deck. "at the wheel", "at the bow" and "at the stern" are places for others, too: `make_person(who="a lookout, at the bow", area="The Merry Gull")`.

## How it works in the game

- **The captain** has a line of their own in their talk, "I want to travel by ship.", and beside it all that they said before.
- **On the way** the crew calls out what happens. A passenger is put ashore at the end. An owner stays on board, tells the helmsman where to go next, or goes ashore.
- **The party** comes along if they stand near and somebody pays for all. On a ship of one's own they steer as well.
- **Each voyage has its own ship.** The first one is the deck that you built. While it is at sea the next passengers get a copy of it, which goes away afterwards.
- **An enemy ship** comes alongside, and half of those on it who are enemies jump over. A rope at the rail leads to the other deck. When all of them are dead, or after a while, the ropes are cut. Nobody is left behind.
- **Ships of other players** can be boarded only if the rule says so, and only out at sea. Whoever was caught needs half a minute to cut the ropes, and then nobody catches them for a while. On these decks players can hurt each other.
- **Who owns which ship** and in which port it lies is kept in the campaign database `au_sail`. It is still there after a restart. A ship whose owner went away sails home by itself.

## When it goes wrong

- **"Between which ports shall they sail?"** One of the names is no area of this module. Say the names as `world()` tells them.
- **"There is no ship yet that players could buy"**: build one with a deck, and say the sentence again.
- **A door on deck leads to the deck of another ship:** set the transition of the hatch again with `link_areas`. The copy of a ship follows the doors of the one you built.
- **The captain is gone:** the check says so. Say who sails there now: "Mara in Port Elm sails to Millbrook".
