# Update 427: The check before a push knows every workflow

2026-12-27 · follows [update 426](0426-when-a-player-dies.md)

## What changed

- **Add a workflow, and the check before each push knows it.** `harness.py check` reads every file in `.github/workflows`. A step that calls a program of this project is tried on your computer from then on, and nobody has to enter it anywhere.
- **What only GitHub can do is named,** with the reason: an action of somebody else, a job that may write, one that the calendar starts. It turns nothing red.
- **The scan of everything that was ever published runs here, too.** That takes minutes, so it only runs again when its rules have changed. What is new is scanned before every push, as before.

## What it does for you

Whoever works on this project hears of a fault before the push, and not from GitHub half an hour later.

## Good to know

- A step is tried here if its job says `permissions: contents: read` and nothing else, and if the workflow runs with a push or a pull request.
- gitleaks and CodeQL still look only on GitHub. `harness.py look` tells what they said.
- **Local agents** run the same check: `harness.py check`.
- **Wiki** none: it is about how this project is built, and [Working on it](../docs/DEVELOPING.md) tells of it.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md).

## Commits in it

- The check before a push knows every workflow, also one that is new
