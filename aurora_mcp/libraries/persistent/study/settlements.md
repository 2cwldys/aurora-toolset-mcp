<!-- study: feature | 🏛️ | Settlements | Towns that players run: citizens who vote, a treasury, taxes from store fronts, goods for the winter, and who may not come in | settlements | flow_settlement.svg -->
# Settlements

A tavern, a smithy and forty houses are a village on the map. A **settlement** is more: somebody belongs to it, somebody leads it, the shops pay for it, and whoever burned down the granary may not come in any more. This page tells how such a system works, what to think of, and how to plan yours. It is the settlement part of the library for [persistent worlds](persistent.md).

> [!NOTE]
> **Thanks to those whose work this is about**
> - **Mithreas**, who wrote the settlement system of [City of Winds](https://github.com/Mithreas/CoW), and gave the consent to learn from it here. Thank you!
> - **Zunath** and all who made [Star Wars: Legends of the Old Republic](https://github.com/zunath/SWLOR_NWN) (MIT License), for its cities.
> - **Snafulator**, for [Persistent House Building](https://neverwintervault.org/project/nwn1/script/persistent-house-building).
>
> None of their files are in this project. It was learned by reading, nothing of it was run here, and none of them answers for this page. The whole credit is in [CREDITS_SETTLEMENTS.txt](../CREDITS_SETTLEMENTS.txt).

<div align="center">
<img src="../../../../docs/images/salt_village.webp" alt="A village by the water with houses, a landing stage and people on the square" width="90%">
</div>

*A village of this project. None of its houses pays taxes yet.*

## Say it like this

| You ask | What you get |
|---|---|
| *"How would a town work that players run?"* | The parts of it, and which to begin with |
| *"Can my town take taxes from the shops?"* | How a sale is split, and what your module brings along for it |
| *"How do elections work?"* | Who may stand, how long it lasts, and what stops one player from voting five times |
| *"Plan a settlement for Millbrook, we are 15 players"* | A plan in four steps that fits so many |
| *"Put a shop for players beside the well"* | That one is made at once, if your module has shops: see [Persistent worlds](persistent.md) |

**There is no sentence yet that makes a whole settlement.** Your agent knows how one works and helps you to plan it. What it can make today are the people, the shops and homes, conversations and single scripts.

## How it goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_settlement_tall.svg">
  <img src="../../../../docs/images/flow_settlement.svg" alt="Shops and homes pay taxes into the treasury. From it the town buys the goods that it lacks. If it still lacks something it decays, and less of each tax arrives. If nothing is missing, the decay is gone" width="100%">
</picture>

That circle is what keeps people busy. A town that nobody cares for doesn't stop. It gets poorer each year, until somebody brings wood.

## Who does what

| | In the game | What players talk about |
|---|---|---|
| **Citizens** | Pay once at the office and belong to this one town | "Will you join us?" |
| **Leaders** | Are chosen, set taxes, name helpers, banish, trade | "Who shall lead us?" |
| **Helpers** | Have single rights: only the taxes, only the trade | "Ask the treasurer" |
| **Shopkeepers** | Pay a part of each sale and something each month | "Taxes are lower in Bendir" |
| **Craftspeople** | Bring food, wood, cloth, metal and stone, for gold or as a gift | "They pay well for iron" |
| **The banished** | Are sent out at the gate, or come in disguise | "Was that really a nun?" |

## Store fronts

A store front is a shop that a player rents in the town: a chest or a stall, and a sign beside it.

**What Gigaschatten has:** shops for rent at a sign, up to 20 things, a price in percent of what they are worth. All of the gold goes to the owner. It has no settlements, so no town gets anything from it.

**What City of Winds adds:** the shop belongs to a town. Of a sale of 100 gold, at a tax of 10 % and with a share of 5 % for a faction:

| Goes to | Gold | |
|---|---|---|
| The town | 10 | Less what decay takes from it |
| The faction of the shop | 4 | 5 % of the 90 that are left, without the fraction |
| The owner | 86 | Into their account at the bank |

The buyer still pays 100. Besides that the shopkeeper pays each month of the game: a tenth of the tax rate, counted from the price of the shop. A shop of 50,000 gold costs 500 a month at 10 %. Better locks and traps cost more. Who is more than 1,000 gold short loses the shop, and it is free for the next one.

**What makes a street of shops live,** as we see it:
- Fewer shops than people who want one. Empty stalls look dead.
- All on the way that everybody takes, not behind the third door.
- A tax that the leaders can change. Then prices become a matter of politics.
- An end to a shop whose owner has gone. Gigaschatten does it by time, City of Winds by the monthly tax.

## Step by step

### 1. Count your players
Votes with four people are a quarrel. As a rule of thumb of ours:

| Players on a good evening | Take |
|---|---|
| Up to 10 | Taxes and a treasury. A dungeon master names the leader |
| 10 to 25 | Citizens, votes for one leader, banishment |
| More | Several towns, a council, rights for helpers, goods |
| Two towns with people in both | Trade and hostility between them |

### 2. Choose where it is kept
The database of the game itself is enough: scripts reach it with `SqlPrepareQueryCampaign`, and it needs no other program. City of Winds uses MySQL through NWNX, because several of its servers share one world. If you have one server, you don't need that.

### 3. Begin with taxes and a treasury
Give each town a name, a tax rate and an account. Write the town's name on its shops, their signs and the signs of its homes. A board on the square shows what is in the treasury. Everybody sees it grow, and wants to know who may spend it.

### 4. Then citizens and a leader
An office with a clerk. Let a vote last as long as somebody needs who only comes at the weekend. Thirty days of the game at two minutes for an hour are **one real day**. That is too short: count in real days, or make it longer.

### 5. Then goods
Five kinds are enough. Say what counts as what: berries are food, hides are cloth. Once a month of the game something is used up. Tell the citizens at once when something is missing, not at the end.

### 6. Write down what leaders do
Who took how much out of the treasury, who was banished by whom. This is what you will be asked most.

## Two ways to run a town

| | City of Winds | Legends of the Old Republic |
|---|---|---|
| Where towns come from | You build them into the module | Players found them with a city hall |
| Leaders | One or several, after a vote of 30 days of the game | One mayor. 14 real days to stand, 7 to vote, the next one 3 weeks later |
| Nobody votes, or two have the same number | Whoever stands gets in even without a vote. Between two with the same number it is chance | The mayor stays |
| A town dies when | It never does. It decays, and goes bankrupt | It has fewer than 5 citizens for more than 18 hours, or owes for 30 days. It goes at the next start |
| A town grows | No | 5 levels, with 5, 10, 15, 20 and 25 citizens, one level a week at most |
| Rights | Powers for ranks, and a letter that more than half of the council signs | 16 switches for each person, and for each whether they may pass it on |
| Costs | Goods once a year of the game | Money once a week |
| What it needs | NWNX, MySQL | NWNX, C#, Redis |

**What we would take from each:** the goods and the disguise from the first. From the second the switches for rights, the days of grace, and that the mayor stays if nobody votes.

## Houses that players build, and a trade for it

With *Persistent House Building* a player uses a permit in a marked field. A ghost of the house stands there for four seconds, then a building site. Four times wood, and the house has a door, an inside and a pin on the map. In a settlement it becomes more: the town decides where one may build, takes a fee, and needs walls and storehouses itself.

**A trade for builders that needs all others** fits Gigaschatten well. A recipe there takes up to five things, and other crafts may have made them:

| For a house | From |
|---|---|
| Beams | Carpentry |
| Nails, hinges, a lock | Forging |
| Curtains, rope | Tailoring |
| Paint for the door | Art or alchemy |
| Bread for the workers | Cooking |

Nobody can do all of it alone. **Begin with recipes in the crafts that are there.** A seventh craft of its own touches skills, points, conversations and tools as well.

If you take that package as it is, look at these first. We found them by reading version 0.2: with saving switched on the line that saves a new house names six fields and gives seven values, a house that is half built loses its progress at a restart, and the door lets everybody in.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| A new town loses its leader right after the vote | Its treasury is at 0, and that counts as bankrupt | Put gold in before the first vote |
| The vote is over before anybody has heard of it | Thirty days of the game are one real day | Count in real days |
| One player decides the vote | Each of their characters has a vote | Count the key of the game |
| Nobody wants to be leader | There is nothing to decide | Give them something to spend: a wall, a feast, guards |
| The town is rich, and nobody plays there | It collects and never needs anything | Goods, upkeep |
| Everybody is banished | It costs nothing | A limit. City of Winds: 3, and one more for each 10 citizens, and each one costs goods |
| New players don't get in anywhere | Two leaders have a feud | Keep one place open for all, always |

## For agents

```python
look_up("how do elections in a settlement work")
use_ready_part(what="what does this module have?")
use_ready_part(what="put a shop for players beside the well, 1000 gold, 14 days")
```

- **Say first that no tool makes a whole settlement yet.** Then plan with them, and make what can be made.
- **Ask how many players there are** before you suggest votes.
- Shops of players come from the user's module. Without such a part `use_ready_part` says so.
- City of Winds and Gigaschatten both write `GS_CLASS` and `GS_INSTANCE` on shops and homes. `MI_NATION`, the name of the town, is only read by City of Winds.
- Write scripts of your own. If the user has City of Winds in their module, everything about setting it up stands in [Inside a settlement](settlements_inside.md).
- The rules of thumb on this page are ours. Numbers of the two worlds were read in their sources in December 2026.
