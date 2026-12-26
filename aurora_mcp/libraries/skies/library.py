"""Skies of one's own: what this library brings along. heaven.py reads what a sentence says about a sky, brush.py paints it with shading.py, dome.py, moons.py and horizon.py, skies.py brings it over the
areas, and aloft.py hears of it in a wish"""
import aloft
import demands
import skies
from shelf import Library

here = Library(__file__, "1.0", "skies of one's own, painted from a sentence", words=rf"\b(?:{aloft.SKY}|moons?|planets?|comets?|{aloft.NAMED})\b", parts=[["a sky of its own", aloft.OWN.pattern, "make_sky, the area"]],
               alive=["a sky of its own", "make_sky"],
               tries=[("a meadow with an old shepherd under a red evening sky with two moons", {
                   "the shepherd": lambda old, new: bool(new.who(".*shepherd")),
                   "a sky of its own": lambda old, new: any(int(demands.opened(data).get("SkyBox", 0)) >= len(aloft.moods.table("skyboxes")) for name, data in new.files.items() if name.endswith(".are"))})])


@here.tool(doing="Paints the sky: {what}", whole=True, sees=skies.seen, takes=aloft.heard, instead=True, onward=skies.onward, looks=lambda given: False)  # it is shown first in any case
def make_sky(what: str, area: str = "", hak: str = "my_things"):
    """A sky of its own over an area, painted from a sentence: "a red evening sky with two moons", "a storm over the harbor with lightning".

    What can be said: morning, day, evening or night, or several: "by day blue with small clouds, by night northern lights"; colors of the sky, the clouds, the stars and the moons; how many moons, planets (with rings),
    comets, suns; an eclipse, the milky way, falling stars, a rainbow; clouds, storm, rain, snow, mist; what stands on the horizon: hills, mountains, woods, the sea, a desert, a town, a village, a castle, a volcano.
    The area gets the light, the mist and the weather that belong to it; "only the sky" leaves them, "keep the light" that alone. Then for the same area: "with three moons", "darker", "without clouds", "another one" change it.
    "the game's own, a storm" or "no sky" takes it away.
    area: a name, several with commas, or "everywhere"; without it the sky is only painted. Skies of the game without anything special: shape_terrain with "mood"."""
    return skies.given(what, area, hak)


demands.WHOLE.append(aloft.hears)
demands.CHECKS.append(aloft.checks)
