# Update 696: A writ is a paper you carry, and a Book of Writs lists all of them

2026-12-31 · follows [update 695](0695-the-key-is-in-the-pocket-of-whoever-you-defeat-and.md)

## What changed

- **Each writ is a paper in the player's bag.** It says what is to be done, whom to go to, what it pays and how far they are.
- **The Book of Writs opens anywhere.** It shows the writs of all who hand out any, and gives one up after one question.
- **Neither can be dropped or sold,** and a lost one comes again. A writ counts and pays without its paper, too.
- **"A guard captain named Rolf hands out writs"** works in one sentence. It broke off before.

## What it does for you

Say *"A guard captain named Rolf hands out writs: kill 5 wolves for 100 gold."* The page has pictures of the paper and the book.

## Good to know

- Who wants none of it says *"Captain Rolf hands out writs without items"*, and *"with items"* brings them back.
- Say the writs of a module from before once more, and they get their papers.
- **Local agents** `make_writs` makes papers and book by itself. *Without items* and *with items* belong into its `what`
- **Pitfalls** ["A guard captain named Rolf hands out writs" made Rolf, and then the call broke off](../docs/PITFALLS.md)
- **Wiki** feature: [Writs](../aurora_mcp/libraries/writs/study/writs.md)

## Commits in it

- A writ is a paper that players carry, and a Book of Writs lists all of theirs
