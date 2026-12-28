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
- **An area can greet:** a text in a variable of the area is shown to all who enter. `read_script` on the script for entering an area shows its name.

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

To know the exact name of a file, ask your agent: it stands in the library script of that system, and `read_script` shows it.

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
- **Area settings** are placed anywhere in an area. They show the map, allow fights between players, or allow rest everywhere. Others turn a system off there: hunger, dying as above, travel, magic, saving where one was, or giving things away. Players are told when they come in.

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
- **For questions about files, moving, backups or a lost account** look at "Under the hood". Never touch the folder `database` while the server runs, and never delete in it without a copy and a yes of the user.
- **The module that is open counts, not this page.** Its owner may have changed a number: `read_script` shows it.
- **Before you promise something,** look at the section about what does nothing yet: a script that is there isn't always used.
- What a dungeon master sets in the running game (encounters, bosses, recipes) can't be set in the toolset. Say so.
