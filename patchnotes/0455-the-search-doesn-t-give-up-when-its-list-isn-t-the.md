# Update 455: The search doesn't give up when its list isn't there yet

2026-12-27 · follows [update 454](0454-a-button-for-everything-that-you-can-place-and-one.md)

## What changed

- **The search field asks again by itself** if the list of pages isn't there yet. Before, it stayed empty until you typed another letter.
- **Writing that list waits for the virus scanner.** One that looked into the new file at the wrong moment could leave a window without any search.

## What it does for you

You press Help or Search right after the start, type, and the pages come, also on a slow computer.

## Good to know

- After half a minute without the list, the field says that you should open the page again.
- **Local agents** aren't touched: they search with a tool of their own.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): a field that asked only once.
- **Wiki** none: the search is used as before

## Commits in it

- The search waits for its list of pages, and two tests of the page wait for a busy computer
