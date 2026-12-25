# Update 172: The window gets its model itself

2026-12-25 · follows [update 171](0171-the-local-agent-has-a-window.md)

## What changed

- **The first start happens in the window.** It looks at your graphics card, says which model suits it, and asks once.
- **You see how far the download is,** and can stop it. Next time it goes on from there.
- **A click on the model's name at the top** lets you choose another one, also by the name it has on ollama.com.

## What it does for you

One file to start, one question, and it is ready.

## Good to know

- A model is 3 to 18 GB, and Ollama, which runs it, 1.8 GB. All of it goes into the folder of this project.
- **Local agents** that are installed already start as before.

## Commits in it

- The window asks which model it shall be, and gets it: nobody needs a console for the first start
