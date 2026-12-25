# Update 174: No check forgets a new folder

2026-12-25 · follows [update 173](0173-the-window-can-become-a-program.md)

## What changed

- **A new folder with code is known to every check at once,** or one of the tests is red: patch notes, tests that must stay, compiling, and the jobs on GitHub.
- The folder of the new window showed the gap: a change in it asked for no patch note and no test.

## What it does for you

Whatever is added later gets the same care as everything before it.

## Good to know

- This is for those who build on this project. Nothing in the tools has changed.
- **Local agents** aren't touched by it.

## Commits in it

- No check forgets a new folder: notes, tests, compiling and jobs know the window's, and a test asks each of them
- A job that only does a part of a test file says itself what that looks at
