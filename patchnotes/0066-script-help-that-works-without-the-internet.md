# Update 66: Script help that works without the internet

2026-12-25 · follows [update 65](0065-sounds-are-a-library.md)

## What changed

- **Every script function and constant of your game can be looked up,** by its name, a part of it, or plain words such as "make a creature sit". It shows how it is written, what the game's own comment says, and which constants fit. It is read from the game on your computer.
- **Our own script notes came with it:** 39 short ones on events, conversations, delays, waypoints, items, effects, spawning and more. Each has an example that compiles. They grow with pull requests.
- **A wrong function name gets the right one.** When a script doesn't compile, the answer adds how the function is really written, or the nearest name.
- **A few certain mistakes get a short hint** after compiling, only in lines that the agent wrote itself. Nothing is changed unasked.
- **What is found out on your computer stays there as a note.** If you want to share one, the agent writes a draft, and you read and send it yourself.
- **A page to search in your browser:** ask for "the script reference page". It works offline.

## What it does for you

Fewer scripts that fail because of an invented function, and fewer quiet mistakes. You can also look things up yourself without a connection.

## Good to know

- The page is made from your game's files. It is for you: don't share it.
- Well known script sites are linked, not copied: their licenses don't allow it, or don't say.
- **Local agents** have all of it, too: the same search, hints and notes, in short answers.

## Commits in it

- Every engine function and constant is found by name or plain words, from the game's own nwscript.nss, and the compiler's errors show the right signature
- Hooks: search_scripts finds engine functions and constants, the local agent's scripts group opens on such questions, and the guide says how
- Our own script notes: 39 entries with compiled examples, found with the signatures, short hints for certain mistakes, and what is learned here is kept
- Hooks: compiling gives short hints about the new lines, save_note keeps script facts, and search_scripts and the guide lead to our notes
- The guides now say which creatures cannot sit, which end scripts and reply conditions a conversation has, and how big a hak may be.
- Hooks: a small map of pages about building modules is a new guide, and script questions name the pages that fit.
- The plain-word table of the script reference loses its entries that did nothing.
- Hooks: compile hints are only about scripts the agent changed since they last compiled, and a script search needs no open module.
- The guide says that compile hints are about the lines the agent wrote.
- The script help is a library on the shelf now, and the engine offers it hooks for compile errors, hints, notes and its own search.
