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
- **Towns that players found themselves, and houses that they build,** are in it, too: see below.

## Towns that players found themselves
**`use_ready_part` makes the places for them, in the user's own words:** "players can found their own towns here: a charter for 5000 gold, at least four founders, three places for a town". A place is a founding stone in an area of its own under the open sky. In the game a party founds a town there, and from then on it is a settlement with the rules of this page.

| Words | What comes of it |
|---|---|
| "three places for a town", "places for a town in Green Valley and Far Hill" | Free areas are taken, one for each place. Name them, or leave it to the tool. Nine places are the most |
| "a charter for 5000 gold", "the charter is free" | 5,000 otherwise. The founders put it together |
| "at least four founders", "one player alone can found one" | Four otherwise. Each player counts once, however many characters they have |
| "it falls with fewer than three citizens", "an upkeep of 200 gold a week", "a town has 10 days to mend it", "towns never fall" | Half of the founders, 100 gold and 14 days otherwise |
| "5 % tax, three store fronts, a council of three" | How each of these towns begins: all words of a settlement |
| "two small plots where players can build houses in towns that players found" | The plots rise and fall with the town |
| "one place more", "a charter costs 3000 gold", "players can't found towns any more" | Changes |

- **In the game:** whoever begins clicks on the stone and says the name in the chat. The others sign at the stone, all of them pay, and one says "So be it". Then the stone is the office, and a storage, a notice board and the store fronts stand beside it. The first who signed leads the town until the first vote.
- **A charter without a town** is forgotten after a week, and everybody gets their gold back.
- **A town falls** if it has too few citizens or can't pay its upkeep for all of the days that it was given. Its people read it at the stone and hear it when they come into the game. What they had in the storage, the store fronts and the houses is kept for them: each storage of a town and each founding stone gives it back. The place is free again. A dungeon master can end a town at the stone.
- **Each place needs an area of its own** in which no settlement is. Too few areas: the tool says so and makes as many places as it can. Make more with `new_area`, then say it again.
- **Say to the user** which numbers nobody said, and that a place taken away on a running server hides the town that stands there.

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
**`use_ready_part` makes these from a sentence, too:** "six plots by the river where players can build houses, 500 gold each, 50 gold a week". Alone, or together with a settlement. It finds flat, free ground, and brings the signs, the building sites, the houses, their inside, a storage and nine kinds of material. All of it is kept in the database `au_town`.

| Words | What comes of it |
|---|---|
| "six plots by the river", "along the road", "near the well" | How many, and where. "Players can build their own houses": four |
| "500 gold each", "50 gold a week", "no upkeep" | The price of a plot, and the upkeep of a finished house |
| "a small house needs material worth 3000 gold", "a stage takes 3 days" | 1,000 gold and 2 days otherwise. A large house: twice as much. A tower: four times |
| "each player can have two houses" | One otherwise |
| "the town can't tear down houses", "houses can be raided in a war", "nobody can raid houses" | Who may destroy one. The owner and a dungeon master always can. Raids are off at first |
| "inside, the houses look like Small House" | An area of the module as the inside of all |
| "two more plots", "a plot costs 800 gold", "no plots" | Changes |

- **In the game:** click on the sign, choose a house, click on material in the bag, work there once a day. Four stages, each needs several crafts. Whoever works gets better: helper, builder, master of the trade, master builder. Large houses take a builder, towers a master.
- **Material is known by its name:** wood, stone, iron, cloth, food, mortar, glass, paint. The blueprints are au_m_beam to au_m_pie. Say to the user that a shop, a chest or a craft has to give them out, and offer `make_shop`.
- **Razing:** the owner (half of the worth back), the leaders of the town after three days, an enemy within the hour of a raid, a dungeon master at the sign. Whole, damaged, a ruin, cleared. What lies inside goes into the storage of the owner.
- **With a settlement:** the price and the upkeep go into the treasury, the right for store fronts decides about razing, everything goes into the book of the town.
- **For another way,** such as a house of the tileset behind scaffolding, or building anywhere, write scripts with the user: `guide("study building")`.
- **With Gigaschatten:** a home there is free again when its owner stays away, so give a built one a long time. Its furniture is saved under the tag of the area: the same tag each time, and it is there again.
- **The trade needs all other crafts:** beams, nails, mortar, rope, glass, meals. With Gigaschatten they are recipes of its six crafts, and what comes of them counts at the site by its name. No seventh craft: the database keeps the rank of the builder.

## What goes wrong
With the settlements of `use_ready_part`:
- **Nobody can be sent out:** the waypoint `AU_OUT_` and the key of the town is missing. Make an area outside and say "the banished of Millbrook are sent out".
- **"STILL OPEN: no more house is left":** no door there leads into an empty house. Name the door, or make a house.
- **A changed script does nothing:** `au_town` and `au_town_if` both have to be compiled after a change of `au_town_inc` or one of the `au_build_` scripts.
- **The database is read only by the game.** To begin anew, delete `au_town.sqlite3` in the folder `database` of the server, and only after the user agrees: all citizens and all goods are gone then.

- **The chat is silent for somebody at a founding stone:** they were asked for a name. It ends when a name is said that can be taken, or when they go away from the stone.

With one of your own, or that of City of Winds:
- **A new town is bankrupt at once:** 0 gold counts as bankrupt in City of Winds, and its leader is out of office. Put gold in first.
- **Two towns with names of which one is in the other,** "Port" and "Port Royal": its search takes the first that fits. Search for the whole name.
- **A query within the loop of another** takes away its rows. Read all rows first, then act.
- **The leader takes everything out on the last day.** Write down who took how much, set a limit for each day.
- **One player with five characters votes five times.** Count the key of the game, not the character.
- **Someone is banished while they are inside.** The check comes only with the next area. Say so, or look when the banishment is spoken.

## Other ready parts
Homes, shops and storage that the user's own module brings along: `use_ready_part`, guide persistent. Shops of the game: `make_shop`.
