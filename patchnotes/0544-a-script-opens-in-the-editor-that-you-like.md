# Update 544: A script opens in the editor that you like

2026-12-28 · follows [update 543](0543-a-single-tile-gets-its-own-light.md)

## What changed

- **Write your scripts in the editor that you know.** *Other editor* above a script opens it in the program that opens `.nss` files on your computer, such as Visual Studio Code or Notepad++.
- **Each save there goes into the module** and is compiled at once. A mistake is told in our window, with its line.
- **What changes in our window goes into that file**, also by Undo or by your agent.

## What it does for you

Whoever writes long scripts has an editor with all their habits in it. Until now they had to copy the code to and fro.

## Good to know

- Several scripts can lie there at once, and each save is one step for Undo.
- You closed our window first? What you save meanwhile comes in when you open the module again. If the script was changed here, too, you are told so.
- A second press on the button ends it, and takes the file away.
- **Local agents** nothing changes for an agent: it writes with `make_script` as before, and the file in the editor follows.
- **Pitfalls** two new ones: editors empty a file before they fill it, and two steps that wait for each other never end.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Write a script"

## Commits in it

- A script opens in the editor that you like, and each save there comes back
