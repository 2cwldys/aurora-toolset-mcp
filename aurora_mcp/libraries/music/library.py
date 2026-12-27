"""Music of one's own: what this library brings along. styles.py reads what kind of tune is wished, dayparts.py when it plays, composer.py writes its notes, sheet.py draws them for the
page, instruments.py plays them with computed instruments and recorded.py with real ones, which soundfont.py reads and recordings.py finds. playing.py brings it into the areas, and hoped.py hears of it in a wish"""
import hoped
import demands
import musical
import playing
import recordings
import shelf
from shelf import Library, Net, Offer

here = Library(__file__, "1.0", "music of one's own for areas: a tune composed from words, or a file of the user's, by day, by night and in fights",
               words=rf"\b{musical.SOUNDS}\b", parts=[["music of its own", musical.OWN.pattern, "make_music, the area"]],
               alive=["music of its own", "make_music"],
               settings={recordings.SETTING: ({"ask": "real, recorded instruments play as soon as they are here, and the preview page asks once in a talk whether you want them", "on": "real, recorded instruments",
                                               "off": "computed instruments, and no question about it"}, "What plays the music that is made from words. The switch Real instruments on the preview page changes this, too")},
               online={recordings.NET: Net("fetch the instruments", "fetch real, recorded instruments once, 32 MB",
                                           "The Aurora agent wants to fetch recorded instruments, GeneralUser GS by S. Christian Collins, from raw.githubusercontent.com, 32 MB, once. They are free for any music and play on your computer, and nothing "
                                           "you write is sent anywhere. Is that all right?", instead="computed instruments")},
               tries=[("a small tavern with an innkeeper and merry music of its own, played by a fiddle and a drum", {
                   "the innkeeper": lambda old, new: bool(new.who(".*innkeeper")),
                   "music of its own": lambda old, new: any(playing.plays_own(demands.opened(data)) for name, data in new.files.items() if name.endswith(".git"))})])


shelf.OFFERS.append(Offer(recordings.SETTING, "Real instruments", "Music from words is played with real, recorded instruments. A chiptune and dungeon synth stay as they are.", recordings.offered, "Yes, fetch them", recordings.wanted))


@here.tool(asks=(recordings.NET, lambda given: recordings.lacking()), doing="Makes music: {what}", whole=True, sees=playing.seen, takes=playing.heard, goes_by=lambda given: recordings.now(),
           looks=lambda given: recordings.lacking())  # it is heard first in any case, unless the instruments are still to come: then it only says so
def make_music(what: str, area: str = "", hak: str = "my_things"):
    """Music of its own for an area: "a merry tavern dance with a fiddle", "by night: a quiet lute", or a file of the user's.

    Several at once: "by day a merry dance, by night a quiet lute, and war drums in a fight". What can be said: the kind of place or scene, sad, merry, slow, fast, who plays (lute, harp, flute, fiddle, horns, choir,
    organ, bagpipe, drums ..), without somebody, "a chiptune", "dungeon synth", "without the recordings", "two minutes long", "without a pause". Then for the same area: "another one", "slower by night", "with a flute" change what plays there; "the game's own" takes it back.
    area: a name, several with commas, or "everywhere"; without it the music is only made. A file: its whole path, .mp3 or .wav, "C:/music/inn.mp3, by night".
    One of the game's pieces without a word about who plays: shape_terrain with "mood"."""
    return playing.given(what, area, hak)


demands.WHOLE.append(hoped.hears)  # the harp in "a quiet harp by night" is no thing to be built
demands.CHECKS.append(hoped.checks)
