# Update 578: A check says at once what is wrong

2026-12-28 · follows [update 577](0577-rooms-are-shown-from-a-better-place.md)

<!-- together: all three let somebody who works on this project see sooner why a check is red -->

## What changed

- **What takes seconds is asked first.** `harness.py check` begins with the rules that only read, and with the short programs, such as the one that looks for secrets. If one of them is red, no test is started.
- **GitHub's page of a run shows the first failure of a file,** and its end. It says how much is left out between them.

## What it does for you

Whoever works on this project waited 25 minutes to read that a test was in too much of a hurry, and at GitHub saw only the last of ten failures. The reason stands there at once now.

## Good to know

- Each of these programs keeps its own note of when it was green, so a second check leaves it out as before.
- The check of the rule about engine and libraries stays among the tests: it calls the tools of every library, and that takes minutes.
- **Local agents** nothing to do: it is only for those who change this project.
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "Git, patch notes and GitHub": a check of 25 minutes that was red for one number, and a page that showed only the last of ten failures
- **Wiki** none: nobody who builds a module meets it

## Commits in it

- GitHub's page of a run shows the first failure of a file as well as its end
- The check asks the rules that only read first, and begins nothing long if one is red
- The programs that only read run first in the check, and a red one stops the rest
