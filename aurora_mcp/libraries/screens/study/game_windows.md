<!-- study: feature | 🪟 | The game's own windows | The inventory, the shop, the options and all others in a look of your own, letters and all, from one sentence | screens, game_screens | screens_looks.webp -->
# The game's own windows

Every module looks different, and yet all of them open the same black and golden inventory. Yours need not: *"give all windows of the game black marble with gold edges and gold letters"*, and the inventory, the shop, the journal, the options and the death screen go with your world.

![One window six times: black and gold as before, then with silver edges and pale blue letters, dark green with copper, dark red with bone edges and a green gem, midnight blue with brass, and violet with rose gold](../../../../docs/images/screens_looks.webp)

*A window that was drawn for this page. On your screen you see those of your own game.*

## Say it like this

| You say | What players see |
|---|---|
| "give all windows of the game black marble with gold edges and gold letters" | Every window during play, and those in which a character is made |
| "the inventory and the shop in dark oak with silver edges" | Only these two |
| "make the death screen dark red, with bone edges and green light" | What was blue in it is green |
| "pale blue letters in the options" | Only the words change |
| "show me the windows of the game" | All of them by name, and what they look like now |
| "which pictures is the journal made of?" | Their names and sizes, for whoever wants to paint them |
| "use my picture grave.png on the death screen" | Your picture, in the size that the game needs |
| "all windows but the shop in black with gold" | The shop stays as it is |
| "silver edges for the buttons" | The buttons of all windows, and nothing else |
| "give the shop the game's own look again" | As it was. A button that it shares with the inventory looks as you wanted it there |
| "all of it back to the game's own" | Every window, the pointers and single pictures |

Four things have a color of their own, in any order: the **ground**, the **edges**, the **light** and the **letters**. What you don't name stays as the game has it. *"Letters in gold"*, *"silver edges and letters"* and *"black with gold"* are understood, and *"without gold"*, too.

![A window in dark green with copper edges. Lines go to its frame, called edges, to the gem in its corner, called light, to the words on a button, called letters, and to what lies behind it all, called ground](../../../../docs/images/screens_parts.webp)

- **Grounds:** dark oak, black marble, green leather, red cloth, parchment, gray stone, or simply a color.
- **Edges:** gold, brass, bronze, copper, silver, steel, iron, bone, ivory, jade, rose gold and more, each also *old* or *polished*.

## Step by step

1. Open your module, or let a new one be made.
2. *"Show me the inventory in dark green leather with copper edges and gold letters."* The preview page opens with the window as it will be. Nothing has been made yet.
3. Say what you would rather have: *"the edges a little darker, bronze"*, *"the shop, too"*.
4. Say yes. The pictures go into your hak, and the module gets it.
5. Walk in. Whoever plays your module sees them. In every other module the windows are as they always were.

## Good to know

- **What a button does stays the same,** and so does its place. Only its picture and the color of its words change.
- **The ground stays dark.** The game writes on it in white, for example the names in a list, and those letters have a color that no file can change. So *"white marble"* becomes a dark gray one, and the answer tells you.
- **Letters are never too dark to read.** Ask for black ones and you get gray ones.
- **Green and red stay** where they mean something, such as the bar of health or a warning.
- **The pointers of the mouse** change only when you name them: *"silver edges for the pointers"*. Players know by their colors what a click would do.
- **The last wish counts.** Two colors for the letters in one sentence, or two windows that share a button: the one you said last is seen, and the answer names it.
- **One button, many windows.** The game uses the same picture in several of them. If you change only the shop, the answer tells you where else the new button turns up. All windows at once look best.
- **How much is it?** About 40 MB for all windows, about 5 MB for two or three. Players load it once.

## The main menu

It is on the screen before the game has opened any module, so no hak can reach it. *"Use my picture castle.png for the main menu"* writes the file into a folder and tells you where. Each player who wants to see it copies it into the folder `override` of their Neverwinter Nights folder, and takes it out again for the old one. Your agent leaves that folder alone.

## When it goes wrong

- **A window looks as before.** The one who plays has a skin of their own in `override`, or the module was open in the game while you changed it. Leave the module and come in again.
- **"The game has no window ..."** The answer lists all names. *"The backpack"*, *"the quickbar"*, *"the dialogue"* and *"the diary"* are understood as well.
- **"Not used: ..."** That word is no color and no ground that is known. The rest was done.
- **The texts are hard to read.** *"With white letters"*, or a calmer ground: *"plain black"*.

Do you want a window with buttons and pictures of your own instead? That is [a window of your own in the game](../../../study/toolset.md#a-window-of-your-own-in-the-game).

## For agents

- One call for all of it: `game_screens(what, look)`. `what` is one or several of the plain names, or `all windows`, and `look` the user's own words. `game_screens()` lists the names, `game_screens("the shop")` the pictures of one.
- The user only said *"darker"* or *"more like an old castle"*? Turn it into ground, edges, light and letters yourself: `look="gray stone with old iron edges and pale letters"`.
- A picture needs the name of the one it stands in for: `game_screens("dth_deathopts", picture="C:/pictures/grave.png")`. With the painter it can be made first: `imagine("a grave in the fog, dark, wide")`.
- Read what comes back. It names the other windows that share a picture, every word that wasn't used, and which of two colors counts. Tell the user both.
- `look="the game's own"` takes back what this tool made, and nothing else in the hak.
- The files of the main menu are only written into a folder. Never copy them into the user's `override` unasked.
- All words and the table of the four parts: [the guide](../guides/screens.md).
