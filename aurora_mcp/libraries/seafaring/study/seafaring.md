<!-- study: feature | ⛵ | Ships that sail | A captain takes players from port to port, they stand on deck on the way, own ships of their own, and board others out at sea | seafaring, make_system | sail_harbor.webp -->
# Ships that sail

*"A captain takes players from Millbrook to Port Elm for 50 gold."* They pay at the quay, stand on deck while the coast goes by, and somewhere on the way another sail comes nearer.

<div align="center">
<img src="../../../../docs/images/sail_harbor.webp" alt="Captain Ilsa with red hair and a long brown coat stands on the quay of Port Elm between crates and a barrel. Behind her a merchant ship of 32 meters lies on the water" width="80%">
</div>

A door leads to the next area in a moment. A ship makes a journey of it: one waits, one talks to the others at the rail, one hopes that the black sails go on. That is why it is worth having, even between two ports only.

## Say it like this

| You say | What happens |
|---|---|
| "a captain takes players from Millbrook to Port Elm for 50 gold" | A captain in each port, and a passage in their talk |
| "they travel on the Merry Gull, and the voyage takes two minutes" | They stand on the deck of that ship on the way |
| "players can buy the Merry Gull for 5000 gold" | Each buyer owns a ship that looks like her |
| "the pirates of the Black Wake attack one voyage in four" | A second ship comes alongside, and its crew jumps over |
| "players can board each other's ships at sea" | Two ships of players can be roped together |
| "every third voyage goes through a storm" | Rain, lightning, and a rough sea |
| "how do the ships sail?" | What is there now |
| "take the ships away" | The rules go, the people and the ships stay |

## A voyage

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_sail_tall.svg">
  <img src="../../../../docs/images/flow_sail.svg" alt="A player asks the captain in the port and pays. They stand on deck, and the ship casts off. Another ship may come alongside. Then there is land ahead, and they go ashore" width="100%">
</picture>

<div align="center">
<img src="../../../../docs/images/sail_wheel.webp" alt="A helmsman with brown curls, a white shirt and a blue vest stands on the stern deck of the Merry Gull, beside the large wooden wheel. Around the ship is open sea" width="80%">
</div>

An example: Anna and Bert want to go to Port Elm. Anna asks the captain and pays for both, for Bert stands beside her. It gets dark for a moment, and they are on the Merry Gull. The helmsman calls "Cast off!". Halfway the Black Wake comes alongside, and three pirates jump over the rail. Anna fights on deck, Bert takes the rope and looks around on the other ship. When the pirates are dead the ropes are cut, and Bert is back on the right side: nobody is left behind.

<div align="center">
<img src="../../../../docs/images/sail_pirates.webp" alt="Six pirates in red scarves and dark vests with gold stand on the deck of the Black Wake around the mast, each with a blade in the hand" width="80%">
</div>

## A ship of one's own

- **They buy it at any captain**, and it waits at the quay of that port. "Take me aboard" leads to it.
- **The helmsman asks where to.** Friends who are in their party may steer, too.
- **It is theirs for good.** Who owns which ship and where it lies stands in the database of the module, so it is there after each restart.
- **Each owner has a deck of their own.** You build one ship, and the server lays down a copy for each of them. Cabins and hold come with it.
- **Whoever leaves the game at sea** finds the ship in a port the next time. An empty ship sails home by itself.

## Boarding others

This is off until you say it, for not everybody wants to be robbed.

- **Pirates and other ships of yours** come as often as you say. Peaceful merchants come alongside, too, and trade or talk instead of fighting.
- **Ships of other players** only meet out at sea, never in a port. Whoever was caught can cut the ropes after half a minute, and then has peace for a while.
- **A rope at the rail** leads over to the other deck, and back.

## What has been thought of

- **Two groups at the same time:** each has its own ship. Strangers don't stand on your deck.
- **Somebody comes too late:** whoever isn't near when their friend pays stays in the port, and pays nothing.
- **In the middle of a fight** no captain takes anybody along. Else a ship would be a way out of each fight.
- **A port without a ship** looks wrong. So the largest ship that has room lies on the water near the captain. If only a boat has room, it is a boat.

## Ideas for your world

- **The dangerous way is the short one.** By road it takes three areas and a bribe, by sea one storm.
- **A cargo that must not get wet,** or a passenger whom nobody may see.
- **An island without a road.** Only who owns a ship or finds a captain with courage comes there.
- **The ship as a home:** the hold is a room like any other, with chests, beds and a cook.
- **A captain who takes no gold,** but asks what they have seen.

## Step by step

1. **Build two ports.** *"A harbor village by the sea, called Port Elm."*
2. **Build the ship.** *"The Merry Gull, a merchant ship at anchor, with a cabin and a hold."*
3. **Say who sails where**, and for how much.
4. **Say yes.**
5. **Try it at once:** *Play* in our own toolset, or let your agent play it in words. You pay, sail and arrive there as well.
6. **Then pirates, a price for the ship, a storm**, one sentence after the other.

## When it goes wrong

- **"Between which ports shall they sail?"** One of the names isn't an area of this module.
- **They only close their eyes and are there:** no ship was named. Build one with a deck, and say "they travel on the Merry Gull".
- **Nobody can buy a ship:** there is none with a deck yet.
- **The hatch leads to the deck of somebody else:** set its way once more, *"the hatch of the Merry Gull leads to her hold"*.
- **The captain is dead or gone:** *"Mara in Port Elm sails to Millbrook"* gives the port another one.

## For agents

- One tool, `make_system`, and guide `seafaring` with all that can be said. Ports and ships are areas, so build them first: `new_area(name="The Merry Gull", rooms="a merchant ship at anchor, with a cabin and a hold")`.
- Play one voyage to its end before you say that it is done:

```
inspect_module("play: in Millbrook, with 1000 gold, talk to the captain, say travel by ship, say Port Elm, wait two minutes")
```

- "at the wheel", "at the bow" and "at the stern" are places for people on a ship. The wheel itself belongs to the ship and isn't made as a thing.
- It is a script of ours, `au_sail`, with its source beside it. The idea of a ship as an area of its own, and of ships that are roped together, was learned from the ship system by ActionReplay in *City of Winds* by Mithreas. None of its code is in here. Thanks to both.
