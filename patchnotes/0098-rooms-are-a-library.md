# Update 98: Rooms are a library

2026-12-25 · follows [update 97](0097-the-store-how-other-modules-do-it.md)

## What changed

- **Rooms with their furniture are a library now:** `libraries/rooms`, with its own guide and tests. It plans rooms from words, knows what lies behind a door, and what stands in which room.
- The engine keeps what every area needs: which places are taken, and how far things stand apart.
- It works as before: `new_area` and `furnish` make the same rooms.

## What it does for you

Nothing changes in how you ask. For people who build on this project, the rooms are one more part they can read, change or replace. A kind of room of your own, such as an alchemist's cellar, now has a clear place.

## Good to know

- Another library can add plans of its own for new areas in the same way.
- **Local agents** use it as before: they ask for a room, and the furniture comes by itself.

## Commits in it

- Rooms with their furniture are a library of their own: plans from words, what lies behind doors, and what stands in which room
- Rooms: new_area and furnish are tested as the server has them, with every library on the shelf
