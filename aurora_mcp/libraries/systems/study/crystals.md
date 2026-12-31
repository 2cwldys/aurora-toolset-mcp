<!-- study: feature | 💠 | Crystals that lead back | Players mark a spot, go deep into a dungeon, and come back to it in a moment. For gold, once or again and again, alone or with friends | crystals, make_system | crystal_crypt.webp -->
# Crystals that lead back

*"A crystal of return remembers a spot and leads players back to it. It breaks after three journeys."* Before they go down into the crypt, Anna lays her crystal on the floor of the inn. An hour later her bag is full, the healing potions are gone, and two skeletons come around the corner.

<div align="center">
<img src="../../../../docs/images/crystal_crypt.webp" alt="A ranger with a drawn sword stands in an old crypt with cobwebs and red grave niches. Two skeletons come up behind" width="80%">
</div>

The way back through an empty dungeon is nobody's favorite part of an evening. With a crystal it is a choice: walk, or give one of the three journeys for it.

## Say it like this

| You say | What happens |
|---|---|
| "a crystal of return that remembers a spot and leads players back to it" | The item, and what it does |
| "it breaks after three journeys" | Then a new one has to be bought. Without this it lasts for ever |
| "each way back costs 50 gold" | Paid when they leave, and not when they are stopped |
| "only once every 10 minutes" | For each character, whatever number of crystals they carry |
| "friends come along" | Those of the party who stand close to them |
| "they stand still for ten seconds" | Six if you say nothing |
| "not in the Old Crypt" | Nobody marks a spot there, and nobody gets out |
| "how is it with the crystals?" | The rules as they are |
| "take the crystals away" | They do nothing any more |

It fits into a whole wish: *"A tavern called the Crooked Lantern with an innkeeper named Tom who sells crystals of return and ale. A crystal of return remembers a spot and leads players back to it. It breaks after three journeys."*

<div align="center">
<img src="../../../../docs/images/crystal_inn.webp" alt="The bar of a tavern in torchlight. An innkeeper with a red headscarf and a white apron stands behind it, between big barrels, and two guests sit before it" width="80%">
</div>

## A journey with it

1. **On the ground.** Anna uses the crystal on the floor of the inn. It grows warm: "It remembers this spot in The Crooked Lantern."
2. **On herself.** Deep below she uses it on herself. Blue light flows around her, and she has to stand still for six seconds.
3. **In a fight it is silent.** If a skeleton reaches her in these seconds, the light goes out. She has paid nothing and lost no journey.
4. **There she is,** where she stood in the inn, and she looks the same way.
5. **The third time it breaks,** and Tom has more of them.

## What has been thought of

- **The spot goes with the crystal.** It is there after a restart. If Anna gives it to Bert, it leads him to the inn as well: a gift, or a trap.
- **Another spot** is only one use on the ground away.
- **More crystals are more spots,** but the pause between two journeys counts for the character.
- **Who has fallen** can't leave with it, and neither can anybody in a fight.
- **An area that is gone** from the module sends nobody into nothing. The crystal says so and waits for another spot.

## Ideas for your world

- **One crystal for each party,** as the reward of the first quest: "it leads back once, and friends come along".
- **A prison** in which it stays dark, and somebody who sells the way out for more.
- **A thief** who stole a crystal that somebody has used already. Where does it lead?

## Step by step

1. **Say the rule.** The answer reads it back, and names what was not understood.
2. **Let somebody sell it,** or lay one into a chest.
3. **Think of your dungeons.** Where shall nobody get out? Name these areas.
4. **Try it in Play:** use it on the ground, go through a door, and use it on yourself.
5. **Say yes.**

## In the toolset

- **The rules** are variables of the module that begin with `AU_MARK_`.
- **A silent area** has the variable `AU_MARK` = -1.
- **The crystal** is `au_crystal` in the palette, under Miscellaneous. Name, picture and price are yours to change. Leave its tag as it is.

## When it goes wrong

- **It does nothing at all:** look whether the script `au_mark` stands at OnActivateItem of the module. Another program may have put its own there.
- **Players leave a hard fight with it:** they can't while they are in combat. If they run away first, say "they stand still for ten seconds".
- **Somebody marked a spot in a treasury:** name that area with "not in". A spot there is dead from then on.
- **All go back to town after each room:** let it cost gold, or break after a few journeys.

## For agents

- One tool, `make_system`, and guide `crystals` with all that can be said. It needs no area.
- Afterwards see whether anybody sells one: the answer says so if nobody does. Then `make_shop`.
- "Stones between the towns" are [travel stones](stones.md), and no crystals.
- Ask which dungeons it shall not lead out of. The answer reminds you if none was named.
- Play it before you say that it is done: "play: with 500 gold, talk to Tom; buy Crystal of Return; close the shop; use Crystal of Return on the ground; go to the door; use Crystal of Return on myself; wait 8 seconds".
