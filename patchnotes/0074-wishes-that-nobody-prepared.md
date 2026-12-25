# Update 74: Wishes that nobody prepared

2026-12-25 · follows [update 73](0073-what-a-cut-off-toolset-had-is-kept.md)

## What changed

- **Five new wishes test the local agent,** and nobody prepared the program for them: a smugglers' cave with a hidden store, a wedding in a chapel, a haunted school of wizards, a lighthouse keeper's cottage and a harbor.
- **Each is checked in the saved module,** not by what the model says about itself.
- **The talk is kept,** so one can see where a model went wrong, and mend it for all wishes and not only for this one.

## What it does for you

The local agent gets better at what people really ask for, not at a few examples.

## Good to know

- For people who change the tool: `local_agent\trials.py NAME`. It needs the toolset and a model, and takes some minutes for each wish.
- It only deletes what its own run made.
- **Local agents** are what this is about. A first run with the model qwen3.5:9b made the smugglers' cave with 8 of 8 points right.

## Commits in it

- Trials delete only what their own run made, keep the talk, and know five wishes that nobody prepared
- Trials: a cave is a tileset of a cave, and a candle alone is no lighthouse
- Trials: a module that another program still holds costs no results
- Trials: a box of its own may lie in a hak, and beside a building counts from its edge
