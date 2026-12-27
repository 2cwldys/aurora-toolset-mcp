# Update 440: Ask whether it can, and get the wiki page

2026-12-27 · follows [update 439](0439-draw-triggers-and-encounters-corner-by-corner.md)

## What changed

`look_up` names below its lines the pages of the wiki that tell more, each once, with the library and its files. The guide that agents read first, and the local agent, are told to look before they answer whether something can be done.

## What it does for you

*"Can it make boats?"*, *"How do my friends play this?"* You get an answer about what is there already, and a link to read.

## Good to know

- **Local agents** get the same links from `look_up`.
- Twelve questions of a user are a test: each names the right page among the first three.
- **Pitfalls** none: nothing was wrong before, it only said less. The links follow the titles of the pages, and work once the wiki with these titles is published.
- **Wiki** small: [Ask it anything](../aurora_mcp/study/asking.md)

## Commits in it

- look_up names the wiki page that tells more, and the library behind it
