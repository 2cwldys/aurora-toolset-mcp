# Update 337: Say what shall be different until the picture is right, and the weapon is built from it

2026-12-26 · follows [update 336](0336-runes-on-weapons-and-shields-look-right-in-the-too.md)

## What changed

- **Go on asking until you like it.** Below each painted picture is a button *Change this one*. Write what shall be different, *"the runes glow red"* or *"a much bigger head and a longer handle"*, and exactly that one changes. The one before stays there as number 1. Do it as often as you like, on the page or in the chat.
- **The weapon is built from that very picture.** Its outline, its proportions and its paint are those that you saw, and its runes shine in the dark. Until now it was a weapon of the game in similar colors, and looked nothing like the picture.
- **The page shows both side by side,** the picture and the model, so that you can compare them yourself.
- **Your own picture works, too,** without the painter and without its download. Put it into the folder `workspace`, and say *"a war hammer like hammer.png"*. If there is no such file, you are told.
- **Longer and bigger is what you say.** *"A much longer blade"* makes the blade longer and leaves the grip where the hand is. *"1.3 m long"* works as well.

## What it does for you

What you have in mind and what you hold in the game are the same thing now, and you decide when it is right.

## Good to know

- That is for swords, axes, hammers, maces, spears, staffs and shields. All else your agent still models by itself after the picture.
- A picture shows one side. How deep the thing is follows from its kind: a shaft is round, a hammer's head is a block.
- Best is a drawing of the whole weapon from its side, on a plain ground.
- **Seen in the real toolset:** the painted hammer in the hand of a guard, with the same head, handle and runes as on its picture. Not seen yet: the same in the running game.
- **Local agents** use the same two tools, `imagine` and `make_thing`, with the same words.
- **Pitfalls** new entries in [Models and pictures](../docs/PITFALLS.md): a model that only had the color of its picture, a longer blade that shrank the rest, a picture that lay in the right folder and was not found.
- **Wiki** feature: [Pictures before models](../aurora_mcp/libraries/pictures/study/pictures.md)

## Commits in it

- A picture is changed by words until it is right, and the weapon is built from that very picture
- A picture of the user's is found by its name alone, if it lies in the workspace
