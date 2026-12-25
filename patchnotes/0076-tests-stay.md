# Update 76: Tests stay

2026-12-25 · follows [update 75](0075-patience-with-a-toolset-that-is-loading.md)

## What changed

- **What is tested stays tested.** A new version is refused if a test that was there is gone, checks less than before, or can be skipped now.
- **New code comes with a test.** A change without one is refused, too.
- Is it meant so? Then the change has to say why, and the reason stays in the history.

## What it does for you

The more the tool can do, the more a new thing could break an old one. The tests that notice this can no longer get lost on the way.

## Good to know

- It runs before each push and again on GitHub, as part of the workflow harness.
- A test may move to another file.
- For people who change the tool: `workflow_harness\tests_stay.py count` says how many tests and checks there are for each part.
- **Local agents** are covered by the same rule: their tests stand beside the others.

## Commits in it

- Tests stay: a push is refused if something that was tested loses its test, or if code changes without one
- A later commit can say why an earlier one has no test, and two more causes of a red workflow are known
- A test never waits in the line for heavy work
