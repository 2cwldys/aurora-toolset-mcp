<!-- study: feature | 🗂️ | Build without the toolset | No Aurora toolset, or no wish to watch it? Your module is built in its files alone, and no window opens | prefer | gull_harbor.webp -->
# Build without the toolset

The Aurora toolset is a program full of windows, and for a long time everything here was clicked together in them. But a module is only a file. So the agent can also change what is in that file by itself: no window opens, nothing waits for a button, and it works on a computer that has the game but no toolset.

**You do nothing for it.** If `nwtoolset.exe` isn't there, your modules are built this way, and the first answer says so. If it is there, it is used, until you say otherwise.

Your game itself is still needed. Its tiles, creatures, sounds and scripts lie in it.

> [!NOTE]
> The real toolset has opened a module that was made like this, built it without an error and saved it without a loss. Walk through it once in the game, as you would with any new module.

## Say it like this

| You say | What happens |
|---|---|
| "Build without the toolset from now on" | It counts from the next time your module is opened, for the same copy, `NAME_agent.mod` |
| "Use the toolset again" | The same module opens there. You can change over as often as you like |
| "Make me a new module called Gull Harbor" | An empty one is there at once, with all that a new module needs |
| "Bram is a guard of level 6" | Hit points, skills, feats, spells and how hard he is, as the toolset's Levelup Wizard gives them |
| "Lock the chest, and put the sword and two torches into it" | Both in one go. Each setting has the name that it has in the toolset's windows |
| "Marta sells torches without end, and five loaves" | A shop with its wares, its prices and what it doesn't buy |
| "The voices in the cellar are a quest" | A quest with its entries in the journal, and Marta's words write into it |
| "A ghost speaks when somebody comes near the well" | A piece of ground around it that sets off a [script](scripts.md) |
| "The road in the east leads to the forest" | A [way to the other area](ways.md) without a door, and back |
| "The smugglers are a faction of their own. Merchants leave them alone" | A new faction, and how each of the others sees it |

What is new is [shown first](previewer.md) here, too, and made after your yes.

## Step by step

A whole small wish, from the first word to a module that you can play. It was built exactly like this, with no toolset.

1. **The village.** *"Make a new module called Gull Harbor: a fishing village at dusk with a well, a pond and three houses. Three fishermen are by the well."* It is there to look at after five seconds.

<div align="center">
<img src="../../docs/images/gull_harbor.webp" alt="Gull Harbor as the preview shows it: Old Tom and two fishermen beside a stone well, with the pond behind them, and below the picture the button Make it" width="100%">
</div>

2. **The tavern.** *"One of the houses is a tavern, The Drowned Bell, with a bar, a hearth, round tables, a kitchen and stairs down. Marta stands behind the bar, and Bram guards the door."* The doors of house and tavern lead to each other by themselves.

<div align="center">
<img src="../../docs/images/drowned_bell.webp" alt="The Drowned Bell as the preview shows it: Marta in a long dress and Bram in armor at a table, each in a ring of light because they are new, between barrels, lanterns and stools" width="100%">
</div>

3. **What lies below.** *"Under it is a cellar with a chest, and Skell with two more smugglers."*
4. **Your yes.** *"Yes, make it like that."* All of it is in the module within a second: three areas, eight people, their clothes, and four ways between them.
5. **The story.** *"Marta hears voices in her cellar at night. Make a quest of it, and let her ask for help."* The quest gets its entries, and Marta a conversation in which *"I will"* writes the first of them.
6. **The reward.** *"In the chest lies an old sword that smells of the sea, plus one and with cold damage. It is locked, and hard to open."*
7. **The rest.** *"Marta sells torches without end, bread and the like. The old bell rings when somebody touches it. Players begin at the well, at seven in the evening."*

All that the tools did for this took twenty seconds. Then the real toolset had to say what it thinks of such a module. It opened it, showed each area, and changed one thing of each kind in its own windows. Its command *Build Module*, which looks at every blueprint, script and area, said:

> **No errors found**

Afterwards both files were compared field by field, and nothing was lost.

## Beside the toolset

| | In the Aurora toolset | In the files alone |
|---|---|---|
| Your module opens | in 6 seconds | at once |
| A setting is changed | in 5 to 10 seconds | in less than half a second |
| What the agent does | You can watch it click | There is nothing to watch. The preview page shows the module as it grows |
| Your own hand in between | You build in the same window | Close the module here first, then open it in any toolset |
| Your copy, the backups, *"as it was 20 minutes ago"* | the same | the same |

**A whole village, piece by piece** (2026-12-27, in fast mode, on a computer that was busy with other things). This is what the tools take. How long your agent thinks in between comes on top.

| What you say | Takes |
|---|---|
| "A village with a road, a bridge over a stream, an inn, a temple and a smithy" | 1.6 seconds |
| "Hilda, a dwarven blacksmith with a red braid; three villagers who chat; a guard on the bridge" | 3 seconds |
| "The inside of the inn: a tavern with a bar, a kitchen and three guest rooms" | half a second |
| "Osric, an innkeeper; four guests who drink; a bard with a lute" | 1.3 to 1.5 seconds |
| "A longsword with runes that glow blue" | a third of a second |

The second village of a talk is there in 5 seconds instead of 6.5: by then the tables of your game are at hand. A script is compiled in about a hundredth of a second.

**Shapes, pictures and faces of your own** take longest, for each dot of them is worked out. On 2026-12-30 the same things were made three times with the version from before and three times with this one, in turns:

| What you say | Before | Now |
|---|---|---|
| "A stone well" | 5.0 seconds | 3.0 seconds |
| "A mossy oak chest with iron bands" | 3.4 seconds | 2.7 seconds |
| "A small oak table" | 2.0 seconds | 1.4 seconds |
| "A stone bench" | 1.6 seconds | 1.2 seconds |
| "Hilda, a dwarven blacksmith with a red braid" | 1.3 seconds | 1.0 seconds |
| "An old priest with a white beard" | 0.6 seconds | 0.4 seconds |
| "A guard with a gaunt face, a hooked nose and thin lips" | 2.4 seconds | 1.6 seconds |

A village takes as long as before, and so does a group of villagers. Nothing looks different: the faces are the same to the last dot.

## What it can't do

It has no windows to show you. Whatever takes a click there is refused, and the agent is told which tool does it instead.

Why both build the same is told on the page [One engine, two editors](editors.md). All of it, tool by tool, stands on the page [Without a toolset](../../docs/WITHOUT_TOOLSET.md). A program measures that page anew after each change.

## When it goes wrong

<details>
<summary><b>Somebody stands somewhere else than before</b></summary>

You had the ground changed, and there is a wall now where they stood. The toolset refuses to save such an area. Here they go to the nearest free spot, and so does the place where players begin. The answer names each of them, with the old spot and the new one. Whoever stood in a wall before that is left alone: *"Review the area"* finds them.
</details>

<details>
<summary><b>"The game wasn't found"</b></summary>

Write its two folders into `settings.txt`, beside `setup.cmd`: [how](../../docs/SETUP.md). Only you can do that, the agent can't.
</details>

<details>
<summary><b>"Another program has changed it since it was opened here"</b></summary>

You have saved the same file in a toolset meanwhile. Nothing was written over your work. Let the agent close the module without keeping its changes and open it again, and then do its last step once more.
</details>

<details>
<summary><b>"Nobody could compile it"</b></summary>

The scripts of your module are made ready by the game's own compiler, which comes along. Where it can't run, the script is kept as text and does nothing yet. The toolset compiles it with *Build > Build Module*.
</details>

<details>
<summary><b>I want to see it in the toolset once</b></summary>

*"Close the module"*, and then open `NAME_agent.mod` there as you always do. It is an ordinary module. When you are done, close it, and the agent goes on.
</details>

## For agents

1. `open_module("gull_harbor", create=true)`. The answer says who holds it: "the editor for files". Tell the user so. `prefer("editor", "files")` changes over, `prefer("editor", "aurora")` goes back, each from the next `open_module` on.
2. Build as ever: `new_area`, `place`, `furnish`, `make_person`, `make_thing`, `link_areas`. What is new is shown, and `make_it` makes it. Each step is saved at once, so `save_module` often says that there is nothing to save.
3. All settings have the names of the toolset's windows. What takes the mouse there is a setting here, too:

```text
set_properties("The Flooded Cellar > SMUGGLERS_CHEST", {"Locked": true, "Open Lock DC": 22, "Inventory": "tide_blade, Torch x2"})
set_properties("The Drowned Bell > MARTA_STORE", {"Inventory": "Torch (infinite), Bread x5", "Sell Mark Up": 120})
set_properties("The Flooded Cellar > SKELL", {"Faction": "Smugglers", "Add Items": "Torch (drops)"})
set_properties("journal > SMUGGLERS", {"Name": "Voices in the cellar", "10": "Marta hears voices.", "20 end": "They are gone."})
set_properties("faction > Smugglers", {"Parent": "Hostile", "Merchant": "neutral"})
```

4. An unknown name changes nothing, and the answer lists those that there are. Don't guess twice.
5. Don't call tools for windows (`click`, `read_form`, `choose_menu`, `set_field`). They are refused, and each refusal names the tool that does it. `look` draws the map of the area here.
6. Check it with `inspect_module("bram.utc")`, `verify_transitions()` and `review_area(area, wish="the user's words")`. Say what was checked, and ask the user to walk through it once in the game.
