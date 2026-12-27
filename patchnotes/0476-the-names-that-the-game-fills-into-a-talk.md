# Update 476: The names that the game fills into a talk

2026-12-27 · follows [update 475](0475-triggers-and-encounters-are-blueprints-of-your-own.md)

## What changed

- Above each line of a talk stands the list **Names**: *their first name*, *sir or madam*, *morning or evening*, their race, their class, their god.
- Below the line you read what a player will read, and the names are filled in when you play the talk through.
- A name that the game doesn't know is noticed at once, with the one that was probably meant.

## What it does for you

The innkeeper says "Good evening, Mira!" and nobody reads `<UNRECOGNIZED TOKEN>` in your module anymore.

## Good to know

- The list comes from the game's own table, with whatever a hak of yours adds to it.
- **Local agents** `write_conversation` says LOOK if a name is misspelled, and the guide *conversations* lists them all.
- **Pitfalls** one new: "Welcome, <UNRECOGNIZED TOKEN>!".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The names that the game fills into a talk: a list to choose from, what a player reads, and a word about each that is misspelled
