# Update 46: Previews show tiles completely

2026-12-24 · follows [update 45](0045-fast-mode-takes-half-the-time.md)

## What changed

- **Nothing is missing any more.** Many parts of the original tiles are marked "don't draw this", but in tiles the game and the toolset draw them all the same. The preview believed the mark and left them out:
  the floor under the Drow Building, beams and cobbles of a ruined house, most of a castle gate. Now they are there.
- **The same goes for everything else that looks at tiles:** the picture of an area that is used to judge its colors, the search for fitting textures, and new pieces that are built into a tileset.
- **Stray parts no longer count.** A few tiles have a splinter that lies 300 meters away. It no longer spoils the measures of a tile.

## What it does for you

What you see in the preview is what stands in the game, also with the large and richly made buildings.

## Good to know

- Creatures and things are different: there the mark counts, in the game and in the preview.
- Previews from before are drawn anew by themselves.
