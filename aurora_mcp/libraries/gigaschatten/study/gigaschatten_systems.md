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
| Know how players speak a language | "How do the languages of this module work?" |
| Know what a subrace gives | "What does a deep gnome get here?" |
| Find what is wrong | "Look over what is set up" |
| Make it my own world | "Turn off the wear of things in this module" |
| Move or save the server | "What of this module do I have to back up?" |

## Real time and time of the game

The calendar of the game runs faster than a clock. How much faster is set in the module: with 6 minutes for an hour of the game, as in the original, a day of the game is over after 2.4 hours. Some things count one, some the other.

| Real time | Time of the game |
|---|---|
| Rent of homes and shops | Hunger, thirst and tiredness |
| Trials and penalties of the court | Treasure, ore and bushes that come back |
| Fights in the arena | The power of the gods, prayers |
| The wait before one may come back to life | Craft points |
| How often a thief can steal from players | When an empty area is cleaned |

**"Real time" is the time in which the server runs.** The scripts count it by the calendar of the game, and that stands still while the server is off. A home for 7 days on a server that runs 12 hours a day lasts two weeks of your calendar.

## Under the hood: server and database

<details>
<summary><b>What the server needs</b></summary>

- **The game with both expansions,** from version 1.69 on. No hak, no table of texts and no database program: all is saved with what the game has itself.
- **Characters that lie on the server** (the server vault). The scripts save them there on each way into another area. With characters from the computers of the players, everybody could bring back an old one with all that was sold since.
- **The name of the file is the name of the module.** A restart by the module itself first asks an old extra program of the author to end the server. Without it, it starts the module again by the name in its properties. If your file is called otherwise, let your own service restart the server instead.
- **To move or rename the module** is no danger for what is saved: that lies outside of it.

</details>

<details>
<summary><b>What happens at the start, and what has to stay</b></summary>

1. The clock is set to the hour that was saved last.
2. Small parts in the areas for the server do their work once within the first seconds, and vanish. Each has one duty:

| Part for the start | Where it lies | Without it |
|---|---|---|
| The queue | Area of the dungeon masters | Nothing is done each hour, no area is cleaned, no weather changes, and new players aren't set up |
| The needs | Area of the dungeon masters | Hunger, thirst and tiredness have no effect |
| The banned | Area of the dungeon masters | Whoever is banned can come in |
| A portal | Each place with a portal | It is in nobody's list |
| The inventory | Area for the inventory | Treasure, monsters and new players get nothing |
| Powers of things | Area for the inventory | Basin, mirrors and essences do nothing |
| Recipes | Area for trade | Nobody can make anything |
| The tribunal | Its court | No trial, and no penalty is known |

3. **The rest is loaded late:** monsters, bosses, furniture and set-up objects of an area when the first player enters it after the start, a chest when it is first opened.

- **Heavy work stands in one queue** and is done one after the other. An area without players costs nothing: its creatures rest, and it leaves the queue once it is clean.
- **In the area of the dungeon masters** there are also a switch that restarts the server, two storage chests, a board, and three creatures that only stand for the sides in the arena. Leave these.
- **An area can greet:** a text in a variable of the area is shown to all who enter. The variable is called `GS_TEXT`.

</details>

<details>
<summary><b>The database: which files there are</b></summary>

It is the campaign database of the game. It lies in the folder `database` of the user folder of Neverwinter Nights: files that end in `.sqlite3` in the Enhanced Edition, `.dbf`, `.fpt` and `.cdx` in version 1.69. **There isn't one file, but very many small ones,** each made when it is first needed. Their names begin with the sign of the module. Then comes an English word, or its first two letters and a tag.

| File for | How many | What stands in it |
|---|---|---|
| The time | 1 | The hour of the game, written once each hour |
| Where players are, where they wake up | 2 | Tag of the area, place and direction of each character |
| The bank | 1 | The account of each character. The number is 1,001 higher than what they have |
| Skill in crafts | 6, and 2 more | One for each craft, then the points of today and when they come back |
| Recipes | 6 | One for each craft, 500 places with up to five materials and five results |
| Playing a role | 1 | A value for each player, for all their characters. The number is 1 higher |
| Deaths | 1 | When each character died last |
| Gods | 2 | Presence and power, by the name of the god |
| Letters | 1 | Title, text and author of all letters |
| Homes and shops | 1 for each class | Owner, name, lock, last visit and time for each number |
| Prices of a shop | 1 for each class | Percent for each number |
| Things in a shop | 1 for each shop | Up to 20 things |
| Storage chests, inventory, the banned | 1 for each tag | The things themselves, 20 or as many as is set. 100 in the inventory |
| Encounters, bosses, set-up objects, furniture | up to 4 for each area | 30, 5, 20 and 40 places |
| Portals | 1 for each area with one | Who has used it |
| Boards | 1 for each tag | Which 100 letters hang there |
| Courts | 1 for each tribunal | Who is punished, and until when |

The exact names of all files and what stands in each are in "Reference: database files" below.

</details>

<details>
<summary><b>How a player is known, and how long names may be</b></summary>

- **A character is known by the public CD key of the player and its name,** together at most 32 letters. That leaves 23 letters for the name.
- **Two characters of one player whose names begin with the same 23 letters** have one bank account, one skill and one place.
- **Another name or another key is another character:** bank, home, crafts, tombstone and portals are gone. The things that it carries and its levels stay.
- **The tag of an area, board or chest** becomes a part of the name of a file, and the game allows 32 letters there. Stay at 25 or below, or two of them can become one.

</details>

<details>
<summary><b>Back up, move, reset</b></summary>

- **Three things belong together:** the module, the folder `database` and the folder `servervault`. Copy them while the server is off. An older database with newer characters doubles gold and things.
- **After a crash** up to an hour of the game is missing on the clock. A chest that wasn't closed is as it was before.
- **To the Enhanced Edition:** as Beamdog tells it, old files are taken over once when the module starts. Try it with a copy.
- **To begin anew** take the whole folder `database` away while the server is off. To empty one thing only, such as a home class or a board, take away its file.
- **Never take away only the file of the time.** The clock then begins at zero, and all that was saved lies far in the future: homes don't get free, and penalties don't end.
- **Set the minutes for an hour of the game before you open.** What ends at some time is saved in time of the game. If you change the minutes later, each running rent and penalty gets longer or shorter.
- **Nothing is ever deleted:** letters, old players and abandoned homes stay in the files, which only grow. A taken down letter is no longer on its board, but still there.

</details>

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
- **Spells that were cast stay used** when a player leaves the game and comes back. So do wounds. After a restart of the server both are forgotten.
- **After a restart** all begin at 75 % for food and water, and 25 % for rest. The same after a death.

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
- **Who has enough for the next level gets nothing more** until they have taken it.
- **Several classes** cost experience when they are more than one level apart: 80 % are left, with three classes 60 %. The favored class of the subrace and prestige classes don't count.
- **A strong subrace** learns more slowly, see below.

## New characters, subraces and levels

- **A new character** loses the gold and the things that it brings along. It gets 1,000 experience, which is level 2, and what lies in the chest for new players in the area for the inventory. Tattoos, wings and tails are taken away. Two entries in the journal explain the rules, the languages and the emotes.
- **Then a talk asks for the subrace.** It offers only what fits race and alignment, and one can also go without. Only a dungeon master can take the choice back.
- **A subrace is an invisible skin** with its powers, and an item for what it can do once a day. Both are renewed at each level.
- **"+2 levels" in the table** means: experience counts as if the character was two levels higher. At level 4 with +2 one gets 4 of 6 parts of it.

<details>
<summary><b>The subraces and what they give</b></summary>

| Subrace | Who can choose it | Gives | Levels | Favored class |
|---|---|---|---|---|
| Gold dwarf | Dwarves | Charisma +2, Dexterity -2, attack +1 against aberrations | | Fighter |
| Shield dwarf | Dwarves | As the game has them | | Fighter |
| Duergar | Dwarves who aren't good | Immune to poison and paralysis, Move Silently +4, Listen and Spot +1, invisible once a day | +2 | Fighter |
| Moon elf | Elves | As the game has them | | Wizard |
| Sun elf | Elves who aren't evil | Intelligence +2, Dexterity -2 | | Wizard |
| Wild elf | Elves | Constitution +2, Intelligence -2 | | Sorcerer |
| Wood elf | Elves | Strength +2, Intelligence -2, Charisma -2 | | Ranger |
| Drow | Elves who aren't good | Intelligence +2, Charisma +2, darkvision, spell resistance from 12 up to 32, darkness once a day | +2 | Wizard for men, cleric for women |
| Rock gnome | Gnomes | As the game has them | | Wizard |
| Deep gnome | Gnomes | Dexterity +2, Wisdom +2, Constitution -2, Charisma -4, armor +4, saves +2, Hide +2, darkvision, spell resistance as the drow, invisible once a day | +3 | Wizard |
| Lightfoot halfling | Halflings | As the game has them | | Rogue |
| Ghostwise halfling | Halflings | Saves -1 | | Barbarian |
| Strongheart halfling | Halflings | The feat Alertness, saves -1 | | Rogue |
| Aasimar | Medium size, not evil | Wisdom +2, Charisma +2, 5 less from acid, cold and electricity, Listen and Spot +2, darkvision, light once a day | +1 | Paladin |
| Air genasi | Medium size | Dexterity +2, Intelligence +2, Wisdom -2, Charisma -2, darkvision | +1 | Fighter |
| Earth genasi | Medium size | Strength +2, Constitution +2, Wisdom -2, Charisma -2, darkvision | +1 | Fighter |
| Fire genasi | Medium size | Intelligence +2, Charisma -2, darkvision | +1 | Fighter |
| Water genasi | Medium size | Constitution +2, Charisma -2, darkvision | +1 | Fighter |
| Tiefling | Medium size, not good | Dexterity +2, Intelligence +2, Charisma -2, 5 less from cold, fire and electricity, Bluff and Hide +2, darkvision, darkness once a day | +1 | Rogue |
| Kobold | Halflings | Strength -2, Craft Trap +2, Spot and Move Silently -2, saves -1, darkvision | | Sorcerer |
| Fey | Halflings neither lawful nor chaotic, and not evil | Charisma +4, Dexterity +2, Strength -2, Hide +4, Move Silently +2, Listen -2, spell resistance 16, saves -1, charm and invisibility once a day, looks like a fairy | +2 | Druid |

**Two more lie in the scripts,** but the talk doesn't offer them: goblins, for halflings, and baatezu, for lawful evil humans, with +4 levels and powers that change every three levels.

</details>

<details>
<summary><b>Levels, prestige classes and feats</b></summary>

- **A prestige class needs leave:** an item that a dungeon master gives, one for each of 11 classes. Without it the level is taken back, and the player chooses anew.
- **The feats for devastating criticals** are refused in the same way.
- **You can set** how many levels each class needs before one may take another. In the original nothing is set.
- Dungeon masters are told of each new level.

</details>

## Languages, emotes and what players say

An invisible listener follows each player. It hears what they say, and does all of the following. It is made when they come in.

<details>
<summary><b>Speaking a language</b></summary>

- **Players put a sign before their words,** a minus and two letters: `-el Good evening, friend`. From then on they speak Elven, until they choose another. `--` leads back to Common.
- **They send it to the dungeon masters:** `/dm -el Good evening, friend`. Said aloud, everybody near would read the words themselves before they are changed.
- **Two letters that don't exist** show the list of all languages. Those that one can speak have another color.
- **Who can speak the language and stands within 20 meters** reads the true words. So does whoever has more than 40 with Lore and a throw of a die with 20 sides. All others get made-up words of that language.
- **Emotes** between two stars are never changed.
- **Sign language and thieves' cant** carry only the first 25 letters.

| Language | Sign | Who speaks it from the start |
|---|---|---|
| Common | `--` | Everybody |
| Abyssal | `-ab` | Tieflings, clerics and blackguards who are evil and not lawful |
| Animal | `-an` | Druids, rangers, fey |
| Celestial | `-ce` | Aasimar, paladins, good clerics |
| Draconic | `-dr` | Wizards, dragon disciples, kobolds |
| Dwarven | `-dw` | Dwarves |
| Elven | `-el` | Elves and half-elves |
| Gnome | `-gn` | Gnomes |
| Goblin | `-go` | Goblins |
| Halfling | `-ha` | Halflings, but not fey, goblins or kobolds |
| Infernal | `-in` | Tieflings, clerics and blackguards who are lawful evil |
| Orc | `-or` | Half-orcs |
| Sign language | `-si` | Drow |
| Thieves' cant | `-th` | Rogues |
| Undercommon | `-un` | Drow, duergar, deep gnomes, goblins, kobolds |

- **You set** who learns more: there is an item for each of the 14 languages. Whoever carries it speaks that language. Put them into a shop, a chest or a reward. Dungeon masters speak all.
- **The signs belong to the English texts.** The module also brings German ones, in which some signs are others: `-ti` for Animal, `-zw` for Dwarven, `-ze` for sign language and `-di` for thieves' cant. The emotes are German there as well. Which texts count is one line in one of its scripts, and all scripts have to be compiled anew after it is changed.
- **Dungeon masters read along:** all that players say comes to them, with the name, the area and the language.

</details>

<details>
<summary><b>Emotes that do something</b></summary>

A player types one of these, exactly so, and nothing else. None works while one is dead or not master of one's mind.

| Typed | What happens |
|---|---|
| `*prays*` | Kneels and asks the god for help: this is the prayer of the section about gods |
| `*looks*` | Sizes up everybody in front, see below |
| `*detects evil*` | Lawful good paladins and clerics see who is evil nearby, once in twelve hours of the game. A save against Will hides it |
| `*follows*` | Goes after the nearest friendly player, but not where travel is turned off |
| `!` | Dislikes everybody close by, so that they can be attacked |
| `*sits*` `*lies*` `*kneels*` `*worships*` | Stays like that until one moves |
| `*bows*` `*waves*` `*leaves*` `*laughs*` `*cheers*` `*scoffs*` `*threatens*` `*trembles*` `*reads*` | Shows it, some with a voice |

**`*looks*`** goes 10 meters ahead. For each creature it tells the race, how strong, nimble, healthy, clever, focused and disciplined they seem, and how they come across, each in seven steps. The level and Wisdom of the one who looks stand against Bluff and a little Perform of the other. Who isn't good enough gets wrong steps, and no race.

</details>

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

<details>
<summary><b>How monsters fight</b></summary>

- **They choose whom they can beat:** strength and health of the enemies within 15 meters count, not only who is closest.
- **They call for help** when they are outnumbered, and others nearby come.
- **They use what they have:** spells, potions, healing, dispelling, the breath of dragons, turning undead. They leave a magical darkness.
- **They follow into other areas** while they have more than a quarter of their life. Common people never do.
- **After the fight** they sit down and heal.
- **You set** exceptions with a switch on the creature: no call for help, no treasure, no pursuit and more. *"What can I set on a creature of this module?"*

</details>

<details>
<summary><b>What they leave behind</b></summary>

- **The body lies for a minute** with what the monster had, up to a worth of 10,000 for each thing.
- **Creatures with a mind of their own** may carry more, by chance: copies of things from a container for their race in the area for the inventory, and gold by their strength. **You set** what that is: fill the containers.
- **Animals** give skin, meat and sinew by their size, for the crafts. **Dragons, fey and magical beasts** give blood.
- **A boss** leaves its head. A person who buys heads pays for it, more for a stronger boss.
- **People who live in an area** come back six hours of the game after their death. Monsters of an encounter don't.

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

## What one wears and carries

<details>
<summary><b>What one may wear</b></summary>

- **Each thing has a level by its worth,** as in the table of the game. Whoever is below that level has it taken off again. Dungeon masters and changed shapes are left alone.
- **Strong powers go when it is put on:** magical damage, resistance and immunity, and damage reduction. Resistance against weapons becomes 5 % immunity. Other resistances are at most 5, and a bonus to a skill at most 5.
- **Heavy armor slows:** 10 % from a base of 4 on, 20 % from 6 on.
- **What people run into:** a treasure loses its best power as soon as somebody puts it on. That is meant so.

</details>

<details>
<summary><b>Wear and repair</b></summary>

- **In each round of a fight** there is a chance of 5 % that one of the things that one wears gets worse by one step: weapon, armor, shield, helmet, belt, boots, cloak, gloves or bracers.
- **A thing lasts 10 steps and one more for each of its levels,** 50 at most. At 0 it is gone.
- **It is repaired at a workstation,** for craft points: metal by forging, cloth, leather and slings by tailoring, clubs and staffs by carpentry.

</details>

<details>
<summary><b>Essences and dangerous things</b></summary>

- **About 100 essences** give a weapon damage of a kind such as acid, cold or divine, from +1 to a die with 6 sides. Some last 6 hours of the game, others for good.
- **An orb of blades** makes the one who uses it weaker for a while and holds them for 10 rounds. **A void stone** kills whoever fails a save against Fortitude of 25.
- **Firewood** makes a camp fire. **Writing paper, furniture, the portal lens and the chain** have their own sections.

</details>

## Magic

- **Spells of level 7, 8 and 9 come from the gods, for every class,** wizards too. One has to have a god, with enough presence and power, and each such spell costs 4 power of the god. Without it the spell fails.
- **What people run into:** a wizard of level 13 or higher whose best spells do nothing has no god, or one that nobody gives anything.
- **An area can forbid magic** with the area setting for it.
- **Spells that hurt** make both sides dislike each other.

<details>
<summary><b>Spells that are changed</b></summary>

| Spell | Here |
|---|---|
| Time Stop | 9 seconds, for all in the area, who are told |
| Greater Sanctuary | A round for every four levels, once in four minutes. Dungeon masters are told |
| Sanctuary | One round, where fights between players are allowed |
| Improved Invisibility, True Seeing | Rounds for each level instead of turns |
| Raise Dead, Resurrection | Also work on a body that was carried along, and the gold comes back |
| Magic Weapon, Keen Edge, Flame Weapon, Darkfire, Holy Sword | Not on a weapon that is magical already. A new one replaces the last |
| Isaac's Greater Missile Storm | At most 10 missiles on one enemy |
| Gate | A deva for good casters, a balor for others. It attacks who has no protection from evil |
| Animate Dead | Two minions for casters with a focus on necromancy |
| All that is summoned | Attack and armor +1, +2 or +3 and 8, 16 or 24 more hit points by the focus on conjuration, for undead by that on necromancy |
| Dragon Knight | The color of the dragon goes by alignment, and pale masters get a dracolich |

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

## People and their day

- **People go to their places by themselves.** Waypoints that carry the tag of a person say where they stand by day and by night, on which way they walk, on which chair they sit and what they use.
- **Whoever is drawn away** goes back when they are more than 10 meters from their place.
- **In between** they look around, walk to others, say a line and use what stands near.
- **You set** the waypoints. Their tags have to fit that of the person: `read_script` shows how they begin.

<details>
<summary><b>People and creatures with a job, ready to place</b></summary>

- **At work:** a smith who goes between fire, anvil and water, a miner at the rock, a dancer who turns to the players.
- **Dark places:** a torturer with a prisoner who can't die while it lasts, a guard at the soul gate, a ghost, a statue that lives.
- **In a fight:** werewolves and werecats that change when they are hit, a devil with spikes that hurt whoever hits it, a rat that may carry a treasure. An undead lord with a hidden vessel can't die until the vessel within 20 meters is broken.
- **At the arena:** an announcer, a judge and gladiators.
- **Drow** attack a group in which there is no drow.

</details>

<details>
<summary><b>Talks that are ready</b></summary>

- **A prisoner:** to free them makes one better and gives experience, to rob them makes one worse.
- **A ghost** who doesn't know that they are dead: Persuade brings them peace, for experience. They are back after twelve hours of the game.
- **A tattooist,** for 250 gold. **A merchant** who opens the shop that belongs to them. **A banker. A buyer of heads. A parrot.**
- **Most talks are in German** in the original, also the one for the subraces. *"Translate this conversation into English"* changes them in your copy.

</details>

## Things that players use

| Thing | What it does |
|---|---|
| Passage | One of a pair. It opens for a minute, or takes one to the other |
| Lever | Opens the door that belongs to it |
| Lamp, chair, a seat on the floor | Is lit, or is sat on |
| A thing with a spell | Casts it on whoever uses it |
| Clock | Tells the time of the game |
| Scales for gems | Pay half of the worth |
| Unique treasure | Gives one thing out of its container, once. The next one gets another, and at some time none is left |
| Chest for a story | Holds again what you put in, after two hours of the game |
| Remark | A trigger that says your text to whoever steps on it |
| Reward | A trigger that gives experience, once for each player until the restart |
| Beams | Triggers that hurt: one by negative energy, which heals undead, one by fire, one that destroys what is evil |

- **What breaks comes back** after two hours of the game. Doors can be forced open, with strength against the lock.
- **Doors close and lock themselves** again.
- **What players sold to a shop is gone** when somebody comes into the area anew.

## Furniture, weather and the rules of an area

- **Furniture** comes from items that players have. They put it up, and take it along again. Up to 40 pieces for each area are saved, under its tag.
- **An ambience** gives an area sky, fog, light and weather. There are 24 kinds, from a village to hell. They change between day and night, and the weather now and then.
- **Area settings** are placed anywhere in an area. They show the map, allow fights between players, or allow rest everywhere. Others turn a system off there: hunger, dying at all, travel, magic, saving where one was, or giving things away. Where fights are allowed or nobody can die, monsters give no experience and leave nothing. Players are told when they come in.

## Between players

- **Stealing:** what a thief takes from another player is noted. They can do so once in five minutes. If the owner kills the thief, it comes back.
- **Fights:** the emote `!` or a harmful spell makes two players enemies. Dying is only free where the area setting for it stands.
- **What people run into:** guards don't help against thieves or attackers. The scripts call them, but nobody has told the guards to listen for it.
- **Languages** and emotes have [their own section](#languages-emotes-and-what-players-say).
- **A chain** leads another player along, also into other areas, until it is taken off or one of the two dies. It doesn't hold dungeon masters.
- **A dead body** is as heavy as its size, from 50 to 200 pounds. Whoever destroys it leaves a skull and the gold.
- **Banned players:** a dungeon master catches their soul with the *Soul Catcher* and puts it into the cage in their area. They can't come in until it is taken out.

## Tools of a dungeon master

All are items. Whoever enters as a dungeon master gets the ones for a player and for an encounter, and the Soul Catcher. The others lie in the list of items: give them, or put them into the chests of their area.

| Tool | What it does |
|---|---|
| For a player | Gives one or the whole group 50, 500, 1,000 or 2,000 experience, or takes 500, 1,000 or 2,000. Moves the alignment by 10. Sets how well they play their role, from 0 to 100: that decides their experience each hour. Takes back the subrace or the crafts. Goes to their body |
| Encounters | Makes one at once, by strength, or sets those of the area |
| Bosses | Sets up to 5 for the area, each where it stands |
| Set-up objects | Keeps up to 20 objects that a dungeon master has made in the running game, for good and for this area. Goes there, and takes them away |
| Worth | Says what a thing is worth and which level it needs |
| Soul Catcher | Keeps a player out, see above |

- **What was changed for an area has to be applied at the end of the talk.** Otherwise it is gone after the restart.
- **A filter for things** can go through all that a player has. It has to be named in the module first, and is off in the original.

## What lies there, but does nothing yet

The scripts hold more than the module uses. Don't count on these:

| What | How it stands |
|---|---|
| Quests | Functions and 94 scripts for talks are there, but no talk uses them. They also have two faults: only the first step of a quest is ever found, and finishing one gives nothing. Use `make_quest` for yours |
| Disguise | A script by Mithreas for another look and name that others can see through. Nothing starts it |
| Scrying | Seeing another player from afar, for casters with an epic focus on divination. Nothing starts it |
| Wands for dungeon masters | Dungeon masters should get a set of them, but the items aren't in the module |
| A check for characters that break the rules | Is there, and turned off |
| Goblins and baatezu as subraces | Are there, and the talk doesn't offer them |
| Travel for gold, guards who take a toll | Belong to an older world whose places aren't in the module |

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

## Make it your own world

Gigaschatten is meant to be built upon. **Start from the module and bring your areas into it,** not the other way round: its systems need each other, six areas of the server, the events of the module and three variables.

<details>
<summary><b>What you may do with it</b></summary>

- The page of the module on the Neverwinter Vault says under permissions: **"Open - Free & open only if project also open".** So a world built on it should be as open as the module is. What that means for yours in detail, only its authors can say: ask Mithreas through that page before you keep a changed version closed or publish it.
- **Name who it is from:** Gigaschatten, and Mithreas for the additions.
- **A private server** gives nobody the module: players only play on it.

</details>

<details>
<summary><b>Before the first change</b></summary>

1. **Copy the module** and give the copy the name of your world, as its file and in its properties. Both have to be the same if it shall restart itself.
2. **Compile all once,** with `compile_script("*")`, before you change anything. What doesn't compile now was so before you. Somebody on the Vault page reports `dmfi_voice_exe`: that one belongs to the wands, and nothing here uses it.
3. **Set the minutes for an hour of the game,** and leave them.
4. **Begin with an empty database.** What was saved in tests belongs to the tests.
5. **One change at a time,** then compile, look over what is set up, and try it in the game.

</details>

<details>
<summary><b>Without touching a script</b></summary>

| You want | You do |
|---|---|
| Your own land | New areas, each made ready with a tag of its own. Your areas from another module: `store("take", "MyModule > Old Mill")` |
| No demo areas | Delete `GS_AREA_DEMO_1` to `_5` once nothing leads there. **Keep the other six:** enter, dungeon masters, inventory, trade, death, court. Their look is yours to change, their tags aren't |
| Another start | Furnish `GS_AREA_ENTER`, and move the waypoint `GS_TARGET_START` to where newcomers shall go |
| Other treasure and starting things | Fill the containers of the inventory. Your own items work there like any other |
| Other goods to make | Recipes, in the running game |
| Houses, inns, castles for rent | A new word in `GS_CLASS` on sign and door, such as `CASTLE`, with its own price and time. It gets its own file in the database by itself |
| Your own people and monsters | Put the twelve `gs_ai_` scripts into the events of your creature. Then it lives and fights like all others |
| A thing with a power of its own | Give it a tag that begins with `I_`, and a script with exactly that name. It runs when the item is used |
| Your own haks, tilesets, music | Add them. The module has none, so nothing gets in the way |
| Higher or lower prices everywhere | `GS_STORE_MODIFIER_SELL` and `GS_STORE_MODIFIER_BUY` in the module |
| Quests | `make_quest`. Those of the module aren't finished |

</details>

<details>
<summary><b>Turn a system off, or make it milder</b></summary>

| System | Where | What to do |
|---|---|---|
| Hunger, thirst, tiredness | Area of the dungeon masters | Take away the part "Register State Object". For one area: the setting *Override State* |
| Wear of things | `gs_m_heartbeat` | Take out the line that calls `gsISCorruptEquipment` |
| A god for spells of level 7 and up | `gs_spellscript` | Change the 7 in the comparison of the level to 10 |
| Things too strong for one's level are taken off | `gs_m_equip` | Take out the part that compares the level of the item with that of the character |
| Strong powers are taken off things | `gs_m_equip` | Take out the kinds of powers that you allow |
| Slow in heavy armor | `gs_m_equip` | Set both penalties, 10 and 20, to 0 |
| Permission for prestige classes, no devastating criticals | `gs_m_level_up` | Take out that part |
| Newcomers at level 2 | `gs_run_pc_init` | `GS_EXPERIENCE_BASE`: 0 for level 1, 3000 for level 3 |
| Newcomers lose what they bring | `gs_run_pc_init` | Take out the two calls that take gold and inventory, for characters of level 1 |
| Experience lost in death | `gs_m_death` | `GS_PENALTY_PER_LEVEL` to 0 |
| Experience lost on the way back | `gs_inc_xp` | The three `GS_XP_PENALTY_…` to 1. **Never to 0: that takes a whole level** |
| Portals, court, arena, homes, boards | Your areas | Don't place them |
| The tools that dungeon masters get | `gs_m_enter` | Take out or add lines |

**Two things that look harmless and aren't:**
- **Keep the talk about subraces,** even if your world has none. It gives each character an invisible skin, and by that the module knows who is new. Without it everybody gets the starting things again at each login, and at level 1 loses all they have. Take the subraces out of the talk instead, and leave "No subrace".
- **Don't take events away from the module.** Many systems hang on each. Take out the one line.

</details>

<details>
<summary><b>Your own gods, languages, subraces and crafts</b></summary>

**Rename what is there wherever you can.** It takes a few lines. A new one takes many places, and each that is forgotten fails silently.

| You want | Places |
|---|---|
| **Rename a god** | In `gs_inc_worship` the name in `gsWOGetDeityByName` and in `gsWOGetNameByDeity`, letter by letter the same. The alignments in `gsWOGetIsDeityAvailable`. The line in the talk `gs_wo_select` |
| **A new god** | The same, and a number 60 of its own among the constants. The 59 in both loops, for presence and power, becomes 60: otherwise the god never gets power. Two small scripts like `gs_cwo_select001` (who sees it) and `gs_cwo_select060` (who is meant), and a branch in the talk |
| **Rename a language** | Its name and its two letters are texts in `gs_inc_text_en` |
| **A new language** | All in `gs_inc_language`: number 15, who speaks it, sign, name, color, and a function that makes the strange words. The list that players see is in `gs_li_conv001`. An item with the tag `GS_LA_LANGUAGE_15` |
| **Other powers for a subrace** | `gsSUApplyProperty` and `gsSUApplyAbility` in `gs_inc_subrace`. In the same file stand how much slower it learns (`gsSUGetECL`) and its class (`gsSUGetFavoredClass`) |
| **A new subrace** | A number, all four places above, the name in both directions, a small script like `gs_csu_select024`, and a line in the talk `gs_su_select` with a condition for the race |
| **Goblins** | Nearly ready: number, powers and name are there. Only the line in the talk is missing |
| **Another craft** | Rename one of the six. The number 6 stands in the skills, points, recipes, talks and the wear of things |
| **What the module says** | `gs_inc_text_en`. The talks themselves are in the list of conversations |

**After a change in a script that begins with `gs_inc_`** run `compile_script("*")`: up to 134 scripts take such a file in, and those that aren't compiled anew keep the old version.

</details>

<details>
<summary><b>Add your own scripts</b></summary>

- **To an event of the module:** keep the script of Gigaschatten there. Put one line at the beginning of its `main`: `ExecuteScript("my_enter", OBJECT_SELF);`. At the end it may never be reached, for these scripts often stop early.
- **For something each round or each hour** use the queue (`gs_inc_execute`) and no heartbeat of your own.
- **To save something of yours** use a file name of your own in the database, not one that begins with `GS_`. `gsPCGetPlayerID` gives the name under which a character is known.
- **Give your scripts a sign of their own** at the beginning, such as `my_`. So you always see what is yours.

</details>

<details>
<summary><b>Once players are there</b></summary>

- **You can bring out a new version of the module at any time.** What is saved lies outside of it.
- **These must not change any more:** tags of areas, chests, boards and tribunals, `GS_CLASS` and `GS_INSTANCE` of homes and shops, the names of gods, the numbers of crafts and recipes, the minutes for an hour of the game.
- **A renamed god** begins at nothing, and all who believed in the old one have to choose again.
- **Only one system into another module** is possible, but seldom worth it. Homes alone need the libraries for class, home, time and character, the bank, the talk, the door and the sign. With `store("take", "Gigaschatten > Quarter Sign")` you get a part with all it needs, and the events of the module you have to join by hand.

</details>

## What is saved, and under what

| What | Saved under |
|---|---|
| Homes and shops | Their class and number |
| Storage chests | The tag of the chest |
| Boards | The tag of the board |
| Encounters, bosses, furniture, and whose portals it has | The tag of the area |
| Penalties of a court | The tag of the tribunal |
| Bank, crafts, place and tombstone, last death | The character: key of the player and name |
| How well somebody plays their role | The player, for all characters |
| Level, things, gold, subrace | The file of the character on the server |
| How worn a thing is | The thing itself |
| Set-up objects of dungeon masters | The tag of the area |
| Recipes, gods, letters, the time | Once for the module |
| Containers of the inventory, banned players | The tag of the container |
| **Not saved:** hunger, thirst and tiredness, wounds, used spells, the ranking of an arena, rewards that somebody has had already, a trial that still runs, the wait before the next prayer, when a chest or an ore vein was emptied, **and the bodies of the dead with their gold** | Gone after a restart |

**Restart when nobody lies dead:** the gold of a dead player is only in the body, and goes with it. The same holds for a body that lies in an area where nobody was for an hour of the game.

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
| A sign for a language does nothing | The words went out before the listener was there, or the module speaks German: `-zw` instead of `-dw` |
| Everybody understands my secret language | It was said aloud. Send it with `/dm` before it |
| A spell of level 7 or higher fails | The caster has no god, or the god has too little presence or power |
| A thing is taken off again at once | Its level by worth is above that of the character |
| A thing has lost a power | It was too strong for the world, and went when somebody put it on |
| A new prestige class is refused | A dungeon master has to give the item for it first |
| All players start with the same hunger again | That is so after each restart, for hunger isn't saved |
| A player has lost their bank account and home | They have another name or another CD key |
| Homes never get free, though nobody comes | The server is off for long times, or the file of the time was deleted |
| The module doesn't come back after its own restart | The file has another name than the module in its properties |
| Gold of a dead player is gone | The server was restarted, or nobody was in that area for an hour of the game |
| A player gets no more experience | They have enough for the next level, and haven't taken it yet |

**Nobody here has seen it in the running game.** What stands above is what the scripts do.

## Reference: database files

These are the names as the scripts write them. **`<character>`** is the public CD key and the name, joined by `_`, at most 32 letters. **`<area>`**, **`<board>`** and the like are tags. **`n`** is a number from 1 on. On the disk the name of a file ends in `.sqlite3` in the Enhanced Edition.

<details>
<summary><b>One file for the whole module</b></summary>

| File | Keys in it | Value |
|---|---|---|
| `GS_SYSTEM` | `TIMESTAMP` | The hour of the game, in seconds |
| `GS_LOCATION` | `<character>_A`, `_P`, `_D` | Tag of the area, place, direction. Of `<character>` only the last 30 letters |
| `GS_RESPAWN` | The same three | The tombstone used last |
| `GS_FINANCE` | `<character>` | Gold in the bank + 1,001. At most 10,000,000 |
| `GS_CR_SKILL_1` to `_6` | `<character>` | Rank in the craft: 1 carpentry, 2 cooking, 3 art, 4 forging, 5 alchemy, 6 tailoring |
| `GS_CR_CRAFT_POINTS` | `<character>` | Points left |
| `GS_CR_CRAFT_TIMEOUT` | `<character>` | When they come back |
| `GS_CR_RECIPE_1` to `_6` | `SLOT_n`, `ID_n`, `NAME_n`, `CATEGORY_n`, `VALUE_n`; `INPUT_COUNT_n_1` to `_5`, and so with `INPUT_RESREF`, `INPUT_NAME`, `OUTPUT_COUNT`, `OUTPUT_RESREF`, `OUTPUT_NAME` | The recipes of a craft, 500 each |
| `GS_PC_ROLEPLAY` | The CD key alone | The value for playing a role + 1 |
| `GS_DEATH_TIMESTAMP` | `<character>` | When they died last |
| `GS_WO_PRESENCE`, `GS_WO_POWER` | Name of the god | 0 to 100 |
| `GS_MESSAGE` | `<letter>_TITLE`, `_TEXT`, `_AUTHOR`, `_TIMESTAMP` | All letters. The date is read under `_TIME`, which nobody writes: so no letter shows its date |
| `GS_XP_KILL_LIMIT`, `GS_XP_KILL_TIMEOUT` | `<character>` | A limit of experience for a day. Turned off, so they aren't made |
| `GS_PC_INDEX` | `<character>`, `COUNT` | A number for each character. No script uses it |
| `MI_SCRY_TIMEOUT` | `<character>` | For scrying, which nothing starts |
| `dmfi` | Settings of the wands | Only if somebody has such wands |

</details>

<details>
<summary><b>One file for each class, tag or area</b></summary>

| File | Keys in it | Value |
|---|---|---|
| `GS_CL_<class>` | `OWNER_n`, `NAME_n`, `UNIQUE_ID_n`, `TIMESTAMP_n`, `TIMEOUT_n` | Homes and shops: owner, their name, tag of the key, last visit, time. `n` is `GS_INSTANCE`. The two in the module are `GS_CL_SHOP` and `GS_CL_QUARTER` |
| `GS_SH_<class>` | `SALE_PRICE_n` | Percent of the worth in shop `n` |
| `GS_CO_<class>_<number>` | `SLOT_n`, `OBJECT_n` | What lies in a shop |
| `GS_CO_<chest>` | `SLOT_n`, `OBJECT_n` | What lies in a storage chest, in a container of the inventory, and in the soul cage of the banned |
| `GS_EN_<area>` | `NAME_n`, `RESREF_n`, `RATING_n`, `CHANCE_n` up to 30, and `CHANCE`, `RATING` for the area | Encounters |
| `GS_BO_<area>` | `NAME_n`, `RESREF_n`, `RATING_n`, `LOCATION_n` up to 5 | Bosses |
| `GS_PL_<area>` | `NAME_n`, `RESREF_n`, `POSITION_n`, `FACING_n` up to 20 | Objects that a dungeon master set up |
| `GS_FX_<area>` | `SLOT_n`, `TEMPLATE_n`, `LOCATION_n` up to 40 | Furniture of the players |
| `GS_PO_<area>` | `<character>` | 1 for whoever has used the portal there |
| `GS_FO_<board>` | `OFFSET`, `MESSAGE_n` up to 100, `<letter>_OWNER` | What hangs on a board, and who put it there |
| `GS_JU_<tribunal>` | `CONVICT_ID_n`, `CONVICT_NAME_n`, `TIMESTAMP_n` | Who is punished, and until when. The list ends at the first number without a time |

</details>

<details>
<summary><b>Look something up, or put it right</b></summary>

- **From outside:** in the Enhanced Edition any program for SQLite can read such a file. Only with the server off, and only in a copy. How the game stores the keys inside is its own matter, and may change with a version.
- **From inside, and safer:** a small script with the game's own functions. To see what a character has in the bank, read the whole number `<character>` from `GS_FINANCE` and take off 1,001. `write_script` makes such a script for an object that only dungeon masters reach.
- **Give a lost account to a new name:** read the value under the old `<character>` and write it under the new one, in each of `GS_FINANCE`, `GS_CR_SKILL_1` to `_6`, `GS_RESPAWN` and `GS_LOCATION`. A home needs `OWNER_n` and `NAME_n` in its class. The key in the hands of the player goes on fitting.
- **Let a convict go:** the time in `TIMESTAMP_n` of the court to 1, never to 0: at a 0 the list ends, and all who stand after it go free with the next start.
- **What is read once is kept** in the running game: letters on a board, encounters, presence and power of the gods. A change in the file is seen after the next start only.

</details>

## Reference: settings

<details>
<summary><b>Variables of the module</b></summary>

| Variable | Kind | In the module | What it does |
|---|---|---|---|
| `GS_STORE_MODIFIER_SELL` | Whole number | 0 | Percent on all prices at which merchants sell |
| `GS_STORE_MODIFIER_BUY` | Whole number | -95 | Percent on all prices at which they buy |
| `GS_RESTART_TIMEOUT` | Whole number | Not set | Seconds of real time until the module starts itself anew |
| `GS_DEATH_TIMEOUT` | Whole number | Not set | Seconds of real time after a death before the soul gate lets somebody back |
| `GS_REQUIRED_LEVEL_PER_CLASS` | Whole number | Not set | So many levels one has to take in a class before the next class |
| `GS_ITEM_STRIP_SCRIPT` | Text | Not set | A script that goes over what a character carries when it comes in the first time, and by the tool for dungeon masters. One is ready: `gs_run_itemstrip`, which takes things above 12,000 gold of worth and all gold above 50,000 |
| `GS_DOUBLE_QUOTE` | Text | Not set | What stands before and after the title of a letter. Give it a quotation mark |
| `X2_S_UD_SPELLSCRIPT` | Text | `gs_spellscript` | The script before each spell. Set anew at each start: leave it |

Variables of the module are set in its properties, under Advanced.

</details>

<details>
<summary><b>Variables of an area, and parts that set one</b></summary>

| Variable of the area | What it does |
|---|---|
| `GS_TEXT` (text) | Greets everybody who comes in |
| `GS_JUSTICE` (text) | Tag of the tribunal whose convicts can't enter |

**Or a part lies in the area.** Its tag is the setting. It works once and vanishes. The number is the blueprint: 022 is `gs_placeable022`.

| Part | Tag | What it does |
|---|---|---|
| Explore Map 003 | `GS_FL_EXPLORE_MAP` | Whoever comes in sees the whole map |
| PvP 022 | `GS_FL_PVP` | Players may fight each other. They rise again after 20 seconds, at no cost. Monsters give no experience and leave nothing |
| Always rest 023 | `GS_FL_REST` | Rest at any time |
| Override State 024 | `GS_FL_OVERRIDE_STATE` | No hunger, thirst or tiredness |
| Override Teleport 025 | `GS_FL_OVERRIDE_TELEPORT` | Nobody gets in or out by portal or lens |
| Override Death 026 | `GS_FL_OVERRIDE_DEATH` | Players can't die here. Monsters give no experience and leave nothing, and there is none for each hour either |
| Override Location 283 | `GS_FL_OVERRIDE_LOCATION` | The place isn't saved: whoever leaves here comes back where they were before |
| Override Transfer 325 | `GS_FL_OVERRIDE_TRANSFER` | Players can't drop or give away things: they have them again at once |
| Override Magic 326 | `GS_FL_OVERRIDE_MAGIC` | No magic |

</details>

<details>
<summary><b>Variables on things that you place</b></summary>

| Variable | On | What it is |
|---|---|---|
| `GS_CLASS`, `GS_INSTANCE` | Sign and door of a home, sign and chest of a shop | Which home it is. Sign and door need the same two. The next home gets the next number |
| `GS_COST`, `GS_TIMEOUT` | The sign | Price in gold and real time in seconds. Shop 2,500 for 172,800 (2 days), home 50,000 for 604,800 (7 days) |
| `GS_LIMIT` | Storage chest | How many things it saves: 20, and 100 in the soul cage |
| `GS_TARGET` | Passage, door, conversation | Tag of the place where it leads. A passage opens the door with that tag |
| `GS_DOOR` | Passage | 1: opens and closes like a door |
| `GS_TEMPLATE`, `GS_CHANCE` | Ore, trees, bushes | Blueprint of what it gives, and the chance in percent |
| `GS_TYPE` | Placeholder | 1 to 4 treasure (low, medium, high, unique), 5 to 8 weapons, 9 to 12 armor: becomes a random chest of that kind |
| `GS_QUALITY` | Well | How much it stills: 80 |
| `GS_SPELL` | Keg | Number of the drink in the table of spells: 406 beer, 407 wine, 408 spirit |
| `GS_JUSTICE` | Tribunal, its board, judge | Tag of the tribunal |
| `GS_ARENA` | Gladiator | Tag of the arena where the gladiator fights. Board, entry and exit are found by their own tags |
| `GS_AE_READONLY` | Board of the arena | 1: shows the ranking, takes no names |
| `GS_PO_DESTINATION`, `GS_PO_SOURCE` | Portal | 1: only arrive here, or only leave from here |
| `GS_AM_TYPE` | Ambience | Which of the 24, see below. 0 keeps what the area has |
| `GS_AM_SKY`, `GS_AM_FOG`, `GS_AM_WEATHER`, `GS_AM_LIGHTING` | Ambience | 1: the ambience changes this. Without all four it does nothing |
| `GS_EFFECT` | Effect: Scene | Number of a visual effect of the game |
| `GS_WIDTH`, `GS_HEIGHT` | Stone wall, iron tower | How many pieces: 3 |
| `GS_SCRIPT` | Parts with the tag `GS_ACTIVATOR` | The script that runs while players are in the area |
| `GS_LIGHT` | Lantern, candelabrum | 1: burns at the start |
| `GS_SIT_CHAIR`, `GS_SIT_FLOOR` | Furniture | 1: one can sit on it |
| `GS_TEXT` | Trigger: Note | What is told to whoever comes in |
| `GS_EXPERIENCE` | Trigger: Reward | Experience, once for each character until a restart: 100 |
| `GS_PERSUADE_DC` | Ghost | How hard it is to talk it round. Without it 10 to 30 by chance |
| `GS_MODIFIER_SELL`, `GS_MODIFIER_BUY` | Store | Percent on top of those of the module |
| `GS_STATIC` | Set by the scripts | 1: belongs to the area, isn't cleared away, and comes back when it is broken. An object that you place yourself gets it by itself |
| `GS_ENABLED` | Set by the scripts | 1: has done its work already. Don't set it |

</details>

<details>
<summary><b>Switches of a creature</b></summary>

They are bits of one whole number, `GS_FL_0`. Add up what you want:

| Bit | Number | What it does |
|---|---|---|
| 1 | 2 | Doesn't think at all |
| 2 | 4 | Doesn't come when others call |
| 3 | 8 | Doesn't fight |
| 4 | 16 | Leaves nothing |
| 5 | 32 | Stays dead |
| 6 | 64 | Came from an encounter (set by the scripts) |
| 7 | 128 | Is a boss (set by the scripts) |

A guard who never fights and leaves nothing has 24.

</details>

<details>
<summary><b>Where a number stands that you want to change</b></summary>

Change the line in that script with `change_script`. **A script whose name begins with `gs_inc_` runs nowhere itself:** all scripts that use it have to be compiled anew.

| Number | In the script | Now |
|---|---|---|
| `GS_XP_KILL_MODIFIER` | `gs_inc_xp` | 25, experience for a monster of one's own strength |
| `GS_XP_KILL_PER_LEVEL` | `gs_inc_xp` | Off. A number limits what one gets from monsters in a day, times the level |
| `GS_XP_PENALTY_PER_LEVEL_LOW`, `_MEDIUM`, `_HIGH` | `gs_inc_xp` | 50, 100 above level 10, 200 above level 20, for the way back from death. 0 takes a whole level |
| `GS_XP_BONUS_MINI`, `_LOW`, `_MEDIUM`, `_HIGH` | `gs_inc_xp` | 50, 500, 1,000, 2,000: rewards by a dungeon master. `GS_XP_PUNISHMENT_…` the same below zero, without 50 |
| `GS_XP_ALIGNMENT_SHIFT` | `gs_inc_xp` | Off |
| `GS_PENALTY_PER_LEVEL` | `gs_m_death` | 25, experience for a death |
| `GS_WO_COST_LESSER_FAVOR`, `_GREATER_FAVOR`, `_RESURRECTION` | `gs_inc_worship` | 5, 10, 25 power |
| `GS_WO_TIMEOUT_FAVOR`, `_RESURRECTION` | `gs_inc_worship` | 10,800 and 43,200: 3 and 12 hours of the game |
| `GS_CR_LIMIT_RECIPE`, `GS_CR_LIMIT_CATEGORY` | `gs_inc_craft` | 500 and 200 |
| `GS_CR_MODIFIER_DC`, `GS_CR_OFFSET_DC` | `gs_inc_craft` | 100 and 0: how hard making something is by its worth |
| `GS_CR_MODIFIER_CRAFT_POINTS` | `gs_inc_craft` | 125, how many points a thing takes by its worth |
| `GS_EN_LIMIT_SLOT`, `_ENCOUNTER`, `_SPAWN`, `GS_EN_DISTANCE` | `gs_inc_encounter` | 30 kinds, 25 creatures, 6 in one group, 25 meters away |
| `GS_BO_LIMIT_SLOT` | `gs_inc_boss` | 5 |
| `GS_PL_LIMIT_SLOT` | `gs_inc_placeable` | 20 |
| `GS_FO_LIMIT` | `gs_inc_forum` | 100 letters |
| `GS_JU_TRIAL_DURATION` | `gs_inc_justice` | 900: 15 minutes |
| `GS_JU_TRIAL_PENALTY_TRIVIAL`, `_SERIOUS`, `_CAPITAL` | `gs_inc_justice` | A day, a week, two weeks |
| `GS_TIMEOUT`, `GS_LIMIT_ITEM_…`, `GS_LIMIT_VALUE_…`, `GS_LIMIT_GOLD` | `gs_pl_inventory` | 6 hours; 2, 3, 4 things; worth up to 2,500, 7,500, 22,500; 2,000 gold |
| `GS_LIMIT_GOLD` | `gs_pl_inv_unique` | 5,000 |
| `GS_TIMEOUT`, `GS_LIMIT_ITEM` | `gs_pl_inv_nogold` | 3 hours, 4 things |
| `GS_TIMEOUT` | `gs_pl_inv_plot` | 2 hours |
| `GS_DAMAGE` | `gs_pl_mineral` | 25 damage for each try at an ore |
| `GS_TIMEOUT`, `GS_LIMIT` | `gs_pl_resource` | 3 hours, 5 tries |
| `GS_TIMEOUT` | `gs_pl_recreate` | 2 hours until broken things are back |
| `GS_TIMEOUT`, `GS_LIMIT_VALUE` | `gs_ai_death` | 6 hours, 10,000: what a dead creature leaves |
| `GS_TIMEOUT` | `gs_run_cleanarea` | 1 hour without players until an area is cleared |
| `GS_EXPERIENCE_BASE` | `gs_run_pc_init` | 1,000: newcomers begin at level 2 |
| `GS_LIMIT_COST` | `gs_cip_add024`, `gs_cip_add060` | 10,000: what a thing may be worth with a new power from the basin |
| `GS_LIMIT_DEFAULT` | `gs_co_open`, `gs_co_close` | 20, for chests without `GS_LIMIT`. Change both |
| `GS_LIMIT` | `gs_vfx002` | 100 things in a container of the inventory |

</details>

## Reference: parts

All parts of the palette with their blueprint. **A number alone is a blueprint:** 014 is `gs_placeable014`. Doors, triggers, waypoints and stores have their own names. Most parts have the tag `GS_PLACEABLE`; where another tag stands, it matters. The palette names begin with "Startup", "Fixture", "Effect" and so on.

<details>
<summary><b>Parts for the start, in the areas of the server</b></summary>

| Part | Tag | What it does |
|---|---|---|
| Startup: Load Inventory 014 |  | Loads the containers of the inventory |
| Startup: Load Item Properties 018 |  | Powers of things for basin and mirrors |
| Startup: Register Object 044 |  | Puts the thing under it into the list of parts that work in turn |
| Startup: Register State Object 052 | `GS_ST_CREATOR` | The needs of the body |
| Startup: Register Common Object 053 | `GS_TEMPORARY` | Common work each hour |
| Startup: Load Trade Products 225 |  | Recipes |
| Startup: Load Banishment 269 |  | The banned |
| Startup: Register Portal 274 |  | Makes a portal here and puts it into the list |
| Startup: Register Portal Destination 312 |  | The same for a place where one only arrives |
| Arena 376 | `GS_ARENA` | An arena. Its tag is yours to choose |
| Tribunal 380 | `GS_JUSTICE` | A tribunal. Its tag is yours to choose |

</details>

<details>
<summary><b>Homes, death, travel, court, arena</b></summary>

| Part | Tag | What it does |
|---|---|---|
| Shop 001 |  | Chest of a shop |
| Shop Sign 002 |  | Rents out the shop |
| Quarter Sign 058 |  | Rents out a home |
| Storage Chest 004 | `GS_CONTAINER` | Keeps things for good. Give each a tag of its own |
| Inventory 013 | `GS_INVENTORY` | Container of the inventory. The tag says for what |
| Book of Trade (Examine for Information) 005 |  | Shows recipes |
| Book of Deities (Examine for Information) 270 |  | Shows gods, and one chooses there |
| Message Board 219 | `GS_FORUM` | Board. Give each a tag of its own |
| Rankings Board 377 | `GS_ARENA_SIGN` | Ranking. The tag is that of the arena and `_SIGN` |
| Tribunal Board 379 |  | Opens and shows trials |
| Arena Exit 378 | `GS_ARENA_EXIT` | Way out. The tag is that of the arena and `_EXIT` |
| Tombstone 255 |  | Wake up here after death |
| Sacrificial Altar 220 |  | Gold and things for a god |
| Divine Pool 367 |  | A paladin or champion of Torm, lawful good, lays a plain greatsword in: it is holy for 2 hours of the game |
| Planar Portal 273 |  | Portal. Not by hand: use the part for the start |
| Planar Portal Destination 313 |  | Only arrive |
| Planar Portal Source 359 |  | Only leave. This one is placed by hand |
| Soul Gate 015 |  | Back to life, in the area of the dead |
| Soul Cage 268 | `GS_BANISHMENT` | In the area of the dungeon masters: whoever's soul lies in it is banned |
| Reboot 180 |  | Starts the server anew. Only for dungeon masters |

</details>

<details>
<summary><b>Things to use</b></summary>

| Part | Tag | What it does |
|---|---|---|
| Enchantment Basin 019 |  | Powers onto things, with essences |
| Prismatic Mirror 030 |  | Color of armor |
| Distorted Mirror 063 |  | Form of armor, helmet and cloak |
| Trash Barrel 021 |  | Destroys what is laid in |
| Gem Scales 199 |  | Buys raw gems |
| Chronometer 060 |  | Tells the hour |
| Common Sign 059 |  | A sign: tells its description |
| Candelabrum 062 |  | Light on and off |
| Lantern 345 |  | Light on and off |
| Door Lever 064 | `GS_DOOR_AAA_NN` | Opens and locks the nearest door with the same tag. A `_` before it is left out |
| Passage 360 | `GS_TARGET_AAA_NN` | Opens what `GS_TARGET` names, for a minute |
| Well 168 |  | Drink |
| [drink] 169 |  | The same without a picture, for a river or fountain of your own |
| [sit] 046 |  | Invisible, over a chair of your own: sit |
| [sit on floor] 041 |  | Invisible: sit on the floor |
| Keg (Beer) 183 |  | Drink beer |
| Keg (Wine) 208 |  | Drink wine |
| Keg (Spirit) 267 |  | Drink spirit |
| Combat Dummy 287 |  | Whoever uses it draws the best weapon and practices on it |
| Phylactery 323 | `GS_PHYLACTERY` | A boss that comes near it can't die while it stands. Break it first. It comes back later |
| Plot Item Container 307 |  | Gives what the builder put in, again after 2 hours of the game |
| Corpse 017 |  | Body of a player |
| Carcass 016 |  | What a dead creature leaves |
| Parrot 350 | `GS_ACTIVATOR` | A parrot that one can talk to |

</details>

<details>
<summary><b>Dangers of an area</b></summary>

| Part | Script | What it does |
|---|---|---|
| Spawn Portal 179 | `gs_vfx012` | Every 30 seconds up to four monsters from the list of the area, twice as strong as usual, until a voidstone lies within 2.5 meters |
| Area Trait: Negative, lesser 182 | `gs_vfx014` | 1 to 6 damage every 6 seconds to all. Heals undead, and leaves constructs alone |
| Area Trait: Fire, lesser 202 | `gs_vfx015` | The same with fire |
| Area Trait: Cold, lesser 324 | `gs_vfx048` | The same with cold |
| Area Trait: Lawful evil 383 | `gs_vfx060` | Each hour, two saves against Will at 20: whoever fails drifts a step toward lawful evil |
| Shocker 322 | `gs_vfx047` | Lightning at enemies within 7.5 meters each round. Can be broken |

They work only while a player is in the area. Each has the tag `GS_ACTIVATOR` and the script in `GS_SCRIPT`.

</details>

<details>
<summary><b>Treasure, weapons, armor, books, junk</b></summary>

The tag says from which container it is filled: `GS_TREASURE_LOW` takes from `GS_INVENTORY_TREASURE`, and up to the worth for "low".

| Tag | Blueprints |
|---|---|
| `GS_TREASURE_LOW` | 033, 048 to 050, 065 to 069 |
| `GS_TREASURE_MEDIUM` | 035, 070 to 077 |
| `GS_TREASURE_HIGH` | 036, 078 to 085 |
| `GS_JUNK` | 037, 051, 200, 209, 210 |
| `GS_BOOK` | 039, 047, 089, 091, 201, 916 |
| `GS_TREASURE_UNIQUE` | 093 to 096 |
| `GS_WEAPON_HIGH` | 098 to 106 |
| `GS_WEAPON_MEDIUM` | 107 to 115 |
| `GS_WEAPON_LOW` | 116 to 124 |
| `GS_WEAPON_UNIQUE` | 125 to 128 |
| `GS_ARMOR_HIGH` | 133 to 141 |
| `GS_ARMOR_MEDIUM` | 142 to 150 |
| `GS_ARMOR_LOW` | 151 to 159 |
| `GS_ARMOR_UNIQUE` | 160 to 163 |

**Placeholders** become one of these by chance at the start: Low Treasure 086; Medium Treasure 087; High Treasure 088; Unique Treasure 097; Trivial Weaponry 129; Improved Weaponry 130; Mighty Weaponry 131; Unique Weaponry 132; Trivial Armor 164; Improved Armor 165; Mighty Armor 166; Unique Armor 167.

</details>

<details>
<summary><b>Ore, trees and bushes</b></summary>

| Part | Number | Chance | Gives |
|---|---|---|---|
| Resource (Coal) | 241 | 90 % | Coal `gs_item451` |
| Tree (Softwood) | 258 | 90 % | Softwood `gs_item901` |
| Tree (Softwood) | 266 | 90 % | Softwood `gs_item901` |
| Resource (Salt) | 251 | 85 % | Salt `gs_item722` |
| Resource (Clay) | 242 | 80 % | Clay `gs_item458` |
| Resource (Lead) | 240 | 80 % | Rock Chunk (Lead) `gs_item459` |
| Resource (Sand) | 245 | 80 % | Sand `gs_item302` |
| Tree (Hardwood) | 257 | 80 % | Hardwood `gs_item900` |
| Resource (Iron) | 238 | 70 % | Rock Chunk (Iron) `gs_item452` |
| Resource (Granite) | 275 | 60 % | Granite `gs_item385` |
| Resource (Tin) | 249 | 60 % | Rock Chunk (Tin) `gs_item496` |
| Resource (Zinc) | 250 | 60 % | Rock Chunk (Zinc) `gs_item497` |
| Bush (Berries) | 243 | 50 % | Berries `gs_item253` |
| Bush (Cotton) | 265 | 50 % | Cotton `gs_item905` |
| Bush (Fruits) | 252 | 50 % | Fruit `gs_item856` |
| Bush (Nuts) | 244 | 50 % | Nuts `gs_item304` |
| Resource (Copper) | 239 | 50 % | Rock Chunk (Copper) `gs_item457` |
| Spider Cocoon | 278 | 50 % | Spider Silk `gs_item336` |
| Resource (Marble) | 276 | 40 % | Marble `gs_item381` |
| Mineral Deposit (Amethyst) | 185 | 30 % | Raw Gem (Amethyst) `gs_item454` |
| Mineral Deposit (Aventurine) | 186 | 30 % | Raw Gem (Aventurine) `gs_item455` |
| Mineral Deposit (Fire Agate) | 189 | 30 % | Raw Gem (Fire Agate) `gs_item471` |
| Mineral Deposit (Fluorspar) | 191 | 30 % | Raw Gem (Fluorspar) `gs_item470` |
| Mineral Deposit (Greenstone) | 193 | 30 % | Raw Gem (Greenstone) `gs_item474` |
| Mineral Deposit (Malachite) | 194 | 30 % | Raw Gem (Malachite) `gs_item475` |
| Mineral Deposit (Phenalope) | 195 | 30 % | Raw Gem (Phenalope) `gs_item476` |
| Resource (Arjale) | 384 | 30 % | Rock Chunk (Arjale) `gs_item1000` |
| Resource (Mithril) | 372 | 30 % | Rock Chunk (Mithral) `gs_item921` |
| Resource (Silver) | 237 | 30 % | Rock Chunk (Silver) `gs_item460` |
| Mineral Deposit (Alexandrite) | 184 | 20 % | Raw Gem (Alexandrite) `gs_item453` |
| Mineral Deposit (Garnet) | 192 | 20 % | Raw Gem (Garnet) `gs_item473` |
| Mineral Deposit (Topaz) | 198 | 20 % | Raw Gem (Topaz) `gs_item480` |
| Resource (Gold) | 236 | 20 % | Rock Chunk (Gold) `gs_item461` |
| Mineral Deposit (Diamond) | 187 | 10 % | Raw Gem (Diamond) `gs_item456` |
| Mineral Deposit (Emerald) | 188 | 10 % | Raw Gem (Emerald) `gs_item479` |
| Mineral Deposit (Fire Opal) | 190 | 10 % | Raw Gem (Fire Opal) `gs_item472` |
| Mineral Deposit (Ruby) | 196 | 10 % | Raw Gem (Ruby) `gs_item477` |
| Mineral Deposit (Sapphire) | 197 | 10 % | Raw Gem (Sapphire) `gs_item478` |
| Resource (Adamantine) | 235 | 10 % | Rock Chunk (Adamantine) `gs_item462` |

</details>

<details>
<summary><b>Workstations and furniture of the players</b></summary>

A piece of furniture has the tag `GS_FX_` and the blueprint of its item. The item has `GS_FX_` and the blueprint of the placeable. So each finds the other, and you can add your own pair.

| Placed | Its item |
|---|---|
| Chair 054 | `gs_item033` |
| Couch 055 | `gs_item034` |
| Candelabra 056 | `gs_item035` |
| Round Wooden Table 057 | `gs_item036` |
| Potted Plant 170 | `gs_item111` |
| Statue 171 | `gs_item112` |
| Stone Vase 172 | `gs_item113` |
| Flowers 173 | `gs_item114` |
| Fire Bowl 174 | `gs_item115` |
| Wooden Throne 175 | `gs_item116` |
| Tent 178 | `gs_item309` |
| Voidstone 181 | `gs_item310` |
| Putrid Female Corpse 213 | `gs_item330` |
| Putrid Male Corpse 214 | `gs_item331` |
| Cushions 221 | `gs_item375` |
| Stone Column 222 | `gs_item376` |
| Stone Throne 223 | `gs_item377` |
| Workstation: Carpentering 229 | `gs_item435` |
| Workstation: Cooking 230 | `gs_item436` |
| Workstation: Forging 231 | `gs_item437` |
| Workstation: Alchemy 232 | `gs_item438` |
| Workstation: Tailoring 233 | `gs_item439` |
| Workstation: Art Crafting 234 | `gs_item440` |
| Female Statue 277 | `gs_item217` |

</details>

<details>
<summary><b>Chairs, places of work, and what comes back</b></summary>

- **To sit on:** Wooden Throne 007, 061; Solid Wooden Chair 032; Wooden Chair 040; Stool 043; Black Chair 090; Stone Throne 092; Bench 261, 347; Shadow Throne 280; Couch 302; Flame Throne 311; Large Wooden Chair 616.
- **Where people work:** water barrel `GS_TA_WATER` 028, fire bowl `GS_TA_FIRE` 029, anvil `GS_TA_ANVIL` 027, dance floor `GS_TA_DANCE` 031, rock `GS_TA_ROCK` 211. The smith, dancer and mine workers look for these within 40 meters.
- **`GS_RECREATOR` 034** stands in the place of a broken thing and brings it back. The scripts make it.

</details>

<details>
<summary><b>Scenery that builds itself, and effects</b></summary>

At the start such a part puts up its picture from several pieces, exactly where it lies. In the toolset you see only the part.

- **Built at the start:** Order Table 006; Crow Cage 008; Scene 020; Column Circle 203; Stone Dragon Statue 218; Earth/Mud 246; Round Stone Plate 247; Bar Table 253; Bench 263; Stool 271; Stone Column 281; Lava Fountain 284; Lava 285; Water 286; Iron Tower 288; Stone Tower 290; Archway 295; Prison Floor 297; Burning Corpse 300; Couch 303; Skull Wall 308; Flame Throne 310; Stone 315; Crystal Dragon Statue 316; Ice Tree 321; Swamp 328; Flame 330; Wooden Coffin 348; Shadow Throne 358; Black Tower 361; Grass 366; Wooden Floor 368; Pillar of Skulls 373; Stone Wall 385; Scene (Area) 387; Stone Block 388.
- **Moving while players are near:** Fire Storm 260; Steam 264; Lightning 298; Acid 305; Fire 306; Soul Spiral 318; Hell Gate 319; Flies 327; Magic 371; Meteor Swarm 375.
- **For creatures:** `gs_vfx003` turns to stone, `gs_vfx010` lies dead, `gs_vfx018` stands frozen in its pose, `gs_vfx022` the same as wood, `gs_vfx042` as ice. Put one into the event OnSpawn of a creature of yours: a statue that needs no model.

</details>

<details>
<summary><b>The 24 ambiences</b></summary>

The number is `GS_AM_TYPE`, behind it stands the blueprint. 0 Preset (338); 1 Rural (279); 2 Desert (329); 3 Forest (331); 4 Snow (332); 5 Hell (333); 6 Room (334); 7 Ruin (335); 8 Jungle (336); 9 City (337); 10 Heaven (339); 11 Fire (340); 12 Water (341); 13 Earth (342); 14 Air (343); 15 Sewerage (344); 16 Cave (346); 17 Magic (351); 18 Necromancy (352); 19 Underdark (353); 20 Evil (354); 21 Swamp (355); 22 Nature (356); 23 Aberration (357); 24 Mars (370).

A script draws anew each hour, by chance, from the colors, fogs, skies and weather of that kind, one set for the day and one for the night.

</details>

<details>
<summary><b>Doors, triggers, waypoints, stores</b></summary>

| Part | Tag | What it does |
|---|---|---|
| Passage `gs_door001` | `GS_DOOR_AAA_NN` | Leads to `GS_TARGET` |
| Door `gs_door002` | `GS_DOOR_AAA_NN` | Closes itself |
| Locked Door `gs_door003` | `GS_DOOR_AAA_NN` | For a lever with the same tag |
| Quarter `gs_door004` | `GS_DOOR_AAA_NN` | Home: `GS_CLASS`, `GS_INSTANCE` |
| Arena Entry `gs_door005` | `<arena>_ENTRY` | Lets in who fights |
| Negative Energy Ray `gs_trigger001` |  | Each object with the tag of the trigger sends a ray: negative energy, which heals undead |
| Area Transition `gs_trigger002` | `GS_TRIGGER_AAA_NN` | Goes to another object with the same tag |
| Note `gs_trigger003` |  | Tells `GS_TEXT` |
| Fire Beam `gs_trigger004` |  | Each object with the tag of the trigger sends a ray of fire: 2 to 12 damage |
| Reward `gs_trigger005` |  | Gives `GS_EXPERIENCE` |
| Destroy Evil `gs_trigger006` |  | Each object with the tag of the trigger sends holy light, which destroys the evil and the undead |
| Target `gs_waypoint001` | `GS_TARGET…` | Where a passage leads |
| Anchor `gs_waypoint002` | `GS_AI_ANCHOR_<creature>` | The creature stays near it |
| Day Post, Night Post `003`, `004` | `GS_WP_DPOST_<creature>`, `GS_WP_NPOST_<creature>` | Stands there by day, by night |
| Day Patrol, Night Patrol `005`, `006` | `GS_WP_DWALK_<creature>_01`, `GS_WP_NWALK_<creature>_01` | Walks from 01 to 02 and on |
| Starting Position `gs_waypoint007` | `GS_TARGET_START` | Where newcomers go |
| Respawn Position `gs_waypoint008` | `GS_TARGET_RESPAWN` | Where one wakes up without a tombstone |
| Arena `009` to `012` | `<arena>_CHALLENGER_IN`, `<arena>_DEFENDER_IN`, `<arena>_CHALLENGER_OUT`, `<arena>_DEFENDER_OUT` | Where the two are brought. `<arena>` is the tag of the arena |
| In the areas of the server | `GS_TARGET_DM`, `GS_TARGET_DEATH`, `GS_TARGET_<tribunal>` | Dungeon masters, the dead, those who are found guilty |
| On a thing | `GS_AI_IA_<creature>` | The thing that this creature uses, as the chair of the judge |

**Stores.** Each has the tag `GS_STORE_<merchant>`: put the tag of the merchant in. Foods and Drinks `gs_store001` (0 % selling, 0 % buying); Wizard/Sorcerer Scrolls `gs_store002` (0 % selling, 0 % buying); Miscellaneous Wares `gs_store003` (0 % selling, 0 % buying); Arms and Armor `gs_store004` (0 % selling, 0 % buying); Fixture `gs_store005` (0 % selling, 0 % buying); Clothing and Accessories `gs_store006` (0 % selling, 0 % buying); Gems `gs_store007` (+150 % selling, +50 % buying); Rogue `gs_store008` (+1 % selling, -1 % buying); Adventure Supply Store `gs_store015` (+15 % selling, +1 % buying); Wizard/Sorcerer Scrolls Limited `gs_store025` (+10 % selling, +1 % buying); Smith Store `gs_store158` (+20 % selling, -2 % buying).

</details>

<details>
<summary><b>Areas and containers of the server</b></summary>

| Tag of the area | For |
|---|---|
| `GS_AREA_ENTER` | Where all come in first |
| `GS_AREA_DM` | Dungeon masters, and the work of each hour |
| `GS_AREA_INVENTORY` | Containers of the inventory |
| `GS_AREA_TRADE` | Recipes |
| `GS_AREA_DEATH` | The dead. It has its own scripts, `gs_a_enter_death` and `gs_a_exit_death` |
| `GS_AREA_COURT` | The court |
| `GS_AREA_DEMO_1` to `_5` | Examples: castle, chapel, tavern, workshop, coast |

| Tag of the container | What it is for |
|---|---|
| `GS_INVENTORY_PLAYER` | What newcomers get |
| `GS_INVENTORY_TREASURE`, `_WEAPON`, `_ARMOR` | Chests by worth. Each also with `_UNIQUE` behind it: these are given once and then are gone |
| `GS_INVENTORY_BOOK`, `_JUNK` | Shelves, barrels and crates |
| `GS_INVENTORY_0` to `_29` | What creatures of a race leave: 0 dwarf, 1 elf, 2 gnome, 3 halfling, 4 half-elf, 5 half-orc, 6 human, 7 aberration, 8 animal, 9 beast, 10 construct, 11 dragon, 12 goblinoid, 13 monstrous, 14 orc, 15 reptilian, 16 elemental, 17 fey, 18 giant, 19 magical beast, 20 outsider, 23 shapechanger, 24 undead, 25 vermin, 29 ooze |
| `GS_CONTAINER_DM_01`, `_02`, `GS_FORUM_DM` | Chests and board of the dungeon masters |

</details>

## Reference: items

953 blueprints, `gs_item001` and on. Below stands the number only. **A thing works by its tag,** so a blueprint of your own with the same tag does the same. A thing whose tag begins with `I_` runs the script of that name.

<details>
<summary><b>Things that do something</b></summary>

| Item | Tag | What it does |
|---|---|---|
| Blacksmith Slug 008 | `GS_TA_SLUG` | What the smith forges |
| Blacksmith Hammer 010 | `GS_TA_HAMMER` | Tool of the smith |
| DM: Soul Catcher 018 | `GS_BA_VOID` | Used on a player: becomes their soul, with the tag `GS_BA_` and their CD key. Laid into the soul cage, it bans them |
| Peacekeeper Badge 022 | `GS_PEACEKEEPER_BADGE` | Whoever carries it is never the one who began a fight with another player. The other one is |
| Blade Orb 048 | `GS_BLADEORB` | A trap for thieves: whoever steals it is paralyzed for a while, and loses up to 6 each of Strength, Dexterity and Constitution |
| DM: Edit Area Encounters 053 | `GS_EN_EDIT` | Encounters of the area |
| DM: Edit Boss Encounters 054 | `GS_BO_EDIT` | Bosses of the area |
| DM: Edit Permanent Placeables 055 | `GS_PL_EDIT` | Objects that stay |
| DM: Edit Area Ambience 056 | `GS_AM_EDIT` | **Nothing.** No script answers to it |
| DM: Display Item Value 100 | `GS_DM_VALUE` | Tells what a thing is worth |
| DM: Player Character Actions 110 | `GS_XP_APPLY` | All actions on a player |
| Firewood 300 | `GS_FIREWOOD` | A fire to rest at |
| DM: Create Encounter 315 | `GS_EN_CREATE` | Monsters now, from strength 2 to 60 |
| Subrace: Properties 317 | `GS_SU_PROPERTY` | Carries the powers of the subrace |
| Subrace: Abilities 318 | `GS_SU_ABILITY` | Carries its abilities |
| Pickaxe 329 | `GS_TA_AXE` | Tool of the mine worker. Players break ore with any weapon |
| Writing Paper 369 | `GS_ME_WRITE` | Write a letter |
| Whip 383 | `GS_TA_WHIP` | Tool of the torturer |
| Chain 384 | `GS_CHAIN` | Leads a prisoner |
| Book of Deities 568 | `GS_WO_SELECT` | Choose a god |
| Book of Trade 569 | `GS_CR_RECIPE` | Look at recipes |
| Portal Lens 886 | `GS_PO_LENS` | Travels to a portal |
| Food: ration 003, provisions 058, berries 253, nuts 304, fruit 856 | `GS_ST_FOOD_n` | Stills hunger by `n` percent: 25, 25, 10, 5, 15 |
| Water 025, 028 | `GS_ST_WATER_n` | The same for thirst: 25 |
| Corpse 016, 017 | `GS_CORPSE` | A carried body |
| Heads: outlaw 363, 364, 367, 368, leader 386, 390 to 393 | `GS_HEAD_EVIL` | Gold from a guard. A boss from strength 20 leaves 393, from 15 386, from 10 390, from 5 391, below 392 |
| Writing 370 | `GS_ME_<letter>` | A finished letter |
| Quarter key 038 | Made for each owner | Opens the home |

</details>

<details>
<summary><b>Languages and permissions</b></summary>

**Languages, `GS_LA_LANGUAGE_n`:** 1 Abyssal (871); 2 Animal Language (870); 3 Celestial (872); 4 Draconic (873); 5 Dwarven (874); 6 Elven (875); 7 Gnome (876); 8 Goblin (877); 9 Halfling (878); 10 Infernal (879); 11 Orc (880); 12 Sign Language (881); 13 Thieves Cant (882); 14 Undercommon (887). 0 is Common.

**Prestige classes, `GS_PERMISSION_CLASS_n`,** with the number of the class: 27 Shadowdancer (902); 28 Harper Scout (909); 29 Arcane Archer (894); 30 Assassin (910); 31 Blackguard (911); 32 Champion of Torm (912); 33 Weapon Master (913); 34 Pale Master (914); 35 Shifter (915); 36 Dwarven Defender (916); 37 Red Dragon Disciple (917).

</details>

<details>
<summary><b>Essences for the basin</b></summary>

The tag holds the power: `GS_IP_` and five groups of three digits for kind, subkind, strength, parameter and hours. `000` hours is for good. So you can make others by the numbers of the game's tables: `GS_IP_016_006_001_000_006` is damage (16) of acid (6), +1, for 6 hours.

| Power | For some hours | For good |
|---|---|---|
| Acid Damage | +1 728; +2 729; +3 730; +4 731; +1d4 732; +1d6 733 | +1 734; +2 735; +3 736; +4 737; +1d4 738; +1d6 739 |
| Acid Damage Resistance | – | 5/- 846 |
| Cold Damage | +1 741; +1d4 743; +1d6 745; +2 747; +3 749; +4 751 | +1 740; +1d4 742; +1d6 744; +2 746; +3 748; +4 750 |
| Cold Damage Resistance | – | 5/- 847 |
| Divine Damage | +1 753; +1d4 755; +1d6 757; +2 759; +3 761; +4 763 | +1 752; +1d4 754; +1d6 756; +2 758; +3 760; +4 762 |
| Divine Damage Resistance | – | 5/- 848 |
| Electrical Damage | +1 765; +1d4 767; +1d6 769; +2 771; +3 773; +4 775 | +1 764; +1d4 766; +1d6 768; +2 770; +3 772; +4 774 |
| Electrical Damage Resistance | – | 5/- 849 |
| Fire Damage | +1 777; +1d4 779; +1d6 781; +2 783; +3 785; +4 787 | +1 776; +1d4 778; +1d6 780; +2 782; +3 784; +4 786 |
| Fire Damage Resistance | – | 5/- 850 |
| Negative Energy Damage | +1 789; +1d4 791; +1d6 793; +2 795; +3 797; +4 799 | +1 788; +1d4 790; +1d6 792; +2 794; +3 796; +4 798 |
| Negative Energy Damage Resistance | – | 5/- 851 |
| Positive Energy Damage | +1 801; +1d4 803; +1d6 805; +2 807; +3 809; +4 811 | +1 800; +1d4 802; +1d6 804; +2 806; +3 808; +4 810 |
| Positive Energy Damage Resistance | – | 5/- 852 |
| Sonic Damage | +1 813; +1d4 815; +1d6 817; +2 819; +3 821; +4 823 | +1 812; +1d4 814; +1d6 816; +2 818; +3 820; +4 822 |
| Sonic Damage Resistance | – | 5/- 853 |

</details>

<details>
<summary><b>Weapons and armor by metal</b></summary>

| Kind | Bronze | Iron | Steel | Damask | Greensteel | Mithril | Adamantine |
|---|---|---|---|---|---|---|---|
| Arrow | 081 | 082 | 083 | 085 | 089 | – | – |
| Banded Armor | 834 | 835 | 836 | – | – | 923 | 837 |
| Barbed Slayer | 101 | 104 | 109 | 117 | 408 | – | – |
| Masterly Barbed Slayer | 118 | 316 | 319 | 301 | 409 | – | – |
| Bastard Sword | 604 | 605 | 606 | 607 | 940 | – | – |
| Masterly Bastard Sword | 608 | 610 | 611 | 609 | 941 | – | – |
| Battleaxe | 514 | 515 | 516 | 517 | 934 | – | – |
| Masterly Battleaxe | 518 | 520 | 521 | 519 | 936 | – | – |
| Bolt | 061 | 062 | 063 | 064 | 065 | – | – |
| Bullet | 084 | 086 | 087 | 088 | 090 | – | – |
| Chain Armor | 826 | 827 | 828 | – | – | 927 | 829 |
| Dagger | 446 | 441 | 443 | 445 | 942 | – | – |
| Masterly Dagger | 447 | 442 | 444 | 448 | 943 | – | – |
| Dart | 712 | 713 | 714 | 715 | 985 | – | – |
| Masterly Dart | 716 | 718 | 719 | 717 | 986 | – | – |
| Double Axe | 522 | 523 | 524 | 525 | 968 | – | – |
| Masterly Double Axe | 526 | 528 | 529 | 527 | 970 | – | – |
| Dwarven Waraxe | 099 | 338 | 346 | 351 | 406 | – | – |
| Masterly Dwarven Waraxe | – | 353 | 354 | 355 | 407 | – | – |
| Full Plate Armor | 838 | 843 | 844 | – | – | 924 | 845 |
| Greataxe | 449 | 450 | 500 | 501 | 938 | – | – |
| Masterly Greataxe | 502 | 504 | 505 | 503 | 939 | – | – |
| Greatsword | 628 | 629 | 630 | 631 | 944 | – | – |
| Masterly Greatsword | 632 | 634 | 635 | 633 | 945 | – | – |
| Halberd | 636 | 637 | 638 | 639 | 981 | – | – |
| Masterly Halberd | 640 | 642 | 643 | 641 | 982 | – | – |
| Half Plate Armor | 840 | 839 | 841 | – | – | 925 | 842 |
| Handaxe | 506 | 507 | 508 | 509 | 935 | – | – |
| Masterly Handaxe | 510 | 512 | 513 | 511 | 937 | – | – |
| Heavy Flail | 660 | 661 | 662 | 663 | 956 | – | – |
| Masterly Heavy Flail | 664 | 666 | 667 | 665 | 958 | – | – |
| Helmet | 866 | 867 | 868 | – | – | 926 | 869 |
| Kama | 538 | 539 | 540 | 541 | 969 | – | – |
| Masterly Kama | 542 | 544 | 545 | 543 | 971 | – | – |
| Katana | 580 | 581 | 582 | 583 | 948 | – | – |
| Masterly Katana | – | 586 | 587 | 585 | 949 | – | – |
| Kukri | 546 | 547 | 548 | 549 | 584 | – | – |
| Masterly Kukri | 550 | 552 | 553 | 551 | 972 | – | – |
| Large Shield | 326 | 327 | 328 | – | – | 404 | 337 |
| Light Flail | 652 | 653 | 654 | 655 | 957 | – | – |
| Masterly Light Flail | 656 | 658 | 659 | 657 | 959 | – | – |
| Light Hammer | 668 | 669 | 670 | 671 | 960 | – | – |
| Masterly Light Hammer | 672 | 674 | 675 | 673 | 961 | – | – |
| Longsword | 620 | 621 | 622 | 623 | 946 | – | – |
| Masterly Longsword | 624 | 626 | 627 | 625 | 947 | – | – |
| Mace | 688 | 689 | 690 | 691 | 964 | – | – |
| Masterly Mace | 692 | 694 | 695 | 693 | 965 | – | – |
| Masterly Mistreater | 558 | 560 | 561 | 559 | 973 | – | – |
| Mistreater | 554 | 555 | 556 | 557 | 977 | – | – |
| Masterly Morningstar | 684 | 686 | 687 | 685 | 966 | – | – |
| Morningstar | 680 | 681 | 682 | 683 | 967 | – | – |
| Masterly Rapier | 600 | 602 | 603 | 601 | 950 | – | – |
| Rapier | 596 | 597 | 598 | 599 | 952 | – | – |
| Scale Armor | 830 | 831 | 832 | – | – | 928 | 833 |
| Masterly Scimitar | 592 | 594 | 595 | 593 | 951 | – | – |
| Scimitar | 588 | 589 | 590 | 591 | 953 | – | – |
| Masterly Scythe | 566 | 570 | 571 | 567 | 974 | – | – |
| Scythe | 562 | 563 | 564 | 565 | 978 | – | – |
| Masterly Short Sword | 616 | 618 | 619 | 617 | 954 | – | – |
| Short Sword | 612 | 613 | 614 | 615 | 955 | – | – |
| Masterly Shuriken | 700 | 702 | 703 | 701 | 987 | – | – |
| Shuriken | 696 | 697 | 698 | 699 | 989 | – | – |
| Masterly Sickle | 576 | 578 | 579 | 577 | 975 | – | – |
| Sickle | 572 | 573 | 574 | 575 | 979 | – | – |
| Small Shield | 320 | 321 | 322 | – | – | 400 | 323 |
| Masterly Spear | 648 | 650 | 651 | 649 | 983 | – | – |
| Spear | 644 | 645 | 646 | 647 | 984 | – | – |
| Masterly Throwing Axe | 708 | 710 | 711 | 709 | 988 | – | – |
| Throwing Axe | 704 | 705 | 706 | 707 | 990 | – | – |
| Tower Shield | 862 | 863 | 864 | – | – | 929 | 865 |
| Masterly Trident | – | 997 | 998 | 995 | 996 | – | – |
| Trident | 051 | 991 | 992 | 993 | 994 | – | – |
| Masterly Two-Bladed Sword | 534 | 536 | 537 | 535 | 976 | – | – |
| Two-Bladed Sword | 530 | 531 | 532 | 533 | 980 | – | – |
| Masterly Warhammer | 724 | 726 | 727 | 725 | 962 | – | – |
| Warhammer | 676 | 677 | 678 | 679 | 963 | – | – |

</details>

<details>
<summary><b>Amulets</b></summary>

Amulet 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214.

</details>

<details>
<summary><b>Armor and clothes</b></summary>

Vesture 005; Blacksmith Apron 009; Crystal Statue, Clothing 011; Vesture of the Soul Guardian 014; Elven Mage Robe 043; Cleric Robe 045; Mage Robe 046; Chains of a Kyton 107; Vesture of an Astral Deva 312; Vesture of an Erinye 339; Studded Leather Armor 859; Leather Armor 860; Padded Armor 861; Elven Chain Armor 888; Drow Chain Armor 890; Vesture of a Torturer 903; Armor of an Entropy Warrior 908; Paladin Full Plate Armor 918; Vesture of a Dancer 930; Vesture of a Tattooist 931; Vesture of a Contest Judge 932; Vesture of a Judge 933.

</details>

<details>
<summary><b>Belts</b></summary>

Belt 254, 255, 256, 257, 258, 259, 260, 261, 262.

</details>

<details>
<summary><b>Boots</b></summary>

Boots 311.

</details>

<details>
<summary><b>Bracers</b></summary>

Bracer 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274.

</details>

<details>
<summary><b>Cloaks</b></summary>

Cloak 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288; Cloak of a Judge 405.

</details>

<details>
<summary><b>Drinks</b></summary>

Beer 001, 027; Wine 029, 030; Spirit 031, 032.

</details>

<details>
<summary><b>Gauntlets</b></summary>

Gauntlet 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299.

</details>

<details>
<summary><b>Helmets and masks</b></summary>

Mask of the Soul Guardian 013; Mask of an Entropy Warrior 023; Helmet 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186; Elven Helmet 889; Drow Helmet 891; Mask of a Torturer 904; Paladin Helmet 919.

</details>

<details>
<summary><b>Hides and weapons of creatures</b></summary>

Zombie Worker 006, 019; Bezekira 041, 344, 345; Soul Shell 057; Baatezu 105; Kyton (Baatezu) 106; Kyton 108; Imp 215, 216; Astral Deva 313; Pit Fiend (Baatezu) 332; Pit Fiend 333, 334; Erinyes (Baatezu) 340; Osyluth (Baatezu) 347; Osyluth 348, 349; Osyluth (Sting) 350; Treasure Rat 356; Drow (Level 4) 357; Drow (Level 10) 358; Entropy Warrior 359; Lemure 360; Lemure (Baatezu) 361; Barbazu 362; Barbazu (Beard) 365; Barbazu (Baatezu) 366; Great Red Wyrm 371, 372, 373; Hamatula (Barb) 394; Cornugon (Baatezu) 395; Cornugon 396; Cornugon (Spiked Chain) 397; Cornugon (Tail) 398; Gelugon (Baatezu) 399; Gelugon (Spear) 401; Gelugon (Tail) 402; Gelugon 403; Hamatula (Baatezu) 883; Hamatula 884.

</details>

<details>
<summary><b>Materials and the rest</b></summary>

Skull 024, 050; Leather (Small) 026; Cloth (Large) 037; Quarter Key 038; Thighbone 039; Arm Bones 040; Rusted Armor 042; Started Production (Carpentering) 049; Started Production (Cooking) 052; Rock Chunk (Arjale) 1000; Sand 302; Magic Wand 303; Cloth (Small) 305; Glass 306; Glass Bottle 307; Glass Vial 308; Animal Sinew 335; Spider Silk 336; Writing 370; Leather (Large) 374; Marble 381; Empty Scroll 382; Granite 385; Started Production (Art Crafting) 431; Started Production (Forging) 432; Started Production (Alchemy) 433; Started Production (Tailoring) 434; Coal 451; Rock Chunk (Iron) 452; Raw Gem (Alexandrite) 453; Raw Gem (Amethyst) 454; Raw Gem (Aventurine) 455; Raw Gem (Diamond) 456; Rock Chunk (Copper) 457; Clay 458; Rock Chunk (Lead) 459; Rock Chunk (Silver) 460; Rock Chunk (Gold) 461; Rock Chunk (Adamantine) 462; Ingot (Lead) 463; Ingot (Copper) 464; Ingot (Iron) 465; Ingot (Gold) 466; Ingot (Adamantine) 467; Ingot (Silver) 468; Casting Mold 469; Raw Gem (Fluorspar) 470; Raw Gem (Fire Agate) 471; Raw Gem (Fire Opal) 472; Raw Gem (Garnet) 473; Raw Gem (Greenstone) 474; Raw Gem (Malachite) 475; Raw Gem (Phenalope) 476; Raw Gem (Ruby) 477; Raw Gem (Sapphire) 478; Raw Gem (Emerald) 479; Raw Gem (Topaz) 480; Gem Dust (Alexandrite) 481; Gem Dust (Amethyst) 482; Gem Dust (Aventurine) 483; Gem Dust (Diamond) 484; Gem Dust (Fluorspar) 485; Gem Dust (Fire Agate) 486; Gem Dust (Fire Opal) 487; Gem Dust (Garnet) 488; Gem Dust (Greenstone) 489; Gem Dust (Malachite) 490; Gem Dust (Phenalope) 491; Gem Dust (Ruby) 492; Gem Dust (Sapphire) 493; Gem Dust (Emerald) 494; Gem Dust (Topaz) 495; Rock Chunk (Tin) 496; Rock Chunk (Zinc) 497; Ingot (Bronze) 498; Ingot (Brass) 499; Ingot (Tin) 720; Ingot (Zinc) 721; Salt 722; Ingot (Steel) 723; Blood of a Magic Creature 824; Alchemistic Catalyst 825; Animal Hide (Large) 854; Tanning Acid 855; Cloth (Medium) 857; Leather Torso 858; Leather (Medium) 885; Animal Hide (Small) 895; Animal Hide (Medium) 896; Animal Meat (Big) 897; Animal Meat (Medium) 898; Animal Meat (Small) 899; Hardwood 900; Softwood 901; Cotton 905; Rock Chunk (Mithral) 921; Ingot (Mithril) 922; Ingot (Greensteel) 999.

</details>

<details>
<summary><b>More weapons</b></summary>

Sling 002; Masterly Sling 004; Quarterstaff 007; Masterly Quarterstaff 012; Scythe of the Soul Guardian 015; Whip 020; Masterly Whip 021; Elven Mage Staff 044; Mage Staff 047; Masterly Slayer 102; Slayer 103; Mace of Disruption +3 314; Longsword of an Erinye 341; Longbow of an Erinye 342; Rope of an Erinye 343; Heavy Crossbow 378; Shortbow 379; Masterly Heavy Crossbow 380; Longbow 387; Masterly Longbow 388; Masterly Shortbow 389; Two-Bladed Sword of an Entropy Warrior 892; Glaive of a Barbazu 893; Light Crossbow 906; Masterly Light Crossbow 907; Paladin Greatsword 920.

</details>

<details>
<summary><b>Rings</b></summary>

Ring 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252.

</details>

<details>
<summary><b>Shields</b></summary>

Large Shield 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130; Small Shield 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142; Tower Shield 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154; Small Shield (Wood) 324; Large Shield (Wood) 325.

</details>

## Reference: creatures

97 blueprints, `gs_creature001` and on. What sets them apart is the script in the event OnUserDefined. All other events are the same for all, so put these into a creature of your own and it belongs to the world.

<details>
<summary><b>Who there is, by what they do</b></summary>

| Script | What it does | Who |
|---|---|---|
| `gs_ai_default` | Lives its day: walks, sits, talks, sleeps, helps friends | Imp 001; Male Dwarf 006; Soul Guardian 007; Female Dwarf 008; Male Elf 009; Female Elf 010; Male Gnome 011; Banker 013; Female Gnome 014; Male Half-Elf 015; Zombie Worker 016; Female Half-Elf 018; Male Halfling 019; Female Halfling 021; Kyton 023; Male Half-Orc 027; Female Half-Orc 028; Astral Deva 029; Prisoner 030, 031; Male Human 032; Female Human 033; Female Drow 034; Male Drow 035; Male Human Fighter 036; Female Human Fighter 037; Male Half-Orc Fighter 041; Erinyes 042; Female Half-Orc Fighter 043; Male Halfling Fighter 044; Female Halfling Fighter 047; Male Dwarf Fighter 048; Osyluth 049; Female Dwarf Fighter 052; Male Half-Elf Fighter 053; Female Half-Elf Fighter 054; Male Elf Fighter 055; Female Elf Fighter 056; Outlaw 057, 058; Outlaw (Veteran) 059; Outlaw (Chief) 060; Great Red Wyrm 061; Male Drow Fighter 063; Female Drow Fighter 070; Male Gnome Fighter 072; Female Gnome Fighter 073; Male Elf Mage 075; Entropy Lord 076; Lemure 077; Barbazu 078; Cornugon 080; Gelugon 081; Female Elf Mage 083; Male Human Cleric 084; Male Human Mage 086; Female Human Mage 087; Tattooist 088; Contest Judge 090; Judge 092; Felix Thorrows 093; Ace Harting 095 |
| – | Statues, listeners and signs for the scripts | Statue 002; Dynamic Listener 017; Dragon Skeleton 020; Crystal Statue 022; Warrior Skeleton 024; Skeleton 025; Stone Statue 026; Static Listener 062; Construct 079; Dynamic Encounter 177; Boss Encounter 178 |
| `gs_ai_guard` | Guards the peace, comes to fights and thieves | Peacekeeper 003; Male Human Paladin 082; Female Human Paladin 085 |
| `gs_ai_blacksmith` | Fetches a slug, heats, forges and cools it | Blacksmith 004 |
| `gs_ai_treasure` | Now and then carries a thing from the treasure up to 2,500 gold of worth | Treasure Rat 005 |
| `gs_ai_dancer` | Dances where it may | Dancer 012 |
| `gs_ai_mineworker` | Works at the rock | Mine Worker 038, 039 |
| `gs_ai_pitfiend` | As by default, wrapped in fire | Pit Fiend 040 |
| `gs_ai_torturer` | Tortures those in chains | Torturer 045 |
| `gs_ai_tortured` | Suffers it | Slave 046, 051; Soul Shell 094 |
| `gs_ai_bezekira` | As by default, see-through | Bezekira 050 |
| `gs_ai_ghost` | As by default, glows and goes through others | Ghostly Apparition 064, 065, 066, 067, 068, 069 |
| `gs_ai_hamatula` | As by default. Whoever strikes it is hurt by its barbs | Hamatula 071 |
| `gs_ai_drow` | Attacks each player who has no drow in the group | Drow Defender 074 |
| `gs_ai_arena` | Puts its name on the list of the arena in `GS_ARENA` | Gladiator 089 |
| `gs_ai_null` | Nobody sees it, and it does nothing | NULL 091 |

</details>

<details>
<summary><b>The events of a creature</b></summary>

| Event | Script | Number that OnUserDefined gets |
|---|---|---|
| OnBlocked | `gs_ai_blocked` | 10000 |
| OnCombatRoundEnd | `gs_ai_combat_end` | 10001 |
| OnConversation | `gs_ai_conv` | 10002 |
| OnDamaged | `gs_ai_damaged` | 10003 |
| OnDeath | `gs_ai_death` | 10004 |
| OnDisturbed | `gs_ai_disturbed` | 10005 |
| OnHeartbeat | `gs_ai_heartbeat` | 10006 |
| OnPerception | `gs_ai_perception` | 10007 |
| OnPhysicalAttacked | `gs_ai_attacked` | 10008 |
| OnRested | `gs_ai_rested` | 10009 |
| OnSpawn | `gs_ai_spawn` | 10010 |
| OnSpellCastAt | `gs_ai_spell` | 10011 |

**For a behavior of your own** copy `gs_ai_special001`: it has an empty place for each of the twelve numbers. `gs_ai_werecat`, `gs_ai_wererat`, `gs_ai_werewolf` and `gs_ai_cantrum` are ready too, but no blueprint uses them.

</details>

## Reference: scripts

1,293 scripts. The beginning of a name says where one belongs. `read_script` shows each.

<details>
<summary><b>By the beginning of the name</b></summary>

| Beginning | What for |
|---|---|
| `gs_m_` | Events of the module: `gs_m_load`, `_heartbeat`, `_enter`, `_leave`, `_activate`, `_acquire`, `_unacquire`, `_equip`, `_unequip`, `_death`, `_dying`, `_respawn` (empty), `_rest`, `_level_up` |
| `gs_a_` | Areas: `gs_a_enter` in each area, `gs_a_exit` (empty). `gs_a_supervisor` is turned off |
| `gs_ai_` | Creatures, see above |
| `gs_inc_` | Libraries, see below |
| `gs_run_` | Work in the queue: `ai`, `ambience`, `arena`, `cleanarea`, `destroy`, `itemstrip`, `justice`, `pc_init`. `hipscheck`, a brake on hiding in plain sight, is turned off |
| `gs_ia_` | Something is used: `attack`, `conv`, `examine`, `life`, `light`, `lock`, `sit_chair`, `sit_floor`, `spell`, `time` |
| `gs_pl_` | Placeables: `inventory`, `inv_unique`, `inv_nogold`, `inv_plot`, `mineral`, `resource`, `recreate`, `passage`, `phylactery`, `sell_gem`, `trash`, `water`, `lock`, `force`, `empty`, `value` |
| `gs_co_`, `gs_sh_`, `gs_fx_` | Chests, shops and furniture are opened, closed, broken |
| `gs_do_`, `gs_tr_`, `gs_qu_` | Doors, triggers, door of a home |
| `gs_pc_` | Body of a player |
| `gs_ae_`, `gs_ju_` | Arena, tribunal. `gs_ju_timer` and `gs_ae_timer` are older and unused: `gs_run_justice` and `gs_run_arena` count |
| `gs_en_`, `gs_bo_` | The signs that make monsters and bosses |
| `gs_vfx001` to `063` | Parts for the start, scenery and effects, see Parts |
| `gs_c…_` | Lines of talks: `gs_cwo_` gods (128), `gs_cip_` basin and mirrors (124), `gs_cqu_` homes and quests, `gs_cen_` encounters (89), `gs_ccr_` crafts (85), `gs_csu_` subraces (49), `gs_cxp_` actions on players (33), `gs_cpl_` set-up objects (30), `gs_csh_` shops (21), `gs_cju_` court (21), `gs_cpo_` portals (18), `gs_cfo_` boards (18), `gs_cfi_` bank (16), `gs_cbo_` bosses (15), `gs_cme_` letters (13), `gs_cae_` arena (9), `gs_cfx_` furniture (7), `gs_c_` tattoos, prisoners, ghosts, heads, merchants |
| `gs_spellscript` | Runs before each spell |
| `nw_s…`, `x0_s…`, `x2_s…` | Spells of the game that were changed |
| `mi_` | By Mithreas. `mi_buff` strengthens summoned creatures |
| `ba_`, `he_`, `op_`, `reward_`, `portal_`, `setname_`, `m_enter`, `habd_include` | Left over from an older world. Nothing uses them |
| `dmfi_` | The wands for dungeon masters, by the DMFI. Their items are missing |

</details>

<details>
<summary><b>The libraries</b></summary>

| Library | What stands in it |
|---|---|
| `gs_inc_common` | Copies, teleports, gold, worth of things, stores |
| `gs_inc_pc` | Who a character is, value for playing a role |
| `gs_inc_time` | Clock, real time and time of the game |
| `gs_inc_location` | Saves places |
| `gs_inc_flag` | Switches of creatures and areas |
| `gs_inc_execute`, `gs_inc_sequencer` | The queue: each round, each hour |
| `gs_inc_area` | Which areas have players |
| `gs_inc_class` | Owners. The base of the next two |
| `gs_inc_quarter`, `gs_inc_shop` | Homes, shops |
| `gs_inc_container`, `gs_inc_fixture`, `gs_inc_placeable` | Save chests, furniture, set-up objects |
| `gs_inc_finance` | Bank |
| `gs_inc_craft` | Skills, points, recipes |
| `gs_inc_iprop`, `gs_inc_istate` | Powers of things, wear |
| `gs_inc_worship` | Gods |
| `gs_inc_justice`, `gs_inc_arena` | Court, arena |
| `gs_inc_encounter`, `gs_inc_boss` | Monsters |
| `gs_inc_portal`, `gs_inc_respawn` | Portals, tombstones |
| `gs_inc_message`, `gs_inc_forum` | Letters, boards |
| `gs_inc_language`, `gs_inc_listener` | Languages, the invisible listener |
| `gs_inc_subrace`, `gs_inc_xp` | Subraces, experience |
| `gs_inc_state` | Hunger, thirst, tiredness, sobriety |
| `gs_inc_spell`, `gs_inc_strack`, `gs_inc_sanity`, `gs_inc_effect` | Magic |
| `gs_inc_combat`, `gs_inc_combat2`, `gs_inc_combat3` | How creatures fight |
| `gs_inc_ai`, `gs_inc_task`, `gs_inc_waypoint`, `gs_inc_event` | The day of creatures |
| `gs_inc_torture`, `gs_inc_chain`, `gs_inc_theft` | Torture, prisoners, stolen things |
| `gs_inc_ambience` | Sky, fog, weather |
| `gs_inc_token`, `gs_inc_text`, `gs_inc_text_en`, `gs_inc_text_de` | Texts. One line in `gs_inc_text` says which language |
| `gs_inc_quest` | Quests. Nothing uses it |
| `mi_inc_disguise`, `mi_inc_scry`, `mi_inc_checker` | By Mithreas. Nothing uses them, or they are turned off |

**The functions carry a sign for their system:** `gsFI` finance, `gsQU` home, `gsSH` shop, `gsCR` craft, `gsWO` god, `gsJU` court, `gsAE` arena, `gsEN` encounter, `gsBO` boss, `gsPL` set-up object, `gsPO` portal, `gsME` letter, `gsFO` board, `gsLA` language, `gsLI` listener, `gsSU` subrace, `gsXP` experience, `gsST` needs, `gsSP` magic, `gsCB` fight, `gsAI` day, `gsTA` work, `gsWP` waypoint, `gsAM` ambience, `gsIP` power, `gsIS` wear, `gsTI` time, `gsLO` place, `gsPC` character, `gsCM` common, `gsFL` switch, `gsEX` queue.

</details>

<details>
<summary><b>Use a system in a script of your own</b></summary>

Include the library, and call its functions. These are the ones that builders need most:

| You want | Function | Library |
|---|---|---|
| Gold in the bank | `gsFIGetBalance`, `gsFIPayIn`, `gsFIDraw`, `gsFITransfer` | `gs_inc_finance` |
| Give experience | `gsXPGiveExperience`, `gsXPDistributeExperience` | `gs_inc_xp` |
| Food, water, rest | `gsSTGetState`, `gsSTAdjustState` | `gs_inc_state` |
| Who somebody is in the database | `gsPCGetPlayerID` | `gs_inc_pc` |
| Does somebody speak it | `gsLAGetCanSpeakLanguage` | `gs_inc_language` |
| Presence and power of a god | `gsWOGetPresence`, `gsWOAdjustPresence`, `gsWOGetPower`, `gsWOAdjustPower` | `gs_inc_worship` |
| Skill in a craft | `gsCRGetSkillRank`, `gsCRIncreaseSkillRank` | `gs_inc_craft` |
| Whose home it is | `gsQUGetIsOwner`, `gsQUGetIsVacant` | `gs_inc_quarter` |
| A letter on a board | `gsMESetMessage`, `gsFOPostMessage` | `gs_inc_message`, `gs_inc_forum` |
| Monsters of the area here | `gsENSpawnAtLocation` | `gs_inc_encounter` |
| Switch of a creature or area | `gsFLSetFlag`, `gsFLSetAreaFlag` | `gs_inc_flag` |
| Something each round or hour | `gsEXRegisterRound`, `gsEXRegisterHour` | `gs_inc_execute` |
| The clock | `gsTIGetActualTimestamp` | `gs_inc_time` |

`read_script` on the library shows what each one takes.

</details>

## Reference: talks

35 conversations. Give one to a person or an object of yours, and it does the same there.

<details>
<summary><b>All talks</b></summary>

| Conversation | For |
|---|---|
| `gs_wo_select` | Choose a god |
| `gs_wo_sacrifice` | Altar |
| `gs_fi_bank` | Bank |
| `gs_qu_sign` | Sign of a home |
| `gs_sh_sign`, `gs_sh_trade` | Shop: rent and prices, buying |
| `gs_merchant001` | Merchant |
| `gs_cr_recipe` | Recipes, and work at a workstation |
| `gs_cr_add` | Make a new recipe |
| `gs_ip_add` | Basin and pool |
| `gs_ip_color`, `gs_ip_form` | Mirrors |
| `gs_su_select` | Subrace of a newcomer |
| `gs_re_assign` | Tombstone |
| `gs_soulguardian` | Guardian of the dead |
| `gs_corpse` | Body of a player |
| `gs_po_use` | Portal |
| `gs_fo_use` | Board |
| `gs_me_write`, `gs_me_read` | Write and read a letter |
| `gs_ju_sign`, `gs_ju_judge` | Court: board, judge |
| `gs_ae_sign`, `gs_ae_gladiator` | Arena: board, gladiator |
| `gs_fx_use` | Furniture: turn, move, take |
| `gs_en_edit`, `gs_en_create` | Encounters: list, now |
| `gs_bo_edit` | Bosses |
| `gs_pl_edit` | Set-up objects |
| `gs_xp_apply` | Actions on a player |
| `gs_head001` | Guard: gold for heads |
| `gs_prisoner001` | Prisoner |
| `gs_ghost001` | Ghost |
| `gs_tattoo` | Tattooist |
| `gs_parrot` | Parrot |

</details>

## Reference: gods

Who may choose which god goes by alignment: the first letter is lawful, neutral or chaotic, the second good, neutral or evil. Dungeon masters may choose all. The names stand so in the database, letter by letter.

<details>
<summary><b>The 59 gods</b></summary>

| God | LG | NG | CG | LN | NN | CN | LE | NE | CE |
|---|---|---|---|---|---|---|---|---|---|
| Akadi |  |  |  | ✓ |  | ✓ |  | ✓ |  |
| Auril |  |  |  | ✓ |  | ✓ |  | ✓ |  |
| Azuth | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Bane |  |  |  | ✓ |  |  | ✓ | ✓ |  |
| Beshaba |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Chauntea | ✓ | ✓ | ✓ |  | ✓ |  |  |  |  |
| Cyric |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Deneir | ✓ | ✓ | ✓ |  |  |  |  |  |  |
| Eilistraee |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Eldath |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Finder Wyvernspur |  |  | ✓ |  |  | ✓ |  |  | ✓ |
| Garagos |  |  | ✓ |  |  | ✓ |  |  | ✓ |
| Gargauth |  |  |  | ✓ |  |  | ✓ | ✓ |  |
| Gond | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Grumbar |  | ✓ |  | ✓ | ✓ | ✓ |  | ✓ |  |
| Gwaeron Windstrom | ✓ | ✓ | ✓ |  |  |  |  |  |  |
| Helm | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Hoar | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Ilmater | ✓ | ✓ |  | ✓ |  |  |  |  |  |
| Istishia |  |  |  | ✓ | ✓ | ✓ |  | ✓ |  |
| Jergal | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Kelemvor | ✓ | ✓ |  | ✓ |  |  |  |  |  |
| Kossuth | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |  |
| Lathander | ✓ | ✓ | ✓ |  |  |  |  |  |  |
| Lliira |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Lolth |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Loviatar |  |  |  | ✓ |  |  | ✓ | ✓ |  |
| Lurue |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Malar |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Mask |  |  |  |  |  |  | ✓ | ✓ | ✓ |
| Mielikki | ✓ | ✓ | ✓ |  |  |  |  |  |  |
| Milil | ✓ | ✓ | ✓ |  |  |  |  |  |  |
| Mystra | ✓ | ✓ | ✓ | ✓ |  |  | ✓ |  |  |
| Nobanion | ✓ | ✓ |  | ✓ |  |  |  |  |  |
| Oghma | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Red Knight | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Savras | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Selune |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Shar |  |  |  |  |  |  | ✓ | ✓ | ✓ |
| Sharess |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Shaundakul |  |  | ✓ |  |  | ✓ |  |  | ✓ |
| Shiallia | ✓ | ✓ | ✓ |  |  |  |  |  |  |
| Siamorphe | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Silvanus |  | ✓ |  | ✓ | ✓ | ✓ |  | ✓ |  |
| Sune (LG only for paladins) | ✓ | ✓ | ✓ |  |  | ✓ |  |  |  |
| Talona |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Talos |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Tempus |  |  | ✓ |  |  | ✓ |  |  | ✓ |
| Tiamat |  |  |  | ✓ |  |  | ✓ | ✓ |  |
| Torm | ✓ | ✓ |  | ✓ |  |  |  |  |  |
| Tymora |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Tyr | ✓ | ✓ |  | ✓ |  |  |  |  |  |
| Ubtao |  | ✓ |  | ✓ | ✓ | ✓ |  | ✓ |  |
| Ulutiu | ✓ |  |  | ✓ |  |  | ✓ |  |  |
| Umberlee |  |  |  |  |  | ✓ |  | ✓ | ✓ |
| Uthgar |  | ✓ | ✓ |  | ✓ | ✓ |  |  | ✓ |
| Valkur |  | ✓ | ✓ |  |  | ✓ |  |  |  |
| Velsharoon |  |  |  | ✓ |  | ✓ |  | ✓ |  |
| Waukeen |  | ✓ |  | ✓ | ✓ | ✓ |  | ✓ |  |

</details>

## For agents

```python
use_ready_part(what="what does this module have?")
use_ready_part(what="how do I set up the court?")
use_ready_part(what="put a planar portal beside the temple in Millbrook")
use_ready_part(what="look over what is set up")
guide(topic="inside_giga")
```

- **Names of files, variables, tags, blueprints, scripts and talks** stand in the eight parts that begin with "Reference". Read the one you need: `guide("study gigaschatten_systems: reference: settings")`.
- **Names of files, variables, tags, blueprints, scripts and talks** stand in the eight parts that begin with "Reference". Read the one you need: `guide("study gigaschatten_systems: reference: settings")`.
- **Names of files, variables, tags, blueprints, scripts and talks** stand in the eight parts that begin with "Reference". Read the one you need: `guide("study gigaschatten_systems: reference: settings")`.
- The guide `inside_giga` has the numbers of this page in short. The guide `gigaschatten` says how to build with it.
- **Before you explain why something doesn't work,** look whether it counts real time or time of the game, and under what it is saved.
- **For questions about files, moving, backups or a lost account** look at "Under the hood". Never touch the folder `database` while the server runs, and never delete in it without a copy and a yes of the user.
- **Somebody wants a world of their own out of it:** read "Make it your own world" first. Work in a copy, compile all before the first change, and prefer renaming to adding.
- **The module that is open counts, not this page.** Its owner may have changed a number: `read_script` shows it.
- **Before you promise something,** look at the section about what does nothing yet: a script that is there isn't always used.
- What a dungeon master sets in the running game (encounters, bosses, recipes) can't be set in the toolset. Say so.
