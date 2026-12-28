# Update 509: Choose by the picture, and look closely at one area

2026-12-28 · follows [update 508](0508-the-right-mouse-button-the-camera-with-the-keys-an.md)

## What changed

- **You choose by the picture.** The lists of portraits, loading screens, creatures, placeables, doors, wings and tails show each one, also those of your haks. What is set now has its picture beside it.
- **Check > This area** looks closely at the area you see: where nobody can walk, roads that end in the open, empty corners, and how much there is of each. A click leads there.
- **F12 in a script** goes to where a function comes from, and Alt+Left leads back. Shift+F12 shows where it is used.
- **A faction of your own can go again.** Who is in it belongs to the faction it was made from, or to the one you name.

## What it does for you

You see which of ten barrels it is before it stands in your village, and you find out what a player would run into before they do.

## Good to know

- A row with only a small sign has nothing to be seen, such as *None* or a line that a hak has reserved.
- The five factions of the game itself always stay.
- **Local agents** `review_area` tells the same of one area and how to mend it. `set_properties` with `{"Remove": true}` takes a faction away.
- **Pitfalls** three: a fault mended by its number in a shorter list, a picture that stands in two places, and what happens to everybody else when a faction goes.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#choose-by-the-picture)

## Commits in it

- Our toolset: F12 in a script goes to where a function comes from, and Alt+Left back
- A faction of one's own can go: who is in it belongs to the one it came from, and all others keep theirs
- Our toolset: a close look at one area, with a click that leads there
- Our toolset: portraits, loading screens and looks are chosen by their pictures
