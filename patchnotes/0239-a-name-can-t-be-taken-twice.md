# Update 239: A name can't be taken twice

2026-12-25 · follows [update 238](0238-names-numbers-and-things-in-a-sentence-are-read-as.md)

## What changed

- **A name that is there twice is found before anything runs.** In a class the second method replaced the first without a word. The check of the files says so now, for the engine and for each library.
- **Also a value that replaces a method,** as soon as it is set for the first time.
- **And a test that never runs,** because a second one has the same name.
- **On paper every guide can be read,** also the one about faults, and a refusal says what was wrong.

## What it does for you

One kind of fault less that only comes up after the first call. If you build a library, you hear of it at once.

## Good to know

- It runs with `libraries.cmd check NAME`, with the tests, and in the check of each pull request.
- **Local agents** that write a library get the same words, so they can mend it on their own.
- **Pitfalls** the method that was gone after the first plan, and the one that had an old name, stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- The check of the files finds a name that is given twice in a class, too
- On paper every guide can be read, and a refusal says what was wrong
