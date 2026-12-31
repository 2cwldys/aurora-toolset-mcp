<!-- wiki: 📯 | Writs | Jobs that somebody hands out again and again, with ranks and pay by the level | Who lives there -->
# Writs
A writ is a job for recurring gain: players take it, do it, are paid, and can take it again. A story that is told once is a quest: `make_quest`, guide `quests`.
**One call:** `make_writs` with the user's own words. Who hands them out, what has to be done, for which levels and which pay:
```
make_writs(what="Captain Rolf hands out writs: 10 goblins in the Old Crypt for 200 gold, 5 wolf pelts, see Fort Elm, for levels 1 to 5, three a day")
```
It gives Rolf the talk, writes each writ into the journal, calls whoever has to be killed so that they come again and again, and hangs up the script that counts. It is shown first.
Tell the user what the answer says: levels, pay, how many a day, and each line that begins with "Nobody said", for there a number was chosen.

- **The areas first,** and whoever has a name: `make_person(who="Captain Rolf: a guard in chainmail", area="Millbrook")`. "A guard captain" is made by itself.
- **Inside a longer wish** "a guard captain who hands out writs: ..." is heard as one, and the count of the preview tells the call.
- **Look before:** `make_writs(what="which writs are there?")` lists them, and says of each what keeps it from being done, or from being done twice.

## What can be asked for
| The user says | It is done when |
|---|---|
| 10 goblins; kill 10 goblins in the Old Crypt; the goblin chief | so many are dead, whoever of the party did it. Those of an encounter count. Does none call them yet? Then an ambush is made that comes back after 5 or 10 minutes |
| 5 wolf pelts; ten goblin ears | they have that many. Each wolf carries one, and wolves come back |
| 3 longswords | they have that many, wherever from: a thing that the game has counts by its tag |
| 3 silver spoons from the Old Crypt | they have that many. Spoons lie in chests there, only for whoever has the writ, and again ten minutes after a chest was opened |
| see the Old Crypt, Fort Elm and the mine | they were in each of these areas |
| kill 3 ogres and see Fort Elm | both |

"Goblin jobs" and "10 goblins" need no verb. Two jobs with a comma between them are two writs, "kill ... and see ..." is one.

## What else can be said
- **The pay:** "for 200 gold", "and 100 xp", "for nothing". Nobody said it? Then it is so much **for each level of the player**, by how much work it is: ten goblins are 25 gold and 50 XP for each level, half of what a quest pays.
- **A prize:** "with a rare ring" comes on top of gold and XP, "for a rare ring" is all there is. "One time in five a rare ring" makes it a matter of luck. A rarity of the module (guide `rarities`) gives one of three finds of that kind that fit the level, any other thing is the one of that name.
- **Levels:** "for levels 1 to 5", "for level 8 and up", for one writ or in a place of its own for all before it. Others don't hear of it. Nobody said it? Then it is what fits who fights there.
- **How many:** "three a day", "2 every 12 hours", "no limit". Hours are those of the game: two minutes each, unless the module says otherwise. Usual: 3 in 24 hours.
- **Ranks:** they go by writs done for that person: Newcomer, Proven after 3, Trusted after 10, Champion after 25. Each one pays a tenth more. "For Trusted: the bugbear chief" is only told to who has come so far, and brings something uncommon or better one time in five. Own names: "Ranks: Recruit, Scout, Captain".
- **After a quest:** "after The Lost Ring", with the name that it has in the journal.
- **Without things to carry:** "Captain Rolf hands out writs without items: ..." gives players no paper and no book, for all writs of the module. "Captain Rolf hands out writs with items" brings both back.
- **A name:** `"Rats!": 8 rats for 40 gold`. **A greeting:** `says: "Looking for work?"`. **Another word:** "Hilda offers bounties: ..."

## Change it
- `make_writs(what="the writ Goblins pays 300 gold")`, "the writ Goblins is for levels 3 to 6". Its name stands in the sentence, all else stays.
- `make_writs(what="Captain Rolf hands out writs: 4 trolls")` adds one to those that are there. The very same said again is made anew, not twice.
- "The ranks of Captain Rolf are called: Rat, Fox", "Captain Rolf hands out writs, five a day" change what holds for all of his.
- "Remove the writ Goblins", "Captain Rolf hands out no more writs". Who came for it stays: `make_encounter(area, "remove it")` takes them away.

## What players see
"Do you have any writs for me?" stands in each beginning of the talk, beside all that stood there before. From there they hear what a writ is about and what it pays **them**, take it, ask how far they are, give it up, hand it in, hear how many hours they still have to wait, and what they are to Rolf. In between a line over their head counts: "4 / 10 goblins". The journal has it as long as they have the writ.
**What they carry:** each writ is a paper with what is to be done, who pays, how much, and how far they are; it is gone when the writ is handed in or given up. With the first one they get a **Book of Writs**: used anywhere it lists all of theirs, from whomever they are, and each can be given up there after one question. Neither can be dropped, sold or stolen. A paper that is lost comes again with the next thing that counts or when they come back into the game, and a writ counts and pays without it.

## What it makes
- **Two scripts for all writs:** `au_writ_if` under "Text Appears When", `au_writ` under "Actions Taken", at deaths, areas, chests, and at `OnAcquireItem`, `OnActivateItem` and `OnClientEnter` of the module. What ran there before still runs first. `au_writ_inc` is what both share.
- **All numbers stand in the variables of the module,** told at the top of `au_writ_inc`: `AU_WRIT_GOBLINS_GOLD`, `AU_WRITER_ROLF_MANY` ... Whoever has the server changes them there, without a script.
- **A paper for each writ** (`AU_WRIT_GOBLINS_PAPER` names its blueprint), the book `au_writ_book` and its conversation of the same name. That one is written anew each time that writs are made or changed. Writs of an older module get theirs with the next `make_writs`, "Captain Rolf hands out writs with items" is enough.
- **Kept for good:** on a server how far everybody is, their rank and their waiting stay in the campaign database `AU_WRIT_KEPT` over a restart. Who plays alone has it in the saved game.

## When it goes wrong
- **"It isn't clear who hands them out".** Say the name first: "Captain Rolf hands out writs: ...".
- **"Nobody in this module or the game is called ...".** `find_blueprints` shows who there is, `make_monster` makes somebody new. If it is a thing and nobody, say "bring 5 ...".
- **"none of them come again, so it can be done once"** in the list: they were placed by hand, and the dead stay dead. `make_encounter(area, "goblins, comes back after 10 minutes")`, then say the writ again.
- **"NOBODY IS CALLED SO ANY MORE":** whoever handed them out was taken away or has another name. Say all of it again with the new one.
- **A player's bag is full:** then the paper waits until there is room, and never lies on the ground.
- **They come too seldom or too often:** that is the ambush. `make_encounter(area, "goblins come back after 3 minutes")`.
- **Players get rich too fast:** "one a day", or less pay. Three writs a day at level 5 are up to 375 gold in 48 minutes of play.
