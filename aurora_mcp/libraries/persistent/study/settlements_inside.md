<!-- study: feature | 📜 | Inside a settlement | Every rule, number, table and variable of the settlements in City of Winds: the office, the market, rights, taxes and the yearly goods | none | flow_settlement_vote.svg -->
# Inside a settlement

This page goes through the settlements of [City of Winds](https://github.com/Mithreas/CoW) by Mithreas, part by part, with the numbers. For what a settlement is and how to plan one, begin with [Settlements](settlements.md).

> [!NOTE]
> **Credit: Mithreas** wrote this settlement system, and gave the consent to learn from it for this project. Thank you! The whole credit is in [CREDITS_SETTLEMENTS.txt](../CREDITS_SETTLEMENTS.txt).

It was read in the sources of July 2025, in December 2026. **Nothing of it was run here.** Names of scripts, tables and variables stand here so that you find them in your own copy. The code itself is not in this project.

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_settlement_vote_tall.svg">
  <img src="../../../../docs/images/flow_settlement_vote.svg" alt="A citizen calls a challenge. For thirty days of the game each citizen has a vote. The next who asks after that ends the vote, and whoever has the most votes is in office for a year" width="100%">
</picture>

## Say it like this

| You ask | What you get |
|---|---|
| *"What does the clerk of a settlement offer?"* | All choices of the office, and who sees which |
| *"Which variables does a settlement need in the module?"* | The list for areas, people, shops, signs and chests |
| *"How much does a banished player cost?"* | 5,000 gold worth of each of the five goods, each year of the game |
| *"What stands in micz_nations?"* | Each field of that table |

## Which script does what

| Script | For |
|---|---|
| `inc_citizen` | All rules: citizens, votes, taxes, banishment, trade, goods, bankruptcy |
| `zdlg_registrar_i` | The office. `zdlg_reg_default` only adds what the clerk says, so that each town can have a clerk with a tongue of their own |
| `zdlg_tradeczar` | The market: gifts, buying, selling, prices, the extended warehouse |
| `inc_factions`, `inc_facranks` | Rights, ranks and pay |
| `inc_quarter`, `zz_co_shtrade` | Monthly tax of homes and shops, tax on a sale |
| `mi_initnation` | Writes a settlement into the database at the first start |
| `a_enter` | Looks who comes into an area, and sends the banished out |
| `m_heartbeat` | Notices a new month and a new year |
| `ck_iscitizen`, `ck_areanation`, `ck_isleader`, `ck_isexiled` | For conversations: may this one see this line? |
| `zz_md_exlboard` | A board with the names of the banished |

Conversations are made while they run, with Z-Dialog, and not in the toolset.

## Step by step

Setting it up in a module that has these scripts:

### 1. The database
NWNX with MySQL. The tables stand in `utils/schema_mysql.sql` of the repository.

### 2. The settlement itself
A placeable with the script `mi_initnation` at its heartbeat and three variables. It runs once and takes itself away.

| Variable | Type | What |
|---|---|---|
| `MI_NATION` | text | The name of the settlement |
| `MI_NATION_LEADER` | text | What its leaders are called, such as Councilor |
| `MI_NATION_NUM_LEADERS` | number | How many there are |

### 3. The rest

| What | Needs |
|---|---|
| Each area of the settlement | `MI_NATION`. With `MI_CZ_NO_BANISHMENT` = 1 nobody is sent out of this one |
| The clerk | Conversation `zdlg_converse`, `dialog` = the script of the office, `MI_NATION` |
| The merchant for goods | Conversation `zdlg_converse`, `dialog` = `zdlg_tradeczar`, `MI_NATION` |
| Their chest | The tag `MI_CZ_CHEST_` and the name in capitals. Whatever players give lies in there |
| Way out for the banished | A waypoint `GS_TARGET_` and the name in capitals, in an area that is not of this settlement |
| Signs of homes | `MI_NATION` |
| Shops | `MI_NATION` on the shop and on its sign |
| What counts as goods | Five chests in the inventory area: `MI_RESOURCE_FOOD`, `_WOOD`, `_CLOTH`, `_METAL`, `_STONE`, each with samples |

### 4. The yearly list
The towns that need goods each year are named one by one in `miCZDoAnnualTrade`, for each server. **Your own town isn't in it until you write it there.**

### 5. Money
Put gold into the account of the settlement before anybody is chosen. It begins with 0, and that counts as bankrupt.

## Citizens and the office

- **To become one** costs 10,000 gold, which goes to the settlement. One belongs to one town only. Who leads a town can't join another.
- **To leave** is free. Whoever joins a town for the second time waits a year of the game before they may vote or stand.
- **How many there are** counts keys of the game, not characters, and only those who were there within 37 real days.

What the clerk offers:

| Who | Choices |
|---|---|
| A stranger | Become a citizen |
| A citizen | Call a challenge, or put one's name down for the next one. During it: vote, or stand. Leave the town |
| Who stands | Withdraw. How it goes is only told at the end |
| A leader | Personnel, bank, taxes, neighbors, banishment, resign. In a council also: a letter |
| Who has a right for it | The same single points |
| The leader of the protecting town | Banishment, and to set the town free |
| Whoever leads the faction of a leader | Put another member of the faction in their place |
| The banished | Nothing |

## Votes

- **When:** a post is empty, or a leader has had theirs for a year of the game.
- **How long:** 30 days of the game. The next one who asks after that ends it, so nothing runs in the background. "Asks" is also a citizen who comes into the game.
- **Who may stand:** a citizen who represents a faction. Those who put their name down before are in as well.
- **Votes** can't be taken back, though the description of the library says they can. Nobody can vote for a character of their own key, and each key once for each who stands.
- **Nobles** of the inside kind count double in towns with 50 citizens and more.
- **The result:** the most votes take the posts. Nobody needs a smallest number. Who gets in is no longer banished.

## Rights

A settlement has a faction of its own with ranks. Each right can be given to all, to a rank or to one person.

| Right | Allows |
|---|---|
| Exile, remove exile | To banish, and to take it back |
| List exiles, list citizens | To see them |
| Revoke housing, revoke shop | To take away a home or a shop |
| Modify taxes | The tax rate, up to 99 % |
| Modify prices for resources | The market |
| Manage foreign trade | To open and close trade |
| Start and cease war | Hostility |
| Revoke citizens | Switched off now |

- **In a council** one alone can't act, unless they have the right. They ask the clerk for a letter, and more than half of the leaders sign it. It is used up with one deed.
- **Nobody can banish** a leader, a noble, or who leads the faction of a leader. The leader of a protecting town can banish leaders.
- **Pay:** once a month each member and rank gets what is set for them, from the treasury. Dues go the other way.

## Money and taxes

| What | How much |
|---|---|
| Tax rate without anybody's doing | 10 % |
| On a sale | The rate, from what the owner gets |
| Each month for a home or shop | The rate × 0.1 × its price. Then the rate × 50 for each point of a better lock, × 100 for each point that a trap is harder to disarm, × 500 for each step of what it does |
| Nobles | 5 % of each tax, each of them |
| Decay | So many percent of each tax are lost |

- The monthly tax is taken when somebody comes into the area or uses the sign. Nobody comes, nobody pays. When somebody does, it is one month's tax, however many have gone by.
- **Bankrupt** at 0 or less: all leaders are out, all banishments end, all citizens are told. This is only looked at when a citizen comes into the game or speaks to the clerk.
- The description says that taxes are doubled and no pay goes out while the treasury is empty. We found no doubling in the code.

## Banishment

- **At most** 3, and one more for each 10 citizens. In the largest city one more for each 20.
- **Costs** 5,000 gold worth of each of the five goods, for each of them, each year.
- **At the border:** whoever is banished, or belongs to a hostile town, is sent back where they came from, else to the way out.
- **In disguise:** the better of Perform and Bluff, and a throw of a twenty-sided die, have to make 40. Below a 6 it always fails.
- It is looked at when somebody comes into an area, not while they are in it.

## The goods

| | |
|---|---|
| Five kinds | Food, wood, cloth, metal, stone, counted by what they are worth in gold |
| Used up each year | 5,000 of each for each one banished. 1,000 of each if the town has the extended warehouse |
| For citizens | Nothing. The description says 1,000 for each, but that line is switched off |
| First | From the stores |
| Then | From towns that trade with this one, the cheapest first |
| Then | From outside, if there is a contract: at 133 % by ship, at 166 % with pirates. A contract costs 5,000 |
| Still missing | 1 % more decay for each kind, up to 99 % |
| Nothing missing | The decay is gone at once, all of it |

The person who sells contracts, `zdlg_dockmaster`, is named in the description. Their script isn't in the repository, so there a town gets nothing from outside.

**Neighbors:** *trade* means that the other town may buy here. For both ways both have to open it. *Hostility* keeps the citizens of the other one out. A *vassal* gives its rights to the leaders of the other town.

## The market

<div align="center">
<img src="../../../../docs/images/shop_smithy.webp" alt="A smithy with an anvil, tools on the wall and goods laid out for sale" width="80%">
</div>

*A smithy of this project. In a settlement its iron could go into the stores of the town.*

- **A new town** buys at 50 % of what a thing is worth and sells at 150 %. Leaders set both, up to 999 %.
- **To give or sell** something one puts it into the chest and speaks to the merchant. The town only buys while 10,000 gold stay in its treasury.
- **Spoiled food:** what is poisoned makes the stores smaller by its worth.
- **To buy** from the stores: up to 1,000 worth at once, as one heavy bundle. Citizens and those of towns with trade can.
- **The extended warehouse** keeps about 50 kinds of things as what they are: ore, gems, hides, wood, herbs, healing. Up to 50 or 100 of most, up to 1,000 of meals. It begins when more than 2,000 of each good are in the stores, and more than what a year needs.
- **It has ten prices for each thing:** for all, citizens, classes, races, people of towns with trade, and mixtures of these. A class counts from its seventh level. Each gets the best price that fits them.
- On top of what one buys there come the tax of the town and 20 %. Nobody gets these. Who has the right to set prices takes things out for nothing.

## The tables

<details>
<summary><b>All tables of the settlements</b></summary>

| Table | Fields | For |
|---|---|---|
| `micz_nations` | `id`, `name`, `master`, `bank`, `food`, `wood`, `cloth`, `metal`, `stone`, `decay`, `election_start`, a price to buy and one to sell for each good, `contract`, `tax`, `race`, `class`, `services`, `noble_timestamp`, `noble_remove` | One row for each settlement. `master` is the town that protects it. `services` holds 1 with an extended warehouse |
| `micz_positions` | `rank_id`, `row_key`, `nation`, `salary`, `master_rank`, `master_holder`, `holders` | Posts. The one without `master_rank` is that of the leaders |
| `micz_rank` | `rank_id`, `holder_id`, `pc_id`, `granted`, `fac_id` | Who has a post, since when, for which faction |
| `micz_votes` | `nation`, `candidate`, `votes`, `fac_id` | Who stands. `votes` is one text: the number, then all who voted |
| `mdcz_cand`, `mdcz_registration` | `nation`, `candidate`, `fac_id` | Who stands the next time |
| `micz_banish` | `nation`, `pc_id` | The banished |
| `micz_war` | `nation_agg`, `nation_def` | Who is hostile to whom |
| `micz_trade` | `nation_sell`, `nation_buy` | Who sells to whom |
| `mdcz_wh` | `nation`, `resref`, `QTY`, ten prices to buy, ten to sell | The extended warehouse. -1: no price |
| `md_fa_factions`, `md_fa_ranks`, `md_fa_members` | `powers1`, `powers2`, `pay` and more | Rights and pay. The rights of settlements lie in `powers2` |
| `gs_quarter` | `row_key`, `owner`, `sale_price`, `last_tax`, `faction_id`, `faction_tax` and more | Homes and shops |
| `gs_pc_data` | `nation`, `bank` and more | Which town a character belongs to |

</details>

An account is called `N` and the number of the settlement, `F` and the number of the faction, or only the number of the character.

## When it goes wrong

Found by reading. Look at them before you build on this code:

| What you see | Why | What helps |
|---|---|---|
| Your own town never uses up goods | The towns are named in the code | Write yours into `miCZDoAnnualTrade` |
| A town sells the last of its stores | In the market the need of the year is compared (`==`) where it should be taken over (`=`). It stays 0 | One equals sign in those five lines |
| The letter of a council is out of date at once | It shall hold a month, but a month is only added in the twelfth | Add one to the month in all others, too, in `m_activate` |
| A contract with a ship is still there after a restart | At the end of the year it is taken away by the names of the towns, but the table asks for their numbers | Ask for `name`, not for `id` |
| A town without money counts as supplied | It is reckoned as if it had bought all, though its gold was only enough for a part | Take off what was really bought |
| "Port" gets the taxes of "Port Royal" | A town is looked for with a part of its name | Names of which none is in another |
| A new town loses its leaders | It has 0 gold | Gold first |
| Nobody gets their pay | The monthly pay only runs on the server that is named in `DoMonthlySalary` | Name your own server there |

## For agents

```python
look_up("which variables does a settlement of City of Winds need")
look_up("extended warehouse of a settlement")
```

- **The code isn't here.** Who wants it takes it from Mithreas's repository. It has no license file: Mithreas has allowed to learn from it for this project. For using it on a server the user asks Mithreas.
- Say that these numbers are those of July 2025, and that a server may have changed them.
- What stands under "When it goes wrong" was read, not seen in the game. Say so.
- `inc_citizen` alone doesn't run: it needs finance, time, factions, homes, Z-Dialog, NWNX and MySQL. For Gigaschatten, plan something smaller: guide `settlements`.
