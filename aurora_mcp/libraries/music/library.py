"""Music of one's own: what this library brings along. styles.py reads what kind of tune is wished, dayparts.py when it plays, composer.py writes its notes, sheet.py draws them for the
page, instruments.py plays them, playing.py brings it into the areas, and hoped.py hears of it in a wish"""
import hoped
import demands
import musical
import playing
from shelf import Library

here = Library(__file__, "1.0", "music of one's own for areas: a tune composed from words, or a file of the user's, by day, by night and in fights",
               words=rf"\b{musical.SOUNDS}\b", parts=[["music of its own", musical.OWN.pattern, "make_music, the area"]],
               alive=["music of its own", "make_music"],
               tries=[("a small tavern with an innkeeper and merry music of its own, played by a fiddle and a drum", {
                   "the innkeeper": lambda old, new: bool(new.who(".*innkeeper")),
                   "music of its own": lambda old, new: any(playing.plays_own(demands.opened(data)) for name, data in new.files.items() if name.endswith(".git"))})])


@here.tool(doing="Makes music: {what}", whole=True, sees=playing.seen, takes=playing.heard, looks=lambda given: False)  # it is heard first in any case
def make_music(what: str, area: str = "", hak: str = "my_things"):
    """Music of its own for an area: "a merry tavern dance with a fiddle", "by night: a quiet lute", or a file of the user's.

    Several at once: "by day a merry dance, by night a quiet lute, and war drums in a fight". What can be said: the kind of place or scene, sad, merry, slow, fast, who plays (lute, harp, flute, fiddle, horns, choir,
    organ, bagpipe, drums ..), without somebody, "two minutes long", "without a pause". Then for the same area: "another one", "slower by night", "with a flute" change what plays there; "the game's own" takes it back.
    area: a name, several with commas, or "everywhere"; without it the music is only made. A file: its whole path, .mp3 or .wav, "C:/music/inn.mp3, by night".
    One of the game's pieces without a word about who plays: shape_terrain with "mood"."""
    return playing.given(what, area, hak)


demands.WHOLE.append(hoped.hears)  # the harp in "a quiet harp by night" is no thing to be built
demands.CHECKS.append(hoped.checks)
