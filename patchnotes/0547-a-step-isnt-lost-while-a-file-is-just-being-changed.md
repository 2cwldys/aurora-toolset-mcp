# Update 547: A step isn't lost while a file is just being changed

2026-12-28 · follows [update 546](0546-a-variable-that-shall-be-none-is-gone-everywhere.md)

## What changed

- **You and your agent work in the same module, and each step of both is saved.** Now and then one was not, if both saved in the same moment.
- **A virus scanner or a backup that reads your module just then stops nothing.** The step waits until the file is free, a second at most.

## What it does for you

Windows refuses a file for a moment while a new one takes its place. One look in twenty met that moment, and then nobody knew whose save it was. In 1,365 looks since then it never happened again.

## Good to know

- If a step can't be saved for longer than that, you are told so, as before.
- The same holds when a broken module is mended, and when your work replaces your original.
- **Local agents** nothing changes for them, except that they have to do a step twice less often.
- **Pitfalls** a new one: a file that is just being replaced seems to be missing.
- **Wiki** none: a rare fault is mended, and nothing is used in another way

## Commits in it

- A step isn't lost while a file is just being changed
