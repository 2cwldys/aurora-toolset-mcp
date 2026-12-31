# Update 674: Water on the floor, and rooms on the left and right

2026-12-30 · follows [update 673](0673-a-test-that-was-right-is-no-longer-red.md)

## What changed

- **"A flooded chamber", "a temple, half under water", "knee-deep water in the crypt"**: water stands on the floor of that room, as deep as you say. One sees the floor through it, and what is taller stands out of it.
- **"Dark", "blue" or "sea" water** hides what is below. *"The kitchen shall be dry"* takes it away again.
- **"On the left is a kitchen, on the right a chamber with nets"**: the rooms themselves lie on that side of the way in.
- **A chamber is called a chamber.** The plan called it *Floor* or *Stone*, and nobody could be sent there by its name. *"In the passage"* is what lies between the rooms.
- **"The Stone Lion is a tavern"** is a tavern with that name. It was somebody called The Stone Lion, in a tavern without a name.

## What it does for you

Say *"A temple, half under water, a hall with six pillars, a kitchen on the left, a chamber on the right with nets and amphoras."*

## Good to know

- The water stops nobody, and nobody drowns in it.
- Caves, mines and sewers have pools of their own: *"a cave with a lake"* gets a real one.
- **Local agents** say the water in `rooms` of `new_area`, or later `furnish(what="waist-deep water", where="the passage")`. `what="dry"` takes it away
- **Pitfalls** [A temple with a hall and a guard room had two altars](../docs/PITFALLS.md), and more about chambers and passages
- **Wiki** feature: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- Water stands in rooms, and a room lies on the side that was said
- "The Stone Lion is a tavern" is a tavern with that name
- "The kitchen shall be dry" takes the water out of it
- The rooms page shows water on the floor and rooms on a side
