# Update 389: Every file is scanned for viruses

2026-12-27 · follows [update 388](0388-a-staff-and-a-trident-after-a-picture-fit-the-hand.md)

## What changed

- **ClamAV looks into every file** that you get from here: with each update, each pull request, and once a week for new signatures.
- **It has to prove itself first.** It must find a harmless test file that every virus scanner knows. So a scanner without signatures can't say "clean".
- **A badge of its own** in the README, the one with the bug, shows the last result.

## What it does for you

You see at a glance that what you download was looked at.

## Good to know

- The other projects under `submodules` aren't in it: they are only links here.
- **Local agents** notice nothing of it.
- **Pitfalls** one more: on Ubuntu the program that fetches the signatures may only use its own folders.
- **Wiki** system: [How it is tested](../aurora_mcp/study/testing.md)

## Commits in it

- ClamAV looks for viruses in every file, with a badge of its own
- ClamAV gets its signatures in the folders that Ubuntu allows
