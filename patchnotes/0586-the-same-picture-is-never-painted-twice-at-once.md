# Update 586: The same picture is never painted twice at once

2026-12-29 · follows [update 585](0585-an-ambush-wakes-up-as-it-does-in-the-game.md)

## What changed

- **The painter paints each wish once.** In fast mode a picture is begun while the rest is still being built. If the same wish came twice at the same moment, for example after you stopped the agent and it began anew, both were painted.

## What it does for you

A picture takes your graphics card some seconds, and the second one was for nothing.

## Good to know

- **Local agents** Nothing to do: `imagine` waits for the picture that is at work already
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "Models and pictures": look and then take is two steps, and two threads can both have looked
- **Wiki** none: nobody sees it but the graphics card

## Commits in it

- A wish that is asked for twice at the same moment is painted once
