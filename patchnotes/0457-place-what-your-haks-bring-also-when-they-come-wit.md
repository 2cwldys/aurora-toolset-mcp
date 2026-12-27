# Update 457: Place what your haks bring, also when they come without blueprints

2026-12-27 · follows [update 456](0456-say-with-a-click-where-players-begin.md)

## What changed

- Many packs bring only models, with a row in a table and no blueprint. The palette of our own toolset lists them now, in the folder *Only a look, from your haks*, with one folder for each hak.
- A click makes a plain blueprint with that look and that name in your module, once, and places it. It works for placeables, for creatures of one piece and for doors.
- `find_blueprints` finds them by a word of their name, and `place` takes them as `look:1234`.

## What it does for you

Press *Haks*, add your pack, press a kind and click. Before, somebody had to make a blueprint by hand for each model, in Aurora, too.

## Good to know

- Creatures made of parts, like people, aren't in it: somebody has to choose their head and arms. *"A guard with a red beard"* makes one.
- Rows whose model is missing aren't listed either. `check_haks()` names what is missing.
- Tried on paper with made-up haks. Not yet tried in the window with a real pack or in the running game.
- **Local agents** use it with `find_blueprints` and `place`.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): a hak is added, and no palette shows anything of it.
- **Wiki** feature: [Haks, your own and others'](../aurora_mcp/study/haks.md)

## Commits in it

- The palette lists what a hak has only a model for, and a click makes its blueprint and places it
- Haks: the chapter says which buttons to press
