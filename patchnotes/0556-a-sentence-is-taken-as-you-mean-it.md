# Update 556: A sentence is taken as you mean it

2026-12-28 · follows [update 555](0555-a-ring-that-gives-4-to-lore-is-a-ring-for-a-finger.md)

## What changed

- **"A chest, a rug, a bed in room 2 and a table in room 3"** puts all three into room 2. Before, only the bed got there.
- **"A fighter of level 12 with Strength 18"** has 18 in the end. Such a number was left out before, and the levels made another one of it.
- **An item of your own comes first.** If your module has one called *Robe*, a sentence with "Robe" means that one, and not the Conjurer's Robe.
- **The game has a campfire already?** `make_thing` says so, with the call that takes it, before a new model is made.
- **A bare number is a number,** at a blueprint and at a placed thing alike: `sCode = 3` was a text at the one and a number at the other.

## What it does for you

You say it once, and it comes out as you meant it. If two readings are left, the answer says which one was taken.

## Good to know

- `sCode = "3"`, with the quotes, is a text at both.
- A sentence that says how the campfire shall look still makes a new one.
- **Local agents** find all of it in the answers. A name that begins with s and gets a number is named there, in case it was a slip.
- **Pitfalls** five new ones, one for each.
- **Wiki** none: nothing is used in another way

## Commits in it

- A variable is read the same way at a blueprint and at a placed thing
- An ability in a sentence about a person is what they have in the end
- An item of the module's own comes before what its name means in the game
- make_thing says when the game has such a thing of its own
- A list of furniture stays together without an "and"
