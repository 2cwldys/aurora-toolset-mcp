# Update 747: What wakes when somebody steals

2027-01-01 · follows [update 746](0746-houses-after-a-picture.md)

## What changed

- **Something wakes.** *"A ghost wakes when somebody takes the crown"*, *"the two suits of armor come to life when somebody takes the sword"*, *"the stone dragon wakes when somebody opens the chest"*: statues are gone when their creatures stand there, splinters fly, and who was of stone stays gray.
- **The thief has it.** Whoever takes the crown has it in the pack as an item of its own, and the pedestal is empty. If the ambush comes back after a while, the crown lies there again.
- **Ten new things to make:** a sword on its point, a dagger, a skull, a mask, a dragon egg in its nest, a scepter, an amulet, a shield, a suit of armor and a dragon of stone. There are 235 shapes now.
- **Mended: ambushes on altars and levers never began.** They waited for somebody to open what has no lid. Say such an ambush once more, and it works.
- **Several statues and suits of armor stand along the walls** if nobody says where, and no longer in a heap in the middle.
- **"A treasury with a golden mask" is understood,** and the statue of some god no longer passes for a stone dragon or a suit of armor.

## What it does for you

Five whole wishes, from a crypt to a treasury of three sentences, were made with the tools alone, and all that they ask for was found in the files. The script was run in a made-up area: statues, thieves and the crown that comes back.

## Good to know

- What is taken has no magic yet. `edit_blueprint` gives it some.
- An ambush on an altar or a lever that was made before this update has to be said once more.
- **Local agents** `make_encounter(area="Crypt", what="a ghost wakes when somebody takes the crown")`, `make_thing(what="a golden mask on a pedestal")`
- **Pitfalls** [An ambush on an altar or a lever never began](../docs/PITFALLS.md)
- **Wiki** feature: [Ambushes and waves](../aurora_mcp/libraries/encounters/study/ambushes.md)

## Commits in it

- What wakes when somebody steals, and ten things worth stealing
