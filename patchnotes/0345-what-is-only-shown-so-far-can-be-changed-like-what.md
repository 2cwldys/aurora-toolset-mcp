# Update 345: What is only shown so far can be changed like what is made

2026-12-26 · follows [update 344](0344-archers-have-bows-and-she-has-gray-hair-is-said-of.md)

## What changed

- **A higher level has its hit points and its challenge at once.** *"Make her a wizard of level 9"* changed the level of somebody who was only shown, and left the hit points and the challenge of the old one. They are worked out by the toolset's own rules now, before your yes. People have theirs as well: all of them had the 0.25 of the template.
- **Somebody who stands in an area can get another level,** too. For one single creature nothing happened at all.
- **A wolf that growls and a chest that creaks** can be shown first. Sounds failed with an error before the yes.
- **A sword takes its magic in a later sentence.** *"Give Frostbite a blue glow"* found no such sword until it was made. And it is called Frostbite from the start.

## What it does for you

You go on talking about what you see, and don't have to say yes first.

## Good to know

- `verify_creature` finds somebody whose hit points are too few for their level.
- **Local agents** change what is shown with the same tools as what is there.
- **Pitfalls** in [Shown first, then made](../docs/PITFALLS.md): numbers that only the toolset had counted, a number without its kind, and a sword that only the preview knew.
- **Wiki** small: [Monsters](../aurora_mcp/libraries/monsters/study/monsters.md)

## Commits in it

- A higher level has its hit points and challenge before your yes, and somebody who stands in an area gets them
- A wolf that growls and a chest that creaks can be shown before your yes, and keep the names you gave them
- A sword that is only shown so far takes its magic in a later sentence, and is called Frostbite from the start
