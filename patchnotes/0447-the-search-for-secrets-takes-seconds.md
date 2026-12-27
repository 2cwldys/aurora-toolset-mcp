# Update 447: The search for secrets takes seconds

2026-12-27 · follows [update 446](0446-the-wiki-has-a-search-bar-and-help-answers-while-y.md)

## What changed

- The scan for secrets before each push reads every file once. It took two minutes, and takes 12 seconds.
- What it looks for is the same.

## What it does for you

Whoever contributes waits less before a push.

## Good to know

- **Local agents** nothing changes for them.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): copying all that is left again for each file.
- **Wiki** none: it only got faster

## Commits in it

- The secret scan reads the files once, and takes 12 seconds instead of two minutes
