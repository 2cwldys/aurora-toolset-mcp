# Update 752: After the brawl

2027-01-01 · follows [update 751](0751-it-burns-it-bubbles-and-it-hangs-from-the-ceiling.md)

## What changed

- **Rooms have a past.** *"A tavern after a brawl"*, *"a throne room in ruins"*, *"a ransacked library"*, *"an abandoned tavern"*: chairs and tables lie around, some are broken, statues have fallen, and rubble lies in the ruin. In the tavern one table still stands, so somebody can go on drinking there.
- **What stands there can break or fall over.** *"The tables are overturned"*, *"the throne lies broken"*: the furniture of the room itself changes, where it stands. The jugs of a table that falls lie on the floor.
- **Every thing of our own can be broken.** *"A broken throne"*, *"a smashed cart"*, *"a shattered statue of a knight"*: it breaks along a jagged edge, each half falls until it rests, and pieces lie around it.
- **Or overturned.** *"An overturned table"*, *"a toppled statue of a lion"*: it tips over its edge, as it would in truth.
- **Nobody sits on a chair that lies on the floor.** Whoever sits down looks for one that stands.

## What it does for you

Six whole wishes were made with the tools alone, and all that was asked for in them was found in the files. The tavern, the throne room, the library and twenty-five broken and overturned things were looked at in pictures.

## Good to know

- Chairs, tables, barrels, crates, bookcases and pillars that are broken are those of the game.
- From outside, "a village in ruins" is still an ordinary village.
- **Local agents** `furnish(what="the room after a brawl", area="Tavern")`, `furnish(what="one throne broken", area="Throne Room")`, `make_thing(what="a shattered statue of a knight", area="Hall")`
- **Pitfalls** [Two men sat in the air over overturned chairs](../docs/PITFALLS.md)
- **Wiki** feature: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- Rooms have a past: after a brawl, in ruins, abandoned
