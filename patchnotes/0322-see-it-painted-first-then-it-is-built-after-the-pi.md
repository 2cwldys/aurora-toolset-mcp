# Update 322: See it painted first, then it is built after the picture you take

2026-12-26 · follows [update 321](0321-the-wiki-follows-by-itself-whoever-merges-and-howe.md)

## What changed

<div align="center">
<img src="../docs/images/imagine_tower.webp" alt="At the left a painted wooden tower with snow on its roof and four curved horns, at the right the same tower as a model on a snowy clearing, with an elf before it" width="100%">
</div>

- **Image help.** *"A watchtower of the elves on a snowy pass"*: a few pictures are painted first, by Stable Diffusion on your own computer. You press **Take this one**, and the tower is built after that picture. It works for weapons, armor, things, creatures, buildings, rooms, landscapes and signs.
- **It is off until you want it.** Beside a preview the page asks once, in a small card: **Yes, paint some**, **Not now** or **Don't ask again**. After a no the switch **Image help** stays at the top of the page, so you can change your mind any time. In fast mode nobody asks.
- **It goes by things of the game.** *"A chest like the game's own, but of black iron with a skull"* keeps the build of the game's chest and gets another dress. A picture of yours works, too, and so does an area that you have built.
- **It knows this game.** Your words go to the painter together with what a modeler needs to see: the whole thing, from the side or a corner, on plain ground, in the look of the world where it will stand.
- **Your computer stays yours.** The painter and your local model take turns on the graphics card, and beside a game nothing is painted. Three pictures took about half a minute on an RTX 5060 Ti. Nothing you write leaves your computer.

## What it does for you

You and your agent see the same thing before anything is built. A picture costs half a minute. A tower that you didn't mean costs much more.

## Good to know

- The painter is fetched once, after your yes: 7.2 GB, or 5.3 GB for a graphics card with less than 10 GB. It needs one with at least 4 GB.
- It helps to see a look, and it isn't the model. Ivy, thin chains and small writing often stay behind: a model of this game has some hundred faces.
- It doesn't know every word. It painted flowers for *barnacles*. Say then what it should look like.
- Nobody naked is painted, and a full helmet hides the face. Real people aren't painted either: your agent has to keep to that, for a program can't know every name.
- Tried on Windows with one graphics card of NVIDIA. On Linux it goes through Wine, and nobody has tried that yet.
- **Local agents** use it in the same way as Claude: `imagine`, after your yes.
- **Pitfalls** several new entries under "Models and pictures" and "On paper, kept results and tests" in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [Pictures before models](../aurora_mcp/libraries/pictures/study/pictures.md)

## Commits in it

- Pictures before models: the painter of this computer, its offer on the preview page, and the choice
- Pictures before models are tried with a pretend painter
- Image help has its own install scripts, its card and its pictures are tried in a real browser, and the local agent's model leaves the graphics card to the painter
- Image help is explained: to agents in a guide, to people in the pages on using it, the local agent and safety
- No line stands above the first card beside a preview
- What something is made of counts more than the picture it goes by
- The card that offers something stands at the left, where it covers nothing
- The wiki shows pictures before models, natural voices, and what can be fetched besides
- On paper nobody is asked whether they want another program
- Pictures first: a kept result of its own, dark iron is gray, and the page always gets its list of areas
