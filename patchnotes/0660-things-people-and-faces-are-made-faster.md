# Update 660: Things, people and faces are made faster

2026-12-30 · follows [update 659](0659-another-pupil-is-one-more-pupil.md)

## What changed

- **A stone well takes 3 seconds instead of 5**, an oak table 1.4 instead of 2, a chest with iron bands 2.7 instead of 3.4. It is the shape and its picture that take the time, and they look as before.
- **A face of its own takes two thirds of the time.** A guard with a gaunt face and a hooked nose stands there after 1.6 seconds instead of 2.4, and he is the same to the last dot.
- **Whoever needs no new face** comes in about 70 of 100 parts of the time: a priest, a cook, a woman who sweeps.
- **The toolset's own ground** is read once and kept, until its file is another one.

## What it does for you

Nothing to do. Say *"a stone well beside the inn"* and it is there sooner.

## Good to know

- Measured on one computer, three times with the old and three times with the new version in turns. A village and a group of villagers take as long as before.
- **Local agents** In fast mode and by hand no picture is drawn that nobody sees. `terrain.while_same` keeps what a function read of the game's files until one of them changes: use it for whatever reads tiles
- **Pitfalls** [Three children took seventeen times as long as before](../docs/PITFALLS.md)
- **Wiki** feature: [Build without the toolset](../aurora_mcp/study/without_the_toolset.md)

## Commits in it

- What was read of a tile stays until its file is another one
- A new thing is made in little more than half the time
- A person is made in three quarters of the time
- A face of its own is painted in half the time
- How long a well, a chest and a face take now stands in the wiki

<!-- together: it is one goal, less waiting, for ground, things, people and faces -->
