# Update 474: The local agent asks once more when the connection breaks

2026-12-27 · follows [update 473](0473-what-nobody-uses-in-your-module.md)

## What changed

- If the connection to Ollama is cut for a moment while the local agent asks a small question, such as what your model can do, it asks again.

## What it does for you

You no longer read "Run install_agent first" although all is installed and running. If Ollama really isn't there, you hear that at once, as before.

## Good to know

- **Local agents** this is about them. Long answers were repeated after such a break already.
- **Pitfalls** one new: one broken connection isn't a missing program.
- **Wiki** none: nothing about using it has changed

## Commits in it

- A small question to Ollama is asked again after the connection broke
