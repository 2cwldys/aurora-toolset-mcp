# Update 26: Sharper textures

2026-12-24 · follows [update 25](0025-movements.md)

## What changed

- **Sharper textures for anything:** tilesets, models, creatures, weapons and armor of the game, and what the agent made. Two or four times as large, by an
  AI model for game textures that runs on your own graphics card.
- **They match the old ones:** same colors and pattern, no seams, clean edges on leaves and bars, and armor still takes its dyes.
- **New models can wear the game's own textures** by name, so a new mill has the same wood, stone and shingles as the village around it.
- The agent learned to give its models photo textures and soft shadows instead of plain colors, and its preview pictures are sharper.
- The license and whose work is what are now in one short file, [LICENSE.md](../LICENSE.md).

## What it does for you

Say: *Make the textures of the city tileset four times as sharp*, or *Give my windmill the wood and roof of the village houses.*

## Good to know

- Run `upscaler\setup.cmd` once before. It downloads about 90 MB into its own folder. Everything else works without it.
- The game's files stay as they are: the sharp ones are in a hak of your own, which players need too.
- A whole tileset takes a few minutes. The agent can stop in between and go on later.
- Icons, portraits and buttons are left out: they are drawn for their size.
