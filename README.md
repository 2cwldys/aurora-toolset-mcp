<div align="center">

<img src="docs/images/banner.jpg" alt="A hamlet with a windmill, built by Claude in the Aurora toolset, under northern lights" width="100%">

<br>

<img src="docs/images/badge_game.svg" alt="Neverwinter Nights: Enhanced Edition"> <img src="docs/images/badge_toolset.svg" alt="Toolset 89.8193.37-17"> <img src="docs/images/badge_mcp.svg" alt="MCP server"> <img src="docs/images/badge_license.svg" alt="License: GPLv3">
<br>
<img src="docs/images/badge_windows.svg" alt="Windows 11"> <img src="docs/images/badge_python.svg" alt="Python 3.13 included"> <img src="docs/images/badge_mouse.svg" alt="Your mouse stays yours"> <img src="docs/images/badge_stop.svg" alt="Stop with Ctrl+Alt+End">

**[Start](#-start)** · **[Fast mode](#-fast-mode)** · **[Mobile mode](#-mobile-mode)** · **[Tilesets](#-tilesets)** · **[People and colors](#-people-clothes-and-colors)** · **[Things from a sentence](#-things-from-a-sentence)** · **[Sounds](#-sounds)** · **[New models](#-new-models)** · **[Give it to others](#-give-it-to-others)** · **[See it work](#-see-it-work)** · **[What it can build](#-what-it-can-build)** · **[Local agent](#-no-claude-use-the-local-agent)** · **[Safety](#-safety)** · **[Documentation](#-documentation)** · **[Patch notes](patchnotes/README.md)**

</div>

# Aurora toolset MCP

Describe an area, a monster or a quest, and Claude builds it in **the Aurora toolset you already have**.<br>
It uses the same windows, tiles and forms as you would.<br>
The result is an ordinary module that you can open and change by hand.

It works in the background with **its own cursor**, so your mouse and keyboard stay yours.<br>
Watch it, talk to it while it works, or do something else.<br>
An **orange frame** around the toolset shows that the agent is in control.

<img src="docs/images/collage.jpg" alt="Areas, interiors, characters and scripts, all made in the toolset" width="100%">

**Things you can ask:**

> *Make a small 8x8 rural area with a pond and a house, and a cottage interior behind its door.*

> *Put a goblin warlord by the pond: level 9, handaxe and shield. Goblins should ambush players on the way.*

> *Raise a hill in the north, lead a road up to it, and put a cave mouth into its side.*

> *What lies behind that cave mouth? An old mine with a lake and a bridge, dark, with dripping water.*

> *Give the guard a conversation that greets players differently the second time.*

> *Make a longsword that deals cold damage, with a description that hints at its past.*

> *When a goblin dies, its friends should flee. Change a copy of the default script for that.*

> *Make a new tileset of a snowy village with timber houses, and build an area with it.*

<img src="docs/images/divider.svg" alt="" width="100%">

## 🎬 See it work

These are pictures from the real toolset, one after each step.

<div align="center">

### It builds

<img src="docs/images/building.gif" alt="Woods, a windmill, houses, a garden, a well and an orchard appear in a meadow; then the camera moves down to look at the hamlet by day and by night" width="640">

### It turns buildings, and gives them doors and interiors

<img src="docs/images/buildings.gif" alt="A new 10 by 7 area; an inn is turned on the brush and placed, a barn, a farm, a house and a well follow; the inn gets a door, an interior and a link between both doors" width="640">

<sub>You name the size of an area. Its properties and size can be changed later too.</sub>

### It links areas

<img src="docs/images/transition.gif" alt="A transition zone is painted at the edge of the village and one at the edge of the meadow; both get a tag, are linked both ways, and players arrive beside the zone" width="640">

### It writes scripts, and fixes its mistakes

<img src="docs/images/script.gif" alt="A script is written, fails to compile because of a missing semicolon, is fixed, and compiles" width="640">

<sub>The missing semicolon was put in on purpose, to show what happens.</sub>

### It makes items

<img src="docs/images/item.gif" alt="A plain longsword gets a new name, an enhancement bonus, cold damage and two descriptions, and starts to glow with frost" width="640">

### It equips characters

<img src="docs/images/character.gif" alt="A copy of a guard gets full plate, a shield, the frost sword, a name, a portrait and a better Spot skill" width="640">

### It writes conversations

<img src="docs/images/conversation.gif" alt="Lines and replies are added in the conversation editor, and a reply gets a script" width="640">

</div>

<img src="docs/images/divider.svg" alt="" width="100%">

## 🏰 What it can build

<table>
<tr>
<td width="50%" valign="top">

**🌲 Areas**<br>
Outdoors, interiors and caves, hills, water, roads, buildings, lighting, weather, and [more room for a finished one](#-an-area-that-got-too-small)

**🦇 Caves, castles and houses**<br>
Say what is behind a door, and [rooms, light, fog and sounds](#-caves-castles-and-houses) follow

**🚪 Ways between them**<br>
Doors and transitions, linked in both directions

**🧙 Creatures**<br>
[From one sentence](#-people-clothes-and-colors), or step by step: classes, skills, feats, spells, equipment, portraits, colors, factions

**🐺 Encounters**<br>
Ambushes with their own spawn points

</td>
<td width="50%" valign="top">

**💎 Loot and shops**<br>
Items with their own names, effects and descriptions, locked chests, traps, random treasure, merchants

**📜 Stories**<br>
Conversations with conditions, actions and script parameters, and journal entries

**🧩 Scripts**<br>
Written, compiled and attached to events, errors explained; changes to the game's default scripts too

**🔎 The original game as an example**<br>
Searches the game's own scripts and tables to see how something was done

**🧱 Tilesets**<br>
Knows every tileset you have, [changes them, and makes new ones](#-tilesets)

**🗃️ Haks and 2da tables**<br>
Explains any table and row in plain words, finds what is missing or broken in a hak, joins tables that fight, and packs your own

**🪄 Things from a sentence**<br>
*"A box of black metal with an X lattice"*: [it makes one](#-things-from-a-sentence), with texture, sounds and light

**🔊 Sounds**<br>
Crows at dawn, a mill that creaks, a chest that groans: [from the game, made here, or free ones from the internet](#-sounds)

**👀 A look before it is made**<br>
Shows it [in your browser](#-look-first-then-make), as the game will draw it, before anything goes into your module

**🔨 New models**<br>
Turns models from Blender into [placeables, items, armor and monsters](#-new-models), with inventory icons and portraits

**📦 Files**<br>
Exports to the folder you name, and tells you the full path

**🎁 Ready for others**<br>
Packs [one folder and one .zip](#-give-it-to-others) with all that players need, and checks that nothing is missing

</td>
</tr>
</table>

<table>
<tr>
<td width="50%"><img src="docs/images/creature.jpg" alt="Creature Properties of the Meadow Guard, a human fighter"></td>
<td>

### It reads the windows
Fields, lists, tables and warnings are read as text, not guessed from pictures. It scrolls through long lists by itself.

### It checks its work
After saving, it reads the module file again to see that what you asked for is in there.

*This guard was made with the toolset's own Creature Wizard.*

</td>
</tr>
</table>

> [!NOTE]
> These steps were done in the real toolset, and most were confirmed in the saved module.<br>
> [Status](docs/STATUS.md) lists exactly what is proven.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🚀 Start

**You need:** Windows, Neverwinter Nights: Enhanced Edition with its toolset, and Claude Code or [Claude Desktop](docs/SETUP.md).<br>
**On Linux:** there are [experimental scripts](docs/LINUX.md).

1. Download this repository and run **`setup.cmd`**. It needs no internet and no administrator rights.
2. Run **`connect.cmd`**, then start a new Claude session.
3. Close the toolset and ask:

   ```text
   Open my module "test" in the Aurora toolset and tell me what is in it.
   ```

> [!TIP]
> **No module yet?** Just say what you want: *"a dining hall in a castle"*. You get a new module.<br>
> **Changed your mind?** Just say so while it works, and it adjusts.<br>
> **Ctrl+Alt+End** stops it at once, from any program, until you tell it to go on.

## 📱 Mobile mode

Away from the PC? **Say so:** *"I'm on my phone now, go on with the village."*

- **A picture after each change,** with one line of text.
- **A page for the phone** when you ask to see something: turn it with a finger, by day and by night, or walk through the area.
- **Numbers on everything:** *"make #3 bigger"*.
- **Nothing opens on your PC,** and only pictures leave it.

Say *"I'm back"*, and all is as before. More in [Using it](docs/USING.md#mobile-mode).

## ⚡ Fast mode

Don't want to watch, just want it done? **Say so in your request:**

> *Use **fast mode**: a village with six houses, a well, and a road to the gate.*

> ***Quickly** give all three guards a shield and a greeting.*

<div align="center">

<img src="docs/images/fastmode.gif" alt="One run in fast mode with a clock: a new area, a hill, a pond, woods and a road, seven buildings, a magic sword, a script, a conversation, a captain, and people and lamps, all in 43 seconds" width="100%">

<sub>One run without a cut: a village, a sword, a script, a conversation and the people for it, in 43 seconds. Every step was saved and checked.</sub>

</div>

There is nothing to switch on. It lasts for that one request, then the normal pace is back.

| | Normal | Fast mode |
|---|---|---|
| **Good for** | Watching, and changing your mind on the way | Getting results |
| **Pace** | Short pauses, so you can follow | As fast as the toolset itself can go |
| **Open details** | It may ask you | It decides, and tells you at the end |
| **Checks and saving** | Yes | Yes, the same |

It still asks before anything is deleted or overwritten.<br>
You can still talk to it, and **Ctrl+Alt+End** still stops it at once.

<details>
<summary><b>How long things take in fast mode</b></summary>
<br>

Measured on one PC, each saved and checked:

| Job | Seconds |
|---|---|
| A new area | 2 |
| A hill, a pond, woods and a road up the hill | 3 |
| Seven buildings | 4 |
| Two cave rooms and a corridor between them | 3 |
| A sword with a name, a description and three effects | 4 |
| New name, tag and strength for a creature | 3 |
| A conversation of seven lines with a condition and an action | 4 |
| A script: written, compiled and saved | 5 |
| Three people and three things placed, one with a tag of its own | 8 |

The agent's own thinking comes on top.

</details>

## 👀 Look first, then make

*"Show me a red skinned tiefling blackguard in black armor with a purplish red glowing axe"*

Your browser opens and shows it as the game will draw it: with its movements, its glow and the game's own light.<br>
Nothing is in your module yet.<br>
It goes in after your yes, and then into a copy: your own file stays as it is until you tested that copy and agree.

<img src="docs/images/preview.jpg" alt="The preview page in a browser, twice. On the left a red skinned tiefling in black armor with a glowing axe, and a list of movements to play. On the right a planned village with a mill, an inn, a barn, a field, roads and a shore" width="100%">

| On the page | |
|---|---|
| 🖱️ Drag, scroll | Turn it and come closer |
| ☀️ Day, Dusk, Night, Torch | Change the light |
| 🏃 Movements | It walks, fights, casts, dances or dies |
| 🧍 Person | Somebody stands beside it, so you see how large it is |
| 🚩 Tag | Put a numbered flag on a wall, a chair or a troll's horn |
| 🎯 Follow | The camera goes along to whatever is new |
| ✏️ The line at the bottom | Write what should be different, such as "make my 2nd tag darker" |
| ✅ Make it | Your agent makes exactly this |

It shows people, monsters, weapons, armor, things, models from Blender, buildings and whole areas.<br>
A planned area follows the rules of the toolset, so it can be built as you see it.<br>
You can also look at what the game already has: *"Show me the troll and the ogre side by side"*

**Leave the page open, and watch your agent build.** After each step it shows the area as it is now, with everything new in a light.

<img src="docs/images/live.gif" alt="The preview page follows the building: a nobleman and two guards appear in a king's dining hall, each in a light, and the camera turns towards them" width="100%">

> [!TIP]
> **It saves time and tokens.** A preview takes seconds and no toolset.<br>
> Don't want a page to open? Say *"don't open the browser"*, and your agent remembers it.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🦇 Caves, castles and houses

<img src="docs/images/caves.jpg" alt="Six insides as a player sees them: an old mine with a lake, a crypt in red light, a tavern, a bridge over a chasm in the Underdark, a slope up to a ledge there, and the hall of a castle" width="100%">

Six places, each made from one sentence, as a player sees them in the preview.

> *Make an old mine with six chambers, one large, a lake with a bridge, tracks, and stairs down. Dark, with blue mist and dripping water.*

> *What is behind the inn's door?*

- **Rooms in words:** how many, how large, what for, and what is in them: a lake, a chasm, a jail, a kitchen, a throne room.
- **Or no words at all:** name a door, a cave mouth, a crypt or stairs, and what fits behind it is made. A mine leads into a mine, a drow tower into drow rooms.
- **The mood comes along:** light, fog, music and sounds, as in the game's own areas, or as you say.
- **Built like the original:** much rock, few straight lines, spots of light in the dark, dead ends for treasure. Learned from the areas of the game's campaigns.
- **The Underdark, too:** wide caverns, chasms, mushrooms, and ledges with a slope to walk up.
- **Every room can be reached.** It checks that on the game's own walk maps before anything is built.
- **Doors hang, and are linked** in both directions.

### Rooms furnish themselves

<img src="docs/images/rooms.jpg" alt="Six furnished rooms as a player sees them: a royal dining hall with set tables and two thrones, a tavern with a bar and round tables, an evil temple with a purple carpet up to the altar, a treasure vault full of chests, a classroom with benches before the desk, and a goblin camp around a fire in a cave" width="100%">

> *Make a royal dining hall with two thrones.*

> *Put a gong into the corner, and two statues beside the throne.*

- **Each piece where it makes sense:** beds with their heads to the wall, chairs at their table, the throne at the end of the hall, candles on what is a table.
- **Doorways and the ways between them stay free.**
- **28 kinds of rooms:** dining hall, throne room, tavern, kitchen, bedroom, library, classroom, theater, smithy, temple, crypt, prison, treasury, camp and more.
- **In ten styles:** royal, rich, plain, poor, holy, dark, dwarven, elven, drow and goblin.
- **Rooms you have already, too.** What has a script or something in it stays.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🌄 An area that got too small

> *Make Millbrook larger, 4 more tiles in the west and 2 in the north.*

<img src="docs/images/larger.jpg" alt="The same village and streams twice. Before: 12 x 12 tiles. After: 18 x 18 tiles, where an orange line marks the old ground, and roads, streams, a lake, cliffs and woods lead on from it to the new border" width="100%">

You worked on a village for days, and now it needs a harbor?<br>
The area grows, and all that you built stays as it was.

- **Every tile and every object:** creatures, things, doors, triggers, encounters, shops, sounds, lights, scripts and links.
- **The new ground fits:** hills run out, roads and streams lead on, lakes and woods end after a bit.
- **Nothing gets lost.** The saved area is compared with the old one, piece by piece, and the old one is backed up.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🧱 Tilesets

### Use the ones you have

**The agent knows every tileset of the game and of your haks before it builds.**

- It knows which kinds of ground fit together, where roads and streams can run, and what each building needs.
- It sees every building from above, and chooses by look.
- It looks at the original campaigns' areas to see how a tileset is meant to be used.
- **It knows what each tile shows:** boulders, a fallen log, mine timber, a pond with reeds. So it picks tiles for a reason, not only because they fit.
- **It draws its plan and looks at it** before it builds, in a second.
- **It looks over the finished area:** places nobody can reach, roads to nowhere, repeats, empty stretches.
- It prepares the ground for buildings that need a slope or a stream, such as a mill.

> *Which tilesets have a harbor? Show me the buildings, then make a small fishing village.*

<img src="docs/images/plan_and_result.jpg" alt="Left: the agent's own drawing of its plan with a wood, a road, boulders and a pond. Right: the finished area in the toolset, the same tile for tile" width="100%">

Left: the plan as the agent draws it. Right: the finished area in the toolset.

### Change one, or base a new one on it

<img src="docs/images/tileset_autumn.jpg" alt="The game's Rural tileset with autumn grass, a new cottage and a new tower beside one of the original houses" width="100%">

The game's own Rural tileset with autumn grass, and two new buildings beside an original house.

> *Make an autumn version of the rural tileset, and add my cottage and my tower to it.*

- **Add buildings** from your own models or from other tilesets. Your models get the ground around them, without a seam.
- **They blend in:** the same cottage wears shingles in the countryside, clay tiles in the desert, and snow in winter.
- **Give the ground another look,** with a tint or your own picture.
- **Hide buildings** you don't want in the palette.
- **Your old areas stay as they are:** everything goes into a hak of your own, and nobody else's file is touched.

<img src="docs/images/blend.jpg" alt="The same cottage in three tilesets: with shingles and plaster beside a house of the game, with clay tiles in the desert, and with a snowy roof in winter" width="100%">

The same cottage, made once, in three of the game's tilesets. The large houses in front of it are the game's own.

### Set buildings into cliffs, castles and walls

<img src="docs/images/cliff.jpg" alt="Left: a rocky cave and a half-timbered lodge set into the cliff of the Rural tileset. Right: a gatehouse in a city wall and a guard house in the side of a castle" width="100%">

Left: a cave and a lodge in the cliff of the game's Rural tileset. Right: a gatehouse in the city wall, and a guard house in the side of a castle.

> *Make a dwarven lodge that sits half in the cliff side, with a door people can use.*

- **It measures the place first:** how high the cliff is, where its face stands, where people can walk, which pictures it wears.
- **It opens the rock** where a door, a cave or a passage needs it, and closes every gap.
- **It lays the walkable ground,** and checks that people really reach the door.
- **It clears the way:** no bush in front of the door, no boulder through the wall.
- **It joins the palette** and fits wherever that tileset has the same kind of place: cliffs, corners, castles, walls, shores, roads.

### Build one from scratch

Nothing fits your world? **Build a tileset from nothing, and the agent uses it in the toolset right away.**

> *Make a tileset of a green village with a cottage and a stone watchtower. Then build a small village with it.*

<img src="docs/images/tileset.jpg" alt="A cottage and a watchtower modeled in Blender, and the same buildings placed in the Aurora toolset with a road" width="100%">

1. **It designs the tileset:** ground, walls, doors, roads, cliffs with stairs, colors and textures.
2. **It models the buildings in Blender,** or you give it your own `.glb` files.
3. **It builds and checks** hundreds of details in seconds, and looks at the pictures.
4. **It puts the tileset into your module,** makes an area with it, and places the buildings.

The result is an ordinary `.hak` file that works without this project.

**You need:** [Node.js](https://nodejs.org) 22 or later and [Blender](https://www.blender.org) 4.2 or later (tested with 5.3). Then run **`nwntilemaker\setup.cmd`** once.<br>
**To let the agent model by itself:** connect a Blender tool, with [three commands](submodules#set-up-rust-blender-mcp).<br>
**By hand, and all details:** see the [tile maker](nwntilemaker).

Finished tilesets are in `nwntilemaker\export`.<br>
Everything you make stays on your computer: git ignores your models, pictures and tilesets.

**The tile maker was made by Gryphoth,** and is published here with his permission. Thank you!

<img src="docs/images/divider.svg" alt="" width="100%">

## 🎨 People, clothes and colors

**One sentence, and somebody stands in your area:** dressed, armed, with a face, a voice and what the class can do.

> *Make a red skinned human subrace tiefling blackguard in black armor with a purplish red glowing axe, and put him next to the well.*

<img src="docs/images/persons.jpg" alt="Six people in the toolset, each above the one sentence that made them: a red skinned tiefling blackguard with a purplish red glowing axe, an old innkeeper in a brown dress, a dwarf guard with a red beard, a drow wizard whose staff has a glowing blue crystal, a green half-orc with a flaming greataxe, and a goblin with a red glowing dagger" width="100%">

- **Who you like:** humans, elves, dwarves and the other races, tieflings, drow, vampires, more than 50 trades from the innkeeper to the pirate, and the monsters of the game.
- **What you don't say, it chooses:** head, clothes, weapons, portrait, voice, skills and spells that fit.
- **Several at once:** *"two dwarf guards with red beards and red cloaks next to him"*.
- **Change them later:** *"Give Old Marta long red hair and a blue dress."* Everybody who was placed from her changes, too.

### Clothes and colors

**Say what they wear.** They stand there dressed, in the colors you named.

> *Make a red skinned tiefling Blackguard in black full plate with gold trim, with a battleaxe.*

<img src="docs/images/people.jpg" alt="Five people in the toolset, each with the words that made them: a red skinned Blackguard in black armor with gold trim, a ranger in green leather, a Paladin in blue full plate with silver trim, a drow wizard in a purple robe, a half-orc barbarian in dark red leather" width="100%">

- **Colors by their names:** skin, hair, tattoos, and all six dyes of armor, helmets and cloaks.
- **Dressed in one go:** armor, weapons, shield, rings and boots, each in its place.
- **Classes in words:** *"Fighter 6, Blackguard 4"* brings hit points, feats, skills and spells, and what a prestige class asks for.
- **Cloaks without magic** in any color, hooded or with a dragon on them.
- **Those you have, too:** *"Dye the captain's armor dark red, and give the guard a green cloak."*
- **The toolset's own colors come first.** A new texture or model is only made if the game has nothing that fits.

All 176 colors with their numbers: [the charts](docs/USING.md#the-color-charts).

<img src="docs/images/divider.svg" alt="" width="100%">

## ⚔️ Weapons from a sentence

**Say how it looks, and somebody holds it.** No Blender, no model, no texture.

> *Give him a black battleaxe with gold trim and a purplish red glow.*

<img src="docs/images/weapons.jpg" alt="Eight weapons and shields with their inventory icons, each above the sentence that made it: a black battleaxe with gold trim and a purplish red glow, a longsword with glowing blue runes, a dark red tower shield with gold trim, a staff with a glowing purple crystal, a jagged greatsword with a green glow, a golden warhammer with a ruby, an oak shield with silver runes, a rusty scimitar. Below them a red skinned man in the toolset holds six of them: glowing, with runes, with lightning, in flames, with stars" width="100%">

- **Every weapon and shield of the game** in any color and material: black steel, gold, bone, ice, rust, oak.
- **Any glow:** purplish red, ice blue, green. Also flames, lightning, frost, sparks and stars.
- **Runes and gems,** plain or glowing.
- **The parts by their names:** a red blade, a gold trim, a black leather grip, a ruby in the pommel.
- **The icon** for the inventory changes with it.
- **What you have already, too:** *"Make Frostbite glow blue."* It keeps its name, its effects and its shape, and whoever carries it has the new one at once.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🪄 Things from a sentence

**Say what it looks like, and it stands in your area.** No Blender, no model, no texture.

> *Hey, I want a box made of black metal, with an X lattice on it.*

<img src="docs/images/things.jpg" alt="Eight things beside a person, each made from the sentence below it: a box of black metal with an X lattice, a mossy oak chest, a table with candles and a book, an inn sign, a gravestone with writing, a striped market stall, a torch with blue flames and an obelisk with glowing green runes" width="100%">

- **88 shapes:** chests, tables, thrones, altars, wells, market stalls, signs, lamps, portals and more, and larger things put together from them.
- **Any material and color:** black metal, old oak, white marble, dark red leather, painted from the pictures of your own game.
- **Patterns:** X lattice, bands, studs, bricks, stripes, runes that glow.
- **Writing:** a gravestone, an inn's sign or a signpost says what you want.
- **It works at once:** chests open, levers move, fire gives light, and people walk around it.
- **Many in one go:** *"an oak table and four chairs around it"*. The chairs stand on its sides and face it. You can change each of them later with another sentence.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🔊 Sounds

*"Crows now and then by day, everywhere in Millbrook"*<br>
*"A waterfall beside the mill, that one hears 30 m far"*<br>
*"The old chest should creak when it opens. Let me choose"*

<img src="docs/images/sounds.jpg" alt="The page with a list of creaking doors to listen to, each with its author, its license and a button to take it. Beside it a wolf with buttons that play its sounds" width="100%">

You listen in your browser and take the one you like.<br>
They come from three places:

| | |
|---|---|
| 🎮 **The game** | All of its own sounds, found by what you hear |
| 🛠️ **Made here** | 36 kinds: knocks, creaks, chains, bells, fire, wind, rain, growls and more |
| 🌐 **The internet** | Free sounds from Freesound and Wikimedia, if none of the others fits |

- **Areas:** on and on, now and then, by day, at night or at dawn, loud or quiet, near or far.
- **Monsters and things:** what a wolf sounds like when it attacks, or a chest when it opens.
- **Only free ones:** public domain, or free with the author's name. Who made each sound is kept in your hak.
- **You are asked first.** Before it looks on the internet you see the words that go out, and nothing else goes out.

> [!TIP]
> Say what you prefer, such as *"always look online for sounds"* or *"never go online"*. Your agent remembers it.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🔨 New models

**The agent models something in Blender, and you find it in the toolset's palette.**

> *Make me an old well with a roof and a lantern, and put it into the village.*

<img src="docs/images/models.jpg" alt="A roofed well modeled in Blender, and the same well in the Aurora toolset beside the game's own well and a villager" width="100%">

- **Placeables:** scenery, things that react to clicks, and containers.
- **They can move:** a chest that opens, a mill that never stops, an altar that lights up at a click.
- **Real textures:** the game's own by name, so that a mill has the same wood and stone as the village, or photo textures.
- **People walk around them,** and through an arch if there is room.
- **Your own hak** holds everything: model, pictures, walk map, table row and blueprint.

<img src="docs/images/moving.gif" alt="A windmill turns and a crystal floats over a stone altar beside an iron bound chest, in the Aurora toolset" width="70%">

> *Forge a longsword with glowing blue runes, and give it to the captain of the guard.*

<img src="docs/images/items.jpg" alt="A rune sword, a blue round shield, horned helmets and a lantern: their inventory icons, and the same things worn by a man, a woman and a dwarf" width="100%">

Left the icons on a grid like the inventory's, right three guards in the toolset. Their helmets are one model in other colors.

- **Weapons, shields, helmets and other items:** one model, and it is right in the hand, on the head and on the ground.
- **Inventory icons** are made from the model, in the size that kind of item has.
- **Helmets can take colors,** like the game's own: one model, many looks.
- **Helmets are closed and cover the whole head,** as the game wants them.

> *Make a silver scale armor with gold trim that everybody in my town guard can wear.*

<img src="docs/images/armor.jpg" alt="The same new armor worn by a human man and woman, a dwarf, an elf, a half-orc and two people with horned helmets, in the Aurora toolset" width="100%">

- **Armor and clothes:** modeled once, fitted to both sexes of all six races, slim and heavy.
- **It takes the item's colors,** has its icons, and moves with the body.
- **Piece by piece:** change only the shoulder pads, the torso, one hand or the boots of any armor.

<img src="docs/images/pieces.jpg" alt="A chainmail in the toolset's item window with a new torso, a spiked pad on one shoulder, other gloves and boots" width="70%">

> *Make a bog brute with horns and mushrooms on its shoulders. It should move like a troll.*

<img src="docs/images/monsters.jpg" alt="A new Bog Brute beside the game's troll whose movements it has, and a Geode Golem with its small copy beside the game's stone golem, in the Aurora toolset" width="100%">

- **Monsters** get the bones and all movements of a creature of the game. Nobody has to rig them.
- **One model, many sizes:** a whelp and a giant from the same one.
- **With portrait and blueprint:** abilities and attacks come from the creature it moves like.

> *Turn the troll into a frost troll that looks around while it waits, with a roar of its own.*

<img src="docs/images/movements.jpg" alt="Two film strips of a blue frost troll: it looks around while it waits, and winds up and strikes" width="100%">

- **Movements of their own:** the agent studies the original's, changes them, or takes yours from Blender.
- **New colors, pictures and sounds** for any creature, without modeling.
- **Checked before it is written:** the bones, the moment of the blow and the steps stay as the game needs them.
- **You can bring your own models** as `.glb` files, from Blender or any other program.

### It repairs its own mistakes

<img src="docs/images/repaired.jpg" alt="A windmill and a well with a black roof, smeared walls and missing stones, and the same two after the repair, with shingles, planks and whole walls" width="100%">

- **Every model is checked and repaired** before it goes into your hak, whether the agent or you made it.
- **The shape:** holes, faces turned inside out, missing backs, and surfaces that flicker.
- **The textures:** missing, smeared, far too large or small, with seams, or with a pale rim around leaves.
- **Your file stays as it is.** The agent tells you what was wrong, and what only you can decide.

### It finds textures by words

> *I need dark oak planks and a rusty iron for a jail door.*

- **More than 2,000 pictures of the game,** found by what they show, as a sheet to choose from.
- **In the right size:** it knows how many meters each one is made for.

### Sharper textures, for old things too

> *Make all faces and all monsters of the game four times as sharp.*

<img src="docs/images/faces.jpg" alt="The face of the game's barkeep and the head of its red dragon, each before and after: hair, skin and scales are sharp now" width="100%">

> *Do the same with the city tileset and all chainmail.*

<img src="docs/images/sharper.jpg" alt="Roof shingles, a cuirass and chainmail of the game, each before and after: the same picture, but sharp from near" width="100%">

- **For anything:** tilesets, buildings, monsters, faces, weapons and armor of the game, and what the agent made.
- **Many at once:** say *all faces*, *all monsters*, *all armor* or *everything*. You hear first how long it takes.
- **It matches:** same colors, same pattern, no seams, and armor still takes its dyes.
- **It runs on your own graphics card,** about a second for a small picture. Nothing is sent anywhere.
- **It leaves room for your game:** while you play, it takes only half of the graphics card.
- **Your game stays as it is:** the sharp pictures are in a hak of your own.

**Once before the first time:** run **`upscaler\setup.cmd`**, a download of about 90 MB. More about the [upscaler](upscaler).

**To let the agent model by itself:** connect a Blender tool, with [three commands](submodules#set-up-rust-blender-mcp).

<img src="docs/images/divider.svg" alt="" width="100%">

## 🎁 Give it to others

> *Pack my module for my players.*

```text
Millbrook 1.0
├── READ ME.txt    how to install it, what is in it, who made what
├── modules        your module
├── hak            its haks
└── music ...      only what it needs, each in the folder where the game looks for it
```

- **You also get a .zip** of it.
- **Nothing is forgotten:** scripts, music, portraits, movies and texts that the module points to are looked for, one by one.
- **You hear what is missing or broken,** before your players do.
- **Haks of other makers** can be left out: then the text says that players need them, too.

### See changes in the running game

> *Show it in my game.*

- **No closing, no waiting:** a new color or model is there when you enter the area again.
- **It cleans up:** say *I'm done*, and only what was put there is taken away.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🏠 No Claude? Use the local agent

A model on **your own computer** can use the same tools, with no account and no usage limit.<br>
You talk to it in a terminal. It is smaller than Claude, so give it smaller tasks.

```text
❯ Add a goblin camp north of the pond
● I'll open the module and look at the meadow first.
  › Opens the module test
  › Brings goblinmeadow into view
❯ make it three tents, not two
  Noted, for the next step.
```

1. In the folder `local_agent`, run **`install_agent.cmd`**. It looks at your graphics card, advises a model and asks once.
2. Run **`agent.cmd`** there, and type what you want.

Everything stays in that folder: a private copy of [Ollama](https://ollama.com), which runs the model, and the model itself.<br>
Nothing is installed into Windows. `install_agent.cmd --remove` deletes it all again.

| Your graphics memory | Model | Download, plus 1.8 GB for Ollama |
|---|---|---|
| 4 to 8 GB | `qwen3.5:4b` | 3.3 GB |
| 12 to 16 GB | `qwen3.5:9b` | 6.6 GB |
| 24 GB or more | `qwen3.8:27b` | 18 GB |

On a 16 GB card, the first two each opened a module and did three requests in under a minute.<br>
The 4B needs about 5 GB, so it is slower on a 4 GB card. The 27B is not tried yet.

- **Same stop key:** Ctrl+Alt+End, or Esc in its window.
- **Say several things at once,** or while it works. It does them all, and the program checks that none was forgotten.
- **[Fast mode](#-fast-mode)** works here too: say "quickly", or type `/fast` before a request.
- **It saves often,** into its own copy of your module.
- **Long talks don't end:** the older part becomes a summary. `/resume` goes on with your last talk.
- **It cleans up after itself:** talks stay on your computer, at most 10 of them, for at most 30 days.

It is new: check its work. More in [The local agent](docs/LOCAL_AGENT.md).

<img src="docs/images/divider.svg" alt="" width="100%">

## 🔧 How it works

```mermaid
flowchart LR
    You(["🧑 You"]) -- "plain words" --> Agent["🤖 Claude or<br>the local agent"]
    Agent -- "tools" --> Server["Aurora toolset MCP"]
    Server -- "its own clicks and keys" --> Toolset["Aurora toolset"]
    Toolset -- "text and pictures" --> Server
    Toolset -- "saves" --> Module[("NAME_agent.mod")]
    Module -- "is read to check the result" --> Server
    Module ~~~ Room[" "]
    style Room fill:none,stroke:none
```

Its clicks and keys go to the toolset only, not through your real mouse. More in [How it works](docs/HOW_IT_WORKS.md).

## 🔒 Safety

- **It works on a copy,** `NAME_agent.mod`. Your own module is never opened.
- **You can go back in time:** *"Make it as it was half an hour ago."* The copy is backed up while it works.
- **You test first.** It asks if you played the copy and all is fine before it replaces your own module, and keeps a backup.
- **Rather not be asked?** Put an empty file `dont_ask.txt` beside `setup.cmd`, and it just keeps going.
- **It stays where it belongs:** the toolset with its windows and menus, this project, the game and your Neverwinter Nights folder.
- **Any other folder needs your yes.** The question goes to you, not to the agent, and `permissions.txt` keeps your answer.
- **Questions are read, not clicked away.** It is told to ask you before anything is overwritten or deleted.
- **It goes online for two things only,** and after your yes: free sounds, and what is known about a fault of the toolset. Only the words it looks for go out. Claude still sees the text and pictures it is shown.
- **With the local agent,** even those stay on your computer.

The limits are in [Safety](docs/SAFETY.md).

### When the toolset stumbles

The Aurora toolset is old, and shows an "Access violation" now and then, also when people use it by hand.

| | |
|---|---|
| 🩹 **It is closed for you** | The agent learns what happened, why, and what helps, and goes on |
| 🔄 **A broken toolset starts again** | From the last save, and the step is done once more |
| 📖 **It remembers** | Each fault, what was being done, and what helped |
| 🌐 **It looks it up** | With the game's makers, the wiki and the players' forum, if you allow it |

More in [Using it](docs/USING.md#when-the-toolset-stumbles).

## 📚 Documentation

| For builders | For people and agents who continue this project |
|---|---|
| [Setup](docs/SETUP.md) | [How it works](docs/HOW_IT_WORKS.md) |
| [Using it](docs/USING.md) | [Working on it](docs/DEVELOPING.md) |
| [The local agent](docs/LOCAL_AGENT.md) | [Status](docs/STATUS.md) |
| [Safety](docs/SAFETY.md) | |
| [Linux](docs/LINUX.md) | [Tile maker](nwntilemaker) |

**[Patch notes](patchnotes/README.md)** tell what each update changed and what it does for you.

All of it, with the agent's guides and a list of all tools, is in the **[wiki](https://github.com/2cwldys/aurora-toolset-mcp/wiki)**.

<img src="docs/images/divider.svg" alt="" width="100%">

<div align="center">

**[License](LICENSE.md)**

<sub>A fan project. The tool and its author are not associated with BioWare, Beamdog or Anthropic, and it is not confirmed that they endorse it.<br>
Neverwinter Nights and the Aurora toolset belong to their owners.</sub>

</div>
