# Update 615: A ship with a deck to walk on, and rooms below

2026-12-29 · follows [update 614](0614-a-schoolhouse-with-a-classroom-rows-of-desks-and-a.md)

## What changed

- **A whole ship on open water, whose deck one walks on**, with its hatch, masts and wheel: *"a merchant ship at anchor"*.
- **Its rooms lie in a second area below the deck:** *"below deck: a captain's cabin, a galley and a hold"*. The hatch leads there and back.
- **The crew stays on deck**, unless you send somebody below.

## What it does for you

Ports, smugglers and pirates have a place now, in one sentence. Before, a ship was a room in a dungeon.

## Good to know

- The ship itself is the game's own, from its tileset Sea Ships. It lies still: sailing from port to port is what we build next.
- Gulls and waves belong on deck. Below, one hears the wood.
- **Local agents** `new_area(name="...", rooms="a merchant ship at anchor")` and then `new_area(name="Below Deck", inside_of="NAME OF THE SHIP > Boat 5", rooms="a captain's cabin, a cargo hold")`
- **Pitfalls** none: what came up with the ships stands with update 610
- **Wiki** feature: [Rooms, and places under the open sky](../aurora_mcp/libraries/rooms/study/rooms.md#a-ship-with-a-deck)

## Commits in it

- The page about rooms shows a ship with a deck
