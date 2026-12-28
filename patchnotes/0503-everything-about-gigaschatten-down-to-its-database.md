# Update 503: Everything about Gigaschatten, down to its database

2026-12-28 · follows [update 502](0502-a-whole-quest-from-a-few-questions.md)

## What changed

- **The wiki page *Inside Gigaschatten* tells of every system of the module.** New are the server and its database, languages and emotes, subraces and new characters, what one may wear and how things wear out, magic, how monsters fight and what they leave, people and their day, and the tools of a dungeon master.
- **What is saved, and where:** each file of the database, how a player is known, and how to back up, move and reset a server.
- **A reference of all names:** the files of the database with their keys, every setting, tag and part, all items, creatures, scripts and talks, and the 59 gods with their alignments.
- **Make it your own world:** what the page on the Vault allows, what goes without a script, where each system is turned off, and what must stay once players are there.

## What it does for you

Ask "how do players speak Elven here?", "what do I have to back up?" or "why does this spell fail?", and your agent knows the answer for this module.

## Good to know

- **Corrected:** where *Override Death* is set players can't die at all, and monsters there give neither experience nor treasure. Hunger isn't saved: after a restart all begin with the same values.
- Quests, disguise and scrying lie in its scripts, but the module doesn't use them.
- All of it was read from the scripts of version 4. Nobody has seen it in the running game. Its code and texts are not in here, only names.
- **Local agents** guide `inside_giga` has new passages, and `guide("study gigaschatten_systems: reference: settings")` reads one part of the reference.
- **Pitfalls** two: what survives a restart is what a script writes, and words that stand everywhere take answers away from other questions.
- **Wiki** feature: [Inside Gigaschatten](../aurora_mcp/libraries/gigaschatten/study/gigaschatten_systems.md)

## Commits in it

- Gigaschatten: the server and its database, languages, subraces, magic and all that was missing
- Gigaschatten: a complete reference of its database, settings, parts, items, scripts and gods
- Gigaschatten: how to make your own world out of it
- What was learned while Gigaschatten was read, and three equal lines are one
- Whoever asks what a boss drops is led to the recipe for it
