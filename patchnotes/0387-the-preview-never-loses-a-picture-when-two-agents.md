# Update 387: The preview never loses a picture when two agents draw at once

2026-12-27 · follows [update 386](0386-morning-stars-with-real-spikes-maces-with-blades-s.md)

## What changed

- **Every picture arrives.** The preview is drawn by a browser that nobody sees. Now and then it started and never reached the page, mostly on a busy computer, and the picture was waited for in vain. It makes room for another one now.
- **A picture is never seen half written.** Whoever reads the old one while the new one comes gets the old one whole. On a slow computer it could be empty before.
- **A slow one keeps its time.** The page says when its browser has come. One that came and draws slowly isn't ended.

## What it does for you

Two agents can take their pictures at the same moment, and neither has to ask twice.

## Good to know

- It showed on GitHub: one of six pictures was missing, and the check was red.
- **Local agents** get their pictures the same way.
- **Pitfalls** two are new in [the list](../docs/PITFALLS.md): the unseen browser runs, and still no picture comes; and a picture that is empty for a moment.
- **Wiki** none: nothing that one can see works in another way.

## Commits in it

- A browser that runs and never reaches the page makes room for another one
- A new picture waits for whoever is reading the old one
