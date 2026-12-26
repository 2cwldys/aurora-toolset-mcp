# Update 282: Big modules and big haks are answered much faster

2026-12-25 · follows [update 281](0281-an-area-gets-a-loading-screen-of-its-own.md)

## What changed

- **One call reads your module once.** Whatever wanted to know something about a module, such as where somebody can stand or who is called Ann, read all of it from the disk again. For one guard that happened 655 times. Now each call of a tool reads it once, and again only if the file changes meanwhile.
- **What an area or a blueprint says is remembered.** Nearly every question goes through many areas again that are still the same. They are read once now and known by their contents, so nothing old is ever told, and whoever changes one changes a copy of their own.
- **A big hak costs nothing any more.** For each picture and each table, the list of all files in each of your haks was read again. It is read once now, for as long as the hak stays as it is.
- **The first refusal is told sooner.** When a call is refused for the first time after a start, the answer took up to a second longer than the next one. The server took its own largest file apart for it, once for each function.
- **No preview keeps your hak open.** A preview held the haks open that it had drawn from, so writing into one could end with "in use by the toolset or the game", though neither was running.

## What it does for you

Measured with a module of 108 MB and 283 areas, in seconds of work for the processor:

| | before | now |
|---|---|---|
| *"A guard in chainmail"* for an area | 103.6 | 8.6 |
| A barrel next to him | 40.2 | 1.7 |
| Looking through the module, again after a change | 5.2 | 1.1 |

With a hak of 20,000 files, adding it, three people, a table and a preview took 6.3 seconds, and now 1.8. A small module is about as fast as before.

## Good to know

- The first look through a large module takes as long as before, about 4 seconds here.
- At most 32 MB of areas and blueprints are remembered, which takes about 54 MB of memory. What nobody has asked for within a minute makes room for something else, so a server that runs for days doesn't grow.
- Measured on paper, with the files read from the disk as the server does. The real toolset still needs its own time to open and save such a module, and nothing about that has changed. Not tried in the real toolset again.
- **Local agents** get the same: all of it lies in the tools.
- **Pitfalls** six are written down in [the list](../docs/PITFALLS.md), with their tests: the module that was read a hundred times, areas that were read anew for everybody, Python's collector that took as long as the reading, haks that were listed anew and held open, the slow first refusal, and what is looked up again with each file on paper.

## Commits in it

- Everything is quicker in a big module: one call of a tool reads it once from the disk, not a hundred times
- Questions about a big module are answered faster: an area or a blueprint is read again only if it changed
- A big hak slows nothing down any more: its list of files is read once, and no preview keeps it open
- The first call that is refused after a start is answered up to a second sooner
