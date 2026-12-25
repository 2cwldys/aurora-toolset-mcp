# Update 212: A crowd has many faces

2026-12-25 · follows [update 211](0211-silver-heads-and-lost-bodies-are-found.md)

## What changed

- **"Four servants" are four different people.** Each has another head, and where you left it open also another hair and skin.
- **What you said is the same on each:** three dwarf guards with red beards have three faces and three red beards.
- **They stay a crowd when you change them:** "give the servants red hair" changes all four, and each keeps a face of their own.

## What it does for you

A tavern full of guests, a wedding, a garrison: one sentence, and nobody meets the same man four times.

## Good to know

- They are still copies of one blueprint, so one change reaches all of them.
- Whoever has a name looks the same everywhere, for it is the same person. A face that you chose by hand in the toolset stays.
- People and monsters of the game's own palette stay as they are.
- **For makers of libraries:** `another` in `shelf.FOLK`, see [docs/ENGINE.md](../docs/ENGINE.md).
- **Local agents** use the same tool, so their crowds have many faces, too.

<!-- together: the engine asks for the face, people knows the heads, and life places those who sit and serve -->

## Commits in it

- Engine: a library says what the next copies of somebody have of their own, such as another head
- Life: each guest who sits, serves or stands guard has a face of their own, too
- People: four servants of one sentence have four faces
