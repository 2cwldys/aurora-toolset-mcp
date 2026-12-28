<!-- study: feature | 🌬️ | City of Winds, a whole world to learn from | What a persistent world of many years does, system by system, and which of it fits your server | cow | flow_claim.svg -->
# City of Winds, a whole world to learn from

Some servers have run for ten years and longer. What their makers found out in that time stands in no manual: how dear a house has to be, why nobody uses the market, what keeps people playing once they are strong. One of these worlds lies open. **City of Winds,** also called Anemoi, by Mithreas is there with all its scripts, its crafts and its own wiki. This part of the library for [persistent worlds](persistent.md) explains what is in it, so that you can take the idea that your server needs.

> [!NOTE]
> **Credit: Mithreas** and all who worked on [City of Winds](https://github.com/Mithreas/CoW). Mithreas gave the consent to learn from the whole of it, and has nothing against it when others build on it. Thank you! Much in it was begun by others, above all by Gigaschatten, and its crafts stand on Craftable Natural Resources by David Bobeck. All names are in [CREDITS_CITY_OF_WINDS.txt](../CREDITS_CITY_OF_WINDS.txt). None of their files are in this project.

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_claim_tall.svg">
  <img src="../../../../docs/images/flow_claim.svg" alt="A side claims a mine and posts guards there. Every minute ore comes into its chest, its smiths make weapons of it, and the other side comes to take the mine" width="100%">
</picture>

*What makes that world go round: one thing leads to the next, and other players are in each step.*

## The pages

| Page | What is in it |
|---|---|
| [Crafting](cow_crafting.md) | From the ore in the rock to the sword: chances, levels, tools, improving a thing |
| [What keeps a world alive](cow_alive.md) | Land that is claimed, guards for hire, fines and prison, hunger, tasks, people who answer, travel |
| [Worldbuilding by players](cow_players.md) | Homes, furniture, shops, books, notices and factions of their own: what players may add, and where it ends |
| [Settlements](settlements.md) and [Inside a settlement](settlements_inside.md) | Towns that players run |
| [Houses that players build](building.md) | A plot, a building site, and a trade for builders |

<div align="center">
<img src="../../../../docs/images/areas_village.webp" alt="A village with houses, a road and trees, seen from above" width="90%">
</div>

*A village is made with one sentence. These pages are about what happens in it afterwards.*

## Say it like this

| You say | What you get |
|---|---|
| *"How does City of Winds do crafting?"* | How it works, with the numbers, and what of it fits you |
| *"I want players to fight over a mine"* | A plan: who may claim it, who guards it, what it gives |
| *"Millbrook becomes a settlement: a mayor, 10 % tax"* | Made from that sentence |
| *"Six plots by the river where players can build houses"* | Made from that sentence |
| *"What should a small server take from it?"* | The short list below, for your number of players |

## What fits which server

| Players at the same time | Begin with | Leave for later |
|---|---|---|
| **Up to 5** | One craft with ten recipes, homes for rent, a board for notices | Elections, land that is claimed: nobody is there to take it |
| **5 to 20** | A settlement, three crafts that need each other, tasks once a day | Prices that follow the market |
| **More than 20** | Two sides and a mine between them, factions of the players, plots | Nothing. But one after the other |

## Step by step

1. **Write down what players shall do on an evening** when no dungeon master is there. One sentence.
2. **Take the one system that serves it,** and no other.
3. **Let it run for two weeks,** and look at what people really do.
4. **Then the next one,** and let it need the first: the smith needs the mine, the mine needs guards, the guards cost gold.
5. **Write each rule where players can read it.** City of Winds has a page in its wiki for each system.

## What its makers do again and again

- **Every system touches another.** Crafting raises the standing with one's own side, a claimed mine fills the chest of the crafters, a theft raises a fine. A system by itself is used for a week.
- **Time is what is short, not material.** Mithreas writes that on purpose there is no way to make twenty at once.
- **Numbers of the body as it was born.** Craft and lock ask for the ability without spells and rings. Otherwise everybody drinks a potion first.
- **What is heavy runs seldom.** The notices once a minute, hunger once an hour of the game, the taxes once a month.
- **All that players write is kept with a name.** Even an anonymous letter: the dungeon masters can look it up.
- **Death in the story counts, death in the wilderness hardly.** So people explore, and think before they draw a sword in the town.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| Twenty systems, and nobody uses them | All of them came at the same time | One, then two weeks, then the next |
| The files don't work in another module | They need NWNX, MySQL, its own items and areas, and each other | Take the idea, not the files. For most of it the database of the game is enough |
| Players of the same time never meet | The world is too large for them | Fewer areas, one town, one tavern |
| The server stutters every six seconds | Everything hangs on one heartbeat | Count: each minute, each hour, each day. Spread the players over several seconds |

## For agents

```python
guide("cow")
guide("study cow_crafting")
guide("study cow_alive")
guide("study cow_players")
use_ready_part(what="Millbrook becomes a settlement: a mayor, 10 % tax, six plots where players can build houses")
```

- **Name Mithreas** when you explain or build something of this, and David Bobeck for the crafts.
- **Ask first how many play at the same time.** It decides more than any wish.
- **Recommend one system,** with the reason, and say what comes after it.
- **If somebody brings the files themselves:** `use_ready_part("what does this module have?")` reads their scripts. The tables are in `utils/schema_mysql.sql` of the repository. A backup of a database or of characters doesn't belong into anybody else's module: leave it closed.
- Read in the sources of July 2025, in December 2026.
