# Update 368: Every text of the game can have colors

2026-12-27 · follows [update 367](0367-a-village-full-of-people-is-there-in-seconds.md)

<!-- together: colors go through one place of the engine, and the libraries only stopped writing their files past it and reading names with the signs in them. Half of it would show signs instead of colors -->

## What changed

- **Colors in plain words:** `<red>Beware!</red>`, `<#ff8800>embers</#ff8800>` for any color at all, or a style that says what a text is, such as `<emote>`, `<whisper>`, `<warning>`, `<quest>` and `<place>`. Twenty colors and sixteen styles have names.
- **Everywhere where the game shows text:** talks, names, descriptions of people, items and things, the journal, texts of a hak, and what a script says.
- **The preview shows them as players see them,** in the talk, in the lists and above people's heads.
- **A name in color is still a name.** Say "Hilda Ironbrow", and the golden one is found. Her tag and her file have no color, and she keeps hers when you change something about her.
- **The game's own signs are understood, too.** What you copied from a web page goes in to the letter, and answers tell it in words.
- **A gesture isn't read aloud.** If a talk gets a voice, `<emote>` is left out, and `<whisper>` and `<shout>` are spoken like that.
- **Modules with odd letters open.** Five letters that others use in their colors made a module unreadable.

## What it does for you

*"\*wipes her hands\* Mind the forge, stranger."* Players see at once what is a gesture, what is a warning, and which name they should keep in mind.

## Good to know

- The Aurora toolset shows the signs, `<cþHH>Beware!</c>`. That is right: only the game and the preview show the color.
- Checked in the files, letter by letter, and seen on the preview page. In the running game it hasn't been looked at yet.
- **Local agents** find all of it in `guide('colors')`, and the names in it are the same ones that the tools know.
- **Pitfalls** five new entries in [the list](../docs/PITFALLS.md): a color that was taken for clothes, a name in color that nobody found, letters that Python doesn't know, a tag with signs, and a check that compared words with signs.
- **Wiki** feature: [Words in color](../aurora_mcp/study/colors.md)

## Commits in it

- Every text of the game can have colors, written in words
- What somebody new is going to say is read on the page before the yes
- A wiki page on words in color, with a chart of all of them
