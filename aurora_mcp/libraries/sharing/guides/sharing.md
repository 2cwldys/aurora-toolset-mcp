<!-- wiki: 🧩 | Working together | Several people on one module: hand over a harbor, take in a castle, and nothing is lost | The whole module -->
# Several people on one module
Each has a copy of the module and an agent of their own. `share_work` writes a pack of what one of them made, and takes in the pack of another.

**Handing over**, one call, in the user's words:
- `share_work("pack the harbor for Anna")`: the area with all that stands in it, its conversations, scripts, quests and factions, and from the user's own haks the rows, models, sounds and texts that it needs.
- `share_work("pack all since yesterday")`, "since monday", "since the last pack". `share_work("pack everything")`: all of the module. Only this one also tells the other what was taken away.
- The pack lies in `workspace/together`, with a short page for people beside it. Tell the user where, and what the answer says is missing. The user sends it, never you.
- What others made (haks, things from another module) is named. Haks of others are never in a pack: whoever gets it needs them, too.
- "Doors to places that are not in it": tell the user. They lead nowhere there until those places have come as well, but never into another place that happens to have the same tag.

**Taking in:** `share_work("take in harbor.zip")`. It is shown first, however small it is.
1. What only they made or changed comes in. What both changed in different places of a thing is put together: one locks the chest, the other moves it, and it is locked and moved.
2. What both changed in the same place is a question with a number. Tell the user both sides, each of them, and ask. Never decide for them.
3. Their answer goes behind the file, in their words: `share_work("take in harbor.zip: theirs for 1 and 3, mine for the rest")`. Then make_it, after their yes.
4. What nobody decided stays as the user has it, and is asked again when the same pack is taken in again.

When both have used the same file name, tag, table row, text or faction for different things, one of them gets another one by itself, and all that points there follows. A line with LOOK names what nobody can follow, such as a number in a script.

**Both have the same** when each has taken in "everything" of the other, and three or more when each has taken in "everything" of each of the others. In which order doesn't matter. After a decision the user hands it back, and the other isn't asked again.

**Who works where:** a small list in a folder that all of them reach (in the network, a cloud folder, a cloned repository). Ask the user for it once, and what the others shall call them:
`prefer("shared folder", "D:\\our module")`, `prefer("my name", "Anna")`. From then on packs go there, too, and are found there.
- `share_work("I work on the harbor")` before you begin something larger in an area, if the user wants it, `share_work("the harbor is done")` after it, `share_work("who works where")`.
- A line "Tell the user: Anna works on Harbor, since Friday" means what it says: tell them before they say yes. It forbids nothing.
- It is a list and no lock. In a cloned repository the others see it only after the user has sent it off, and they have fetched it.

What often goes wrong:
- *"It comes from another module"*: they didn't begin with the same file. Then an area comes in as a part, and what has the same name counts as something else. To begin, one gives the other a copy of the module.
- *"Their module uses x.hak, which isn't here"*: the user gets that hak from its maker first.
- *An area both rebuilt:* the ground is compared tile by tile, but two plans for one place seldom fit. Agree beforehand who works where.
