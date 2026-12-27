<!-- wiki: 🌗 | How Gigaschatten works | Each system with its numbers: homes, death, gods, court, arena, crafts, portals, and what is saved under what | The whole module -->
# How Gigaschatten works
What its scripts do, in our own words, read from version 4 of the module by Gigaschatten, the original creator, with additions by Mithreas. A copy that somebody has changed can have other numbers: `read_script` shows them. How to build with it stands in the guide `gigaschatten`.

## Real time or time of the game
- **Real time:** rent of homes and shops, trials (15 minutes) and penalties of the court, fights in the arena (4 minutes), the wait before one may come back to life, stealing from players (once in 5 minutes).
- **Time of the game:** hunger, treasure (6 hours), ore (2), bushes and clay (3), gods, prayers (3), craft points (24). With 6 minutes for an hour of the game, a day is over after 2.4 real hours.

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

## Court and arena
- Court: the accuser chooses a day, a week or two weeks. All others judge once each. From 80 of 100 on the accused is guilty, below 40 the accuser is. Who is guilty can't enter the areas that name the tag of that court.
- Arena: eleven places. Neighbors fight from the last place up, and the winner has the better one. Who doesn't come loses. The ranking isn't saved. The demo areas have no arena.

## Monsters, treasure, crafts
- Encounters (30 kinds, up to 6 creatures at once) and bosses (5) are set by a dungeon master in the running game, for each area.
- Treasure: up to 2, 3 or 4 things worth up to 2,500, 7,500 or 22,500 each, copied from a container in the inventory area, and gold. Only an empty chest is filled.
- Ore, gems, wood: one throw for each 25 damage. Clay, sand, bushes: five throws when opened.
- Six crafts, 2 points for each level, up to 500 recipes for each. Recipes are made in the game.
- The enchantment basin costs what the thing is worth more, and can destroy it: at least 5 %, always from 10,000 gold on.

## Portals and boards
- A player uses a portal once, then it is in their list, under the name of its area and for the whole area. Only what the part for the start of the server makes is in the list: `use_ready_part` puts that one down.
- A board holds 100 letters under its tag. The tag has to begin like that of the blueprint.

## Saved under what
- **Class and number:** homes, shops. **Own tag:** chests, boards, penalties of a court. **Tag of the area:** encounters, bosses, furniture, portals.
- **The player:** bank, crafts, needs, place, tombstone. **The module:** recipes, gods, the time.
- **Not saved:** the ranking of an arena, and who has had a reward already.
- Two areas with one tag have the same monsters. Whoever changes a tag loses what was saved under it.
