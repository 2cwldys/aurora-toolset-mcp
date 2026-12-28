# Update 565: Read the wiki in the toolset, and try it at once

2026-12-28 · follows [update 564](0564-hear-a-whole-area-at-once.md)

## What changed

- **The wiki opens inside the toolset.** Press **Help**, type a word, and read the page right there, with its pictures and tables. *Back* leads the way back.
- **Try it here** stands beside its examples. You are asked for the names in your own module, and what is new is shown first. *Make it* makes it, and *Undo* takes it back.
- **The preview page can do it, too:** *Say this* and *Ask for this* put the words into the box for your agent.
- **Each tool has an example** on the page [Tools](https://github.com/2cwldys/aurora-toolset-mcp/wiki/Tools), and a test makes sure that it fits.

## What it does for you

You read how something is done, and a click later it stands in your module. Nothing has to be copied, and no name has to be looked up.

## Good to know

- Reading needs no net: the pages come from your copy of this project.
- Other programs may read the list of all pages and calls, too. [Ask it anything](../aurora_mcp/study/asking.md#for-other-programs) says where it is and what stands in it.
- Mended: in our own toolset the box for words below a preview could be seen, but not clicked. And with four switches on the preview page, they lay over what is known about the thing.
- **Local agents** ask `look_up("...", where="wiki")` for the page and the call together. With `web=true` they also see pages that are newer than their copy, after you have said yes to that once.
- **Pitfalls** six new ones, among them on headings that jump to the wrong place, on a yes that counts for one web place only, and on a wiki that took 48 seconds to make and takes 2 now.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Read the wiki, and try it at once"

## Commits in it

- The wiki is read and tried inside our own windows
