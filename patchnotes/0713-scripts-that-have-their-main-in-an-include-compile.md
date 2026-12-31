# Update 713: Scripts that have their main() in an include compile

2026-12-31 · follows [update 712](0712-two-places-with-names-in-one-wish-are-two-places-w.md)

## What changed

- **A script whose `main()` stands in its include works now.** It was taken for an include itself, so nothing of it came into the game, and its event did nothing.
- **31 more scripts of the original game compile,** so all of its 4,144 that the newest compiler takes compile here, too. Each check on GitHub tries them.

## What it does for you

Bring along older modules and script collections as they are. Nobody has to rewrite them, and your files are not changed.

## Good to know

- **Local agents** need nothing new: `write_script`, `change_script` and `compile_script` do it
- **Pitfalls** [A script whose `main()` stands in its include was taken for an include](../docs/PITFALLS.md)
- **Wiki** none: a guide for agents has a line about it, and nothing else is different

## Commits in it

- Scripts whose main() stands in an include compile, and so do 31 of the original game
