# Update 261: A cloak in another color keeps its magic, its hood and its trim

2026-12-25 · follows [update 260](0260-a-new-tileset-and-the-buildings-in-it-are-one-wish.md)

## What changed

- **A color is enough.** "The Watch Cloak in dark red" used to be refused with a list of shapes for furniture. Now the name says which thing you mean, and only what you say changes: a hooded cloak stays hooded, silver trim stays silver. It works for suits and helmets, too.
- **The magic stays.** A cloak in another color was made anew from the one of the game. The magic you had put on it, its price, its description and its tag were gone. They stay now.
- **What you make has a tag of its own.** A cloak called Watch Cloak carried the tag of the game's cloak it was made from. A script that looked for WATCH_CLOAK found nothing.
- **Somebody who gets another color for a cloak with a name keeps its trim.** The colors were read from the name of the cloak, and "Watch Cloak" tells none.
- **A king in royal robes wears the robes made for him.** They were made, their file was called `robe`, and whoever dresses somebody takes that word for the robe of the game. So he stood there as a conjurer. A thing of yours whose name is such a word gets "my" before it, in the file name only.

## What it does for you

*"The Watch Cloak in dark red, please."* It is dark red, still has its hood, and still gives its owner the +2 to hide that you put on it.

## Good to know

- A color alone dyes a suit as a whole. Say the trim, too, if it shall have one: "dark red with silver trim". A cloak with magic is dyed as a whole in the same way.
- A cloak that has lost its magic by this before does not get it back by itself: put it on once more with set_properties.
- Tried on paper. Not tried in the real toolset again.
- **Local agents** get the same. `make_thing(what="dark red", name="Watch Cloak")` is all they need.
- **Pitfalls** all three stand in [the list](../docs/PITFALLS.md), with their tests.

<!-- together: clothes and armor get their file names from the same place in the engine -->

## Commits in it

- A cloak or a suit that gets another color keeps its magic, its price, its tag and its own words
- A king in royal robes wears the ones that were made for him, not the robe of a conjurer
- A color is enough for a cloak or a suit that has a name, and a hooded cloak keeps its hood and its trim
- Clothes in colors of their own are played on GitHub, too: named, worn, and later in another color
