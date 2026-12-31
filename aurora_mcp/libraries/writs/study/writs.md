<!-- study: feature | 📯 | Writs | Jobs that somebody hands out again and again: do one, be paid, take it again, and rise in rank | writs, make_writs | writ_rolf.webp -->
# Writs

*"Captain Rolf hands out writs: 10 goblins in the Old Crypt for 200 gold, 5 wolf pelts, see Fort Elm, for levels 1 to 5, three a day."* A **quest** is a story and is told once. A **writ** is for recurring gain: players take it, do it, are paid, and can take it again.

| | A quest | A writ |
|---|---|---|
| How often | Once | Again and again, so many a day if you like |
| What it is for | A story | Something to earn and to rise by |
| The pay | What you say, or what fits the area | What you say, or so much for each level of the player |
| Ranks | None | Newcomer, Proven, Trusted, Champion, each pays a tenth more |
| Say it with | [Quests](../../campaigns/study/quests.md) | This page |

<div align="center">
<img src="../../../../docs/images/writ_rolf.webp" alt="At the left Captain Rolf in chain mail in a hall on the preview page. At the right his conversation as a tree, with the answer Do you have any writs for me and what follows it" width="100%">
</div>

## Say it like this

| You say | It is done when |
|---|---|
| "10 goblins", "kill 10 goblins in the Old Crypt", "the goblin chief" | So many are dead, whoever of the party did it. Those of an encounter count. Does none call them yet? Then an ambush is made that comes back after some minutes |
| "5 wolf pelts", "ten goblin ears" | They have that many. Each wolf carries one, and wolves come back |
| "3 longswords" | They have that many, wherever from |
| "3 silver spoons from the Old Crypt" | They have that many. They lie in chests there, only for whoever has the writ, and again ten minutes after a chest was opened |
| "see the Old Crypt, Fort Elm and the mine" | They were in each of these areas |
| "kill 3 ogres and see Fort Elm" | Both |

<details>
<summary><b>What else can be said in it?</b></summary>

- **The pay:** *"for 200 gold"*, *"and 100 xp"*, *"for nothing"*. Nobody said it? Then it is so much for each level of the player, by how much work it is. Ten goblins are 25 gold and 50 XP for each level.
- **A prize:** *"with a rare ring"* comes on top, *"for a rare ring"* is all there is, *"one time in five a rare ring"* makes it luck.
- **Levels:** *"for levels 1 to 5"*, *"for level 8 and up"*. Others don't hear of it.
- **How many:** *"three a day"*, *"2 every 12 hours"*, *"no limit"*. Hours are those of the game. Usual are 3 in 24 hours.
- **Ranks:** 0, 3, 10 and 25 writs done for that person. *"For Trusted: the bugbear chief"* is only told to who has come so far. Own names: *"Ranks: Recruit, Scout, Captain"*.
- **After a quest:** *"after The Lost Ring"*, with the name that it has in the journal.
- **Nothing to carry:** *"Captain Rolf hands out writs without items: ..."*. *"Captain Rolf hands out writs with items"* brings the papers and the book back.
- **A name, a greeting, another word:** *"'Rats!': 8 rats for 40 gold"*, *says: "Looking for work?"*, *"Hilda offers bounties: ..."*

</details>

## How it goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_writ_tall.svg">
  <img src="../../../../docs/images/flow_writ.svg" alt="Players take a writ and hear what it is and what it pays, do it while a line over their head counts, are paid by level and rank, and rise to more work and better pay, again and again" width="100%">
</picture>

*"Do you have any writs for me?"* stands in the talk beside all that was there before. From there players hear what a writ is about and what it pays **them**, take it, ask how far they are, give it up, hand it in, and hear how long they still have to wait. In between a line over their head counts: *"4 / 10 goblins"*. The journal has it as long as they have the writ.

## A paper for each writ, and a book for all of them

<div align="center">
<img src="../../../../docs/images/toolset_writ_paper.webp" alt="Somebody plays a tavern in our toolset. Their bag is open and has a Book of Writs and two writs. One is looked at: kill three goblins in Gull Harbor, whom to go to, what it pays, and so far 0 of 3 goblins" width="49%">
<img src="../../../../docs/images/toolset_writ_book.webp" alt="The same tavern with the Book of Writs open: the text of one writ with how far it is, and two answers, I go on with it and I give it up" width="49%">
</div>

| What they carry | What it does |
|---|---|
| **A paper for each writ** | Says what is to be done, whom to go to, what it pays and how far they are. It is gone when the writ is handed in or given up |
| **The Book of Writs**, with the first one | Used anywhere it lists all of their writs, from whomever they are. One click shows how far a writ is, another gives it up, after one question |

Nobody can drop, sell or steal them. **Nothing hangs on them, either:** a paper that is lost comes again with the next goblin or when the player comes back, and a writ counts and pays without it.

**Try it without the game:** press *Play* in [our toolset](../../../study/toolset.md), take a writ, and open *Bag*. *Look* shows the paper, *Use* opens the book.

## Step by step

1. **First the places,** and a way between them where they need one: *"Fort Elm, a guards' hall"*, *"an Old Crypt with four rooms"*.
2. **Then whoever has a name:** *"Captain Rolf, a guard captain in chain mail, in Fort Elm"*. *"A guard captain"* without a name is made by itself.
3. **Say the writs** in one sentence. Nothing is made yet: you read what comes of it first.
4. **Read each line that begins with "Nobody said".** There a number was chosen for you.
5. **Say yes once.**
6. **Change what you don't like:** *"the writ Wolf Pelts is for levels 3 to 6"*, *"the writ Goblins of the Old Crypt pays 300 gold"*, *"the ranks of Captain Rolf are called: Rat, Fox"*. *"Remove the writ Wolf Pelts"* takes it away again. The beginning of a name is enough, *"the writ Goblins"*, if only one writ begins like that. If two do, you are asked **"Which one?"** with both names: say the whole one.

**In the toolset** all numbers stand in the variables of the module, told at the top of the script `au_writ_inc`: gold, XP, levels, how many a day. Whoever runs the server changes them there, without a script. **On a server** how far everybody is, their rank and their waiting are kept in a campaign database over a restart.

## When it goes wrong

| It says | What helps |
|---|---|
| "It isn't clear who hands them out" | Say the name first: *"Captain Rolf hands out writs: ..."* |
| "Nobody in this module or the game is called ..." | See who there is with `find_blueprints`, or say *"bring 5 ..."* for a thing |
| "none of them come again, so it can be done once" | They were placed by hand, and the dead stay dead. Ask for an ambush: *"goblins, comes back after 10 minutes"* |
| "NOBODY IS CALLED SO ANY MORE" | Whoever handed them out was taken away or has another name. Say all of it again |
| They come too seldom or too often | That is the ambush: *"goblins come back after 3 minutes"* |
| Players get rich too fast | *"one a day"*, or less pay. Three writs a day at level 5 are up to 375 gold in 48 minutes of play |

## For agents

The areas first, and whoever has a name:

```python
make_person(who="Captain Rolf: a guard captain in chain mail", area="Fort Elm")
link_areas("Fort Elm", "Old Crypt")
make_writs(what="Captain Rolf hands out writs: 10 goblins in the Old Crypt for 200 gold, 5 wolf pelts, see Fort Elm, for levels 1 to 5, three a day")
```

- **Hand over the user's own words.** It is shown first, and made after their yes.
- **Tell them** levels, pay, how many a day, and each line that begins with "Nobody said".
- **Look before:** `make_writs(what="which writs are there?")` lists them and says of each what keeps it from being done, or from being done twice.
- **Change:** `make_writs(what="the writ Goblins of the Old Crypt pays 300 gold")`. The very same sentence said again is made anew, not twice. Take away: `make_writs(what="remove the writ Wolf Pelts")`. "the writ Goblins" does it too, if only one writ begins so; else the answer asks which one: then give the whole name.
- A story told once is `make_quest`, see [Quests](../../campaigns/study/quests.md).
- **Writs that were made before there were papers** get them with `make_writs(what="Captain Rolf hands out writs with items")`. His name is the one of whoever hands them out.
- **Play it for the user:** `inspect_module(name="play: talk to Rolf; 1; 1; say I will do it.; use the Book of Writs; 1")`.
