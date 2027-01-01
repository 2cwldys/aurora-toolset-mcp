<!-- study: feature | 🏛️ | Settlements | Towns that players run: citizens who vote, a treasury, taxes from store fronts, goods for the winter, and who may not come in | towns | flow_settlement.svg -->
# Settlements

A tavern, a smithy and forty houses are a village on the map. A **settlement** is more: somebody belongs to it, somebody leads it, the shops pay for it, and whoever burned down the granary may not come in any more. One sentence makes one in your module. This page tells what to say, how such a town works, and what to think of. It is the settlement part of the library for [persistent worlds](persistent.md).

> [!NOTE]
> **Thanks to those whose work this is about**
> - **Mithreas**, who wrote the settlement system of [City of Winds](https://github.com/Mithreas/CoW), and gave the consent to learn from it here. Thank you!
> - **Zunath** and all who made [Star Wars: Legends of the Old Republic](https://github.com/zunath/SWLOR_NWN) (MIT License), for its cities.
> - **Snafulator**, for [Persistent House Building](https://neverwintervault.org/project/nwn1/script/persistent-house-building).
>
> None of their files are in this project. The scripts that your agent puts into your module are written anew: the ideas are learned, the code is our own. None of those named here answers for it. The whole credit is in [CREDITS_SETTLEMENTS.txt](../CREDITS_SETTLEMENTS.txt).

<div align="center">
<img src="../../../../docs/images/salt_village.webp" alt="A village by the water with houses, a landing stage and people on the square" width="90%">
</div>

*A village of this project. One sentence, and it has a mayor.*

## Say it like this

| You ask | What you get |
|---|---|
| *"Let's set up a persistent world with a quest giver, and a starting settlement"* | Both: the quest, and a town with a clerk, a notice board, two store fronts, a storage and a bank |
| *"Millbrook becomes a settlement: a mayor, 10 % tax, three store fronts for 40 gold a week"* | The same, with your numbers |
| *"The tax is 15 %, and a council of three leads it"* | Only that is changed. All else stays |
| *"Two more store fronts, a market for goods, and no banishment any more"* | More, and less |
| *"The door of the mill is a home for rent for 100 gold a week"* | A door that opens only for whoever lives there, and for their guests |
| *"How is it?"* | What the town has now |
| *"Take the settlement off"* | A place like any other again |
| *"Players can found their own towns here: a charter for 5000 gold, at least four founders, three places for a town"* | Three founding stones in the open country. The rest is done by your players |

What you didn't say, such as how long a vote lasts, your agent tells you. A sentence changes it.

The scripts were played in tests, with several players, votes, sales, war and a restart.

## What your players find

| Where | What they do there |
|---|---|
| **The clerk** | Become a citizen, vote, stand for office, give to the town, read what is new. Leaders also set the tax, pay out gold, banish, and choose helpers |
| **A store front** | Rent it by the week, click on things in the bag to sell them, set the price. Others buy, even while the owner is away |
| **A home** | A sign to rent it, a door that knows who may come in |
| **The storage** | Up to 40 things and gold, for each character alone. It is the same in every settlement |
| **The notice board** | Who leads the town, what is in the treasury, what was decided |
| **The market** | Sell food, wood, cloth, metal and stone to the town, or buy them |

Days and weeks here are **real** ones. Who doesn't pay the rent loses the store front or home, and what lay there waits in the storage. All of it is kept in the database of the game itself, so nothing else has to be installed.

## Towns that your players found

<div align="center">
<img src="../../../../docs/images/town_founded.webp" alt="A clearing in a forest. A notice board, a storage chest and two empty store fronts of cloth stand around a gray founding stone" width="80%">
</div>

You build the first town, and the second one comes from the people who quarreled in it. For that your agent puts **founding stones** into areas that are still empty.

1. Somebody clicks on a stone and says the name of the town in the chat. Nobody else hears it.
2. The others sign the charter at the stone. Each player counts once, and whoever belongs to another town has to leave it first.
3. Together they pay the price. If a week goes by without a town, everybody gets their gold back.
4. The last click founds it. The stone is now the office, a storage, a notice board and the store fronts stand around it, and everybody on the server reads the name.

From then on it is a settlement like the one that you built: citizens, votes, taxes, goods, trade and war with the others. Whoever began it leads it until the first vote. It is there after a restart.

**And it can fall.** A town pays an upkeep each week and has to keep some of its citizens. If it can't, its people are warned, and after two weeks it is gone. What they had in storage, store fronts and houses is kept for them. The stone tells who stood here before, and waits for the next ones.

| Say | If you want |
|---|---|
| *"At least two founders, and the charter is free"* | Many small towns on a small server |
| *"Two small plots where players can build houses in towns that players found"* | Streets that grow by themselves |
| *"It falls with fewer than five citizens, after 30 days"* | Only towns that are lived in |
| *"Towns never fall"* | No fear of the holidays |
| *"One place more, in Green Valley"* | Room for the next quarrel |

Each place takes an area of its own. Make a few valleys more than you need: a place that nobody wants is part of the choice, too.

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

**In yours,** made here, a sale of 100 gold at 10 % gives the town 10 and the owner 90. The rent goes to the town, too.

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
The database of the game itself is enough, and that is what your settlement uses. City of Winds uses MySQL through NWNX, because several of its servers share one world.

### 3. Begin with taxes and a treasury
Say the tax and the store fronts first. A board on the square shows what is in the treasury. Everybody sees it grow, and wants to know who may spend it.

### 4. Then citizens and a leader
The clerk is there already. Let a vote last as long as somebody needs who only comes at the weekend. Thirty days of the game at two minutes for an hour are **one real day**. That is too short, so yours counts in real days.

### 5. Then goods
Five kinds are enough. Say "a market for goods". Berries count as food and hides as cloth. Each real week something is used up, and the board tells what was missing.

### 6. Write down what leaders do
Who took how much out of the treasury, who was banished by whom. This is what you will be asked most. In yours it stands on the board and with the clerk.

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

**What yours has from each:** the goods, the council that signs and the disguise from the first. From the second the switches for rights, that the mayor stays if nobody votes, and that players found towns which can fall.

## Houses that players build, and a trade for it

**A sentence makes these, too:** *"six plots by the river where players can build houses, 500 gold each"*. Players buy a plot, bring material, work on it, and the house is still there after a restart. A trade for builders needs all other crafts, so everybody in town has something to bring. The town sells the plots, and you decide whether it can have a house torn down, or enemies can raid it.

**[Houses that players build](building.md)** tells all of it, with the houses that the game brings along and what a cottage costs.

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
use_ready_part(what="Millbrook becomes a settlement: a mayor, 10 % tax, two store fronts")
use_ready_part(what="the tax is 15 % and a council of three leads it")
use_ready_part(what="players can found their own towns here: a charter for 5000 gold, at least four founders, three places for a town")
use_ready_part(what="how is it?")
```

- **The village comes first,** then `use_ready_part` in the user's own words. It wants an area outside for the banished, and empty houses for homes.
- **Tell the user what is NOT DONE or STILL OPEN,** and the numbers that nobody said.
- **Ask how many players there are** before you suggest votes.
- **Places for towns want empty areas under the open sky,** one each. Make them first. Put nothing around the stone that players need: what belongs to the town rises there.
- What it sets are variables of the module that begin with `AU_TOWN`. They stand at the top of `au_town_inc.nss`. What stood at the events before still runs first.
- Shops of players that the user's module brings along: `use_ready_part`.
- City of Winds and Gigaschatten both write `GS_CLASS` and `GS_INSTANCE` on shops and homes. `MI_NATION`, the name of the town, is only read by City of Winds.
- If the user has City of Winds in their module, everything about setting it up stands in [Inside a settlement](settlements_inside.md).
- The rules of thumb on this page are ours. Numbers of the two worlds were read in their sources in December 2026.
