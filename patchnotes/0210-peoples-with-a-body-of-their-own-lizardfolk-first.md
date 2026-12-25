# Update 210: Peoples with a body of their own, lizardfolk first

2026-12-25 · follows [update 209](0209-what-you-take-over-fits-better-and-is-known-the-se.md)

## What changed

- **A race can have a body of its own.** Say it as you would to a friend: "a race of lizardfolk: green scales, a long tail, a snout, clawed feet, +2 strength". Men and women get four heads with a snout (plain, horned, frilled, smooth), claws, scales and a tail.
- **They wear all armor.** Chainmail, plate, leather, robes and cloaks sit on them as on a human. They hold sword, shield, bow and staff where these belong, and move with all movements of the game.
- **Colors stay yours.** Scales take the skin color of the toolset, claws and spikes the hair color, eyes the first tattoo color.
- **One person is enough:** "a guard in chainmail with the body of a lizard", also without a race.
- **"Skarr: a barbarian with a greataxe, a cloak and a crown"** is understood as a person, and "a naked man" is one without clothes.

## What it does for you

You make a people that no other world has: *"a race of lizardfolk: green scales, a long tail, a snout, clawed feet, +2 strength"*, and then *"Skarr: a barbarian of the lizardfolk with a greataxe"*.

## Good to know

- Boots cover the claws, gloves the hands, and a helmet the whole head with its snout.
- Players who choose the race get the body when they enter: a script does that (the library `rules`). While somebody rides, it waits until they get off.
- The game can't dye tails. Players get one of 8 tails, the nearest to their skin. Who you make with `make_person` gets the exact color.
- A body makes the hak about 9 MB larger. Players download about 3 MB of that.
- One height for now. Other bodies than the lizard's are not there yet.
- For those who add to it: a body is one entry in `KINDS` in `libraries/bodies/races.py`, a head one in `beastheads.py`. The guide `races` tells how. New hook of the engine: `shelf.SHAPES`.
- **Local agents** have all of it, too: it is the same `make_rule` and `make_person`.

<!-- together: a people is a body, a rule and people who have it -->

## Commits in it

- Lizardfolk that wear all armor and hold all weapons: snout, scales, claws and a tail, men and women
- A race gets the body that its words tell of, and a script gives it to its players
- Engine: a library can give a race a body of its own
- Engine: robes and cloaks are also made for bodies that somebody added to the game's
- New cloaks are also made for peoples with a body of their own
- Engine: a preview of somebody counts with the rows of tables that were just made for them
- "Skarr: a barbarian with a cloak and a crown" is a person, also without a beard or a tail
- Who is naked wears nothing, and no longer the outfit of a commoner
- Lizardfolk keep their body when the toolset saves them
- Lizardfolk have a longer snout, brows, and a crest that shows from the front
- Crowned lizardfolk have their own face in the toolset, and all of them a rounder skull
- Lizardfolk with a crown no longer have a silver head in the toolset
- Engine: "Tom: a guard and a drunk" stays one person, now that a named line counts as somebody
- The script for feats stays as short as before where no race has a body of its own
- The lizardfolk are kept as a result: whatever changes them is told
- A wish shows that local models make lizardfolk, too
- The kept lizardfolk have the new pictures of their heads
- The kept lizardfolk have their longer snouts
- The kept lizardfolk have their rounder skulls
- The kept lizardfolk stand under Other in the palette, like all of a race of the user's own
- The guide about bodies for races is called races, so the list of guides stays within its room
