# Update 537: Things in a row or a circle, and what is fixed stays

2026-12-28 · follows [update 536](0536-chests-with-a-different-treasure-each-time.md)

## What changed

- **Fix it in place.** The right mouse button on the throne, *Fix it in place*, and nobody pushes it aside by accident any more. The list says *fixed* beside it, and *Let it be moved* lets it go.
- **Seats around the fire.** Choose them, press *In a circle*, and they stand around their middle with the same gaps and look at it.
- **Your agent can do both.** It puts chairs in one row, evenly apart, facing one way, mirrored or in a circle, and it leaves alone what you have fixed.

## What it does for you

One wrong pull with the mouse moved what had taken an hour to put right, and an agent didn't know what you wanted to keep. For rows it had to work out each spot by itself.

## Good to know

- The mark is in the module, so it counts for everybody who works on it. The game doesn't look at it.
- A copy of something fixed, its blueprint and a set with it are free.
- Several things of one area can get the same setting in one call.
- **Local agents** `set_properties("Hall > CHAIR_1; CHAIR_2; CHAIR_3", {"Arrange": "in one row, evenly apart"})`, and `{"Fixed in Place": true}`. What is fixed is let go only when the user asks for it.
- **Pitfalls** four new ones: a button's arithmetic belongs into the engine, a list that can be read only once, marks that go along with a copy, and a value that is there already is no fault.
- **Wiki** feature: the part [Fix something in its place](../aurora_mcp/study/toolset.md) and a new picture for rows, both with what an agent writes

## Commits in it

- Several things in one call stand in a row, and what is fixed stays
- What is fixed in place can't be dragged, turned or taken away by hand
