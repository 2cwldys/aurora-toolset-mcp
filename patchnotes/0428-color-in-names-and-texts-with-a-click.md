# Update 428: Color in names and texts with a click

2026-12-27 · follows [update 427](0427-the-check-before-a-push-knows-every-workflow.md)

## What changed

- **Small color buttons above every text that players read.** Mark a word in a name, a description, a map note or the journal, and click red, gold, green or another color. Nothing is marked? Then all of it gets the color. A list beside them has more colors, and styles such as "warning" and "quest".
- **Below the box you see it as players will.** What stands in the box is written in words, like `<gold>silver bell</gold>`, so you can also type it. The game's own signs are written for you.
- **"No color" takes it away again,** for the marked word or for all of it.

## What it does for you

Nobody has to know or type a sign for a color, and a broken one can't come out of it.

## Good to know

- Only texts that players read have the buttons. A tag or the name of a file has none, for a color there would break it.
- The list at the left and "Undo" show the plain words.
- **Local agents** need nothing new: they write the same words, and the guide "colors" tells them how.
- **For builders:** `toolset/page/paint.js`, `colors=True` in `aurora_mcp/fieldbook.py`, and the list "text colors" in `asking.py`. The tests of the window have `toolset/at_hand.mjs` in common now, and `AURORA_SLOW_BROWSER=6` makes their browser as slow as a busy computer.
- **Pitfalls** one, with a test, in [the list](../docs/PITFALLS.md) under "A toolset of our own".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The browser tests of the toolset have their tools in one file, and AURORA_SLOW_BROWSER=6 makes them as slow as on GitHub
- Color in names, descriptions and the journal with a click in the toolset: mark a word, click a color, and see below what players will see
- Engine: The settings of a thing say which texts players read, and the colors for them are a list
- The study page of the toolset shows the color buttons and Mend it, and its ground as it looks today
