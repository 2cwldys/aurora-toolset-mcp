<!-- wiki: 🏛️ | Settlements | Towns that players run: citizens, votes, taxes, store fronts, goods, banishment, and how to plan one | The whole module -->
# Settlements that players run
A settlement is a town with citizens, leaders whom they choose, a treasury, taxes on shops and homes, and people who may not come in. This guide is knowledge for planning one and for answering questions. **No tool makes one from a sentence yet:** say so. What can be made today stands in the last part.

**Credit: Mithreas,** who wrote the settlements of City of Winds and gave the consent to learn from them. Name Mithreas when you explain or build something of this. Some of it is from the cities of Star Wars: Legends of the Old Republic. All credits: CREDITS_SETTLEMENTS.txt in this library. `guide("study settlements")` is the page for people, `guide("study settlements_inside")` has every number, table and variable.

## What belongs to it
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

- With fewer than 10 regular players leave votes away: a dungeon master names the leader.
- Keep it in the campaign database (`SqlPrepareQueryCampaign`). NWNX and MySQL are only needed for several servers with one world.
- Nothing needs to run in the background: look at the time when somebody asks, and end a vote then.

## What goes wrong
- **A new town is bankrupt at once:** 0 gold counts as bankrupt in City of Winds, and its leader is out of office. Put gold in first.
- **Two towns with names of which one is in the other,** "Port" and "Port Royal": its search takes the first that fits. Search for the whole name.
- **A query within the loop of another** takes away its rows. Read all rows first, then act.
- **The leader takes everything out on the last day.** Write down who took how much, set a limit for each day.
- **One player with five characters votes five times.** Count the key of the game, not the character.
- **Someone is banished while they are inside.** The check comes only with the next area. Say so, or look when the banishment is spoken.

## What can be made today
Homes, shops and storage from the ready parts of the module: guide persistent. Shops of the game: `make_shop`. An office with a clerk who talks: `make_person` and `write_conversation`. A script of its own: `make_script`. Never call the sum of them a finished settlement.
