# Update 173: The window can become a program

2026-12-25 · follows [update 172](0172-the-window-gets-its-model-itself.md)

## What changed

- **A click at the lower left makes the window a program of its own.** It gets Electron, 159 MB, once.
- Its button in the taskbar lights up when a question waits for you, or when a wish is done.
- **It can only show pages of this computer.** Nothing in it reaches the internet, and nothing in it can open another window or program.
- At the first start of the local agent, Electron comes along with Ollama, and the question says so.

## What it does for you

It has its own place on your screen, and needs no browser.

## Good to know

- Electron goes into the folder `window/electron`. Delete that folder, and the window is one of your browser again.
- On Linux it stays in your browser.
- Each change to the window is tried with the real program before it is published.
- **Local agents** don't notice the difference.

## Commits in it

- The window can become a program of its own, with Electron, after one click
- GitHub tries the window as a program with the real Electron whenever something of it changes
