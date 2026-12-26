# Update 268: Harmless traps first, and none at the entrance

2026-12-25 · follows [update 267](0267-pickaxes-shovels-and-ore.md)

## What changed

- *"The deeper, the harder"* sorts the traps along the way: the harmless ones come first, the worst one lies at the far end.
- *"Never on the way in"* keeps 15 meters around the entrance free, instead of 7.

## What it does for you

Players learn on a small trap what waits for them later. Nobody dies in the doorway.

## Good to know

- With "harder from room to room" both work together: each room has its level, and inside of it the way counts.
- **Local agents** use the same sentence with the same tool.
- **Pitfalls** a part of a sentence that was passed over without a word stands in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Traps get harder the deeper they lie, and stay away from the entrance, when the user says so
- The kept result of rising levels has the worse trap of a room deeper inside
