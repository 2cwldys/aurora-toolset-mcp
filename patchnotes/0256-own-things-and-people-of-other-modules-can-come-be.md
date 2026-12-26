# Update 256: Own things and people of other modules can come before the first area

2026-12-25 · follows [update 255](0255-say-who-and-what-is-in-which-room.md)

## What changed

- **A sword or a suit of armor as the very first thing in a new module is made once.** After your yes it was made twice: its files came into the hak, then the program asked where players begin in the new area, found none, and began again. The hak kept both sets, 967 files instead of 489 for a suit.
- **Somebody from another module can come into an empty one.** Taking the miller out of another module stopped with "list index out of range" as long as yours had no area.
- **People need an area first, and now you hear that before you are asked.** The toolset raises levels in a window that only opens in an area. In a module without one you saw somebody, said yes, and only then heard that it can't be done. Now the area comes first, and the people join the same wish.

## What it does for you

*"A new module, and a black longsword with gold trim for later."* The sword waits in the module, and the palette lists it as soon as there is an area.

## Good to know

- Tried on paper, once at once and once shown first: the hak holds the same files both times. Not tried in the real toolset again.
- **Local agents** get the same answers.
- **Pitfalls** the thing that was made twice stands in [the list](../docs/PITFALLS.md) now, with its tests.

## Commits in it

- Before a module has an area, own things are made once, and people of other modules can come in
- Whoever needs an area first is told so before the preview, no longer after the yes
