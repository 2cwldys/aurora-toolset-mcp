# Update 220: A tool no longer gets the wrong file of the game

2026-12-25 · follows [update 219](0219-the-preview-page-lists-everything-conversations-qu.md)

## What changed

- **Mended:** now and then a tool read a table of the game and got another one, such as spells instead of classes: *"There is no class 'fighter'. There are: Acid Fog, Aid ..."* The same call worked a moment later.
- It happened while the preview page was listing your module: both read the same open file of the game at the same time. They take turns now.

## What it does for you

One fault less that came and went without a reason.

## Good to know

- It costs no time that one could notice.
- **Local agents** gain most: a small model took such an answer for the truth.
- **Pitfalls** two who read one open file at a time get each other's data: it stands in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Engine: while the preview page lists your module, a tool no longer gets the wrong file of the game now and then
