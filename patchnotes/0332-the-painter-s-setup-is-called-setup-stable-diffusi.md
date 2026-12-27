# Update 332: The painter's setup is called setup_stable_diffusion

2026-12-26 · follows [update 331](0331-the-tests-on-github-are-done-in-half-the-time.md)

## What changed

- In the folder `local_agent` it stands as `setup_stable_diffusion.cmd`, for Linux as `setup_stable_diffusion.sh`, right beside `setup_ollama`. It was called `install_pictures`, and whoever looked for Stable Diffusion didn't find it.

## What it does for you

You find it by its name.

## Good to know

- It is the same script: a double click tells how large the download is and asks before it begins. Whoever has the painter already needs nothing.
- **Local agents** call it by the same new name.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md): a file that says what it is good for, but not what it is.
- **Wiki** small: [Extras](../aurora_mcp/study/extras.md)

## Commits in it

- The script that gets the painter for the local agent says so: setup_stable_diffusion
