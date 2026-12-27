<!-- study: feature | 📜 | Quests | Say who asks for what, where it is and what they pay. The journal, the lines, the ring and the reward come of one sentence | quests, make_quest | quest_crypt.svg -->
# Quests

*"Marta has lost her ring in the Old Crypt, for 200 gold and 300 xp."* Then Marta asks every player for help, the ring lies in the farthest room of the crypt, the journal knows how far somebody is, and Marta pays when she has it back. Once, and not twice.

<div align="center">
<img src="../../../../docs/images/quest_crypt.svg" alt="The Old Crypt from above: a dotted line leads from the stairs, 1, through three rooms to a coffin in the room farthest away, 2, where the ring lies" width="70%">
</div>

This is a crypt made from the words *"a crypt with four rooms"*. Players come down the stairs at 1. The ring went by itself to 2, the hiding place with the longest way to it.

By hand such a quest is a journal, a conversation with five beginnings, a ring, a chest, and three or four scripts that have to agree about one number. Here it is one sentence, and all of it can be opened and changed in the toolset afterwards.

## Say it like this

| You say | What players do |
|---|---|
| "Marta has lost her ring in the Old Crypt, for 200 gold" | Find it and bring it back |
| "the smith needs five iron ingots from the Old Mine" | Collect so many. They lie in several chests there |
| "the hunter wants ten wolf pelts" | Hunt wolves. Those of the area carry the pelts |
| "the captain wants the goblin chief in the Old Crypt dead" | Fight. Is there no goblin chief yet? Then one is made, as an enemy, in the farthest corner |
| "the priest asks the players to bring a letter to Rolf" | Carry it. They get the letter when they say yes |
| "the captain asks the players to talk to the hermit" | Go and speak with somebody |
| "Marta asks you to find her daughter in the crypt and bring her home" | The daughter comes along, and it is done when she stands near Marta |
| "the guard asks the players to escort the merchant to Fort Elm" | Bring somebody there alive |
| "the mayor wants the Sunken Ruins explored" | Go there |
| "which quests are there?" | Nothing. You get a list of all quests, and of what is missing in them |

<details>
<summary><b>What else can be said in it?</b></summary>

- **The reward:** *"for 200 gold and 300 xp"*, *"gives a healing potion as a reward"*, *"for nothing"*. Gold and experience are for each player of the party, a thing is for whoever speaks. You say nothing about it? Then it fits the level of the area, and the answer tells how much it is.
- **A name:** *a quest "The Lost Ring": Marta ...*
- **What they say:** *asks: "Please find my ring!"*, *waits: "No ring yet?"*, *thanks: "Bless you!"*, *later: "Hello again."*
- **The journal:** *journal: "Marta misses her ring."*, *journal when done: "I have it."*, *journal at the end: "She is happy."*
- **When:** *"only after The Lost Ring"*. Until then nobody speaks of it.
- **For whom:** *"for level 5"* says how much the usual reward is.

</details>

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

1. **First the places,** with a way between them: *"a village called Millbrook"*, *"a crypt with four rooms"*. The far end is only known when a way leads in.
2. **Then whoever has a name:** *"Marta, a young woman in a blue dress, in Millbrook."* An old hermit, ten wolves or a goblin chief are made with the quest.
3. **Say the quest.** Nothing is made yet, you read it first:
   ```
   Quest Marta's Ring (MARTAS_RING): Marta in Millbrook asks for it, for 200 gold and 300 XP for each player of the party.
   It lies in Sarcophagus at 27, 9 in Old Crypt.
   Journal: 10 "Marta in Millbrook has lost a ring and asks for it back. It must be in the Old Crypt."
            20 "Marta's ring is found. Marta in Millbrook is waiting for it." 30 "Marta has the ring back."
   They say: "I have lost my ring in the Old Crypt. I will give you 200 gold for it. Will you find it and bring it back to me?"
   and at the end "You have found my ring! Thank you."
   ```
4. **Change what you don't like:** *"the quest Marta's Ring pays 300 gold, asks: 'My mother's ring! It is gone!'"*
5. **Say yes once,** for the places, the people and the quest together.
6. **Play it.** Click on Marta.

## A story of several quests

Each quest is a sentence, and *"only after"* puts them in a row:

1. *Marta has lost her ring in the Old Crypt, for 100 gold.*
2. *Marta wants the goblin chief in the Old Crypt dead, only after "Marta's Ring".*
3. *Marta asks the players to bring a letter to Captain Rolf in Fort Elm, only after "The Goblin Chief".*

Somebody can have several quests at once. They speak first of the one that is done, then of a new one, then of what they are waiting for.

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
| "No area is called Blue Tower" | A place in the sentence has to be the name of an area | Make the area, or leave the place out |
| "No way leads into Old Crypt yet" | The ring lies somewhere, but not for sure at the far end | Link the areas, then say the same quest again |
| The list says "LIES NOWHERE" | Somebody took the chest away, with the ring in it | Say the quest again |
| "is no enemy of players, so they have to strike first" | A friendly person shall die | Make an enemy of them, or leave it as a hard choice |
| Marta says nothing at a click | She is hostile, or somebody fights beside her | See *"faction"* in her properties |

## Small things

- *"The farmer's cow is lost in the Wolf Forest"* is a quest, too. The cow walks home with the players.
- Things and people of a quest look like what they are called, as far as the game has something like it. Otherwise the answer says what it looks like now.
- The game remembers a quest as long as it runs, and in saved games. A server that starts anew begins anew.
- There is one ring. On a server where several parties play at the same time, the first one that finds it has it.

## For agents

- **One call with the user's own words,** after the areas and whoever has a name:

```python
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

- **No script, no journal entry and no conversation is to be made by hand** for such a quest. What the sentences can't say, such as two endings, is built with `write_conversation`, `set_properties("journal > TAG", ...)` and the two scripts.
- **Tell the user** where the thing lies, what they say, how much it pays, and each line of the answer that begins with "Tell the user".
- `review_area` counts a quest as there when the journal has it and somebody speaks of it.
