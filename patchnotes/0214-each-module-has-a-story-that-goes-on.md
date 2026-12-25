# Update 214: Each module has a story that goes on

2026-12-25 · follows [update 213](0213-is-anything-slower-each-push-is-measured-against-t.md)

## What changed

- **What was made writes itself down,** below the wish it was made for, as far as the agent passes your words on. What was only shown doesn't.
- **The next talk knows it.** When a module is opened, the agent hears the newest: what you decided, what was made last, and when.
- **"What did we do about the cellar?"** finds it, however long ago.
- **"The cellar comes later",** "no, never at night": what you decide is kept in your words, until you say "forget the cellar".
- **"Where were we?"** also tells what is still open: people who say nothing, and doors that lead nowhere yet.

## What it does for you

Come back next week and say "go on with the harbor". Nothing has to be told twice.

## Good to know

- It is one text file for each module, `workspace/projects/NAME.md`. It never leaves your computer, and you may read, change or delete it. Your own notes in it stay, and the agent finds them, too.
- Your module and the copy the agent works in have one story.
- **For makers of libraries:** `MADE`, `OPENED` and `LOOSE` in [docs/ENGINE.md](../docs/ENGINE.md) tell a library of each step, let it say something when a module opens, and collect what is still open.
- **Local agents** share it with Claude: what one of them made, the other one knows.

<!-- together: the engine tells of each step, life knows who says nothing yet, and memory keeps and tells it -->

## Commits in it

- Engine: libraries hear of each step that was made, and say what a talk should know when a module opens
- Life: it can tell who still says nothing in a module, and which doors lead nowhere yet
- Memory: each module has a story that goes on in the next talk
