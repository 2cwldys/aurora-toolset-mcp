<!-- study: feature | 🌗 | Inside Gigaschatten | Each system of the persistent world one by one: what players see of it, how it works, what you set, and what breaks it | inside_giga | flow_giga_hour.svg -->
# Inside Gigaschatten

*Why is my treasure chest empty? What does it cost to die? Why can nobody go to my new portal?* This page goes through the persistent world of Gigaschatten system by system. For each one it says what players see, how it works, what you can set, and what breaks it.

> [!NOTE]
> **Thanks to those whose work this is about**
> - **Gigaschatten**, the original creator of the module and of all its tools.
> - **Mithreas**, who added to its scripts and mended them.
> - **Arelith**, the persistent world that has shown for many years what a world with such tools can be.
>
> Everything here was read from the scripts of version 4 of the module and is told in our own words. No script and no text of it is in this project: the module is [on the Neverwinter Vault](https://neverwintervault.org/project/nwn1/script/gigaschattens-pw-engine-v4-arelith-edition). In your own copy your agent can read each script and explain it to you. **If somebody has changed your copy, numbers in it can be others.**

New to it? Begin with [Gigaschatten](gigaschatten.md): how to open it, make an area and set up its parts.

## Say it like this

| You want to | You say |
|---|---|
| Know how a system works | "How does the court of this module work?" |
| See what there is | "What does this module have?" |
| Let players live there | "The door of the mill becomes a home for rent, 500 gold, 7 days" |
| Let them travel | "Put a planar portal beside the temple" |
| Let them write to each other | "Put a message board called "Harbor News" beside the inn" |
| Let them mine and gather | "Three iron veins beside the cliff, 40 %" |
| Give an area its mood | "Put an ambience for a forest in the Old Wood" |
| Change its rules | "Put an area setting for PvP in the arena" |
| Find what is wrong | "Look over what is set up" |

## Real time and time of the game

The calendar of the game runs faster than a clock. How much faster is set in the module: with 6 minutes for an hour of the game, as in the original, a day of the game is over after 2.4 hours. Some things count one, some the other.

| Real time | Time of the game |
|---|---|
| Rent of homes and shops | Hunger, thirst and tiredness |
| Trials and penalties of the court | Treasure, ore and bushes that come back |
| Fights in the arena | The power of the gods, prayers |
| The wait before one may come back to life | Craft points |
| How often a thief can steal from players | When an empty area is cleaned |

## What happens each hour

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_giga_hour_tall.svg">
  <img src="../../../../docs/images/flow_giga_hour.svg" alt="Each hour of the game the gods gain power, players get hungry, thirsty and tired, empty areas are cleaned, and the time is saved. Then the next hour" width="100%">
</picture>

- **The gods** gain power, see below. Once a day their presence falls.
- **The players** get hungry, thirsty and tired. Whoever has moved since the last hour also gets a little experience for playing their role. Whoever hasn't sits down.
- **Areas are cleaned:** dead creatures go, and in an area where nobody was for an hour of the game also what lies on the ground, and what was put there while the server ran. Monsters go two hours after they came. What you place in the toolset stays.
- **The time is saved,** so the calendar goes on where it was after a restart.

A module can restart its server by itself after a set time. In the original that is off.

## Homes, shops and money

<details>
<summary><b>Homes for rent</b></summary>

- **Players** use the sign beside a door and pay. The door then opens for them, for whoever has a key from them, and for dungeon masters. It locks itself again behind them. As long as nobody has rented the home, anybody can go in.
- **Keys** come from the sign. A new owner has a new lock: old keys don't fit any more.
- **The rent time counts anew each time the owner opens the door or reads the sign.** So a home only becomes free when its owner has stayed away that long. Someone who comes once a week needs more than 7 days.
- **You set** the price, the time in real days, and a number for each home. The blueprint has 50,000 gold and 7 days.
- **It breaks** when two homes have the same number: whoever rents one has both. `use_ready_part` gives each a number of its own.

</details>

<details>
<summary><b>Shops that players run</b></summary>

- **Players** rent it at its sign and put things in, up to 20 are saved. The price of all is set in percent of their worth, from 1 to 1,000. Others can take something out, are asked, and pay. The gold goes to the bank account of the owner, also while they are away.
- **You set** the price, the time in real days, and a number. The blueprint has 2,500 gold and 2 days.

</details>

<details>
<summary><b>Bank and storage chests</b></summary>

- **The bank** has an account for each player, up to 10,000,000 gold. They can draw 1,000 more than they have.
- **A storage chest** keeps up to 20 things, or as many as you say. It is saved when somebody closes it, under its tag. Two chests with one tag overwrite each other.

</details>

## The body

<details>
<summary><b>Hunger, thirst, tiredness and drink</b></summary>

- **Players** have four values from -100 to 100 %. Food lasts for 48 hours of the game from full to empty, water and rest for 24. Sitting makes one tired only half as fast.
- **Below 0** abilities sink. **At -100** one dies.
- **Alcohol** has a value of its own, and wears off faster with more constitution.
- **You set** wells, kegs, and food in shops and treasure. A well has the quality of its water: at 80 % one in five who drink falls ill.
- **To turn it off** for an area, put the area setting for it there. Nobody gets hungry in there.

</details>

<details>
<summary><b>Resting</b></summary>

- Nobody rests in armor of chain or heavier, and only who is tired enough: at 50 % or below, spellcasters earlier. The area setting *Always rest* takes that second rule away.
- Monsters of the area can fall upon sleepers, unless a companion close by is awake.
- **Spells that were cast stay used** when a player leaves the game and comes back. So do wounds.

</details>

## Dying and coming back

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_giga_death_tall.svg">
  <img src="../../../../docs/images/flow_giga_death.svg" alt="A player dies. If their god hears them, they stand up again at once. If not, they go to the area of the dead, and a body with their gold stays behind. The soul gate brings them back to the tombstone that they used last, for experience" width="100%">
</picture>

1. **At 0 hit points they bleed.** Each round they have a chance of one in ten to stop it. At -10 they are dead.
2. **Their god may raise them,** see below. Not if another player killed them.
3. **If not, they pay 25 experience for each level.** That never costs a level, and nothing at all if another player killed them.
4. **They come to the area of the dead.** A body with their gold stays where they fell. Others can pick it up and carry it, and a spell can raise the dead from it.
5. **The soul gate brings them back** to the tombstone that they used last. That costs 50 experience for each level up to level 10, 100 up to level 20, and 200 above. This can cost a level. Nobody falls below level 3.

**In an area for fights between players** none of this counts: they stand up again after 20 seconds.

**You set** tombstones in your towns: whoever never used one comes back at the one place for all. You can also have the module make players wait at the gate. **It breaks** when the area of the dead or the respawn waypoint is taken out.

## Experience

- **For a kill** there is 25 for an equal opponent, up to twice as much for a stronger one, and nothing for a much weaker one. A boss counts four times.
- **Groups** do best with up to four. From seven on each gets less, and with ten or more nothing. Everybody within 40 meters counts.
- **For playing one's role** there is a little each hour of the game, as much as a dungeon master has set for that player.
- **For getting there:** a trigger for a reward gives each player its experience once, until the server restarts.
- **New characters** lose what they bring along, begin at level 2 with the things from a chest in the area for the inventory, and choose their subrace. There are 19 of them, and 4 special ones.

## Monsters, bosses and treasure

<details>
<summary><b>Encounters and bosses</b></summary>

- **A dungeon master sets them in the running game,** with an item. For each area there are up to 30 kinds of creatures, each with a chance, and up to 5 bosses, each at its spot.
- Up to 25 spots in the area are chosen by chance. At each up to 6 creatures come, by how strong the players close by are.
- **They are saved under the tag of the area.** Two areas with one tag have the same monsters.

</details>

<details>
<summary><b>Treasure chests</b></summary>

- **Players** open an empty chest, and it fills itself. Six hours of the game later it can do so again. Whoever breaks it open gets only gold.
- What it gives are copies of things from a container in the area for the inventory:

| Chest | Things | Worth at most, each |
|---|---|---|
| Low | up to 2 | 2,500 |
| Medium | up to 3 | 7,500 |
| High | up to 4 | 22,500 |

- Often there are fewer, or none. Gold comes on top, up to 2,000. What is worth more than 100 gold isn't identified.
- **You set** what can be found: put your own things into the containers of the inventory area, in the running game.
- **It breaks** when you change the tag of a chest: the tag says from which container it takes things, and how much they may be worth.

</details>

## Gathering and crafts

<details>
<summary><b>Ore, gems, wood, clay and bushes</b></summary>

- **Ore, gems, stone and trees are hit with a weapon.** For each 25 damage there is one throw of the dice for a piece. When it is broken, it comes back two hours of the game later.
- **Clay, sand and bushes are opened.** There are five throws at once, and again after three hours of the game.
- **You set** the chance of a throw, and what is given. In the original iron has 70 %, silver 30 %, a diamond 10 %.

</details>

<details>
<summary><b>The six crafts</b></summary>

- They are carpentry, cooking, forging, alchemy, tailoring and art. Each has a workstation of its own.
- **Players** get 2 points for their crafts with each level. They put the material in, choose a recipe and work on the piece. How much one can work in a day of the game depends on these points. A valuable piece takes several days, and what is unfinished keeps its progress.
- **Recipes** are made by a dungeon master in the area for trade, up to 500 for each craft. The book of trade tells players what can be made of what.

</details>

<details>
<summary><b>Basin and mirrors</b></summary>

- **The enchantment basin** adds a power to the one thing that lies in it. The price is what the thing is worth more by it. Wizards with a focus on enchantment pay less, up to 35 %.
- **It can destroy the thing:** the more it is worth, the likelier, at least 5 % and always from 10,000 gold on. It shows the chance before.
- **The mirrors** change colors and form of what one wears.
- Some powers are too strong for the world. They are taken away or made weaker when somebody puts such a thing on.

</details>

## Gods

- **Each of the 59 gods has presence and power,** both from 0 to 100, for all of their believers together.
- **Presence** rises by 1 for each 100 gold that somebody gives at an altar, and falls by 1 on each day of the game.
- **Power** rises each hour of the game by a tenth of the presence. Below a presence of 10 it goes to nothing.
- **A prayer** can be heard every three hours of the game. The presence is the chance in percent. The god feeds and strengthens the believer for 5 power, or heals them for 10. In a fight that second one costs experience.
- **Raising a believer from the dead** costs 25 power, and is tried once in twelve hours of the game.
- **You set** altars in your temples, and the book in which players choose a god that fits their alignment.
- **What people run into:** a god whom nobody gives anything does nothing. That isn't broken.

## Court

- **Players** go to the board, name another who is there, write what they did, and choose how hard the penalty shall be: a day, a week or two weeks.
- **Everybody else can judge** at the board, once each. After 15 minutes it is over. A dungeon master can end it at once.
- **The clearer the judgment, the longer the penalty.** At 80 of 100 and above the accused is guilty. Below 40 the one who accused is punished instead. Between them nothing happens.
- **Who is guilty can't enter the areas of that court.** Several penalties add up.
- **You set** the mark of the tribunal, the board, and the areas that belong to it. All of them name the same tag.

## Arena

- **Players sign up at the board,** eleven at most. The ranking also takes gladiators that you put there.
- **Two neighbors in the ranking fight,** from the last place up to the first. Both go in at the entry when they are called. Who doesn't come loses the fight.
- **A fight lasts up to 4 minutes.** If both still stand, the one with more of their life left wins. The winner has the better place. Both are healed, and nobody pays for dying there.
- **You set** eight things: the arena, its entry, exit and board, and four waypoints, in and out for each of the two. Their tags fit each other as they are.
- **What people run into:** the demo areas have no arena. A second arena needs another tag throughout. And the ranking is gone after a restart.

## Travel

<details>
<summary><b>Portals</b></summary>

- **Players use a portal once to make it theirs.** From then on it is in their list at every other portal.
- **The list shows the name of the area,** not that of the portal, and it counts for the whole area. So put one in each area, and give your areas names that people understand.
- One kind only sends, one only receives. A portal lens opens the list anywhere, once, unless the area forbids it.
- **What people run into:** a portal placed from the toolset's list as *Planar Portal* sends people away, but nobody can ever go to it. Only its part for the start of the server puts it into the list. `use_ready_part` takes the right one, and *"look over what is set up"* finds the wrong ones.

</details>

<details>
<summary><b>Where players are when they come back</b></summary>

- Their place is saved when they enter an area, and they are there again after a restart. An area setting turns that off, for an arena for example.

</details>

## Letters and boards

- **Players write letters** on writing paper, an item of the module: a title, and up to four pieces of text. They can read them aloud, copy them and give them away.
- **Used on a board, a letter hangs there** for all to read, up to 100 of them. Then the oldest goes. Only its author or a dungeon master can take it down.
- **You set** a board for each place. The tag has to begin like that of the blueprint, and boards with the same tag show the same letters. `use_ready_part` gives each its own.
- **What people run into:** the date beneath a letter is never right. The scripts save it under one name and read it under another.

## Furniture, weather and the rules of an area

- **Furniture** comes from items that players have. They put it up, and take it along again. Up to 40 pieces for each area are saved, under its tag.
- **An ambience** gives an area sky, fog, light and weather. There are 24 kinds, from a village to hell. They change between day and night, and the weather now and then.
- **Area settings** are placed anywhere in an area. They show the map, allow fights between players, or allow rest everywhere. Others turn a system off there: hunger, dying as above, travel, magic, saving where one was, or giving things away. Players are told when they come in.

## Between players

- **Stealing:** what a thief takes from another player is noted. They can do so once in five minutes. If the owner kills the thief, it comes back.
- **Languages:** 14 besides Common. Who doesn't know one hears only strange words.
- **A chain** leads another player along, until it is taken off or one of the two dies.
- **Banned players:** a dungeon master catches their soul with the *Soul Catcher* and puts it into the cage in their area. They can't come in until it is taken out.

## Step by step

Take a copy of the module, and go through this list before players come.

1. **Look at the minutes for an hour of the game** in the properties of the module. Nearly everything above depends on it.
2. **Build your areas,** each with a tag of its own, and make each ready.
3. **Put tombstones** in your towns, and a portal in each area that shall be reached.
4. **Fill the containers** in the area for the inventory with what your chests shall give, and what new characters begin with.
5. **Make recipes** in the area for trade.
6. **Set encounters** in the running game, area by area.
7. **Give your gods a start:** without gold on their altars they do nothing.
8. **Look over what is set up.** Then rent a home, die once, and come back.

## What is saved, and under what

| What | Saved under |
|---|---|
| Homes and shops | Their class and number |
| Storage chests | The tag of the chest |
| Boards | The tag of the board |
| Encounters, bosses, furniture, and whose portals it has | The tag of the area |
| Penalties of a court | The tag of the tribunal |
| Bank, crafts, needs, experience for playing, place and tombstone | The player |
| Recipes, gods, the time | Once for the module |
| **Not saved:** the ranking of an arena, rewards that somebody has had already | Gone after a restart |

**Change such a tag or number, and what was saved is gone.** Copy an area without giving it a new tag, and both have the same.

## When it goes wrong

| What happens | What helps |
|---|---|
| A home is suddenly free | Its owner stayed away longer than the rent time. Set more days |
| Nobody can go to a portal | It was placed as it is, or the player has never used it there. *"Look over what is set up"* |
| A chest is always empty | Its container in the inventory area is empty, or has nothing of that worth. Or it was opened less than six hours of the game ago |
| A copied area has monsters that nobody set | It has the tag of the first one |
| A prayer does nothing | The god has too little presence or power: give gold at an altar |
| Players come back at the wrong place after death | They have never used a tombstone |
| The hours go by too fast or too slowly for hunger | Change the minutes for an hour of the game |
| Letters don't stay on a board | Its tag doesn't begin like that of the blueprint |

**Nobody here has seen it in the running game.** What stands above is what the scripts do.

## For agents

```python
use_ready_part(what="what does this module have?")
use_ready_part(what="how do I set up the court?")
use_ready_part(what="put a planar portal beside the temple in Millbrook")
use_ready_part(what="look over what is set up")
guide(topic="inside_giga")
```

- The guide `inside_giga` has the numbers of this page in short. The guide `gigaschatten` says how to build with it.
- **Before you explain why something doesn't work,** look whether it counts real time or time of the game, and under what it is saved.
- **The module that is open counts, not this page.** Its owner may have changed a number: `read_script` shows it.
- What a dungeon master sets in the running game (encounters, bosses, recipes) can't be set in the toolset. Say so.
