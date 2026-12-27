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

**1. Taken apart.** `demands.py` turns the wish into single demands. Each has a kind (area, room, thing, person, looks, doing, talk, mood, loot, way, quest ...), how many, whose it is, the area where it belongs, and often the call that brings it. These are some of the 34 from the wish above:

| Words of the wish | Kind | The call that the program writes for it |
|---|---|---|
| A harbor village | area | `new_area` with the rooms and the mood, then `new_area` for the cellar |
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

**3. Places become areas.** What lies behind a door is an area of its own, linked both ways: `new_area(inside_of="Harbor Village > Slum Inn 1 1x2")` gives the inside of that inn, and `inside_of="The Salt Lantern > Stairs Down"` the cellar under it. A cave or a crypt is made the same way behind its mouth or door. See [ways and doors](ways.md).

**4. People** come by their name or by what they are. *"Three smugglers in black"* are three, all in black. What is said of a group is said of each of them.

<div align="center">
<img src="../../docs/images/long_fishermen.webp" alt="Two old fishermen sit across from each other at a small table with candles, plates and mugs, with a fireplace and barrels behind them" width="100%">
</div>

**5. A favor becomes a quest.** *"Marta begs the player to find her son Pim and pays 100 gold"* becomes a conversation in which she asks, a journal entry when you say yes, a second one when it is done, and a script that hands out the gold. See [conversations](talk.md).

**6. What somebody knows** is said in their talk. The fishermen get a conversation about the ship.

**7. A chest holds what is named**, and sounds go by who makes them: gulls and waves are placed over the whole area.

**8. Counted.** At the end all of it is compared with what stands in the module, or in the preview: `review_area(area, wish="...")`. The answer says how many demands were found, what is **missing**, what is there but **not as you said**, and what **no library can check**, which you have to look at yourself. Words of taste (*cozy*, *scary*) are for your own eyes and are not counted.

<div align="center">
<img src="../../docs/images/long_cellar.webp" alt="A cellar with a plank floor: stacks of barrels, three men in black with daggers, and a boy standing in the far corner" width="100%">
</div>

You can cross a demand out: the preview page sends `Leave out: "a dog"`, and you may type it too. The demand is then no longer counted.

## Add to it

A new kind of words, such as *"the bell rings at noon"*, needs a library that hears them and, if a file can tell, checks them. It is one file in `aurora_mcp/libraries` that adds to three lists of `demands.py`: `HEARS` (finds the words), `CHECKS` (says there, missing or wrong) and `PLACED` (names the area and writes the call). `libraries/wishes/library.py` shows how. See [making your own](your_own.md).

## When it goes wrong

Each of these happened with the wish above.

| It happens | Why, and what to do |
|---|---|
| The call the program writes for the cellar is refused: *"harborvillage has no building or door 'cellar' with a doorway"* | The program asks for a cellar inside the village, but a cellar lies under a house. Make the inside of the inn with `stairs down` first, and the cellar behind the stairs, as the [lesson](lesson_long_wish.md) does |
| The barrels of the cellar are put into the village square | The first `new_area` names the cellar as a room of the village. Read where the answer says they are |
| Marta, the smugglers and Pim count as *missing*, although they stand there | The count of the whole preview looks for them in the village, where their sentence belongs. Check each area with `review_area`, and don't follow the advice to make them outdoors |
| *"red hair ... Marta: hair is brown"* | She has red hair, in the call's answer and in the picture. The check reads it wrong |
| *"her son Pim"* becomes a garbled call, `a son Pim and pays 100 gold for it stands beside the Marta` | The words of the sentence were cut at the wrong place. Say the boy in a sentence of his own, as here, and call `make_person` with your own words |
| *"Pim is a frightened boy who hides"* | `frightened` can only show in what he says, and `hides` is not used. Put him into a corner |
| A step is taken out, and everything behind it fails | The answer says `LEFT OUT` for each such step. Make the step again another way |
| Marta is taken out, her conversation stays | Nothing tells that nobody has it. Take out the conversation too |

## For agents

- Read the whole wish first, then make the place, then the things, then the people, then what they say. Don't ask the user after each sentence: everything joins one preview.
- Take the calls that the program suggests, but read what each answers. A refused call names what there is.
- `review_area` counts **one area**. Check the village, the tavern and the cellar, and believe the area where the thing belongs.
- Say `LEFT OUT`, `LEFT OVER` and `NOT POSSIBLE` to the user in plain words. They mean that a step or a word was not made.
- What the check calls *"No library can check"* needs eyes: look at the picture, or say that it is untested.
- Ask once, after all of it. Nothing is made before the user's yes.

## Where to go next

[From a sentence to a module](sentence.md) · [Working with a local agent](with_a_local_agent.md) · [Small models](small_models.md) · [The lesson](lesson_long_wish.md)
