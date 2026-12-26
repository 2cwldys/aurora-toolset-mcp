# Update 243: A harbor stands at the water

2026-12-25 · follows [update 242](0242-a-guard-of-level-3-no-longer-gets-epic-feats.md)

## What changed

*"A small harbor with a pier, three boats, fishermen mending their nets and seagulls"* came out as a street with three holes and nobody at the water.

- **A harbor, a pier or a quay brings its water,** also if you don't say so.
- **"Next to the pier"** is the edge of the water, and next to one of three boats is where the least stands.
- **Who fishes, mends a net or stands on the quay** is at the edge of the water, not in the middle of a street.
- **A crate that would lie on the ground of the harbor** comes to the nearest spot where one can stand, and the answer says so.
- **"A dog next to the crate, a crate"** in one call: the crate comes first, then the dog.
- **Seagulls, waves and a horn** in one sentence are three sounds. Before, one was looked for that fitted all, and it was a beggar.

## What it does for you

One sentence gives a harbor in which things lie and stand where you look for them.

## Good to know

- To have something down in the water, give its height `z` as well. Rocks, statues, bones and the like stay there anyway.
- **Local agents** built this harbor with a model of 9B alone, and the count of what is right is stricter now: the fishermen must do something, and the crate must lie where one sees it.
- **Pitfalls** five new ones in [the list](../docs/PITFALLS.md), from "A harbor without water" to "A beggar calls where seagulls were wished for".

<!-- together: one wish, "a small harbor in the evening", and everything that went wrong in it -->

## Commits in it

- A harbor, a pier or a quay in the words for a place brings its water
- Engine: next to a pier is the edge of the water, and next to one of three boats is where the least stands
- Engine: furniture placed into deep water comes to the nearest spot where one can stand, and the answer says so
- Whoever mends a net or stands on the quay is at the edge of the water
- Engine: in one call the crate comes first and then the dog that lies beside it
- Seagulls, waves and a horn in one sentence are three sounds
- Trials: a harbor is only right when the fishermen do something and the crate lies where one sees it
