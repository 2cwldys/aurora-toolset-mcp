# Update 197: Checks take a quarter of the time

2026-12-25 · follows [update 196](0196-what-you-look-at-comes-first.md)

## What changed

- **A heavy check runs at the quarter of the processor that it may have.** One limit within another had made it a quarter of a quarter.

## What it does for you

All checks before an update take about five minutes and not twenty, and your computer is as free as before.

## Good to know

- What programs may use is set in `limits.ini`, see [docs/USING.md](../docs/USING.md).
- **Local agents** wait less for their turn, too.

## Commits in it

- Engine: a limit for the processor within another one is no part of it, so checks that wait for their turn are four times as fast
