# Update 661: Each floor of a tower is a place of its own

2026-12-30 · follows [update 660](0660-things-people-and-faces-are-made-faster.md)

## What changed

- **"A wizard's tower with three floors"** becomes three areas with stairs between them, and each has what is told of it: the library below, the laboratory above, the bedroom under the roof. The third floor used to take the place of the second, and all rooms stood on the first.
- **"The marsh behind the tower"** is there, too, with the tower's door in it.
- **A feast on the village green, a caravan that rests in the desert, the ruins of a temple**: a wish may begin with what happens somewhere, and that is its place.
- **"Six farmers sit at two long tables"** brings two tables with six chairs. It was one table more or less, without chairs.
- **Whoever sleeps in a bed is seen in it.** The previewer showed them on the floor beside it.

## What it does for you

Tell of a house floor by floor, in as many sentences as you like: *"On the top floor is a bedroom with a chest, and Sela sleeps there."*

## Good to know

- *Behind the tower* can't be checked by a program yet: look at the picture for that.
- **Local agents** A wish with floors gives one `new_area` for each, with `inside_of="... > Stairs Up"`. What is said of a floor is placed in the area of that floor
- **Pitfalls** [The third floor of a tower took the place of the second](../docs/PITFALLS.md)
- **Wiki** system: [A long wish, made whole](../aurora_mcp/study/long_wish.md)

## Commits in it

- The third floor of a tower no longer takes the place of the second
- Each floor of a house has what is told of it, and the marsh behind it is there
- A feast on the green, a stop in the desert and ruins are places
- Who sleeps in a bed is seen in it
- "Two long tables" are two long tables, and a caravan that rests is a place
- The floors of a tower and what a feast on the green becomes stand in the wiki

<!-- together: a place, its rooms and who sleeps in them come from the same sentences -->
