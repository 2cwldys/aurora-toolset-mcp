# Update 380: A model that you change in override is seen at once

2026-12-27 · follows [update 379](0379-texts-that-appear-on-the-screen-for-a-moment.md)

## What changed

- **Put a model, a picture or a sound into `override`, change one there or take it away, and the next preview shows it.** Before, the preview kept showing the old one, and a new file was only found after a restart. The same goes for `development`, `portraits`, `ambient` and `music`.

## What it does for you

You can work on a model in your own program, save it into `override`, and look at it here without starting anything anew.

## Good to know

- The folders are looked at once in two seconds at most, so nothing gets slower by it.
- It was found while the page on how the previewer gets its things was written.
- **Local agents** need nothing new for it.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md), under "Files and haks".
- **Wiki** system: [Inside the previewer](../aurora_mcp/study/inside_preview.md) tells where each file is looked for, how it becomes a picture, and why our own toolset draws the same.

## Commits in it

- A model, picture or sound that was changed in override is seen without a restart
- The previewer page tells how your own game's things get on the screen, and the toolset draws them the same way
- The previewer page: a changed file in override is converted anew
