# Update 595: A module with a damaged area opens

2026-12-29 · follows [update 594](0594-people-hammer-sweep-dig-and-play-the-fiddle-a-libr.md)

## What changed

- **A module opens even if one of its areas is damaged.** Until now a single area without a tileset kept all of it shut, with nothing but `KeyError`.

## What it does for you

You get at your module, and at everything else in it.

## Good to know

- The list of areas says what is missing there: *no tileset*.
- The look at a whole module, for *"what is wrong with my module?"*, goes on past such an area, too.
- The list of areas says what is missing there: *no tileset*.
- **Local agents** An area with "no tileset" in the list can't be drawn or walked in. Ask the user whether it may go, or make it anew under the same name
- **Pitfalls** [One damaged area kept a whole module shut](../docs/PITFALLS.md#files-and-haks)
- **Wiki** none: nothing that has to be learned, the list says it by itself

## Commits in it

- A module with a damaged area opens, and the list says what the area lacks
- The look at a whole module goes on when an area has no size
