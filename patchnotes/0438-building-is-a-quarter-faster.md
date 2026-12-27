# Update 438: Building is a quarter faster

2026-12-27 · follows [update 437](0437-let-my-friends-play-this.md)

## What changed

- **A village with an inn, a temple, a smithy, eleven people and a glowing sword** takes the tools 6.5 seconds instead of 8.3, and the second one 5.1 instead of 6.9.
- **Every start is shorter by up to two seconds.** Python translates about 4700 search patterns anew each time it starts. Now they are kept once translated, on your computer.
- **Tables of the game are read once** and not again for each person. A braid or a beard grows in a third of the time.

## What it does for you

You wait less between your sentence and what comes of it, most of all with many people in one place.

## Good to know

- What is built is the same as before: old and new were compared piece by piece.
- These are the tools alone. How long an agent thinks comes on top.
- The patterns lie in `aurora_mcp/agent_data/patterns.bin`, about 27 MB. You may delete the file at any time, it comes again.
- **Local agents** have nothing to do for it, and gain the same.
- **Pitfalls** three new ones in [the list](../docs/PITFALLS.md).
- **Wiki** small: [Without the toolset](../aurora_mcp/study/without_the_toolset.md)

## Commits in it

- Building is faster: tables are read once, search patterns are translated once for a computer, and hair grows in a third of the time
- The wiki says how long a village takes without a toolset, sentence by sentence
