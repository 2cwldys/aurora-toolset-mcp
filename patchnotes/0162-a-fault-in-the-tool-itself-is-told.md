# Update 162: A fault in the tool itself is told

2026-12-25 · follows [update 161](0161-players-begin-where-you-saw-it.md)

## What changed

- **A mistake in this tool's own code is told as what it is.** Until now such a mistake looked like something that only the toolset can do: the preview said there was nothing to see, and nobody heard of it.
- Now the agent tells you its kind and its words, and that it is worth an issue on GitHub. After your yes it is still tried in the toolset.

## What it does for you

You know when it is the tool and not your wish. And a fault that is told gets mended.

## Good to know

- In our own tests and kept wishes such a fault stops everything, so it can't reach an update unseen.
- **Local agents** tell it the same way.

## Commits in it

- Engine: a fault in a tool's own code is told as one, and is no longer taken for something that can't be shown
