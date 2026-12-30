# Update 639: The toolset's window: larger, even, and with a menu for everything

2026-12-30 · follows [update 638](0638-a-village-gets-the-plan-whose-road-goes-through.md)

## What changed

- **Menus, as you know them.** File, Edit, View, Make, Tools, Play and Help hold what you can do by hand, each with its key. Let the mouse rest on a line, and it says what the same is called in the Aurora toolset. What can't be done at this moment is gray and says why.
- **Scripts, conversations, the journal, factions and windows have a button of their own** in the bar. Each opens a list, with a new one on top.
- **Where everything is.** *Help > Where everything is* lists all 268 things that Aurora or Moonglow let you do, with the way to each in this window. A click goes there or tells you the way. **Ctrl+K** finds them, too.
- **It grows with your screen.** Letters, buttons and lists get larger in a large window, and the picture of the area stays sharp. *View > Letters and buttons* makes them smaller or larger still.
- **Everything lines up.** The buttons share the whole width, the pages of a setting stand in columns, and no bar is cut at the edge. What a script or a person says in *Try it* has the whole width again: it was squeezed into a column as narrow as a word.

## What it does for you

Open `toolset.cmd`. The window fills your screen the first time, and later it opens the way you left it.

## Good to know

- The keys of the Aurora toolset count: Ctrl+Alt+S for scripts, V for conversations, J for the journal, F for factions, C for a creature, I for an item, P for a quest.
- On a phone nothing has moved: *File* has what stands in the menus on a wide screen.
- The list of all 268 things is [a page of the wiki](../docs/TOOLSET_PARITY.md), too.
- The pictures of the toolset in the wiki show the new window. A program takes them, `docs/make_shots.py`, so they can follow each change.
- **Local agents** the setting is called `letters`: `prefer("letters", "larger")`. If somebody asks where something is in the window, the column *Where in our window* of docs/TOOLSET_PARITY.md says it
- **Pitfalls** [The message in the second of two areas was as narrow as a word, reached from top to bottom, and took each click](../docs/PITFALLS.md)
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The toolset's window is larger, even, and has menus: what one can do by hand is there to be seen
- The buttons below the picture stand in one row, and what a script says has the whole width
- The pictures of our toolset are taken by a program, and all of them show the new window
