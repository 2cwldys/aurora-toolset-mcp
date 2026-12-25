# Update 109: An area through a player's eyes

2026-12-25 · follows [update 108](0108-village-houses-have-doors.md)

## What changed

- **A finished area can be seen from inside.** Ask to see it "as I come in", or "where most is going on".
- The page looks for the spot from which walls hide least. In a room the camera stays in front of the wall behind the player.

## What it does for you

You see at once what a player sees first, and whether the heart of a room catches the eye.

## Good to know

- In words for an agent: `preview(area="NAME > way in")` and `preview(area="NAME > heart")`.
- **Local agents** can ask for the same pictures, and since [update 110](0110-the-local-agent-looks-at-its-work.md) their program takes them by itself.

## Commits in it

- A finished area can be seen as a player sees it who comes in, and where most is going on
