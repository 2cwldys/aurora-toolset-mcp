# Update 141: A release takes your music along

2026-12-25 · follows [update 140](0140-trials-for-a-world-and-a-recipe.md)

## What changed

- **`make_release` takes your own music and portraits along.** On a computer with the game installed, files in your folders `music` and `portraits` counted as a part of the game, so they were left out, and nobody was told.
- **The check of your haks for a release** goes by what other players have, too, and no longer by what lies in your own override folder.

## What it does for you

Your friends hear your music and see your faces.

## Good to know

- Did you make a release before this update, with music or portraits of your own? Make it again.
- Our checks on GitHub have no game, so they couldn't see this. The new test has a pretend one.
- **Local agents** make releases with the same tool.

## Commits in it

- A release takes the user's own music and portraits along, also where the game is installed
