# Update 79: The local agent hears what helps

2026-12-25 · follows [update 78](0078-a-failed-step-leaves-nothing-in-the-way.md)

## What changed

- **It hears which of your words came to nothing,** once and by name, so it can do something about them or tell you.
- **It no longer says that something is there which isn't.**
- **When the same step is refused twice, it is told the one call that helps,** instead of trying a third time.

## What it does for you

Less waiting for an agent that goes in circles, and more truth in what it says at the end.

## Good to know

- The program does this, not the model, so it works with every size of model.
- **Local agents** are what this update is about.

## Commits in it

- The local agent hears once which words of a wish came to nothing, and no longer says that they are there
- When the local agent gets the same refusal twice, it is told the one call that helps
