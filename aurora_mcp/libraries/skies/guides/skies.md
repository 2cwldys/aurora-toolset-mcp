<!-- wiki: 🌌 | Skies of your own | A sky painted from a sentence: two moons, northern lights, a storm over the sea | The world -->
# Skies of your own
`make_sky("a red evening sky with two moons", area="Old Harbor")` paints a sky, and the area has it, with the light, the mist and the weather that belong to it. The user looks up at it on the page first.

- **What the words can say:** a color for the sky, the clouds, the stars and each moon; clouds (few, small, torn, thick, thin, none), storm, rain, snow, mist, ash; how many moons, planets (with rings), comets
  and suns, how large they are, and where ("low in the east"); an eclipse, the milky way, northern lights, falling stars, a rainbow, lightning. A moon is full, half or a sickle.
- **What stands on the horizon:** hills, mountains, woods, the sea, a desert, a moor, a plain, a town, a village, a castle or a volcano. Without a word it is what the area looks like: the sea at a harbor, snowy mountains in the winter.
- **When:** a time in the words ("evening", "by night") holds that hour: there it is always evening then. Without one the sky goes through morning, day, evening and night.
  Each may have its own: `"by day blue with small clouds, by night full of stars with northern lights"`.
- **Changes** for the same area need only what is different: "with three moons", "without clouds", "darker", "the moons bigger", "by night with a comet", "another one". All else stays where it was.
- "only the sky" leaves the light, the mist and the weather of the area as they are, "keep the light" only that.
- `area="everywhere"`, or several names with commas. Inside nobody sees a sky, so rooms and caves are left out, and the answer names them.
- `make_sky("the game's own, a storm", area="Old Harbor")` takes it back, and "no sky" leaves none.
- In the words for a new area it works, too: `mood="a green sky with two moons, dim light, owls"`. A light that they name stays, and all else comes with the sky.

Is a sky of the game enough: clear, storm, winter, desert? Then `shape_terrain` with a `mood` step does it, and players need no hak for it. A new area outside has one of these by itself.
`preview(area="Old Harbor > sky")` looks up at the sky that is there, "Old Harbor > sky, to the west" the other way.

What often goes wrong:
- *Players see no sky, or the old one:* it is in the hak (`my_things`), and players need that one. One picture has 2.8 MB, and a sky with four hours has four.
- *"Overhead" is hardly seen:* players look no higher than straight ahead. Leave the height out, and moons hang where they are seen.
- *It rains under a clear sky:* the words said nothing about the weather, so that of the area stayed. Say "without rain", or "with rain clouds".
- A sky stands still: clouds don't move, and a flash of lightning in it is painted. The rain, the wind and the flashes of the game come on top.
