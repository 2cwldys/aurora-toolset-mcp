# Update 383: Say what you want in the toolset, and make a new area

2026-12-27 · follows [update 382](0382-four-pages-on-equipment.md)

## What changed

- **Say it in your own words, without an agent.** Below the palette of our own toolset is a field now. Write `Borin: a bald dwarven smith with a grey beard, in a brown leather apron`, press "Somebody", and click where he shall stand. You see him first, with all that he wears. Write `a red beard` below the picture, and he has one. "Make it" puts him there, and Undo takes him away.
- **Things and furniture, too.** "Something" makes a placeable, a weapon, armor or clothes, such as a mossy altar with glowing runes. "Furniture" sets a table with its stools around the spot you click.
- **A new area from a dialog.** The + beside "Areas" asks for a name, what is there in your words, a mood, and if you like the tileset and the size. A cave with three chambers and a lake was there after 6 seconds. If you have chosen a door before, the new area can lie behind it.
- **Furniture stands where it is wanted.** A spot only told in which room before. The table stood at its other end, and the stools somewhere else. That is so for agents, too.
- **Undo forgets nothing any more.** Things with a look of their own need a hak, and the module is closed and opened again for that. All steps before it were lost then.

## What it does for you

You can fill a whole module without an agent and without an account, and nothing leaves your computer.

## Good to know

- Each sentence is a wish of its own. If you don't press "Make it" and say something else, the one before is left out.
- A word that wasn't understood is named: "Not used: 'zorblax'."
- It understands plain descriptions, and it can't talk with you. Quests and whole villages are work for your agent.
- An agent that makes such a thing while you have the module open no longer looks like a stranger: the window took its hak for a change by another program.
- **Local agents** need nothing new: `furnish` with a spot does it for them as well.
- **Not seen yet:** Linux.
- **For builders:** `toolset/page/newarea.js`, `say` in `toolset/page/desk.js`, `Open.goes_on` and `from_outside` in `byfiles.py`.
- **Pitfalls** in [the list](../docs/PITFALLS.md), each with a test, under "A toolset of our own", "Shown first, then made" and "A place, and who and what is in it".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: A thing that needs a hak is one step for Undo like any other, and each sentence in the toolset is a wish of its own
- In the toolset one says in one's own words who or what is wanted, without any agent, and makes a new area from a dialog
- Furniture stands where one clicks, a table with its stools around it, and the toolset says only what one has to know
