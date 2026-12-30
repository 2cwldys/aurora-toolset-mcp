# Update 630: Test it for me: Neverwinter Nights goes through your module by itself

2026-12-30 · follows [update 629](0629-a-harvest-festival-a-border-fort-and-a-small-town.md)

## What changed

- **One press, and the real game looks at your work.** *Test it for me* stands beside *Play it*. Neverwinter Nights starts, goes through a copy of your module by itself, takes pictures and closes again.
- **The game itself counts.** Who and what your module has and the game doesn't show stands in red at the top.
- **All pictures come on one sheet,** first those of areas that are new or changed. It also opens a shop and lets somebody talk.

## What it does for you

In our own toolset: **Hand over**, then *Play it in the game*, then **Test it for me**. An agent asks you first.

## Good to know

- Your characters, settings and saved games stay as they are: the walk has a folder of its own, and that is away afterwards.
- It makes no sound, and it goes to at most twelve places.
- **Local agents** `show_in_game("check")` brings the lines and the sheet. Look at each picture, mend what you see, and test once more. Each start asks the user
- **Pitfalls** ["Test it for me" photographed the back of the mayor instead of the girl with the wreath.](../docs/PITFALLS.md)
- **Wiki** feature: [Test it for me](../aurora_mcp/study/toolset.md#test-it-for-me)

## Commits in it

- The game goes through a module by itself, and tells what is there
- The walk through the game sees what it goes to, and each area as a whole
- "Test it for me": the window lets the game go through the module, and shows what it found
- Test it for me: nobody else stands in front of the camera
