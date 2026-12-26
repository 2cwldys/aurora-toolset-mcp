# Update 244: A village lives around its well

2026-12-25 · follows [update 243](0243-a-harbor-stands-at-the-water.md)

## What changed

- **Players begin at the way in** of a village, and never where nobody can walk. In a wood the toolset refused to save because of that.
- **Guards at the gate** stand where one comes into the village. Before, they stood at the door of some house.
- **People stand at the well, the inn, the chapel or the bridge,** also if it is a part of the ground and no thing of its own.
- **One well, and it stays where it was planned.** Furniture that came later pushed it away, and a second one was built.
- **The square is as large as a market needs.** A smithy and a market work under the open sky, with their own things.
- **A stream is water, too,** and a bridge over it leads to a place on its other side.
- **Snow lies on the ground** in a cold world, for a new area takes a tileset with snow. If you name another one, it is that one.
- **Children who play** are no bards any more.

## What it does for you

Your village looks lived in with the first sentence: the guards guard, the villagers meet at the well, and players walk in where the road does.

## Good to know

- A square gets smaller only if the area is too small for it.
- **Local agents** get the same village from the same words. The count for "in the snow" now looks whether snow lies there.
- **Pitfalls** nine new ones in [the list](../docs/PITFALLS.md), each with the test that keeps it away.

<!-- together: one wish, "a snowy village with a well, an inn and guards at the gate", and everything that went wrong in it -->

## Commits in it

- Engine: players begin at the way in of a village, and never where nobody can walk
- Life: who guards the gate of a village stands at its way in, and villagers in its middle
- A new area in a cold world gets a tileset with snow, unless the user named another one
- A trial counts "in the snow" only when snow lies on the ground
- Life: people stand at the well, the inn or the bridge that is a part of the ground
- Rooms: a stream is water too, a bridge leads to its other side, and no well stands in the way in
- A well stays where it was planned when furniture comes, and no second one is built
- A village square has room for a market, and a smithy and a market work under the open sky
- Life: people stand at the inn or chapel that is there, and children who play are no bards
- Life: villagers outdoors who were never told to sit are no longer reported as "no free seat"
- Two kept results of villages are accepted once more, after two changes to them came together
