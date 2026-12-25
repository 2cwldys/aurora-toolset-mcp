# Update 230: Each pull request is asked: does it keep the rule of engine and libraries?

2026-12-25 · follows [update 201](0201-a-wish-is-shown-sooner.md)

## What changed

- **A check of its own asks whether a change keeps the rule of engine and libraries,** on GitHub with each push and each pull request: the engine works without any library, and each library is whole, in a folder of its own.
  Until now that was one test among 1,400, and whoever broke the rule had to find out why everything was red.
- **A fault stands at its file and says what to do:** *"space.py imports workshop from it. That file belongs to the engine, which works without any library: hang it up in one of the hooks, or hand it over as an argument"*.
- **The page of a run begins with the answer.** Below it stands which of the changed files belong to the engine, and which to a library.
- **A hint, and never red:** the engine and a library in one pull request, and a new file among those of the engine.
- A name that is taken says whose it is: *"file jobs of the engine"*.

## What it does for you

Somebody builds a library for this tool, maybe one for their own world? They learn on the spot, in plain words, what is still missing. And you get libraries that work together, on an engine that belongs to none of them.

## Good to know

- The same on your own computer: `runtime\python.exe aurora_mcp\shelf.py check` looks at the engine and at all libraries, with a name behind it at one.
- It takes seven seconds, and it runs before each push, too.
- **Local agents** notice nothing of it.

## Commits in it

- Engine: the rule of engine and libraries stands in one place, and each fault says what to do
- Each push and each pull request is asked: does it keep the rule of engine and libraries?
