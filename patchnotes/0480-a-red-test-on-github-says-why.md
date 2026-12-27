# Update 480: A red test on GitHub says why

2026-12-27 · follows [update 479](0479-the-search-that-answers-while-you-type-for-everybo.md)

## What changed

- If a browser test fails on GitHub, the page of that run says which one and what it saw. Before, it said only that something had ended with 1.

## What it does for you

Whoever sends a pull request reads there what is wrong with it, also without an account at GitHub. The same goes for your agent.

## Good to know

- Nothing about using the tools has changed.
- **Local agents** read it, too: it is part of the public page.
- **Pitfalls** two new: how a test says why it failed, and why no test waits for a time.
- **Wiki** none: only for who works on the project itself

## Commits in it

- A browser test that fails on GitHub says which one and why on the public page of the run
