# Update 541: Pictures are part of the one fast call

2026-12-28 · follows [update 540](0540-a-dead-server-no-longer-holds-up-an-update.md)

## What changed

- **Pictures are part of the one fast call.** *"Quickly: an inn with two guards, and a dwarven war hammer with glowing blue runes, painted first."* It all goes out together, and the hammer is built after its own picture.
- **The painter doesn't make you wait twice.** It paints on the graphics card while the inn and its people are being made.

## What it does for you

Until now a picture was a call of its own, before all the rest, and you sat through both.

## Good to know

- Several weapons with a picture each work in one call, too.
- It only paints if you have turned image help on, and never while a game is running.
- Without fast mode nothing is different: you see three pictures and take the one you like.
- **Local agents** `{"tool": "imagine", "what": "a dwarven war hammer with glowing blue runes"}`, and right behind it `make_thing` with the same words. Put areas and people before both, for the painter works meanwhile.
- **Pitfalls** two new ones: what needs another part of the computer goes on beside the rest, and two pictures in one call that would have made two alike weapons.
- **Wiki** system: [A long wish, made whole](../aurora_mcp/study/long_wish.md) says what happens with a picture in the one call, and the guide for pictures has a part of its own for it

## Commits in it

- The painter is a step of the one fast call, and works while the rest is built
