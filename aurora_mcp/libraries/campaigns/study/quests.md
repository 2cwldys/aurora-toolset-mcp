<!-- study: feature | 📜 | Quests | Say who asks for what, where it is and what they pay. The journal, the lines, the ring and the reward come of one sentence | quests, make_quest | quest_village.webp -->
# Quests

*"Marta has lost her ring in the Old Crypt, for 200 gold and 300 xp."* Then Marta asks every player for help, the ring lies in the farthest room of the crypt, the journal knows how far somebody is, and Marta pays when she has it back. Once, and not twice.

<div align="center">
<img src="../../../../docs/images/quest_village.webp" alt="A village green: a young woman in a blue dress, a chest, a bench and a well with a rope" width="90%">
</div>

This is Marta in Millbrook. The chest is there because of another sentence, *"Marta has lost her locket at the well"*: it was put by the well, with the locket in it.

<div align="center">
<img src="../../../../docs/images/quest_ring.webp" alt="A crypt chamber with rows of stone coffins and a dark sarcophagus. At the wall stand three men with swords and a small goblin" width="90%">
</div>

And this is the far end of the Old Crypt, where the first ring lies in one of the stone coffins. It went by itself to the hiding place with the longest way to it. The goblin chief and the three pirates at the wall came with later sentences: they are the ones who have to die in them.

By hand such a quest is a journal, a conversation with five beginnings, a ring, a chest, and three or four scripts that have to agree about one number. Here it is one sentence, and all of it can be opened and changed in the toolset afterwards.

## Say it like this

| You say | What players do |
|---|---|
| "Marta has lost her ring in the Old Crypt, for 200 gold" | Find it and bring it back |
| "Marta has lost her mother's ring at the well, for 150 gold" | Find it: it lies in a chest beside the well |
| "Marta wants her husband's amulet back from the bandits, 300 gold" | Take it from them. If there are no bandits yet, three come |
| "the smith needs five iron ingots from the Old Mine" | Collect so many. They lie in several chests there |
| "the hunter wants ten wolf pelts" | Hunt wolves. Those of the area carry the pelts |
| "the captain wants the goblin chief in the Old Crypt dead" | Fight. Is there no goblin chief yet? Then one is made, as an enemy, in the farthest corner |
| "the mayor asks to clear the Old Crypt of its skeletons, for 200 gold" | Fight all of them. An ambush that waits there counts, too |
| "the priest asks the players to bring a letter to Rolf" | Carry it. They get the letter when they say yes |
| "the captain asks the players to talk to the hermit" | Go and speak with somebody |
| "Marta asks you to find her daughter in the Old Crypt and bring her home" | The daughter comes along, and it is done when she stands near Marta |
| "the guard asks the players to escort the merchant to Fort Elm" | Bring somebody there alive |
| "the mayor wants the Sunken Ruins explored" | Go there |
| "the story goes on in the module Storm Coast, after The Dragon" | Travel on to the next module, all together |
| "which quests are there?" | Nothing. You get a list of all quests, and of what is missing in them |

<details>
<summary><b>What else can be said in it?</b></summary>

- **The reward:** *"for 200 gold and 300 xp"*, *"gives a healing potion as a reward"*, *"for nothing"*. A potion or a scroll is no stronger than the level's usual gold would buy, so name it if you want a certain one. Gold and experience are for each player of the party, a thing is for whoever speaks. You say nothing about it? Then it fits the level of the area, and the answer tells how much it is.
- **A name:** *a quest "The Lost Ring": Marta ...*
- **What they say:** *asks: "Please find my ring!"*, *waits: "No ring yet?"*, *thanks: "Bless you!"*, *later: "Hello again."*
- **The journal:** *journal: "Marta misses her ring."*, *journal when done: "I have it."*, *journal at the end: "She is happy."*
- **When:** *"only after The Lost Ring"*. Until then nobody speaks of it.
- **For whom:** *"for level 5"* says how much the usual reward is.

</details>

**It can also stand in a whole wish**, without the word *quest*: *"Whoever wants to learn here has to bring Hedda the broken blade from the cellar. The blade lies in a chest behind the barrels."* She believes it when she sees it. As long as the blade isn't in the player's pack, the answer *"Here it is"* isn't offered.

**The end of a name is enough.** *"In the crypt"* means your area *Old Crypt*, if no other area ends in *crypt*. With two crypts, say which one.

A job that can be done again and again is no quest: that is a [writ](../../writs/study/writs.md).

## How it goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_quest_tall.svg">
  <img src="../../../../docs/images/flow_quest.svg" alt="Marta asks for her ring. After a yes it stands in the journal, and once the ring is found the journal tells that, too. Then Marta thanks and pays once. After a no she asks again the next time, and whoever found the ring before she asked is thanked at once" width="100%">
</picture>

- **The whole party has the same quest.** One finds the ring, and the journals of all say so.
- **Who says no can come back.** Who has forgotten what to do asks: *"What was I to do?"*
- **It doesn't matter in which order.** Somebody finds the ring before Marta has said a word? Then she is glad, and pays.
- **The ring can't be sold,** and it is gone from the bag when Marta has it.

## Step by step

1. **First the places,** with a way between them: *"a village called Millbrook with two houses"*, then *"a crypt with four rooms"* behind the door of one of them. Where the lost thing is best hidden is only known when a way leads in.
2. **Then whoever has a name:** *"Marta, a young woman in a blue dress, in Millbrook."* An old hermit, ten wolves or a goblin chief are made with the quest.
3. **Say the quest.** Nothing is made yet, you read it first:
   ```
   Quest Marta's Ring (MARTAS_RING): Marta in Millbrook asks for it, for 200 gold and 300 XP for each player of the party.
   It lies in Sarcophagus at 53, 41 in Old Crypt.
   Journal: 10 "Marta in Millbrook has lost a ring and asks for it back. It must be in the Old Crypt."
            20 "Marta's ring is found. Marta in Millbrook is waiting for it." 30 "Marta has the ring back."
   They say: "I have lost my ring in the Old Crypt. I will give you 200 gold for it. Will you find it and bring it back to me?"
   and at the end "You have found my ring! Thank you."
   ```
4. **Change what you don't like:** *"the quest Marta's Ring pays 300 gold, asks: 'My mother's ring! It is gone!'"*
5. **Say yes once,** for the places, the people and the quest together.
6. **It has been played already.** As soon as a quest is made, somebody walks through all of it: hears Marta out, goes to the crypt, opens the sarcophagus, comes back and is paid. That takes about a second and needs no game. The last line of the answer tells what came of it:
   ```
   Played from the first word to the last, and it can be done. To see it:
   inspect_module("play: in Millbrook, talk to Marta, say I will do it., go to Old Crypt, get Marta's Ring, go to Millbrook, talk to Marta, say I have it.").
   ```
   If something is missing you read where it stops and why: *after "go to Old Crypt" no way leads there from here*.
7. **Play it yourself.** Press [Play](../../../study/toolset.md#play-it-while-it-is-still-being-built) in our own toolset, or start the game, and click on Marta.

## A story of several quests

Each quest is a sentence, and *"only after"* puts them in a row:

1. *Marta has lost her ring in the Old Crypt, for 100 gold.*
2. *Marta wants the goblin chief in the Old Crypt dead, only after "Marta's Ring".*
3. *Marta asks the players to bring a letter to Captain Rolf in Fort Elm, only after "The Goblin Chief".*

Somebody can have several quests at once. They speak first of the one that is done, then of a new one, then of what they are waiting for.

## A campaign of several modules

A long story becomes easier in parts. Each part is a module, and the game takes the players from one to the next.

1. **In the first module:** *"The story goes on in the module Storm Coast, after The Dragon."* When the dragon is dead and the players come back, whoever asked for it says: *"The way to Storm Coast is open. Are you ready to go?"* At *"Let us go."* the picture goes dark, and all players begin in Storm Coast.
2. **In the second module, once:** *"This module goes on after the module Dragon Keep."* The journal has the old quests, too, and everybody is as far in them as they were.
3. **Then new quests can wait for old ones:** *"Captain Rolf wants the pirates dead, only after The Dragon."* Whoever starts with the second module and never fought the dragon isn't asked.

Quests that you wrote in the journal by hand go along, too. After you added one, say the sentence once more.

Levels, gold and what players carry go with them, as always in this game. How far they are in each quest is kept in a campaign database, which is a file of the game itself. It works for a server, too: *"The quests stay when the server restarts."*

The file of the next module has to be called exactly as you said it: `Storm Coast.mod`, in the folder `modules`. If it isn't there, the game says so after some seconds, and nobody stays in the dark.

You can play it as often as you like. Who plays alone and begins a module once more begins its quests once more, too, and a saved game goes on from where it was. On a server each character keeps what was done.

## In the toolset

- **Journal editor:** each quest is a category with the entries 10, 20 and 30. Write more between them if you like.
- **The conversation:** `au_quest_if` stands under *Text Appears When* and `au_quest` under *Actions Taken*, with their values beside them. You can use both in lines of your own. What each value means stands at the top of the script.
- **Somebody has a conversation of yours?** It stays, with one more answer for players: *"Can I help you with anything?"*
- **Take it away again:** *"remove the quest Marta's Ring"*. The journal, the lines and the ring go. The people stay.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "Nobody is called Berta" | A name alone says nothing about how she looks | *"Berta, a stout innkeeper in blue"* first, then the quest |
| "It isn't clear who asks for it" | The sentence has nobody who wants something | Who, what, where: *"the hunter wants ten wolf pelts"* |
| "No area is called 'Blue Tower'" | A place in the sentence has to be an area: its name, or the end of it that no other area has | Make the area, say the whole name, or leave the place out |
| "No module is called 'Dragon Keep'" | The module that came before has to lie in the game's folder `modules` | Put it there, or say the whole path |
| "Played, and so far nobody comes to its end" | Behind it stand the step and the reason. Mostly there is no way to the place yet | Mend what it names, then say the same quest again: it is played anew |
| "No way leads into Old Crypt yet" | The ring lies somewhere, but not for sure at the far end | Link the areas, then say the same quest again |
| The list says "LIES NOWHERE" | Somebody took the chest away, with the ring in it | Say the quest again |
| "is no enemy of players, so they have to strike first" | A friendly person shall die | Make an enemy of them, or leave it as a hard choice |
| Marta says nothing at a click | She is hostile, or somebody fights beside her | See *"faction"* in her properties |

## Small things

- *"The farmer's cow is lost in the Wolf Forest"* is a quest, too. The cow walks home with the players.
- Things and people of a quest look like what they are called, as far as the game has something like it. Otherwise the answer says what it looks like now.
- The game remembers a quest as long as it runs, and in saved games. A server that starts anew begins anew, unless you say *"the quests stay when the server restarts"*.
- There is one ring. On a server where several parties play at the same time, the first one that finds it has it.

## For agents

- **One call with the user's own words,** after the areas and whoever has a name:

```python
new_area(name="Old Crypt", tileset="tdc01", width=6, height=5, rooms="a crypt with four rooms", inside_of="Millbrook > NormalDoor at 27.7, 46")  # behind a door of the village
make_person(who="Marta: a young woman in a blue dress", area="Millbrook")
make_quest(what="Marta has lost her ring in the Old Crypt, for 200 gold and 300 xp")
```

- **In better words than ours.** Lines and journal can be said in the same call. If the user wants a certain tone, write them:

```python
make_quest(what="a quest \"The Lost Ring\": Marta has lost her ring in the Old Crypt, for 200 gold. asks: \"Please, my mother's ring!\" thanks: \"Bless you!\" journal: \"Marta misses her mother's ring.\"")
```

- **Change, list, remove** with the same tool:

```python
make_quest(what="the quest The Lost Ring pays 300 gold")
make_quest(what="which quests are there?")
make_quest(what="remove the quest The Lost Ring")
```

- **A campaign:** the first call in the module that ends, the second in the one that follows. The first answer names the second call:

```python
make_quest(what="the story goes on in the module Storm Coast, after The Dragon")
make_quest(what="this module goes on after the module Dragon Keep")
```

- **No script, no journal entry and no conversation is to be made by hand** for such a quest. What the sentences can't say, such as two endings, is built with `write_conversation`, `set_properties("journal > TAG", ...)` and the two scripts.
- **The last line of the answer is a proof, not a guess.** "Played from the first word to the last" may be told to the user as it is. "Nobody comes to its end" means that you aren't finished: mend it and say the quest again. After a later change to a door, a talk or a chest, play the steps once more with `inspect_module`.
- **Tell the user** where the thing lies, what they say, how much it pays, and each line of the answer that begins with "Tell the user".
- `review_area` counts a quest as there when the journal has it and somebody speaks of it.
