# Update 171: The local agent has a window

2026-12-25 · follows [update 170](0170-the-preview-can-stand-in-another-window.md)

## What changed

- **`window.cmd` opens the local agent in a window:** your talk with it, and beside it the living preview of what it builds.
- **Questions are buttons.** You can also write what should be different.
- **Each step stands there with its time,** and shows what the tool answered when you click on it. When a wish is done, its steps become one line.
- **At the left** are what you told it about the world of the open module, your newest modules to open with a click, your wishes in this talk, earlier talks to go on with, and your own scripts.
- **At the top** are the open module, the model and the memory of your graphics card.
- **A command is no answer to a question.** "/fast" while it asks something was taken as a changed wish before, also in the console.

## What it does for you

You see what is being built while you talk about it, and need no console for it.

## Good to know

- Only your computer reaches that page: it has a secret in its address, and it loads nothing from the internet.
- `agent.cmd` is the same talk in a console, as before. On Linux it is `linux/aurora.sh window`.
- **Local agents** do the same in both. The window only shows it.

## Commits in it

- Local agent: its talk can be shown by any screen, a command is no answer to a question, and an earlier talk is chosen by name
- The local agent has a window: the talk, its steps, questions as buttons, and a place for the living preview
- The window's server is as careful as that of the preview: both check what is sent in one place, and keep their port
- A new talk in the window shows its welcome again, and the README begins with the window
- The window shows at its left what is known of your world, and your modules
