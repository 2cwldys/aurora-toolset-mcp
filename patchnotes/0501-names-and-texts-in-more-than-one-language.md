# Update 501: Names and texts in more than one language

2026-12-28 · follows [update 500](0500-journal-entries-go-where-you-want-them.md)

## What changed

- **A small mark above each text** of our own toolset says in which language you write it: English, French, German, Italian, Spanish, Polish, Korean, Chinese (two kinds) or Japanese. It works for names, descriptions, entries of the journal and lines of a talk.
- **You see what you translate.** The main words stand pale in the empty field, a tick shows which languages have words already, and the language stays chosen while you go through the module.
- **A whole conversation** goes out in one language as a text, and comes in again without touching the others.
- **Files with Korean, Chinese or Japanese** can be read. Until now they were an error.

## What it does for you

Friends who play the game in another language read your module in theirs, and you keep writing in yours.

## Good to know

- A letter that the game doesn't have in the language you said is refused, with the language that has it.
- It is written as the game stores it, and read back by our own tools. Nobody has looked at it in the running game yet.
- **Local agents** `{"Name in German": "..."}`, `{"10 in German": "..."}` for the journal, and `{"Read In (German)": "..."}` for a talk, all with `set_properties`. `look_up("page of inn.dlg in German")` writes a talk out. See `guide("colors")`.
- **Pitfalls** four, among them: who changes the main words must not lose the others, and a test never asks for the tables of the installed game.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md#in-more-than-one-language), and [colors and languages](../aurora_mcp/guides/colors.md)

## Commits in it

- Names, descriptions and texts are written in several languages
