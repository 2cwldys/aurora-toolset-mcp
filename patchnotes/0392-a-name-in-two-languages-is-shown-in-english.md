# Update 392: A name in two languages is shown in English

2026-12-27 · follows [update 391](0391-natural-voices-with-accents-and-everybody-keeps-th.md)

## What changed

- **An area whose name exists in two languages is called by its name again.** It was shown as `{'4': 'Burg', '0': 'Castle'}`, in lists, in answers, and where the toolset is asked to open it. Now it is *Castle*.
- **People and things, too.** Theirs was the name of whichever language came first in the file. The English one counts now, and the first one if there is none.

## What it does for you

A module that was made in several languages can be worked on like any other.

## Good to know

- The names in the file stay as they are, in all languages.
- In lists and answers only the English name is known: "Burg" doesn't find that area.
- It was tried with files on paper and not in the toolset itself.
- **Local agents** see the same names as Claude.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md).
- **Wiki** none: names are shown as everybody expects them.

## Commits in it

- A name in two languages is shown in English, not as the list it stands in
