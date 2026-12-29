<!-- wiki: 📜 | Quests | Who asks for what, the journal, the lines and the reward, from a sentence | Who lives there -->
# Quests
**One call:** `make_quest` with the user's own words. Who asks, for what, where it is, for which reward:
```
make_quest(what="Marta has lost her ring in the Old Crypt, for 200 gold and 300 xp")
```
It writes the journal, gives Marta her lines, makes the ring and hides it in the best chest of the crypt, and hangs up the script that notices when it is found. A player can go through all of it: be asked, say no, find it, be thanked and paid once. It is shown first.
Tell the user what the answer says: where the thing lies, what they say, and each "Tell the user".

- **The areas first,** and whoever has a name: `make_person(who="Marta: a young woman in a blue dress", area="Millbrook")`. "An old hermit", "the goblin chief", "ten wolves" and "her daughter" are made by itself if nobody there is called so. A name alone says too little of who they are.
- **Inside a longer wish** a sentence with "a quest: ..." is heard as one, and the count of the preview tells the call.
- **Look before:** `make_quest(what="which quests are there?")` lists all of the module, who speaks of each, where its thing lies, and what keeps it from ever ending. Nothing is changed.

## What can be asked for
| The user says | It is done when |
|---|---|
| Marta has lost her ring in the Old Crypt; the priest wants the holy book back | it is in their bag. It lies in the best hiding place, far from where players come in. No way leads in yet? Link the areas, then say the quest again |
| Marta has lost her mother's ring at the well in Millbrook; the captain wants his seal back from the smugglers | it is in their bag. It lies in a chest beside that well, or one of the smugglers has it and gives it up when they fall. Are there none? Then they come, as enemies. What is named can be a thing, a building, a bridge or somebody |
| the innkeeper needs ten wolf pelts; five iron ingots from the mine | they have that many. Wolves of that area carry the pelts, else they lie in its chests |
| the captain wants the goblin chief dead; all wolves in the forest dead; 5 goblins | so many are dead, whoever of the party did it. Those of an encounter count, too |
| the priest asks the players to bring a letter to Rolf | Rolf has it. They get it when they say yes |
| the captain asks the players to talk to the hermit | he was spoken to |
| the mayor wants the Sunken Ruins explored | somebody of the party comes into that area |
| Marta asks you to find her daughter in the crypt and bring her home | the daughter came along and stands near Marta |
| the guard asks the players to escort the merchant to Fort Elm | they come into Fort Elm together. The merchant pays there |

## What else can be said
- **The reward:** "for 200 gold", "and 300 xp", "gives a healing potion as a reward". Gold and XP are for each player of the party, a thing is for who speaks. Nothing said: 50 gold and 100 XP for each level of the area, and the answer says so. "For nothing" is nothing.
- **A name:** a quest "The Lost Ring": Marta ... Else it is called after what is asked for. Its tag in the journal comes from the name.
- **Own words:** asks: "Please find my ring!" waits: "No ring yet?" thanks: "Bless you!" later: "Hello again." journal: "Find the ring." journal when done: "I have it." journal at the end: "She is happy." Write the lines yourself if the user wants a certain tone: these are plain.
- **When:** "only after The Lost Ring": this quest starts when the first one is over, so a second and a third follow each other. "Only for level 5".
- **Who has said it before they were asked?** Whoever finds the ring first and then meets Marta is thanked at once.

## Change it
- `make_quest(what="the quest The Lost Ring pays 300 gold")`, "asks: ...", "only after ...". Its name stands in the sentence, all else stays.
- `make_quest(what="remove the quest The Lost Ring")` takes the journal, the lines and the thing away. People stay.
- The very same quest said again is made anew, not twice. So after wolves came into the forest, say it again and they carry the pelts.

## A campaign of several modules
- **On to the next one:** `make_quest(what="the story goes on in the module Storm Coast, after The Dragon")`. Whoever asked for The Dragon asks the players then whether they are ready, and all of them go there together. "Captain Rolf sends the players to the module Storm Coast" says who.
- **In the next one, once:** `make_quest(what="this module goes on after the module Dragon Keep")`. The quests from there come into the journal here, everybody is as far as they were, and new ones can wait for them: "..., only after The Dragon".
- **Progress for good:** `make_quest(what="the quests stay when the server restarts")` keeps how far everybody is in the campaign database of the game. The two above do that by themselves. "campaign Long Winter" in any of them names it: both modules need the same name.
- **No longer:** "the story ends here".
- The game looks for the file `Storm Coast.mod`, so it has to be called exactly so, and it never takes the copy `Storm Coast_agent.mod`: `update_original()` comes before anybody tries the way there. If there is no such file, it says so after some seconds.
- What players carry, their level and their gold go with them anyway. Companions stay behind.
- Quests that were made by hand go along, too, if they stand in the journal when you say it. After a new one say it once more.
- **Who has done what:** a saved game goes on from where it was. Who plays alone and begins the module once more begins its quests once more, too. On a server, or with several players, a character keeps what was done: another name of the campaign begins all anew.

## What it makes
- **Journal** (`module.jrl`): entry 10 somebody asked, 20 it is done, 30 they were thanked, which ends it. More entries by hand: guide `conversations`.
- **Conversations.** Who said nothing or one line gets a talk that begins with the quest, by how far it is, and else says what it said before. Who has a conversation of the user keeps it, and players can also say "Can I help you with anything?". One that comes later gets the quest, too.
- **Two scripts for all quests,** no code of its own for each: `au_quest_if` under "Text Appears When", `au_quest` under "Actions Taken" and at deaths, areas and `OnAcquireItem` of the module. What ran there before still runs first. Their parameters and variables are told at the top of each script, and can be used in own talks:

| Parameter of a line | |
|---|---|
| quest, to | the entry that comes into the journal of the whole party |
| takes, many, gives, gives_many, gold, xp | what goes and comes, and how many of it |
| joins, stays, leaves | who says the line comes along, or goes |
| shows, opens | a map note is seen, a door opens |

- **The thing** is a plain one of the game with its own name. It can't be sold. Its own look: `edit_blueprint`, or `make_thing` with the same name.

**It plays itself.** As soon as a quest is made, somebody walks through all of it without the game: is asked, goes there, finds, fights or brings somebody home, and comes back for the reward. The last line of the answer tells what came of it:

- **"Played from the first word to the last, and it can be done."** The steps stand behind it. Give them to `inspect_module` to read what everybody says.
- **"Played, and so far nobody comes to its end: after ... "** names the step at which it stops, and why. Mostly no way leads there yet: `link_areas` makes one. Then say the quest again. Don't tell the user that it is done before.
- **Nothing of it:** the module has no place where players begin, or the game is too old for its scripts.

**After you changed something**, a door, a talk, a chest, play it once more yourself: `inspect_module("play: talk to Rolf, 1, 1, go to Smugglers Cave, open the chest, take all, go to The Copper Kettle, talk to Rolf, 1")`. The answer says what
each step brought, and "Journal: ... (done)" stands there when it ends. More: guide `conversations`, "Play what you built". One that counts the dead is played, too: `"play: talk to Hulda, 1, 1, go to Smugglers Cave, kill all enemies, go to The Copper Kettle, talk to Hulda, 1"` tells "1 / 3", "2 / 3", and what they get.

## When it goes wrong
- **"It isn't clear who asks for it".** Say it in this order: who, wants what, where.
- **"No area is called ...".** The place in the sentence has to be the title of an area, or the end of it that only one title has ("in the crypt" for Old Crypt). A room or a chest isn't enough: leave it out.
- **"LIES NOWHERE" or "NOBODY COUNTS"** in the list: somebody took the chest or the goblins away. Say the quest again.
- **Nothing is said at a click.** A creature that is hostile to players doesn't talk.
- **A server that runs for weeks:** the ring lies there once, for one party. The game forgets how far somebody is when it is closed, unless they load a saved game or it is kept for good, see above.
