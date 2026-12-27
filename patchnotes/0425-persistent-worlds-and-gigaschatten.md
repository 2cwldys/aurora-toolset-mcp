# Update 425: Persistent worlds, and Gigaschatten

2026-12-27 · follows [update 424](0424-your-own-picture-or-a-painted-one-as-the-floor-the.md)

<!-- together: the one library holds what the other knows about one module -->

## What changed

- **Your module brings along homes for rent, or chests that keep what is in them? Say what shall be made of them.** *"The door of the mill becomes a home for rent, 500 gold, 7 days."* The new tool `use_ready_part` reads from the scripts of your module what each part is for. It sets the numbers, the lock and the tag, and puts the sign beside the door.
- **Ask what is there:** *"what does this module have?"*, *"how do I make a home that players can rent?"*.
- **Chests, ore, workstations, portals, passages and settings for an area,** each from one sentence. *"Make the area Old Crypt ready"* gives it the scripts that your other areas have.
- **Look over what is set up.** It finds a home without its sign, a way that leads nowhere, an item that doesn't exist, and two chests with one tag, which would hold the same things. `review_area` says it, too.
- **Gigaschatten is known by itself.** For a module that is built with it, the answers also say what to think of with each part, in our own words.
- **The wiki explains Gigaschatten system by system:** homes, death, gods, court, arena, crafts, portals and more, with their numbers, what is saved under what, and what breaks it. All of it was read from the scripts of the module.

## What it does for you

What your world can do already lies in its scripts. You say what a door, a chest or an area shall be, and the right numbers, tags and signs are set, as its author meant it.

## Thanks

To **Gigaschatten**, the original creator of the module and of all its tools, to **Mithreas**, who added to its scripts and mended them, and to **Arelith**, the persistent world that has shown for many years what a world with such tools can be. Nothing of the module is in this project, and none of the three had a part in it. You get it on the Neverwinter Vault: [Gigaschatten's PW engine V4 - Arelith edition](https://neverwintervault.org/project/nwn1/script/gigaschattens-pw-engine-v4-arelith-edition).

## Good to know

- **Nobody has seen it in the toolset or in the running game yet.** It was tried on paper, with a made-up module and with the real one of Gigaschatten. Rent a home once as a player before others do.
- *"7 days"* are what the scripts of a part count: real days for the rent in Gigaschatten, days of the game elsewhere. The answer says which.
- A portal in Gigaschatten is put down by its part for the start of the server. Only then can players choose it.
- A file that ends in `.gz` has to be unpacked first, and a system can't be taken out of one module into another.
- **For people who write libraries:** a library that knows one module well hangs a `Kit` into `readyparts.KITS`, as `gigaschatten` does.
- **Local agents** use the same tool, `use_ready_part`, and the guides "persistent" and "gigaschatten".
- **Pitfalls** ten new entries in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [Persistent worlds](../aurora_mcp/libraries/persistent/study/persistent.md), [Gigaschatten](../aurora_mcp/libraries/gigaschatten/study/gigaschatten.md) and [Inside Gigaschatten](../aurora_mcp/libraries/gigaschatten/study/gigaschatten_systems.md)

## Commits in it

- Persistent worlds: homes, chests and more from the ready parts of your own module, and Gigaschatten's are known by name
- Inside Gigaschatten: each of its systems explained, and rent, portals and boards are set up as its scripts want them
- Gigaschatten: the pages, the guide and the credits link to the module on the Neverwinter Vault
- Ready parts: what a topic leaves out is nothing, and no function that runs for everybody
