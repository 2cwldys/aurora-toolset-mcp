# Update 617: Ships that sail from port to port

2026-12-29 · follows [update 616](0616-a-game-that-no-list-knows-still-goes-first.md)

## What changed

- **A captain takes players from port to port:** *"a captain takes players from Millbrook to Port Elm for 50 gold"*. They pay at the quay, stand on deck while the ship is at sea, and go ashore on the other side.
- **Players own ships:** *"players can buy the Merry Gull for 5000 gold"*. Each owner has a deck of their own, with cabin and hold, and steers it wherever there is a port.
- **Ships meet out at sea, and are boarded:** pirates, merchants, and other players, if you want that. A rope at the rail leads over.
- **Storms**, as often as you say.

## What it does for you

Two ports and one ship make a world larger than ten doors do. People wait on deck, talk, and hope that the black sails go on.

## Good to know

- A port gets the largest ship on its water that has room, so there is something to go aboard.
- The helmsman stands at the wheel, for stairs of a ship's width are a way now, for people everywhere.
- Who owns which ship stands in the module's database and is there after each restart.
- The idea of a ship as an area of its own comes from ActionReplay's ship system in *City of Winds* by Mithreas. None of its code is in here.
- **Local agents** `make_system` with sentences like these, guide `seafaring`. Build ports and ships first. Then `inspect_module("play: in Millbrook, with 1000 gold, talk to the captain, ...")` and play one voyage to its end
- **Pitfalls** [A deck under water, stairs that were no way, and a jump to nowhere](../docs/PITFALLS.md)
- **Wiki** feature: [Ships that sail](../aurora_mcp/libraries/seafaring/study/seafaring.md)

## Commits in it

- Ships that sail from port to port, are owned, and are boarded at sea
- Narrow stairs are a way, too
- A port has a ship on its water, and the helmsman stands at the wheel
- Ships that sail: a page of their own, and a ship's name says nothing about the voyage
