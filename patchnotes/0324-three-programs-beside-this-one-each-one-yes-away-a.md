# Update 324: Three programs beside this one, each one yes away, and Moonglow looks over your module

2026-12-26 · follows [update 323](0323-everybody-in-your-module-can-speak-with-a-natural.md)

## What changed

<div align="center">
<img src="../docs/images/extras_window.webp" alt="The window of install_voices.cmd: it names what it downloads, 379 MB in all, where from and into which folder, asks once, fetches three files, and says at the end that it is ready" width="90%">
</div>

- **One folder, `tools`, one script for each.** `install_pictures.cmd` fetches the painter, `install_voices.cmd` the natural voices, `install_moonglow.cmd` the Moonglow toolset. Each says how large it is and where it comes from, and asks once. On Linux they end with `.sh`.
- **You don't need to know them.** A yes on the preview page does the same, while you go on talking.
- **Moonglow looks over your module.** It is another toolset for the same modules, written from nothing. `install_moonglow.cmd --try "MY MODULE"` reads your module as strictly as the game does, and says in sentences what is wrong and what may be. Its window stays closed, and your module is only read.
- **They stay up to date.** Once a week, while they are in use, the painter and the voices look for a newer program. The new one has to do the same work beside the old one first, and only then takes its place. Moonglow does it with `--newer`.
- **What Moonglow's makers find out about the game comes by itself:** GitHub looks every day whether their notes have changed. Your agent reads them when it isn't sure how the game behaves.

## What it does for you

Three good programs of other people, without searching for them, unpacking or setting up. Each one can be deleted with its folder, for nothing is installed into Windows.

## Good to know

- 39 modules that were built with this MCP were looked over by Moonglow in ten seconds. 37 had no fault at all. What it noticed about our robes is mended in [update 325](0325-birch-is-birch-an-arch-opens-to-its-side-and-a-rob.md).
- Every file is checked against its checksum before it is unpacked or started.
- *Access is denied?* Then your virus scanner holds the program back, because hardly anybody has it yet. Look there for a message.
- To build a module through Moonglow is not possible yet. That is being worked on.
- **Local agents** need nothing new for it.
- **Pitfalls** new entries under "Other programs" in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [Things to fetch besides](../aurora_mcp/study/extras.md)

## Commits in it

- tools/ holds what can be fetched besides: a painter, natural voices and Moonglow, each with its own scripts
- The server finds the painter by itself, and the checks know the folder tools
- Moonglow looks over a module by its name, and answers in sentences
- Moonglow comes in its newest state: GitHub looks every day whether its makers changed something
- Moonglow opened, saved and read back 39 of our modules, and nothing was lost
