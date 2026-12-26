# Update 260: A new tileset and the buildings in it are one wish

2026-12-25 · follows [update 259](0259-a-script-that-calls-something-unknown-is-told-what.md)

## What changed

- **Say both at once: a changed tileset, and what is built into it.** Until now the second step didn't know the tileset of the first before the toolset had built the module, so it was not possible in a preview at all. Now you see both together, say yes once, and the module is built once instead of twice.
- **You see a building go, too.** Taking one out of a tileset, or a tileset that has to be new, had no picture. Now each step is drawn as if it wasn't done yet.
- **A wrong name of a model is told as that.** "plc_hutt" was answered with "there is no building in the file". Now you read that the game has no model of that name, and which ones are like it.
- **A tool that draws by itself has to show it first in our tests, too.** Building into a tileset was broken with the preview on for a day while every test was green. The check names each such tool that no kept result shows before it is made.

## What it does for you

*"Give the keep a blue floor, and a boat house at the shore."* One preview, one yes.

## Good to know

- Three more things are tried with each change on GitHub: a keep with a blue floor and a boat house, a red desert that comes out of a design, and its watchtower on the ground of another tileset.
- Not tried in the real toolset again.
- **Local agents** use the same tools and get the same preview.
- **Pitfalls** each of these stands in [the list](../docs/PITFALLS.md), with its test.

## Commits in it

- Building into a tileset says when the game has no model of that name, and names the ones like it
- Taking a building out of a tileset is shown with a picture, too, before it is done
- A new tileset and buildings in it are one wish: shown together, and the toolset builds the module once
- What a library draws itself has to have a kept result that is shown before it is made
- Changed tilesets, buildings set into a shore and new ones of the tile maker are played on GitHub, too
