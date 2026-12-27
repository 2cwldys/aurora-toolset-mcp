# Update 463: Find a word in all of your module, and change it everywhere

2026-12-27 · follows [update 462](0462-hide-what-is-in-the-way-and-set-tables-in-straight.md)

## What changed

- The search of our own toolset now also finds what is written: descriptions, lines of talks, the journal, tags, variables, comments and lines of scripts. A click opens the very line.
- *Replace* changes a word in all of them in one step, and compiles the scripts anew. One *Undo* brings everything back.
- A script that was there already and was changed together with other things kept its old compiled form, so the game went on with the old one. It is compiled now.
- `find_blueprints` no longer offers the bare look of something that another module of yours has finished, with its tag and settings.


## What it does for you

The Old Mill becomes the New Mill in its sign, in three talks, in the journal and in a script, and you forget none of them.


## Good to know

- Only whole words change, with the same capitals. A tag changes only if it is exactly what you wrote. Names of files and haks stay.
- In a chapter of the original campaign with 7,229 files the first search took 2 seconds, and each later one less than half a second.
- **Local agents** search with `look_up("Old Mill", where="module")` and change it with `set_properties("everywhere", {"Old Mill": "New Mill"})`.
- **Pitfalls** three are new in [the list](../docs/PITFALLS.md): a script says the new words and the game plays the old ones, a search offers only the bare look, and a test that nothing fits in.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A word is found in every text and script of a module, and changed everywhere at once
