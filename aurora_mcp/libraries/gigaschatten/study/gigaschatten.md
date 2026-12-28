<!-- study: feature | 🌒 | Gigaschatten | The ready persistent world, made by Gigaschatten: what its parts do, how they are set up, and what to think of | gigaschatten | ready_craft.webp -->
# Gigaschatten

Gigaschatten is a module full of tools for persistent worlds: homes, shops of players, crafts, gods, a court, an arena and much more. If you build your server on it, your agent knows its parts and sets them up: *"put a storage chest beside the innkeeper"*, *"the door of the mill becomes a home for rent"*.

> [!NOTE]
> **Thanks to those whose work this is about**
> - **Gigaschatten**, the original creator of the module and of all its tools, which taught this project about persistent worlds.
> - **Mithreas**, who added to its scripts and mended them.
> - **Arelith**, the persistent world that has shown for many years what a world with such tools can be.
>
> Nothing of the module is in this project: no script, no blueprint and no text. The library reads the one that you have yourself, and you get it [on the Neverwinter Vault](https://neverwintervault.org/project/nwn1/script/gigaschattens-pw-engine-v4-arelith-edition). None of the three had a part in it or answers for it.

<div align="center">
<img src="../../../../docs/images/ready_craft.webp" alt="The preview of a smithy: behind the anvil a workstation with a bottle and an open book, and a chest beside it, both set up with a sentence" width="100%">
</div>

*A made-up module with looks of the game, not Gigaschatten's own.*

## Say it like this

| For | You say |
|---|---|
| A home | "The door of the mill becomes a home for rent, 500 gold, 7 days" |
| A shop | "Put a shop for players beside the well, 1000 gold, 14 days" |
| Storage | "Put a storage chest beside the innkeeper" |
| Ore, bushes, clay | "An ore vein beside the pond that gives iron ore, 40 %" |
| A place to craft | "Put a workstation for forging beside the smith" |
| Coming back to life | "Put a tombstone beside the temple" |
| The weather of an area | "Put an ambience for a forest in the Old Wood" |
| Portals | "Put a planar portal beside the temple" |
| A board for letters | "Put a message board called "Harbor News" beside the inn" |
| Water to drink | "Put a well in the village" |

> [!TIP]
> **[Inside Gigaschatten](gigaschatten_systems.md)** goes through all systems one by one: homes, death, gods, the server and its database, languages and emotes, subraces, magic, monsters, court, arena, crafts, the tools of a dungeon master and more, with their numbers and what breaks them.

Everything on the page [Persistent worlds](../../persistent/study/persistent.md) holds here, too: the time, several at once, places, and saying it once more.

## How it goes

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_giga_tall.svg">
  <img src="../../../../docs/images/flow_giga.svg" alt="Open a copy of the module, make a new area with a tag of its own, make it ready with the scripts it needs, and set the ready parts up in it. Then the next area" width="100%">
</picture>

## Step by step

1. **Get the module:** [Gigaschatten's PW engine V4 - Arelith edition](https://neverwintervault.org/project/nwn1/script/gigaschattens-pw-engine-v4-arelith-edition) on the Neverwinter Vault, by Gigaschatten and Mithreas. Unpack the file that ends in `.gz`.
2. **Open a copy of it** and build in it. Its scripts need each other, and some of its areas are only for the server.
3. **Ask** *"what does this module have?"*.
4. **Make a new area:** *"a village called Millbrook"*. Each area needs a tag of its own, for things are saved under it.
5. **Make it ready:** *"make the area Millbrook ready"*. It gets the two scripts that every area there has.
6. **Set up what you want in it,** one sentence for each part.
7. **At the end:** *"look over what is set up"*.

<details>
<summary><b>Good to know about its parts</b></summary>

- **Leave as they are:** the areas for the server, the dead, the inventory, the recipes and the dungeon masters, and the scripts at the events of the module.
- **Treasure** is copied from containers in the area for the inventory. What isn't in there comes in no chest.
- **Ore, gems and wood** are hit with a weapon, one throw of the dice for each 25 damage. **Clay and bushes** are opened, with five throws at once.
- **A home** has a key. Its time counts anew whenever the owner opens the door, so it is free again when they have stayed away that long. Those are real days.
- **Portals:** one in each area. Players use each once, and then it is in their list, under the name of its area.
- **Encounters and bosses** are set by a dungeon master in the game, for each area, and are saved.
- **Recipes** are made in the game, in the area for them.
- **Players speak 14 languages** with a sign before their words, such as `-el` for Elven. [How it goes, and who speaks what](gigaschatten_systems.md#languages-emotes-and-what-players-say).
- **Quests** lie in its scripts, but aren't finished. Let your agent make yours: *"make a quest"*.
- **The arena** needs an entry, an exit, a board and four waypoints. All are blueprints of the module, but its demo areas have no arena.

</details>

Its parts were set up on paper in the real module: homes, shops, chests, ore, crafts, portals, a tombstone and more. **In the toolset and in the running game nobody has seen it yet.**

## When it goes wrong

| What happens | What helps |
|---|---|
| "have the same tag" | Two areas are one for its scripts. Give the new one a tag of its own |
| "The module runs nothing at ..." | You began with an empty module. Begin with a copy of Gigaschatten's, its systems need these events |
| A treasure chest stays empty | Its tag says from which container it takes things. That one is empty, or has no thing of that worth |
| "is in nobody's list" | A portal was placed as it is, so no player can go there. Take it away, and say *"put a planar portal"* there |
| "leads nowhere" | A passage without a goal: *"... that leads to the well in Millbrook"* |
| Your agent doesn't know that the module is one of Gigaschatten's | The sources of its scripts were taken out. What each part is for can't be read then either |
| You have a file that ends in `.gz` | Unpack it first. It is not opened by itself |

## For agents

```python
use_ready_part(what="what does this module have?")
new_area(name="Millbrook", tileset="Rural", rooms="a village with three houses and a well")
use_ready_part(what="make the area Millbrook ready")
use_ready_part(what="put a storage chest beside the well in Millbrook")
use_ready_part(what="look over what is set up")
```

- The library knows the module by the comments in its scripts, also under another name. Then the first answer names Gigaschatten.
- **One sentence for each part,** in the user's own words. Read them each "Mind" and "STILL OPEN".
- **Don't change tags** of what the module brought along: its scripts look for them.
- Taking a system out of it into another module isn't possible with this tool. Say so.
- The guides `gigaschatten`, `inside_giga` and `persistent` have the rest.
