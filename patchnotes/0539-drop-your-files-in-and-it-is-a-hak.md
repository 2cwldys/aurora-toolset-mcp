# Update 539: Drop your files in, and it is a hak

2026-12-28 · follows [update 538](0538-open-a-tileset-like-a-sheet-and-see-each-building.md)

## What changed

- **Drop your files in, and it is a hak.** *Haks*, *New hak*, and then pull your models, pictures, sounds and tables into the frame, or a whole folder. The module has it at once, above the others.
- **In and out again.** *Look* into a hak of yours, put more into it, or tick what shall go.
- **One file out of a big pack?** Tick it in somebody else's hak and copy it into your own. Their hak stays as it is.

## What it does for you

For that you needed a program of its own, nwhak, and had to add the hak to the module by yourself afterwards.

## Good to know

- What the game can't read stays out, and you are told why: a name that is too long, or a file that is still packed.
- Each time a copy of the hak as it was stays among the backups.
- Did somebody else make a file? Then ask them before you pass it on. The window reminds you of it.
- **Local agents** in our own toolset they no longer hear that they have to close and open the module after a hak has changed. `make_hak("my_things", files=["C:/models/lamp.mdl", "oak > lamps.2da"])` does the same as the window.
- **Pitfalls** three new ones: what is dropped is forgotten after the first wait, a file that falls beside its place, and advice for one editor that is wrong in the other.
- **Wiki** feature: the part [One that you fill yourself](../aurora_mcp/study/toolset.md) with a picture

## Commits in it

- A hak of one's own is filled and emptied by hand
