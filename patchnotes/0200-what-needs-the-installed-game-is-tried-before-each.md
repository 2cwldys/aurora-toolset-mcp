# Update 200: What needs the installed game is tried before each push, too

2026-12-25 · follows [update 199](0199-one-way-to-set-variables.md)

## What changed

- **What needs the installed game is now tried before each push.** GitHub has no game, so tests that need it are left out there, and until now nobody ran them. The workflow harness runs them on a computer that has it: first all
  tests without the game, as GitHub sees them, then those once more with it.
- **Tests that only look for the game run twice, too.** With it there are more files, and something may turn out differently. Two faults had hidden behind that: a release that left out your own music and portraits, and
  somebody who couldn't put on a set of armor.
- **A test that is skipped even with the game is red,** for then nobody would ever run it.

## What it does for you

You have the game installed. Now each change is tried the way you use this tool, and not only the way a computer without the game does.

## Good to know

- Nothing of yours is touched: these tests get an empty folder in place of your own `Neverwinter Nights`.
- No game on that computer? Then the harness says how many tests it left out, and goes on.
- **Local agents** notice nothing of it.

## Commits in it

- The tests that need the installed game run once more, with it, before each push
