<!-- study: feature | 🪟 | A toolset of our own | Open a module, look at it in 3D, change a chest or a guard, undo it, check it and hand it over. No Aurora, no other editor, and no agent needed | own_windows | toolset_guard.webp -->
# A toolset of our own

Double-click `toolset.cmd`, and a window opens in which you look after your module by yourself. It needs the game and nothing else: no Aurora toolset, no second editor, and nobody to talk to. Behind its fields stand the same tools that your agent uses, so both of you do the same things in the same way.

<div align="center">
<img src="../../docs/images/toolset_guard.webp" alt="The window of the toolset. At the top the menus File, Edit, View, Make, Tools, Play and Help, below them a bar with big buttons, at the left everything in the module as a tree. In the middle a tavern with its walls cut off: Marta Reed in a green dress stands in a golden ring before the kegs, among tables and stools. At the right are her settings: name, tag, race and gender, and buttons to hear her voice, to give her a quest or to shape her face" width="100%">
</div>

**It works in a copy.** Your module `Millbrook.mod` stays as it is. What you change goes into `Millbrook_agent.mod` beside it, until you hand it over with your own yes.

## Say it like this

Here you say nothing, you click. This is what is there today:

| You want to | You do |
|---|---|
| Open a module | Click it in the list. The one that you changed last is at the top |
| Begin a new one | Give it a name and say in a few words what its first place is: "Tavern: a bar, a kitchen, stairs down" |
| Find something | Type it into the search at the top left: a name, a tag, a kind such as "door" |
| Look at an area | Click it. Drag to turn, scroll to come closer, and click on whatever stands there |
| Go through the area with the keys | **W A S D** or the arrows, **Q** and **E** to turn, **+** and **-** to come closer and go back. [More of it](#walk-the-camera-with-the-keys) |
| Work without a mouse at all | **M**, the arrows and the space bar. [More of it](#all-of-it-without-a-mouse) |
| Have all the room for the picture | *Picture only* below it, or **H**. Once more, and the lists are back |
| Put something there | **The bar at the top:** *Creatures*, *Placeables*, *Doors*, *Items* and so on. At the left you see what there is, each with a small picture of what it really looks like. Choose something, and it hangs at your mouse. Each click puts one there, Esc ends it |
| Give somebody a face of their own | *Shape the face*, below their name. [More of it](#shape-a-face) |
| Make a vampire, a lich or a half-dragon of somebody | Choose them, *Classes > Made into*. It comes on top of what they are, with other ability scores, hit points, feats and a hide. *Undo* brings back who they were |
| Make something new | Say it below the palette, such as "a red-haired cook in a green dress", press *Somebody*, *Something* or *Furniture*, and click where it shall be. You see it before it is made |
| Shape the ground | *Ground* in the bar: choose water, trees, a hill or a road, and paint with the mouse. *Buildings* has houses, bridges and mills |
| Give one tile its own light | *Light and movement* at *Ground*, and a click on the tile. [More of it](#light-for-a-single-tile) |
| Say where players begin | *Start* in the bar, and a click. The small flag can be dragged and turned |
| Use a hak | *Haks* in the bar, or **Tools > Haks, and their order** |
| Lay a trigger or an encounter | *Triggers* or *Encounters* in the bar, then a click for each corner |
| Make a new area | *New area* in the bar, or Ctrl+Alt+A. A name is enough. Your own words, a mood, a tileset and a size are up to you |
| See all that you can do with it | **The right mouse button** on it, in the picture or at the left. [More of it](#the-right-mouse-button) |
| Move it | Click it, and drag it with the mouse |
| Turn it | The keys , and . turn it by 15 degrees, or the two buttons below the picture |
| Tilt it, sink it into the ground, or shift only its picture | *Tilt and Shift* at the right. What one bumps into stays where it was |
| Have it twice | Ctrl+D, and click where the other one shall stand. Ctrl+C and Ctrl+V do it, too, also in another area |
| Turn a whole area | Choose the area, *Turn all of it* at the right: left, right or around. All that stands there turns with it |
| Copy a whole area or a blueprint, or take it away | Choose it, and press *Copy* or *Take away* below its name. The keys are the same: Ctrl+D and Delete |
| Look into houses and over walls | *Show*, *Cut off what is higher than*: 1, 2, 3 or 6 m. The mouse finds the floor behind the wall, too |
| Look at only some of what the check found, or keep its list | *Check*, and a word into the field above the list. *Save as text* writes down what is shown |
| Give several areas, or several blueprints, the same setting | Ctrl and a click on each at the left, or Shift for all up to there. What all of them have stands at the right |
| Scatter trees, bones or barrels | Take one from the palette, hold Shift and drag. Each looks another way, and none stands in another one. It is one step for Undo |
| Choose several at once | Shift or Ctrl, and a click on each. Or Shift, and drag a frame around them. Ctrl+A takes the whole area |
| Move it to another area | Ctrl+X, choose the other area, Ctrl+V, and click where it shall stand. Until then it stays where it was |
| Turn a door around | Choose it, and press *Turn around* below the picture |
| Take it away | Delete |
| Take away a faction of your own | Choose it at the left, and press *Take away*. Who was in it belongs to the one it came from, and nobody else changes sides |
| Change something | Choose it, and change its settings at the right. It is written at once. There is no Save button, because nothing is ever unsaved |
| Write a conversation | *Conversations* in the bar, then *New conversation*. Line by line, with *Add an answer* and *Add their reply* |
| Write a script | *Scripts* in the bar, then *New script*. [Write it yourself](#write-a-script), or [let a list write it](#let-a-list-write-your-script). It is compiled as soon as you save it with Ctrl+S or go on to something else |
| Put color into a name or a text | Mark a word, and click a color above the box. Below it stands what players will see |
| Take it back | **Undo**, or Ctrl+Z. Ctrl+Y does it again. Up to 200 steps |
| Give the ground exact heights | Choose the area, *Heights*. [More of it](#heights-as-numbers) |
| See who of you works on which area | *Tools > Who works where*. [More of it](#who-works-where) |
| Look closely at one area | *Check*, then *This area*. [More of it](#a-close-look-at-one-area) |
| Know what is wrong | **Check**, or F9. *Mend it* puts it right, and Undo takes that back |
| Find words that are misspelled | It does that by itself, below each text. *Check* lists all of them. [More of it](#is-it-spelled-right) |
| See what a script does | **Try it**, or F9, in the script |
| See where something is used | Choose it, and open the tab [Used](#where-is-it-used) |
| Change a value that no tab shows | Choose the thing, and open the tab [Raw](#every-value-of-a-thing) |
| Let them say a player's name | In a line of a conversation, choose it from **Names** above the box |
| Hear a conversation through | Choose it and press **Play** |
| Walk around in your module and play it | **Play**, below the picture. [More of it](#play-it-while-it-is-still-being-built) |
| Find a button by what it does | **Ctrl+K**, and type a word such as "night" or "compile". Enter does it |
| See what there is, and where | [The menus](#the-menus) at the top, and *Help > Where everything is* |
| Have larger or smaller letters | *View > Letters and buttons*. [More of it](#as-large-as-your-window) |
| Find out how something is done | **Help > How do I ...?**, and type. The page opens in the window, with [Try it here](#read-the-wiki-and-try-it-at-once) beside its examples |
| Tell your agent what you would like changed | The line below the picture, or **T**. [More of it](#say-it-to-your-agent-from-here) |
| Play it in the game | **Hand over**, then **Play it in the game**. [More of it](#play-it-in-the-real-game) |

The settings have the names and the tabs of the Aurora toolset's windows, so what you know from there counts here. Names of appearances, sounds, factions and scripts come as lists with a search, and next to a color you see the color itself.

## Step by step

A chest that stands open, and a guard who should be harder to beat.

1. **Open it.** Double-click `toolset.cmd` and click *The Drowned Bell* in the list. The place where players begin is in front of you.
2. **Find the chest.** Type `chest` into the search and click it. The camera goes there, and a ring of light shows which one it is.
3. **Lock it.** On the tab *Lock* tick *Locked*, and write 22 at *Open Lock DC*. Both are in the module now.
4. **Make the guard harder.** Click him in the picture. On the tab *Classes* write `Fighter 6`. Hit points, skills and feats follow by themselves.
5. **Changed your mind?** One click on **Undo**, and he is as he was.
6. **Check.** Below the picture you read what is wrong, the worst first: what stops the module from opening, what players would run into, what only looks odd. A click on a line leads to the thing. Below it stands what mends it, and *Mend it* does that. If something would be lost by it, you are asked first.

<div align="center">
<img src="../../docs/images/toolset_check.webp" alt="Below the picture of the tavern lies the panel Check. Nothing breaks the module. What only looks odd: two people stand on one and the same spot, and beside it is the button Mend it, with the words: one of them takes a step aside. Two jars are empty, which may be meant so" width="100%">
</div>

Many lines? Type a word into the field above the list, and only the lines that have it stay. **Save as text** writes down what is shown.

<div align="center">
<img src="../../docs/images/toolset_check_search.webp" alt="The panel Check below the tavern, with the word empty in its search field: one line, saying that jars are empty and no script fills them" width="60%">
</div>

7. **Hand over.** It says which file it is and how you open it, in the game, in Aurora or in Moonglow. *Play it in the game* starts the game with it at once. If you want it under the module's own name, it asks once and names the file. The old one stays beside it.

## What it can't do yet

A gray line in a menu can't be done at this moment, and says why when the mouse rests on it. What is missing isn't there at all. Today you can't do this in this window:

- find out how hard a fight is. You can [play your module](#play-it-while-it-is-still-being-built) right here, with its people, scripts, shops, quests and enemies, but whether you win is for you to say. For a fight with dice the window lays the module where the game finds it, and tells you what to click there.

## The menus

You can do all of it by yourself, with no agent. What the Aurora toolset and Moonglow let you do by hand is here, too: [267 of 268 things](../../docs/TOOLSET_PARITY.md), and the last one partly. **File, Edit, View, Make, Tools, Play** and **Help** hold it, with its key at the right.

<div align="center">
<img src="../../docs/images/toolset_menus.webp" alt="The whole window on a wide screen. At the top the menus File, Edit, View, Make, Tools, Play and Help, and the field What do you want to do. The menu Tools is open: Scripts, Conversations, Journal, Factions, Windows in the game, Haks and their order, then Check, Compile all scripts, What nobody uses, Does it survive a save and Who works where, each with its key. Below lies a tavern with its walls cut off" width="100%">
</div>

- **Make** is for what is new: a script, a conversation, a quest, a faction, a window in the game, an area, or somebody from a few questions.
- **Tools** opens what is there: your scripts, conversations, the journal, factions and haks. It also checks all of it.
- **From Aurora?** Let the mouse rest on a line, and it says what the same is called there. The keys are the same: Ctrl+Alt+S for scripts, V for conversations, J for the journal, F for factions, C for a new creature, I for an item, P for a quest.
- **With keys alone:** the arrows go through the menus, a letter jumps to the line that begins with it, and Esc shuts them.

## Where everything is

You know the Aurora toolset, and look for something? *Help > Where everything is* has all of it in one list, with the way to it and its name in Aurora:

<div align="center">
<img src="../../docs/images/toolset_everything.webp" alt="The window Where everything is, with a search. Below the heading The module and its file stand Save it as a folder of files, for git: File, A folder for git. Say what the program shall do by itself: File, Options, in Aurora Tools, Options. Bring in an .erf, Write an .erf, Begin a new module and more, each with its way" width="86%">
</div>

1. Type a word, such as `faction` or `save as`. Several words may stand in any order.
2. Click the line. If a menu or a button has it, it opens. If it is a page or a field of what you have chosen, the window says the way.

## As large as your window

The first time the window fills your screen. Later it opens the way you left it. On a large screen letters, buttons and lists grow with it, and the picture of the area stays as sharp as before.

Too small or too large for your eyes? *View > Letters and buttons*: **Smaller**, **As the window allows**, **Larger** or **Much larger**. It counts at once and stays so. The lists at both sides become wider when you drag the line beside them.

## The bar at the top

<div align="center">
<img src="../../docs/images/toolset_kit.webp" alt="The bar across the window: Choose, Ground, Buildings, Creatures, Placeables, Doors, Items, Shops, Waypoints, Sounds, Triggers, Encounters and Start, and behind a line New area, Scripts, Conversations, Journal, Factions, Windows and Haks. Below it the tree of the module, a tavern, and the settings of Marta Reed at the right" width="100%">
</div>

Whatever one can put into an area has its button here. A click opens what there is of it at the left, with a search of its own. **Choose** lets go of what hangs at your mouse, like Esc. The tab *Palette* shows all kinds together, and P opens it.

Behind the line stands what has no place in the picture. **Scripts**, **Conversations**, **Journal**, **Factions** and **Windows** each open a list of those that are there, with a new one on top.

<div align="center">
<img src="../../docs/images/toolset_scripts.webp" alt="The window Scripts: a large golden button New script, and below it five scripts, each with who runs it: a door that doesn't open, and Marta Reed all day long, before a line of her talk and with a line of it" width="70%">
</div>

No agent is needed for any of this. If one works with you, it builds in the same module, and you see what it does.

## See what you can make

No idea yet, or no idea how to say it? *Help > What you can make* shows all of it in pictures, and so does **See what you can make** on the first page, before a module is open:

<div align="center">
<img src="../../docs/images/toolset_gallery.webp" alt="The window What you can make: a search, and below it cards with a picture, a title and a line each. See it first, Stay in control, The world you are building, Areas and the land, Ways and doors, Rooms that furnish themselves, People from one sentence, and Faces, hair and beards" width="100%">
</div>

1. Type a word, or look through the pictures. Each stands for one page of this wiki.
2. Click one. You read the sentences that one says for it, and what comes of each.
3. **Copy** takes a sentence along to your agent. With people, faces, monsters, weapons, armor and things of your own there is also **Use it here**: it comes into the box below the palette, and is made without any agent.
4. *Read all about it* opens the whole page.

<div align="center">
<img src="../../docs/images/toolset_gallery_one.webp" alt="People from one sentence: a picture of a harbor, and below it sentences such as Old Bram, a bald harbor master with a long white beard, each with what comes of it and the buttons Copy and Use it here" width="100%">
</div>

**For an agent** the same is `guide("study")` for the list, and `guide("study people")` for one of them.

## All that you can do, in one list

You know what you want, but not where its button is? Press **Ctrl+K** and type a word of it. The list holds everything that can be done right now, with its key. The field *What do you want to do?* at the top opens the same list:

1. Choose the chest by the door.
2. **Ctrl+K**, type `cut`, **Enter**. The chest stays where it is for now.
3. Click the attic in the list of the module.
4. **Ctrl+K**, `paste`, **Enter**, and a click where it shall stand. Now it is in the attic, with its lock and all that lies in it, and it is gone below.
5. One **Undo** takes all of that back.

<img src="../../docs/images/toolset_list.webp" alt="Over the window lies the list What you can do now, with a search. First stand Cut and Copy, then a new creature, item, placeable, door, shop, waypoint, sound, trigger and encounter of your own, and Choose all that is in the area" width="100%">

The arrow keys go through the list, and Esc shuts it. Below what can be done right now stands [everything else](#where-everything-is), with the way to it.

**For an agent** moving something into another area is one call: `do_steps([{"tool": "set_properties", "what": "Inn > Chest", "values": {"Copy To": "Attic at 12, 8"}}, {"tool": "set_properties", "what": "Inn > Chest", "values": {"Remove": true}}])`.

## The right mouse button

A click with it on somebody or something chooses it, and what you can do stands at your mouse:

<div align="center">
<img src="../../docs/images/toolset_rightclick.webp" alt="A chest with a yellow frame, and at the mouse a list: What lies in it, Lock it, then As usual, Open, Closed, Broken, On and Off side by side, then Turn left, Turn right, Copy, Take away and Into the palette" width="80%">
</div>

| On | First of all |
|---|---|
| Somebody | *Its conversation*, or *Write a conversation* if they have none. *What they carry* |
| A chest, a lamp, a lever | *What lies in it*, *Lock it*, and how it stands there: open, closed, broken, on or off |
| A door | *Lock it* or *Unlock it*, closed, open, or open the other way, and where it *leads to* |
| A shop | *What is for sale* |
| A sound, an encounter | *Switch it off*, and on again |
| Several that are chosen | Turn, copy, line up or take away all of them |
| The bare ground | *Paste*, the light and movement of the tile there, the settings of the area, all of it, only the picture |

Hold the button and move the mouse, and it moves the camera, as before. The key for the menu, or Shift+F10, opens the same list for what is chosen, and the arrow keys go through it. A chest that is *Static* is only a picture for the game, so it can't be locked or opened.

## The File menu

Each step in the window is saved at once, so there is no button for that. **File** has the rest. *All of File, and what each is for* shows this list, with some lines of the other menus:

<img src="../../docs/images/toolset_files.webp" alt="Three windows. File: Save under another name, How it was earlier, Bring in an .erf, Give away as an .erf, Another module. Give away as an .erf: a list with the area Hall chosen, and below it Ada, a dress, a talk and scripts. How it was earlier: a state of Sunday 12:37, and below it Great Hall: called Hall before, with the button Go back to that" width="1218">

- **Save under another name** makes a second module of all that is there, and you go on in that one. The first stays as it is. A module that is there is never written over.
- **How it was earlier** lists the states that were kept: how all began, each time you opened the module, and every few minutes while you worked. A click on one says what has changed since. *Go back to that* returns to it, and how it is now is kept as well, so you can come back.
- **Bring in an .erf** shows first what is in the file. Nothing of yours is replaced: what has the same name but is something else gets a free one. *Undo* takes all of it out again.
- **Give away as an .erf** packs what you click on, with all of your module that belongs to it: who stands in the area, what they carry, their talks and scripts. If haks are needed too, it names them.
- **Pack it for players** makes a folder and a .zip with the module, its haks, texts and music, each where a player's game looks for it, and a text that tells players what to do. It says what is missing or broken. Take the tick away from haks that players get elsewhere, or that you may not pass on.
- **Play it in the game** starts Neverwinter Nights with your module. [More about it](#play-it-in-the-real-game).
- **Play it with others** gets it ready for friends on your server, or for a server of its own. [More about it](#play-it-with-others).
- **A folder for git** makes a text file of each thing in your module, and brings back what others did there. [More about it](#work-with-git).
- **Compile all scripts** sends every script through the compiler, as after you brought in others or changed what they share. Those that don't compile are named with the line, and a click opens them. What worked before goes on working.
- **What nobody uses** lists scripts that nothing runs, talks that nobody says, blueprints that stand nowhere and areas to which no way leads. A click goes there, and Delete takes it away. Nothing goes by itself, for a server or a hak may still use it.
- **Does it survive a save?** writes all of your module anew in a copy and compares every value with what you have. If anything would get lost, you read what and where before it happens. Your module is only read. Try it with an old module, or with one that another program made.
- **What was said** keeps every message of the lower edge, with the time, also what went wrong. A click copies one, to show it to somebody.
- **What you can make** shows [all of it in pictures](#see-what-you-can-make), with the sentences that one says for it.
- **Another module** leads to all modules of your game. Below them stand the version of this program and its wiki.

**For an agent** the same is `save_module(name="Harbor at night")`, `open_module("Harbor", back_to="20 minutes")`, `install_custom_content("mill.erf", into_module=true)`, `compile_script("*")`, `inspect_module("unused")`, `inspect_module("round trip")` and `make_hak("mill.erf", files=["The Old Mill"])`.

## Play it while it is still being built

Is the door in the right place? Does the innkeeper really pay? Does the quest end? Walk in and see for yourself, without starting the game.

<img src="../../docs/images/toolset_play.webp" alt="Three moments of one game in our toolset. In a tavern the player stands before Hulda, who asks for help, with three answers to choose from. A little later she pays 25 gold, there is a new quest in the journal, a dog has come into the room meanwhile, and she says: Back so soon? And who let that dog in? At last the player walks through a dark cave, and a button says: Open Door to The Copper Kettle" width="100%">

1. Show an area and press **Play** below the picture. If players begin in this area, so do you, else in the middle of what you see.
2. **Walk** with **W A S D**, the arrows, or a click on the ground. *Shift* walks slowly, dragging the mouse looks around. Walls, tables and closed doors are in your way.
3. **E** uses what is before you: talk to somebody, open a door or a chest, pull a lever. *Around* lists everybody and everything here, the nearest first, and a click on a row leads you there.
4. **Answer** with a click or a number key. The scripts behind each line run: gold is paid, a quest comes into your journal, a stone lies in your bag.
5. **Through a door** you come into the next area.
6. **Sound** lets you hear all of it: the music and the wind of the place, the brook that gets louder as you come closer, the greeting of whoever you talk to, doors, chests and coins. It is off until you press it.
7. **People go about their day.** A guard walks from post to post and opens the doors on the way. Whoever you talk to stands still for it. Press **Night**, and those who have a bed go to it, lie down, and get up again with **Day**.
8. **Attack** an enemy with **E** or a click. It falls, and what it leaves is yours: *Search* it. Whatever hangs at its death happens, so a quest that wants three goblins dead counts them.
9. **Freeze**, or **F**, stops the world: nobody moves, nobody attacks, no script runs, and an open talk waits. You can still walk about and look, and you go on building as if you didn't play. **F** once more, and all of it goes on from there.
10. **Stop** ends it. Nothing of what you did is written into the module.

**Change something while you play.** Give somebody other words, place a dog, move the chest, or let your agent do it. It is there at once, and you still stand where you stood, with your gold, your quests and all that people know about you.

<div align="center">
<img src="../../docs/images/toolset_film.webp" alt="A clip of the window of our toolset. Somebody walks through a tavern, writes: a round table with candles and stools here, and walks on. The table appears beside them with light around it, and an agent adds a bard. Then they press Stop, turn the new table by hand, and write: a barrel beside this one. The barrel comes, too" width="100%">
</div>

One module, all in one go: play, [say what is missing](#say-it-to-your-agent-from-here), walk on while your agent builds it, press **Stop**, and go on by hand. The clip leaves out the waiting.

| Look at | What it tells |
|---|---|
| **Bag** | What you carry. **Look** shows what stands on a thing, **Use** does what the module's script for used items does with it: a book opens, dust falls on whom you choose |
| **Journal** | Your quests as players read them |
| **Behind it** | What no player sees: which variable was set, which script gave what. This is where you find out why something doesn't happen |
| **What if?**, below it | How much gold you begin with and what the dice show: another answer, and all you did is played again with it. Whether you win your fights counts from the next one on, and what you have won stays won |
| **Do enemies attack you by themselves?**, there too | They don't at first, so you can build beside a dragon. With a tick whoever sees you comes running and fights, as in the game. You run a little faster than they do |
| **Red lines** | What would be wrong in the game, too: a door that leads nowhere, a chest whose key nobody can have, a talk without a first line, a script that isn't there, a sound that nobody has |

> [!NOTE]
> It is played by the toolset itself, not by the game. An enemy waits until you attack, unless you want it otherwise, and nobody throws dice: you win, or you say under *What if?* that you don't. Who walks about are those who patrol, have a post, have another place at night, or come along with you; what they do when it rains or at a single hour isn't played.

**Ask for people like these:** *"a town guard with a halberd who patrols from the entrance to the fireplace"*, *"a cook who works at the stove by day and sleeps in a bed at night"*. Then press *Play* and watch them.

<div align="center">
<img src="../../docs/images/toolset_play_day.webp" alt="Two pictures of the same tavern while somebody plays. Left: a guard in mail with a halberd over her shoulder walks past the player. Right: at night a cook in a white dress lies in her bed, and the player stands beside it" width="100%">
</div>

**Time goes on.** What a script does later happens later here, too: a passage by ship takes its minute, a door falls shut again behind you, a storm comes up. You go on walking and talking meanwhile, and the screen gets dark and bright again where a script wants it. What scripts write into a database is there for as long as you play, and goes nowhere: neither your module nor your game keeps any of it.

**Somebody comes along.** *"Hulda asks you to find her daughter in the Smugglers Cave and bring her home"*: talk to the daughter, say *Come with me.*, and she walks behind you, runs when you run, and goes through each door with you. Stand still, and so does she. Back with Hulda she stays.

<div align="center">
<img src="../../docs/images/toolset_play_along.webp" alt="Two moments of one quest while somebody plays. Left: the player and a red-haired woman in a red dress walk through the door of a tavern, she one step behind. Right: both go on past the fireplace into the room, and a line says: Daughter comes along with you" width="100%">
</div>

**What happens to players who die?** Take away the tick at *Do you win your fights?*, and attack somebody. You fall, the module does what it does then, and you wake up where it sends you: at the temple, with less gold, or with your body still lying in the cave.

<div align="center">
<img src="../../docs/images/toolset_play_fight.webp" alt="Two moments of one fight in a tavern while somebody plays. Left: the player strikes a goblin, which swings its morningstar, and a line says: You attack Goblin. Right: the goblin lies on the floor, and a small window lists what it leaves: a greenstone and a potion of cure light wounds, each with Take, and below them Take all and Close" width="100%">
</div>

**For an agent:** ask the person to press *Play* once a quest or a talk is made, and go on building. They see each of your changes while they walk. And play it yourself first, in words: `inspect_module("play: talk to Hulda, 1, 1, go to Smugglers Cave")` walks through the same module in less than a second, and tells you what each step brought, which answers are hidden and why, whether a way leads there, and on what they step on the way. `kill all wolves`, `get the silver ring` and `lose to the wolf` are such steps, too. No window is needed for that, and no game.

You want to build where somebody plays, and nobody shall run about meanwhile? `prefer("play", "frozen")` stops the world in their window at once, `"calm"` lets it go on, and with `"as in the game"` enemies come by themselves. The next game begins like that, too, so set it back when you are done.

## Play it in the real game

Everything is where it should be, and now you want to stand in it. One press, and Neverwinter Nights starts with your module, as *Test Module* does in the Aurora toolset.

<img src="../../docs/images/toolset_realgame.webp" alt="A small window of our toolset over the picture of an area. Play it in the game: Neverwinter Nights starts in a window of its own with this module as it is now, and it takes the first one of your characters unless you choose one. Three buttons: Back, Choose a character, Play it">

1. Press **Hand over**, then **Play it in the game**. It also stands in the menu **Play**.
2. **Play it** takes the first one of your characters, and you are in. **Choose a character** shows you all of them first.
3. **Go on building meanwhile.** What you change is in the game once the module is loaded anew: go back to its main menu, then *New Game > Other Modules*, and take it once more.

- The game is yours: it is never closed from here, and nothing in it is changed.
- If it is open already, no second one starts. The window says where your module stands in it.
- If a hak is missing, the game would let nobody in. So you read which one it is before anything starts.

### Test it for me

You don't have to walk through all of it yourself after each change. **Test it for me** stands beside *Play it*: Neverwinter Nights starts, goes through a copy of your module by itself, takes pictures and closes again. It takes a minute or two and makes no sound.

- **It asks the game, not us.** The game itself counts who and what is in each area. What your module has and the game doesn't show stands in red at the top.
- **It goes where you worked:** first to the areas that are new or changed, to at most twelve places. At the end it opens a shop, and lets somebody talk.
- **All pictures come back on one sheet.** Look at each one: a program counts well, but only you see that a chair looks at the wall.
- Your characters, your settings and your module stay as they are. The walk has a folder and a character of its own, and both are away again afterwards.

**For an agent** it is `show_in_game("play")`, `show_in_game("choose")` for a character that the user picks, and `show_in_game("check")` for the walk. That one brings the lines and the sheet, so an agent can test its own work in the real game, mend it and test once more. Each start asks the user first.

## Play it with others

*Play > Play it with others* gets a module ready for whoever plays along. Nothing goes online by itself, and no server is started:

<div align="center">
<img src="../../docs/images/toolset_together.webp" alt="The window Friends get your haks by themselves: a field with the address of the web space, the buttons Get it ready, It doesn't work and Clean it up, and below them what was made and four numbered steps. The line that starts the server has a button Copy" width="100%">
</div>

| Way | What you get |
|---|---|
| **With NWSync** | A folder for your web space. Friends join your server, and their game gets your haks by itself. The best way |
| **With DeltaPatcher** | The files of your haks for a program that brings friends each change, if NWSync is too much |
| **A server of your own on Linux** | A folder with your module, its haks and all settings, with [NWNX](../libraries/nwnx/study/nwnx.md) in it. Put the lines of its log in, and you read what is wrong |
| **Each plays alone** | A folder and a `.zip` for players, as below *Pack it for players* |

What is missing or broken stands on top. Then come the steps that are left for you, one by one, and what has to be typed elsewhere has a button *Copy*. *It doesn't work* looks over the folder and says what to try, *Clean it up* takes away what only older lists needed.

**For an agent** the same is `play_with_friends("let my friends play this, my address is https://...")` and `nwnx_server("run my module for 20 players")`. All about it: [Play it with friends](friends.md).

## The options

Shall the preview page open by itself? Do natural voices read your talks? May your agent look something up on the web? **File**, and then **Options** has all of these in one list, each with what your choice means.

<div align="center">
<img src="../../docs/images/toolset_options.webp" alt="The window Options. For each line, such as Preview, Yes, Development and Web, a list to choose from, and below it what the choice means" width="86%">
</div>

- **It counts at once**, in all your modules, and for your agent, too. The agent keeps the same list with `prefer`.
- **Some things only you change**, with your own hand in the file `settings.txt` beside the README: where your game lies, and that only your own click counts as a yes once you have chosen so. No agent can take that back.

## Your own haks

A hak brings new looks, creatures, things, sounds or whole tilesets. To use one:

<div align="center">
<img src="../../docs/images/toolset_haks.webp" alt="The window Haks of this module: two haks, oak above ash, each with arrows for up and down and a cross. Below them a line for its own texts." width="62%">
</div>

1. **Put the .hak file into the game's hak folder.** The window tells you where it is. If a .tlk file came with it, that belongs into the folder `tlk` beside it. Your agent can do this step for you: *"I downloaded this pack, put it in my module."*
2. Press **Haks** at the right end of the bar, find it in the lower list, and press *Add*.
3. **The order counts.** If two haks have the same file, the upper one wins. The arrows move them.
   A newer file has come for a hak that you use? Put it over the old one and press *Read again*: its things have their new names and looks, and the module stays open.
4. **Take these.** Its creatures, things, doors and items are in the palette now. With *New area* you can choose its tileset, and in such an area *Ground* and *Buildings* have what that tileset offers.

The cross takes a hak out again, and **Undo** does it, too. If an area stands on the ground of a hak, that hak can't go: nobody could open the area any more.

**What is in it?** *Look*, beside a hak of the module, lists its files. It says which of them stand for one of the game's, and which don't count because a hak above has the same file. Both matter when a look of one pack disappears after you add another.

### One that you fill yourself

You have a model from Blender, a picture, a sound or a table, and the module shall use it:

<div align="center">
<img src="../../docs/images/toolset_ownhak.webp" alt="The window A hak of your own: a field for its name, below it a frame with the words Drop files or a whole folder here. Four files were dropped. Two go in, and beside the other two stands why they stay out: a name that is too long, and a packed file. The button says Put 2 files in" width="62%">
</div>

1. **Haks**, and then **New hak**. Give it a name, or keep the one that stands there.
2. **Drop your files into the frame**, or a whole folder, or press *Choose files*. What the game can't read stays out, and you are told why: a name has up to 16 letters, digits and underscores.
3. **Put them in.** The hak is made, and this module gets it above the others.

Later, *Look* beside it has *Put files in* for more, and a file with the same name takes the place of the old one. Tick files, and *Take out* removes them. Each time a copy of the hak as it was stays among the backups.

**Something out of somebody else's hak?** *Look* into it, tick what you want, and *Copy into a hak of my own*. Their hak stays as it is. Ask them first whether you may pass it on.

**For an agent:** `make_hak("my_things", files=["C:/models/lamp.mdl", "oak > lamps.2da"])`, `make_hak("my_things", remove=["old.tga"])`, and `look_in_hak("oak")`.

### Models made ready for the game

A model from Blender is a long text. The game reads it, but each time it has to work out the rest: the light at every corner, which face lies beside which, how far the thing reaches. Aurora has *Build > Compile Models* for that, and here it is one button:

1. **Haks**, and *Look* beside a hak of your own.
2. If models in it are text, there is a button that counts them: **Make 12 models ready**. Press it.
3. The window opens again without the button, or with the number of those that stay as text. The message tells how many were made ready, and why one stays. The game reads those, too.

<div align="center">
<img src="../../docs/images/toolset_models_ready.webp" alt="A hak of one's own is open: 3 files, two tables and the model mill.mdl. Above the list stand a search and the buttons Put files in, Take out, Copy into a hak of my own, and Make 1 model ready." width="85%">
</div>

The hak as it was stays among the backups. That matters if you want to change a model in Blender later: **keep your own files**, for a model that is ready is no text any more.

| What | What becomes of it |
|---|---|
| Things, creatures, clothes that bend with the body, cloth and hair that swing, water with waves | Ready |
| Tiles with their walk map, lights, fire and smoke | Ready |
| Tilesets from the tile maker | Stay text, so that you can go on changing them |
| A model that moves like another one which isn't in the game or your haks | Stays text, and the message names the missing one |

**For an agent:** `make_hak("my_things", files=["compiled"])`, or in one go with new files: `make_hak("my_things", files=["C:/models", "compiled"])`.

**Nothing new in the palette?** Then the hak only brings looks, and nobody made a creature or a thing from them. Put any placeable somewhere, and choose the new look under *Appearance Type* at the right.

[Haks, your own and others'](haks.md) tells how to look into one, find out what is broken in it, and make your own.

## Change a table

Most of what the game knows stands in tables, the `.2da` files: how fast a troll walks, what a feat asks for, which model a chest has. You can read and change them as you would a sheet.

1. **Haks**, and then **Tables**. Type its name or what it is for, such as *feats* or *placeables*. Those that a hak of this module changes come first.
2. **Find the row** with the line above the table. *Changed* leaves only the rows that are other than in the game, and what is other in them is green.
3. **Click on a cell.** At the right stands what the whole row means in words, with what is broken in it. Above the table stands what this column is for.
4. **Type.** Enter keeps it, Esc doesn't. The arrows go from cell to cell, Delete empties one, and an empty cell shows a dot.
5. **The first time** you are asked for a name: your changes go into a hak of your own, which this module gets above the others. The game's tables and the haks of others stay as they are.
6. **Something new**, such as another look for a placeable? Choose a row that is much like it, press *New row like this*, and change what shall be other. It takes the first row that is free for you.

<div align="center">
<img src="../../docs/images/toolset_tables.webp" alt="The table placeables with the four rows that have chest in them, each cell below its heading. Row 37 is chosen, and at the right stands what its label, its model and its light mean" width="100%">
</div>

*Take it back* undoes your cells one by one, as long as the table is open. The *Undo* at the top is for the module, and a hak is a file of its own.

**It doesn't show?** The game reads its tables when a module begins, so load it anew. And whoever plays with you needs your hak, too: [Play it with friends](friends.md).

**For an agent** the same is `read_2da`, `study_2da` and `change_2da("placeables", [{"row": "new", "copy_of": 12, "set": {"Label": "Mill"}}], "yard_own")`, and then `add_haks`.

## Change a tileset

The ground, the cliffs and the houses of an area are pieces of ten meters, and one file says of each what it is: which ground lies at its corners, where a road leaves it, where its doors are, and which pieces are a temple together. That file is five tables here.

1. **Haks**, and then **Tilesets**. Choose one, such as *Rural*.
2. **Five tabs** stand above the table: *Tiles* are the pieces, *Groups* the buildings, *Grounds* what one can paint, *Rules* what a brush does where two grounds meet, and *General* what counts for all of it, such as how high a step is.
3. **Click on a row**, and at the right you see that very piece, or the whole building, with each word about it below.

<div align="center">
<img src="../../docs/images/toolset_tileset.webp" alt="The tileset Rural with the tabs Tiles, Groups, Grounds, Rules and General. In the table of the groups the temple is chosen: three rows of two tiles. At the right stands the whole ruined temple, and below it what its name, its rows, its columns and its tiles mean" width="100%">
</div>

4. **Type** what shall be other, as in every table. It is looked at before it is written: a tile without a model, a ground that this tileset doesn't have, or a group with too few tiles would break an area, and you are told which it is.
5. **A building of your own** out of pieces that are there: choose one of the same size in *Groups*, press *New row*, give it a name and the numbers of its tiles, row by row from the south west. It stands in the palette of the ground then.
6. **A tileset of your own?** Press *New tileset*, and give it a name. It begins as a copy, so you can change what you like, and the areas that are made of the old one stay as they are.

Nothing is ever taken out of a tileset, for areas count its tiles: take away one, and every house behind it would be another. New houses from Blender, another color for the grass and a world from nothing are in [Tilesets, changed and new](../libraries/tilesets/study/tilesets.md).

**For an agent** they are tables, too: `read_2da("ttr01 groups", contains="temple")`, and `change_2da("ttr01 groups", [{"row": "new", "set": {"Name": "Twin barns", "Rows": 1, "Columns": 2, "Tiles": "138 139"}}], "my_things")`. The parts are `tiles`, `groups`, `grounds`, `rules` and `general`. A copy is `change_tileset(base="ttr01", hak="my_things", code="myr01", title="Lantern Meadow")`.

## Write your module's own texts

A table has no room for a sentence. Where players read something, such as the name of a race or what a spell does, it has a number, and the text stands in a file of its own, the talk table (`.tlk`):

<div align="center">
<img src="../../docs/images/toolset_talktable.webp" alt="The talk table of a module: eight texts, each in a row with its number, such as Frost dwarf, Ice burst and Keeper of the Ember Road. The third one is chosen. At the right stands all of it, its number for the tables, and that row 1 of racialtypes shows it as Biography" width="100%">
</div>

1. **Haks**, **Tables**, and then *talk table*.
2. ***New text***, and write it in the field at the right. It may have several lines.
3. **Copy its number** from below the field into the table, such as into the column *Name* of your race.

*Shown by* lists every table, area, person and script that shows this text, and a click goes there. As long as something shows it you can change its words, but not empty it.

**The first text makes the file**, named after your module, and the module uses it from then on. Does it use one of somebody else already, such as the CEP's? That one stays as it is. Yours begins as a copy of it, so all numbers mean what they did. Players need the file besides your haks, and *Pack it for players* takes it along.

**For an agent:** `read_2da("talk table", contains="frost")`, and `change_2da("talk table", [{"row": "new", "set": {"Text": "Frost dwarf"}}], "my_rules")`, which says the number of the new one.

## Find any file

What does the wolf look like, which sounds does it have, and does one of your haks change it? Press **Haks**, and then **All files**.

1. **Type a part of the name**, such as *wolf*. The list has all that your module can use: its own files first, then those of its haks, then those of the game. Each line says what it is and where it is from.
2. **Only one kind?** Choose it beside the search: models, pictures, sounds and music, scripts, tables, blueprints.
3. **Click on a line.** At the right you see the picture or the model, hear the sound, or read the script.
4. *From oak, and also in ash* means that two haks have a file of this name. The game takes the one from oak, because it stands higher.

<div align="center">
<img src="../../docs/images/toolset_allfiles.webp" alt="The window All files. The search c_wolf found 65 files: pictures, a model, voices and sounds, each from the game. The model is chosen, and the wolf stands beside the list" width="100%">
</div>

**For an agent** the same is `look_in_hak("all", contains="wolf")`.

## Furnish a room

Here is a storeroom for the tavern, with nothing but the mouse.

<div align="center">
<img src="../../docs/images/toolset_palette.webp" alt="At the left the palette with the word barrel in its search: ten barrels with small pictures, upright, lying, stacked and broken. In the middle a storeroom, and three barrels stand there in a row, the last one in a frame. Below are the buttons Turn left, Turn right, Copy and Take away" width="100%">
</div>

1. **Press *Placeables*** in the bar. There is all that the game brings, all that your module has made and what its haks bring, in the folders you know from the Aurora toolset.
2. **Type** `barrel` into the search. The game has ten of them, and the pictures tell them apart: upright, lying, stacked, broken. Click one. It hangs at your mouse, as large as it is, and beside it stands the spot in meters.
3. **Click three times** along the wall. Three barrels stand there. Press `.` between two clicks, and the next one looks another way.
4. **Esc.** Your hand is empty again, and the last barrel is chosen. Drag it a bit to the left.
5. **Ctrl+D**, and one more click: a fourth one like it, with the same name, the same lock and the same things in it.
6. **Too many?** Delete takes the chosen one away, and Undo brings it back with all that was in it.

Each click is a step of its own for **Undo**, however quickly you click. A door goes into the nearest free doorway by itself.

### See it large before you take it

A picture beside a name is small. The **eye** at the end of the row shows the same thing large in the middle, with its size in meters.

<img src="../../docs/images/toolset_large.webp" alt="At the left the palette with the word statue in its search, each row with a small picture and an eye at its end. The eye of the Sphinx Statue is pressed, and the statue stands large in the middle on a grid, with its size in meters below its name" width="100%">

- **Turn it** by dragging, and go closer with the wheel. *Day*, *Dusk* and *Night* below show it in another light.
- **Press the eye of another one**, and you see that one. So you go through ten statues without placing one.
- **Click its row**, and your area is there again, with the statue at your mouse. **The same eye once more** only brings the area back.
- With the keys: the arrows go up and down in the list, **V** shows the one where you are.

It works for creatures, placeables, doors and items: the game's own, those of your haks and yours.

While you only look, the toolset gets ready what your next step needs: the tables of the game, the ground of the area, and the creatures of an encounter that is in your hand. So the first thing you put somewhere is there almost as quickly as the tenth. It gives way as soon as you click or type, and it rests while a game runs or your agent builds.

## Listen before you take it

A round button with a triangle plays something, and a second click ends it. Only one sound plays at a time, and to listen takes nothing into your hand.

<img src="../../docs/images/toolset_hear.webp" alt="Three views. The palette of sounds: Animal Cries, Crow Caws, Campfire and Whispers, each with a round play button, and the crows are playing. A sound in a hall is chosen: Hear it, with a button for each of its two files. The list for Music, Day, with a play button before each piece" width="983">

- **In the palette** each sound has one at its right end.
- **Choose somebody or something in the area**, and *Hear it* shows all that it can be heard with: hello, the battle cry and the cry of pain of a guard, or how a chest opens and closes. A voice with several cries plays another one with each click.
- **In the long lists** for a *Sound Set*, for the *Music* and for the *Ambient Sound* of an area each row has one. So you go down the voices until one fits, and click on its name then.

**For an agent:** `find_sounds("crow")` puts what it finds on the preview page, where the user listens and takes one. `find_sounds("voices of a gruff dwarf")` does so with whole voices, and `{"Sound Set": "Dwarf, Male, Older, Grouch"}` gives one to somebody.

### Hear a whole area at once

A tavern has its music, a murmur in the background, a fire in one corner and a barrel that drips in the other. How do they sound together?

<img src="../../docs/images/toolset_hear_area.webp" alt="A tavern seen from above in our toolset. The button Hear it below the picture is pressed, and a line under the name of the area says: Tavern 2, Tavern Rowdy, Hearth fire, right here" width="100%">

1. Show the area and press **Hear it** below the picture. Music, background and placed sounds play at once.
2. **Go closer to something**, and it gets louder. What lies to the left of the picture is heard on the left. Between its inner and its outer radius a sound fades, and beyond the outer one it is silent.
3. A line under the name of the area tells what you hear right now and how far away it is: *Tavern 2 · Tavern, Rowdy · Hearth fire, right here*. For something farther off it says the meters.
4. **Day and night:** press *Night* or *Dusk* below the picture, and you hear what is set for the night.
5. **Change something while it plays:** a volume, a radius, the place of the fire. You hear it at once, and the music doesn't begin anew.

Press the button once more, or show something else, and it is quiet. Is it silent from the start? Then the area has neither music nor sounds: music and background are on its tab *Audio*, and sounds are placed from the palette.

> What creatures say and what doors and spells sound like isn't in it, for that comes from what happens in the game. Your own volume settings in the game change the mix, too.

**For an agent:** you have no ears, but the person has. The same button is on the preview page (key **S**), so ask them to press it. `review_area` tells you in one line what is heard where.

## Move a whole camp at once

You placed a fire, five tents and seven people, and the camp should stand on the other side of the road.

<div align="center">
<img src="../../docs/images/toolset_many.webp" alt="Twelve things in a tavern are chosen: the innkeeper, stools, candles, tankards and a table have golden rings and frames. At the right stands 12 chosen, with the buttons In one row, Evenly apart, Face one way, Mirror and Keep as a set, and the names with a cross each" width="75%">
</div>

1. **Hold Shift and drag a frame** around it. Whatever stands in the frame is chosen. A click with Shift or Ctrl adds one more, or takes one out again. In the list of the module at the left that works, too.
2. **Look at the right side.** All of them stand there by name. The small cross leaves one out.
3. **Drag one of them.** The others come along, and each stands on the ground where it arrives.
4. The keys **,** and **.** turn the whole camp around its middle, tents and people included.
5. **Ctrl+D** hangs a second camp at your mouse. **Delete** takes all of it away.

However many they are, it is one step: a single **Undo** brings everything back. Doors stay in their doorways.

## Keep a camp, and place it again

A laid table, a camp with its fire and its guard, a market stall with all its goods: arrange it once, and keep it as a set.

<img src="../../docs/images/toolset_sets.webp" alt="At the left the palette with Your sets and in it By the kegs: 3 placeables. In the tavern the three kegs hang at the mouse, and the line below says: Click where By the kegs shall stand, the keys , and . turn it" width="100%">

1. Choose all that belongs to it: *Shift* and the mouse draws a frame, *Ctrl* and a click adds one more.
2. **Keep as a set**, at the right, asks for a name.
3. From then on it stands in the palette under **Your sets**, in every module that you open. Click on it, turn it with **,** and **.**, and click where it shall stand. One *Undo* takes all of it back.

What people wear and say comes along, and so do your own blueprints and scripts. If the other module has something else under the same name, the new one gets a free name, and all that speaks of it follows. Doors stay out, for they hang in the doorways of their house. The × at the end of its row takes a set away; what was placed from it stays.

**For an agent:** `store("give", "camp = Old Mill > TENT, FIRE, GUARD at 30, 41")` keeps it, `store("take", "camp at Harbor 30, 20, facing 90")` places it, and `store("look", "sets")` lists them.

## Set tables in a row

Six tables stand in the taproom as they fell. Choose them with **Shift** and a frame, and five buttons at the right put them in order.

<div align="center">
<img src="../../docs/images/toolset_rows.webp" alt="Three kegs in a tavern stand in one straight row, each in a golden frame. At the right are the buttons In one row, Evenly apart, Face one way and Mirror, and below them the three names" width="85%">
</div>

- **In one row:** all of them stand in one line with the one you chose last. That one stays where it is.
- **Evenly apart:** the first and the last stay, and the gaps between the others become the same.
- **Face one way:** all look where the last one looks, such as the guards at a gate.
- **Mirror:** left becomes right, for the other side of a throne room. Copy them first with **Ctrl+D**.
- **In a circle:** they stand around their own middle with the same gaps, and all look at it. That is for seats around a fire.

<div align="center">
<img src="../../docs/images/toolset_circle.webp" alt="A campfire in a cave, twice. At the left two logs and three bed rolls lie around it as they fell. At the right they stand in a circle around the fire with the same gaps. Beside it are the five buttons, the last one is In a circle" width="95%">
</div>

Each is one step with one **Undo**. Whatever stands on a slope stays on the ground.

**An agent** names several things of one area with a semicolon between them, and gets the same row. The last one stays, and other settings beside it count for each of them:

```python
set_properties("Taproom > TABLE_1; TABLE_2; TABLE_3", {"Arrange": "in one row, evenly apart"})
set_properties("Smugglers Cave > LOG_1; LOG_2; BED_1; BED_2; BED_3", {"Arrange": "in a circle"})
set_properties("Hall > GUARD_1; GUARD_2", {"Arrange": "facing one way", "Plot": True})
```

## Fix something in its place

The throne stands just right, and from now on nobody shall push it aside by accident, neither you nor your agent:

<div align="center">
<img src="../../docs/images/toolset_fixed.webp" alt="The list of a cave: beside Campfire and Chest stands the word fixed. A menu is open at the chest, with Words over it, What lies in it, Lock it and Let it be moved, and below them Turn left, Turn right, Higher, Lower, Copy and Take away" width="60%">
</div>

1. Press the right mouse button on it and choose **Fix it in place**. In the list at the left it says *fixed* from then on.
2. The mouse can't drag it any more, and the keys don't turn, raise or delete it. The window says why. Its name, its lock or what lies in it can be changed as before.
3. **Let it be moved** in the same menu lets it go again.

With several chosen, the tick *Fixed in Place* on the tab *Location* of each does it. If one of several is fixed, it stays, and the others move. A copy of it is free.

The mark is in the module, so it counts for everybody who works on it. The game doesn't look at it.

**For an agent** it is `set_properties("Hall > THRONE", {"Fixed in Place": True})`. Whoever asks to move it gets a refusal which says that somebody wants it to stay, and only the user's word lets it go.

## Where can people walk?

<div align="center">
<img src="../../docs/images/toolset_walk.webp" alt="A whole tavern seen from above with its walls cut off. The floors are green where somebody can walk, and not where tables and shelves stand" width="60%">
</div>

Tick **Where one can walk** under **Show**. The ground turns green where people get to from where they come in. **Red** is ground on which somebody could stand, but no way leads there: a door is missing, or a room was forgotten, as here at the left. Furniture isn't counted, so look yourself whether a table blocks a door.

## Walk the camera with the keys

As in the Aurora toolset and in Moonglow, and nothing is chosen or moved by it. Hold a key as long as you want to go on:

| Keys | What the camera does |
|---|---|
| **W** **S**, or up and down | Goes on, and back |
| **A** **D**, or left and right | Goes to the side |
| **Q** **E** | Turns around what is in the middle |
| **+** **-** | Comes closer, and goes back |
| **Page Up** **Page Down** | Looks from higher up, and from lower down |
| **Shift** with any of them | Three times as fast |
| **F**, **Home** | Goes to what is chosen, and shows all of it |

Two at once work, too: W and E walk around a house. W, A, S and D are four keys beside each other on every keyboard, whatever is printed on them. In the lists at the left the arrows and the Page keys go through the rows, as always.

**H** takes the lists and the bar away, so that only the picture is left. What was chosen stays chosen.

## All of it without a mouse

Whatever the mouse does in the picture, the keys do as well. A white cross lies on the floor, the arrows move it, and the space bar is the button of the mouse. Beside the cross you read what it points at, and where that is.

<div align="center">
<img src="../../docs/images/toolset_keys.webp" alt="The tavern The Copper Kettle in the window of the toolset. A throne of stone stands on the carpet in the middle of a white cross, and beside it is written Throne: 58.5, 64.0. The line below says that the arrows move it, and that Enter puts it there" width="90%">
</div>

**Put a throne into your tavern, for example.** Press **P** for the palette and **/** for its search, and type "throne". Go down to it with the arrow, and press **Enter**: it hangs at the cross, and the keys are in the picture. Move it with the arrows, turn it with **,** and **.**, and put it down with **Enter**. It stays in your hand for the next one, until **Esc** brings you back to the list.

| Keys | What they do |
|---|---|
| **M** | Lays the cross into the picture, at what you have chosen or in the middle. Once more, or **Esc**, and it is gone |
| The arrows | Half a meter, or one step of the grid if you have set one. With the ground in your hand it is a whole tile |
| **Shift**, **Ctrl** with an arrow | Five times as far, and only 10 cm |
| **Space** | Chooses what is there. **Shift+Space** adds it to what is chosen |
| **Space** held down, and the arrows | Takes it along, until you let go. **Esc** before that, and it stays where it was |
| **Shift+Space** held down, and the arrows | Draws a frame around several things. With something from the palette in your hand it scatters many of it |
| **Enter** | Puts down what is in your hand |
| **Shift+F10** | The list of all that you can do with what is there |

- **A trigger or an encounter:** a press of the space bar for each corner, and **Enter** at the end. **Backspace** takes the last corner back.
- **Water, a hill or a road:** the space bar paints where the cross is. Hold it down, and go along with the arrows.
- **The way from here to there:** *Show*, *Measure a way*, and the space bar for each corner.
- **The camera** still goes with **W A S D**, and it comes along when the cross nears the edge.
- **Up is always away from you**, and always along the edges of the tiles, however the picture is turned. So your steps stay on whole meters.

As soon as you move the mouse, the cross is gone and the mouse does the work. You don't have to learn these keys: **Ctrl+K** lists what you can do now, and *Point with the keys* is in it.

## Two areas beside each other

The cellar shall have the same shelves as the shop above it, or you compare two seasons of one village. Look at the one area, then choose the other, and press ***Another beside it*** below its name:

<div align="center">
<img src="../../docs/images/toolset_beside.webp" alt="The window with two pictures beside each other. At the left Millbrook in green grass, at the right Millbrook in Winter, the same village in snow. Above the right one stands which area it is, with Swap and Close" width="100%">
</div>

- **Work in both.** Click, move, turn and place things in either picture. The list at the left and the settings at the right are for both.
- **From one into the other:** choose something, **Ctrl+C**, **Ctrl+V**, and click in the other picture. **Ctrl+X** moves it there.
- What you take in the palette hangs at the mouse in both. Ground and buildings go into the left one, for each area has its own tileset. ***Swap*** lets the two change places.
- Above the right one you choose which area it is. Pull at the line between to make one of them wider.
- *Undo* knows the steps of both.

**H** hides the lists around, and each picture gets more room. It needs a wide window, so it isn't there on a phone.

## Hide what is in the way

Forty barrels stand in front of the trigger you are looking for. **Show**, at the right end of the row below the picture, takes them out of your sight for a while.

<div align="center">
<img src="../../docs/images/toolset_show.webp" alt="The tavern with its walls cut off at 2 meters, and over it the panel Show: creatures, placeables and doors, each with a tick and how many there are. Below: Where one can walk, Cut off what is higher than with 2 m chosen, move in steps, turn in steps, Measure a way, Full screen, Where players begin and Map" width="75%">
</div>

- **Take the tick away**, and that kind can neither be seen nor clicked, and no frame catches it. Nothing changes in your module. As long as something is hidden, the button says so.
- **Shadows** and **Fog** are there as players see them, in *Day*, *Dusk* and *Night*. Take the tick away to see through. *Bright* has neither.
- **Tile edges** draws the grid of the tiles over the ground, ten meters each way.
- **Move in steps of** 1 m or 5 m, and rows of tables and fences stand straight. *Free* lets go of the grid.
- **Turn in steps of** 90°, and `,` and `.` make a quarter turn each time.
- **Where players begin** takes you to the spot where somebody enters your world first.
- **Full screen** gives the area all of your monitor. Esc ends it.
- The lists at both sides can be **wider or narrower**: drag the line between them and the area. A double click on it makes it as it was.

What you have chosen stays in sight, even if its kind is hidden, so you always see what you move.

**Walls and roofs in the way?** *Cut off what is higher than* takes all above 1, 2, 3 or 6 m out of the picture, so that you look into the rooms. The button says so, and the module stays as it is.

<div align="center">
<img src="../../docs/images/toolset_cut.webp" alt="A tavern seen into from above, its walls cut off at 2 meters: a long table with the innkeeper behind it, two more people, stools and a smaller table. The button below says Show (cut at 2 m)" width="60%">
</div>

**The whole area stands the wrong way round?** Choose the area, and *Turn all of it* at the right turns its ground with all that stands on it. **Undo** takes it back.

<div align="center">
<img src="../../docs/images/toolset_turned.webp" alt="Two views of the same tavern with its walls cut off: at the left as it was, at the right after a quarter turn to the right, with all rooms and all that stands in them" width="100%">
</div>

## How far is it, and how does it look from above?

A player shall need a minute from the gate to the tower, but do they? **Show**, then **Measure a way**: click the gate, each corner of the road and the tower. At the mouse stands how long the way is and how many seconds somebody
runs it: `38.4 m, all of it 121.0 m. Running: 30.3 s`. Backspace takes the last corner back, and Esc ends it. With *Move in steps of* the corners keep to the grid.

**Map**, in the same place, shows the whole area straight from above with north at the top, in the light that you have chosen, and **Save the picture** keeps it: for a handout to your players, or for your notes.

<img src="../../docs/images/toolset_ruler.webp" alt="A golden line runs over the floor of a tavern, and beside the mouse stands how long this part and the whole way are, and how long somebody runs it" width="100%">

Nothing of either is written into your module.

**For an agent** `area_map` tells ways and distances, and draws the area in letters. Asked for a map to hand out? `area_map("Copper Kettle", picture_too=True, seen_from="above", people=False)` makes the same picture without anybody on it, and says in which file it lies.

## A barrel on top of the crate

Things stand on the ground when you put them somewhere. A candle belongs on the table, a shield on the wall and the second barrel onto the first:

<div align="center">
<img src="../../docs/images/toolset_raised.webp" alt="A tavern with a barrel in a golden frame that hangs in the air above a crate. A line goes from it down to the floor, and beside it stands Barrel: 1.17 m above the ground. Below are the buttons Turn left, Turn right, Higher, Lower, Copy and Take away" width="80%">
</div>

1. Choose it, hold **Alt**, and drag it up. A line goes down to the ground, and at the mouse stands how high it is.
2. Let go, and it stays there. It is one step for **Undo**.
3. Drag it down again, and near the ground it settles by itself.

*Higher* and *Lower* below the picture do the same by 10 cm for each press, and so do **Alt+Page Up** and **Alt+Page Down**. They are there for a finger, and for a Linux on which Alt and the mouse move the whole window. Several that are chosen go up together, each as far as the others.

Who moves the thing over the ground later keeps its height. Below the ground works as well: a rock that is half in the earth looks as if it had always been there. People, monsters and doors aren't raised, for the game puts them where they can walk.

**For an agent** it is `set_properties("The Copper Kettle > Barrel", {"Z": 1.1})`, in meters above the ground.

## Lock ten chests with one click

<div align="center">
<img src="../../docs/images/toolset_shared.webp" alt="Two kegs in a tavern are chosen and have golden frames. At the right stand both by name, and below them the tabs Basic, Lock, Trap, Scripts and Advanced. Locked has a tick" width="80%">
</div>

Choose them as above. Below their names stands **what all of them have**: a lock, a trap, a script, a description. Change it once, and it counts for each of them, as one step with one **Undo**.

- A field that isn't the same in all of them says *different*. It stays so until you write something into it.
- Where they stand, what lies in them and what somebody wears are matters of each one. Click its name to see it alone.
- Chests and people together show only what both have, such as their scripts.

**An agent** doesn't choose them one by one. You say *"lock every chest in the cellar, but not the old one"*, and it says the same to the module, without looking up a single tag:

```python
set_properties("Cellar > every chest but the old one", {"Locked": True, "Open Lock DC": 20})
set_properties("Hall > all creatures in room 3", {"Plot": True})
set_properties("Hall > everything within 8 m of the well", {"Remove": True})
set_properties("everywhere > all placeables", {"Static": True})
```

The words are looked for in names, tags and blueprints, and a room can be said by its number or by what it is: *in the kitchen*. The last line makes a large module lighter for the computers of your players. Whatever they open, use or talk to is left
out by itself, and the answer names it. If one of them can't be changed, none is.

## Give somebody a sword, a feat or a trick

Ada guards the gate now. She needs a sword, she should strike twice, and once a day she may breathe acid.

<div align="center">
<img src="../../docs/images/toolset_choices.webp" alt="Three views of the right side. Feats and Spells: the feat Armor and the ability Cone of Acid, 2 a day, each with a cross, and a button Add below. Inventory: the right hand holds a longsword, the chest wears a dark green robe, all other places say nothing. Properties of the robe: 1d6 cold damage and haste." width="85%">
</div>

1. **Click her** and open the tab *Inventory*. Each place on the body has a line of its own.
2. **Click the line *Right hand*.** The list has only what a hand can hold, from the game, your haks and your own items. Type *sword* and click one. The cross takes it off again. What she only carries stands below, under *Carries*.
3. On the tab *Feats and Spells* press **Add** below *Feats* and type a part of the name. Whoever needs a feat to hold a weapon gets that one by itself.
4. ***Special Abilities*** are what somebody does like a spell. Each click on the same one is once more a day.
5. **Choose the spells of a mage, a priest or a bard** on the same tab, see [below](#choose-the-spells-of-a-mage).
6. **Give an item powers.** Open *Blueprints* and *Items* in the list of the module, click yours, and on the tab *Properties* press **Add**: first the power, then how strong it is. The list has only what this kind of item can have, so a robe gets no arrows.

All of it is an undo away, step by step. The powers belong to the blueprint of an item: one that lies in an area already shows them and keeps them as they are.

## Choose the spells of a mage

The old mage of the tower fights with fire and nothing else. The levels gave him *Light* and *Sleep*, because the game recommends them.

<div align="center">
<img src="../../docs/images/toolset_spells.webp" alt="At the left the list Spells with the search word fire: Fireball level 3, Wall of Fire level 4, Firebrand level 5, and below them stronger ones such as Empowered Fireball level 5. Under it a message: All places of level 5 were taken, so Summon Creature V went for it. At the right his spells with a cross behind each, and how many places of each level are taken." width="90%">
</div>

1. **Click him**, open *Feats and Spells* and scroll to *Spells*. Each has a cross that takes it away.
2. **Press *Add* and type a part of the name.** The list has only what his class casts at his level. A click on the same one again, and it is there once more a day.
3. **Is there no place left, another one goes for it**, and a message says which. What is there more than once goes first. *Undo* brings it back.
4. **Stronger ones stand further down:** *Empowered Fireball* takes a place two levels higher, and the feat for it comes along by itself.
5. **How many places there are** stands below the list, for each level. More levels and a clever head bring more: *Classes* and *Statistics*.

A bard and a sorcerer know their spells by heart, each once. Whoever has no class that casts can still do it as a *Special Ability*, as often a day as you like.

## Find a word, and change it everywhere

You called the place *Old Mill*. Now it is the *New Mill*, but the name is also in a sign, in three talks, in the journal and in a script.

<div align="center">
<img src="../../docs/images/toolset_search.webp" alt="At the left the search with the word gold: two scripts, and below them In texts and scripts, six places in lines of scripts. In the middle the question Replace everywhere: these words, gold, are these from now on, silver" width="100%">
</div>

1. **Type it into the search** at the left. First comes what is called so. A moment later, below *In texts and scripts*, come the places where it is written: descriptions, what people say, the journal, tags, variables, comments and lines of scripts.
2. **Click one.** The talk opens at that line, the script with that line marked, the chest with its settings.
3. **Replace** asks for the new words and does all of it in one step. The scripts are compiled anew. One **Undo** brings everything back.

- Only whole words change, and only with the same capitals. *cat* stays as it is in *catalog*, and what is left over is told to you.
- A **tag** changes only if it is exactly what you wrote. Then the doors that lead to it and the scripts that look for it follow.
- The names of files stay, and so do your haks.

In a module of 7,000 files the first search takes two seconds and each later one less than half a second.

## Keep somebody you are proud of

You dressed Ada, gave her a sword and a scar, and you want five more like her in the castle.

1. **Click her** and press **Into the palette** below her name. Say what the new blueprint is called.
2. It opens at once, and stands in the palette among your own. Place it wherever you like.

It is as she stands there now, with all that you changed since she was placed. If she wears a coat in a color that no other coat has, the coat becomes a blueprint of its own, too. She herself stays as she is. A trap or an encounter goes into the palette the same way, without its outline: you draw it anew at the next place.

## Make somebody, a sword, a chest or a door of your own

You want the iron door to the vault, and none in the palette is it. Each palette of creatures, items, placeables, doors, shops, waypoints, sounds, triggers and encounters has a button below its list that makes one of your own from a few
questions, like the wizards of the Aurora toolset:

1. Press **Doors** in the bar, and below the list **A new door of your own**.
2. Its name is `The iron door`. Choose which door it looks like.
3. Is it locked? *Yes, and only its key opens it*. The tag of its key is `IRON_KEY`.
4. **Make it**. It hangs at the mouse now: click the doorway where it belongs. It also stays in the palette for the next vault.

<img src="../../docs/images/toolset_own.webp" alt="The window asks about a new door: its name, The iron door, what it looks like, that it is locked and can be picked, how hard the lock is, and the tag of its key" width="100%">

The three that you need most ask for a little more. **It begins as** has a search, for the game alone brings 2755 items, and the small picture shows what you get. If something from the palette hangs at your mouse when you press the
button, the new one begins as that:

<img src="../../docs/images/toolset_newones.webp" alt="Three windows beside each other. A new creature: Berta Millwright, begins as a commoner woman, of level 3. A new item: Ring of the drowned king, with a search for ring that found four and more, what one reads about it, and what one reads before one knows it. A new placeable: The iron chest, with a picture of the chest, that players open it, and how hard its lock is" width="100%">

What each of them asks:

| | They ask | And then |
|---|---|---|
| **Creature** | who it begins as, for looks, clothes and voice; woman or man; class and level; whose side they are on | they hang at the mouse. Hit points, skills, feats and spells follow the class and the level |
| **Item** | what it begins as; what one reads about it, before and after somebody has found out what it is; what it costs more | it hangs at the mouse |
| **Placeable** | what it looks like; whether players look at it, open it, or click it and a script runs; how hard its lock is | it hangs at the mouse |
| **Shop** | whose wares it begins with, its prices, its gold, whether it buys stolen goods | it hangs at the mouse |
| **Waypoint** | its tag, and what players read there on their map | it hangs at the mouse |
| **Sound** | what one hears, how often, when, how loud and how far | it hangs at the mouse |
| **Trigger** | what it begins as, which script runs when somebody walks in, and whether it is a trap | you draw where it lies, and it stays in the palette for the next corridor |
| **Encounter** | *I draw on the ground*: who comes, how many, and whether they come again | you draw where it lies, and it stays in the palette, too |
| | *I say it in words*: who comes, where, when, and after how many minutes again | they are there at once |

<div align="center">
<img src="../../docs/images/toolset_encounter.webp" alt="The window asks about a new encounter: Where they come, I say it in words; who comes, three bandits; where, at the bar; when; and after how many minutes they come again" width="100%">
</div>

**A place is empty and gray, and the page says that a tileset wasn't found?** Its hak isn't in the folder of your game. The palettes open all the same, and you can make things for them. **Haks**, above, puts the missing one in, and then
the place is there to build in.

**Somebody who stands there shall sell something?** Choose them and press **Open a shop** at the right. Say what they sell, `weapons, armor and ten healing potions`, for which level, how dear, and when it is open. The wares, the
prices and the words of the shopkeeper are made for you.

**For an agent** it is one call each: `edit_blueprint` with `copy_of` for doors, shops and waypoints, `make_sound`, `make_encounter` and `make_shop`. A trap is a `place` with `kind: trigger` and a `set_properties` with
`{"Trigger Type": "Trap", "Is Trapped": true}`.

## Folders of your own in the palette

After a year of building, 400 things of your own lie under *Custom 1*. Give the harbor a folder, and its lamps another one in it:

<div align="center">
<img src="../../docs/images/toolset_folders.webp" alt="At the left the palette: below the folders of the game stands The Black Harbor with 5 things, in it the folders Lamps and Crates and Barrels with small pictures, then For later and New folder. At the right the question for the name of a new folder, already filled with Lamps in The Black Harbor" width="80%">
</div>

1. **New folder** stands at the end of each palette. Write its name. *The Black Harbor > Lamps* makes a folder in a folder, both in one step.
2. **Put things into it:** each blueprint of yours has a **Category** on its tab *Basic*. The new folder is in that list now.
3. **The three dots** at its right give it another name. All that lies in it stays there. When nothing lies in it, they also take it away.

- The folders of the game stay as they are. Yours stand below them.
- A folder holds either things or other folders, as those of the game do.
- They are in the module itself. Whoever works on it with you has them, too.
- **The Aurora toolset has them as well:** they stand in its window *Select Category*, and what lies in them stays there when it saves the module.

**For an agent** a folder is an edit like any other:

```python
edit_blueprint("folder: The Black Harbor > Lamps", "placeable", {"New": True})
edit_blueprint("harbor_lantern", "placeable", {"Category": "The Black Harbor > Lamps"})
edit_blueprint("folder: The Black Harbor > Lamps", "placeable", {"Name": "Lights"})
```

## Draw a trigger or an encounter

Both are a piece of ground, and something happens when somebody walks in. A trigger runs a script or leads to another area. An encounter calls creatures.

<div align="center">
<img src="../../docs/images/toolset_corners.webp" alt="Gull Harbor in the window of the toolset. A frame of four corners lies on the grass by the water, with crossed swords in its middle: an encounter called Goblin Group. Two squares, one left and one right of it, show where its goblins appear. On the right side stands its Creature List with six kinds of goblins" width="100%">
</div>

1. **Choose one** in the palette, below *Triggers* or *Encounters*.
2. **Click its corners**, one after the other. It is done with a click on the first one, a double click or Enter. Backspace takes the last corner back.
3. **An encounter asks once more:** click where its creatures shall appear, as many spots as you like, then Enter. Choose them out of sight. The game takes the one that is farthest from whoever walks in. Without a click it is one spot in the middle.
4. **Say what it does** at the right: the script of a trigger below *Scripts*, who comes below *Creature List*.

If the edges cross each other, you read it while you draw. *Draw it anew*, below the picture, gives one that is there another outline. All else of it stays. With an encounter, Enter at once keeps the outline and only asks for the spots.

If you would rather not draw, say it to your agent: `four goblins ambush the party at the bridge`.

## Shape the ground

A meadow is flat and empty at first. With seven strokes of the mouse it gets a pond, a stream, a road, a wood, a cliff and a windmill.

<div align="center">
<img src="../../docs/images/toolset_ground.webp" alt="A meadow of 8 by 8 tiles in the toolset: a wood in the northwest, a cliff in the northeast, a road across it, and a pond with a stream that runs to the south. A windmill with its barn is at the mouse, and the four tiles where it would stand are marked in gold. Thin lines show all tiles" width="100%">
</div>

1. **Open the palette** with P. *Ground* stands first, with what the tileset of this area has: its terrain, roads, streams and walls, heights, features and groups. Each has a small picture.
2. **Paint.** Choose *Water*, press the left button and drag. With **Shift** it is all between where you began and where you are. As soon as you let go, it is there.
3. **Raise a hill** with *Height*, and draw a road with *Road*. The road finds its own way between two tiles, and climbs where the tileset has a ramp.
4. **Put up a building.** The windmill hangs at your mouse, <kbd>,</kbd> and <kbd>.</kbd> turn it by a quarter. The tiles below it are gold where it can stand, and red where it can't.
5. **Rub it out** with *Take away*.
6. **Too many bushes, or a rock in the way?** *The look of a tile* has three ways. *Another tile that fits* shows the next one with each click, *Mixed* never puts the same twice beside each other, and *Plain* takes rocks and bushes away. The ground and the roads stay as they are.

With a thing from *Placeables* in your hand it is the same: hold **Shift** and drag, and a wood grows along the stroke. Choose it with a frame afterwards and tick *Static*, and it is scenery.

It stays in your hand until Esc, and each stroke is one step for **Undo**. While you paint, the right button turns the picture.

Not every tileset can show everything: there can be no water under a house, for example. Then nothing is changed, you read why, and the tiles that are in the way are red for some seconds.

## Words in color

Above each text that players read is a row of small colors: names, descriptions, map notes and the entries of the journal.

1. **Mark a word** in the box, and click a color. If nothing is marked, all of it gets the color.
2. **Read it below the box**, on a dark ground as in the game.
3. **More** is behind the arrow: twelve other colors, and styles that say what a text is, such as *warning*, *place* or *emote*. The last button takes the color away.

<div align="center">
<img src="../../docs/images/toolset_colors.webp" alt="At the right the settings of Marta, the innkeeper. Above her name and her description stands a row of eight colors. In the description the words silver bell are marked and have just become gold, and below the box the text is shown with one sentence in red and the silver bell in gold" width="100%">
</div>

In the box you see it in words, such as `The <gold>iron</gold> chest`. The game's own signs for it are made when the module is saved. [Words in color](colors.md) has all of them side by side.

## Write a conversation

Marta shall offer a bed, and let the player say no.

1. **Choose Marta**, and press the + beside *Conversations*. It has her name already. Write what she says first, and *Make it*. It hangs on her at once.
2. **Add an answer**, and type it where it stands. Enter makes it. The Insert key does the same, so you can go on without the mouse: what she says then, what the player can answer to that.
3. **Two ways?** *Add one beside it*, or Shift+Insert. Ctrl+Up and Ctrl+Down put the answers in order.
4. **Back to an earlier line.** Copy that line, choose the answer that shall lead there, and press *Paste as link*. It goes on there, and you don't write anything twice.
5. **What hangs on a line** stands at the right, in the tabs you know: when it appears, which script it runs, its sound, its movement, and the quest it writes into the journal.
6. **Play it through** with **Play**: you click the answers as a player does, and the scripts behind the lines run. [Try it at once](#try-it-at-once) says what you read.

<div align="center">
<img src="../../docs/images/toolset_talk.webp" alt="The conversation of Marta Reed, line by line. What she says has a yellow edge, what the player says a blue one. Beside A bed for the night stands: when has_five_gold. Below Soup sounds good the talk goes on at line 1. At the right are the settings of the chosen line" width="100%">
</div>

A copied line brings all with it that stands below. So does Delete, and Undo gets it back.

**A long talk** gets short with the little arrow before a line: what stands below it folds away, and the line says how many those are. The keys - and + do the same. *Fold all* leaves only the beginning, and *Unfold all* brings everything back.

**A line you want to come back to** gets a mark: choose it and press *Mark*, or Ctrl+F2. Its number stands on gold then. **F2** goes to the next mark and Shift+F2 to the one before, as in a script. A mark stays with its words, also when you put other lines before it. Marks are only for you:
they aren't in the module, and they are gone when you close the window.

<div align="center">
<img src="../../docs/images/toolset_talk_marks.webp" alt="A talk about a mill, line by line. The numbers of two lines stand on gold: Bless you, take the lantern with you, and the chosen one, TODO, how much, ask the others first. Above are the buttons Unmark and Next mark" width="80%">
</div>

**Whoever hears it shall be meant?** Put the cursor where the name belongs, and choose it from **Names** above the box: *their first name*, *sir or madam*, *morning or evening*, their race, their class, their god. In the box
stands `Sleep well, <sir/madam>!`, and below it what a player reads: *Sleep well, madam!* When you play the talk through, it is filled in, too.

<div align="center">
<img src="../../docs/images/toolset_names.webp" alt="The last line of the talk is chosen. At the right stands Sleep well, sir/madam in brackets, above it the colors and the list Names, and below it: Sleep well, madam!" width="100%">
</div>

The list is the game's own, with what a hak of yours adds to it. What it doesn't have, players read as `<UNRECOGNIZED TOKEN>`. So your agent hears of it at once: *the game knows no `<sir/lady>`, `<sir/madam>` is one*.

## Work with git

A module is one large file, and git can't look into it. **File > A folder for git** makes a folder of it, with a small text file for each area, creature, talk and script. Now GitHub shows what was changed, and several people can work on it.

<div align="center">
<img src="../../docs/images/toolset_folder.webp" alt="Two windows. A folder for git: the folder D:, our module. New in the folder, by somebody else: the creature Marta Reedwater, the script greet. New in your module: the area The Golden Kettle. Changed by both of you, each in another way: one thing. Buttons: Back, A new module out of it, Take in what is new there, Save it there. Beside it: Both of you have changed the same. The area The Golden Kettle, name. Yours: The Golden Kettle. Theirs: The Copper Kettle by Night" width="100%">
</div>

1. **Save it there** writes the folder. Type another one if yours lies elsewhere, such as in your repository. The window asks once whether it may use it.
2. **Commit it** with git, such as in GitHub Desktop. The toolset never does that for you.
3. **Take in what is new there** after you have fetched what others did. The window has told you before what that is.
4. **Both changed the same thing?** If you gave Marta a sword and your friend gave her a new name, she gets both by herself. Only where both of you have changed the very same, you choose *Yours* or *Theirs*.
5. **Save it there** once more after that, so that your friend gets both, too.

**A new module out of it** is for whoever has only the folder. Your open module stays as it is.

- If somebody else's work lies in the folder and your module doesn't have it yet, nothing is written over it. You read which things those are.
- A comment that you wrote on an area counts as work, too, and comes along.
- Compiled scripts and haks aren't in the folder. Scripts are compiled again when they come in. Haks go to your friends on their own.
- **Undo** takes back all that came in, in one step.

**For an agent** the same is `share_work("save as a folder for git")` and `share_work("take in the folder")`. How several people share a module without git stands in [Build together](../libraries/sharing/study/together.md).

## Light for a single tile

A passage glows red, and nobody knows yet why. Each tile has lights of its own: two large ones for all of it, and small ones for the lamps and fires in it.

<div align="center">
<img src="../../docs/images/toolset_tile_light.webp" alt="A cave in the toolset, dark, with yellow light in two chambers. The tile of the passage between them has a gold frame and lies in red light. At the right stand its settings: First main light red, Second main light none, First light for lamps or fires none" width="100%">
</div>

1. Click the ground with the **right mouse button** and choose *Light and movement of this tile*. Or take the brush of that name from *Ground* in the palette, and click one tile after the other.
2. Click a color at the right. The board has eight hues, each from dark to bright below each other, and *none*.
3. **Several at once:** drag with the brush, or choose one tile and click another one with the right button: *The same for all from the chosen one to here*.
4. ***Movement*** has a tick for each thing that moves by itself, such as the sails of a windmill or the water of a fountain. Without the tick it stands still in the game. In the picture here tiles always do.

As long as a tile is chosen, the picture shows the light as players see it. *Bright* would swallow it.

Not every tile has all of this: a lamp belongs to the tile it was drawn into. You see only what yours has, and of many tiles only those change that have it. For a whole room or cave a ***Mood*** at *Visual* is quicker, such as "torchlight".

**For an agent:** `set_properties("Smugglers Cave > tile 2, 1", {"Main Light 1": "red"})`, or `"Smugglers Cave > tiles 2, 1 to 4, 3"` for all between them. The settings are Main Light 1 and 2, Source Light 1 and 2 for lamps, and Loop 1 to 3 for what moves. A color is a name from the
board, or words such as "dim blue" and "torchlight". Tiles count from 0 in the southwest, as in `shape_terrain`.

## Heights as numbers

A brush raises hills quickly. For a terrace of exactly three steps, numbers are easier. Choose an area whose ground can be raised, such as one in Rural, and press ***Heights***:

<div align="center">
<img src="../../docs/images/toolset_levels.webp" alt="At the left the window Heights of Windy Moor: a table with a number for each corner of the tiles, in the middle a square of threes, around it twos, around these ones, and else zeros. The higher, the lighter. At the right the same moor from above: a hill with three terraces and rocky slopes" width="100%">
</div>

- Each number is a **corner** of the tiles, and north is at the top. One more is one step higher, 5 m in Rural.
- Corners beside each other or across can differ by one. What is steeper gets a **red frame** while you type.
- What you didn't write follows by itself: a single 2 in flat ground gets a ring of ones.
- Where a building stands, the number can't be changed. *Undo* takes all of it back in one step.

**For an agent:** one step does the same: `shape_terrain(area, [{"do": "level", "corners": [[4, 4, 1], [5, 4, 2], [6, 4, 2]]}])`, each corner with its own level.

## Another tileset under it

A finished summer village shall become a winter one. Choose the area and press the name of its ***Tileset***. The list begins with those in which nearly all of it stays:

<div align="center">
<img src="../../docs/images/toolset_winter.webp" alt="Twice the same village from above. At the left it stands in green grass with a road, a stream with a bridge, five houses, a wood and a cliff. At the right all of it is at the same place, in snow, and the roofs are white" width="100%">
</div>

- Roads, streams, hills and buildings stay where they are, each as it looks in the other tileset. So does everybody and everything that stands there.
- Ground with another name follows by itself: Grass is Snow in *Rural Winter*.
- Things keep standing on their ground, also where a hill is lower in the other tileset. Doors go to the doorway of the new house.
- What has no like there is said. A house that the other tileset doesn't have leaves plain ground.
- *Undo* takes all of it back in one step.

A tileset that looks quite different works too, such as *City Exterior* for a village. Then fewer buildings stay. For falling snow choose a ***Mood*** at *Visual*.

**For an agent:** `set_properties("Millbrook", {"Tileset": "Rural Winter"})`, or as the first step before others: `shape_terrain("Millbrook", [{"do": "tileset", "what": "Rural Winter, water as snow"}])`. The words behind the comma say what one ground becomes.

## Who works where

Three of you build on one module, and two change the same tavern on the same evening. With **Tools > Who works where** that doesn't happen:

<div align="center">
<img src="../../docs/images/toolset_crew.webp" alt="The toolset with a tavern of six rooms seen from above. In the tree at the left stands Ben beside the Old Mill, Clara beside the Smugglers Cave, and you beside The Copper Kettle. At the right, below the name of the tavern, is the button I am done here" width="88%">
</div>

1. **Open *Tools > Who works where* and name a folder that all of you reach,** in your network, in a cloud folder or a cloned repository, and how the others know you. You are asked whether the toolset may use that folder: *Always this folder* keeps the names in your tree the next time, too.
2. **Choose an area and press *I work here*.** The others see your name beside it in their tree within a minute.
3. **Somebody is there already?** You are told who, and since when, before your name is put down.
4. ***I am done here*** takes your name away.

It is a list and no lock: everybody can still change everything. If you change something in Ben's area, you are told once that it is his, and an agent tells you before it begins there. In the same window you see all of it at once, also areas that are only planned. How your work and theirs come together is in [Build together](../libraries/sharing/study/together.md).

**For an agent:** `share_work("I work on the harbor")`, `share_work("the harbor is done")`, `share_work("who works where")`.

## Is it spelled right?

A sign with "Tavren" on it is seen by every player, and you have looked past it for weeks. So the toolset looks for you: as soon as you have written a name, a description or an entry of the journal, a word that looks misspelled stands below it, with the one that was probably meant.

<div align="center">
<img src="../../docs/images/toolset_spelling.webp" alt="A barrel in the tavern The Copper Kettle. At the right its description with two misspelled words, tavren and captian. Below it stands each of them with the right word as a button, tavern and captain, and beside it: It is right. Below the picture of the tavern the panel Check lists the same two words, with the buttons Put it right and It is right" width="100%">
</div>

- **Click the right word**, and it stands in your text. *Undo* takes it back.
- **It is right** is for what you made up yourself. That word is never doubted again, in none of your modules.
- **Check**, or F9, looks through all of the module: also the lines of every conversation and the words in your own windows. *Put it right* there mends the word in each place where players read it. Tags, comments and scripts stay as they are, so nothing stops working.

**Where does it know the words from?** From your own game. Its texts have 36,000 different words in English alone, and *Waterdeep*, *beholder* and *longsword* are among them. No dictionary is fetched, and nothing that you write leaves your computer. It looks in each language in which your game is installed, and takes the one that your text is written in.

It would rather be silent than wrong. In five modules that came with the game it doubted 14 of 97,000 words: *seige*, *agressive*, *occassional*, *persistant* and ten more, and each of them is misspelled. For that it lets some pass: a right word in the wrong place, such as *there* for *their*, and a name that is only a little unusual.

**For an agent** it is `inspect_module("spelling")` and `set_properties("spelling", {"Tavren": "Tavern"})`, or `{"Tavren": true}` if it is meant so. *"Look for typos in my module"* is enough for yours to know what to do. It shows you the list first.

## Give a conversation to a proofreader

Your talk has sixty lines, and a friend shall translate it, or your word processor shall look for mistakes. Choose the conversation itself in the tree, and press **As a text**.

1. **Write it out** gives you a text file. Each line of the talk stands behind its number, `>` is what the player says, and colors have their names.
2. **Change the words** with any program. A new number adds a line, such as `[1.3]` below `[1.2]`. Leave the other numbers as they are.
3. **Read one in** takes it back. Only what is other changes, you read how many lines that were, and one **Undo** takes all of it back.

<div align="center">
<img src="../../docs/images/toolset_textpage.webp" alt="The window the_bed as a text, with the buttons Write it out and Read one in. Below stands the talk: 1, Welcome! Do you want a bed? 1.1, the player says: Yes, please. 1.1.1, Sleep well. And so on" width="86%">
</div>

A line that is missing in the file stays in the talk, so nothing gets lost if somebody sends back only a part. Scripts, sounds and the journal stay where they are, too.

**For an agent** `inspect_module("the_bed.dlg as text")` writes the file and says where it lies, also `"the_bed.dlg as text in German"`. `set_properties("conversation > the_bed", {"Read In": "talks/the_bed.txt"})` takes the changed one in. The file of a translator is never written over: the next one gets a number.

## In more than one language

Your friends play the game in German, and you write in English? Each name, each description, each entry of the journal and each line of a talk has room for both.

1. **Press the small EN** above a text, and choose a language. There are English, French, German, Italian, Spanish, Polish, Korean, Chinese (traditional and simplified) and Japanese. A tick behind one says that there are words in it already.
2. **Write.** What everybody reads so far stands pale in the empty field, so you see what you translate.
3. **Go on to the next thing.** The language stays chosen, for a chest, a person, a quest or a line of a talk. So you can go through a whole module with it. Choose English again when you are done.

<div align="center">
<img src="../../docs/images/toolset_tongues.webp" alt="The quest Rats in the cellar. In the middle its three entries in English. At the right, below the small sign DE, the first two stand in German, and in the empty field of the third the English words are pale" width="100%">
</div>

**A whole conversation** goes faster as a text: choose *In German* beside **Write it out**. What nobody has translated yet stands there in English. A line that you leave so stays untranslated, and the English talk stays as it is whatever comes back.

- **When you change the English words**, the others stay as they were. Look whether they still say the same.
- **For a woman who plays** a language may need other words, as in Polish or French. They are at the end of the same list.
- **A letter that isn't in this language** is refused, and you read which language has it. Polish and the languages of Asia have letters of their own, and the game reads each text with those of its language.
- Nobody has looked at this in the running game yet. The texts are written as the game's files want them, and all ten come out of a file as they went in.

**For an agent** it is `set_properties("Tavern > BARREL", {"Name in German": "Fass"})`, `"10 in German"` for an entry of a quest and `{"Read In (German)": "[1] ..."}` for a talk. `guide("colors")` has the rest. *"Translate the innkeeper's talk into Polish"* is enough for yours to know what to do.

## A whole quest from a few questions

*Rats are in my inn, and I pay 200 gold.* That is a journal with three entries, a conversation, somebody who counts the rats, and the rats themselves. You only answer what is asked.

1. **The + beside *Journal***, or choose somebody who stands in an area and press **Give a quest**.
2. **What shall players do?** Find something that was lost, get rid of somebody, collect several of a kind, bring something, talk to somebody, go somewhere, or bring somebody home. Only what belongs to it is asked.
3. **Who asks for it?** Take somebody from the list. Somebody new is made if you describe them in small letters: *an old hermit*.
4. **What it brings:** gold, experience, a thing, or nothing at all.
5. **More** holds what often stays empty: the name of the quest, their own words when they ask and when they thank, the quest that has to be done before, and from which level on they ask at all.

<div align="center">
<img src="../../docs/images/toolset_quest.webp" alt="At the left the form A new quest: get rid of somebody, Marta Reed asks for it, three rats in The Copper Kettle, for 200 gold and 150 experience. At the right the journal of the quest The Rats with its three entries, and who tells each of them" width="100%">
</div>

**Make it**, and you see the journal. Below it stands what else you should know, such as with which words players ask for the quest. One **Undo** takes all of it back, with the rats.

Everything it made is yours to change: the entries at the right, the lines below *Conversations*, the rats where they stand. *I write it myself* at the top of the list only begins a journal, as in the next part.

**For an agent** it is one sentence for `make_quest`: "Marta Reed wants 3 rats dead in The Copper Kettle, for 200 gold and 150 xp". The form writes the same sentence. `guide("quests")` has all that can be said.

## Write the journal, and sort it anew

A quest is a name and a few entries. Players read one entry after the other in their journal, so each of them says what they know by now.

1. **The + beside *Journal***, *I write it myself*, its name and its first entry. *Rats in the cellar* gets the tag by which scripts and conversations find it.
2. **Write the entries** at the right, below *Entries*. They go up in tens, so that there is room between them. A tick at *Ends the quest* moves it to the finished ones.
3. **Who writes it?** A line of a conversation does, without a script: choose the line, and at the right below *Other Actions* the quest and the number of the entry. In the middle you read beside each entry who tells it.

Has a part of the quest grown into a story of its own? You don't have to write it again:

1. **Cut** the entry, or **Copy** it if it shall stay here, too.
2. **Choose the other quest.** At the end of its entries lies what you have taken, with its number. Change the number if you like.
3. **Put it here.** Colors, all languages and the tick go along, and so do the lines of conversations that wrote this entry. One **Undo** takes all of it back.

<div align="center">
<img src="../../docs/images/toolset_journal.webp" alt="The quest The door behind the barrels. In the middle its two entries as a player reads them. At the right each entry with Copy, Cut and a tick for Ends the quest, and below them entry 40 of Rats in the cellar, with a field for its number and the button Put it here" width="100%">
</div>

A script has its number inside its code, and nobody changes your code without you. If one writes into the quest that you took something from, you read its name: look whether its number is still right.

**Another quest like this one** is *Copy* below its name, or Ctrl+D. It has the same entries, and a tag of its own.

**For an agent** all of it is `set_properties("journal > RATS", {"40 move to": "CELLAR_DOOR"})`, or `"40 copy to"`, and `{"Copy To": "Wolves in the barn"}` for the whole quest. `guide("conversations")` has the rest.

## Let a list write your script

You want a lever that gives 50 experience, but only once for each player? You need no line of code for that.

1. ***Make > A new script***, a name, and then *Something shall happen* below *I choose from a list*. For a line of a talk that is only said sometimes, take the other one.
2. **When?** In a conversation, when somebody uses a thing, steps into a trigger, opens or unlocks a chest, or when a creature dies. And each time, or only once.
3. **Add what happens:** give or take an item, gold or experience, write into the journal, open a shop or a door, bring the player somewhere, let a creature appear, heal, attack, and more. It happens from top to bottom.
4. **But only if:** the player has an item, enough gold, a level, a class or a race, is good at a skill, has come so far in a quest, or it is night. All of these, or one of them. A tick turns one around.
5. **Make it.** The script opens in the editor, already compiled. Press **Try it** to read what it does.

<div align="center">
<img src="../../docs/images/toolset_wizard.webp" alt="The window What shall happen. At the left the chosen parts: says Well done, but only if the player has 100 gold or it is night. At the right the finished script in colors, with a line of explanation above each part" width="100%">
</div>

The script grows at the right as you choose, with a line of explanation above each part. So it is also a good way to learn: change it afterwards as you like. Tags of your quests, shops, waypoints and doors are offered as you type.

**For an agent** the same goes with `make_script`: a choice in braces instead of code. `guide("scripts")` has the list. So a small model on your own computer doesn't have to write code for it.

## Write a script

1. **Begin one** with *Scripts* in the bar, with *Make > A new script*, or with *New* beside the field that shall run it. Say what it is for: an event, a condition of a talk, or a file of functions for others.
2. **Type.** The names of functions finish themselves with Tab, and what a function wants stands above the text. *Functions* has all of them, with what they do.
3. **Save it** with Ctrl+S or F7. It is compiled at once. What is wrong stands below with its line, and a click leads there. What doesn't compile is kept as you wrote it, and the module goes on with the last one that did.
4. **Files that others include** can be changed, too. All scripts that take them in are compiled again, and you read which of them no longer go through.

<div align="center">
<img src="../../docs/images/toolset_script.webp" alt="A script of five lines in the editor, in which a bracket is missing in line 4. The number 4 is red, and below stands: Line 4, Unknown state in compiler. Above the text stands what GetGold wants and what it does" width="100%">
</div>

**A script of the game** hangs on most creatures already. *Open* beside its name shows you its code, in colors. It stays as it is. *Make my own copy* puts the same code under a name of your own into your module, hangs it there instead, and opens it in the editor. If nobody has written the script yet, *Open* begins it under that name.

**A line to come back to?** Click its number, or press Ctrl+F2, and it is marked in gold. F2 goes from mark to mark, Shift+F2 back. Ctrl+P prints the script alone, black on white, with its line numbers.

<div align="center">
<img src="../../docs/images/toolset_marks.webp" alt="A script in which the numbers of lines 7 and 12 are marked in gold" width="60%">
</div>

**Where does that function come from?** Put the cursor on its name and press **F12**, or click it with Ctrl. You land where it is written: in this script, or in one that it takes in, however deep. **Alt+Left** brings you back. If it is one of the game's own, you read what it does. On a line with `#include`, F12 opens that file.
**Shift+F12** looks for the name in all scripts and texts of your module.

**Find and replace** opens with *Find* or Ctrl+F. Enter and F3 go to the next one, *Replace* changes the one that is marked, and *All* changes all of them in one step. A word in small letters is found in capitals, too. Ctrl+/ makes the marked lines a comment, and takes that back. For a word in all scripts and texts at once, see [Find a word, and change it everywhere](#find-a-word-and-change-it-everywhere).

**You already have an editor that you like?** Press ***Other editor***. The script opens in the program that opens `.nss` files on your computer, such as Visual Studio Code or Notepad++.
If your computer asks which one that shall be, choose it once.

<div align="center">
<img src="../../docs/images/toolset_other_editor.webp" alt="The script greet in the window. Of the buttons above it, Save and compile, Try it, Find and Other editor, the last one is lit. A message says: greet opens in your other editor. Each time you save it there, it goes into the module and is compiled" width="80%">
</div>

- **Each save there** goes into the module, is compiled, and is one step for Undo. A mistake is told here, with its line.
- **What changes here** goes into the file, also by Undo or by your agent. Your editor shows it anew.
- **Several scripts** can lie there at once, and you can go on with something else here meanwhile.
- **You closed this window first?** Save in the editor all the same. It comes in when you open the module again.
- **The end:** press the button once more. The file is taken away, and the script is in the module.

If you go on to something else, what you typed is saved. Nothing gets lost, and Undo knows each of these steps.

## Give ten guards the same scripts

You have a guard who behaves just right, with five scripts on it. The next guard shall get all of them, and so shall those in your next module.

<img src="../../docs/images/toolset_scriptset.webp" alt="The tab Scripts of a chest. At the top stands Take all from a kept set, below it the events, of which OnClose and OnOpen have a script" width="42%" align="right">

1. Click the guard, and then **Scripts** at the right.
2. At the end of the list, below **Keep these as a set, called**, type a name such as `Town guards`, and press **Enter**.
3. Click another guard. At the top of its scripts, choose the set below **Take all from a kept set**.

All of its events now have what the set holds, and one **Undo** takes that back. An event that is empty in the set is empty here too. If you choose several guards at once, all of them get it with the same click.

**It fits other things, too.** A door has no *OnSpawn*, so it takes what it has, and you read what was left out. An area and the module itself have such a list as well.

**In another module** the set is there, but it only holds names. If a script is missing there, you read which one, and *Open* beside it begins it. To bring the scripts along, use *Give away as an .erf* here and *Bring in an .erf* there, both in the [File menu](#the-file-menu).

The sets are small `.ini` files in `workspace/script_sets`, with the event names that Aurora uses. A set you no longer want is gone when you delete its file.

**For an agent:** `set_properties("Hall > GUARD", {"Keep Script Set": "Town guards"})`, and `{"Script Set": "Town guards"}` for the others. A single event beside it counts more: `{"Script Set": "Town guards", "OnDeath": "captain_falls"}`. `edit_blueprint` takes both, too.

<br clear="right">

## Choose by the picture

Which of the barrels is *Barrel 02*, and which face is *el f 04*? The lists show it:

<div align="center">
<img src="../../docs/images/toolset_looks.webp" alt="Two lists of the toolset. At the left Appearance Type with the word barrel: an upright barrel, a black one, one that lies and a heap of three, each with its picture. At the right Appearance with the word wolf: a werewolf, a dire wolf, a wolf and a white winter wolf" width="95%">
</div>

| In this setting | You see |
|---|---|
| *Portrait*, of people, placeables, doors and triggers | All faces side by side |
| *Loading Screen*, of an area, a door or a trigger | The whole strip, as players see it |
| *Appearance* and *Appearance Type* | The creature, placeable, door or waypoint itself |
| *Wings*, *Tail*, *Treasure Model* | The piece alone |

1. **Click the setting.** What it is now is marked, with its picture beside it.
2. **Type a part of the name**, or scroll. The pictures come as you get to them, also those of your haks.
3. **Click one.** The change is made at once, and Ctrl+Z takes it back.

A row that keeps its small sign has nothing to be seen: *None*, *Random*, or a line that a hak has only reserved.

**For an agent:** the same tables stand in `read_2da("portraits")` and `read_2da("loadscreens")`, `loading_screen` makes one of your own, and `portrait` takes one of a person you made.

## Shape a face

Everybody in your village has the same nose? Choose somebody and press *Shape the face*.

<div align="center">
<img src="../../docs/images/toolset_faceshape.webp" alt="The window Shape the face: Ada. At the left her head, at the right sliders for the width of the head, the length of the face, the age and more. Below it three times the same Ada: as she was, old with a strong jaw, and young with big eyes and freckles" width="88%">
</div>

1. **Pull at a slider.** There are 33, from the width of the head to freckles. About a second later you see it, in her own clothes and with her own hair.
2. **Pull at the picture** to look at her from the side.
3. **Another person** begins with somebody else, and *As it was* puts all sliders back. A double click puts back a single one.
4. **Keep it.** Only now something is changed: the head goes into a hak of yours, and Ctrl+Z takes it back.

More about faces, hair and beards is in [Faces, hair and beards](../libraries/bodies/study/faces.md).

**For an agent:** the same words do it in one call. `make_person("Ada: face number 12, jaw +70%, nose -30%")` gives exactly the head that the sliders give. Only what you name changes.

## Give somebody something to do

Whoever stands in an area can sit, sweep, stand guard or hammer all day, and go to bed at night. You choose it from a list.

<div align="center">
<img src="../../docs/images/toolset_chores.webp" alt="Three pictures of Rolf in the tavern. At the left he only stands there. In the middle the window What they do: by day he sweeps the floor where he is now, at night he sleeps in the Old Mill. At the right he sweeps with a staff in both hands" width="100%">
</div>

1. **Choose somebody** in an area, and press **What they do** at the right.
2. **By day they**: what the game can show, such as *Sit*, *Stand guard* or *Read*, and below it the [movements that this toolset brings along](../libraries/animations/study/own_movements.md), such as *Hammer*, *Dig* and *Sweep the floor*.
3. **Where**: where they are now, or at something that stands in the area. *Walk a round* asks for two places instead, or goes all around.
4. **At night they**: the same, or something else. *Sleep* in a bed here, or in another area. They walk there by themselves if a door leads there.
5. **Do it** is one step, and *Undo* takes it back. You see them do it in the picture at once.

An empty hand gets what belongs into it, a staff for sweeping or a light hammer, unless you take the tick away. If something can't be done, such as sitting without any free chair, it is said, and what they do instead.

**For an agent:** the button makes the calls that you would make: `make_person(name="Rolf", who="sweeps where he is, at night sleeps in the Old Mill")`, and `make_movement("sweep", who="Rolf")` for the real movement.

## Where does this door lead?

The tavern has a cellar, and so far its door is only a door. In the game a door leads to a tag, and the one on the other side leads back to the tag of the first. You needn't type any of them:

1. Choose the door and press **Leads to**. With the right mouse button on the door it stands in the list, too.
2. Every door, every way out and every waypoint of the module is in it, with its place and where it leads now. Type a word of what you look for: `cellar`.
3. A click on the *Iron door*, and both doors lead to each other. One **Undo** takes both back.

<div align="center">
<img src="../../docs/images/toolset_leads.webp" alt="A window asks Where does Cellar door lead? Below a search stand Nowhere, and then doors and waypoints of four areas, each with its place and where it leads now: Smithy door, Mill Lane at 5, 51, leads to Door to the lane in Smithy" width="80%">
</div>

| You choose | Then |
|---|---|
| A door, or a trigger that is a way out | Both lead to each other |
| A waypoint | Whoever goes through arrives there, and there is no way back: a trap door, a slide, a magic gate |
| *Nowhere* | It is only a door again. The one on the other side still leads here, until you change it as well |

**Two doors with the same tag** lead players to the wrong place, for the game takes the first one it finds. If one of the two has a tag that another thing has as well, or the one that every door of its kind gets, it gets one of its own, after the file of its area: `CELLAR_DOOR_1`.

**For an agent** it is one call: `link_areas("Tavern", "CELLAR_DOOR", "Old Cellar", "IRON_DOOR")`.

## Words that float over a sign

A sign at the mill shall say *The mill is closed.* as soon as a player clicks it. You needn't write a conversation for one sentence:

1. Choose the sign, and press the right mouse button on it.
2. **Words over it** leads you to the line **Popup Text**. Write the sentence there.
3. That is all. The window makes the small conversation, hangs in what begins it, and lets players click the sign.

| It is | When players see the words |
|---|---|
| A sign, a chest, a statue | When they click it. If it holds things, a click opens it instead, and the window tells you so |
| A door | When it is locked and they can't open it |
| Somebody | When they talk to them |

An empty line takes the words off again. Is there a whole conversation already, it stays: nothing is written over it.

**For an agent** it is one call: `set_properties("Mill Lane > SIGN", {"Popup Text": "The mill is closed."})`. For words at a certain moment, such as when somebody steps through a gate, there is `screen_text`.

## A window of your own in the game

A notice board at the crossroads: whoever clicks it reads of the wolves, chooses what they bring along, signs with a name and presses *I will go*. The game can show such windows, with its own frame and its own letters. You draw one here, without a line of script:

<div align="center">
<img src="../../docs/images/toolset_window_parts.webp" alt="A window of the game is being made. On the left side its parts as a list: a picture of a book, the word Wanted, a text about wolves, three options, an input and three buttons. Beside it the window as the game draws it. On the right side the chosen button I will go: it closes the window and runs the script hunt_begins." width="85%">
</div>

1. **Press + beside *Windows in the game***. Give it a name such as `board`, say what stands in its bar, and choose what it begins as: a notice, a question, a letter, a word that somebody has to say, a choice, a picture, or nothing yet.
2. **Click a part**, in the list or in the picture. On the right side you change its words, its color, its size.
3. **Put more in** with the buttons above: Text, Button, Picture, Input, Tick, Choice, Options and more. A new part comes behind the chosen one. *Left*, *Right*, *Up* and *Down* move it, and the window grows along.
4. **Say what a button does.** It closes the window, opens another one, runs a script, or all of that. No script yet? Write its name, and *Open* begins one.
5. **Try it:** press the button at the top right. Now the window behaves as it does for a player: you type, tick and press. Nothing in your module changes, and a line tells what each button would do.
6. **Who opens it?** Choose the sign in the area and set **Opens A Window** on the tab *Advanced*. A trigger has the same line, and then it opens as soon as a player steps in.

<div align="center">
<img src="../../docs/images/toolset_window_tried.webp" alt="The finished notice board in the frame of the game: Notice board of Lantern Cross. A book, the word Wanted in gold, wolves come down from the hills at night, three options, a field to sign with a name, and the buttons I will go, Who else signed? and Not now." width="60%">
</div>

**A row** puts parts beside each other, and a *space* in it pushes the others aside: a row with a space, a button and a space has its button in the middle.

| You want | You take |
|---|---|
| Words that appear for a moment and fade | No window. Your agent has `screen_text` for that, as in [An evening in Salt Harbor](salt_harbor.md) |
| One sentence over a sign | *Words over it*, as above |
| Buttons, a picture, or something to type in | A window |
| Somebody who answers | A conversation. One of its lines can open a window, too |

**What the player filled in** is kept on them as soon as they press a button, under the name of the part. So a script for the password reads `GetLocalString(OBJECT_SELF, "word")` and opens the door.

**Does a script fill in the words?** Write `{gold}` alone into a text, and the script that opens the window sets it.

> The Aurora toolset has nothing for such windows. Here a file `board.jui` lies in your module, and two small scripts with their source open it and listen to its buttons. Your players need no hak for it.

**For an agent** it is two calls, and the user sees the window on the preview page and presses its buttons before anything is made:

```python
set_properties("window > board", {"New": "notice", "Title": "Notice board of Lantern Cross"})
set_properties("Lantern Cross > SIGN", {"Opens A Window": "board"})
```

A whole window as lines, all parts and all settings are in `guide("own_windows")`.

## Treasure that is different each time

The smugglers' chest shall not hold the same potion for everybody. Choose the chest, and on the tab *Basic* look for **By chance besides**:

<div align="center">
<img src="../../docs/images/toolset_chances.webp" alt="A cave with a chest that is chosen. On the right side stands By chance besides: a ruby with 20 %, a potion of cure light wounds with 60 % and a scroll with 20 %, each with a number and a cross. Below: how many at once 2, each is there in 80 % of cases, gold besides at most 100, filled again after 20 minutes." width="85%">
</div>

1. **Add** opens the list of all items, those of the game, of your haks and your own. Type a part of the name and click one.
2. **The number beside it** says how often it comes: with 3 the potion is drawn three times as often as the ruby with 1. The share in percent is worked out for you.
3. **How many at once** is the number of draws. Each one is drawn from the whole list, so the same thing may come twice.
4. **Each is there in % of cases:** with 80, every fifth draw stays empty. So a chest can also be a disappointment.
5. **Gold** lies in it besides: at least half of what you write, at most all of it.
6. **Filled again after minutes** is for a world that never sleeps. The chest fills itself when somebody opens it after that time, and only when it is empty. With 0 it is filled once.

What you put into the chest by hand is still in it, too. If somebody smashes it instead of opening it, the draw is made at that moment. **For somebody who fights** there is the same line: what they have by chance is left behind when they die.

An old script that fills the chest keeps running, for nothing is thrown away unasked. The window tells you so; take the script off on the tab *Scripts* if you want only your own list.

> The Aurora toolset has a window *Item Generator* for this, but it was never finished, and the game does nothing with it. Here a small script does the work, and it is in your module with its source.

**For an agent** it is one sentence:

```python
set_properties("Smugglers Cave > Chest", {"By Chance": "2 of: Ruby, Potion of Cure Light Wounds x3, nw_it_sparscr107; in 80 %; up to 100 gold; again after 20 minutes"})
```

`"none"` takes it off. For treasure that fits the level of a whole area there is `grade`, see [A goblin lair for level five](lair.md), and it leaves a chest with a list of its own alone.

## A close look at one area

The village is built. Does everybody get everywhere, and is there something to see in each corner? Show the area, open **Check**, and press **This area**:

<div align="center">
<img src="../../docs/images/toolset_check_area.webp" alt="Below the picture of a hall the panel Check with the button This area pressed. A close look at Hall finds one fault and one thing to look at: six by six tiles, two creatures, two placeables and two doors, how much of the ground is built or bare, and that nobody can walk to one of the doors" width="80%">
</div>

1. **How much there is:** its size, how many creatures, placeables and doors, and how much of the ground is built, bare, water or trees. With a tileset of the game you also read how much that usually is.
2. **What a player would run into:** a door or a person nobody can walk to, a hill without a way up.
3. **What looks unfinished:** a road that ends in the open, the same tile side by side many times, a large empty field.
4. **A click leads there.** Tiles that are meant turn red for some seconds.

Below it stands what the check of the whole module found in this area. *This area* once more, and it looks at all of it again.

**For an agent** it is `review_area("Millbrook")`, which also says how to mend each of these.

## Try it at once

A script need not wait for the game. Press **Try it**, or F9, and you read what it does, line by line, with the seconds after which it happens: who speaks, who gets what, what stays locked.

1. **Write or change the script** and press F9. It is saved and compiled first. If something is wrong with it, its mistakes stand there instead.
2. **Read what happens.** Things are found by their tags in your own module. If nothing has the tag, you read that, too, which is the most common reason why a script "does nothing".
3. **Ask "What if?"** Nobody can know here whether it is night, how much gold the player has or what the dice show. Each such question stands at the right with what is usual. Give another answer, and it is played again.

<div align="center">
<img src="../../docs/images/toolset_try.webp" alt="A script in which Marta sells a drink for five gold. Below it stands what happens: the player loses 5 gold, One ale, there you go, and after 3 seconds, Another one? Beside it two questions: the gold of the player, 100, and the variable SOLD, 0" width="75%">
</div>

A script of a conversation line that asks something says whether that line would be shown.

> [!TIP]
> Try a seller with 20 gold in the purse of the player, and then with 200.

**A whole conversation** is played in the same way. Choose it, or one of its lines, and press **Play**. They say the first line that may be said, and you answer with a click or a number key:

<div align="center">
<img src="../../docs/images/toolset_talk_played.webp" alt="A talk that is played: the player asked for a bed, Marta Reed answers, and below stands what happens: the player loses 5 gold, Marta remembers it, and two seconds later says Fresh sheets for the guest. Then the answer Good night, and the questions of What if" width="75%">
</div>

- **What an answer does** stands below their words: the gold is paid, the journal has a new entry. It is still true two lines later.
- **The answers that the player does not see** stand below the others, each with the condition that says no.
- **What if** the player had less gold, or came back a second time? Answer it, and the same talk goes on from there.

Your agent reads the same after `write_conversation`, line by line, and which lines nobody comes to.

**Things and people, too.** Choose somebody, a door, a chest or a trigger in an area, and open the tab **Try** at the right:

<div align="center">
<img src="../../docs/images/toolset_cast.webp" alt="The innkeeper is chosen in the tavern. In the tab Try stands what happens to her when Magic Missile is cast: a light is seen at her after one second. Below it the questions: the level of whoever casts it, how far away, whether they are an enemy" width="75%">
</div>

- **What happens at it:** a click on *OnEnter* is a player who steps into the trigger, one on *OnUsed* a hand on the lever.
- **Cast a spell at it.** Type a part of its name, such as `fire`. Your own spells are there like those of the game. You read what it does to exactly this one, and "What if?" asks for the level of whoever casts it, the save, and what the dice show.

What it can't show is how it looks: movements, fights and light are only named. To walk up to somebody and talk to them yourself, press [Play](#play-it-while-it-is-still-being-built).

## Where is it used?

May this key go? Who says this conversation? Choose it, and open the tab **Used**. There stands who carries it, sells it or says it, which door leads there, which script names it, and in which line.

<div align="center">
<img src="../../docs/images/toolset_used.webp" alt="The blueprint of the innkeeper Marta Reed is chosen, and the tab Used is open. She stands in the Copper Kettle, the encounter A late patrol sends her out, and the script closing_time names her in line 3" width="360">
</div>

- **A click goes there.** A script opens at that very line.
- It works for areas, things, blueprints, quests, factions and conversations. For a script the same stands below its text.
- **"Nothing names it" is no permission to delete.** A script can put a name together out of parts, and a hak or a server may know it. So look twice, and remember that **Undo** brings it back.

**For an agent** the same is `inspect_module("uses of guard.utc")`, also with an area, the tag of a quest or somebody's name. `inspect_module("unused")` lists all that nothing names.

## Every value of a thing

The tabs show what people need. A file holds more: values for which no window has a place, and those that another program has written there. The last tab, **Raw**, shows all of them under the names that they have in the file.

<div align="center">
<img src="../../docs/images/toolset_raw.webp" alt="The innkeeper Marta Reed is chosen, and the tab Raw is open. Each value has its name, its kind and a box, such as where she stands. The list VarTable with her two variables is open, and in it the variable beds_left with its name, its type and its value, 4" width="360">
</div>

1. **Choose something:** the module, an area, somebody in it, a blueprint, a quest, a faction or a conversation. Open **Raw**.
2. **Write another value.** It is in the module at once. If it doesn't fit there, you read what would: *it is a byte, so it goes from 0 to 255*.
3. **Open a list** with a click, such as `VarTable`, which holds the variables. **Another** puts one more like it at the end, and the × takes one away.
4. **A new field** at the end of each part asks for its name, its kind and what it says.

> [!WARNING]
> Here nobody holds your hand. A wrong value can make a creature that the game doesn't show. **Undo** takes it back, and **Check** finds much of it.

What would break the whole module is refused: a faction or a tile can't go out of the middle of its list, for everything else counts on its number.

**For an agent** it is `read_fields("hall.git", "Creature List/0")` to look, and `set_properties("file > hall.git > Creature List/0", {"HitPoints": 12})` to change. `{"New": "int: 5"}` makes a field, `{"Remove": "New"}` takes it away, `{"Copy": "VarTable/0"}` adds one more of a list. First look whether a setting with a name of its own does it: those check more.

## In your own words

The palette has thousands of things, and not the one you have in mind? Then say it. You need no agent and no account for that, and nothing goes out of your computer.

1. **Write it** into the field below the palette: `Borin: a bald dwarven smith with a grey beard, in a brown leather apron`. A name before the colon is his name.
2. **Press *Somebody***, and click where he shall stand. After some seconds you see him, with all that he wears.
3. **Not quite?** Write what shall be different below the picture, such as `a red beard`, and press **Send**. Words that weren't understood are named, so that you can say them another way.
4. **Make it.** He stands in the area, and Undo takes him away again.

*Something* makes a placeable, a weapon, armor or clothes with a look of their own. *Furniture* takes what the palette has, and puts the pieces together as people would, around the spot you click: `a small round table with two stools`. If something is in the way there, it says how far off they stand.

<div align="center">
<img src="../../docs/images/toolset_words.webp" alt="The toolset shows a wish before it is made: a round table with a candle, a mug and two stools stands in the inn, with light around it. Below the palette the words 'a small round table with two stools', and Borin the smith with his red beard stands behind it" width="100%">
</div>

Each sentence is a wish of its own. If you don't press *Make it* and say something else, the one before is left out.

This understands plain descriptions, and it can't talk with you. A whole story, a quest or a village with all its people is work for your agent.

## Together with your agent

Leave this window open, and tell your agent what you wish for, in Claude or in the local agent. [What it shows you](previewer.md) doesn't open in your browser then. It appears here, over the area: the same page with the same buttons, "Make it", tags, choices, and the line in which you write what should be different.

<div align="center">
<img src="../../docs/images/toolset_agent.webp" alt="The preview of an agent inside the window of the toolset: Borin, a bald dwarven smith with a grey beard, in a leather apron and with a hammer. Beside him what he wears and his portrait, below a line for the user's words and the button Make it" width="100%">
</div>

Press **Make it**, and the thing stands in the area before you, with light around it. The tree has it, too, and **Undo** takes it back like a step of your own. There is one row of steps for both of you.

- **Preview** above switches between the page and the area. While you write in a field, the page doesn't jump in front of it. The button gets a golden dot instead.
- You can go on by hand while the agent works. Nobody writes over the other: each reads anew what the other one has saved, before the next step.
- Your agent hears what you did by hand, so you can say "ten more like the one I just changed".
- Without this window everything is as it was: the page opens in the browser.

Your agent can do more in the module than this window yet. [The whole list](../../docs/TOOLSET_PARITY.md) names each thing that the Aurora toolset and Moonglow have, and whether it is here already.

## Say it to your agent from here

Below the picture is a line that is always there: **What would you like changed?** Press **T**, write it or [say it](speak.md), and press Enter. You never have to leave the window for that, not even while you play or while your agent is at work.

<div align="center">
<img src="../../docs/images/toolset_tells.webp" alt="The toolset with a tavern in the middle, in which somebody plays. Below the picture stands: a round table with candles and stools here: Claude hears it with its next step, and a button Take it back. Below that the button Claude with a green dot, then the box What would you like changed? with a microphone, and Send" width="100%">
</div>

**Your agent knows what "this" and "here" are.** With your words it gets the area that you see, what is chosen there, and where you stand while you play. So *"a bit larger"*, *"turn these around"* and *"a barrel here"* are enough.

**You choose who hears you:**

| Chosen | What happens |
|---|---|
| **Claude** | Claude does it |
| **Local agent** | It does it alone, on your computer and without credits |
| **Both** | Claude leads. It does the difficult parts, gives the small, clear ones to your local model, and looks at what comes of them. If Claude rests, or doesn't come within a minute, the local agent does all of it alone |

With two of a kind, such as two Claudes, whoever is first does it. The other one is told so, and nothing is made twice.

**You see when it was heard.** Above the box stands who is there and what they do just now, then *"Claude hears it with its next step"*, and at last *"Claude has heard it"*. Until then **Take it back** puts your words into the box again.

| Who | When they hear you |
|---|---|
| Claude, while it works | With its next step. It adjusts, and doesn't begin anew |
| Claude, while it rests | As soon as you write to it in its own window. Nothing from outside can wake it |
| The local agent | At once, also while it rests |
| Nobody is there yet | Your words wait for an hour. The first agent that comes takes them. *Who can hear me?* opens the local agent |

**The painter and the voices are seen there, too.** They are no agents, so you can't tell them anything, but they need the graphics card, and so does the local agent. The line says what is painted or spoken just now, and what your local agent does meanwhile: it goes on beside it if the card has room for both, or it waits and hears you right after that. More in [The local agent](../../docs/LOCAL_AGENT.md#image-help-pictures-before-models).

What they make appears in your module without a click, and **Undo** takes it back. What they answer in words stands in their own window.

## Read the wiki, and try it at once

This wiki is in the window, too. You read how something is done, press a button beside it, and it is done in your own module.

1. Choose **Help > How do I ...?** and type a word, such as `tavern` or `shop`. The pages that fit are named while you type, and a slip such as `tavren` still finds them.
2. Click a page. It opens right there, with its pictures and tables. A link in it goes on to the next page, and **Back** or Alt+Left leads the same way back.

<img src="../../docs/images/toolset_wiki_page.webp" alt="The page People with something to do is open in a window over the toolset, with its large picture of a hall in which people sit at a table. Above it are the buttons Back and On GitHub" width="100%">

3. Beside an example stands **Try it here**. The examples tell of a village that your module may not have, so you are asked for the names first. The area that you see is chosen already.

<img src="../../docs/images/toolset_wiki_try.webp" alt="Over the page Tools a small window asks: Try make_person. Who: an innkeeper with a gray beard and a green apron. Area: The Copper Kettle. Below it are the buttons Not now and Try it" width="100%">

4. Somebody or something new is **shown first**, and only *Make it* makes it. A change of what is there already is done at once, and **Undo** takes it back. A tool that only looks tells you what it found.

The page [Tools](https://github.com/2cwldys/aurora-toolset-mcp/wiki/Tools) has one such example for each tool that an agent has. So you see what your agent can do, what it says for that, and what it reads as the answer.

Beside the wishes under "Say it like this" stands **Copy**, for the talk with your agent. On the preview page the button says **Say this**, and the words are in its box at once.

Reading needs no net and sends nothing: the pages come from the copy of this project on your computer, so they fit the version that you have. A few, such as the notes on each update, are only on GitHub and open there.

## On a narrow screen

Is the window as narrow as a phone, or are you [on your phone](#on-your-own-phone-at-home), one part fills it: the tree, the picture or the settings. The bar at the bottom changes between them, and below each name stands what is chosen. Whoever chooses something in the tree is led to the picture by itself. All that the wide window can is there, too:

<img src="../../docs/images/toolset_narrow.webp" alt="The toolset on a narrow screen, four times: a harbor seen from above between two bars that go sideways, a palette in which somebody looks for a well, the harbor with the button Put it here below it, and the settings of the area" width="100%">

| You want to | Your fingers |
|---|---|
| Go over the area | One finger |
| Turn it, come closer | Two fingers: move both, or spread them |
| Choose something | Tap on it, or on its name in the tree. The arrow beside a name only opens it |
| Look for what you can put there | The bar above the picture. It goes sideways under your finger, and each button leads to its palette |
| Put something there | Choose it in the palette, tap where it shall stand, turn it if you like, then **Put it here** |
| Scatter many of it: trees, bones | **Many**, then draw the way with one finger. Each looks somewhere else, and one Undo takes all of them back |
| Move what is chosen | Put a finger on it and pull. A second finger calls that off |
| Choose several things | **Pick several**, above the tree or below the picture. Each tap adds one or takes it out again. All of them stand under **Settings**, and there you keep them as a set. Whole areas and blueprints go the same way, above the tree |
| Paint the ground | One finger. **All between** fills everything from where you begin to where you end |
| Draw a trigger or an encounter | A tap for each corner, then **Done**. **Take one back** is for a slip |
| See it by day or at night, hide something | The row below the picture. It goes sideways, too |
| Know how far it is | **Show**, **Measure a way**, then a tap for each corner. The line below says how long the way is up to there |
| Find any file, choose a script from a list, read one of the game, set the options | The same windows as on a wide screen. What you tap in a list stands below it, and the page goes there by itself |
| Put a message away | Tap on it |
| Undo | The arrow at the top |
| Check, hand over, get help | Above the tree. There are no menus here: **File** has what stands in them on a wide screen |

## On your own phone, at home

Build from the sofa. Your phone shows the same module as the window on your computer, with all that you can do there, and what one of the two changes is on the other one at once.

<img src="../../docs/images/toolset_onphone.webp" alt="At the left the toolset on a computer with a small window On my phone: a square picture to scan, the address below it, and three buttons, Back, Shut it and Another code. At the right the same tavern on a phone, with the bar of things to put above it and the line for the agent below" width="100%">

1. On your computer press **File**, then **On my phone**, then **Show the code**.
2. Windows may ask once whether *Node.js* may be reached. Allow it for **private networks**, and only for those.
3. Hold the camera of your phone over the code, and open what it finds. That is all: the phone is in.

- **What your agent shows** is behind **Preview** on the phone, too, and **Make it** works from there.
- **You go on where you are.** Nobody takes a word away that you are just writing: what the other one changed comes in once you are done with it.
- **Phone** stands at the top of the window as long as a phone can get in. Press it to see who is in, for a second phone's code, or to **shut it**.
- What opens something on your computer stays there: *Play it in the game*, *Other editor* and the start of the local agent.
- Speaking works with the microphone on your phone's own keyboard.

**Who can get in?** Only a device in your home network that has scanned the code. Each code lets in one phone, for ten minutes. From the internet nobody is answered, and in a network that Windows calls *public*, such as a hotel's, it doesn't open at all. It is shut when you start the toolset, and again when you close its window on your computer. The way between the two is not encrypted, as with most devices at home, so do it only where you trust the others in your Wi-Fi.

Away from home? [Mobile mode](previewer.md#on-your-phone) shows you pictures in the chat, and you say what shall change.

## Armor and weapons from Blender

What somebody wears can be a model of your own: boots, a helmet, a breastplate, a shield, a hammer. You ask your agent for a start, shape it in Blender, and it comes back as an item that every people can wear. It is shown to you first, here in the window, too. [Equipment, slot by slot](../libraries/equipment/study/slot_by_slot.md) has each place on the body.

<div align="center">
<img src="../../docs/images/modeled_worn.webp" alt="An elven woman from the front and from behind in steel plate with a long blue cloak and a round shield, and a dwarf in leather armor with a heavy stone hammer. Breastplate, cloak, shield, belt, boots and hammer were modeled in Blender" width="100%">
</div>

## When it goes wrong

<details>
<summary><b>"The toolset runs with Node.js, and there is none on this computer"</b></summary>

It asks whether it may fetch it: 36 MB from nodejs.org, into the folder `tools\node`, and nothing is installed into Windows. If you say no, only this window stays closed. All the rest works without it.
</details>

<details>
<summary><b>"The game isn't there"</b></summary>

Areas, people and sounds come out of your own Neverwinter Nights: Enhanced Edition. If it lies in an unusual folder, the page shows the line that belongs into `settings.txt`.
</details>

<details>
<summary><b>"Another program has written this module since it was opened here"</b></summary>

The Aurora toolset, Moonglow or another editor saved the same file. Nothing is written over it. Click **Read it anew**, and go on with what is in it now. None of your steps is lost, because each was saved at once. What your agent saves never asks that: it simply appears.
</details>

<details>
<summary><b>The window doesn't open</b></summary>

`toolset.cmd` says an address in its own window. Open that in any browser: it is the same page. The address only works on this computer, and only as long as the toolset runs.
</details>

<details>
<summary><b>The phone finds nothing under the code</b></summary>

- **Are both in the same network?** A phone on mobile data isn't, and the Wi-Fi for *guests* of many routers keeps its devices apart.
- **Did you say no when Windows asked about Node.js?** Then Windows keeps the phone out. In Windows: *Privacy & security > Windows Security > Firewall & network protection > Allow an app through firewall*, and there *Node.js*, with the tick at *Private*.
- *"Windows calls the network public"*: at home, choose *Private network* in Windows under *Network & internet*, at your connection.
- *"This code has been used already, or it is too old"*: press **Another code** on your computer.
</details>

## For agents

1. `make_script` and `verify_script` say what a compiled script does when it runs, played without the game, and what was taken for granted. Read it: it shows a wrong tag or a wrong person before the user meets it.
1. The window is a client of this server, like you. A change by hand is `set_properties` or `edit_blueprint` with the names that you use, and `open_module(NAME, back_to="undo")` and `back_to="redo"` are its two arrows. You can call those, too: they take back the last step of the editor for files, whoever made it.
2. It runs a server of its own, and both can be in the same module. `open_module` says so. You then work on its files, like that window, even if the Aurora toolset is installed. Before each step your server reads anew what they did, and tells it to you: "In their own toolset the user has meanwhile changed this module: Chest, Name: The iron chest". Theirs does the same with what you did. An answer that begins with NOT DONE means that both saved at the same moment too often in a row: do that step once more.
3. What the user says in the line below the picture comes with your next answer, as THE USER SAYS. Behind it stands in brackets what they have before them: the module, the area, what is chosen (`hall > creature/0` is what `set_properties` takes), and where they stand while they play. *This*, *these* and *here* mean that. Does it say that another agent has heard it first? Then that one makes it, and you only mind what of it concerns your own work.
3. Your previews appear in that window instead of the browser, with no call of your own. A yes, a tag or a word comes back to you as always.
4. Do you have the module open in the Aurora toolset, and they open it in theirs later? Then `save_module` refuses as soon as they have changed something. Close without the changes, open it again, and do once more what wasn't saved.
5. What a person changes there is made at once and not shown first. That holds only for the server that the window has started. In yours, preview comes first as always.
6. What the page shows, you can read as resources. Nothing is written by them:

```text
aurora://modules              which modules there are, and which one is open
aurora://module               the open one as a tree: areas and what is in them, blueprints, conversations, scripts, quests, factions
aurora://settings/thing:thedrownedbell%2Fplaceable%2F3      all settings of one thing by tabs, with their choices. %2F stands for /
aurora://check/own            what is wrong, each line with the key of the thing. check/moonglow asks the other toolset, if it is there
aurora://handover             where the module lies, and what opens it
```

7. Taking away and copying are `set_properties`, too: `{"Remove": true}` for "Tavern > BARREL at 12, 8", and `{"Copy To": "14, 8"}` or `{"Copy To": "Cellar at 5, 6"}`. Both work in every toolset and without one. What led to a thing that is gone is named in the answer.
8. A field that the page shows as text only (the properties of an item that lies in an area) is changed with `edit_blueprint` or `make_item`.
9. `aurora://settings/things:tavern/placeable/0.1.4` gives what several things of an area have in common. `"mixed": true` means: not the same in all. Change them with one `do_steps`, a `set_properties` for each. `areas:hall+yard` and `blueprints:guard.utc+cook.utc` give the same for whole areas and for blueprints, which `edit_blueprint` changes.
10. `edit_blueprint("Captain Ada", copy_of="Tavern > ADA")` makes a blueprint of what stands there, with every change it got since. `values` and `wears` in the same call count for the new one only.
11. What a person chooses from a list is an ordinary call, and you can do the same: `set_properties("Tavern > ADA", {"Cleave": true})`, `{"Special Abilities": "Cone of Acid 2"}`, `{"Spells": "Fireball 2, Empowered Magic Missile, no Haste"}`, `wears=["right hand: nw_wswls001"]`, and for an item `edit_blueprint(..., effects=[{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}])`.
