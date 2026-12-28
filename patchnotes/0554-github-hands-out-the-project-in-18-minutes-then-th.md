# Update 554: GitHub hands out the project in 18 minutes? Then the checkout begins anew

2026-12-28 · follows [update 553](0553-speak-to-your-local-agent.md)

## What changed

- If GitHub hands out the files of the project far too slowly, a check gives up after a minute and fetches them anew, three times in all.
- **The harness names the step that ate the time.** A check that ran into its limit was always blamed on its tests.

## What it does for you

Your pull request isn't red because one of thirty computers at GitHub had a slow line that day.

## Good to know

- Nothing about using the tools has changed.
- It took 18 of 20 minutes once, where the others needed ten seconds.
- **Local agents** read in `harness.py watch` which step it was, and that nothing of theirs is wrong.
- **Pitfalls** one new: a job that ran out of time isn't always the fault of the step in which it stood.
- **Wiki** none: only for who works on the project itself

## Commits in it

- GitHub hands out the project in 18 minutes? Then the checkout begins anew
