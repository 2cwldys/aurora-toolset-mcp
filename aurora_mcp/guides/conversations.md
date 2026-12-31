# Conversations, journal and factions (tried on the real toolset)
## Conversation
**Quickest:** `write_conversation` takes the whole talk at once, with conditions, actions, their parameters, animations and journal entries, and
compares it after saving. Write and compile its scripts first (`make_script`). Then `set_properties` on the creature: {"Conversation": "NAME"}.

**One sentence more:** `make_person(who="Lene says 'Listen!'")` puts it before her greeting. A quest, a shop or a script in her talk stays. "The children" as `speaker` are all who are called Child.

**One line of a talk that is there:** a line is called by its way from the top. "1" is what they say first, "1.2" the second answer to it, "1.2.1" what they say then. `inspect_module` shows the talk.
`set_properties("conversation > smith > 1.2", {"Text": "No.", "Appears When": "has_ring"})` sets what stands in its tabs: Text, Speaker, Appears When and Its Values ("nGold = 5"), Action and Action
Values, Animation, Sound, Quest and Quest Entry, Delay, Comments. What one does with a line goes the same way: `{"Add": "Then farewell."}` a new one below it, "Add Before" and "Add After" beside it,
`{"Move": "up"}`, "down" or below another line, "1.1", `{"Copy To": "2.1"}` with all below it, `{"Leads To": "1.1"}`: it goes on there, as "Paste As Link" does, and `{"Remove": true}`.
The answer names the way of what is new. The ways of the lines after it can be others then, so do one step after the other. "conversation > smith" alone is the whole talk: `{"Add": "Halt!"}` one more line
at the top, Normal End and Aborted, Prevent Zoom, `{"Copy To": "New Name"}`, `{"Remove": true}`.

**To a translator or a proofreader:** `inspect_module("inn.dlg as text in German")` writes the whole talk into a file and says where it lies. Give the user that path. When the words in it are changed,
`set_properties("conversation > inn", {"Read In": "talks/inn German.txt"})` takes it in: only what is other then, and new lines with new numbers. Without "in German" it is the talk as it was written.

**One sentence over a sign, a chest, a locked door or somebody:** `set_properties("Hall > SIGN", {"Popup Text": "The mill is closed."})`. It makes the small talk and hangs in what begins it. A click on a placeable begins a talk
only with a script on its OnUsed, so "Conversation" does the same. "" takes it off again.

**Names that the game fills in**, each exactly so: `<FirstName>`, `<LastName>`, `<FullName>`, `<race>`, `<class>`, `<Deity>`, `<Level>`, `<sir/madam>`, `<lord/lady>`, `<lad/lass>`, `<man/woman>`, `<he/she>`, `<him/her>`, `<his/her>`,
`<brother/sister>`, `<day/night>`, `<quarterday>` (morning, afternoon, evening, night), `<GameTime>`, `<alignment>`. With a capital letter for the beginning of a sentence: `<Sir/Madam>`. All of them stand in stringtokens.2da. Never
make one up: players read `<UNRECOGNIZED TOKEN>` then, and the answer says LOOK.

What follows is by hand in the windows of the toolset, and for the rest.
1. `choose_menu` "conversation editor". The lines are a tree under Root: the NPC speaks first, then player replies, in turn.
2. Add a line: `choose_item` ["Root"] with right_click_command "#1", `type_text`, `press_button` OK. To add under a line, use that
   line's row instead of Root. A player reply without text shows as "Continue", or ends the talk if nothing follows.
   The right-click menu has no readable names: #1 Add, #2 Copy, #3 Cut, #4 Paste, #5 Paste As Link, #6 Bookmark, #8 Save,
   #9 Close, #10 Test, #11 Spell Check.
3. Select a line, then use its tabs: "Text Appears When" takes a conditional script (`int StartingConditional()`), "Actions Taken" a
   normal script (`void main()`). Compile them first, then `set_field` "cbCondition" or "cbActionScript". In both, GetPCSpeaker() is the player and OBJECT_SELF the NPC.
   The other tabs are explained below.
4. NPC lines at one level are tried from top to bottom, and the first whose condition is true is said. Put the line without a
   condition last.
   Lines can't be moved. To put one last: "#3" (Cut) on it, then "#4" (Paste) on Root. Its replies come along.
   Greeting someone differently the second time: the default line gets an Actions Taken script that sets a local int on GetPCSpeaker(),
   and a line above it has a condition that reads it.
5. Save with right_click_command "#8" (Ctrl+S does not work there), type the name (at most 16 characters), Save, then
   `press_button` Done.
6. Attach it: the creature's Properties > Basic > Conversation, `set_field` "cbConversation". A creature that is
   hostile to players doesn't talk. Its OnConversation script must be the standard one, or call BeginConversation().
   Under Current File, keep the end scripts nw_walk_wp of a new conversation: they send the speaker back to its waypoints.
   The condition scripts of all player replies run each time the line above is shown: keep them small.
7. Check: `read_fields` "NAME.dlg", and the creature's Conversation field in the area's .git.

## The tabs beside a line's text
- **Text Appears When / Actions Taken.** Script: `set_field` "cbCondition" / "cbActionScript". "..." browses, Edit opens the script.
  Under it a table of Name and Value gives the script parameters: `set_parameters({"sVar": "MET_MILLER", "nValue": "1"})`, after the
  script is chosen. The script reads them with `GetScriptParam("sVar")`. That is always text: `StringToInt(GetScriptParam("nValue"))`.
  So one script can serve many lines. Saved as ConditionParams (StartingList, RepliesList, EntriesList) and ActionParams
  (EntryList, ReplyList), each with Key and Value.
- **Script Wizard** (the red icon: `press_button` "bConditionWizard" or "bActionWizard") writes a simple script without code.
  Conditions: abilities, class, gender, race, alignment, feats, skills, skill check, item in inventory, local variable, random.
  Actions: give rewards, take from the player, set local variables, perform an action (such as open a store or attack).
  Tick with `set_field`, Next, then one page per tick. On each page fill the boxes, press its Add button ("bCondClass_Add") and check
  the list, then Next. On the last page `set_field` "eDone_ScriptName", then Finish: the script is saved, compiled and attached.
  For anything it doesn't offer, write the script yourself.
- **Other Actions.** "cbAnimation" (what the speaker does, such as Greeting), "cbSound", and the journal: "cbQuest" is the category,
  then "cbQuestEntry" the entry. That needs no script.
- **Comments** are notes for builders. **Current File** is about the whole conversation: scripts for when it ends normally or is
  aborted ("cbEndConvScript", "cbEndConvAbortScript"), and "Stop camera zoom in".
- **Speaker Tag** lets another creature say an NPC line: its tag, which must be near.

## Play what you built
`inspect_module("play: talk to Hulda, 1, 1, open the chest, take all, go to Smugglers Cave")` walks somebody through the saved module, without the game and in less than a second. Names are enough: of
people, things, tags and areas. A number is the answer they give, "say WORDS" does it by whole words of it. The answer tells each line, what every script did, and what they have in the end.

- **Do it after each quest, shop, lock and door**, before you say that it is done: once to its end, and once the wrong way: `"play: with 5 gold, talk to Hulda, 2, buy torch"`, or to the locked chest without its key.
- **WRONG** is what would be wrong in the game, too: a door that leads nowhere, a talk without a first line, a key that nobody can have, no place where players begin. **hidden** names an answer that they don't see, and the condition that says no.
- **came to nothing** in the first line: that step did nothing, for the door is locked, the purse too empty, or somebody is an enemy.
- **NOT DONE** says which step wasn't possible, and what there is instead. "no way leads from ..." means a wall: `area_map` shows it.
- **on the way** names a trigger that they walk over: what hangs there happens, and one that leads them away or begins a talk ends the step.
- Of several with one name it takes the nearest to which a way leads, and names the tags of the others. A name with a comma, or `"in quotes"`, is one name.
- `"play on: 2"` goes on in the same game, also after you changed something. All that they did stays done. The gold with which they begin belongs to the beginning: `"play: with 5 gold, ..."`.
- **`get the silver ring`** takes it wherever it is: from the ground, out of a chest, or from an enemy whom they beat for it. `get all wolf pelt` takes all of a kind.
- **What is in the bag:** `use Little Bell` or `use Fairy Dust on Tom` runs the module's OnActivateItem, `look at Little Bell` reads what stands on it. "can't be used" means that it has no power such as Unique Power Self Only.
- **`at level 5`** at the beginning says how far they are, `with 500 gold` how rich.
- **Who comes along** (`talk to Daughter, say Come with me.`) goes through each door with them, until a line or a script lets them stay.
- **Fight:** `attack NAME`, or `kill all enemies` for those of this area, `kill all wolves` for those of a kind. They win, unless you say `lose to NAME`. Nobody throws dice: what counts is what hangs at it. The scripts at OnAttacked, OnDamaged and OnDeath run, the dead leave
  what is droppable (`loot NAME`), and whoever loses goes through OnPlayerDying, OnPlayerDeath and OnPlayerRespawn. So play a quest that counts the dead to its end, and a death system once: `"play: lose to the wolf"`. How hard a fight is, the levels tell.
- **An enemy waits** until they attack, and doesn't talk. "can't be hurt: Plot is on" is no fault if you want it so.
- **`wait 20 seconds`**, `wait two minutes`: time goes by, and what scripts have put off happens. The last line says when more is to come: a voyage arrives, a door locks itself again. What a module writes into its databases is there while they play, and gone with the game.
- **Commands in the chat:** `say "/roll"` is typed for all to read where nobody waits for an answer and the module has a script at OnPlayerChat. `whisper Psst`, `shout Help` say it so loud. `leave the game` runs OnClientLeave.
- What is sold once is gone. Spells, the use of items and OnUnAcquireItem aren't played. Somebody in our own toolset presses *Play* and walks there themselves.
- **They play while you build?** `prefer("play", "frozen")` stops everybody in their window at once, so nobody runs about or fights while you work. `"calm"` lets it go on: do that when you are done. `"as in the game"`: enemies come at them by themselves.

## Journal
**A whole quest** with its journal, lines, thing and reward: `make_quest` with the user's own words, guide `quests`. What follows is for the journal alone.

**Quickest:** `write_conversation` enters it: a line with "quest": "The Still Mill" and "quest_entry": "1: The miller asks why his mill stands still." makes the quest, with the tag
the_still_mill, and its first entry. "2 end: ..." finishes it. Another talk goes on with the same "quest"; only a number means an entry that is there.
`set_properties("journal > RAT_CELLAR", {"Name": "Rats in the cellar", "XP": 150, "10": "The innkeeper wants the rats gone.", "20 end": "The rats are dead."})`
makes a quest without a talk, or changes the one with this tag. "10": the text of entry 10, "20 end": one that finishes the quest, `{"15": "none"}` takes
an entry away, `{"Remove": "yes"}` the quest. `{"20 move to": "THE_MILL > 35"}` puts entry 20 into another quest, and the lines of conversations that write it go
along. `"THE_MILL"` alone keeps its number or takes a free one, `"35"` alone stays in this quest. `{"10 copy to": "THE_MILL"}` leaves the first one where it is,
`{"Copy To": "Wolves in the barn"}` makes a whole quest like this one. An answer with LOOK names scripts that write into the old quest: read their numbers. Also Tag, Priority (highest, high, medium, low, lowest) and Comments.
Its entries are written by `"quest": "RAT_CELLAR", "quest_entry": 10` in a line of a conversation, without a script. In scripts:
AddJournalQuestEntry("RAT_CELLAR", 10, oPC). Check `read_fields` "module.jrl". By hand: `choose_menu` "journal editor".

## Factions
`set_properties("faction > Wolves", {"Parent": "Hostile", "Commoner": "neutral"})` makes a faction that feels like Hostile, but for the commoners. Later without
Parent: `{"Merchant": 20}` is how both feel about each other, `{"Wolves > Merchant": 20}` only the wolves. From 0 (hostile, up to 10) to 100 (friendly, from 90),
or those words. Also Name and Global Effect. Creatures are put in it with `{"Faction": "Wolves"}`. PC is the players' own: whoever
else is in it is their enemy in the game. A friend is a Commoner, a Merchant or a Defender. In an old module the next save may rewrite many blueprints
in today's format: that is normal, their factions stay the same. Check `read_fields` "repute.fac". By hand: `choose_menu` "faction editor".
`{"Remove": true}` takes one of the module's own away: who is in it belongs to the one it came from, or to another with `{"Remove": "Merchant"}`, and all others keep theirs.
