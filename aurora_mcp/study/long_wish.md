<!-- study: system | 🧵 | A long wish, made whole | What happens between ten sentences and a finished place: taken apart, placed, made, and counted | none | long_tavern.webp -->
# A long wish, made whole

Somebody writes eight or ten sentences at once: a village, a tavern, a cellar, five people, a favor, a chest, the gulls outside. This page says what happens between those sentences and a finished place, and where it still goes wrong today.

<div align="center">
<img src="../../docs/images/long_tavern.webp" alt="The inside of a tavern from above: a woman with red hair in a dark red dress stands behind a long table, two old men sit at a small table, round tables, benches, barrels and a fireplace" width="100%">
</div>

The pictures on this page are the preview page of one such wish. [The lesson](lesson_long_wish.md) makes it call by call:

> A harbor village on a rainy night, with a tavern called The Salt Lantern. Under the tavern there is a cellar with four barrels and three smugglers in black. Marta, a stout woman with red hair, stands behind the bar. Two old fishermen sit at a table and drink, and they tell of a ship that never came back. Marta begs the player to find her son Pim and pays 100 gold for it. Pim is a frightened boy who hides in the cellar. In the cellar is a chest with a silver ring and a letter in it. Outside one hears gulls and waves.

## Why it is like that

A short wish fits into one head. Eight sentences hold more than thirty single things, and a small model that reads them once forgets half. It also begins with what was said last, and puts people into a hall that is not there yet. So **the program takes the wish apart before anybody begins**, always in your own words, and counts at the end what is there. Nothing is silently dropped: what no part of the program understands stays on the list as *not met*.

## How it works

**1. Taken apart.** `demands.py` turns the wish into single demands. Each has a kind (area, room, thing, person, looks, doing, talk, mood, loot, way, quest ...), how many, whose it is, the area where it belongs, and often the call that brings it. These are some of the more than thirty from the wish above:

| Words of the wish | Kind | The call that the program writes for it |
|---|---|---|
| A harbor village | area | `new_area` with the rooms and the mood, then one for the tavern behind its door, then one for the cellar behind the stairs |
| four barrels | thing | `furnish` |
| three smugglers, black | person, looks | `make_person` with `three smugglers in black` |
| Marta ... red hair, stands behind the bar | person | one `make_person` for all that is said of her |
| sit at a table, drink | doing | the whole sentence of the two fishermen again |
| tell of a ship that never came back | talk | `write_conversation` with the lines written out |
| begs the player to find her son Pim | quest | two scripts and `write_conversation` with a journal entry |
| a silver ring and a letter | loot | `grade` with what the chest holds |
| hears gulls, waves | mood | `make_sound`, everywhere |

The libraries add what they know. One hears who is asked for, one things that somebody uses, one what is said, one what is sold, one the weather, one quests. A library of its own can join them.

**2. Put in order.** From twelve demands on, the local agent gets the list sorted: the place first, then what stands there, then who is there (all in one `make_person` call with a line for each), then what they say, what lies there, and the rest.

**3. Places become areas.** A building with a name, *a tavern called The Salt Lantern*, and one below which something lies, is a place of its own. What lies behind a door is an area of its own, linked both ways: `new_area(inside_of="Harbor Village > Slum Inn 1 1x2")` gives the inside of that inn, and `inside_of="The Salt Lantern > Stairs Down"` the cellar under it. A cave or a crypt is made the same way behind its mouth or door. See [ways and doors](ways.md).

Each floor of a house is an area, too, with its own rooms, things and people, and stairs lead from one to the next:

<div align="center">
<img src="../../docs/images/long_tower.webp" alt="Three pictures above each other: a woman in a purple robe asleep on a large bed with a chest before it, a laboratory with a smoking cauldron and a glowing orb where a gnome in green stands at a table, and a library in candlelight where an old man with a white beard stands behind a desk" width="80%">
</div>

*"A wizard's tower with three floors. On the ground floor is a library with four bookcases, and an old scholar with a white beard reads there. The second floor is a laboratory: a cauldron, a star chart and a workbench. A gnome in a green robe works there. On the top floor is a bedroom with a chest, and Archmage Sela sleeps there. The marsh behind the tower has two dead trees and three frogs."* That became four areas: the marsh with the tower's door, and one for each floor. Of its 29 demands the tools found 27 in the file. Whether the trees stand *behind the tower* no program can tell yet, and the game has no frogs.

A place needs no name for that. *"A feast on the village green"*, *"a caravan rests in the desert"* and *"the ruins of a temple"* begin with what happens there, or with what is left of it. A room may also come in a sentence of its own, further down: *"In the third cell sits an old thief."*

**4. People** come by their name or by what they are. *"Three smugglers in black"* are three, all in black. What is said of a group is said of each of them. It doesn't matter how you say who somebody is: *"The teacher, Miss Adela Finch, is a strict old woman"*, *"a nervous man called Olda"*, *"The shepherd is Tobin"*, *"Old Benno the caretaker"* and *"She has one eye and wears a yellow scarf"* two sentences later are all brought into one form first, and each person stands there once, with all that was said. Who only hangs on the wall (*"a portrait of the late headmaster"*) or is only told of stays away.

<div align="center">
<img src="../../docs/images/long_fishermen.webp" alt="Two old fishermen sit across from each other at a small table with candles, plates and mugs, with a fireplace and barrels behind them" width="100%">
</div>

**5. A favor becomes a quest.** *"Marta begs the player to find her son Pim and pays 100 gold"* becomes a conversation in which she asks, a journal entry when you say yes, a second one when it is done, and a script that hands out the gold. *"Pip has lost her slate and gives you 20 gold if you find it"*, *"he asks you to kill it"*, *"Whoever brings the priest the candle gets a potion"* and *"asks for help: her son has been missing for two days"* are quests as well. See [conversations](talk.md).

**6. What somebody knows, and what happened to them,** is said in their talk. The fishermen get a conversation about the ship. *"The baker, whose bread was stolen"*, *"because they were late"* and *"Tobin is worried about the wolf"* are nothing that one could see, so the baker, the children and Tobin tell it themselves when somebody speaks to them, in your own words.

**7. A chest holds what is named**, and sounds go by who makes them: gulls and waves are placed over the whole area.

**8. Counted.** At the end all of it is compared with what stands in the module, or in the preview: `review_area(area, wish="...")`. What lies behind a door is counted too: `Of these in Cellar, where a way leads from here: ...`. The answer says how many demands were found, what is **missing**, what is there but **not as you said**, and what **no library can check**, which you have to look at yourself. Words of taste (*cozy*, *scary*) are for your own eyes and are not counted.

<div align="center">
<img src="../../docs/images/long_cellar.webp" alt="A cellar with a plank floor: stacks of barrels, three men in black with daggers, and a boy standing in the far corner" width="100%">
</div>

You can cross a demand out: the preview page sends `Leave out: "a dog"`, and you may type it too. The demand is then no longer counted.

## How far it comes

We measure this with **hard wishes**: ten long texts that ask for thirty to forty things each. A sewer with a thieves' hideout, a wedding, a haunted theater, a dragon with his hoard. What must be true of the finished module is written down by hand, one line for each thing, and a program reads the saved file and counts.

<div align="center">
<img src="../../docs/images/long_dragon_hall.webp" alt="A huge red dragon sits on a floor of dark stone in the middle of a lake of lava with burning rocks. Kobolds with spears stand around him, a knight in silver armor faces him, and gold lies behind his claws" width="100%">
</div>

*"The lair of an ancient red dragon, a hall where rivers of lava flow"*: the dragon, his kobolds, his gold and the knight who came for it, all from one text.

| Ten hard wishes, made by the tools alone | Found in the file |
|---|---|
| Counted for the first time | 301 of 366, 82 % |
| After the faults that this showed were mended | 363 of 366, 99 % |

Read these numbers for what they are. The second one is from the same ten wishes that we had looked at and mended for, so a text of your own comes out lower. And the program counts **what is there, not whether it stands well**: a bride can be counted and still stand ten steps from her arch of roses. So look at the picture, and say what should stand elsewhere: *"the couple and the priest stand at the arch"*.

<div align="center">
<img src="../../docs/images/long_theater.webp" alt="A dark stone hall at night: a torn red curtain hangs before a stage of light boards, and three pale, see-through ghosts of actors stand on it and beside it" width="100%">
</div>

These ghosts of actors play in *"an abandoned theater that is haunted, a stage with a torn red curtain"*. The curtain is a thing of our own, for the game has none.

Everybody can repeat the count, without a model and without a graphics card: `local_agent\alone.py theater`. With a wish of your own in quotes it tells what was understood and what was not.

## All of it in one call

In fast mode, or when you say *"just get it done"*, an agent doesn't send thirty calls one after the other. It sends one, `do_steps`, with all of them in it, for as many areas as you like. An inn with an innkeeper and two guards, a sword, a forest with a camp and wolves, a crypt with skeletons and the quest that leads there are ten steps in one call. On paper they took **ten seconds** on our computer, and the module is opened once for all of them, not ten times.

| What happens | What you get |
|---|---|
| One step can't be done, such as *"a dragon"* where the game has none of that name | `Step 3: NOT DONE:` and why. The other nine are there. Only that one is put right and sent again |
| A step takes something away, and one before it failed | It waits. Moving a chest is a copy there and a remove here: without the copy the chest would be lost |
| An area could not be made | What belongs into it waits, too, and doesn't land in the area before |
| A new inside has no rooms, and something comes into it | It gets an empty hall, for all of it would be wall |
| You say something in the meantime | It stops after the step that is at work, and says how far it came |
| A weapon or a shield shall look like a picture that is painted first, and image help is on | The painter works on the graphics card while the areas and the people are made, and the weapon is built after its picture when its turn comes |
| Three steps or more | Each answers in short. What stands there, where, and what was not understood is always told |

At the normal pace the same call shows you all ten steps as one preview, and nothing is made before your yes.

## Add to it

A new kind of words, such as *"the bell rings at noon"*, needs a library that hears them and, if a file can tell, checks them. It is one file in `aurora_mcp/libraries` that adds to three lists of `demands.py`: `HEARS` (finds the words), `CHECKS` (says there, missing or wrong) and `PLACED` (names the area and writes the call). `libraries/wishes/library.py` shows how. See [making your own](your_own.md).

## When it goes wrong

Each of these happened with the wish above.

| It happens | Why, and what to do |
|---|---|
| Nothing in the module says that Pim is her son | *"Pim is a frightened boy"* gives him his name, and he stands in the cellar once. Whose son he is can only be told: in what Marta says, and in the journal |
| *"Pim is a frightened boy who hides"* | `frightened` can only show in what he says, and `hides` is not used. Put him into a corner |
| A step is taken out, and everything behind it fails | The answer says `LEFT OUT` for each such step. Make the step again another way |
| Nothing of the rest can stand without the step that was taken out | The answer says `Preview 1 is gone` and nothing was made. Ask for the wish anew |

## For agents

- Read the whole wish first, then make the place, then the things, then the people, then what they say. Don't ask the user after each sentence: everything joins one preview.
- Take the calls that the program suggests, but read what each answers. A refused call names what there is.
- `review_area` counts the area you name and what lies behind its doors. The count under a preview looks into all areas of the wish.
- Say `LEFT OUT`, `LEFT OVER` and `NOT POSSIBLE` to the user in plain words. They mean that a step or a word was not made.
- What the check calls *"No library can check"* needs eyes: look at the picture, or say that it is untested.
- Ask once, after all of it. Nothing is made before the user's yes.
- Give all that you know to one `do_steps`: `[{"tool": "new_area", "name": "Inn", ...}, {"tool": "make_person", "area": "Inn", ...}, ...]`. Name the area in each step. Read the last line first: `9 of 10 steps done. NOT DONE: step 3.` Then send step 3 alone, put right.
- A picture first? `{"tool": "imagine", "what": "a dwarven war hammer with glowing blue runes"}`, and right behind it `make_thing` with the same words. Put areas and people before both.
- Its answers leave out the numbers of tiles and how each thing is changed later. The same tool alone tells them, and the guide of its library.
- Not as a step: what waits for the user's answer (`make_it`, `open_module`, `fast_mode`) and `do_steps` itself.

## Where to go next

[From a sentence to a module](sentence.md) · [Working with a local agent](with_a_local_agent.md) · [Small models](small_models.md) · [The lesson](lesson_long_wish.md)
