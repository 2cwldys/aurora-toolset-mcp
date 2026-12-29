# Update 581: People go about their day while you play

2026-12-29 · follows [update 580](0580-hear-your-module-while-you-play-it.md)

## What changed

- **Guards walk their rounds.** Press *Play*, and whoever patrols goes from post to post, opens the doors on the way, and rests where they would in the game. Whoever you talk to stands still for it, and goes on afterwards.
- **At night people go to bed.** Press *Night*, and those who have a bed walk there and lie down. With *Day* they get up again, and the cook is back at her stove.
- **Ask for people like these:** *"a town guard with a halberd who patrols from the entrance to the fireplace"*, *"a cook who works at the stove by day and sleeps in a bed at night"*.

## What it does for you

You see at once that a guard gets stuck behind a table, that two of them meet in a narrow door, or that the bed stands where nobody comes to it.

## Good to know

- Sleepers lie on the bed now, head on the pillow, with every bed of the game. Until now they lay too far down, and their feet hung in the air.
- Who follows somebody, and what people do when it rains or at a single hour, is for the game.
- **Local agents** `make_person` with a patrol or a day and a night, then ask the person to press *Play*. Nothing else to do
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "People and their things": whoever slept lay too far down in every bed
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#play-it-while-it-is-still-being-built)

## Commits in it

- Whoever plays in the toolset meets people who go about their day
