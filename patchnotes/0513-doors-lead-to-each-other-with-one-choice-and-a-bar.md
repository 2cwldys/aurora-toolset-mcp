# Update 513: Doors lead to each other with one choice, and a barrel stands on a crate

2026-12-28 · follows [update 512](0512-your-agent-gets-its-previews-seconds-sooner.md)

## What changed

- **Leads to.** Choose a door or a trigger, press *Leads to*, and click the other side in the list. Both lead to each other then. The list has every door, way out and waypoint of the module, with its place and where it leads now.
- **Higher and lower with the mouse.** Hold Alt and drag a placeable or an item up: a line goes down to the ground, and the height stands at the mouse. Near the ground it settles there by itself.
- Two buttons below the picture do the same by 10 cm for each press, and so do Alt+Page Up and Alt+Page Down. Several things that are chosen go up together, as one step.

## What it does for you

You connect a tavern with its cellar without typing a tag, and you put the candle onto the table with your hand.

## Good to know

- If two things have the same tag, or a door still has the one that every door of its kind gets, it gets one of its own when you join it.
- A waypoint can be chosen as well. Players arrive there, and there is no way back.
- People, monsters and doors aren't raised: the game puts them where they can walk.
- **Local agents** `link_areas` joins two doors, and `set_properties` with `{"Z": 1.1}` raises something, in meters above the ground.
- **Pitfalls** two: doors that are joined although they share their tag, and a key that the browser takes for its own menu.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#where-does-this-door-lead)

## Commits in it

- Two doors lead to each other with one choice in our toolset
- Things are raised and lowered with the mouse in our toolset
