# Update 64: An engine with a shelf of libraries

2026-12-25 · follows [update 63](0063-each-thing-that-is-made-has-its-own-patch-note.md)

## What changed

- **The engine drives the toolset, and libraries know how to make things.** Each library is a folder of its own in `aurora_mcp/libraries`. It brings its tools, guides, permissions and tests along.
- **Nothing has to be registered.** A new folder is found by itself, by Claude, by local agents and by the wiki. Take one away, and everything else goes on working.
- **Start your own with one line:** `shelf.py new lanterns` makes a library that works at once, and `shelf.py check lanterns` says in plain words what it still lacks.
- **NWNX is the first one on the shelf.** Sounds, script help, spells and races follow in the next notes.
- [What a library may use](../docs/ENGINE.md) is on a page of its own.

## What it does for you

You can add what your world needs without touching the engine, and share it as a pull request. What others add can't break what you have.

## Good to know

- Rooms, people, clothes, monsters and tilesets still lie beside the engine. They move onto the shelf one after the other, and nothing is lost.
- A test on every push looks that the engine never uses a library.
- **Local agents** find a library's tools by its words, and hear its guide, without anything to set up.

## Commits in it

- A shelf for libraries: each brings its tools, guides, permissions and places along, NWNX is the first
- A library makes itself known to the local agent: its tools bring along their group, words, guides and parts of a wish
- Engine: shelf.py new makes a library that works at once, shelf.py check says what one lacks, and docs/ENGINE.md lists what it may use
