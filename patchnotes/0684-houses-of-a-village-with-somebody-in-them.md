# Update 684: Houses of a village with somebody in them

2026-12-31 · follows [update 683](0683-by-the-road-by-the-well-in-the-river.md)

## What changed

- **"A cook works in the inn", "a smith works in the smithy", "a hut with an old witch in it"**: that house gets an inside behind its door, furnished for what it is. Before, the cook stood on the green.
- **Who is outside stays outside:** the guard at the well, the dog in the yard of the inn, *"his brother waits outside in a rowboat"*.
- **A path, a pond or a gate that is only named on the way** is built, too: *"two wolves wait by the path"*, *"a hut by the pond"*, *"two guards stand before the gate"* of a town.
- **"A house, a hut"** are two buildings. It was one, counted twice.
- **"A bard sings in the Golden Lion"** is a bard in a tavern with that name. It was a lion in the street.
- **"A maid walks to the well"** goes there and back. **"A locked chest holds 200 gold, and Pell has the key"** gives Pell a key that opens it.

## What it does for you

Say *"A village with an inn and a well. A guard stands at the well, and a cook works in the kitchen of the inn. A smith works in the smithy."*

## Good to know

- A house that nobody is in stays a front, as before. Ask for its inside whenever you want it.
- **Local agents** `new_area(name="Smithy", inside_of="Village > any house")` takes the first house that leads nowhere yet. Without *any* it asks which one is meant
- **Pitfalls** [The inn of a village has no inside until somebody asks for one](../docs/PITFALLS.md), and more about houses, gates and what is named on the way
- **Wiki** feature: [Areas and the land](../aurora_mcp/study/areas.md)

## Commits in it

- "His brother waits outside in a rowboat" waits at the shore before the house
- A tavern is known by its name alone, and who sings there is inside
- The kitchen isn't in the garden, and a yard is a place
- Who is in the hut is not beside it, and an end is a place without a verb
- Who works in the inn of a village is in it, and a house and a hut are two
- Pell has the key, the maid walks to the well, and a town has its gate
- A cook in the kitchen of the inn is in the inn
- The page of areas: houses with somebody in them

<!-- together: a house needs the land, its inside and the people in one wish -->
