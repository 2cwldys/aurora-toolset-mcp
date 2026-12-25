# Update 97: The store: how other modules do it

2026-12-25 · follows [update 96](0096-a-full-hall-is-full.md)

## What changed

- **A store for other modules, haks, .erf exports, tables and texts:** "Put Chapter1 into the store. How does it open a door with a lever?"
- **It finds things by words, and follows them:** the door, its script, the variable, and where else that is set.
- **It is quick and small:** a large module of the game with 8,000 pieces is read in seconds, and only an index is kept.

## What it does for you

The agent can look up how others solved something before it builds its own.

## Good to know

- It only reads. The files stay where they are, and "clear the store" empties it at any time.
- Before anything of another module goes into yours, it says whose it is and asks you.
- To come: taking a whole area over, and giving one out.
- **Local agents** have the same tool. Its answers are short, so they fit into a small memory.

## Commits in it

- Engine: the store finds what other modules, haks, tables and texts hold by words, and follows a door to its script and its variables
- The tests of the store run with all others
