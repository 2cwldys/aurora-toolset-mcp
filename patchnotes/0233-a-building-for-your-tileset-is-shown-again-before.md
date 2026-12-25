# Update 233: A building for your tileset is shown again before it is made

2026-12-25 · follows [update 232](0232-set-tags-on-your-phone.md)

## What changed

- **`build_into` works again with the preview on**, which is the usual way. It sets a building into a cliff, a castle wall or the shore. Since [update 84](0084-tilesets-are-a-library.md) it only
  answered `TypeError: seen() got multiple values for argument 'name'`. With the preview off it always worked.
- The small made-up game has a palette for its tileset now, and walk maps as the game writes them. So this wish is played on GitHub with each change.

## What it does for you

"Set a boat house at the shore" shows you the building first and makes it after your yes, like everything else.

## Good to know

- Nothing you made before is touched, for nothing was made while it failed.
- **Local agents** had the same error and get the same mend.
- **Pitfalls** a function that is given the values of a tool may have no parameter with one of their names: it stands in [the list](../docs/PITFALLS.md) now, with the test that catches it.

## Commits in it

- A building for a cliff, a wall or the shore is shown before it is made again, instead of an error
