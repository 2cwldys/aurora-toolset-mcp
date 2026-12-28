# Update 534: Two areas beside each other

2026-12-28 · follows [update 533](0533-a-finished-area-gets-another-tileset-with-all-that.md)

## What changed

- **See two areas at once.** Look at one area, choose the other in the list, and press *Another beside it* below its name. It opens at the right of the first.
- **Work in both.** Choose, move and turn things in either one. What you copy in one goes into the other with Ctrl+V.
- **Swap or close them with one click.** The settings at the right always belong to what you chose last, wherever it stands.

## What it does for you

Matching two places, such as the inn from outside and its taproom, meant going back and forth and keeping the first one in your head.

## Good to know

- Undo counts for both, in the order in which you did things.
- Which two areas stood beside each other isn't kept when you close the toolset.
- On a phone there is no room for it, so the button isn't there.
- **Local agents** need nothing new for it: `set_properties` with "Copy To" copies a thing into another area, and one call may name things in several areas.
- **Pitfalls** three new ones: a page in a frame that took itself for a phone, two pages that told each other the same thing in circles, and keys that go to the page one clicked last.
- **Wiki** feature: the part [Two areas beside each other](../aurora_mcp/study/toolset.md) with a picture of both

## Commits in it

- Two areas beside each other, and both are worked in
