# Update 229: A weapon shines however you say it, and a golden head is golden

2026-12-25 · follows [update 228](0228-a-second-sir-roland-leaves-the-post-to-the-first.md)

## What changed

- **A weapon shines however you say it:** *"a longsword of holy light"*, *"a battleaxe with a faint blue shimmer"*, *"a staff that shines"*. Until now only a few words in one order were known. The others were left out, or
  painted the weapon itself.
- **The golden head of a staff or a club is golden.** The answer said so, and the head stayed gray: on many of them it is nothing but fittings, and the color was meant for a blade.
- **A wizard and his staff are played with each change:** a study, a staff of dark wood with a golden head and holy light, and a wizard who holds it while he reads.

## What it does for you

Describe a weapon in your own words, and the picture that comes back shows what you said.

## Good to know

- Tried with the game's own weapons on paper, not in the toolset itself.
- **Not solved by it:** a glow has one strength. *"Faint"* and *"soft"* are understood as words about it, but the light is as strong as any other.
- **Local agents** need nothing for it: it happens by itself in `make_thing` and `make_person`.
- **Pitfalls** words for a light that nobody knew, and a color that went to a part which isn't there: both stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Weapons: a staff that shines, a holy glow and a faint blue shimmer are understood
- Weapons: the golden head of a staff or a club is golden
- A wizard and the staff that shines for him are played on GitHub, too
