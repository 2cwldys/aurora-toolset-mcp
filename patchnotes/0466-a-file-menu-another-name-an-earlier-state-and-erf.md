# Update 466: A File menu: another name, an earlier state, and .erf files in and out

2026-12-27 · follows [update 465](0465-tables-in-a-row-and-a-floor-that-shows-where-peopl.md)

## What changed

- Our own toolset has a **File** menu: *Save under another name*, *How it was earlier*, *Bring in an .erf*, *Give away as an .erf* and *Another module*.
- *How it was earlier* says what has changed since then before you go back, and how it is now is kept as well.
- Agents can save under another name, too: `save_module(name=...)`.
- How a module was when it was first opened is kept from now on, so there is always a way back to the start.
- The hidden browser that takes the pictures gets a second, longer try if the computer is busy.


## What it does for you

You try something bold in a second module, or go back to this morning, with a few clicks. And a tavern that you are proud of goes to a friend as one file.


## Good to know

- By hand our toolset now does 68 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- **Local agents** have the same tools as any other: `save_module`, `open_module`, `make_hak` and `install_custom_content`.
- **Pitfalls** two new ones: no backup of how all began, and a picture that was missing beside much other work.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The File window in the wiki, in the list of what our toolset can do, and in the pitfalls
- A File window: save under another name, go back to an earlier state, .erf files in and out
- A browser that hangs as it starts gets a second try, so no picture is missing beside other work
- The tools' texts stay within their room
