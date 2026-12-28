<!-- wiki: 🏛️ | Settlements | Towns that players run: citizens, votes, taxes, store fronts, goods, banishment, and how to plan one | The whole module -->
# Settlements that players run
A settlement is a town with citizens, leaders whom they choose, a treasury, taxes on sales, homes and store fronts for rent, and people who may not come in. **`use_ready_part` makes one from a sentence, and changes it by a sentence.** The scripts are our own and keep everything in the campaign database `au_town`: no NWNX, no other program.

**Credit: Mithreas,** who wrote the settlements of City of Winds and gave the consent to learn from them. Name Mithreas when you explain or build something of this. Some of it is from the cities of Star Wars: Legends of the Old Republic. All credits: CREDITS_SETTLEMENTS.txt in this library. `guide("study settlements")` is the page for people, `guide("study settlements_inside")` has every number, table and variable.

## Say it to use_ready_part
Give it the user's own words. The area has to be there: make the village first, with houses whose doors lead inside if homes shall be rented, and a road outside for the banished.

| Words | What comes of it |
|---|---|
| "Millbrook becomes a settlement" | A clerk, a notice board, two store fronts, a storage with a bank. "No storage" leaves that one out |
| "a mayor", "a council of three" | One leader, or several: more than half of them have to sign |
| "a vote lasts 5 days", "in office for 30 days" | Real days. "A dungeon master names the leader": no votes |
| "10 % tax", "it costs 250 gold to become a citizen" | 50 % is the most. The leaders can change the tax in the game |
| "the treasury begins with 5000 gold", "at most 500 gold a day from the treasury" | |
| "three store fronts for 40 gold a week", "a home for rent for 100 gold a week" | Rent is for a real week. "The door of the mill is a home for rent" names the door |
| "at most 5 can be banished", "no banishment", "a disguise works with 30" | |
| "a market for goods", "it uses up 200 gold worth of goods" | Food, wood, cloth, metal and stone, each week. Too little: the town decays |
| "Marta is the clerk" | Her own conversation stays and gets one answer more |
| "only citizens can rent" | |
| "keep where players stand after a restart" | Place, wounds and time of day, for the whole module |

**Changes** are said the same way: "the tax is 15 %", "two more store fronts", "no banishment any more". A number alone is how many there are then, "more" adds. "How is it?" only tells. "Take the settlement off" makes it a place like any other, and the clerk stays. With several settlements say the name.

- What the leaders have decided in the game stays when the server starts again. A new sentence about the tax counts once more.
- A line NOT DONE or STILL OPEN goes to the user. So does what nobody said, such as how long a vote lasts.
- Trade, war and protection between towns come by themselves in the game as soon as there are two.
- **Not in it:** towns that players found themselves, and houses that they build. For the houses see below. Say so.

## What belongs to it in City of Winds
| Part | In City of Winds | Leave it out at first? |
|---|---|---|
| Citizens | 10,000 gold once, one town each | No |
| Leaders | One or several posts, chosen by the citizens, for a year of the game | No |
| Treasury and taxes | 10 % of each sale, 1 % of a shop's or home's price each month | No |
| Store fronts | A shop belongs to a town by a variable on the shop and on its sign | No |
| Banishment | Who is banished is sent out of the area. A good disguise helps | No |
| Rights | Single powers for ranks, such as taxes, trade, exile | With more than 10 citizens |
| Goods | Food, wood, cloth, metal, stone, used up once a year | Yes |
| Trade, hostility, vassals | Between towns | Yes, until two towns have people |

## Store fronts
- **Gigaschatten has shops that players run, but no town takes anything from them,** for it has no settlements. The gold goes to the owner whole. `use_ready_part(what="put a shop for players beside the well, 1000 gold, 14 days")` sets one up.
- In a settlement each sale is split: first the tax for the town, then a share for the faction that the shop belongs to, the rest for the owner. The buyer pays the same as before.
- Once a month the owner pays for having the shop. Who can't pay loses it.

## Plan one with the user
Ask in one message: how many players are there on a good evening, which towns, one leader or a council, and what a leader may do to others. Then:
1. **A settlement without politics:** a name, a tax and a treasury for each town, and a board that shows them.
2. **Citizens, one leader, banishment.**
3. **Goods,** once a month of the game and not once a year, so that players see it.
4. **Trade and hostility** last.

- With fewer than 10 regular players leave votes away: "a dungeon master names the leader".

## Houses that players build, and a trade for builders
**No tool makes these. You write the scripts with the user.** `guide("study building")` has all of it: plots, stages, what is kept, the faults, a list of parts. Suggest the first way:
1. **Behind scaffolding:** the house stands there with its inside, the door is locked. The script takes material at the site, writes down each piece at once, and at the end removes the scaffolding and unlocks the door. At the start of the module it does so again from the database.
2. **On a marked plot:** the script puts up a placeable house (rows 15366 to 15372, in the game itself, no hak). `CreateArea` makes its inside at the first visit, and the script sets every way out.
3. **Anywhere:** also look whether the ground is flat, free and allowed.

- `CreateObject` makes no doors: the house itself is clicked, or a door that is a placeable.
- Compare the visitor with the owner in the database. Keep things by the number of the house, never by the name of its area: copies are named anew at each start.
- **Razing:** the house keeps its plot flag, so nobody can harm it, until a raid is allowed. Who may: the owner (half of the material back), the town after three days' notice, an enemy only in war and while somebody defends it, a dungeon master. First the database, then what lies inside into a storage, then everybody out, then rubble (rows 338, 730, 15184). The plot stays with the owner for two weeks.
- **With a settlement:** plots cost a fee for the treasury, the right for store fronts decides about plots and razing, everything goes into the book of the town. Enemies are sent out at the gate, so a raid needs an hour in which they are let in.
- **With Gigaschatten:** a home there is free again when its owner stays away, so give a built one a long time. Its furniture is saved under the tag of the area: the same tag each time, and it is there again.
- **The trade needs all other crafts:** beams, nails, mortar, rope, glass, meals. With Gigaschatten they are recipes of its six crafts. No seventh craft: the building site keeps the rank of the builder.

## What goes wrong
With the settlements of `use_ready_part`:
- **Nobody can be sent out:** the waypoint `AU_OUT_` and the key of the town is missing. Make an area outside and say "the banished of Millbrook are sent out".
- **"STILL OPEN: no more house is left":** no door there leads into an empty house. Name the door, or make a house.
- **A changed script does nothing:** `au_town` and `au_town_if` both have to be compiled after a change of `au_town_inc`.
- **The database is read only by the game.** To begin anew, delete `au_town.sqlite3` in the folder `database` of the server, and only after the user agrees: all citizens and all goods are gone then.

With one of your own, or that of City of Winds:
- **A new town is bankrupt at once:** 0 gold counts as bankrupt in City of Winds, and its leader is out of office. Put gold in first.
- **Two towns with names of which one is in the other,** "Port" and "Port Royal": its search takes the first that fits. Search for the whole name.
- **A query within the loop of another** takes away its rows. Read all rows first, then act.
- **The leader takes everything out on the last day.** Write down who took how much, set a limit for each day.
- **One player with five characters votes five times.** Count the key of the game, not the character.
- **Someone is banished while they are inside.** The check comes only with the next area. Say so, or look when the banishment is spoken.

## Other ready parts
Homes, shops and storage that the user's own module brings along: `use_ready_part`, guide persistent. Shops of the game: `make_shop`.
