# Update 285: In fast mode a whole wish goes into the module in one go

2026-12-25 · follows [update 284](0284-the-guard-greets-your-dwarf-and-the-baker-remember.md)

## What changed

At the normal pace a wish is shown first, and all of it is made at once after your yes. In fast mode each part went by itself: four sailors meant six imports, a king and his cook closed and opened the module four times. So fast mode was often slower than the usual way.

- **Planned first, then done once:** a whole wish is worked out on paper, with all that the libraries make for it. Then one hak is written, the module is opened once and saved once.
- **No pictures that nobody looks at:** monsters, textures, tilesets and things are made without drawing them in between.
- **Counted, not guessed:** [SPEED.md](../docs/SPEED.md) says for each kept wish what it costs in the usual way, in fast mode and in one go. A test tells when a library gets slower.

## What it does for you

The same hall with three people and 63 things took 45 seconds in the usual way, without the time in which you look at it. In one go it takes 28 to 33.

## Good to know

- **For agents:** `do_steps` takes whole tools now: `[{"tool": "new_area", ...}, {"tool": "make_person", ...}]`. It stops at the first one that doesn't work, says which, and what came before is made.
- Call by call, fast mode is still slower than the usual way: 56 seconds for that hall. So a whole wish belongs into one `do_steps`.
- A new library brings its own test for that, `shelf.py new` writes it.
- **Local agents** do all that the model asks for in one answer in one go, so it needs no new words for that.
- **Pitfalls** that fast mode closed, opened and imported more often than the usual way stands in [the list](../docs/PITFALLS.md), with the test that keeps it away.

## Commits in it

- How often a wish makes the toolset wait is counted, in the usual way and in fast mode
- In fast mode all of a wish comes into the module in one go
- A new library brings its own test that it makes no trip too many in fast mode
- The local agent does all calls of one answer in one go in fast mode
- In fast mode no maker draws a thing that nobody sees, and docs/SPEED.md has armor and clothes of your own
