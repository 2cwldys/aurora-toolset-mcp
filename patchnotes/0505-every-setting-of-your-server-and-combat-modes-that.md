# Update 505: Every setting of your server, and combat modes that stay on

2026-12-28 · follows [update 504](0504-a-module-in-git-and-nobody-s-work-is-lost.md)

## What changed

- **Every setting of a server has a page:** 90 of them, each with what it does, what it is without you, its limits, and what it was called in `nwnplayer.ini`.
- **Combat modes that stay on.** Power Attack goes off when one walks, and no script changes that. It is one line in the server's `settings.tml`, and the page says which.
- **A start for a persistent world,** all words of the start line of `nwserver`, and which of file and start line wins.

## What it does for you

Ask "can Power Attack stay on while I walk?" or "which settings do I need for a persistent world?", and your agent names the lines and where they go.

## Good to know

- Names and limits were read out of the game itself. A star marks what only the name of a setting tells: try that before you count on it.
- Nobody has tried yet whether a server in a container takes such a file.
- **Local agents** `guide("study server")`. Never print a whole `settings.tml`: passwords stand in it.
- **Pitfalls** three: the server's setting and not a script, two switches that are each other's opposite, and a part of the file that is never read.
- **Wiki** feature: [The settings of your server](../aurora_mcp/study/server.md)

## Commits in it

- Every setting of the server has a page, and combat modes that stay on
