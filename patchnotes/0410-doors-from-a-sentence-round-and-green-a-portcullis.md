# Update 410: Doors from a sentence: round and green, a portcullis, or a bookcase that hides a passage

2026-12-27 · follows [update 409](0409-her-mother-s-ring-lies-at-the-well-and-the-bandits.md)

## What changed

- **Say how a door shall be, and it hangs there.** *"The front door becomes a round green door with a brass knob, locked, and the innkeeper has the key."* It is built as large as its doorway, opens in the game as any other door, and the key is in the innkeeper's pocket.
- **Thirteen kinds:** planks, fine panels, bars, a portcullis, iron plates with a wheel, a slab of stone, a round door, a rolling stone, a curtain, thorns, a spider web, a veil of light, and a bookcase that hides a passage. Of what, in which color, with runes, stained glass, a knocker or a sign: all in your words.
- **Seven ways to open:** it swings, slides aside, sinks, rises, falls open as a drawbridge, rolls away or fades.
- **You stand before it first.** The page shows it in its doorway, with somebody beside it, and four small pictures of how it opens.
- **Lock, key, trap and words** go in the same sentence, or later: *"the front door is trapped with fire, for level 7"* changes nothing else about it.
- **It fits its house.** A round door and a rolling stone leave a part of their doorway free. The wall beside it goes on there by itself, with its own stones, plaster and dark foot, unless you name another one. A sign hangs over the door, light letters on dark wood, and is read in the shade, too.
- **Doors by their names:** "the door to the cellar", "between the hall and the crypt", "the door of the mill", "the north gate", "all doors". Until now you needed the place in meters.

## What it does for you

A door is the first thing that players see of a place. Now it can say what waits behind it, and you needn't look for the one door among the hundreds of the game that comes close.

## Good to know

- Players need your hak (`my_things`) to see your doors.
- make_door builds nothing behind a door. Say what shall be there, and the answer brings the call for it.
- In the words for a new area it works as well: *"a tavern and a kitchen. The front door is a round green door, locked"*.
- Your doors stand in the palette under Custom, so you can hang them by hand, too.
- **Local agents** can do all of it with the same tool, `make_door`.
- **Pitfalls** what fades away was seen again when it was open; a round door stood in a white sheet; the sign of an inn was dark brown on dark brown; a bookcase was one only from behind; "in a wall of white plaster" was looked for as a place; the door to the treasure chamber was the one at its far end.
- **Wiki** feature: [A door from a sentence](../aurora_mcp/libraries/doors/study/doors.md)

## Commits in it

- A door model can be built that opens as the game's own do, in the size of any doorway
- A door from a sentence: round and green, a portcullis, or a bookcase that hides a passage
- The wall of the house goes on around a round door, and a sign can be read on any board
