# Update 272: The local model stops at once

2026-12-25 · follows [update 271](0271-openings-cracks-and-tips-of-a-sculpture-go-where-y.md)

## What changed

- **When you start a game,** the graphics card is free at once. Before, a model that had just been asked something kept it until its next word, and that could take a minute.
- **Esc stops at once, too,** also while the model is still loading or reading.

## What it does for you

Your game gets the whole graphics card from the start.

## Good to know

- It asks for the stop ten times a second.
- **Local agents** lose nothing: what was made is saved, and you go on with your next sentence.
- **Pitfalls** why nobody else can wake a program that waits for an answer on Windows stands in [the list](../docs/PITFALLS.md) now.

## Commits in it

- The local model stops at once when a game begins or Esc is pressed, also before its first word
