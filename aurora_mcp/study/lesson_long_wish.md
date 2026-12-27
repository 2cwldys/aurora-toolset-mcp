<!-- study: lesson | 📜 | A harbor village in eight sentences | A village, a tavern, a cellar, people, a favor and a chest: one long wish, call by call, and what the answers say | none | long_cellar.webp -->
# A harbor village in eight sentences

A lesson for the long wish. It shows the calls in the order in which they work, what the answers say, what `LEFT OUT` means, and how to tell what is really there. How the program takes such a wish apart is on [its own page](long_wish.md).

<div align="center">
<img src="../../docs/images/long_cellar.webp" alt="A cellar with a plank floor: stacks of barrels, three men in black with daggers, and a boy standing in the far corner" width="100%">
</div>

## The task

The user says, in one message:

> A harbor village on a rainy night, with a tavern called The Salt Lantern. Under the tavern there is a cellar with four barrels and three smugglers in black. Marta, a stout woman with red hair, stands behind the bar. Two old fishermen sit at a table and drink, and they tell of a ship that never came back. Marta begs the player to find her son Pim and pays 100 gold for it. Pim is a frightened boy who hides in the cellar. In the cellar is a chest with a silver ring and a letter in it. Outside one hears gulls and waves.

A module is open. Nothing may be made before the user has said yes.

**Before you read on:** how many areas is this? What lies under what, and what has to be there first?

## One way to do it

**1. The village, with the inn.** Name the tavern in `rooms`, and the village gets a building for it. The cellar is not a room of the village, so leave it out here.

```python
new_area(name="Harbor Village", rooms="a tavern", mood="rainy, night")
make_sound(area="Harbor Village", what="gulls, everywhere")
make_sound(area="Harbor Village", what="waves, everywhere")
```

The answer ends with `Buildings from the words: Slum Inn 1 1x2`. That name is what the next call needs.

**2. The tavern behind its door,** with stairs that lead down:

```python
new_area(name="The Salt Lantern", inside_of="Harbor Village > Slum Inn 1 1x2", rooms="a tavern, stairs down")
furnish(area="The Salt Lantern", what="a table and 2 chairs")
make_person(area="The Salt Lantern", who="Marta: a stout woman with red hair, stands behind the bar")
make_person(area="The Salt Lantern", who="two old fishermen sit at the table and drink")
```

The answer says `lies behind Slum Inn 1 1x2 of harborvillage`, names both doors, and lists `Stairs Down` among the rooms. For Marta it says `hair red`, and for the fishermen `2, sit at the table`.

<div align="center">
<img src="../../docs/images/long_fishermen.webp" alt="Two old fishermen sit across from each other at a small table with candles, plates and mugs" width="100%">
</div>

**3. The cellar below.**

```python
new_area(name="Cellar", inside_of="The Salt Lantern > Stairs Down", rooms="a storage room")
furnish(area="Cellar", what="four barrels")
make_person(area="Cellar", who="three smugglers in black")
make_person(area="Cellar", who="Pim: a boy, stands in a corner")
furnish(area="Cellar", what="a chest")
grade(area="Cellar", what="a chest holds a silver ring and a letter")
```

The room is furnished as storage and already has barrels. The smugglers get `Black Rogue's Tunic`, and the chest holds a silver ring and the letter. The answer of the smugglers offers to make them speak.

**4. What they say.** The fishermen tell of the ship:

```python
write_conversation(name="fisherman_talk", speaker="fisherman", lines=[{"text": "Yes? What do you want to know?", "replies": [{"text": "Tell me about the ship.", "replies": [{"text": "I can't stop thinking of a ship that never came back. Nobody here speaks of it aloud.", "replies": [{"text": "Thank you. I will remember that."}]}]}]}])
```

**5. The favor is a quest.** Two small scripts ask the journal and pay, and the conversation uses them:

```python
make_script(name="quest_at", code="int StartingConditional()\n{\n    object oPC = GetPCSpeaker();\n    return GetLocalInt(oPC, \"NW_JOURNAL_ENTRY\" + GetScriptParam(\"quest\")) == StringToInt(GetScriptParam(\"step\"));\n}\n")
make_script(name="quest_reward", code="void main()\n{\n    object oPC = GetPCSpeaker();\n    GiveGoldToCreature(oPC, StringToInt(GetScriptParam(\"gold\")));\n    GiveXPToCreature(oPC, StringToInt(GetScriptParam(\"xp\")));\n}\n")
write_conversation(name="marta_talk", speaker="Marta", lines=[{"text": "I will not forget what you did.", "if": "quest_at", "if_values": {"quest": "son_pim", "step": "2"}}, {"text": "Is it done?", "if": "quest_at", "if_values": {"quest": "son_pim", "step": "1"}, "replies": [{"text": "It is done.", "quest": "Son Pim", "quest_entry": "2 end: I brought Marta news of Pim, and got my reward.", "replies": [{"text": "Then take this, with all my thanks.", "do": "quest_reward", "do_values": {"gold": "100", "xp": "100"}}]}, {"text": "Not yet."}]}, {"text": "I need your help: find my son Pim. I will give you 100 gold for it.", "replies": [{"text": "I will do it.", "quest": "Son Pim", "quest_entry": "1: Marta asked me to find her son Pim.", "replies": [{"text": "Thank you! I will wait here."}]}, {"text": "I have no time for that.", "replies": [{"text": "Then somebody else has to."}]}]}])
make_person(area="Cellar", who="everybody has something to say")
```

The last call gives a line to each who would stand silent when a player clicks on them.

**6. Count, and check the ways.** Ask about each area. This is the tavern:

```python
verify_transitions()
review_area(area="The Salt Lantern", wish="A harbor village on a rainy night, with a tavern called The Salt Lantern. Under the tavern there is a cellar with four barrels and three smugglers in black. Marta, a stout woman with red hair, stands behind the bar. Two old fishermen sit at a table and drink, and they tell of a ship that never came back. Marta begs the player to find her son Pim and pays 100 gold for it. Pim is a frightened boy who hides in the cellar. In the cellar is a chest with a silver ring and a letter in it. Outside one hears gulls and waves.")
```

## How to check it

| Look for | It is right if |
|---|---|
| The list of the wish | 26 of 34. It asks about the tavern, and what lies behind its doors is counted too: the answer says `Of these in Cellar, where a way leads from here: ...` |
| The same for `Harbor Village` and `Cellar` | They count the same way. What differs is which things stand behind a door |
| `Not as they said` | `'begs the player' (Marta): Marta does stand`: nothing makes her beg. Look at the picture, or say so |
| `Missing` | `'her son Pim'`: Pim is there, but the words *her son* name nobody. Say to the user that Pim is her son |
| `No library can check` | *Under the tavern*, *pays 100 gold* and others: look at them yourself |
| The doors | `verify_transitions` says `PASSED: 4 links.`: village, tavern and cellar, there and back |
| What you tell the user | What was made, what the check could not find, and that nothing exists before their yes |

### What LEFT OUT means

When a step is taken out of the preview, the steps behind it are played again. One that can't work any more is left out and named. Here step 6, Marta, was taken out, and her conversation goes with her:

```text
preview(number=1, drop="6")

LEFT OUT, it doesn't work any more: write conversation marta_talk (Marta). nobody is called 'Marta', neither in the module nor in what is only shown so far. ... Nothing was made.
What was asked for: 10 of 33 are there. Missing: four barrels; a table; three smugglers; Marta; ...
```

The count under the preview looks only in the village, so it also names barrels and smugglers that stand in the cellar. `review_area` counts what lies behind the doors.

So after `LEFT OUT`, read every line, make the missing step again another way, and tell the user. `make_it` says `LEFT OUT` in the same way for a step that fails twice. A step whose removal leaves nothing at all, such as the village here, ends in an error (`IndexError`) today. `LEFT OVER` is different: it names words of your call that no tool took, so say them another way or tell the user.

## What often goes wrong

| It happens | Why | Better |
|---|---|---|
| `new_area(name="Cellar", inside_of="Harbor Village > cellar")` is refused | The village has an inn, not a cellar | Make the inn's inside with `stairs down`, then the cellar behind them |
| `inside_of="The Salt Lantern > Door"` is refused: *"leads to harborvillage already"* | That door is the way out | Use the stairs |
| `a tavern, a cave` says `NOT POSSIBLE` | A cave mouth needs a slope, and a flat village has none | Name a cellar by stairs inside a house |
| `furnish(area="Harbor Village", what="a tavern")` puts the bar outdoors | A tavern is the inside of a building | `inside_of` the inn |
| Marta is made before the tavern | The area is not there: the call is refused and names the areas that are | Places first, then people |
| The count under a preview says barrels or smugglers are missing | It looks only in the village | Ask with `review_area`, which counts behind doors, and don't follow that advice |
| The fishermen are called *Fisherman* | The words gave no names | Give names if the user wants them |

> [!NOTE]
> The calls of this lesson are played before each update, and the count of the list has to come out as written here. If it does not, the lesson is wrong and not you.
