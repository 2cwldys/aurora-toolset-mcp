# Update 328: What somebody wears stands around them, each thing with its picture

2026-12-26 · follows [update 327](0327-the-goblins-fit-the-level-too-and-not-only-their-c.md)

<!-- together: the engine draws a plan of places, and the library says what lies in them -->

## What changed

<div align="center">
<img src="../docs/images/armor_plan.webp" alt="The knight Aldric in the middle of the preview page, and around the figure a picture of each thing: winged helmet, amulet like a sun, plate, belt with pouches, longsword, gold ring, boots with spurs, blue cloak, clawed gauntlets, large shield, ring with a ruby. The places for arrows, bolts and bullets are gray" width="90%">
</div>

- **The preview page shows all that somebody wears at one glance.** The figure stands in the middle, and around it helmet, amulet, armor, belt, weapon, rings, boots, cloak, gloves, shield, arrows: each thing with its picture and its name. Before, you had to open one thing after the other from the list.
- **A click shows that thing alone**, with its colors, what it does in the words of the game, and whether others see it on the body. *Back to Aldric* leads back.
- **An empty place is gray and says so**, and what you could ask for: "Nothing is here. Say to your agent: 'a belt with pouches'."
- **It works for everybody:** for somebody who is only shown so far, and for whoever stands in your module already. In a small window the things lie beside the figure, as in the game's own inventory. On the page for the phone the places have numbers, and below stands what they mean.
- **Things without a model look as they do in the game.** All boots had the same picture on the page, and an amulet was as wide as it is tall. Now boots, potions, gloves, belts, rings and cloaks are put together from their own parts, in their own colors and proportions.

## What it does for you

You see at a glance what is still missing, and you can look at each thing closely before you say yes.

## Good to know

- **Local agents** have nothing to learn, and Claude neither: `preview` and `make_person` show it by themselves. It takes less than a tenth of a second.
- A wolf or a troll that carries nothing has no such places.
- **Mended on the way:** a click on a sword of the game said "It is not there any more", for the list only had what your module has.
- **For builders of libraries:** the engine knows no helmet. A library fills the new hook `scenes.PLANS` with places, pictures and words, see docs/ENGINE.md.
- **Not seen yet:** the page with an open toolset beside it. It was tried with the installed game on paper, in both servers of the page and in a real browser, in four sizes of the window.
- **Pitfalls** four, each with a test: in docs/PITFALLS.md under "Shown first, then made", "Models and pictures" and "On paper, kept results and tests".
- **Wiki** feature: [Armor, coats and cloaks](../aurora_mcp/libraries/equipment/study/armor.md)

## Commits in it

- Engine: a thing without a model is shown as it lies in the inventory, boots from their own parts
- Engine: the preview page can lay out what belongs to somebody around them, and a click shows one thing alone
- The preview page shows what somebody wears around them, each thing with its picture
