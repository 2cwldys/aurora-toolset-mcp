"""Pictures before models: what this library brings along. wording.py turns the user's words into words for the painter, painting.py has it paint, lets the user take one or change one by words, glimpse.py says what
is on it. reshaped.py makes a part of the picture bigger or longer without a painter, backdrop.py takes the ground away, and carved.py and modeled.py build a weapon or a shield after the picture itself"""
import demands
import modeled
import painting
import pictured
import scenes
import shelf
from shelf import Library, Net, Offer, bench

here = Library(__file__, "1.0", "pictures of how something could look before it is made: a painter on this computer paints some, and the user takes one",
               words=r"\b(?:imagine|(?:paint|draw|show) (?:me )?(?:some |a few |three |a )?(?:pictures?|images?|sketch(?:es)?|ideas?)|concept art|image help|stable diffusion|sketch(?:es)?|how (?:it|that|this) (?:could|might|would) look)\b",
               parts=[["pictures first", r"\b(?:pictures? (?:first|before)|sketch(?:es)?|concept art|image help)\b", "imagine(\"the user's words for it\")"]],
               settings={painting.SETTING: ({"ask": "it is off, and the preview page asks once in a talk whether you want it", "on": "before something gets a look of its own, some pictures are painted and you take one",
                                             "off": "no pictures, and no question about it"}, "Pictures from a painter on this computer before a model is made. The switch Image help on the preview page changes this, too"),
                         painting.UPDATES: ({"on": "once a week it looks for a newer painter, tries it, and takes it only if it paints as well", "off": "it stays as it is"}, "Whether that painter keeps itself up to date")},
               online={painting.NET: Net("fetch the painter", "fetch the painter for image help once, 5 to 8 GB, and look once a week for a newer one",
                                         "The Aurora agent wants to fetch the painter for image help from github.com and huggingface.co, 5 to 8 GB, once. It works on your computer, and nothing you say is sent anywhere. Is that all right?",
                                         instead="what can be made without a picture")},
               traps={"imagine": "what = ALL the user's words for the thing. After they took a picture: make_thing with the same words builds a weapon or shield after it by itself. All else: proportions first, then parts, then colors"})
shelf.OFFERS.append(Offer(painting.SETTING, "Image help", "Before something gets a look of its own, some pictures of it are painted on your computer, and you take the one you like.",
                          painting.fits, "Yes, paint some", painting.then))
shelf.NEWS.append(painting.PAINTER.told)
shelf.MAKERS.append(modeled.MAKER)
scenes.AFTER.append(modeled.shown_beside)
demands.WHOLE.append(pictured.hears)
demands.CHECKS.append(pictured.checks)


@here.tool(asks=(painting.NET, lambda given: painting.wants_it(given)), looks=True, beside=True, doing="Paints how it could look: {what}", ahead=lambda given: painting.ahead(**given))
def imagine(what: str = "", like: str = "", place: str = "", different: str = "", many: int = 3, take: int = 0):
    """Paint how something could look BEFORE you make it. The user takes one, or has one changed as often as they like: imagine("a dwarven war hammer with glowing runes"). Then make_thing builds a weapon or shield
    after that very picture by itself, all else you build after it. Only if image help is on: guide("pictures").

    what: ALL of the user's words for it: a weapon, armor, a thing, a creature, a building, a room, a landscape, a sign, or the surface of a floor, wall or road.
    like: what it goes by: a picture file of the user's, the name of a thing, creature or model of the game ("Chest"), or an area of the open module, for its build and proportions.
    place: where it belongs, the name of a tileset or words: "Drow Interior", "a snowy pass".
    different: what shall be otherwise, in their words. With take=2 exactly that picture is changed, with like=FILE that one of theirs, without both others are painted.
    take: the number of the one that they took, or want changed, if they said it in the chat.
    The answer says in numbers and words what is on the picture, also for a model that sees none."""
    text, *shown = painting.imagined(what, like, place, different, many, take)
    return [text, *map(bench.picture, shown)]
