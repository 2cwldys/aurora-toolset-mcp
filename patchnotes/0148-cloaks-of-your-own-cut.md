# Update 148: Cloaks of your own cut

2026-12-25 · follows [update 147](0147-whose-work-it-was.md)

## What changed

- **Cloaks are cut as you say it:** ragged, split in two, half over one shoulder, short, knee-long or wide, with a pointed or round edge.
- **What sits on them:** fur, feathers, a hood, a high collar, a clasp, a border, runes, or a sign on the back.
- **They hang on the bones of the body** and swing along like cloth.

## What it does for you

*"A knight in a ragged black cloak with a dragon on the back"* gets just that. The game has only whole ones.

## Good to know

- The toolset draws no cloak on anybody, not even those of the game. Look at them in the preview or in the game.
- For those who write a library: a new mesh can follow the bones by itself, or swing like soft cloth. See `docs/ENGINE.md`.
- **Local agents** have it, too: it is the same `make_person` and `make_thing`.

## Commits in it

- Cloaks of an own cut from a sentence: ragged, split, half, with fur, feathers, hood or a sign on the back, and they swing along
- Engine: a new mesh can follow bones with shares worked out by itself, or swing like soft cloth
- Cloaks take less room in a hak: the lining has fewer corners where nobody looks
