<!-- study: journey | 🌊 | An evening in Salt Harbor | A harbor village by night, a tavern of its own, a ring to find, words in color, a tune, and a drowned sailor who speaks at the well | new_area, make_person, write_conversation, make_quest, screen_text, make_music, place, make_script, set_properties | salt_village.webp -->
# An evening in Salt Harbor

One story from the first sentence to a module you can walk into: a village by night, a tavern where the innkeeper warns you, a lost ring, and somebody at the well who should not be there. Every step here was tried on the files of the game, and every picture is of the preview page. **Nobody has played this module in the running game.**

## Before you begin

- The project is [set up](../../docs/SETUP.md) and connected to Claude, or you use the [local agent](../../docs/LOCAL_AGENT.md).
- Say *"Make me a new module called Salt Harbor"*, or use one you have. In one you have, all of it goes into a copy first.
- The preview opens in your browser. Nothing is made before you say yes.

## 1. The village

> Make a harbor village by night with water along the south, four houses, a well and a tavern called The Salt Lantern.

<div align="center"><img src="../../docs/images/salt_village.webp" alt="Salt Harbor on the preview page by night, seen from the south: water along the near edge, timbered houses on a meadow and dark wood behind" width="100%"></div>

That one sentence makes two places: the village, where it is always night, and the inside of The Salt Lantern behind the inn's door, with a taproom, a kitchen, guest rooms and a storage room. A sign with its name stands outside. Nobody asked for the bar, the stools, the kegs or the dartboard in the taproom.

## 2. Marta and the fishermen

> Marta, a stout innkeeper with red hair in a brown dress, serves behind the bar. Two old fishermen sit at a table and drink.

<div align="center"><img src="../../docs/images/salt_bar.webp" alt="Marta in a brown robe behind a long bar, with stools in front of it, a barrel beside her and candles on the tables" width="100%"></div>

## 3. What Marta says

> When somebody talks to Marta, she wipes a mug and says: come in, out of the cold, and stay away from the well tonight. They can ask what is wrong with the well: somebody stands there who drowned last winter. Or they say good night. Write her gesture and the warning in color.

<div align="center"><img src="../../docs/images/salt_talk.webp" alt="Marta's talk as a tree: her gesture in lavender, cold in ice blue, the well in red, two answers of the player and her whispered reply in gray" width="100%"></div>

The gesture is lavender, the warning red, and the reply about the drowned man is a whisper in gray. See [Words in color](colors.md).

## 4. Her ring

> Marta has lost her ring in Salt Harbor, for 150 gold.

That one sentence makes the ring, the journal, what Marta says and how she pays. The ring goes into a chest at the far edge of the village, among the trees, where one has to go and look.

<div align="center"><img src="../../docs/images/salt_chest.webp" alt="A wooden chest on a patch of ground at the edge of the dark wood" width="100%"></div>

Keep the sentence plain. *"Marta has lost her mother's ring at the well"* was refused in our try: the words *"mother's ring at the well"* were taken for somebody's name.

## 5. A line when one comes in, and a sea song

> When somebody comes into The Salt Lantern: "Salt, smoke and wet wool." in pale blue at the top of the screen. And give the tavern a slow sea song with a fiddle and a harp.

<div align="center"><img src="../../docs/images/salt_text.webp" alt="The two fishermen at their round table, the words Salt, smoke and wet wool in blue at the top of the screen, and beside it the list of texts with its when and where" width="100%"></div>

The page plays the line where players will see it. The song is composed from your words, and you hear it on the page before anything is made.

<div align="center"><img src="../../docs/images/salt_tune.webp" alt="The notes of a shanty of a minute and a half drawn in colors, with a play button, for fiddle, harp, bass lute and frame drum" width="100%"></div>

At first the instruments are computed. **Real, recorded instruments** can play the same tune: turn on the switch on the page. They are fetched once, 32 MB, only after your yes. See [Music of your own](../libraries/music/study/music.md).

## 6. Old Brannoc at the well

> Put Old Brannoc by the well, a ghost of a drowned sailor. When somebody walks up to the well, he turns to them and says: "You took my place at her fire."

<div align="center"><img src="../../docs/images/salt_ghost.webp" alt="Old Brannoc stands by night between a house and the stone well, a man with pale blue skin in a dark vest, beside the sign of The Salt Lantern; a low line of light marks the ground around the well" width="100%"></div>

A piece of ground around the well waits for the first player who steps on it, and a few lines of script make Brannoc speak. The agent writes and compiles them for you. The preview shows that ground as a low fence of light; in the game nobody sees it.

**What you should know:** he is a man with pale blue skin and white hair, not a see-through ghost, and the portrait it chose for him is of a living man. Ask for another: *"give Brannoc a portrait of his own face"*. A text on the screen can't be put over *his* head, only over the player's, which is why this step uses a script.

## 7. Yes, and go in

> Yes, make it like that.

All of it is made at once, in your new module, or in the copy of yours. Then play it: talk to Marta, take her quest, walk to the well, look into the chest. If something is too quiet, too far or in the wrong color, say so and go once more. Only in the game do you see how it feels.

> I tested it. Put it into my module.

## Where to go from here

Each of these was tried on the files too, and is shown first like all the rest:

- *"Let Marta speak aloud."* All her lines get a voice, at first the plain one of Windows: [Conversations and voices](talk.md).
- *"Give Brannoc a portrait of his own face."* It is painted from the way he looks.
- *"Make it a rainy night in Salt Harbor."* Say *night* with it: *"rain"* alone turned our night into day.
- *"The fisherman has lost his net in Salt Harbor, for 20 gold."* A second quest. The game has nothing that looks like a net, so it looks like a crystal until you ask for a look of its own.
- *"Save this as a recipe."* The agent lists what was made and keeps the steps you name, with words to change. Run it with another name, and the next harbor is shown before it is made.

## For agents

One sentence may be several calls: the night goes into `mood`, and the named tavern gets a `new_area` of its own. Left inside `rooms`, neither happens. These are the calls behind the steps, as they ran on the files after the module was opened (see [Without a toolset](../../docs/WITHOUT_TOOLSET.md)). Show it all first and ask once.

```python
open_module("Salt Harbor", create=True)
new_area(name="Salt Harbor", tileset="ttr01", width=8, height=8, rooms="a harbor village with water along the south, four houses, a well and a tavern", mood="by night")
new_area(name="The Salt Lantern", inside_of="Salt Harbor > tavern")
make_thing(what="an inn sign", name="The Salt Lantern", area="Salt Harbor", next_to="tavern")
make_person(who="Marta, a stout innkeeper with red hair in a brown dress who serves behind the bar", area="The Salt Lantern")
make_person(who="two old fishermen who sit at a table and drink", area="The Salt Lantern")
write_conversation(name="marta", speaker="Marta", lines=[{"text": "<emote>*wipes a mug*</emote> Come in, out of the <ice>cold</ice>. Stay away from the <warning>well</warning> tonight.", "replies": [
    {"text": "What is wrong with the well?", "replies": [{"text": "<whisper>Somebody stands there who drowned last winter.</whisper>"}]},
    {"text": "Good night."}]}])
make_quest(what="Marta has lost her ring in Salt Harbor, for 150 gold")
screen_text(area="The Salt Lantern", what="when somebody comes in: 'Salt, smoke and wet wool.' in pale blue at the top of the screen for 6 seconds")
make_music(what="a slow sea song with a fiddle and a harp", area="The Salt Lantern")
make_person(who="Old Brannoc, a ghost of a drowned sailor", area="Salt Harbor", next_to="Well")
set_properties("Salt Harbor > old_brannoc", {"Tag": "BRANNOC"})
place(area="Salt Harbor", things=[{"kind": "trigger", "what": "Ghost at the well", "next_to": "Well", "size": [8, 8], "tag": "T_GHOST"}])
make_script(name="au_brannoc", code='''void main()
{
    object oWho = GetEnteringObject();
    if (!GetIsPC(oWho) || GetLocalInt(OBJECT_SELF, "SAID")) return;
    SetLocalInt(OBJECT_SELF, "SAID", 1);
    object oGhost = GetObjectByTag("BRANNOC");
    AssignCommand(oGhost, SetFacingPoint(GetPosition(oWho)));
    AssignCommand(oGhost, ActionSpeakString("You took my place at her fire."));
}
''')
set_properties("Salt Harbor > T_GHOST", {"OnEnter": "au_brannoc"})
```

Then one question for all of it, and after the yes `make_it(1, user_said="their words")`. `preview` takes the name of an area that exists: with a name that does not, it may make a thing of that name, which then joins the wish.
