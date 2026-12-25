# Update 88: Nothing secret gets out

2026-12-25 · follows [update 87](0087-more-that-a-library-can-do.md)

## What changed

- **A secret scan looks through everything before it gets out:** the files, every new commit, and also what was taken out again.
- **It finds** keys and passwords, e-mail and network addresses, folders with somebody's name, files that never belong into a project, and data hidden in pictures.
- **It mends what a program can mend:** `workflow_harness\leaks.py fix` puts harmless words there, and for the rest it says what helps.
- It runs with the workflow error harness before each push, and on GitHub as a job of its own.

## What it does for you

Nobody publishes a key, an address or a private name by accident, neither you nor somebody who helps with a pull request.

## Good to know

- Words of your own that must never get out go into `.git\private_words.txt`, one on each line. Git can't publish that file.
- It only hints at what it found, because GitHub's logs are public.
- Is something meant to be public? A line in `workflow_harness\public_on_purpose.txt` says what and why.
- The whole history was looked through as well: nothing secret was ever in it.
- **Local agents** are covered, too: what they talk about and note stays in folders that never get out.

## Commits in it

- A secret scan looks at everything before it gets out, here and on GitHub, and mends what a program can mend
- The secret scan knows the addresses kept free for examples, and its own list of what is public on purpose
