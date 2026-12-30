# Update 629: A harvest festival, a border fort and a small town get their place and their name

2026-12-30 · follows [update 628](0628-people-keep-the-name-you-give-them-and-do-what-you.md)

## What changed

- **A festival gets its village.** *"A harvest festival on the village green of Applewick"* makes Applewick, with a green, and what you name stands on it: a maypole with ribbons, stalls, benches in a ring, a stage.
- **The name you say is the name it gets.** *"Port Elm, a harbor village"* is called Port Elm and is a village at the water. It was a city called Port. *"A winter market in the small town of Hollenfels"* is called Hollenfels.
- **A fort is a place.** *"Fort Kilgore, a border fort in the hills"* is an area in the open with this name, in the tileset of a castle from outside. Without a word about the land around it, a fort stays the inside of one.

## What it does for you

Say *"A harvest festival on the village green of Applewick. In the middle stands a maypole with red and white ribbons"*. The page below has a picture of it.

## Good to know

- No wall is drawn around a fort by itself yet: ask for it as a step.
- *"Two bakery stalls"* are two stalls and no bakeries, and *"a pie contest"* is no pie.
- **Local agents** the place comes first, by `new_area(name=…, rooms=…)`; what is held there comes afterwards. `sites.by_its_name` gives the name
- **Pitfalls** [A harvest festival had no village](../docs/PITFALLS.md)
- **Wiki** feature: [Areas and the land](../aurora_mcp/study/areas.md)

## Commits in it

- A festival on the green gets its village, its maypole and its stalls
- A fort in the hills is a place
- Port Elm is a harbor village and is called Port Elm
- The small town of Hollenfels is called Hollenfels
- A harvest festival on the page about areas, with its picture and its sentence
