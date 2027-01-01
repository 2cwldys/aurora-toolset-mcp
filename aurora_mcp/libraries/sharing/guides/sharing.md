<!-- wiki: 🧩 | Working together | Several people on one module: hand over a harbor, take in a castle, and nothing is lost. And friends who play it on your server | The whole module -->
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

**With git**, for people who use it already. The module becomes a folder with a text file for each area, person, talk and script. So git shows who has changed what, line by line.
- `share_work("save as a folder for git")` writes it to `workspace/git/NAME`, or `share_work("save as a folder for git into D:\\our module")`. Only what is new is written. A file that somebody else has changed there since is never written over: the answer says so, and then `take in the folder` comes first.
- `share_work("take in the folder")` after the user has fetched: what only they changed comes in, what both changed in different places comes together. What both changed in the same place is a question with a number, as with a pack: `share_work("take in the folder: theirs for 1, mine for the rest")`. Until all of them are answered, nothing is taken.
- After both changes came together, save it as a folder once more. Only then the others get it.
- `share_work("make a module inn from the folder D:\\repo")`, for somebody who has only the folder. Then `open_module("inn")` and `compile_script("*")`, for compiled scripts aren't in it.
- You never commit, push or fetch by yourself. Say that it is ready, and let the user do it, such as in GitHub Desktop.
- "git has left both ways there": git found both changes on one line and wrote both into the file. The user picks one of them in git first. It happens less if each takes in the folder before they save.
- nasher packs such a folder as it is, and the files of neverwinter.nim, nasher and Moonglow are read, too. A file that nasher has written stays in its way, a new one is written like the others there. More: guide('nasher').
- Haks aren't in the folder. A pack holds what is needed from the user's own.

**Friends who only play it**, on a server: `save_module`, then `play_with_friends("let my friends play this")`. It writes the folder from which NWSync takes the haks and the .tlk, reads all of it back, and says what is left for the user. Then the game of each friend gets them by itself.
- Tell the user every numbered step. The line for the server has `-reloadwhenempty 0`: without it the second friend is turned away. Ask for the address of their web space, and call it again: `play_with_friends("my address is https://...")`.
- "It doesn't work": `play_with_friends("my friend can't join")` looks the folder over and says what to try, in which order. It changes nothing.
- NWSync comes first. Only if they don't want it or can't get it to work: `play_with_friends("with DeltaPatcher")` prepares files for the folder `development` and names the commands. Run none of them before the user said so.
- No server and no game has tried such a folder yet: say so, and let one friend try it first. Nothing goes online by itself.
- Each plays alone, without a server: `make_release`.

What often goes wrong:
- *"It comes from another module"*: they didn't begin with the same file. Then an area comes in as a part, and what has the same name counts as something else. To begin, one gives the other a copy of the module.
- *"Their module uses x.hak, which isn't here"*: the user gets that hak from its maker first.
- *An area both rebuilt:* the ground is compared tile by tile, but two plans for one place seldom fit. Agree beforehand who works where.
