# Update 500: Journal entries go where you want them

2026-12-28 · follows [update 499](0499-the-toolset-of-our-own-works-on-a-narrow-screen-wi.md)

## What changed

- **Copy** or **Cut** an entry of the journal in our own toolset, choose any quest, and **Put it here**. Its colors, all its languages and the tick at *Ends the quest* go along, and it gets the number that you write.
- **The conversations follow.** Lines that wrote the entry write it at its new place. If a script writes into the quest, you read its name and look for yourself: nobody changes your code.
- **A whole quest once more** is *Copy* below its name, or Ctrl+D.

## What it does for you

When one quest grows into two, you sort its entries anew and don't have to write them again.

## Good to know

- Above the entries of a quest stands its name now, and no longer its tag.
- **Local agents** `{"40 move to": "CELLAR_DOOR > 15"}`, `{"40 copy to": "CELLAR_DOOR"}` and `{"Copy To": "Wolves in the barn"}` of `set_properties("journal > RATS", ...)`, see `guide("conversations")`.
- **Pitfalls** two: who is moved leaves behind those who call it, and one thing has one name.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md#write-the-journal-and-sort-it-anew)

## Commits in it

- Journal entries are copied, cut and put into another quest
