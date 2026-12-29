# Update 604: Hex brings its speech model by itself

2026-12-29 · follows [update 603](0603-how-far-a-long-wish-comes-without-any-model.md)

## What changed

- **Hex is ready as soon as it is installed.** Its speech model comes by itself right after its setup, and beside the box you see how far it is. Before, you had to open Hex once.
- **A silent recording says "Hex heard no words"** and no longer that something went wrong.

## What it does for you

Press the microphone, say yes once, go through its setup, and speak.

## Good to know

- The model for English is 731 MB. For other languages you choose another one in Hex.
- Which version of Hex is here is found now, so `install_hex.cmd --newer` works.
- **Local agents** nothing to do
- **Pitfalls** [A program that ends with a fault may only have nothing to say](../docs/PITFALLS.md#other-programs)
- **Wiki** small: [Speak instead of typing](../aurora_mcp/study/speak.md)

## Commits in it

- Hex as it really is: silence is no fault, its version is found, and its speech model comes by itself
