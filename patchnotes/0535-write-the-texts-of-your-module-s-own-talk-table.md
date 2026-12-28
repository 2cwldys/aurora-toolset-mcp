# Update 535: Write the texts of your module's own talk table

2026-12-28 · follows [update 534](0534-two-areas-beside-each-other.md)

## What changed

- **Write your module's own texts.** Open *Haks*, *Tables* and *talk table*, press *New text*, and write what players shall read, such as the name and the story of your own race.
- **See its number and who shows it.** The number is what you put into a table. Below it stands every table, area, person and script that shows the text, and a click goes there.
- **No name gets lost.** A text that something shows can be changed, but not emptied.

## What it does for you

Tables only take the number of a text. Until now a name for a table of your own needed a separate program, or your agent.

## Good to know

- The first text makes the file, and your module uses it from then on.
- If your module uses the talk table of a pack such as the CEP, that file stays as it is. Yours begins as a copy of it, so all numbers mean the same.
- Players need this file besides your haks. *Pack it for players* takes it along.
- **Local agents** use `read_2da("talk table")` and `change_2da("talk table", [{"row": "new", "set": {"Text": "Frost dwarf"}}], "my_rules")`, which says the number of the new text.
- **Pitfalls** three new ones: an emptied text is a missing name, a long text pushed the other rows out of the picture, and a file of a trial landed in the real game folder.
- **Wiki** feature: the part [Write your module's own texts](../aurora_mcp/study/toolset.md) with a picture

## Commits in it

- The texts of a module's own talk table are written by hand and by an agent
