# Update 574: The game's own windows in a look of your own

2026-12-28 · follows [update 573](0573-the-slider-window-ends-when-you-close-it.md)

## What changed

- **The inventory, the shop, the options, the death screen and all others go with your world:** *"give all windows of the game black marble with gold edges and gold letters"*.
- **Or only some of them:** *"the inventory and the shop in dark oak with silver edges"*. Ground, edges, light and letters each have a color of their own, and what you don't name stays.
- **The words change color, too,** on buttons and titles, and they are never too dark to read.
- **Your own picture** in place of one of the game's, such as on the death screen.
- **Say it as it comes to you:** *"letters in gold"*, *"silver edges and letters"*, *"black with gold"*, *"without gold"*, *"all windows but the shop"*. If you name two colors for one part, you are told which one counts.
- **"The game's own look again"** takes it back, of one window or of all. A button that two windows share then looks as you wanted it in the other one.

## What it does for you

You see the windows on the preview page as they will be, drawn from your own game. Players of your module see them as soon as they come in, and in every other module all is as before.

## Good to know

- The main menu is on the screen before the game has opened a module. For that one the files are written into a folder, and you are told where players put them.
- All windows together are about 40 MB for players to load, two or three about 5.
- **Local agents** `game_screens(what="the inventory, the shop", look="dark oak with silver edges and pale gold letters")`. All words: `guide("screens")`
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "Models and pictures": a second look lay on top of the first one, what two windows share stayed as the one that went, text in gold made the ground golden, a plain word was a picture of the game, too, and one sees through the windows of the game
- **Wiki** feature: [The game's own windows](../aurora_mcp/libraries/screens/study/game_windows.md)

## Commits in it

- The game's own windows in a look of one's own: ground, edges, light and letters, from one sentence
