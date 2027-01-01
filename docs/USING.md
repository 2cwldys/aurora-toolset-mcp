# Using it

Close the toolset, then ask Claude for what you want in your own words. Start with a throwaway module. For example:

1. `Open my module "test" in the Aurora toolset and tell me what is in it.`
2. `Make a small 8x8 rural area with a pond and a house, and a cottage interior behind its door.`
3. `Put a goblin warlord by the pond: level 9, handaxe and shield. Goblins should ambush players on the way.`
4. `Lock a chest with low random treasure near him, DC 20.`
5. `Give the guard a conversation that greets players differently the second time.`

**No module yet?** Say what you want, without naming one, and you get a new module: `I want a dining hall in a castle, with a king and his servants.` It is complete, with the
toolset's standard scripts and factions, and it is called after your words. A module that is there is never written over.

**Name only what matters to you.** Which tileset, how large, where players start: what you leave open is chosen to fit your words. "Forest Cave" becomes a cave, and "Village Inn" an inn
with a taproom, a kitchen and guest rooms.

## While it works
- You keep your mouse, keyboard and focus. The agent has its own blue cursor inside the toolset.
- You can watch, cover the toolset with other windows, minimize it, or play. The work goes on.
- Don't click in the toolset at the same time. Your click counts there, and gets in its way.
- The toolset closes when Claude closes, and not before. The agent saves after each finished step, and
  the server saves by itself every two minutes between steps. Both save the agent's copy, never your own module.

## Change your mind while it works
Just say so in the chat: Claude reads it before its next step and adjusts, as long as it is about the same module. If your program
can't pass on messages in between, use `local_agent\tell.cmd`: type a line there and Claude gets it with its next answer.
In [our own toolset](../aurora_mcp/study/toolset.md#say-it-to-your-agent-from-here) a line for that is always there, below the picture, for Claude, the local agent or both.

The toolset, and the area or editor you are in, stay open between requests. Ask if you want it closed.

## Fast mode
Say it in your request: "use fast mode", "quickly", "on autopilot". Nothing has to be switched on.

<img src="images/fastmode.gif" alt="One run in fast mode with a clock: a new area, a hill, a pond, woods and a road, seven buildings, a magic sword, a script, a conversation, a captain, and people and lamps, all in 43 seconds" width="100%">

- It is for that one request. Afterwards the normal pace is back; it also ends by itself after three minutes without a step.
- Scripts are pasted in one go: 300 lines take 5 seconds with compiling and saving, where typing them took 17. Your own clipboard isn't used.
- Pauses go down to what the toolset itself needs, and the agent works without pictures unless something looks wrong.
- What you left open, the agent decides, and tells you at the end.
- Saving, checks, talking to it in between and Ctrl+Alt+End stay the same. It still asks before anything is deleted or overwritten.

Take the normal pace when you want to watch closely and catch what you don't like.

## Claude and your local model together
Have you installed [the local agent](LOCAL_AGENT.md)? Then Claude can let its model do small jobs, which costs you no credits.
It is off until you want it: "let the local model help". That holds for this talk. "Always let the local model help" keeps it on.

- **Claude does the bigger part meanwhile.** *"Make a tavern with its innkeeper and what she says. Let the local model fill it with guests."*
- **Everything a helper makes is only shown,** in the same preview as the rest. Claude looks at it first, and you say yes once, to all of it.
- **It keeps to its task and its area.** It can't save, delete, open a window or ask you anything.
- **You see how far it is** under Claude's step. "Status of the helper?" tells it at any time, "stop the helper" ends it.
- **Ideas:** "ask the local model for five ideas for the smugglers' cave", "what could go wrong in this quest?", "ten names for dwarven smiths". Several roles think one after the other, and you get the best three,
  or a list of names. What never belongs into [your world](#your-world-stays-one-world) is left out.
- **Never beside a game:** it needs your graphics card. If you start one, the helper stops at once.

It is a smaller model, so Claude keeps the plan, the main people and the scripts.

## Mobile mode
Say "I'm away from the PC", "I'm on my phone" or "mobile mode". It lasts until you say "I'm back".

- **After each change that was saved you get a picture** of what is new, with one line of text. In fast mode there is one at the end.
- **No page opens on your PC** meanwhile. The pictures are taken by a browser without a window.
- **Questions are short,** so that yes or no is enough, and the work goes on without waiting where it can.
- **"Show me" gives you a page for the phone.** Turn the thing with a finger, by day and by night, play its movements, or walk through an area. A house begins with a look into the room where the people are; its other rooms and the view from above are one tap away. The last three previews stay there to compare.
- **Each thing on it has a number.** Press Numbers to see them. Tap one to see what it is, and say in the chat: "make #3 bigger".
- **Set your own tags there.** Press "Tag something", then tap what you mean: a throne, a left hand, a spot on the floor. The page says what it is, and you can write a few words on it. The flag stays on its thing
  while you turn it. Remove takes it away. The numbers are the same for your agent, in the next previews, and at your PC when you are back.
- **How your agent gets them:** with Claude the page keeps them in its own store in your account, and Claude reads them before it goes on. Else press "Copy for the chat" and paste the line.
- **With Claude** the page is a private artifact in your own account. Claude puts it up and keeps it up to date. It holds pictures, names, and where things stand in them: no model and no texture of the game leaves your PC.
- **Local agents** send nothing anywhere. They write into their window where the pictures are: in `workspace\phone`.

## The orange frame
While the agent is in control, the toolset's windows have an orange frame. It goes away when you press Ctrl+Alt+End and when the agent's
session ends. It is only a sign: clicks go through it.

## See it before it is made
Whatever is new is shown to you first, without your asking. Your browser opens a page with it. Your module, your haks and the toolset aren't touched.

> Make me a dining hall with the king and his loyal servants.

The hall appears on the page after a few seconds, then the king, his clothes, his servants and what they say. **All of a wish is one preview, and one question at the end:** shall I make it like that?
Say yes, or what should be different. Then only that changes, and you are asked again. "Forget it" drops all of it.
A wish of many sentences works too: [a long wish, made whole](../aurora_mcp/study/long_wish.md) says what happens to it and where to look afterwards.

<img src="images/preview.jpg" alt="The preview page with a tiefling and with a planned village" width="100%">

- **What it can show:** somebody or something from a sentence, a model from Blender, new clothes or colors for somebody who is there, a changed tileset, a whole area with its
  ground, roads, buildings and people. And everything that the game or your module has already: "show me the troll and the ogre side by side".
- **What is made at once:** up to three things that the game has ("a barrel next to the well"), settings of what is there, and repairs of what you said yes to. In fast mode everything is.
- **It looks as in the game:** its textures, shiny metal, glow, fire, the light of the area, and all movements. Only what a script does is missing.
- **Change it:** write what should be different on the page or in the chat. The new version appears in the same page, and the older ones stay in the corner to compare.
- **Make it:** press the button or say so. Nothing is made before that. The agent then makes what you saw, in its copy of your module (`NAME_agent.mod`), and the page says in which file it is.
  If the toolset refuses a step, the agent does that one another way or leaves it out, and tells you.
  Your own module changes only after you tested the copy and agreed to that as well.
- **Tag it:** point at what you mean, see below.
- **What somebody wears** stands around them, each thing with its picture and its name. Click on one, and the page shows it alone and says what it does.
- **Watch:** leave the page open, and it shows what the agent builds, see below.
- **An area** is planned by the rules of its tileset. What is not possible is left out, and the agent says why. When it is built, the toolset deals the trees and stones
  on empty ground anew; ground, roads, buildings and everything placed are as you saw them.
- **Everything at hand:** the button at the top left opens a list of all that your module has, see below.
- **Keys:** / opens that list, the arrows go on in it, 1 to 4 for the light, G tags, F follows, T turns it, P puts a person beside it, W shows its shape, B compares with how it was, R goes back, space pauses.

The page doesn't open while a game or a film fills the screen: the agent then tells you its address. Say "don't open the browser" to always have only the address, or "no preview page"
to have no page and no question at all: then everything is made at once. That is kept in `settings.txt`, beside `setup.cmd`, where you can change it, too. In fast mode the agent doesn't wait for your yes either.

**"Only my own click counts as a yes":** say that once, or write `yes: button` into `settings.txt`. From then on nothing in your module changes without a button that you press yourself, on the page or in the question that your
program shows you, also not in fast mode. What the agent says that you said doesn't count any more. It can switch this on for you, and never off: only you do that, in the file.
One click makes it once. For work by hand, which can't be shown first, one click is for one wish. Claude's programs don't tell where a wish ends: there it counts for five minutes at most, and for one minute in which nothing happens.

### Speak instead of typing
Press the microphone beside the box, say what you want, and press it once more. What you said stands in the box as text. You read it, change it, and send it yourself: nothing is ever sent by itself. That works
while your agent is still building, just as typing does.

- **Where:** on the preview page, in our own toolset beside the wish and beside each question that is answered in words, and in the window of the local agent.
- **It asks you once whether you want that,** in a small card beside the microphone. *Not now* is kept, and later a press on the microphone asks again: [Hex](https://github.com/anomalyco/hex) (MIT) writes down what you say, on your computer. It is 35 MB, and its own setup opens, because Hex goes into Windows. Right after that it fetches its
  speech model, 731 MB for English.
- **It listens only between your two presses.** Then the button is red, moves with your voice and counts the seconds. Esc forgets what you said. The recording is deleted as soon as it is written down.
- **Without the button:** while Hex is open, its own key works in every box of every program, also in a terminal where you talk to Claude or to the local agent.
- **You don't want it?** *No, take the microphone away.* The switch **Voice input** at the top of the preview page brings it back, or `voice input: ask` in `settings.txt`.
- **You want Hex gone from your computer?** Press the right mouse button on the microphone, or choose *File > Options > Voice input > Remove Hex* in our own toolset. The uninstaller of Hex opens. What it has gathered stays unless you set the tick.

More, with pictures: [Speak instead of typing](../aurora_mcp/study/speak.md).

### Image help: see some pictures first
You want a sword *"like the one of an old king who fell in the snow"*? Before it is built, a painter on your own computer can paint three pictures of it. You take the one that comes closest, and your agent builds after it.

- **It is your choice.** It is off at first. The page asks once in a talk, in a small card beside the preview: *Yes, paint some*, *Not now*, *Don't ask again*. It never lies over what you look at.
- **You said no, and now you want it?** The switch **Image help** stays at the top of the page. Or say "turn image help on". Or write `image help: on` into `settings.txt`, beside `setup.cmd`.
- **None of them is right?** Press *Paint others*, or say what should be different.
- **It knows this world:** how dwarves forge and elves build, and what stone and light fit the place where it shall stand. "Like the chest there" gives the painter that chest to go by.
- **In fast mode** nobody asks. If it is on, one picture is painted and taken.

It needs a graphics card with 4 GB or more, and gets the painter once after your yes. Your words and the pictures stay on your computer. More in [The local agent](LOCAL_AGENT.md#image-help-pictures-before-models).

### Tags: "make my 2nd tag darker"
Press **Tag** and click a wall, a chair, a monster's arm or a spot on the ground. A flag with a number stays there, and you can write a few words on it.

<img src="images/tags.jpg" alt="A hall on the preview page with four numbered flags: on the floor, on a bench, on a banner and on a wall" width="100%">

Then say what you want, in the chat or on the page:

| You say | What happens |
|---|---|
| "Put a statue at my 3rd tag" | It stands exactly there. On a tabletop it stands on the table |
| "A guard next to tag 1, looking at tag 2" | The guard stands beside what you tagged, and looks there |
| "Make tag 2 darker" | The agent knows that you mean the left horn of the troll |
| "Do what my tags say" | It reads what you wrote on each flag |

For each flag the agent gets what it stands on, in which room, where that is in meters, and a picture. The flags stay when you look at the next version, and move with what they are on.

### What you asked for, ticked off

If the agent tells the program your words, the preview has a list of all that you asked for: a tick for what was found in the files, and for the rest what is missing or not as you said. "31 of 33, 93 %" stands
beside it. What nobody can check counts as not there, and "scary" is for your own eyes. **Leave out** crosses something out that you don't want any more. On the phone the list is the same; there your agent hears
it with your next message, and until then you can take it back.

### Everything in your module, one click away
**Everything** at the top left, or the key **/**, opens a list of all that the open module has: areas, people and creatures, items and things, conversations, quests, scripts, shops,
encounters, your own spells, races, classes, feats, tables and sounds, and the previews that wait for your yes. Click one and the page shows it. That asks no agent and costs nothing, and it works while the agent builds something else.

- **The newest stands first.** Below it comes what is placed somewhere, then what lies only in the palette. Each says where it stands or who wears it, and "Not made yet" marks what was only shown so far.
  A preview that was shown anew, or made since, stands under "Earlier previews".
- **Search** finds names, places and file names, in all tabs at once; press a tab to see only its own. The arrows go to the next one, also when you look at the picture.
- **What is read has a page of text.** A conversation is a tree with who speaks, what a line asks for and what it does. A script shows where it hangs, a quest who writes each entry, a shop its
  wares and prices, an encounter who comes. The small words with a gold border lead there.
  A line of a conversation that has a sound plays it with the round button beside it. Nothing can be changed on the page: say to your agent what should be different.
- **You stay where you are.** If something is built meanwhile, one line says "New in Harbor: 3 people", with a button to look. After a reload, or the next day, the list is there again.
- **Small pictures** come one after the other while nothing else is in work, and never while a game runs or a film fills the screen. A game that isn't noticed can be named in `limits.ini`.
- **On the phone** the page has the same list with its small pictures. Conversations, quests, scripts, shops and encounters are read there with one tap: "Go on" opens what comes after an answer. Lines that
  your computer has spoken can be heard there, too; sounds of the game stay at your PC. For all else a tap
  shows a larger picture and tells you what to say in the chat, for the page has no way back to your PC. Or press "Ask to see it" on as many as you like: your agent reads that with your next message, or you copy it for the chat. That is only a
  wish to look, never a yes to make something. Up to twelve sounds can be heard there, six
  seconds of each: those that were made here, that are yours, or that are free. Those of the game stay at your PC. At its top stands how old it is, and the bar at the bottom jumps to the preview, to what was built and to the list.

It shows the module as it was saved last, not what is still open in the toolset.

### Watch it being built
Leave the page open while the agent works. Whenever something was saved, it shows the area as it is now, without a reload. The badge says "Live from `hall_agent.mod`".

<img src="images/live.gif" alt="The preview page: a nobleman and two guards appear in a king's dining hall, each in a light, and the camera turns towards them" width="100%">

- **What is new stands in a light** for a few seconds, and one line names it: "New: King Aldric, 2 × House Guard". So you see at once what moved, changed or is gone, too.
- **The camera goes along.** It looks for a side from which no wall is in the way. As soon as you turn the view yourself, it stays where you leave it, and a button "Show me" takes you to
  whatever is new. **Follow** or F switches it on again.
- **A preview that waits for your yes stays.** The page then only says that the agent goes on building, with a button to look.
- **A preview of a change** in an area that is there marks what it would add in the same way.

Want to watch from the beginning? Say "show me the village while you build". The page never opens by itself only because something was built.

## Change it yourself
Some things are quicker done than said. `toolset.cmd` opens a toolset of our own: your module as a tree, its areas in 3D, and all settings of whatever you click on. Change them, take them back, let it check the module, and hand it over to the game. It needs no agent and no other toolset.
You place and move things with the mouse, paint the ground, write conversations, scripts and quests, and say in your own words what is not there yet. With *Play* below the picture you walk around in your module and talk to its people while it is still being built. More, with pictures: [A toolset of our own](../aurora_mcp/study/toolset.md).

## Your world stays one world
Say once what counts for all of it, in your own words:

> It's a cold northern kingdom. Guards wear black and silver. Villagers are halflings. Dark oak, black iron and deep red banners. Always dusk and fog, warm candle light inside. No elves.

The agent keeps that as the **palette** of this module. From then on:

- **What you leave open comes from there.** "A village" gets snow, "a guard" his black and silver, "a chest" dark oak with black iron, a tavern its warm light. The answer says what was taken from it.
- **What you say yourself always counts more.** "A guard in red" is red.
- **What never belongs there is noticed.** An elf in a wish makes the agent ask, or think again.
- **A place can have its own rules:** "in the harbor, guards wear blue".
- **It is still there next week**, for Claude and for the local agent, and it belongs to this one module only.

A new sentence about the same thing takes the place of the old one: "guards wear gold now". "Forget the guards" takes it away, "what do you know about my world?" shows all of it.
It is a plain text file that you may change by hand: `workspace\worlds\NAME.txt`.
What is built already stays as it is.

## It remembers your module
Come back next week and say "go on with the harbor". The agent knows what you wished, what was made for it, and what you decided, also when you had Claude the last time and the local agent now.

- **"Where were we?"** tells the newest, and what is still open: people who say nothing, doors that lead nowhere yet.
- **"What did we do about the cellar?"** finds it, however long ago.
- **"The cellar comes later"**, "no, never at night": what you decide is kept in your words, until you say "forget the cellar".

You need not ask for any of it: what is made writes itself down. What was only shown doesn't.
It is a text file for each module, `workspace\projects\NAME.md`. It never leaves your computer, and you may read, change or delete it. Your own notes in it stay, and the agent finds them, too.

## Spells, races and classes of your own
Say it in a sentence, and look at it before it is made:

- **A spell:** "a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground", "like Fireball, but purple and with thunder". It gets its light, sound, icon, text, script and scroll.
- **A race:** "a race of frost dwarves, +2 constitution, -2 charisma, resistant to cold, bluish skin". It has the bodies of the race it is like.
- **A class:** "a storm knight: a class like a fighter with lightning powers, d10, only lawful". You see all levels, and whether it is stronger than the game's own.
- **A feat:** "Fire Breath: a feat, once per day a cone of fire, 4d6 fire damage".
- **Somebody who has it:** "a frost dwarf storm knight, level 8, who knows Ice Burst".

Your players need the hak and the .tlk with the texts; a release packs both. Try new rules in the game before they do.

## House rules in plain words
"Arrows stack to 500." "Potions weigh nothing, and a longsword costs 10 gold." "Wizards have a d6." "Half of the experience up to level 10." "Goblins walk faster." What the game does already, you change
by saying it, and you need not know in which table it stands.

You see what it was and what it will be, with a picture of the thing, before anything is written. After your yes it goes into a hak of your own, and is read back and compared. Several wishes in one
sentence need one yes. "What have I changed so far?" lists it all, and "arrows back to how they were" takes one thing back. "What can I change?" has an example for each.

Some wishes no table can grant, such as more damage for Fireball or larger ogres: then you hear why, and what does it instead.

## Hills, roads and empty floors
You can ask for ground in plain words: "raise a hill there", "make the ground even", "lead a road up to it", "a pond by the mill".
The agent first works out whether the tileset has tiles for it, and says so if not.

The toolset strews rocks, bushes and rubble over new ground, and they can't be deleted. Ask for "an empty floor", and the agent swaps each tile for
its plainest look. By hand: without a brush, Shift+right-click a tile until it is bare. Or click the same terrain on the same spot again and again.

## An area that got too small
You worked on an area for days, and now it needs more room? Say so: `Make Millbrook larger, 4 more tiles in the west and 2 in the north`, or `Millbrook needs room for a harbor in the east`.

<img src="images/larger.jpg" alt="The same village and streams twice. Before: 12 x 12 tiles. After: 18 x 18 tiles, where an orange line marks the old ground, and roads, streams, a lake, cliffs and woods lead on from it to the new border" width="100%">

- **Everything stays as it was:** each tile with its lights, creatures, things, doors, triggers with their outlines, encounters, shops, sounds and waypoints, name, music, weather, scripts and links.
- **The new ground fits:** hills run out, roads and streams lead on to the new border, a lake or a wood ends after a bit.
- **It moves along:** new ground in the west or south moves the old one. The agent says by how much, and names each script with a fixed position, for those don't move by themselves.
- **Smaller works, too.** What would lie outside is named first, and only goes if you say so.
- **32 x 32 tiles** is the most that the toolset allows. For more, a second area with a way between them is the answer.

**Where players begin:** `Players start in Millbrook at the well, looking south.`

## Caves, castles and houses from a sentence
Say what it is and what it should feel like: "a crypt with five tombs, one large, evil and dark, with green fog". Or name a door that is there: "what is behind the
mill's door?", "the level below the mine". The agent plans rooms, passages, doors, stairs, light, fog, music and sounds, builds it, and links the doors.

<img src="images/caves.jpg" alt="Six insides as a player sees them: an old mine with a lake, a crypt in red light, a tavern, a bridge over a chasm in the Underdark, a slope up to a ledge there, and the hall of a castle" width="100%">

- **Rooms:** "six chambers, one large, two tiny ones", "a kitchen, a library, three guest rooms, a jail", "in a row", "a maze", "stairs down in the north".
- **In them:** "a lake with a bridge", "a chasm", "lava", "tracks for mine carts", in the Underdark "two ledges".
- **Mood:** "torchlight", "pitch black", "cozy", "purple mist", "glowing mushrooms", "haunted", "wind", "silent", or "like" and the name of an area that you know.
- **Another one:** ask for "plan 2" or "another plan". The same words give the same plan again.
- **See it first:** ask to see it before it is made, also as a player: "show me the cave from its entrance". The same works for areas you have.
- **Light in one room:** "a red glow in room 3". The agent tells you the number of each room.
- **Which room, in your words:** "two ogres in the last chamber", "a prisoner in each cell", "an oak chest against the wall of the second room", "a guard who patrols from the first hall to the last".
  "A torch in every chamber but the first" and "a rat in each of the last two chambers" work, too. "Four guards in the kitchen and the last chamber" are two in each, and "patrols the whole keep" leads through all rooms. The first is the one that you reach first on foot. "The largest", "the northern one", "the kitchen" and "room 3" work, too. The answer says which one it was.

What it doesn't understand it says, and also if there is no space for a room. If it can't lead a way to every room, it doesn't build that plan.

## Rooms with their furniture
Every new inside comes furnished. The name of the place is enough: "make a castle dining hall", "a village school", "the inside of a bakery". A plain floor you get with the word "empty".

<img src="images/rooms.jpg" alt="Six furnished rooms as a player sees them: a royal dining hall with set tables and two thrones, a tavern with a bar and round tables, an evil temple with a purple carpet up to the altar, a treasure vault full of chests, a classroom with benches before the desk, and a goblin camp around a fire in a cave" width="100%">

- **More for a room you have:** "a gong in the corner", "two statues beside the throne", "four stools at the bar", "a rug before the fire", "candles on the tables".
- **Another room out of it:** "make the storage room a poor bedroom". Plain furniture goes. What has a script, a conversation or something in it stays.
- **A style:** royal, rich, plain, poor, holy, dark, dwarven, elven, drow or goblin. Without one, a room keeps the style it has.
- **Leave something out:** "no rugs", "without statues".
- **A throne** takes the place of the chair at the head of the table. "Another throne" stands beside it.
- **See it first:** "show me the hall with two more statues". You see it as somebody who comes in.

## Tilesets
Ask which tilesets there are, what one can do, or to see its buildings. The agent reads all of it from the game's files and your haks, in seconds.
Tell it what the place should feel like, and it chooses by look and by what the area needs.

It also knows what single tiles show, so you can ask for "a loose grove with boulders", "mushrooms in the damp corner" or "no two tiles alike beside each other".
Before a larger area it can draw the plan for you: ask to see it first. After building, ask it to look over the area, and what it would improve.
Its remarks come from comparing your area with the original campaigns. They are suggestions: what is right for your story, you decide.

There are three ways to something new:
- **Change a tileset:** "add my tower to the rural tileset", "make its grass look like autumn", "take the chessboard out of the palette".
- **Base a new one on it:** the same, with a name of its own beside the old one.
- **Make one from nothing,** with the tile maker.

Buildings you made with the tile maker take on the roofs, walls and wood of the tileset they join. Say so if one should keep its own look.
Changes go into a hak of your own, and the agent adds it to the module. Your areas stay as they are. Whoever plays the module needs that hak.

## Buildings in cliffs, castles and walls
Ask for "a lodge in the cliff side", "a cave with a wooden gate", "a guard house in the castle wall", "a gatehouse in the city wall" or "a boathouse at the shore".
The agent measures the place in the tileset, models the building around it, cuts the rock away where it is open, and checks that people reach the door.
What it makes is a new building of that tileset. You find it in the palette, and it fits wherever the tileset has the same kind of place.
Ask for the picture from above: green is where people can walk.

## Haks and 2da tables
A change to the game's own numbers can be said as it is: "arrows stack to 500", "wizards have a d6". [What can be said](../aurora_mcp/libraries/recipes/study/tweaks.md).

Ask what is in a hak, what is broken in it, why two haks don't work together, or what a table, a column or a row means. The agent can change rows and add new
ones: it starts from the table your module uses now, and puts the result into a hak of your own. It can also join the tables of several haks, so that the
rows of all of them count. It never changes a hak that someone else made.

## The store: how other modules do it
"Put Chapter1 into the store. How does it open a door with a lever?" The agent reads other modules, haks, .erf exports, tables and texts without opening them, finds things by words, and
follows them: the door, its script, the variable, and where else that is set. It keeps an index in `workspace/store`, not the files, and only reads them. "Clear the store" empties it at any time.

"Take the Old Mill from Chapter1 over into my module, and put two guards at its door." It brings the area with its people, scripts, conversations and things. You see it first, and read whose module
it is, what would come, and what stays behind, such as a door into another area. It comes after your yes. Names that your module has already get new ones, and everything that speaks of them follows.
Factions become those of your module, and the agent says what your haks lack. Take the same area again, and you hear that it is there already, and are asked whether you want a second one. The other
module is only read.
**What others made is theirs:** for the work of somebody else you are asked once, also in fast mode and without previews, and you ask its maker before you publish a module with it. Each part keeps a
note of where it came from, and `make_release` lists them. Your own modules and what you put into the store yourself need no yes.
"Put my tavern into the store" keeps an area of yours at hand for the next module. "Export the Old Mill as mill.erf" makes a file of it for others.

## Text in color, and on the screen
- **In color:** every text that players read can have colors, written in words: [words in color](../aurora_mcp/study/colors.md).
- **On the screen:** "when they open the chest: 'Empty...'" appears for a moment and goes: [texts on the screen](../aurora_mcp/libraries/messages/study/screen_texts.md).
- **A cutscene:** "when they enter for the first time: the camera circles the altar, then it looks at the priest, who says 'You are too late.'" plays as in a film: [cutscenes](../aurora_mcp/libraries/cutscenes/study/cutscenes.md).

## People from a sentence
Say who it is, and where: "a red skinned tiefling blackguard in black armor with a purplish red glowing axe, next to the well".

<img src="images/persons.jpg" alt="Six people in the toolset, each above the one sentence that made them: a red skinned tiefling blackguard with a purplish red glowing axe, an old innkeeper in a brown dress, a dwarf guard with a red beard, a drow wizard whose staff has a glowing blue crystal, a green half-orc with a flaming greataxe, and a goblin with a red glowing dagger" width="100%">

- **Who:** the races of the game, and drow, wood elves, duergar, tieflings, aasimar, genasi, half-dragons, vampires and more. Man, woman or child, old or young, stout.
- **What they do:** a trade such as guard, smith, innkeeper, priest, pirate, witch or king, or a class with its level. It brings clothes, weapons, skills and spells.
- **How they look:** skin, hair, beard, horns, scars, an eyepatch, a hood.
- **Tails, wings and horns in their own colors:** "a red skinned tiefling with a long forked tail with a black tip and ram horns". Later: "give the guard a spiked tail". Ten tails, six kinds of wings, six kinds of horns.
- **What you leave out,** the agent chooses to fit, also portrait and voice. It tells you what it chose, and which of your words it could not use.
- **A portrait of their own face:** "an old smith with a portrait of his own", or later "paint portraits of everybody in the Royal Hall". They show hair, clothes, armor and crown as they really are, and you see them before you say yes.
  "Closer", "without helmet" and "on dark red" work, too, or a picture of your own.
- **Monsters, too:** "an orc shaman with a purple glowing staff", "three wolves around the campfire".
- **Several in one sentence:** "the king and his four loyal servants", "a bandit chief and five of his men", "an old couple", "a family of four", "a choir of four", "six guards, two of them with crossbows". Everybody you name stands there.
  Also with what they do: "the king and queen sit on their thrones while servants bring wine". Without a number, "servants" are three. A list with one of them in each line works, too.
- **Or as a story:** "The king sits on his throne. Two guards stand at the door. The guards wear red cloaks. A cook works in the kitchen. She is old and grumpy." Each sentence goes to those it is about,
  and "a jester dances before him", "two guards stand behind them" work, too.
- **Who belongs to somebody stays with them:** "a merchant with her daughter", "a hunter and his dog", "a knight and his squire" stand side by side, unless you say another place.
- **A crowd is many people:** "twelve villagers" are men and women, young and old, each with a face, a voice and clothes of their own. What you say holds for all of them:
  "six women", "four old dwarves with red beards", "six guests in red robes". Who works in armor or an apron looks alike and still has a face of their own.
- **Change somebody:** "give Old Marta long red hair and a blue dress", "the guards in red cloaks", "the king should wear a blue robe". Those who stand there are meant, and "a guard in a red cloak" is one more. Everybody who was placed from her changes, too. Only those you changed by hand stay as they are.

### Where things and people stand
"At 40, 30", "next to the well", "facing the gate", "a table and four chairs around it". Nobody is put onto something else: they get the nearest free spot.
Small things stand where they belong: "a golden goblet next to the king" is on the table before him, and "a candle on the altar" on the altar. Several stand side by side.
What stands there already can be moved, turned and sized: "turn the bench to the well", "make the statue twice as large", "lift the candle onto the table".
Things can also lean or lie: "a toppled statue", "two barrels on their side", "crooked gravestones".

## Clothes and colors
Say who it is, which colors, and what it wears: "a half-orc barbarian of level 4, green skin, black hair, dark red studded leather, a greataxe". The agent sets
all of it in the toolset's own window, and compares it with the saved file. It works the same for someone who already stands in an area.

<img src="images/people.jpg" alt="Five people in the toolset, each with the words that made them: a red skinned Blackguard in black armor with gold trim, a ranger in green leather, a Paladin in blue full plate with silver trim, a drow wizard in a purple robe, a half-orc barbarian in dark red leather" width="100%">

- **Clothes:** any item of the palette, with a color before it or after "with": "black full plate with gold trim". Colored ones become items of your module.
- **Plain clothes,** in any colors: "a brown vest over a cream shirt and dark green trousers", "a long gray coat over a white shirt", "a leather apron", "a burgundy doublet with gold sleeves", "rags".
  They are put together from the game's own pieces, so nobody needs a hak for them. A woman gets a dress, unless you say trousers, a shirt, a vest, a coat or an apron.
- **Six dyes:** armor, helmets and cloaks have two leathers, two cloths and two metals. One color is enough for all of it. "Trim" is the second of each.
- **Armor of an own shape:** "spiked black plate with a red skull on the chest", "only new shoulders: layered bronze, a lion's head on the left". You can dye it in the toolset like the game's own.
- **A whole set:** "the Frostguard set: heavy ice blue plate with runes, for a paladin" makes suit, helmet, weapon, shield, cloak, boots, gauntlets, belt and ring. Then: "a knight in the full Frostguard set".
- **Only a change:** "dye the captain's armor dark red", "the Watch Cloak in dark green", "no helmet", "a torch in the left hand". Cut and magic stay.
- **Classes:** "Wizard 5" or "Fighter 6, Blackguard 4". The levels bring hit points, feats, skills and spells. For a prestige class the agent adds what it asks for.
- **Weapons** in a color that the game has are chosen there: steel, gold, copper. For any other look see [Weapons and shields](#weapons-and-shields).
- **Cloaks:** "a red hooded cloak", "a black cloak with a dragon on it". The palette of the game has only magic ones, so yours becomes an item without magic.
  The toolset never draws cloaks on people. The game does.
- **Good to know:** colors and clothes only show on people. A goblin or a wolf is one whole model: for another color the agent makes a repainted copy.

### Weapons and shields
Say how it looks, and give it to somebody or put it into an area: "a black battleaxe with gold trim and a purplish red glow". It takes no Blender.
The shape is one of the game's. Picture, glow, icon and blueprint are made from your words, and the pictures go into your own hak.

<img src="images/weapons.jpg" alt="Eight weapons and shields with their inventory icons, each above the sentence that made it, and below them a man in the toolset who holds six of them: glowing, with runes, with lightning, in flames, with stars" width="100%">

- **Made of:** any material or color: "black steel", "gold", "bone", "blue ice", "rusty", "oak".
- **Parts:** "with a red blade", "with gold trim", "with a black leather grip", "with a ruby in the pommel".
- **Runes:** "with silver runes", "with glowing blue runes".
- **Light:** a glow in any color, flames, lightning, frost, sparks or stars. These take a color, too: "green flames". A glowing gem or glowing runes shine alone.
- **Shape:** "jagged", "ornate", "single-bladed", "huge", "slim" choose among the shapes of the game.
- **Later:** "make Doomcleaver glow green", "red instead of black", "no glow". That works for each weapon of your module, and it keeps its effects.
  Whoever carries, sells or keeps one has the new one at once. A name you gave stays. One that came by itself follows the look.
- **Good to know:** the game shows a glow around weapons, but not around shields: there the shield itself shines.

### The color charts
Say a color in words, or its number from here: "skin 102", "metal 1 number 58". A hak can bring other colors: the agent then reads those.

**Skin**

<img src="images/colors_skin.png" alt="The game's 176 skin colors with their numbers" width="100%">

**Hair**

<img src="images/colors_hair.png" alt="The game's 176 hair colors with their numbers" width="100%">

**Cloth, leather and tattoos**

<img src="images/colors_cloth.png" alt="The game's 176 colors for cloth, leather and tattoos with their numbers" width="100%">

**Metal 1**

<img src="images/colors_metal1.png" alt="The game's 176 colors for the first metal with their numbers" width="100%">

**Metal 2**

<img src="images/colors_metal2.png" alt="The game's 176 colors for the second metal with their numbers" width="100%">

## Things from a sentence
Describe a thing and say where it goes: "a mossy oak chest with iron bands, next to the well". The agent makes it without Blender, puts it into a hak of your
own, `my_things`, and into the palette under Custom.
Say the shape, what it is made of, a pattern, a color, the size, or what is written on it: "a gravestone that says 'Here lies Bob'", "a torch with blue flames",
"a red and white striped tent, 4 m wide". Chests open, levers move, and fire gives light by itself.
Say "make it taller" or "with gold instead" to change it. Every place where it stands shows the new one.
Name several things at once: that is much quicker, since the module opens again only once. "Four chairs around the table" and "a dozen barrels" work, too.
The agent answers with a picture and names the words it could not use. Whoever plays the module needs that hak.

## Areas for a level
Ask "how hard is the old mine?", and the agent measures it: the fights, what lies in the chests, the traps and the locks, by the game's own tables and scripts.
- **A level:** "make this fit for a level 10 party of four", or "for one player of level 3". Without a level it takes the one that the monsters there are for.
- **Loot:** "better loot, for level 5, the chest at the back is the best one, fill it again after 20 minutes". Chests draw from three lists of the game's own things, none too dear for the level. You find
  them in the toolset: right click on the area, Properties, Variables. The best ones lie by the chief, if there is one. Not all sixty coffins shall have something? "Only in the ten best places".
- **Traps:** "three traps in the corridor and one on the chest, no gas". They lie where people have to pass, and a party of that level survives them.
- **Monsters:** goblins that came with the same wish get levels until their fight is fair, or somebody stronger of their kind takes the place. Those who stood there before stay, until you say "also the goblins".
- **In one go:** "a cave with three chests, four goblins and traps for level 5" is one preview and one yes.
- **What you made yourself** is named before you say yes, with what would become of it. "Leave the altar as it is" or "don't touch the traps" spares it.

The numbers say what is likely. Whether it is fun, you see when you play it.

## How large, how full, and how far it leads
Ask before you build, and again when it stands. A question changes nothing.
- **Before:** "how large should a crypt for level 5 be?", "what belongs in a village?". The answer is what the game's own campaigns have: tiles, rooms, fights, containers, traps, people. It is what is usual, and no rule.
- **A whole module:** "how many areas do I need for levels 1 to 5?" tells it level by level.
- **When it stands:** "is the old crypt too empty?" lays it beside others of its kind and names what it lacks.
- **How far it leads:** "is my module enough for levels 1 to 5?", "how far do two players get?". Every area in its order, what each fight is worth, and the level at the end. If it isn't enough, the answer names what would do: a higher
  XP Scale, quests that give experience, or more fights. You choose.

## Ambushes and waves
Say who lies in wait. The rest is worked out from your area: the spot where everybody has to pass, places from which nobody sees them coming, who of the game's creatures comes, and how hard the fight will be.

<div align="center">
<img src="images/ambush_map.svg" alt="A mine from above: the party walks along a dotted line from the way in to the mouth of the second chamber, where the ambush begins. Four goblins and two archers wait in the dark corners behind it" width="70%">
</div>

- **Who and where:** "four goblins ambush the party at the bridge, two archers behind the rocks". Without a place it is where the way through the area is narrowest.
- **All in one sentence:** "a mine with three chambers, a chest in the last one, four goblins ambush the party in the second one" makes the mine and the ambush.
- **Waves:** "three waves of undead, 20 seconds between them, then a boss", or later "and when all are dead a troll comes".
- **What calls them:** "when somebody opens the chest, two ghosts appear", "when the guard dies", "when they raise the alarm". The chest still does what it did before.
- **Nests:** "a spider every ten seconds until the nest is destroyed, never more than five at once".
- **When and how often:** "only at night", "when it rains", "comes back after ten minutes". Without that it happens once.
- **How hard:** "for level 5", "for two players of level 3". Later "make it harder", "without the archers" or "move it to the gate" change the one that is there.
- **What you see before your yes:** the preview shows them pale where they would appear, also behind rocks and walls, with the words when they come. Those of encounters that you drew yourself, too.
- **What you drew yourself** is in the list when you ask "which ambushes are there?", and stays as it is.

It is made of encounters, triggers and waypoints, as you would draw them, so you can move and change them in the toolset. How hard a fight really is, you find out when you play it.
[Ambushes and waves](../aurora_mcp/libraries/encounters/study/ambushes.md) shows all of it, step by step.

## Patrols, and notes on the map
"Show me who walks where in the Old Crypt." Each guard's way is drawn over the ground in a color of its own, with a light that walks along it, and what is wrong is red. The list beside the page has a tab for it, with every area in which somebody walks.

- **Give somebody a way:** "a guard who patrols from the inn to the smithy and the well", "the cook patrols between the table and the door", "a guard who patrols the village" for a way past all houses.
- **"Why doesn't the guard walk?"** The game says nothing if one flag is numbered wrong, or if no script lets him go. Here you get the reason, and what puts it right. It is looked for in every area that is looked over, also in modules that somebody else made.
- **Notes on the map:** "a note on the map at the door of the inn that says 'The Gilded Oak'". It says exactly what you wrote. "A hidden note 'Secret vault' in the last chamber" comes to light when a script or a conversation shows it.
- **All ways out:** "put notes on the map at all ways out" names each door after the area behind it.

[Patrols and the map](../aurora_mcp/libraries/waypoints/study/patrols.md) shows all of it, step by step.

## Rare finds
Say how many, and for which level. Each gets a name that nothing else has, a story, magic that belongs together, and a color that says how rare it is.

> Five rare finds for level 8

- **One of them exactly:** "a legendary longsword called Winterbrand, of frost, for level 12".
- **In chests, now and then:** "the chests in the Old Crypt hand out three rare finds", "one in ten", "again after 30 minutes".
- **In a shop:** "Hilda sells an epic ring".
- **Never too strong:** the magic is raised step by step, up to what a thing for that level may be worth.
- **Your own rarities:** "the rarities are Worn, Fine, Storied and Mythic", "the rarity Legendary is gold, one in 200".
- **Your own words:** story: "It was found twice, and nobody lost it."
- **What is there already:** "Winterbrand is epic", "tag all items of the module for level 8".

[Rare finds](../aurora_mcp/libraries/rarities/study/rarities.md) shows all of it, step by step.

## Quests
Say who asks for what, where it is, and what they pay. That is the whole quest: the journal, the lines, the ring in the farthest room of the crypt, and the reward, once.

> Marta has lost her ring in the Old Crypt, for 200 gold and 300 xp

- **Find and bring back:** "the priest wants the holy book back", "the smith needs five iron ingots from the mine".
- **Fight:** "the captain wants the goblin chief dead", "all wolves in the forest dead". Whoever isn't there yet is made.
- **People:** "bring a letter to Rolf", "find her daughter and bring her home", "escort the merchant to Fort Elm", "talk to the hermit".
- **Your own words:** asks: "Please find my ring!" thanks: "Bless you!" What you leave out is there in plain words.
- **One after the other:** "only after The Lost Ring".
- **A campaign of several modules:** "the story goes on in the module Storm Coast, after The Dragon". The next module knows what was done in this one.
- **Change it:** "the quest The Lost Ring pays 300 gold", "remove the quest The Lost Ring", "which quests are there?".

[Quests](../aurora_mcp/libraries/campaigns/study/quests.md) shows all of it, step by step.

## When a player dies
Say where they wake up, how long that takes, and what it costs. It counts in the whole module.

> When players die, they wake up in the temple, for 10 % of their gold

- **A price:** "100 gold", "half of their gold", "50 xp per level". Nobody loses a level by it, unless you say so.
- **A wait:** "after 30 seconds", "after two minutes".
- **A body:** "players who die leave a body that others can carry to the priest, who raises them for 200 gold". An altar can do that, too.
- **Only with help:** "nobody can respawn by themselves".
- **Change it:** "raising costs 500 gold", "they wake up at the inn", "how is it when a player dies?", "take the death system off".

[When a player dies](../aurora_mcp/libraries/systems/study/dying.md) shows all of it, step by step.

## Ships that sail
Two ports, a ship, and a sentence: a captain takes players across the sea, and they stand on deck on the way.

> A captain takes players from Millbrook to Port Elm for 50 gold. They travel on the Merry Gull

- **Ships of their own:** "players can buy the Merry Gull for 5000 gold". They tell the helmsman where to go, and it is still theirs after a restart.
- **At sea:** "the pirates of the Black Wake attack one voyage in four", "every third voyage goes through a storm".
- **Boarding:** "players can board each other's ships at sea". It is off until you say so.
- **Change it:** "the voyage takes two minutes", "how do the ships sail?", "take the ships away".

[Ships that sail](../aurora_mcp/libraries/seafaring/study/seafaring.md) shows all of it, step by step.
## Persistent worlds
Your module brings along homes for rent, chests that keep what is in them, or ore to gather? Your agent reads its scripts, tells you what each part is for, and sets it up.

> The door of the mill becomes a home for rent, 500 gold, 7 days

- **What is there:** "what does this module have?", "how do I make a home that players can rent?".
- **Set it up:** "put a storage chest beside the innkeeper", "an ore vein beside the pond that gives iron ore, 40 %", "make the area Old Crypt ready".
- **Look it over:** "look over what is set up" finds homes without a sign, ways that lead nowhere, and two chests with one tag.
- **Gigaschatten:** a module that is built with it is known by itself, and each of its parts, too. Thanks to Gigaschatten, the original creator, to Mithreas and to Arelith.

[Persistent worlds](../aurora_mcp/libraries/persistent/study/persistent.md) and [Gigaschatten](../aurora_mcp/libraries/gigaschatten/study/gigaschatten.md) show all of it, step by step. [Inside Gigaschatten](../aurora_mcp/libraries/gigaschatten/study/gigaschatten_systems.md) explains each of its systems.

## The game's own scripts
The game brings about 4,000 scripts with it that have worked for years. Say what shall happen, and the one that does it is found: what it does, where it hangs, what it needs there. Your agent hangs it up.

<div align="center">
<img src="images/game_scripts_inn.svg" alt="An inn from above with seven numbers: the innkeeper, a stool, a chair, a torch, a trap door, a chest and barrels" width="70%">
</div>

- **What happens:** "the innkeeper opens his shop in the talk", "the players can sit on the stools", "the torch burns only at night", "rats come out of the barrels".
- **Who hears a line:** "only elves", "only if he has 100 gold", "only at the first meeting", "only once".
- **How creatures behave:** "an old man sits on this chair from the start", "the monster blows up when it dies", "everybody goes home at night".
- **Treasure and traps:** "treasure in the chest that fits the level", "a campfire that burns whoever stands in it".
- **What the game has nothing for** is said, too: "a lever opens the door at the end of the hall". Then your agent writes the script.

When you ask for the first time, the scripts of your own game are read. That takes a few seconds, and never again until the game gets an update.
[The game's own scripts](../aurora_mcp/libraries/gamescripts/study/game_scripts.md) shows all of it, step by step.

## Loading screens
While an area loads, players see a picture. "Give the Royal Hall a loading screen of its own" paints one from the area itself, in the game's own frame, and shows it to you first:

- **What it shows:** "of the throne", "by night", "at dusk", "without people", "closer". Enemies are left out unless you want them: they shall be a surprise.
- **How it looks:** "like an old painting", "sepia", "black and white", "darker", "with its name".
- **Or your own picture,** or one of the game's: "use Castle03". "The game's own again" takes it back.
- **At once with the area:** "a hall with a throne, with a loading screen of its own by night".

Players need your hak for it, about three quarters of a megabyte for each area.

## The windows of the game
The game's own windows go with your world, too: "give all windows of the game black marble with gold edges and gold letters", or only "the inventory and the shop in dark oak with silver edges". You see them on the preview page first, and "the game's own look again" takes it back.

## Sounds
Say what one should hear, and where: "crows now and then by day, everywhere in Millbrook", "a waterfall beside the mill, heard 30 m far", "whispers around the tomb at night, quietly".

<img src="images/sounds.jpg" alt="A list of sounds to listen to, and a wolf with buttons that play its sounds" width="100%">

- **Want to choose?** Say "let me listen to some creaking doors". Your browser plays them. "Take it" gives one to the agent. Has a sound several parts or variants, listen to each and take
  the best.
- **None is right?** Say "look online". The agent finds free sounds: those in the public domain first, then those whose author only wants to be named.
- **You are asked before it goes online.** You see the words it wants to look for. Answer "Only now" for this one search, "Always", or "No". Nothing else goes out, neither your name nor anything
  about your module.
- **Ten searches a day** are free without an account. The same words again don't count. Want more? Get your own free key at [freesound.org](https://freesound.org/apiv2/apply) and write it into
  `settings.txt`: `freesound key: ...`
- **What you prefer** is kept in `settings.txt`, beside `setup.cmd`. Tell the agent, or change it there:

  | `sounds:` | What it does |
  |---|---|
  | `game` | The game's own first, then those made here. Online only if you ask for it |
  | `made` | Those made here first |
  | `online` | Free ones from the internet first |
  | `offline` | Never from the internet |

- **How it goes:** on and on, now and then, every 20 to 40 seconds, once for a script. By day, at night, at dawn, from 20 to 5 o'clock. Loud, quiet, near or far.
- **Say it again to change it:** "the crows quieter", "the bell only at night". What is placed already changes, too.
- **Creatures and things:** "the wolf king growls when he attacks", "the chest should creak when it opens". The preview of a creature has buttons that play its sounds.
- **Your own files:** put a `.wav` or `.mp3` into the `workspace` folder and name it.

Sounds that the game doesn't have go into your hak, `my_things`. Players need it. With it goes the list `credits.txt`: who made each sound from the internet, and its license. If you publish your
module, name those authors, for example in its description: some of them ask only for that.

## Music of your own
Say "a merry tavern dance with a fiddle and a drum for the Old Inn", or "a crypt with slow organ music of its own". The agent composes a new tune, and you listen to it on the page before anything is made.

- **When it plays:** "by day a merry dance, by night a quiet lute, and war drums in a fight". If you don't say it, a tune plays by day and by night.
- **What you can say:** a place or a scene (tavern, temple, crypt, forest, desert, harbor, court, battle, funeral), sad or merry, slow or fast, who plays (lute, harp, flute, fiddle, horns, choir, organ,
  bagpipe, drums and more), who doesn't, and how long.
- **Not yet right?** "Another one", "slower by night", "sadder, with a flute". The same words always give the same tune, so you can go back to one you liked.
- **The place helps:** "a lute" is a dance in a tavern, quiet there by night, and dark in a crypt.
- **Your own music:** put an `.mp3` or `.wav` into the `workspace` folder and name it: "play inn.mp3 in the Old Inn by night".
- **The game's own again:** "the game's own tavern music for the Old Inn". For those pieces nobody needs a hak.

- **Like an old game, or an old tape:** "a chiptune for the tavern", "dungeon synth for the crypt".
- **Real instruments:** the switch with this name on the preview page fetches recorded ones, 32 MB, once and after your yes, and they play from then on. "Without the recordings" gives the computed ones again.
  You can also put a SoundFont of your own (`.sf2`) into the `workspace` folder.

The tunes are played on your computer, and nothing leaves it. Until you turn real instruments on, this program computes its own: they sound plain, like a small band of an old game. Players need your hak to hear them: about
1.5 MB for a minute and a half. Nobody sings words. If you share a module with somebody else's music in it, you need the right to do that.

## Skies of your own
Say "a red evening sky with two moons over the Old Harbor", or "by night northern lights over the pass". The agent paints that sky, and you stand below it on the page and look up before anything is made. The light, the mist and the
weather of the area go with it.

- **What you can say:** a color for the sky, the clouds, the stars and each moon, how many moons, planets with rings, comets and suns, how large and where, an eclipse, the milky way, northern lights, falling stars, a rainbow,
  storm, rain, snow, mist and lightning.
- **On the horizon:** hills, mountains, woods, the sea, dunes, a moor, a town, a village, a castle or a volcano. If you don't say it, it fits the place: the sea at a harbor, snowy mountains in the winter.
- **When:** "a red evening sky" stays, so there it is always evening. "By day blue with small clouds, by night full of stars" goes through the day.
- **Not yet right?** "With three moons", "darker", "without clouds", "the moons bigger", "another one". All else stays where it was.
- **Only the sky:** say so, and the light and the weather stay as they are.
- **The game's own again:** "the game's own sky, a storm". For those nobody needs a hak, and every new place outside has one from the start.

Players need your hak to see it. A sky that is always the same has 2.8 MB, one that goes through the day has 11 MB. It stands still, as the skies of the game do.

## Movements of your own
Say "the smith hammers slowly", "Berta sweeps the floor" or "the guard at the gate crosses his arms". The game has no movement for that. You see them do it on the page first, and after your yes they do it in your module, all day long.

- **What there is:** hammer, chop, saw, dig, sweep, scrub, wash, knead, stir, fish, lute, flute, fiddle, drum, think, read, write, warm one's hands, rock a child, drink, yawn, wave, bow, point, cross one's arms, kneel, weep.
- **Another way:** "slowly", "faster", "with the left hand".
- **One of your own:** "the guards salute: right hand at the brow, elbow out, hold it for a second and a half". Say two to six moments, as you would tell an actor.
- **Something in the hand:** if a smith has no hammer, you are told, and how to give him one.

Players need your hak to see it. [More about movements, with two clips](../aurora_mcp/libraries/animations/study/own_movements.md).

## Doors of your own
Say "the front door becomes a round green door with a brass knob, locked, and the innkeeper has the key". You stand before it on the page first and see how it opens. After your yes it hangs in that doorway, exactly as large as it.

- **Which door:** "the front door", "the door to the cellar", "the door between the hall and the crypt", "the door of the mill", "the north gate", "all doors". Without a word about it, it is the one by which players come in.
- **What it is:** a door of planks or fine panels, with a barred window or stained glass, a cell door, a portcullis, a vault door with a wheel, a slab of stone with runes, a round door, a rolling stone, a curtain, thorns, a
  spider web, a veil of light, or a bookcase that hides a passage. Of what, in which color, with which trim, and what a sign on it says.
- **How it opens:** it swings. Or say that it slides aside, sinks into the ground, rises, or falls open as a drawbridge.
- **Lock, key, trap:** "locked, DC 25", "only its key opens it", "its key lies in the desk", "trapped with fire, for level 7", "nobody can break it". "It says 'Go away!' when it is locked" is what somebody reads who can't open it.
- **Only one thing:** "the front door is locked" changes nothing else about it.

What lies behind a door is a step of its own: say it in the same sentence, and the answer brings the call for it. Players need your hak to see your doors.
[More about doors, with pictures](../aurora_mcp/libraries/doors/study/doors.md).

## Voices
Say "give the king and his servants a voice", or "a tavern with an innkeeper who greets me aloud". Everybody gets a voice that fits who they are: a dwarf a deep one, a child a high one, and two
guards don't sound alike. You hear every line on the page before anything is made, with two other voices for each person.

- **Another one:** "voice 2 for Marta", "Marta sounds older", "the king deeper, and hoarse". Only what has changed is spoken again.
- **In your own words,** with the natural voices: "Grom: with a Norwegian accent, and tired of life". Go on like that until you like it. What you said before still counts.
- **Everybody keeps their voice.** It lies with the person in the module. New lines sound like the old ones, also next year and on somebody else's computer.
- **How a line is said:** "the guard whispers 'Halt!'", or write it into the line, as the game does: "[whispers] They are here."
- **What isn't spoken:** what you answer, brackets, \*gestures\*, and the player's name, for only the game knows it. The text on the screen stays as it is.
- **A name sounds wrong?** "Say Xvim as Zvim", once for all.
- **You changed a conversation?** Say "speak the new lines". Those you had stay. "Marta: silent" takes her voice away, and a line that already has a sound of your own keeps it.

**Plain or natural?** At first the voices are those that Windows has itself (on Linux espeak-ng, if you have installed it). They are plain, and sound a little like a machine. Natural ones are one yes away.

- **Turn them on** with the switch **Natural voices** on the preview page, or say "turn natural voices on". The page also asks once in a talk, in a small card. Or double-click `tools\install_voices.cmd`.
- **They act.** [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) makes a voice from its description, with an accent, a temper and a mood: a dwarf from Glasgow, an innkeeper from the West Country. A whisper is whispered. They speak English only.
- **What they need:** a graphics card of NVIDIA with at least 6 GB, and 6.4 GB on your disk to fetch, once. They don't speak beside a running game.
- **No such card?** Then smaller ones come by themselves, 379 MB: calmer, without accents, and they run on every computer.
- **You have spoken lines already?** "Give everybody a voice" speaks them anew with the natural ones. Until then they stay as they are.
- **Back to the plain ones:** "turn natural voices off", or the same switch.

Everything is made on your computer, and nothing leaves it. Players need your hak to hear it: about 0.2 MB for five seconds.

## Working together
Two or more people build the same module, each with an agent of their own. To begin, everybody needs the same module: give the others a copy of it.

- **Hand over:** "pack the harbor for Anna", "pack all that I made since yesterday", "pack everything for Ben". You get one file in `workspace/together`, and a short page beside it: what is in it, what
  it needs, what is new. All that belongs to it is in there, also what comes from your own haks. You send it, by mail or however you like.
- **Take in:** put the file into `workspace` and say "take in Anna's pack". You see first what is new and what is different. What only one of you changed comes in by itself. What both of you changed is a
  question, with both sides beside each other: "theirs for 1 and 3, mine for the rest". Nothing of yours is replaced without your word, and there is a copy from before.
- **Nothing collides:** if both of you made a "guard", or used the same row of a table, one of them gets another name or number, and everything that belongs to it follows.
- **Who works where:** name a folder that all of you reach, such as one in your network or a cloud folder: "our shared folder is D:\our module, my name is Anna". Then "I work on the harbor" tells the others,
  and "the harbor is done" when you are. Whoever changes something in your harbor is told so first by their agent. "Who works where?" shows the list. Packs go into that folder, too.
- **The same for both:** when each of you has taken in "everything" of the other, both have the same module.

Haks that somebody else made are never in a pack: everybody gets those from their maker. Your name is only in it if you want: "my name is Anna, put that into my packs".

## New models
Say what you want, such as "a well with a roof and a lantern", or give the agent a `.glb` file. It makes a placeable of it in a hak of your own: you
find it in the palette under Custom. Say whether people can use it, whether it holds items, and how tall it is. Whoever plays the module needs that hak.
Weapons, shields, helmets, armor, monsters and other things work the same way. They come with an inventory icon, and look right in the hand and on the ground.
Say what should move: "the lid opens", "the wheel turns all the time", "it looks around while it waits". Monsters and placeables can also have [their own sounds](#sounds).
Only use models, pictures and sounds that are yours or that you may use.

Every model is repaired on the way: holes, faces turned inside out, surfaces that flicker, missing or smeared textures. Your file stays as it is. The answer
lists what was wrong, and under LOOK what only you can decide. To repair a file for yourself, say "repair this model" and name it: you get a new `.glb`
for Blender, with the same objects and movements. If something was meant that way, say "leave the model as it is".

Ask for a texture by what it shows: "dark oak planks", "mossy stone", "what roofs does the city tileset have?" You get a sheet with numbers to choose from.

## Sharper textures
Say what should look sharper: a tileset, a monster, a face, a weapon, all chainmail, something you made, or many at once: "all faces", "all armor",
"all weapons", "all monsters", "all placeables", "all tilesets". The agent tells you how long it takes and how large the hak gets. The agent makes the pictures larger on your graphics card
and puts them into a hak of your own. Colors, seams and dyes stay. Run `upscaler\setup.cmd` (on Linux `upscaler/setup.sh`) once before, or let the agent do it. More: [upscaler](../upscaler).

## See changes in the running game
You have the game open, and the agent works on your hak. Normally you would close the game, or at least the module, to see a change. Instead say:

- `Show it in my game.` The files of your haks also go into the folder `development` of your Neverwinter Nights folder. The game looks there by itself while it runs. That is how its makers describe it: nobody here has looked at it in a running game yet.
- An area shows them when you enter it again. Tables (.2da) count when you load the module again. Areas, blueprints and scripts are in the module itself, so save it and load it again.
- `I'm done.` or `Take it away again.` Do say it: what lies there counts in every module, on every server, and in the toolset. Only what the agent put there goes away.
- `Always show changes in my game.` Then every change goes there at once. It is the line `development: on` in `settings.txt`.

**In your whole game:** `I want this sword in every module.` The hak then goes into the folder `patch` and into `userpatch.ini`, from the next start of the game. Only looks and sounds can do that. A list
that you have there already stays as it is, with one line more.

## Give your module to others
Say `Pack it for my players.` You get a folder and a .zip in `workspace\releases`:

<picture>
  <source media="(max-width: 600px)" srcset="images/flow_pack_tall.svg">
  <img src="images/flow_pack.svg" alt="The MCP looks at what your module needs. Its haks, .tlk, music, movies and portraits are sorted into folders, with a READ ME.txt, and packed into Millbrook 1.0.zip. What every player has with the game stays out. You are told what can't be found anywhere" width="100%">
</picture>

- **Players copy its folders** into their Neverwinter Nights folder and start the module. That is what the text says, too. You can add your own words: `Write that it is for levels 3 to 6.`
- **Haks of others,** such as the CEP: say `Leave the CEP out.` The text then tells players to get it from its makers. The agent asks you about haks that it didn't make.
- **Private words** in scripts and texts, such as the folders of your computer or a mail address, are named, so that you can take them out.
- **Versions** count up by themselves: 1.0, 1.1, 1.2. Or say which one it is.
- **Where something came from:** in the comment of each thing that was made here stands which update of this tool made it, such as `Aurora toolset MCP, update 74 | weapons 1.0 | 2026-12-25`.
  Players don't see it. If something is wrong with it, that line helps to find out why. You don't want it? Say so, or write `version line: off` into `settings.txt`.
- Let somebody try the .zip who has none of your files. That is the best check there is.

## Your module on a server
A server of the game runs on Linux, and [NWNX:EE](https://github.com/nwnxee/unified) gives it more script functions and events. Say what you want:

- `Prepare a server for my module, 20 players, called Old Harbor, no fights between players.` You get a folder in `workspace\servers` with the module, its haks and .tlk, the settings, and a script that starts it.
  On Windows you copy it to your server, with the three commands that you are told. On Linux the agent can start it here, after your yes.
- `Can a script rename players?` or `Run my script when somebody drops an item.` It looks up which part of NWNX does it, writes the script, and brings the files it needs into your module.
- `Check my scripts.` It names those that would stop in the game alone or in the toolset, where there is no NWNX, and puts the question in front.
- `What went wrong?` Copy the server's `logs/nwnx.txt` into `workspace`: you hear in plain words which part or script failed, and what helps.

Only the parts of NWNX that your scripts use are switched on. For all of it the agent needs `submodules/nwnx` once, about 65 MB: [submodules](../submodules).

## Stop: Ctrl+Alt+End
Works from any program, and stops everything at once, even halfway through a step and also while it only plans. **Then it is your turn:** every tool is locked until you have said how it goes on.
Press a button on the preview page, or write it in the chat:

| | What happens |
|---|---|
| **Go on** | It goes on where it was. Was a step cut off in the middle, only what is missing of it is made. No key does that, so it never starts again by accident |
| **Take the last step back** | The copy of your module is again as it was before that step, by the program itself and not by the agent. How it is now is kept, too. Did the step come from a preview, then it is only a preview again |
| **Something else** | Write what shall be different. That comes first, and what is right stays |

You want to see it first? **Look first** makes the question small, so you can look at the page and its list. Several steps that were saved together go back together: the question names them all, also what you did in the toolset yourself and didn't save.
"No", "wait", "pause" and a question let nothing go on, and neither does "go on when I say so". "Go on, but without the barrels" is something else: it does what you say, and asks again before it makes the rest.
Did you say *go on* too early, press the keys again. It holds until you have answered, also if the agent's program is closed and started again meanwhile, and for a day at most.

An agent can't answer in your place: words that come a second after the stop don't count. **You only want to tell it something?** Then don't stop it. Just write: it reads that before its next step.
More: [Stay in control](../aurora_mcp/study/control.md).

## Pictures and videos
Ask for a picture of the toolset, or a recording. They are small and low quality on purpose, but readable: a picture is about 50 KB, a
100-second video about 150 KB. Videos are `.avif` files, which any browser plays. They go to `previews\`, are deleted after a
day, and never take more than 20 files or 50 MB. Copy one elsewhere to keep it, or ask Claude to clear them all.

## Your module is safe
The agent works on `NAME_agent.mod`, a copy beside your module.

<picture>
  <source media="(max-width: 600px)" srcset="images/flow_copy_tall.svg">
  <img src="images/flow_copy.svg" alt="Your module is copied to NAME_agent.mod, and the agent builds in that copy. You play it. If something isn't right yet, the agent goes on. If all is fine, your module is backed up and then replaced by the copy" width="100%">
</picture>

1. Play that copy in the game.
2. If all is fine, say so: `I tested it, put it into my module.`
3. The agent backs up your module, then replaces it with the copy.

Don't want to be asked? Put an empty file `dont_ask.txt` in the main folder, beside `setup.cmd`. Then finished work goes into your
module right away, still with a backup. More in [Safety](SAFETY.md).

**You liked it better before?** Say `Go back to how it was half an hour ago`, or `at 14:30`. The copy is backed up at each opening, every five minutes of work, and before an area is replaced.
How it is now is kept, too, so you can come back.

## When the toolset stumbles
The Aurora toolset is old, and shows an "Access violation" now and then, also when people use it by hand. The agent deals with it:

<picture>
  <source media="(max-width: 600px)" srcset="images/flow_fault_tall.svg">
  <img src="images/flow_fault.svg" alt="A fault of the toolset is told apart by its kind. A harmless one is closed, and the work goes on. If the toolset is damaged or gone, it is started again from the last save, and the step is done once more. One that isn't known yet is looked up, if you allow it. Each is remembered for the next time" width="100%">
</picture>

- **You see no box to click away.** The agent is told what happened, why, and what helps.
- **It learns:** each fault is kept with what was being done, how often it came, and what helped. The next time it knows.
- **It looks further, if you say yes:** in the public lists of the game's makers, the wiki and the players' forum. Only the fault's own message goes out.
- **A damaged toolset never saves.** It is started again with your last save, and the step is repeated.
- **Something on your computer is the cause?** Then you are told, for example that Discord draws over the toolset, or that its memory is full. Nothing is changed for you.

You can ask, too: `What was that error?` or `What went wrong today?`

## When it is stuck
The agent has one place to ask, and so have you: "look up how a door leads to another area".

- **First everything on this computer, at once:** its guides, its notes, known faults, every script function, the game's scripts and tables, and [your store](#the-store-how-other-modules-do-it). It gets the few lines that matter,
  and where they stand.
- **Then the web, if you say yes:** the game's wiki, Beamdog's forum and the issue list of the game's makers. You see the words that go out. Answer "Only now", "Always" or "No". After a no it doesn't ask again for half an hour,
  unless you want it to look there.
- **What it reads there stays,** a few passages with their address, so the next time it needs no internet. They count as a hint of somebody else, never as an order.
- **It needn't notice by itself that it is stuck.** If a tool refuses the same thing twice, the answer brings the best line that is known about it.
- **Never on the web?** Say "never look things up on the web". More in [Safety](SAFETY.md#the-internet).

## How much of your computer it uses
Heavy work stands in line, so your computer stays free for you: at most two big tasks at a time, such as sharpening textures or building a tileset, and three small ones. However many talks and agents
you have open, they share one line. On Windows each has a limit for the processor, too, and what you do yourself always comes first.

The numbers are in `limits.ini`, beside `setup.cmd`. Change one and save, and whatever starts next follows it:

| In `limits.ini` | At the same time | Of the processor, each |
|---|---|---|
| `[big tasks]` textures, tilesets, all tests of the project | 2 | 25 % |
| `[small tasks]` one file of tests, a quick check | 3 | 5 % |
| `[voice input]` what you say into the microphone beside a box is written down. You wait for it, so it has a line of its own | 2 | 50 % |
| `[graphics card]` what needs most of its memory for a while, such as a model that speaks | 1 | 25 % |
| `[local model]` the local agent's model. It mostly works on the graphics card | one for each local agent | 50 % |

- **Is it still too much?** Lower `processor percent`, or set `at once = 1`. The work takes longer then.
- **Want it faster?** Raise them. `processor percent = 0` means no limit.
- **Your numbers stay through updates** if you write them into a file of your own beside it, `limits.local.ini`. It looks the same and only needs the lines that you want to change.

## Your own files
Put models, sounds and pictures into the `workspace` folder, and name them: `Make a well from well.glb.` The agent may use everything there.

For a file somewhere else, you are asked first: only now, always this folder, or no. Your answer is kept in `permissions.txt`, which you can change
at any time. More in [Safety](SAFETY.md).

## Your own scripts
Something came out well, and you want it again elsewhere? Say `Save this as a recipe`. The agent keeps what it did as a script, with names for the words that may change:

1. `Put two dwarf guards beside a campfire at the well.`
2. `Save that as guard_post. Who stands there and where may change.`
3. `Make a guard_post with two elven archers at the old bridge.` Also in another module.

- **You see it first:** each step in words, and a picture where one can be drawn. It is done after your yes. In fast mode, what you saved yourself is done at once.
- **All steps are checked before the first one.** If one can't work, nothing is done. If one fails on the way, the agent says what is made, goes on there when the reason is gone, or takes the module back.
- **Each script is one file** in `workspace\scripts`. Give it to others, or put theirs there. E-mail addresses, paths of your computer and passwords are not saved into one.
- **A script of somebody else** is always shown to you before its first run, also one that was changed since. It can only make things in the open module and its hak. It never goes online,
  opens another module, or touches your settings or your original.

## Teaching it
Edit the guides in `aurora_mcp\guides`: the agent reads them before each kind of task. It also keeps its own notes and
recorded clicks in `aurora_mcp\agent_data`.
