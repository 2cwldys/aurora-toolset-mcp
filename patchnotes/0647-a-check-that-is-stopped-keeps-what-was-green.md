# Update 647: A check that is stopped keeps what was green

2026-12-30 · follows [update 646](0646-small-things-that-were-overheard-a-clock-one-eye-a.md)

## What changed

- **What was green is written down every half minute.** Whoever stops a check that is red already, mends it and begins again only waits for what is left. Before, three hundred parts were done once more.
- **The queue for pushes takes main in by itself** also in a working folder without the submodules. It took them for open work and held a branch back that was ready.

## What it does for you

For whoever works on this project: a mend is on its way sooner.

## Good to know

- Every test still runs, and main still needs all of them green.
- **Local agents** stop a red check, commit the mend, and start `harness.py check` again
- **Pitfalls** [A check that was red after ten minutes had to run on for an hour](../docs/PITFALLS.md)
- **Wiki** none: only for who works on the project itself

## Commits in it

- A check that is stopped keeps what was green, and empty submodule folders hold nothing back
