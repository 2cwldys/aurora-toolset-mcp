"""From the user's words to the words for the painter: what it is, how it has to be shown so that somebody can model after it, and how such things look in the world of this game.
What the user said stands first and is never changed. The tables hold what it knows: something new is one more line in them"""
import re
from typing import NamedTuple

import paintbox

class Kind(NamedTuple):
    name: str
    words: str  # what the user calls it
    view: str   # how it is shown
    shape: str = "square"  # or wide, tall
    alone: bool = True  # on a plain ground, so that its outline can be read
    parts: str = ""  # what one looks for on it, for the agent that models it


# The first that fits counts. A helmet stands before the armor, for it hides the face: nobody's likeness is painted
KINDS = (
    Kind("helmet", r"helm(?:et)?s?|hoods? of mail|great ?helms?", "a closed helmet that covers the whole face, alone, turned a little to the side", parts="crest, visor, rim, neck guard"),
    Kind("shield", r"shields?|bucklers?", "the shield alone, straight from the front", parts="outline, boss, rim, emblem"),
    Kind("armor", r"armou?rs?|(?:chain|scale|plate|splint|banded|studded)(?: ?mail)?|breastplates?|cuirass(?:es)?|robes?|gowns?|dress(?:es)?|coats?|tunics?|cloaks?|capes?|vestments?|uniforms?|outfits?|clothes|clothing|garments?|boots?|gauntlets?|gloves?|belts?",
         "worn by a gray tailor's dummy with a blank head, the whole figure from head to toe, straight from the front", "tall", parts="shoulders, chest, belt, arms, legs, and where one material ends and the next begins"),
    Kind("weapon", r"swords?|blades?|daggers?|kni(?:fe|ves)|axes?|battle ?axes?|hammers?|maces?|clubs?|flails?|morning ?stars?|spears?|halberds?|glaives?|scythes?|pole ?arms?|lances?|tridents?|sta(?:ff|ves)|wands?|rods?|bows?|crossbows?|slings?|whips?|kukris?|sickles?|scimitars?|rapiers?|katanas?|quivers?|arrows?|bolts?",
         "the whole weapon from end to end, lying flat, seen straight from its side", "wide", parts="head or blade, guard, grip, pommel"),
    Kind("flat", r"signs?|sign ?boards?|banners?|flags?|tapestr(?:y|ies)|carpets?|rugs?|paintings?|emblems?|crests?|heraldry|coats? of arms|runes?|maps?|posters?|murals?|mosaics?|stained glass|windows?|labels?|playing cards?",
         "only its flat face, straight from the front, filling the whole picture", parts="its motif, its border, two or three main colors"),
    Kind("creature", r"creatures?|monsters?|beasts?|dragons?|wyverns?|demons?|devils?|golems?|elementals?|undead|skeletons?|zombies?|spiders?|wol(?:f|ves)|bears?|horses?|serpents?|snakes?|trolls?|ogres?|giants?|hydras?|griffins?|griffons?|hounds?|birds?|insects?|beetles?",
         "the whole creature, standing, seen from its side and a little from the front", parts="how the body stands, head, limbs, tail, spikes or wings"),
    Kind("person", r"m[ae]n|wom[ae]n|people|persons?|figures?|knights?|warriors?|guards?|soldiers?|rangers?|priests?|priestess(?:es)?|monks?|wizards?|witch(?:es)?|mages?|sorcerers?|sorceress(?:es)?|thie(?:f|ves)|rogues?|bards?|kings?|queens?|nobles?|merchants?|innkeepers?|peasants?|farmers?|smiths?|hunters?|elders?|dwar(?:f|ves)|el(?:f|ves)|halflings?|gnomes?|orcs?|goblins?|children|child",
         "the whole figure from head to toe, fully clothed, standing still, straight from the front", "tall", parts="what they wear from top to bottom, its colors, and what they carry"),
    Kind("room", r"rooms?|halls?|chambers?|interiors?|taprooms?|taverns? inside|kitchens?|cellars?|cr[yi]pts?|tombs?|dungeons?|corridors?|librar(?:y|ies)|throne rooms?|studies|laborator(?:y|ies)|caves?|caverns?|mines?|sewers?|vaults?|prisons?|cells?",
         "as somebody sees it who stands in its door, at the height of their eyes", "wide", False, "how walls meet the ceiling, pillars, floor, where the light comes from"),
    Kind("building", r"buildings?|(?:\w*[a-z])?houses?|huts?|cottages?|inns?|taverns?|(?:\w*[a-z])?towers?|castles?|keeps?|fort(?:s|ress(?:es)?)?|temples?|shrines?|chapels?|church(?:es)?|cathedrals?|(?:\w*[a-z])?mills?|smith(?:y|ies)|barns?|stables?|gates?|bridges?|walls?|palaces?|manors?|ruins?|pyramids?|monaster(?:y|ies)|tents?|ships?",
         "the whole building, seen from one corner and a little from above", parts="its footprint, the number of floors, roof, door, windows, where stone ends and timber begins"),
    Kind("land", r"landscapes?|forests?|woods?|swamps?|marsh(?:es)?|villages?|towns?|cit(?:y|ies)|streets?|market(?:s| ?places?)?|harbou?rs?|ports?|docks?|coasts?|beach(?:es)?|islands?|deserts?|mountains?|valleys?|fields?|gardens?|graveyards?|cemeter(?:y|ies)|parks?|camps?|roads?|rivers?|lakes?",
         "as a traveler sees it who comes along the way, at the height of their eyes", "wide", False, "what stands near and far, ground, light, the two or three buildings that make it special"),
    Kind("thing", r"", "the whole thing alone, seen from one corner and a little from above", parts="its largest shape, what is put onto that, and what each part is made of"))

# How the peoples of this world build and forge. Said in shapes and materials, for that is what a painter and a modeler can use
PEOPLES = {
    r"dwar(?:f|ves|fs|ven|vish)": "broad, low and heavy, squared stone and thick iron, straight bands with angular knots, bronze rivets",
    r"dark el(?:f|ves|ven)|drow": "black stone and dark steel, sharp curves like the legs of a spider, webs, a faint violet glow",
    r"el(?:f|ves|ven|vish)": "slender and curved, pointed arches, leaves and vines, pale wood and silver",
    r"half-?orcs?|orc(?:s|ish)?": "crude and strong, rough iron and raw hide, spikes and tusks, everything lashed together",
    r"goblins?|kobolds?": "small and crooked, scrap wood, bone and rope, badly patched",
    r"gnom(?:e|es|ish)": "clever and round, polished brass, cogs, warm wood",
    r"halflings?": "small, neat and round, round doors, honey-colored wood, brass knobs",
    r"giants?": "huge and plain, whole tree trunks and unhewn rock",
    r"undead|necromancers?|lich(?:es)?|vampires?": "old bone and cracked dark stone, tarnished silver, candle stumps, faded red cloth",
    r"demon(?:s|ic)?|devils?|infernal|abyssal|hell": "blackened iron and dark red stone, horns and hooks, cracks that glow like embers",
    r"celestial|holy|angel(?:s|ic)?|paladins?": "white marble and gold, sun rays, clear simple lines",
    r"barbarians?|northern|norse|vikings?": "dark timber, carved heads of beasts, fur and iron, snow",
    r"pirates?|sailors?": "planks bleached by salt, tarred rope, patched canvas, green copper",
    r"desert|nomads?": "sandstone and mud brick, domes, wooden lattices, blue tiles",
    r"wizards?|mages?|arcane|sorcerers?": "smooth dark wood and brass, star charts, glass and crystals, a soft blue light",
    r"druid(?:s|ic)?|fey|fair(?:y|ies)": "grown rather than built, roots, moss and mushrooms, soft green light"}

# How the ground of the game looks where it shall stand, by words in the names of its tilesets
PLACES = {
    r"drow|underdark": "deep under the earth, black rock, glowing mushrooms",
    r"castle interior|palace": "a castle inside, dressed gray stone, red carpets, banners, wrought iron candle stands",
    r"city interior|house": "a town house inside, plaster between dark beams, floor boards, a hearth",
    r"fort": "a border fort, rough stone and heavy planks, weapon racks",
    r"crypt|barrow|tomb": "a crypt, worn gray stone, niches with bones, dust and candle light",
    r"sewer": "a sewer, wet brick vaults, green water, iron grates",
    r"mine|cavern|cave": "a cave of brown rock with wooden props and lanterns",
    r"dungeon": "a dungeon, large gray blocks, iron-bound doors, torches",
    r"steam": "halls of riveted copper plates, pipes and cogs",
    r"ruin": "a ruin, broken columns, ivy, light through the open roof",
    r"desert": "a desert, sandstone walls, hard sun",
    r"winter|frozen|ice|snow": "deep snow, icicles, a cold low sun",
    r"tropic|jungle": "a warm coast with palms, bright light",
    r"sea|ship": "at the sea, weathered planks and ropes",
    r"forest|wood": "a dense old forest, moss and ferns, light between the trunks",
    r"rural|village|farm": "farmland, low stone walls, thatch and timber",
    r"city|town": "a medieval town, cobbled street, half-timbered houses, slate roofs"}

LOOKS = "In the style of a high fantasy role-playing game of the early 2000s: sturdy simple shapes that can be built from few polygons, painted surfaces with worn edges, nothing modern."
PLAIN = "Plain light gray background, soft even light, nothing else in the picture, no text."
OPEN = "No people, no text."
NEVER = re.compile(r"\b(?:nudes?|naked|topless|undressed|unclothed|erotic\w*|sex(?:y|ual\w*)?|porn\w*|lingerie|fetish\w*|genital\w*|nipples?|breasts?)\b", re.I)


def fits(pattern, words):
    return bool(pattern and re.search(rf"\b(?:{pattern})\b", words, re.I))


def last_of(pattern, words):
    """Where the last word of this kind stands: in "a tavern sign" it is the sign, and in "a dragon helmet" the helmet"""
    return max((found.end() for found in re.finditer(rf"\b(?:{pattern})\b", words, re.I)), default=-1) if pattern else -1


def head_of(words):
    """The thing itself, without what it has, wears or stands in: "a shield with a dragon on it" is a shield"""
    return re.split(r"\s+(?:with|of|that|which|who|in|on|at|for|from|like|made|carrying|holding|wearing|under|over|beside|near|and)\b|[,.;:(]", words.strip(), maxsplit=1)[0]


def kind_of(words):
    """The Kind that is meant"""
    for some in (head_of(words), words):
        ends = [(last_of(kind.words, some), -n, kind) for n, kind in enumerate(KINDS)]
        if (best := max(ends))[0] >= 0:
            return best[2]
    return KINDS[-1]


def refused(words):
    """Why this isn't painted, or "" """
    return "No pictures of naked people or of sexual things are painted here. Say what they wear." if NEVER.search(words) else ""


def stuff_of(what):
    """What all of it is made of, if the words say so before they come to its parts: "a chest of black iron with a skull", and not the moss on the back of a wolf"""
    head = re.split(r"\b(?:with|on|in|who|that|which|and|covered|under|beside)\b", what, maxsplit=1)[0]
    return next((said for _, _, said in paintbox.materials_in(head.lower())), "")


def asked_for(what, place="", different="", like=False):
    """The words for the painter. what: the user's own, place: the name of a tileset or words for where it stands, different: what they want otherwise than on the last pictures, like: whether it
    gets a picture to go by"""
    what, kind = " ".join(what.split()).strip(" .") or "a thing", kind_of(what)
    out = [f"{what[:1].upper()}{what[1:]}."]
    if different.strip():
        out.append(f"{' '.join(different.split()).strip(' .')}.")
    if like:
        stuff = stuff_of(what)  # without this a chest of black iron stayed as wooden as the one on the picture
        out.append("It has the build and the proportions of the thing on the given picture, but its own look." + (f" Every part of it is made of {stuff} now, and nothing is left of the old material and its colors." if stuff else ""))
    out.append(f"Shown is {kind.view}." if not kind.alone or kind.name == "flat" else f"Shown is {kind.view}, all of it inside the picture.")
    out += [f"{style[:1].upper()}{style[1:]}." for style in [next((style for pattern, style in PEOPLES.items() if fits(pattern, what)), "")] if style]
    if place.strip():
        around = next((look for pattern, look in PLACES.items() if fits(rf"\w*(?:{pattern})\w*", place)), place.strip())
        out.append(f"It belongs into this place: {around}." if kind.alone else f"The place: {around}.")
    return " ".join([*out, LOOKS, OPEN if not kind.alone or kind.name == "flat" else PLAIN])
