<!-- wiki: 🌗 | How Gigaschatten works | Each system with its numbers: homes, death, gods, languages, subraces, magic, court, arena, crafts, portals, and what is saved under what | The whole module -->
# How Gigaschatten works
What its scripts do, in our own words, read from version 4 of the module by Gigaschatten, the original creator, with additions by Mithreas. A copy that somebody has changed can have other numbers: `read_script` shows them. Every name (database, variables, tags, blueprints, scripts, talks, gods with their alignments) stands in the study page "gigaschatten_systems", in the parts "Reference". How to build with it stands in the guide `gigaschatten`.

## Real time or time of the game
- **Real time:** rent of homes and shops, trials (15 minutes) and penalties of the court, fights in the arena (4 minutes), the wait before one may come back to life, stealing from players (once in 5 minutes).
- **Time of the game:** hunger, treasure (6 hours), ore (2), bushes and clay (3), gods, prayers (3), craft points (24). With 6 minutes for an hour of the game, a day is over after 2.4 real hours.

## Server and database
- Needs both expansions, from version 1.69 on, no hak and no database program. Characters have to lie on the server (server vault).
- All is saved in the campaign database of the game: many small files in the folder `database` of the user folder, `.sqlite3` in the Enhanced Edition. One for each system (time, bank, places, letters, gods, crafts, recipes), and one for each area, chest, board, court and class of homes. The names of all files and their keys: guide("study gigaschatten_systems: reference: database").
- A character is known by CD key and name, together 32 letters, so 23 for the name. With another name or key their gold in the bank, home and crafts are gone. The value for playing a role goes by the key only.
- Tags of areas, chests and boards at most 25 letters: they are part of the name of a file.
- Back up the module, `database` and `servervault` together, with the server off. Never take away only the file of the time: rent and penalties would then never end.
- Real time counts only while the server runs. Set the minutes for an hour before opening: later changes stretch what is saved. The files only grow, for nothing is taken out of them.
- At the start small parts in the areas of the server load the inventory, recipes, powers of things, the banned, portals and the queue for all hourly work. Monsters and furniture of an area are loaded when the first player enters.
- The restart by the module itself needs a file that is called like the module in its properties.

## Homes and shops
- The rent time counts anew each time the owner opens the door or reads the sign. The home is free when they stayed away that long.
- A free home is open to all. A new owner has a new lock, so old keys don't fit.
- Shops save 20 things, at 1 to 1,000 % of their worth. The gold goes to the bank account of the owner.
- A storage chest is saved under its tag, 20 things or as many as is set.

## Death
- Bleeding from 0 to -10, one chance in ten each round to stop. Then the god may raise them (not after a death by another player).
- If not: 25 experience for each level, never a level. They come to the area of the dead, the body with their gold stays.
- The soul gate brings them to the tombstone that they used last, for 50 experience for each level up to 10, 100 up to 20, 200 above. This can cost a level. Nobody falls below level 3.
- Where fights between players are allowed: up again after 20 seconds, at no cost.

## Body
- Food lasts 48 hours of the game, water and rest 24. Below 0 % abilities sink, at -100 % one dies.
- Nobody rests in armor of chain or heavier, and only when tired: 50 % or below, spellcasters earlier.

## Gods
- Presence and power from 0 to 100 for all believers together. 100 gold at an altar give 1 presence. It falls by 1 a day.
- Power rises by a tenth of the presence each hour, and goes to nothing below 10 presence. So a god whom nobody gives anything does nothing.
- A prayer is heard in as many percent of the cases as there is presence: 5 power for food and strength, 10 for healing. Raising the dead costs 25, once in 12 hours.

## Languages and emotes
- A player puts a minus and two letters before the words and sends it to the dungeon masters: `/dm -el Good evening`. Said aloud, all nearby read the true words. The language stays on, `--` leads back to Common.
- The signs: ab Abyssal, an Animal, ce Celestial, dr Draconic, dw Dwarven, el Elven, gn Gnome, go Goblin, ha Halfling, in Infernal, or Orc, si sign language, th thieves' cant, un Undercommon. With the German texts of the module: ti, zw, ze and di for Animal, Dwarven, sign language and thieves' cant.
- Who speaks what goes by race, calling and alignment, and there is an item for each language that teaches it. Dungeon masters speak all and read along.
- Within 20 meters speakers read the true words, and others only with more than 40 by Lore and a die of 20 sides. Sign language and thieves' cant carry 25 letters.
- Emotes, typed exactly so: `*prays*` is the prayer, `*looks*` sizes up everybody within 10 meters ahead, `*detects evil*` (lawful good paladins and clerics, once in 12 hours), `*follows*`, `*sits*`, and `!` to dislike all nearby.

## Subraces, newcomers, levels
- Newcomers lose what they bring, start at level 2 and choose a subrace in a talk: 19, and kobold and fey for halflings. Goblin and baatezu are in the scripts, but not in the talk.
- Strong ones learn as if they were higher: +1 aasimar, tiefling and genasi, +2 drow, duergar and fey, +3 deep gnome. The table of all stands in the study page "gigaschatten_systems".
- Fighter 5 and rogue 3 are more than one level apart: that leaves 80 % of the experience, with a third 60 %. What the subrace favors doesn't count, and prestige doesn't either.
- A prestige class needs an item from a dungeon master. The feats for devastating criticals are refused. Who has enough for the next level gets nothing more before taking it.

## Things and magic
- Nobody wears what is above their level by its worth. Strong powers (magical damage, resistance, damage reduction) go when a thing is put on, others are cut to 5.
- Each round of a fight wears one thing down with a chance of 5 %. It lasts 10 steps and one for each of its levels, and is repaired at a workstation.
- Spells of level 7 to 9 need a god with presence and power, for wizards too, and cost 4 power each.
- Changed: Time Stop 9 seconds, Greater Sanctuary short and once in 4 minutes, Improved Invisibility and True Seeing in rounds, weapon spells only on plain weapons.

## Court and arena
- Court: the accuser chooses a day, a week or two weeks. All others judge once each. From 80 of 100 on the accused is guilty, below 40 the accuser is. Who is guilty can't enter the areas that name the tag of that court.
- Arena: eleven places. Neighbors fight from the last place up, and the winner has the better one. Who doesn't come loses. The ranking isn't saved. The demo areas have no arena.

## Monsters, treasure, crafts
- Encounters (30 kinds, up to 6 creatures at once) and bosses (5) are set by a dungeon master in the running game, for each area.
- Treasure: up to 2, 3 or 4 things worth up to 2,500, 7,500 or 22,500 each, copied from a container in the inventory area, and gold. Only an empty chest is filled.
- Ore, gems, wood: one throw for each 25 damage. Clay, sand, bushes: five throws when opened.
- Six crafts, 2 points for each level, up to 500 recipes for each. Recipes are made in the game.
- Monsters call for help, choose whom they can beat, and follow into other areas. Their body lies a minute. Things for people come from the container of their race, animals give skin and meat, bosses a head that is paid for.
- The enchantment basin costs what the thing is worth more, and can destroy it: at least 5 %, always from 10,000 gold on.

## People, and what does nothing yet
- People go to waypoints with their tag: posts for day and night, ways, chairs. Ready to place: smith, miner, dancer, torturer, prisoner, ghost, tattooist, banker, buyer of heads.
- Guards don't help against thieves and attackers: the scripts call them, but they don't listen for it.
- **In the scripts, but not used by the module:** quests (with two faults, so use `make_quest`), disguise, scrying, the wands for dungeon masters, travel for gold.
- Tools of a dungeon master are items: experience, alignment, playing a role, encounters, bosses, objects of an area, worth of a thing, soul catcher.

## Portals and boards
- A player uses a portal once, then it is in their list, under the name of its area and for the whole area. Only what the part for the start of the server makes is in the list: `use_ready_part` puts that one down.
- A board holds 100 letters under its tag. The tag has to begin like that of the blueprint.

## Saved under what
- **Class and number:** homes, shops. **Own tag:** chests, boards, penalties of a court. **Tag of the area:** encounters, bosses, furniture, portals.
- **The player:** bank, crafts, place, tombstone. **The module:** recipes, gods, the time.
- **Not saved over a restart:** hunger and the like (all begin at 75, 75 and 25 %), wounds, used spells, the ranking of an arena, who has had a reward, a running trial, and the bodies of the dead with their gold.
- Two areas with one tag have the same monsters. Whoever changes a tag loses what was saved under it.
