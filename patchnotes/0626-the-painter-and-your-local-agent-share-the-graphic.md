# Update 626: The painter and your local agent share the graphics card

2026-12-29 · follows [update 625](0625-a-missing-wall-a-walk-that-goes-backwards-and-one.md)

## What changed

- **Both stay if both have room.** While a picture is painted or a natural voice speaks, your local agent goes on at the same time. Before, it always had to leave the graphics card first and be loaded again afterwards. That needs a card with about 20 GB, or a small model.
- **If they don't fit, they take turns**, as before. On a card with 16 GB and the model for it that is what happens. Nobody has to set anything: how much a picture of each size needs is measured on your own card and remembered.
- **You see who is at work.** The line below the picture in our own toolset says what is painted or spoken just now, and whether your local agent goes on beside it or waits.

## What it does for you

Turn on *Image help*, open the local agent and our own toolset, and wish for a sword after a picture. The line below the picture says what the painter does.

## Good to know

- The first picture of a size always gets the card alone, for only then can be measured what it needs.
- 3 GB have to be left over, for Windows doesn't give all of the card to programs. If it gets too tight all the same, the picture is painted once more alone.
- The memory is read from the driver of an NVIDIA card on Windows. On other computers they take turns.
- **Local agents** nothing to do: a local model waits by itself, and `turns.CARD` is still one place. A new tool that needs the card does it with `on_the_card`, see docs/ENGINE.md
- **Pitfalls** [A model leaves the graphics card, and its room is waited for in vain](../docs/PITFALLS.md)
- **Wiki** feature: [Pictures before models](../aurora_mcp/libraries/pictures/study/pictures.md)

## Commits in it

- The painter and the local model share the graphics card, and the window says who works on it
