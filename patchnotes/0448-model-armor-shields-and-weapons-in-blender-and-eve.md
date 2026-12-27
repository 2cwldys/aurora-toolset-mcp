# Update 448: Model armor, shields and weapons in Blender, and everybody can wear them

2026-12-27 · follows [update 447](0447-the-search-for-secrets-takes-seconds.md)

<!-- together: the start for Blender and the way back are one thing, and the room in a fist is the measure for both -->

## What changed

- **Say what you want to model, and Blender opens with a body around it.** `model_for_blender("a start for new boots")` writes a file with a plain pair, the leg above it, the limits, and the materials that take the wearer's colors. "The helmet of Sir Aldric" gives you his own one.
- **Bring it back with one sentence.** `make_thing("boots from night_boots.glb", name="Boots of the Night")` hangs it on its bone, fits it to men and women of all peoples, paints it, draws the icon and makes the item. "A ranger with boots from night_boots.glb" puts it on somebody at once.
- **It works for** helmets, shoulders, breastplates, belts, boots, gloves, bracers, cloaks, whole suits, shields of three sizes, and what one fights with. Each looks as its materials are called: dark iron, polished steel, old oak, brown leather, glowing blue light.
- **A guard of gold and a pommel of silver** are two materials now, each with a color of its own.
- **What is held fits into every fist.** A fist of the game is a solid piece with room for a shaft of just under 3 cm. A thicker one from Blender gets thinner by itself, together with what is wound around it, and the answer says so.
- It looks at what comes back and names what is wrong: a helmet that one can look into, a body that shows through, a wrong size, a thing beside its place.

## What it does for you

A sentence gives you much, but not every shape. A war hammer after a painting, a cloak with a mantle of feathers, boots with a cuff of fur: you or your agent model only the shape, and all the rest is done.

## Good to know

- Colors, name and magic can be changed later without Blender: `make_thing("red instead", name="Boots of the Night")`.
- An open helmet is refused, for the game takes the head away under it. A ring and an amulet have no model in the game.
- `sculpt` stays for things that stand in a place. What it makes can't be worn.
- **Seen:** twelve things that were modeled in Blender without a window, all on a human man and nine of them on a half-orc, a dwarf or an elven woman, with the files of the installed game; hammer and sword also from close up in the fist, from four sides.
- **Not seen yet:** in the game and in the real Aurora toolset, on halflings, gnomes and heavy bodies, and Linux. baku was not tried: it isn't built on the computer where this was made.
- **Pitfalls** three are new in [the list](../docs/PITFALLS.md), under "Models from Blender", each with a test.
- **Local agents** use the same two tools and read the same guide, `modeling`.
- **For builders:** a library can bring starts for Blender of its own, `modelbox.STARTS` in docs/ENGINE.md.
- **Wiki** feature: [Equipment, slot by slot](../aurora_mcp/libraries/equipment/study/slot_by_slot.md)
- **Wiki** system: [How a model comes onto the body](../aurora_mcp/libraries/equipment/study/onto_the_body.md)

## Commits in it

- Work in progress: a start for Blender for every slot of the equipment, and the way back
- Engine: The room in a fist is measured in one place, for all that somebody holds
- Weapons from Blender fit into every fist, polished metal is smooth, and what one wears under a model keeps its own color
- Equipment from Blender: a guide for every place on the body, a kept result, and what can go wrong
- Two pages about equipment: every place on the body with what goes in, and how a model from Blender comes onto it
