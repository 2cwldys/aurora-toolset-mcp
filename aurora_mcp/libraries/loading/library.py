"""Loading screens that show the area itself: what this library brings along. strips.py paints them, waiting.py brings them into the module, awaited.py hears of them in a wish"""
import awaited
import demands
import shelf
import strips
import waiting
from PIL import Image
from shelf import Library, bench

here = Library(__file__, "1.0", "the pictures that players see while an area loads: a view of the area itself, or a picture of the user's",
               words=rf"\b{strips.SCREEN}\b", parts=[["a loading screen", rf"\b{strips.SCREEN}\b", "loading_screen(area)"]],
               tries=[("a small chapel with an altar and a priest, with a loading screen of its own by night", {
                   "the priest": lambda old, new: bool(new.who(".*priest")),
                   "a loading screen of its own": lambda old, new: any(int(are.get("LoadScreenID", 0)) and waiting.noted(are) for are in new.areas.values())})])


@here.tool(doing="Paints the loading screen of {area}", whole=True, sees=waiting.seen, takes=strips.heard, adds=True, instead=True, looks=lambda given: False)  # it is shown first in any case
def loading_screen(area: str, how: str = "", picture: str = "", hak: str = "my_things"):
    """What players see while an area loads: a view of the area itself, in a frame like the game's own. area: a name, several with commas, or "everywhere".
    how: "of the throne", "by night", "without people", "with the monsters", "closer", "darker", "like an old painting", "sepia", "with its name", "without frame"; "the game's own" takes it back.
    picture: a file of the user's instead, or one of the game's, such as "Castle03"."""
    said, shown = waiting.given(area, how, picture, hak)
    return ["\n".join(said), *([bench.picture(below(shown))] if shown else [])]


def below(shown):
    """All of them in one picture"""
    whole = Image.new("RGB", (shown[0][1].width, len(shown) * 262 - 6), "#17191f")
    for n, (_, strip) in enumerate(shown):
        whole.paste(strip, (0, n * 262))
    return whole


shelf.LOOSE.append(waiting.loose)
demands.HEARS.append(awaited.hears)
demands.CHECKS.append(awaited.checks)
