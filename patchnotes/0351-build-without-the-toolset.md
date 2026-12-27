# Update 351: Build without the toolset

2026-12-26 · follows [update 350](0350-the-story-of-your-module-speaks-as-you-do.md)

<!-- together: an editor that has no windows has to do for each library what the toolset's windows did for it, and only all of it at once makes a module that can be built that way -->

## What changed

- **Your module can be built with no toolset at all.** A module is a file, and there is an editor for files now: it holds what is in your module, changes it, and writes it back. No window opens. If the Aurora toolset isn't on your computer, that happens by itself. If it is, say *"build without the toolset from now on"*, and *"use the toolset again"*.
- **All settings are there by the names that they have in the toolset's windows:** of the module, areas, people, items, doors, chests, shops, sounds, waypoints, triggers and encounters. What takes the mouse there is a setting, too: *"put the sword and two torches into the chest"*, *"she sells torches without end"*.
- **People get what their levels give.** Hit points, skills, feats, spells, saves and how hard they are come out as the toolset's own Levelup Wizard makes them. How hard they are was compared with 1,582 people of the game: for 1,543 of them it is exactly the same number.
- **Quests, their entries and new factions are made in one call,** with the toolset, too, and a line of a conversation writes into the journal.
- **A module that is saved this way loses nothing.** The new file is made beside the old one, read once more, and only then takes its place.
- **Each module can be looked at from outside:** `checkup.py` says what is cut off, lost or broken in it, and `roundtrip.py` what is different after a toolset has saved it.
- **A copy keeps what is its own when its blueprint changes:** a stack of ten stays ten, a chest keeps its variables.
- **All that one call brings comes in together,** and the file is written once: ten new people take half a second instead of three.
- **"A wizard of level 8 with an intelligence of 30" has 30, with the toolset, too.** Who was shown first had 32, for the levels came on top of what you said. Whoever was changed once more before your yes had more hit points than their levels give. And a script of theirs that isn't there yet is named now.
- **Where players begin can be set in fast mode, too,** with the toolset as well. The call ended with an error before.
- **A new module stays one file.** With its first hak the work went on in a copy, `NAME_agent.mod`, and nobody said so. That was so with the toolset, too.

## What it does for you

You can build with nothing but the game, and what took the toolset some seconds for each setting takes a moment. A whole small wish was made like that: a village, its tavern and the cellar below, eight people, a quest, a shop and a locked chest with a sword of its own. The tools took twenty seconds for all of it. Afterwards the real toolset opened it, changed something of each kind, built it with "No errors found" and saved it, and nothing was lost.

## Good to know

- **Not there yet:** painting a trigger of your own (ambushes, nests and traps come from a sentence), and moving somebody out of the way when the ground under them becomes a wall. Which tool does all of its work this way stands on the page [Without a toolset](../docs/WITHOUT_TOOLSET.md): it is measured, not promised.
- **Other eyes have looked at it:** 61 modules were made this way with the installed game, one of them with an area of every tileset. [Moonglow](https://github.com/jadzziaa/moonglow-toolset), another toolset for the same game, read all of them, found no error in any and one sound that the game would not play from a single spot, and wrote each of them back as it was. Nobody has played one yet.
- **On Linux** it still takes Wine.
- **Local agents** have all of it: the same tools, and the guides say what is different.
- **Pitfalls** 30 are written down in [the list](../docs/PITFALLS.md), each with the test that would notice it. Most of them came out when the same thing was made in the toolset and on files alone, and both were compared: a guard as weak as a commoner, a chest without its picture, a sword two pieces of gold too dear, two fishermen on one spot.
- **Wiki** feature: [Build without the toolset](../aurora_mcp/study/without_the_toolset.md)

## Commits in it

- What the tools want from the program that has your module open stands in one place
- The check of a library says it if one works in the windows of a single toolset
- A module can be open as files alone, and is saved so that the old file stays whole whatever goes wrong
- A hak or a module with a description in several languages can be opened, and keeps it when it is written anew
- What is different about a module after a toolset has saved it is told field by field, to the last bit
- Modules are built without any toolset, if you say so, or by itself where the Aurora toolset isn't installed
- A module that is saved without the toolset loses nothing: two files with one name, its new description, who made what
- A saved module can be looked at from outside, and what is cut off, lost or broken in it is said
- Which tools work without the Aurora toolset stands on a page that is measured, with what is still missing
- A copy keeps what is its own when its blueprint changes: a stack of ten stays ten, a chest its variables
- Aurora's windows: a setting whose box has no name beside it can be set, and a grey box waits for what opens it
- Quests with their entries and factions are made in one call, and a line of a conversation writes into the journal
- How hard a creature is comes out exactly as the toolset saves it for 97 of 100 in the game, before for 81
- Ten new people are written in half a second instead of three: each table of the game is only taken apart once
- Without a toolset you can change people, items, doors, shops and areas by the names that its windows use
- The table of trips counts the save after people got their levels, which the toolset has always made
- Without a toolset 90 of the 125 tools do all of their work, and its page says what is still missing
- An item of your own costs what the toolset makes of it, to the last piece of gold
- Whoever you give levels and an ability in one go has exactly that ability in the end, without the toolset, too
- The guides say how a chest is filled and a shop is stocked where there is no window for it
- Chests keep their picture when the toolset saves an area that was made here, and copies follow a blueprint of old
- Two people of one wish no longer stand inside each other beside the well
- The real toolset opened, built and saved a module that was made without it: no errors, and nothing was lost
- The wiki explains how your module is built with no toolset at all
- Without a toolset all that one call brings comes in together, and the file is written once
- Whoever gets levels and an ability in one go has exactly that ability, also when they are shown first, and no hit points too many
- Single pieces of an armor can be changed without a toolset when previews are off
- Where players begin can be set in fast mode, too, and without a toolset
- The page of tools is measured anew: 94 of 129 do all of their work without a toolset
- A copy with something of its own gets the new price of its blueprint in any case
- A new module stays one file when it gets a hak
- A module that is open in the toolset stays open there, also where the toolset's program isn't found
- The pages on building without a toolset say near the top that nobody has played such a module yet
