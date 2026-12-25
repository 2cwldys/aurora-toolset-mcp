# Update 82: The preview of own spells

2026-12-25 · follows [update 81](0081-small-mistakes-mended.md)

## What changed

- **`preview` shows your own spells and races again,** now that they are a library.
- **The light of a spell is drawn at the moment you ask for,** and effects that play only once begin again right before the picture is taken.
- **What a spell leaves on the ground** is drawn a little later, once it has spread.

## What it does for you

You see a spell before you make it: what the caster does, what flies, and what happens where it lands.

## Good to know

- The picture shows light and color as the page draws them. Nobody has compared that with the game yet, so look at a finished spell there as well.
- **Local agents** get the same picture from the same tool.

## Commits in it

- Preview of own spells and rules works from the library again, with a test
- Engine: libraries get the number of the preview that is being made
- Engine: a scene can say at which second the light of a spell is drawn
- Engine: what a spell leaves on the ground is drawn as it is after a while, and an unseen browser that never came is started again
- The text of make_rule is shorter
