# Update 178: Helpers can draft, and never reach your module

2026-12-25 · follows [update 177](0177-the-agent-says-how-far-it-is.md)

## What changed

- **Another agent can draft beside yours,** such as a local model that does a part of a wish. All it makes is only shown, in the same preview, and you say yes to all of it together.
- **It stays in the areas it was given.** What needs the toolset, or changes more than that, is refused.
- **Your own agent goes first,** and nothing is made while a helper is still at work on that preview.

## What it does for you

This is the ground for giving small work to your local model while a bigger one keeps the overview.

## Good to know

- There is no word for it yet: the part that hands out work is made next.
- **For makers of libraries:** a tool can say that it only looks, or that others go on beside it. See *Helpers* in [docs/ENGINE.md](../docs/ENGINE.md).
- **Local agents** are the helpers here, and use the same tools through the same server.

## Commits in it

- Engine: others can draft beside the user's agent, and never reach the module
