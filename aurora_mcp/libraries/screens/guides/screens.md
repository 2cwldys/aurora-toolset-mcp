<!-- wiki: 🪟 | The game's own windows | The inventory, the shop, the options and all others in a look of your own | The world -->
# The game's own windows
The inventory, the shop, the journal, the options, the death screen, the pointers: `game_screens` knows them by these names, shows them, and gives them another look. It is drawn from the user's own game, and only the pictures and the color of the words change. What a button does stays the same.

- **All of them at once:** `game_screens(look="black marble with gold edges and gold letters")`.
- **Only some:** `game_screens("the inventory, the shop", "dark oak with silver edges, green light and pale letters")`.
- **What is there?** `game_screens()` lists all windows, `game_screens("the inventory")` names the pictures of one, with their sizes.
- **A picture of the user's** in place of one of the game's: `game_screens("dth_deathopts", picture="C:/pictures/grave.png")`.
- **Back again:** `game_screens("the shop", "the game's own")`, or without a name for all of them.

`look` has four parts, in any order, and what isn't named stays as the game has it:

| Part | Words | What it changes |
| :-- | :-- | :-- |
| Ground | "dark oak", "black marble", "green leather", "red cloth", "parchment", "gray stone", any color | What is nearly black in the game. It stays dark, for the game writes on it in white |
| Edges | "gold edges", "silver frame", "copper", "bone", "jade" ... | The golden lines, frames and signs |
| Light | "green light", "red glow" | What is blue in the game |
| Letters | "gold letters", "pale blue text" | The words on buttons and titles. Dark ones are made brighter, so they can be read |

- **What the game itself writes** into a window, such as the names in a list, may keep its own color.
- **One picture, several windows:** the game uses the same button in many windows. If only one window gets a new look, the answer says which others change with it. All windows at once look best.
- **A look never lies on top of another one.** It always begins with the game's own pictures.
- It lies in the hak `my_things`, as what else you make. For a look that shall go to other modules, too, name a hak for it: `game_screens(look="...", hak="my_windows")`, and there `add_haks(["my_windows"])`. All windows together are about 40 MB for players to load, two or three windows about 5.
- **Green and red stay:** they say how somebody is, such as the bars of health.
- **The pointers change only when they are named:** `game_screens("the pointers", "silver edges")`. Players know by their colors what a click would do.

## What comes before a module is loaded
The main menu, the list of modules and the list of servers are on the screen before the game opens a hak. `game_screens("the main menu", picture="C:/pictures/castle.png")` therefore writes the files into a folder and says where. Each player copies them into the folder `override` of their Neverwinter Nights folder, and takes them out again for the game's own. Never do that for the user unasked: it is their game.

Windows of the user's own, with their own buttons, are something else: `guide("own_windows")`.
