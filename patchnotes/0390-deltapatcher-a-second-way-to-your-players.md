# Update 390: DeltaPatcher, a second way to your players

2026-12-27 · follows [update 389](0389-every-file-is-scanned-for-viruses.md)

## What changed

- **[DeltaPatcher](https://github.com/2cwldys/deltapatcher) is linked under `submodules`.** You publish a folder, your testers get it, and later only what changed in it.
- **NWSync comes first.** It is built into the game, and whoever joins your server has nothing to install. DeltaPatcher is for those who don't want NWSync or can't get it to work.

## What it does for you

Friends can try your work even if NWSync is too much for a start: your files go into the game's `development` folder on their computer.

## Good to know

- It is optional, about 5 MB, and comes with one line: `git submodule update --init --depth 1 submodules/deltapatcher`.
- **Planned:** the agent sets up either of the two for you, and a wiki page shows it by hand.
- **Local agents** find it in the same place.
- **Pitfalls** none: nothing was mended.
- **Wiki** none: a page about playing with friends comes together with the setup by the agent.

## Commits in it

- DeltaPatcher can be fetched as the second way to testers and players, after NWSync
