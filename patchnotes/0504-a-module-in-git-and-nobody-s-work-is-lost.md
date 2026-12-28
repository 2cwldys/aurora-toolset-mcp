# Update 504: A module in git, and nobody's work is lost

2026-12-28 · follows [update 503](0503-everything-about-gigaschatten-down-to-its-database.md)

## What changed

- **In our own toolset: File > A folder for git.** The module becomes a folder with a text file for each area, creature, talk and script. git shows who has changed what, line by line, and several people can work on one module.
- **What two people did at the same time comes together by itself.** One gives Marta a sword, the other a new name: she gets both. Only where both have changed the very same, you choose *Yours* or *Theirs*.
- **Nobody writes over anybody.** If the work of somebody else lies in the folder and your module doesn't have it yet, you read what it is, and nothing is written. That holds after **Undo**, too.
- **A new module out of the folder,** for whoever has only what git has fetched.

## What it does for you

Put your module on GitHub like any other project. Your friends fetch it, say "take in the folder", and have what you did, and all that they did since stays.

## Good to know

- Compiled scripts and haks aren't in the folder. Scripts are compiled again when they come in.
- The files are written the way neverwinter.nim, nasher and Moonglow do it, and theirs can be read. Nobody has packed such a folder with nasher yet.
- **Mended:** a comment on an area was lost if two people had changed that area and one took in the pack of the other.
- **Local agents** `share_work("save as a folder for git")`, `share_work("take in the folder")` and `share_work("make a module inn from the folder D:\\repo")`. You never commit, push or fetch: that is the user's.
- **Pitfalls** four: notes about a module go back with Undo, a comment is work, when git can't bring two things together any more, and what is only written anew is no change.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#work-with-git)

## Commits in it

- The module as a folder of text files for git, and what two people did at the same time comes together
