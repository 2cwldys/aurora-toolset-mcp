# Update 331: The tests on GitHub are done in half the time

2026-12-26 · follows [update 330](0330-the-painter-s-setup-is-in-the-local-agent-s-folder.md)

## What changed

- **Two computers share the tests on GitHub**, for Windows and for Linux through Wine. Each test runs on one of them, and the long ones are spread evenly.

## What it does for you

Whoever sends in a change knows sooner whether it is good. And no change is turned away any more only because GitHub's computers had a slow day: one job had needed 14 of its 15 minutes.

## Good to know

- On your own computer nothing changes: `test.cmd` runs all of them. With `--part 1/2` it runs every second file.
- Reckoned from the times of each file here, both halves take about the same. On GitHub this is the first run with it.
- **Local agents** nothing to do for them.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md): a job that is cut off although no test waits for anything.
- **Wiki** small: [How everything is tested](../aurora_mcp/study/testing.md)

## Commits in it

- Two computers share the tests on GitHub, so no job runs out of time
