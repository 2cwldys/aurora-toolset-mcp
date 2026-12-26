<!-- study: journey | 🍻 | The Gilded Oak | From one sentence to a tavern with a barkeep who talks, guests who drink, and a picture of its own while it loads | review_area, inspect_module | oak_room.webp -->
# The Gilded Oak

An evening at the toolset, from the first sentence to a tavern that you can walk into. All pictures come from one and the same run of these steps, and nothing in them was touched up. You can follow word by word, or build your own beside it.

## Before you begin

- The project is [set up](../../docs/SETUP.md) and connected to Claude, or you use the [local agent](../../docs/LOCAL_AGENT.md).
- Have a module. None yet? Say: *"Make me a new module called Oak."* It is yours from the start.
- Your browser. The preview opens there by itself.
- You need nothing else: no model, no script, no hak.

Say everything as you would say it to a friend. The words below are not commands.

## 1. The room

> Make a cosy tavern called The Gilded Oak, with a barkeep in a brown dress, a bard with a green hat, two dwarves who drink at a table and a fire in the hearth.

A moment later the page opens. The room stands: a bar, a hearth, round tables with mugs and candles, barrels, torches at the walls, a deer's head, and a way in. Nobody said "chairs" or "candles". A library knows what belongs into a tavern, and puts it where it makes sense.

<div align="center">
<img src="../../docs/images/oak_room.webp" alt="The empty tavern from above on the preview page: a rug with a round table in the middle, a bar at the right, a hearth at the back wall, small tables with candles, and torches at the walls" width="100%">
</div>

Too large, too bare, or the hearth on the wrong side? *"The same, but smaller"*, or *"another plan"*. Nothing is made yet, so changing your mind costs nothing.

## 2. The barkeep

The agent goes on by itself, for you have named her already. If you want to say more about her, do:

> The barkeep is called Marta. She has red hair and serves behind the bar.

<div align="center">
<img src="../../docs/images/oak_barkeep.webp" alt="Marta stands behind the bar, with red hair and in a brown dress, in the light that marks her as new; in front of her a row of stools" width="100%">
</div>

"Behind the bar" is a place here: the agent knows which side the guests are on. She looks into the room, to her guests, and not at the wall.

## 3. The guests

> Finn is a halfling who plays by the hearth. In the corner sits an elf ranger with a hood, and a guard stands at the door.

Now it is a place. The dwarves drink at their table, Finn has his back to the fire, and the ranger keeps to himself. On the right side of the page stands your first sentence, taken apart:

<div align="center">
<img src="../../docs/images/oak_wish.webp" alt="The tavern with its guests, and the list of what was asked for: 8 of 10; the green hat of the bard is missing, and the fire is something that only the user can judge" width="100%">
</div>

**8 of 10.** None of the helmets of the game is a green hat, so the list says it: *Finn: wears none*. That is how it should be. A tool that calls everything done is of no use to you.

> Forget the hat.

## 4. What Marta says

> When somebody talks to Marta, she welcomes them. They can ask what there is to eat, and who that is by the fire.

<div align="center">
<img src="../../docs/images/oak_talk.webp" alt="Marta's conversation as a tree: her welcome, three answers of the player, and what she says to each" width="100%">
</div>

Read it on the page, for it is easier there than in the toolset. *"She should be ruder"* is enough to change it. With a quest it would go on from here: *"She is afraid of something in the cellar, and pays 50 gold."*

## 5. Faces and first impressions

> Give Marta a portrait of her own face, and the tavern a picture while it loads.

The portrait shows Marta herself, in her dress and with her hair, and not one of the game's that nearly fits.

<div align="center">
<img src="../../docs/images/oak_portrait.webp" alt="Marta on the preview page, turned to the front, and beside her the portrait that was made of her own face" width="100%">
</div>

The loading screen is a view into the tavern itself, taken where it looks best:

<div align="center">
<img src="../../docs/images/oak_loading.webp" alt="The loading screen: a wide view into the tavern with the dwarf at the table, the door between two lamps, the guard, and Finn beside the hearth" width="100%">
</div>

## 6. Yes

Take your time. Walk around, look from the door as a player will, look at it by torchlight. Then press **Make it**, or say:

> Yes, make it like that.

Now it is built, all nine steps in one go. The agent tells what it did, and what it noticed:

- *Players begin in The Gilded Oak, looking into the room.* It was a new module, and somewhere they have to begin.
- *1 door leads nowhere yet, so it is locked and says "Barred".* Nobody shall run into nothing. As soon as you link it with a street, it opens.

It is in `Oak.mod`, your new module.

## 7. Go in

Start the game and play it. Sit down. Talk to Marta. Is the bar too high, does Finn play at the wrong end? Say so, and go once more from step 3.

**Did you do this in a module that you had before?** Then everything stands in a copy at first, called `NAME_agent.mod`, and your own module is as it was. There is one sentence more to say:

> I tested it. Put it into my module.

Only then your own module changes, and it is backed up a moment before.

## Where to go from here

- **A street in front of the door:** *"The tavern stands in a small village by a river. Its door leads into The Gilded Oak."*
- **Upstairs:** *"A stair leads up to three guest rooms."*
- **Something to do:** *"Behind the bar a door leads into a cellar with rats, and Marta pays 50 gold to whoever gets rid of them."*
- **Voices:** *"Let Marta speak aloud."*
- **You want it again elsewhere?** *"Save this as a recipe called inn. The name and the barkeep may change."*
- Not sure what else there is? [What you can say](../../docs/USING.md) has something for each part of a module.

## For agents

These are the calls behind the seven steps, in the order in which they work. The same task with a check is in the lesson [A tavern with people in it](lesson_inn.md).

```python
open_module("Oak", create=True)
new_area(name="The Gilded Oak", tileset="tin01", width=3, height=2, rooms="a cosy tavern with a bar, a hearth and round tables")
make_person(who="Marta, a barkeep in a brown dress with red hair who serves behind the bar", area="The Gilded Oak")
review_area(area="The Gilded Oak", wish="the user's own words, all of them")
make_person(who="Finn, a halfling bard who plays", area="The Gilded Oak", next_to="the hearth")
make_person(who="two dwarves who drink at a table", area="The Gilded Oak")
make_person(who="a hooded elf ranger who sits alone in a corner", area="The Gilded Oak")
make_person(who="a guard who stands by the door", area="The Gilded Oak")
write_conversation(name="marta", speaker="Marta", lines=[{"text": "Come in, come in! The fire is warm and the ale is cold.", "replies": [
    {"text": "What is there to eat?", "replies": [{"text": "Stew, bread and cheese. The dwarves left you some."}]},
    {"text": "Good night."}]}])
portrait(of="Marta")
loading_screen(area="The Gilded Oak")
```

Then one question to the user, for all of it, and after the yes `make_it(1, user_said="their words")`. Three tiles by two are enough: a small tavern looks full with six people, and a large one looks empty with twenty.
