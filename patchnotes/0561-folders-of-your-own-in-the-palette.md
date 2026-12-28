# Update 561: Folders of your own in the palette

2026-12-28 · follows [update 560](0560-a-server-that-does-not-answer-holds-nothing-back.md)

## What changed

- **A palette can have folders of your own** beside those of the game: *Shops > Chairs*, *The Black Harbor*, *For later*. In our own toolset **New folder** stands at the end of each palette.
- **Three dots on a folder of yours** give it another name, or take it away when nothing lies in it.
- **What has the folder as its Category lies in it.** Choose it from the list, as with those of the game.

## What it does for you

After a year a module has 400 things of its own under *Custom 1*. With folders of your own you find the harbor's lamps where you put them.

## Good to know

- The folders of the game stay as they are, and nobody can rename or remove them.
- A folder holds either blueprints or other folders, as those of the game do.
- They are in the module itself, so whoever works on it with you has them, too.
- **Local agents** do the same: `edit_blueprint("folder: Shops > Chairs", "placeable", {"New": true})`, then `{"Name": "Seats"}` or `{"Remove": true}`. All others do it like that, too.
- **Pitfalls** a new one about the numbers of such folders.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Folders of your own in the palette"

## Commits in it

- A module can have folders of its own in the palettes
- The palette and edit_blueprint know the folders of a module
- The folders of your own have a place in the wiki, and stand in line
