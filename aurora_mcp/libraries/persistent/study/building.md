<!-- study: feature | 🏗️ | Houses that players build | A plot, a building site and a house that is still there after a restart, and a trade for builders that needs all other crafts | none | build_stages.webp -->
# Houses that players build

Somebody buys a plot by the river. For a week there is scaffolding on it, and people argue about who still owes the nails. Then a house stands there, with a door that knows its owner. This page tells how that is done in Neverwinter Nights, what a **trade for builders** needs, and what goes wrong. It belongs to the library for [persistent worlds](persistent.md) and goes on where [Settlements](settlements.md) ends.

> [!NOTE]
> **Thanks to those whose work this is about**
> - **Snafulator**, for [Persistent House Building](https://neverwintervault.org/project/nwn1/script/persistent-house-building): the permit, the ghost of a house, the building site.
> - **Gigaschatten**, for the crafts, and for the furniture that players set down in [Gigaschatten](../../gigaschatten/study/gigaschatten.md).
> - **Mithreas** and all who worked on [City of Winds](https://github.com/Mithreas/CoW), where broken furniture leaves remains that can be mended. Mithreas gave the consent to learn from it here.
> - **Zunath** and all who made [Star Wars: Legends of the Old Republic](https://github.com/zunath/SWLOR_NWN) (MIT License), for its player cities.
>
> None of their files are in this project, and none of those named here answers for this page. The whole credit is in [CREDITS_SETTLEMENTS.txt](../CREDITS_SETTLEMENTS.txt).

> [!TIP]
> **One sentence makes it.** *"Six plots by the river where players can build houses"* brings the plots, the building sites, the houses with their inside, the upkeep and the rules for tearing down. All of it stays over a restart, with no NWNX and no hak.

<div align="center">
<img src="../../../../docs/images/build_stages.webp" alt="Three stages on a meadow: a sign with logs and firewood, then scaffolding, then a finished half-timbered house" width="90%">
</div>

*From left to right: the plot, the building site, the house. All of it comes with the game.*

## Say it like this

| You say | What you get |
|---|---|
| *"Six plots by the river where players can build houses"* | A sign and flat, free ground for each, as near to the water as there is room |
| *"500 gold each, 50 gold a week"* | What a plot costs, and the upkeep of a finished house. *"No upkeep"* works, too |
| *"Millbrook becomes a settlement: a mayor, 10 % tax, six plots for houses"* | Both at once. The town sells the plots, and the gold goes into its treasury |
| *"A small house needs material worth 3000 gold"* | Dearer or cheaper to build. A large one takes twice as much, a tower four times |
| *"A stage takes 3 days"* | More work. The usual are 2 days for each of the four stages |
| *"Each player can have two houses"* | The usual is one, counted by the player and not by the character |
| *"The town can't tear down houses"* | Only the owner and a dungeon master can |
| *"Houses can be raided in a war"* | Raids are off until you say so. *"Nobody can raid houses"* takes it back |
| *"Inside, the houses look like Small House"* | Your own area is the inside of all of them |
| *"Two more plots"*, *"no plots"* | More of them, or none |

What a player does then: click on the sign, choose a house, bring material, work. Everything is in the talk at the sign and at the house.

## How it goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_building_tall.svg">
  <img src="../../../../docs/images/flow_building.svg" alt="A player buys a plot. The building site asks for material, and all crafts bring it. When a stage is full it is worked on, then the next one begins. After the last stage the house stands, and each week it costs upkeep" width="100%">
</picture>

## Three ways, from easy to hard

The sentence makes the second one. The other two are for a world that wants it differently: your agent writes the scripts for them with you.

| | What is done beforehand | What the script does | Good for |
|---|---|---|---|
| **1. Behind scaffolding** | The real house stands in the area, its door is locked, its inside is made | Takes the scaffolding away and unlocks the door | A first try, and small servers |
| **2. On a plot** | A place is marked, nothing stands there | Puts up the house, and makes its inside when somebody comes in | Most servers |
| **3. Anywhere** | Only the area is open for it | Also looks whether the ground is flat, free and allowed | Wilderness, many players |

**With scripts of your own begin with the first.** Nobody sees the difference from outside, the house has a real door, and it can't stand crooked. The finished house is then a home like any other: with Gigaschatten or a [settlement](settlements.md) it can be set up with a sentence.

## Houses that the game brings along

<div align="center">
<img src="../../../../docs/images/build_houses.webp" alt="Six medieval houses and a stone tower side by side on a meadow" width="90%">
</div>

They are placeables, so a script can put them up. They are part of the Enhanced Edition: **your players need no hak.** Numbers are rows of `placeables.2da`. The ground is what nobody can walk through, in meters.

| Row | Name in the table | Ground | Size, for the builder | |
|---|---|---|---|---|
| 15366 | Building - House, Medieval 1 | 4 x 7 | Small | Narrow, with a chimney |
| 15367 | Building - House, Medieval 2 | 6 x 6 | Small | An arch as the way in |
| 15368 | Building - House, Medieval 3 | 5 x 6 | Small | With a small tower |
| 15369 | Building - House, Medieval 4 | 7 x 7 | Large | Round, of stone |
| 15370 | Building - House, Medieval 5 | 11 x 5 | Large | Long: more than one tile |
| 15371 | Building - House, Medieval 6 | 6 x 7 | Large | Wide roof |
| 15372 | Building - Tower, Medieval 8 | 8 x 8 | Tower | A keep for a guild |

For the building site: scaffolding (627 small, 628 large), a woodpile (108), a log (635), tents for the first night (434, 435), rough stone fences (15373 to 15375).

- Roofs reach farther than the ground does. Leave 3 m more on each side.
- Their doorways look in different directions: to the south at 15367, 15369 and 15370, to the west at 15371, to the east at the others. The script turns each one to the street.
- They don't open, and nobody can look in. Inside is an area of its own.

## Step by step

What the scripts of the sentence do, and what to think of when you write your own.

### 1. Decide who may build, and how much
Ask this first. It can't be changed later without a quarrel.

| Question | A good beginning |
|---|---|
| How many houses for each player? | One, counted by the key of the game and not by the character |
| How many in one area? | As many as you marked. Somebody will want one more |
| Who gives the plot? | A clerk, for gold. In a settlement the town, for a fee |
| What if nobody comes any more? | 30 real days without upkeep, then it falls into disrepair |

### 2. Mark the plots
A waypoint for the middle of each house, turned the way its front shall look, and a sign beside it. Number them, and **never use a number again**: everything that is kept hangs on it.

### 3. The building site
The player buys the plot at the sign, and wood and a log lie there. Then they click on things in their bag, one after the other. Each is counted, taken away and written down **at once**, and of a stack only as much as is needed. The sign says what is still missing. From the second stage on there is scaffolding.

| Kept for each house | Why |
|---|---|
| Plot, kind of house, name | To put it up again |
| Owner: identifier of the character, key of the player | Who may come in, and how many each player has |
| Stage, and what is already there of each material | So that a restart costs nothing |
| Paid until, as a real date | Upkeep |
| Guests, one row for each | The door asks them |

The database of the game itself is enough. No NWNX.

### 4. The inside
**An area of the module is the pattern.** The first time somebody comes in, `CreateArea` makes a copy of it with a tag of its own, such as `HOUSE_12`. All ways out of a copy still lead where those of the pattern lead, so the script has to set them. Making it at the first visit and not at the start keeps the start short.

Empty copies can be taken away again with `DestroyArea`. It refuses while a player is inside.

### 5. The door
A script can't make a door: `CreateObject` knows people, items, placeables, shops and waypoints. Two ways around it:
- **The house is the door.** Make it usable, and a click asks who it is. The houses above have their spot for that already.
- **A door as a placeable** in front of it, rows 15036 and 15379 to 15381.

The click compares the visitor with the **owner in the database** and with the guests.

### 6. What lies inside
One chest for each house, saved under the number of the house, with a limit such as 40 things. Furniture that players set down is a row for each piece: the house, what it is, where it stands. City of Winds stops at 60 in an area.

### 7. After a restart
At the start all plots are read, and each gets its sign, its scaffolding or its house. Insides come with the first visitor. Who left the game inside a house now stands nowhere: send them in front of their door.

### 8. Upkeep, and the end
Each real week costs something. With the sentence a house stands for 30 days for which nobody pays, and its owner hears about it when they come into the game. In Legends of the Old Republic a city that owes for 30 days is taken away at the next start. **Tell the owner beforehand,** and put what lay there into a storage. Losing the house is a story. Losing the sword from the chest is a reason to leave.

## A trade for builders

The idea came from a player: a craft that **depends on all the others**. A smith can live without a tailor. A builder can't.

### Why it works
- **Everybody is needed.** Even the cook, for hungry workers don't build.
- **It uses things up.** Most crafts end in a sword that lasts forever. A house swallows eighty nails, and next month it needs a new roof.
- **It takes days, and everybody sees it.** Scaffolding on the square is the best notice there is.

### What each craft gives

The six are those of Gigaschatten. With other crafts take what comes close. **The site knows material by its name:** wood, stone, iron, cloth, food, mortar, glass, paint and their like. So whatever your crafts make is of use, and nine finished things are there as well, from *Wooden Beam* to *Meat Pie*. Give them to a shop, a chest or a craft.

| Craft | Parts for a house |
|---|---|
| **Carpentry** | Beams, boards, shingles, frames for windows, a door without its iron |
| **Forging** | Nails, hinges, a lock, tools that wear out |
| **Alchemy** | Mortar, varnish, paint |
| **Tailoring** | Rope for the scaffolding, sheets against the rain, curtains |
| **Art** | Glass, carvings, the sign above the door |
| **Cooking** | A meal for the workers, for each stage |

### What the site asks for

Of all the material of a house, in hundredths of its worth. A small one takes 1,000 gold, so each hundredth is 10 gold.

| Stage | Wood | Stone | Metal | Cloth | Mortar | Glass and paint | Food |
|---|---|---|---|---|---|---|---|
| **1. Foundation** | | 15 | | 3 | 5 | | 2 |
| **2. Frame** | 18 | | 4 | 3 | | | 2 |
| **3. Walls and roof** | 15 | | 4 | | 4 | | 2 |
| **4. Doors, windows, paint** | 4 | | 6 | 5 | | 8 | |
| **Mending a damaged house** | 12 | | 5 | | 5 | 3 | |

### A cottage in pieces

An example of ours, for recipes of your own. Change the numbers, but keep this: **no stage is made by one craft alone.**

| Stage | Material | Crafts |
|---|---|---|
| **Foundation** | 10 stones, 6 mortar, 2 rope, 4 meals | Alchemy, tailoring, cooking |
| **Frame** | 12 beams, 3 nails, 2 rope, 4 meals | Carpentry, forging, tailoring, cooking |
| **Roof and walls** | 10 boards, 8 shingles, 4 nails, 4 mortar, 4 meals | Carpentry, forging, alchemy, cooking |
| **Fittings** | A door, 2 hinges, a lock, 4 windows, 4 curtains, 2 paint, a carving | All but cooking |

"Nails" are kegs, not single ones. Stone comes from the quarry without a craft.

### What the builder does
Without a craft of their own the builder is only a collector. So:
- **When a stage has its material, it is worked on.** Once each real day, and several may help.
- **A builder has a rank,** which rises with each day of work. It decides what one may build:

| Rank | From | A day counts as | May work on |
|---|---|---|---|
| Helper | the beginning | 1 | Small houses |
| Builder | 4 days' worth of work | 2 | Large houses, too |
| Master of the trade | 16 | 3 | Towers, too |
| Master builder | 48 | 4 | All |

- **The building site is the workstation.** It needs no recipe book.
- **Owner and builder are two people.** The owner puts gold into the site, and whoever works gets their part of it each day. Then nobody runs away with it.

### With Gigaschatten
- **The parts are recipes** in the six crafts that are there, made by a dungeon master in the area for trade. A recipe takes up to five different materials and gives up to five things.
- **What a part is worth decides the work:** one point for each 125 gold. Beams worth 500 gold take 4 points. A character of level 10 with all points in crafts has about 20 a day.
- **Don't add a seventh craft to the six.** That number stands in skills, points, recipes, conversations and tools. Keep the rank of the builder in a variable of your own, and give it to the building site.
- **Group the parts under one heading** in the book of trade, so that builders find them.

## Tearing down, raiding, burning

**Yes, a house can be destroyed,** and you decide by whom, with a sentence: *"the town can't tear down houses"*, *"houses can be raided in a war"*. A house that nobody can ever touch makes a war of towns a play. A house that anybody can burn at four in the morning empties the server.

### Who may do it

| Who | When | What it costs |
|---|---|---|
| **The owner** | Always | Half of what the material was worth comes back, in gold |
| **The town** | A leader decides, it is written down for all to read, and three real days go by | What the owner paid for the plot |
| **An enemy** | Only in war between two towns, once a day for an hour, and only while somebody of the other side is in the game | The house has to be beaten down twice: 200 hit points for a small one, 800 for a tower |
| **Fire or storm** | A dungeon master, at the sign | Only damage at first |
| **Nobody comes any more** | 30 days without upkeep | Nothing |

### Step by step down
A house doesn't vanish at one blow. It goes down as it went up, stage by stage:

| State | What one sees | What it means |
|---|---|---|
| **Whole** | The house | Nobody can harm it |
| **Damaged** | Smoke and flames (15197, 151), scaffolding | The door doesn't lock. It is mended with a quarter of the material and half the work |
| **A ruin** | Rubble (343, 730, 731) | Nobody gets in. The plot still belongs to the owner, for two weeks, and the foundation holds: on it goes with the frame |
| **Cleared** | The sign on the empty plot | Whoever wants it can buy it |

In City of Winds a piece of furniture that is smashed leaves **remains**. The same craft mends it, for at most 25 points, however dear it was. If the remains are smashed as well, it is gone.

### How the script does it
- **As long as nothing is allowed, the house has its plot flag.** Then no weapon and no fireball does anything. A raid takes it away with `SetPlotFlag`, for that hour only.
- **The house has hit points,** and `SetHardness` decides how much each blow does. Its events OnDamaged and OnDeath tell the script when a state is over.
- **A house of the tileset can't be broken.** Where the house stands behind scaffolding from the beginning, its door is what gives way, and rubble and smoke are set in front of it.
- **The order matters.** First the new state goes into the database. Then what lies inside goes into the storage of the owner. Then everybody inside is set in front of the door. Then the inside is destroyed, and at last the house itself. If the server stops in between, nothing is lost and nothing is there twice.
- **Never the things of the player.** Whoever makes a ruin of a house gets a twentieth of the treasury, 500 gold at most, and not the sword from the chest.

### Breaking in without destroying
In City of Winds a locked home offers a stranger four ways: pick the lock, bash the door, cast Knock, or disarm the trap first. Better locks and traps cost the owner more upkeep. A guard close by sees the picking and hears the bashing. The sentence doesn't make that. For a built house of your own it is worth a script.

## With a settlement

| | How it works together |
|---|---|
| **Plots** | The town sells them, and the fee goes into its treasury |
| **Who decides** | Whoever has the right for store fronts also gives plots, and orders a house to be torn down |
| **Citizens** | "Only citizens can rent" counts for plots as well |
| **Upkeep** | Goes to the town each week, like the rent of a home |
| **The banished** | Lose the way to their house, not the house. After 30 days of no upkeep it goes the way of all others |
| **Goods** | Wood, metal, cloth and stone for the site can be bought at the market of the town |
| **Its own buildings** | Walls, a storehouse, a bridge: building sites for which the leaders ask. That gives them something to spend the taxes on |
| **War** | Allows raids, if you said so. The leaders order one at their own clerk, under "Our neighbors". For that hour the guards let the enemy in, and afterwards send them out |
| **The book** | Who bought, who built, who burned it down: all of it stands on the notice board |

## With Gigaschatten

| Its part | What it does for a built house | Think of |
|---|---|---|
| **Crafts** | The parts are recipes in the six crafts | No seventh craft, see above |
| **Homes for rent** | A house behind scaffolding becomes a home with a sign and a key | The home is free again when its owner stays away for the time you set, 7 days in the blueprint. Give a built one 60, or somebody else rents it |
| **Furniture** | Players set it down inside, up to 40 pieces | It is saved under the tag of the area. Give the inside the same tag at each start, and the furniture is there again |
| **Storage chest** | Keeps what lies inside | Also by its tag: one of its own for each house |
| **Bank** | Upkeep can be taken from the account | It can be up to 1,000 below nothing. More than that is not paid |
| **Court** | Whoever burns down a house in peace can be accused | A dungeon master or a judge decides |
| **Areas** | The inside needs the scripts that each area there has | Make the pattern with them, then each copy has them |

## How two others do it

| | Persistent House Building | Legends of the Old Republic |
|---|---|---|
| Where | In a marked field, turned in steps of 90 degrees | In a city of the players, up to a limit |
| How it begins | A permit is used. A ghost of the house stands there for 4 seconds | The house is an item, and it is set down |
| Building | 4 times one material | It stands at once. The work is in making the item |
| Inside | A copy of an area, at the first visit | A copy of an area. Four forms each of small, medium and large houses |
| Furniture | Chests | More than 500 pieces, each an item that can be taken up again |
| Rights | The owner | Single switches: come in, set down furniture, use the storage, rename. For each, whether they may pass it on |
| After a restart | All at the start | 5 things at a time, 5 times a second. What somebody wants to enter comes first |
| Needs | NWNX | NWNX, C#, Redis |

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| All houses but the last are gone after a restart | A value was read inside of `DelayCommand`. The game reads it only when the time comes, and the row is gone by then | Put it into a variable first, then delay |
| The house has vanished after the server was started again | It was never written down | Write first, then build. Look into the database after the first house |
| Material was lost at the restart | Only the finished stage was kept | Write down each piece as it goes in |
| Everybody gets in | The visitor was compared with themselves, not with the owner | Test with a second player, always |
| Who goes out stands in a stranger's house | The way out of the copy still leads to the pattern | Set each way out after `CreateArea` |
| Two houses share a chest | It is saved by its tag, and copies have the same | Save by the number of the house |
| Things kept for the inside belong to another house | Copies get `nw_1`, `nw_2` and so on, new at each start | Never keep that name. Keep the number |
| A house stands in the air or in the ground | A placeable takes one height, but the ground has several | Marked plots. Or compare the height at all four corners |
| Nobody can walk in the village any more | Houses block the ways | Plots beside the road, never on it |
| Two sites on one plot | Two players clicked at the same moment | Take the plot in the database first, then the gold |
| The server becomes slow | An inside for each house, and all of them stay | Take away those in which nobody was for an hour |
| A house burned down while everybody slept | A raid was allowed at any time | Only in war, and only while a defender is in the game |
| Whoever was inside is lost after the raid | The inside was destroyed around them, or `DestroyArea` refused | Everybody out first, then ask what it answered |
| One player owns the street | Characters were counted | Count the key of the game |

**If you use Persistent House Building 0.2 as it is,** mend these first. We found them by reading:
- With saving switched on, the line that saves a new house names six fields and gives seven values, so nothing is saved.
- A house that is half built loses its progress at a restart: it is written under one name and read under another.
- The door compares the visitor with the visitor, so everybody gets in.
- Its description says that it is free only for projects that are open, too. Ask before you pack its model of a house.

## For agents

```python
guide("towns")
preview(what="Building - House, Medieval 2")
use_ready_part(what="six plots by the river where players can build houses, 500 gold each, 50 gold a week")
use_ready_part(what="houses can be raided in a war")
use_ready_part(what="how is it?")
```

- **Hand on the user's own words.** `use_ready_part` finds the ground, makes the inside and puts in the scripts. It says NOT DONE or STILL OPEN if something is missing: tell the user.
- **The material has to come from somewhere.** The blueprints are `au_m_beam`, `au_m_board`, `au_m_iron`, `au_m_rope`, `au_m_stone`, `au_m_mortar`, `au_m_glass`, `au_m_paint` and `au_m_pie`. Offer a shop with `make_shop`, or recipes.
- **In the module:** the sign has the variables `AU_PRICE`, `AU_RENT` and `AU_SIZE`, the waypoint `AU_PLOT_` and its number is the middle of the house. Both can be moved. The rules are `AU_BUILD_COST`, `_WORK`, `_MOST`, `_TOWN`, `_WAR` and `_INSIDE` in the module. The scripts are `au_build_inc`, `au_build_do_inc` and `au_build_if_inc`, parts of `au_town` and `au_town_if`: compile those two after a change.
- **In the database `au_town`:** `front` has the owner and until when it is paid, `house` the look, the state and the stage, `part` what was brought, `builder` the ranks, `raid` the raids.
- **For another way than this** ask in one message: how many players, whether NWNX runs, which crafts there are, and what shall be different.
- **Behind scaffolding:** build the village with houses that have an inside. Lock the door, set scaffolding in front, and write one script for the site with `make_script`. When the last stage is full, it removes the scaffolding, unlocks the door and remembers that. At the start of the module the same script reads the database and does it again.
- **A home for rent is not a home that was built.** `use_ready_part` sets up a door for rent. For an owner who builds, the script of the site decides who may come in.
- `CreateObject` makes no doors and no triggers. `CopyObject` can copy both.
- `GetIsInSubArea` tells whether somebody has walked into a trigger, not whether a point lies in it. For building anywhere, choosing the spot is `EnterTargetingMode`, and the answer comes in the event OnPlayerTarget with `GetTargetingModeSelectedPosition`.
- For the ground: `GetGroundHeight` at the four corners, where -6.0 means nothing is there, and `GetSurfaceMaterial`.
- Owner: `GetObjectUUID` of the character, and `GetPCPublicCDKey` to count houses for each player.
- `CreateArea` takes the area as it was built, `CopyArea` as it is now. `DestroyArea` gives -2 while players are inside.
- `SetTile` can put a real building of the tileset into an area while the game runs. The things on that tile keep their height, and people may get stuck. Only with nobody near.
- Recipes in Gigaschatten are made in the running game and not in the toolset. Write the list for the dungeon master.
- Rows and sizes were read in the game of December 2026. The numbers for houses are ours. What stands about the other worlds was read in their sources.
