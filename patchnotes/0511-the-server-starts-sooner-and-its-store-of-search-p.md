# Update 511: The server starts sooner, and its store of search patterns stays small

2026-12-28 · follows [update 510](0510-a-town-that-your-players-run-from-one-sentence.md)

## What changed

- **The file with the search patterns has a limit of 40 MB.** On one computer it had grown to 750 MB. Each start of the server read all of it, and held it in memory.
- **The names in your module no longer fill it.** Patterns with the names of all that stands in an area are large, and nobody asks for them again.
- **It is written less often**, and what was kept once is found again at the next start.

## What it does for you

The server starts sooner and takes less memory, above all if you have built with it for some days. There is nothing for you to do: a file that is too large is made anew.

## Good to know

- The file is only a shortcut. Nothing of your modules is lost with it.
- **Local agents** the same, for they use the same server.
- **Pitfalls** two: a store that grows with every module, and patterns whose words stood in another order at each start.
- **Wiki** none: nothing about using it has changed

## Commits in it

- The file with the search patterns has a limit of its size, and nobody writes it for a few new ones
- Words of a search pattern stand in the same order in each program
