# Update 170: The preview can stand in another window

2026-12-25 · follows [update 169](0169-checks-look-only-at-what-changed.md)

## What changed

- **The living preview can be a part of another window on this computer.** The window of the local agent is the first that uses it.
- Such a window names itself to the preview when it starts. No other page may show it, and nobody outside of your computer reaches it.
- **It opens there also while a game fills your screen,** for nothing comes to the front by that.

## What it does for you

You see talk and preview side by side, without a second browser window.

## Good to know

- With Claude, the preview opens in your browser as before.
- **Local agents** show it beside the talk in their own window.

## Commits in it

- Engine: a window on this computer can show the preview page in a frame, and nobody else can
- Engine: a program that fills the screen doesn't keep the preview out of a window that is open already
