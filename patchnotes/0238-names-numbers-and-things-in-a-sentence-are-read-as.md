# Update 238: Names, numbers and things in a sentence are read as you mean them

2026-12-25 · follows [update 237](0237-what-you-ask-for-counts.md)

## What changed

- **"Fifteen soldiers"** are fifteen. Numbers in words go to twenty, before they ended at ten or twelve, and the rest became a name.
- **"A bard, bard 5"** is a bard of level 5.
- **"A knight with a dragon on his shield"** stays a knight, and a wizard with a raven on the shoulder a wizard.
- **"Fisherman 1: mending a net. Fisherman 2: tying up the boat"** gives each of them their own work.
- **"A net hanging from a post"** is a net. What a thing stands beside or hangs from no longer makes it another thing.
- **A crate among people** is no person any more. "A crate that fell open, spilling old fish" became an old man; now the answer names the call that makes the crate.
- **"No room for: Boat"** isn't said any more when three boats lie there in the end.
- **The picture of who comes in** is no longer black in rooms where the wall stands close behind the door.

## What it does for you

You write as you speak, and look less often for what was understood in another way.

## Good to know

- People of one sentence are twelve at most. For more say it twice, or ask to fill the place.
- `inspect_module` with the name of your module answers with the overview, instead of an error.
- **Local agents** made most of these sentences: small models like to number people and to list everything in one call.
- **Pitfalls** four new ones in [the list](../docs/PITFALLS.md), each with the sentence that went wrong and the test that keeps it away.

<!-- together: all of them are words of one sentence that somebody took for something else -->

## Commits in it

- Numbers in words go to twenty: "fifteen soldiers" are no longer a single one
- People: "a bard, bard 5" is a bard of level 5
- People: a dragon painted on a shield or a raven on a shoulder is never the one who is meant
- People who are called by name and number, "Fisherman 2: tying up the boat", do what was said of each
- A made thing is what the sentence begins with, not what it stands beside or hangs from
- Engine: a crate among the people of a call is no person, and the answer says how it is made
- Engine: what found its place in the end is not told as missing
- Engine: inspect_module with the module's own name answers with the overview
- Engine: the picture of who comes in keeps the camera in the room, for from the wall behind the door all was black
