"""From a plain sentence to a thing: "a box, black metal, with an X lattice" -> its shape, materials, pattern and size, and then a model with its picture.
The shapes are in recipes.py, materials and patterns in paintbox.py, the bodies in shapebox.py."""
import difflib
import math
import re
from collections import namedtuple

import enclosing
import filled
import furniture
import glb
import nearest
import paintbox
import recipes
import ruined
import shapebox
import shelf
import statues
import worlds
from naming import MANY

Wish = namedtuple("Wish", "shape main trim light lit other patterns fine size use solid unused says called goods", defaults=("", "", ""))  # light: what the patterns in lit glow in; other: the second
# color of stripes; says: what is written on it
SAYS = re.compile(r"""[,;]?\s*\b(?:(?:that |which |it )?(?:says?|reads?|saying|reading)|(?:with|has|having|bearing|carrying) (?:the |an? |some )?((?:[a-z]+ ){0,3}?)(?:words?|text|name|inscription|writing|letters?|"""
                  r"""lettering)(?: (?:on it|of|that says|saying|reading))?|inscribed(?: with)?|labell?ed|written on it|pointing to(?: the)?)\s*:?\s*(?:["“«]([^"”»]+)["”»]|'(.+)'(?!\w)|((?-i:[A-Z])(?:[^,;.]|,(?= (?:and )?(?-i:[A-Z])))*))""", re.I)
FIRE = r"flames?|fire|light|glow|coals?|embers?|eyes?"
RIBBONS = re.compile(r"\bwith\s+(?P<first>(?:[\w-]+(?:\s*,\s*|\s+and\s+|\s+)){0,6}?)ribbons?\b(?:\s+in\s+(?P<last>[\w-]+(?:(?:\s*,\s*|\s+and\s+|\s+)[\w-]+){0,5}))?", re.I)  # of a maypole: these have the color, and not its pole
# what lies on the boards of a market stall: "a vegetable stall", "a stall with fresh bread"
GOODS = (("vegetables", r"vegetables?|veg|cabbages?|carrots?|turnips?|greengrocer(?:'?s)?"), ("fruit", r"fruits?|apples?|pears?|oranges?|plums?"), ("bread", r"breads?|loaves|bakery|bakers?(?:'?s)?|baker'?s|buns?|pies?|cakes?|pastries"), ("cheese", r"cheeses?"),
         ("fish", r"fish(?:es)?|fishmonger(?:'?s)?|fishy"), ("cloth", r"cloths?|fabrics?|silks?|textiles?|draper(?:'?s)?"), ("flowers", r"flowers?|florist(?:'?s)?|bouquets?"))
STALL = r"(?:(?:market|merchant'?s?|trade) )?(?:stall|booth|stand)s?\b"
MORE = rf"(?:(?:,? and|,) (?:(?!an?\b)[a-z]+ )?(?:{'|'.join(said for _, said in GOODS)})\b)*"
# "with red cloth" is the canopy, "a stand with flowers" holds a vase: what lies there has to be sold or be plain goods
SOLD = tuple((kind, re.compile(rf"\b(?:{said}) (?={STALL if kind != 'flowers' else STALL.replace('|stand', '')})|(?:(?<=stall)|(?<=stalls)|(?<=booth)|(?<=booths)) (?:{'of|for|' if kind == 'cloth' else 'with|full of|of|for|'}selling|that sells?) (?P<first>(?:an? )?(?:[a-z]+ ){{1,4}}?and )?(?P<goods>(?:(?!an?\b)[a-z]+ ){{0,2}}(?:{said})\b{MORE})", re.I))
             for kind, said in GOODS)
FILL = r"\b(hey|hi|please|can|could|would|you|we|us|me|my|i|i'd|i'll|want|wants|need|like|make|makes|create|build|give|get|let|lets|let's|have|placeables?|objects?|things?|models?|textures?|" \
       r"textured|its|it's|it|is|be|will|should|gonna|going|to|the|an?|some|properly|proper|nice(ly)?|good|beautiful(ly)?|cool|really|very|just|also|then|so|new|custom|own|made|done|for|" \
       r"looks?|looking|style|styled|kind|sort|type|this|that|which|has|there|on|in|at|as|or|and|with|of|from|out|all|over|every|each|sides?|front|back|top|surface|pattern(ed|s)?|material|" \
       r"color(ed)?|colou?red|painted|carved|engraved|etched|embossed|inlaid|decorated|decorations?|covered|trimmed|around|about|by|one|pair|set|x|m|meters?|metres?|high|tall|wide|long|deep|" \
       r"thick|height|width|size|sized|standing|lying|sitting|ground|wall|room|module|area|game|neverwinter|nights|nwn|placed?|where|people|player|players|someone|something|not|no|without|" \
       r"simple|plain|hollow|empty|closed|normal|regular|standard|usual|medieval|fantasy|old|look|both|two|three|four|five|six|only|does|do|when|if|into|onto|up|down|off|but|too|more|less|than|bit|little)\b"
CUT = re.compile(r"\s*(?:[,;:!?]|\.(?!\d)|\b(?:with|having|has|have|whose|made (?:of|from|out of)|out of|of|in|covered(?! (?:wagon|cart)s?\b)|decorated|trimmed|inlaid|studded with|bound in|plus|but|and|"
                 r"is|are|it'?s|its|gonna be|going to be|will be|should be|on (?:the|its|it|all|every|each|top)|from|for)\b)\s*")
# what follows says where it is, and names another thing: "a net hanging from a post" became a post, "a crate near the dock" a platform
PLACED = re.compile(r"\b(?:near|before(?= (?:an?|the) )|at (?:the|an?)|next to|beside|besides|close to|in front of|behind|hung from|(?:hanging|dangling) (?:from|over|on)|(?:tied|moored|nailed) to|leaning (?:on|against)|(?:under|beneath|below|in the shade of)(?= (?:an?|the|some|two|three) (?:[a-z]+ ){0,2}(?:trees?|oaks?|willows?|birch(?:es)?|firs?|pines?|spruces?|elms?|hedges?)\b))\b")
UPON = re.compile(r"(.*?)\b(?:up)?(?:on|in|inside|under|over|by)\s+(?:an?|the|his|her|its)\b")
MANY_OF = r"(?:rows?|lines?|piles?|stacks?|heaps?|bundles?|groups?|pairs?|couples?|lots?|dozens?|numbers?|bunch(?:es)?|circles?|rings?|sets?|kinds?|sorts?|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|several|few|many|wooden|metal|stone)"  # "a row of barrels" are barrels
UNITS = {"m": 1.0, "meter": 1.0, "metre": 1.0, "meters": 1.0, "metres": 1.0, "cm": 0.01, "ft": 0.3048, "feet": 0.3048, "foot": 0.3048, "inch": 0.0254, "inches": 0.0254}
UNIT = r"(meters?|metres?|cm|ft|feet|foot|inch(?:es)?|m)\b"
NUMBER = r"(\d+(?:\.\d+)?)"
WAYS = {"wide": 0, "width": 0, "long": 0, "length": 0, "broad": 0, "across": 0, "deep": 1, "depth": 1, "thick": 1, "high": 2, "tall": 2, "height": 2}
LARGER = {"tiny": 0.45, "miniature": 0.4, "small": 0.7, "little": 0.7, "medium": 1.0, "big": 1.4, "large": 1.4, "huge": 2.0, "giant": 2.4, "gigantic": 2.8, "massive": 1.9, "enormous": 2.4}
LONGER = {"tall": (2, 1.35), "high": (2, 1.35), "low": (2, 0.65), "short": (2, 0.65), "wide": (0, 1.4), "broad": (0, 1.4), "long": (0, 1.5), "narrow": (0, 0.65), "slim": (0, 0.7), "slender": (0, 0.7),
          "deep": (1, 1.4), "flat": (2, 0.5)}
FINE = {"fine": 0.6, "tight": 0.6, "dense": 0.6, "small": 0.65, "thin": 0.65, "narrow": 0.65, "tiny": 0.45, "large": 1.5, "big": 1.5, "wide": 1.4, "coarse": 1.6, "thick": 1.3, "huge": 2.0}
GROWN = {name for name, shape in recipes.SHAPES.items() if shape.build.__module__ in ("grown", "greens")}  # trees and hedges: whose color is that of their leaves
VARIANTS = (*((tree, words_, new) for tree in ("tree", "birch tree", "apple tree") for words_, new in ((r"\b(dead|bare|leafless|withered|burnt|charred)\b|\b(without|no) leaves\b", "bare tree"), (r"\b(autumn(al)?|fall)\b", "autumn tree"),
                                                                                                      (r"\b(in (full )?bloom|blooming|blossom(s|ing)?|flowering)\b", "blossom tree"))), ("table", r"\bround\b", "round table"), ("pillar", r"\b(broken|ruined|fallen|toppled|crumbling)\b", "broken pillar"), ("cylinder", r"\bbox\b", "cylinder"),
            ("box", r"\blid(ded)?\b|\b(that|it|can|which) (can )?opens?\b|\bopen(able|ing)\b", "lidded box"), ("crate", r"\blid(ded)?\b|\b(that|it|can|which) (can )?opens?\b|\bopen(able|ing)\b", "lidded box"),
            ("gate", r"\bopen\b", "open gate"), ("box", r"\b(open|empty|hollow)\b", "open box"), ("crate", r"\b(open|empty|hollow)\b", "open box"),
            ("curtain", r"\b(torn|tattered|ragged|shredded|ripped|moth[- ]eaten)\b", "torn curtain"), ("post", r"\bribbons?\b", "maypole"), ("pillar", r"\b(ivy|vines?|creepers?|overgrown)\b", "ivy pillar"), ("cracked pillar", r"\b(ivy|vines?|creepers?|overgrown)\b", "ivy pillar"), ("heap", r"\bcannon ?balls?\b", "cannonballs"), ("sack", r"\bchestnuts\b", "bag of chestnuts"), ("pan", r"\bchestnuts\b", "roasted chestnuts"), ("arch", r"\b(roses?|flowers?|floral|vines?|ivy|blossoms?|wedding)\b", "flower arch"))
FITTINGS = r"\b(bands?|straps?|hoops?|fittings?|trims?|hinges?|handles?|corners?|edges?|feet|foot|legs?|caps?|rims?|lids?|tops?|base|locks?|borders?|frames?|roofs?|canopy|awning|cushions?|bars|spokes|" \
           r"chains?|hilt|guard|pommel|grip|ornaments?|inlays?)\b"
PARTS = ("what", "name", "says", "size", "at", "turn", "on", "from", "to", "thick", "outline", "profile", "repeat", "step", "around", "radius", "mirror", "material", "pattern", "trim")


def words(text):
    text = re.sub(r"[\"“”()\[\]]", " ", str(text).lower().replace("’", "'").replace("×", " x "))
    return re.sub(r"\s+", " ", re.sub(r"(?<=[a-z])[-/](?=[a-z])", " ", text)).strip()


def only_scenery(text):
    """Whether this word says what a thing is for: "a rock, just scenery". "Painted scenery" is a thing itself, and so is "scenery for a play" and one beside which nothing else is named"""
    return bool(re.search(r"\bscenery\b", text) and not re.search(r"\b(?:painted|stage|wooden) scenery\b|^(?:an? |some |the )?scenery (?:for|of|with)\b", text)
                and shapes_in(re.sub(r"\bscenery\b", " ", text)))


def shapes_in(text, inside=()):
    """[(end, length, name)] of all shapes that a text names, and not only as a material or a pattern"""
    out = []
    for name, shape in recipes.SHAPES.items():
        for m in shape.words.finditer(text):
            if not any(a <= m.start() and m.end() <= b for a, b in inside):
                out.append((m.end(), m.end() - m.start(), name))
    return sorted(out)


COUNTED = {word: n for n, word in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)} | {"fifteen": 15, "twenty": 20, "thirty": 30}
TIMES = {"half": 0.5, "twice": 2.0, "double": 2.0, "thrice": 3.0}
LIKE = {"child": 1.2, "dwarf": 1.3, "halfling": 1.0, "man": 1.8, "woman": 1.7, "person": 1.8, "human": 1.8, "horse": 2.2, "ogre": 3.0, "elephant": 3.2, "hut": 4.0, "giant": 5.0, "cottage": 5.0, "house": 6.0, "tree": 7.0, "tower": 12.0,
        "egg": 0.06, "apple": 0.08, "fist": 0.11, "hand": 0.18, "skull": 0.2, "head": 0.25, "melon": 0.25, "pumpkin": 0.3, "cat": 0.35, "dog": 0.7, "wolf": 0.9, "barrel": 0.9, "cow": 1.5, "bear": 2.0, "bull": 1.6}  # m high
UP_TO = {"knee": 0.5, "waist": 1.0, "hip": 0.95, "chest": 1.35, "shoulder": 1.5, "head": 1.8, "man": 1.8}
UNSAID = rf"\b(?P<much>half|twice|double|thrice|(?:{'|'.join(COUNTED)}|\d+(?:\.\d+)?) times)?,? ?as (?P<way>tall|high|big|large|long|wide) as an? (?:(?:grown|full-grown|tall|living|real) )?(?P<like>{'|'.join(LIKE)})\b"
IN_WORDS = re.compile(rf"\b(?P<n>{'|'.join(COUNTED)})(?P<half> and a half)?(?=[ -](?:meters?|metres?|cm|feet|foot|ft|inch(?:es)?)\b)", re.I)


def in_meters(text):
    """The same words, with each size as a number: "three meters wide" is 3 meters wide, and "twice as tall as a man" 3.6 m high"""
    text = IN_WORDS.sub(lambda hit: f"{COUNTED[hit['n'].lower()] + 0.5 * bool(hit['half']):g}", str(text))
    text = re.sub(r"(?<=\d)-(?=(?:meters?|metres?|feet|foot|cm|inch)\b)", " ", text, flags=re.I)

    def said(hit):
        much = (hit["much"] or "").lower().split()
        times = 1.0 if not much else TIMES.get(much[0]) or COUNTED.get(much[0]) or float(much[0])
        return f" {times * LIKE[hit['like'].lower()]:.4g} m {'high' if hit['way'].lower() in ('tall', 'high', 'big', 'large') else hit['way'].lower()}"
    text = re.sub(UNSAID, said, text, flags=re.I)
    return re.sub(rf"\b({'|'.join(UP_TO)})[ -]high\b", lambda hit: f"{UP_TO[hit[1].lower()]:g} m high", text, flags=re.I)


AS_LONG = rf"(?:(?:\d+(?:\.\d+)?|{'|'.join(COUNTED)})(?: and a half)?[ -]?(?:meters?|metres?|m|cm|feet|foot|ft)[ -](?:in )?(?:{'|'.join(WAYS)})|{UNSAID[2:-2]}|(?:{'|'.join(UP_TO)})[ -]high)"  # a size as people say it, for whoever reads a wish
SIZED_STATUE = re.compile(r"\b(?:statue|sculpture)s?\b(?: of (?:an? |the |some )?(?:(?:old|forgotten|unknown|ancient|nameless|dead|great) )*(?:(?P<she>goddess(?:es)?|heroine)|gods?|deity|deities|hero(?:es)?|saints?|somebody)\b|(?!(?: that| which)? (?:of|with)\b))", re.I)


def sizes_in(text):
    """-> ({0: wide, 1: deep, 2: high} in m, a size for the largest side or None, how much larger, {axis: how much longer}, the text without them)"""
    given, whole, larger, longer = {}, None, 1.0, {}
    m = re.search(rf"{NUMBER} ?(?:{UNIT})? ?(?:x|by) ?{NUMBER} ?(?:{UNIT})?(?: ?(?:x|by) ?{NUMBER} ?(?:{UNIT})?)?", text)
    if m:
        unit = UNITS[m[6] or m[4] or m[2] or "m"]
        given = dict(zip((0, 1, 2) if m[5] else (0, 2), (float(v) * unit for v in (m[1], m[3], m[5]) if v)))
        text = text[:m.start()] + " " + text[m.end():]
    for pattern in (rf"{NUMBER} ?{UNIT} (?:in )?({'|'.join(WAYS)})\b", rf"\b({'|'.join(WAYS)}) (?:of |is |= ?)?{NUMBER} ?{UNIT}"):
        for m in [*re.finditer(pattern, text)]:
            number, unit, way = m.groups() if m[1][0].isdigit() else (m[2], m[3], m[1])
            given[WAYS[way]] = float(number) * UNITS[unit]
        text = re.sub(pattern, " ", text)
    if m := re.search(rf"{NUMBER} ?{UNIT}", text):
        whole, text = float(m[1]) * UNITS[m[2]], text[:m.start()] + " " + text[m.end():]
    for word, much in LARGER.items():
        if re.search(rf"\b{word}\b", text):
            larger, text = larger * much, re.sub(rf"\b{word}\b", " ", text)
    for word, (axis, much) in LONGER.items():
        if re.search(rf"\b{word}\b", text) and axis not in given:
            longer[axis], text = much, re.sub(rf"\b{word}\b", " ", text)
    return given, whole, larger, longer, text


def sized(shape, given=None, whole=None, larger=1.0, longer=None):
    """(wide, deep, high) of a shape, as somebody wants it. If only one side is given, the others follow, unless such things keep their height, as tables do"""
    size = [v * (larger ** 0.3 if axis == 2 and shape.free else larger) for axis, v in enumerate(shape.size)]
    if given and {*given} == {2} and max(shape.size) < 0.6 and shape.size[2] < 0.3 * max(shape.size):  # "a book 25 cm tall" is no book of that thickness
        given, whole = None, given[2]
    if whole:
        size = [v * whole / max(size) for v in size]
    if given:
        much = [v / size[axis] for axis, v in given.items()]
        if not shape.free:
            size = [v * math.prod(much) ** (1 / len(much)) for v in size]
        for axis, v in given.items():
            size[axis] = v
        if abs(shape.size[0] - shape.size[1]) < 0.01 and len({0, 1} & set(given)) == 1:  # what is round or square stays so
            size[0] = size[1] = given.get(0, given.get(1))
    for axis, much in (longer or {}).items():
        size[axis] *= much
    if not all(0.01 <= v <= 40 for v in size):
        raise ValueError(f"{size[0]:g} x {size[1]:g} x {size[2]:g} m can't be made. A side has 0.01 to 40 m; people are about 1.9 m high")
    return tuple(size)


STANDS = re.compile(r"\s+(?:that |which )?stands?\s+(?=(?:in|on|at|by|before|behind|beside|near|next to|between|against|under|to the (?:left|right))\s)", re.I)  # "a statue stands behind the throne" is no stand


ON_THE_GROUND = re.compile(r"\s+(?:(?:standing|lying|half) )?(?:in|into|by|beside|along|at (?:the (?:edge|side|bank|shore) of)?) ?the (?:water|streams?|brook|rivers?|lakes?|pond|sea|shore|bank|paths?|roads?|streets?|lane|trail)(?=\s*(?:$|[,.;]|with\b))", re.I)  # "a gong in the water" was one of water


def understood(text, material="", pattern="", trim="", says=""):
    """What somebody wants, from their words. What is given beside them counts more"""
    text = ruined.bare(recipes.ceiling.bare(text))
    text = re.sub(r"\bsuit(s?) of (?P<how>(?:[a-z]+ ){0,2})(?:armou?r|plate)\b", r"\g<how>armor suit\1", str(text), flags=re.I)  # "of" cuts a sentence
    text, called = statues.plain(re.sub(r"\b(?:chart|map)(s?) of the (?:night )?(?:stars|sky|heavens)\b", r"star chart\1", in_meters(text), flags=re.I))
    text = ON_THE_GROUND.sub(" ", STANDS.sub(" ", text))
    wish = heard(text, material, pattern, trim, says)
    wish = wish._replace(called=wish.shape) if wish.shape == "suit of armor" else wish  # and no "armor suit"
    if wish.shape in statues.HAS:
        alive = wish.main == "stone" and not material  # "a stone lion" only tells that it is no living one
        wish = wish._replace(called=called or (f"stone {wish.called}" if alive and wish.called else wish.called), main="" if alive else wish.main, unused=" ".join(re.sub(rf"\b(?:{statues.HAS[wish.shape]})\b", " ", wish.unused).split()))
    wish = wish._replace(unused=" ".join(word for word in wish.unused.split() if word not in wish.shape.split()))  # "a pan of roasted chestnuts" is a pan until all of it was read
    if wish.shape not in GROWN:
        return wish
    shade = rf"(?:(?:dark|light|pale|bright) )?(?:{'|'.join(paintbox.known().colors)}|gold|silver)"
    said = words(text)
    if hit := re.search(rf"\b({shade}) (leaves|leaf|foliage|needles|blossoms?|bloom|flowers|petals|crown)\b", said) or re.search(rf"\b({shade}) (?:{recipes.SHAPES[wish.shape].words.pattern[2:-2]})", said):  # its bark was red
        wish = wish._replace(trim=trim or f"{hit[1]} {'blossom' if hit.lastindex > 1 and re.match('bl|fl|pe', hit[2]) else 'leaves'}", main=material or ("" if hit[1] in wish.main else wish.main))
    return wish._replace(unused=" ".join(re.sub(r"\b(?:leaves|leaf|foliage|needles|blossoms?|bloom|flowers|petals|full|autumn|fall)\b", " ", wish.unused).split()), main=wish.main if material or re.search(r"\b(?:bark|trunk|wood|wooden|stone|metal|iron|gold|silver|crystal|glass|ice)\b", said) else "")


ITS_GOODS = re.compile(r"\b(?P<goods>flour|grain|corn|wheat|barley|potato|onion|coal|salt|sugar|spice|sand)\s+(?P<bag>sacks?|bags?)\b|\b(?P<drink>beer|ale|wine|mead|cider|rum|brandy|water|oil|apple|fish|herring|tar|gunpowder)\s+(?P<cask>barrels?|casks?|kegs?)\b", re.I)  # "flour sacks" are sacks of flour
HOLDS = re.compile(r"\b(?P<it>barrels?|kegs?|casks?|sacks?|crates?) (?P<what>(?:full )?of (?:(?:dark|pale|strong|old|cheap|good|fine|sweet|red|white|spiced|fresh|salted) )?(?:beer|ale|mead|wine|cider|rum|whisk(?:e)?y|brandy|grog|milk|honey|oil|vinegar|water|flour|grain|wheat|"
                   r"barley|oats|corn|salt|sugar|potatoes|turnips|carrots|onions|cabbages|apples|pears|fish|herrings?|gunpowder|powder|pitch|tar|nails))\b", re.I)  # of what is in it, and not of what it is made
HAY = re.compile(r"\b(?:(?:hay|straw) ?(?P<one>carts?|wagons?)|(?P<two>carts?|wagons?|(?:wheel)?barrows?) (?:(?:full |loaded |laden )?(?:of|with)|(?:that )?carr(?:ies|ying)) (?:some )?(?:hay|straw))\b", re.I)

KRAKEN = r"(?:octopus|octopod|squid|kraken|cuttlefish)"
DROWNED = [(re.compile(rf"\b(?:{said})(?![\w'’-])", re.I), name) for said, name in (  # the longer ways to say it. None of them has the name itself in it
    (rf"(?:idols?|statues?|gods?|effig(?:y|ies)|sculptures?) (?:(?:of an? )?(?:sea )?(?:god|being|creature|man|demon) )?(?:with|that has|which has) (?:the |an? )?(?:head of an? {KRAKEN}|{KRAKEN}(?:['’]s)?[ -]head|(?:face of |beard of )?tentacles(?: (?:for|instead of) (?:an?|its) (?:face|beard|mouth))?)", "octopus idol"),
    (r"skulls? (?:(?:that (?:is|are) )?(?:stuck |impaled |set |placed )?(?:on|upon|atop) (?:an? |the |their )?(?:(?:tall|long|wooden|sharp|old|high) )*(?:poles?|stakes?|pikes?|spears?|posts?))|(?:poles?|stakes?|pikes?|spears?) with (?:an? )?skulls?(?: on (?:it|top|them))?", "skull pole"),
    (r"(?:(?:fishing|fish|fisher(?:man|men)['’]?s?) )?nets?,? (?:(?:that|which) )?(?:(?:is|are) )?(?:hung|hangs?|hanging|spread|drying|dry)(?: (?:up|out))?(?: (?:to dry|in the sun|on poles|between (?:two )?poles))*", "drying nets"),
    (r"(?:board ?walks?|plank paths?|causeways? of planks|planks|boards) (?:that (?:leads?|runs?|goes) )?over (?:the |some )?(?:wet|soft|muddy|swampy|boggy) (?:ground|earth|soil)", "boardwalk"),
    (r"(?:swarms?|clouds?) of (?:dancing |glowing )?(?:fireflies|glow ?worms|lightning bugs)", "dancing fireflies"), *recipes.mined.SAID)]
NETS = re.compile(r"^(?P<first>\s*(?:(?:an?|the|some|several|old|torn|wet|\d+|two|three|four|five)\s+)*)nets?(?=\s*(?:$|[,.;]|(?:at|by|near|beside|behind|before|in|on|along|between|over|from|next)\b))", re.I)  # only who makes one says no more than that: "his net" is in no hand
AFLOAT = re.compile(r"\s+(?:(?:that\s+)?(?:float|swim|drift)(?:s|ing)?\s+)?(?:in|on)\s+(?:the|an?)\s+(?:[a-z]+\s+)?(?:water|pond|lake|pool|river|stream|moat)\b", re.I)  # where they are anyway, see jobs.Jobs.afloat
LILIES = re.compile(r"\b(?P<color>(?:(?:dark|light|pale) )?(?:white|pink|yellow|red|purple|violet|blue|orange)) (?P<what>(?:water|pond) ?lil(?:y|ies)|lotus(?:es| flowers?)?)\b", re.I)
SHADE = re.compile(r"\b(?:(?P<cloth>awnings?|canop(?:y|ies)(?! beds?\b| of\b)|sun ?sails?|cloth (?:sun ?)?shades?)|(?P<it>(?:palm[- ]?(?:roofed|leaf|thatched) |thatched |straw |reed )?(?:sun ?(?:shades?|roofs?)|shades?|(?:shade|shady) (?:roofs?|shelters?)|(?:palm(?:[- ]leaf)?|thatched|straw|reed) roofs?)"
                   r"(?= (?:on|with|over|held (?:up )?by) (?:\w+ ){0,2}(?:posts|poles)\b)))(?: (?:that (?:hangs|is|stands) )?(?:on|with|over|between|held (?:up )?by) (?:\w+ ){0,2}(?:posts|poles)\b)?", re.I)


def is_first(before):
    """Whether no other shape stands before these words: the stone of "a black stone idol" is what it is made of"""
    before = before.lower()
    return not shapes_in(before, [(a, b) for a, b, _ in paintbox.materials_in(before)])


def heard(text, material="", pattern="", trim="", says=""):
    """The same, by what is said alone"""
    text = in_meters(text)
    if (hit := SIZED_STATUE.search(text)) and not shapes_in(text.lower()) and re.search(rf"{NUMBER} ?{UNIT}", text):  # the game's own have the size they have, and nobody said whom it shows
        wish = heard(f"{text[:hit.start()]}{'queen' if hit['she'] else 'king'} statue{text[hit.end():]}", material, pattern, trim, says)
        return wish._replace(called=furniture.one_of(hit[0].lower().split()[0]))
    if said := SAYS.search(str(text)):  # "with golden letters 'Inn'": the letters are as runes would be
        says = says or next(filter(None, said.groups()[1:])).strip()
        text = text[:said.start()] + (f" with {said[1]}runes " if (said[1] or "").strip() else " ") + text[said.end():]
    if re.search(recipes.SHAPES["maypole"].words, str(text)[:(ribbons.start() if (ribbons := RIBBONS.search(str(text))) else 0)]):
        colors = re.findall(rf"\b(?:(?:dark|light|pale)\s+)?(?:{'|'.join(paintbox.known().colors)}|gold|silver)\b", f"{ribbons['first']} {ribbons['last'] or ''}", re.I)
        wish = heard(text[:ribbons.start()] + text[ribbons.end():], material, pattern, trim, says)
        return wish._replace(trim=trim or f"{colors[0].lower()} cloth", other="|".join(f"{color.lower()} cloth" for color in colors[1:])) if colors else wish
    text = ITS_GOODS.sub(lambda hit: f"{hit['bag'] or hit['cask']} of {re.sub('^(potato|onion|apple)$', lambda one: one[0] + ('es' if one[0].endswith('o') else 's'), (hit['goods'] or hit['drink']).lower())}", str(text))
    if hit := HOLDS.search(str(text)):
        wish = heard(f"{text[:hit.end('it')]}{text[hit.end():]}", material, pattern, trim, says)
        return wish._replace(called=f"{furniture.one_of(hit['it'].lower())} {hit['what'].lower().removeprefix('full ')}") if re.search(recipes.SHAPES[wish.shape].words, hit["it"].lower()) else wish
    if hit := filled.said_in(text):  # it was made of water, or the soup was left over
        vessel = re.sub(r"^\s*tub", "wash tub", hit["vessel"], flags=re.I)
        wish = heard(f"{text[:hit.start()]}{vessel}{text[hit.end():]}", material, pattern, trim, says)
        wish = wish._replace(main="oak") if re.match("mug|tankard", vessel.strip(), re.I) and not wish.main else wish  # and not of gold, as a goblet is
        return wish._replace(goods=" ".join(filled.kinds(hit["its"])), called=f"{furniture.one_of(hit['vessel'].lower().strip())} of {hit['its'].lower()}") if re.search(recipes.SHAPES[wish.shape].words, vessel.lower()) else wish
    if hit := HAY.search(str(text)):  # it was made of hay, wheels and all
        its = hit["one"] or hit["two"]
        wish = heard(f"{text[:hit.start()]}{its}{text[hit.end():]}", material, pattern, trim, says)
        return wish._replace(goods="hay", called=f"hay {furniture.one_of(its.lower())}") if wish.shape in ("cart", "wheelbarrow") else wish
    text = NETS.sub(r"\g<first>fishing nets", text)
    for said, name in DROWNED:  # "with the head of an octopus" was a trimming, and "on poles" what counts
        if (hit := said.search(str(text))) and is_first(str(text)[:hit.start()]):
            wish = heard(f"{text[:hit.start()]}{name}{text[hit.end():]}", material, pattern, trim, says)
            return wish._replace(called=name)
    if re.search(r"\b(?:lil(?:y|ies)|lotus)", str(text), re.I):
        text, afloat = AFLOAT.subn("", str(text))
        text = re.sub(r"\b(?<!water )(?<!pond )(?=lil(?:y|ies)\b(?! pads?\b))", "water ", text, flags=re.I) if afloat else text  # "lilies on the water" were lilies that nobody knows
    if (hit := LILIES.search(str(text))) and not material:  # their leaves were pink
        return heard(f"{text[:hit.start()]}{hit['what']}{text[hit.end():]}", "", pattern, trim or f"{hit['color'].lower()} porcelain", says)
    if (hit := SHADE.search(str(text))) and is_first(str(text)[:hit.start()]):  # on four posts it was one of them, and an awning was of straw
        wish = heard(f"{text[:hit.start()]}sunshade{text[hit.end():]}", material, pattern, trim, says)
        if hit["cloth"] and not material and not paintbox.materials_in(str(text)[:hit.start()].lower()):
            cloth = lambda look: re.sub(r"\b(?:wood|straw|stone|metal|cloth)$", "linen", look)  # a color alone
            wish = wish._replace(main=cloth(wish.main) or "linen", trim=trim or cloth(wish.trim), other=cloth(wish.other))
        return wish._replace(called=furniture.one_of((hit["cloth"] or hit["it"]).lower())) if wish.shape == "sunshade" else wish
    if (sold := next(((kind, hit) for kind, said in SOLD if (hit := said.search(str(text)))), None)):
        kind, hit = sold
        kinds = [kind, *(more for more, said in GOODS if more != kind and re.search(rf"\b(?:{said})\b", hit["goods"] or hit[0], re.I))]
        bare = re.sub(rf"\b{STALL}", "market stall", f"{text[:hit.start('goods') if hit['first'] else hit.start()]}{text[hit.end():]}", count=1, flags=re.I)
        wish = heard(bare, material, pattern, trim, says)
        if wish.shape == "market stall":
            return wish._replace(goods=" ".join(kinds), called=f"{re.sub("s$", "", kind)} stall")
    whole = paintbox.in_order(words(text))
    solid = False if re.search(r"\b(walk through|walks through|not solid|no collision)\b", whole) else None
    use = "container" if re.search(r"\b(containers?|holds? (items|loot|things)|with loot|lootable|loot|for loot|store items|has items)\b", whole) else \
          "usable" if re.search(r"\b(usable|useable|clickable|interactive|can be used|to click)\b", whole) else \
          "static" if re.search(r"\b(static|decoration only|just decoration)\b", whole) or only_scenery(whole) else None
    gone = {m[1] for m in re.finditer(r"\b(?:without|no) (?:an? |any )?(\w+)", whole)}
    rest = re.sub(r"\b(?:without|no) (?:an? |any )?\w+", " ", whole)
    if (its_place := PLACED.search(rest)) and rest[:its_place.start()].strip() and shapes_in(rest[its_place.end():]):
        rest = rest[:its_place.start()]
        if not shapes_in(rest):
            raise ValueError(unknown(rest.strip()))
    rest = re.sub(rf"\b(walks? through|not solid|containers?|usable|useable|clickable|interactive|static|lootable|loot{'|scenery' * only_scenery(whole)})\b", " ", rest)
    rest = re.sub(rf"\b((?:dark |light |pale )?(?:{'|'.join(paintbox.known().colors)}|gold|silver)) and ((?:dark |light |pale )?(?:{'|'.join(paintbox.known().colors)}|gold|silver)) (?=stripe|check|diamond|lattice|tile|x )", r"\1 & \2 ", rest)
    given, all_, larger, longer, rest = sizes_in(rest) if re.search(r"\d", rest) else ({}, None, 1.0, {}, rest)
    clauses, other = [c.strip() for c in CUT.split(rest) if c and c.strip()], ""
    for n, clause in enumerate(clauses):
        if m := re.search(r"& (\S+(?: \S+)?) (?=stripe|check|diamond|lattice|tile|x\b)", clause):  # "green & white striped"
            other, clauses[n] = m[1], clause[:m.start()] + clause[m.end():]
    head, at, used = None, 0, []
    for strict in (True, False):  # "stone wall" is a wall and no stone, but "a mossy stone" is one
        for n, clause in enumerate(clauses):
            inside = [(a, b) for a, b, _ in paintbox.materials_in(clause)] + [(a, b) for a, b, _ in paintbox.marks_in(clause)] if strict else []
            if found := shapes_in(clause, inside):
                head, at = found[-1], n
                break
        if head:
            break
    if head and not strict and re.match(rf"\s*(?!{FILL}|{FITTINGS}|(?:{'|'.join((*LARGER, *LONGER, *FINE))}|round|broken)\b)[a-z]{{3}}", clauses[at][head[0]:]):  # "a stone lion" is a lion, and no stone
        head = None
    if head and nearest.gap_of(" ".join(clauses[at][head[0]:].split()[:2]), gaps=nearest.THINGS):  # "a straw hat" became a bale of hay
        head = None
    if head and (before := [*clauses[:at], *([on[1]] if (on := UPON.match(clauses[at][:head[0] - head[1]])) else [])]) and another(before):  # "a farmer with a shovel" became a shovel, and "a raven on a pedestal" a pedestal
        head = None
    if head is None:
        raise ValueError(unknown(whole))
    name = next((new for old, pattern_, new in VARIANTS if old == head[2] and re.search(pattern_, whole)), head[2])
    called = "" if name != head[2] else furniture.one_of(" ".join(clauses[at][head[0] - head[1]:head[0]].split()))  # "a stage" is called so, and not by the name of its shape: a platform
    called = "rose arch" if name == "flower arch" and re.search(r"\broses?\b", whole) else called
    shape = recipes.SHAPES[name]
    main, second, light, lit, patterns, fine = "", "", "", [], [], 1.0
    if shape.fire or name == "idol":  # "with blue flames", "with burning coals": it has a fire of its own, and an idol eyes
        shade = rf"(?:(?:dark|light|pale|bright) )?(?:{'|'.join(paintbox.known().colors)}|gold|silver)"
        if color := re.search(rf"\b({shade}) (?:{FIRE})\b|\b(?:burns?|glows?|shines?|glowing|burning) (?:in )?({shade})\b", whole):
            light = f"glowing {color[1] or color[2]} light"
        plain = lambda clause: re.sub(rf"\b(?:{shade} )?(?:(?:burning|glowing|bright|hot|small|large|big) )*(?:{FIRE})\b|\b(?:burn(?:s|ing)?|lit|flaming|blazing|glow(?:s|ing)?|shin(?:es?|ing))\b", " ", clause)
        clauses = [clause if n != at else clause[:head[0] - head[1]] + " " * 0 + clause[head[0] - head[1]:head[0]] + plain(clause[head[0]:]) for n, clause in enumerate(clauses)]
        clauses = [clause if n == at else plain(clause) for n, clause in enumerate(clauses)]
    for n, clause in enumerate(clauses):
        span = [(head[0] - head[1], head[0])] if n == at else []
        used += [clause[a:b] for a, b in span]
        found = [(a, b, phrase) for a, b, phrase in paintbox.materials_in(clause) if not any(x <= a and b <= y for x, y in span) or name in ("boulder", "gem")]
        marks = [(a, b, mark) for a, b, mark in paintbox.marks_in(clause) if not any(a < y and x < b for x, y in [*span, *((c, d) for c, d, _ in found)])]
        marks = [m for m in marks if not (m[2] == "frame" and gone & {"frame", "border", "rim", "trim"})]
        for one, two in zip(found, found[1:]):  # "stone bricks": bricks of stone
            if re.fullmatch(r"bricks?|cobble ?stones?|cobbles", two[2]) and two[0] - one[1] <= 1:
                found, marks = [f for f in found if f is not two], [*marks, (two[0], two[1], "bricks" if "brick" in two[2] else "blocks")]
        fits = re.search(FITTINGS, clause)
        if n == at:  # "a small box": how large it is; "large studs": how large they are
            _, _, more, longer_, _ = sizes_in(clause)
            larger, longer = larger * more, {**longer_, **longer}
        elif marks:
            for word, much in FINE.items():
                if re.search(rf"\b{word}\b", clause):
                    fine *= much
        patterns += [mark for _, _, mark in marks if mark not in shape.has]
        beside = marks and (n != at or {m[2] for m in marks} & set(shape.has)) or fits and n != at  # it speaks of a part: "with gold trim", "a red striped market stall"
        if not found:  # only a color: "glowing blue runes", "a red chest"
            if phrase := paintbox.only_color(clause):
                like = shape.trim if (fits or set(m[2] for m in marks) & set(shape.has)) and shape.trim else main or material or shape.material
                kind = ("glowing " + phrase.replace("glowing", "").strip() + " light").replace("  ", " ") if "glowing" in phrase else "gold" if phrase == "golden" else f"{phrase} {plain_kind(like)}"
                if "glowing" in phrase and marks:
                    light, lit = light or kind, [*lit, *(m[2] for m in marks)]
                elif beside:
                    second = second or kind
                else:
                    main = main or kind
                used.append(phrase)
        for a, b, phrase in found:
            if marks and re.search(r"\bglowing\b", phrase) and (main or n != at):
                light, lit = light or phrase, [*lit, *(m[2] for m in marks)]
            elif beside:
                second = second or phrase
            elif not main:
                main = phrase
            else:
                second = second or phrase
            used.append(clause[a:b])
        used += [clause[a:b] for a, b, _ in marks]
    if pattern:
        patterns = paintbox.patterns_in(words(pattern))
        fine = next((much for word, much in FINE.items() if re.search(rf"\b{word}\b", words(pattern))), fine)
    if any(p in ("lattice", "cross", "grid") for p in patterns) and "frame" not in patterns and not gone & {"frame", "border", "rim", "trim", "edges"}:
        patterns.append("frame")  # so that the bars end somewhere
    left = " ".join(clauses)
    used += [hit[0] for old, pattern_, new in VARIANTS if (old, new) == (head[2], name) for hit in re.finditer(pattern_, left)]  # it is another shape because of them
    for bit in sorted(used, key=len, reverse=True):
        left = left.replace(bit, " ")
    if name in ("palisade", "fence", "hedge", "wall"):  # where the gap of a ring is, jobs.all_around reads
        left = re.sub(rf"\b(?:gap|gate|opening|entrance)\b(?:\s+{enclosing.SIDE})?|\b(?:gap|gate|opening|entrance)\b(?=.*\b(?:north|south|east|west)\w*\b)|\b(?:north|south|east|west)(?:ern)?\b(?:\s+(?:side|end))?", " ", left)
    left = re.sub(rf"\b({'|'.join((*LARGER, *LONGER, *FINE))}|round|open|opens|broken)\b", " ", re.sub(FITTINGS, " ", left))
    left = re.sub(r"\s+", " ", re.sub(FILL, " ", left)).strip(" .'-")
    if other:
        other = other if paintbox.materials_in(other) else f"{other} {plain_kind(second or shape.trim or main or shape.material)}"
        if not set(shape.has) & {"stripes"}:
            if second and not main:  # "a banner with blue and gold stripes": these two and no third
                main, second, other = second, other, ""
            elif not second:
                second, other = other, ""
    if light and "frame" not in lit and "frame" in patterns and not second and not trim:
        lit.append("frame")
    if not (main or material or second or trim or other or light) and (world := worlds.now()):  # nobody said what it is of
        main, second = world.made_of(*(paintbox.stuff(one).kind if one else "" for one in (shape.material, shape.trim)))
    if says:
        patterns, lit = [[p for p in some if p != "runes"] + (["text"] if some is patterns or "runes" in some else []) for some in (patterns, lit)]
    return Wish(name, material or main, trim or second, light, tuple(lit), other, tuple(dict.fromkeys(patterns)), fine, sized(shape, given, all_, larger, longer), use, solid, left, says, called)


def another(clauses):
    """Whether these words name something that no shape is known for, so that what follows only belongs to it. "Of old oak, with iron bands" names nothing yet"""
    for clause in clauses:
        for a, b in sorted({(a, b) for a, b, _ in (*paintbox.materials_in(clause), *paintbox.marks_in(clause))}, reverse=True):
            clause = clause[:a] + " " + clause[b:]
        clause = re.sub(rf"\b(?:{'|'.join((*LARGER, *LONGER, *FINE, *paintbox.known().colors))}|round|open|opens|broken|made|thing|things|something|one|piece|of|in|by|{MANY_OF})\b", " ", re.sub(FITTINGS, " ", clause))
        if re.search(r"[a-z]{3}", re.sub(FILL, " ", clause)):
            return True
    return False


def plain_kind(material):
    """A word for the kind of a material, to put a color before it. What is of wax stays so: a white cake of cloth looked knitted"""
    if re.search(r"\bwax$", material):
        return "wax"
    return {"metal": "metal", "wood": "wood", "stone": "stone", "polished": "marble", "cloth": "cloth", "leather": "leather"}.get(paintbox.stuff(material).kind, "stone")


def unknown(text):
    names = [w for shape in recipes.SHAPES for w in shape.split()]
    near = [n for w in text.split() for n in difflib.get_close_matches(w, names, 2, 0.78)]
    near = [s for s in recipes.SHAPES if any(n in s.split() for n in near)]
    groups = "; ".join(f"{group}: {', '.join(n for n, s in recipes.SHAPES.items() if s.group == group)}" for group in recipes.GROUPS)
    return (f"No shape is known in {text!r}." + (f" Do you mean {' or '.join(near[:3])}?" if near else "") + (f" An animal, a figure, whatever has grown: sculpt({text!r})." if "sculpting" in shelf.SHELF else "")
            + f" Known are {groups}. Anything else is put together from them with parts: "
            '[{"what": "stone block", "size": [2, 1, 0.3]}, {"what": "brass ring", "on": 1, "at": [0, 0]}]; something round or odd has a "profile" or an "outline". The game may have it ready: '
            f'furnish(area=..., what={text!r})')


# ---- putting it together ----------------------------------------------------------------------------------------------------
def looks(wish, shape, unit):
    """(what it is made of with its patterns, its bands and fittings)"""
    main = paintbox.stuff(wish.main or shape.material)
    alike = main.kind == paintbox.stuff(shape.material).kind
    other = wish.trim or (shape.trim if alike else paintbox.TRIMS[main.kind] if shape.trim else "")
    trim = paintbox.stuff(other) if other else main
    own = tuple(paintbox.patterns_in(shape.pattern)) if alike and not main.busy else ()
    patterns = (wish.patterns if wish.patterns != ("text",) else (*(p for p in own if p not in ("runes", "flutes")), "text")) or own
    if not other and wish.patterns and main.kind in ("wood", "cloth", "leather", "polished") and set(wish.patterns) & {"lattice", "cross", "grid", "studs", "bands", "frame", "meander", "stripes", "checker"}:
        trim = paintbox.stuff(paintbox.TRIMS[main.kind] or main.name)  # iron bars on wood, gold on marble
    light, lit = wish.light and paintbox.stuff(wish.light) or None, wish.lit
    if trim.glows and not main.glows and not light and patterns and not shape.trim:  # only the pattern shines, not the feet and rims, too
        trim, light, lit = main, trim, patterns
    return shapebox.Look(main, patterns, trim if trim is not main else None, unit, "", light, lit, wish.says), shapebox.Look(trim, (), None, unit)


def numbers(value, many, what):
    value = [value] if isinstance(value, (int, float)) else list(value)
    if not 1 <= len(value) <= many or not all(isinstance(v, (int, float)) for v in value):
        raise ValueError(f"{what} is a list of {many} numbers, not {value}")
    return tuple(map(float, value))


def put_in(b, wish, shape, size, at, turn, number, mirror=""):
    """Builds one shape at a spot"""
    unit = 0.25 * shape.unit * wish.fine * min(1.6, max(0.22, sorted(size)[1]))
    b.main, b.trim = looks(wish, shape, unit)
    b.plain, b.prefix, b.others, b.light = b.main.with_(), f"p{number}_" if number > 1 else "", [paintbox.stuff(one) for one in wish.other.split("|") if one], wish.light
    b.other = b.others[0] if b.others else None
    b.name, b.size, b.goods = b.prefix + "body", max(size), wish.goods.split()
    with b.put(at, turn, mirror):
        shape.build(b, *size)


def odd(b, part, wish, number):
    """A part that no shape is ready for: a bar between two spots, an outline or a profile"""
    look, flat = shapebox.Look(paintbox.stuff(wish.main or "stone"), wish.patterns, paintbox.stuff(wish.trim) if wish.trim else None, 0.25), None
    b.main = b.trim = look
    b.plain, b.prefix = look.with_(), f"p{number}_" if number > 1 else ""
    b.name = b.prefix + "body"
    thick = float(part.get("thick") or 0.08)
    if "from" in part or "to" in part:
        start, end = numbers(part["from"], 3, "from"), numbers(part["to"], 3, "to")
        if re.search(r"\b(square|beams?|boards?|planks?|timbers?|blocks?)\b", str(part.get("what", "")).lower()):
            b.beam(start, end, thick, look=look)
        else:
            b.rod([start, end], thick, look)
    elif "outline" in part:
        flat = [numbers(p, 2, "a spot of an outline") for p in part["outline"]]
        if len(flat) < 3:
            raise ValueError("outline is a list of at least three spots [x, z], seen from the front")
        if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(flat, flat[1:] + flat[:1])) < 0:
            flat = flat[::-1]
        b.plate(flat, thick, look, rim=b.plain)
    else:
        rows = [numbers(p, 2, "a spot of a profile") for p in part["profile"]]
        if len(rows) < 2 or any(r < 0 for r, _ in rows):
            raise ValueError("profile is a list of at least two spots [radius, height], from below, around the middle")
        b.turned(rows, look, low=b.plain if rows[0][0] else None, high=b.plain if rows[-1][0] else None)


HANGS = ("crossed swords", "crossed axes", "sword", "dagger", "shield", "mask", "amulet")
LOOSE = "loose"  # what lies alone on a pedestal


def composed(parts, seed=0):
    """[{"what": ..., "at": ...}] -> (Builder, movements, hinges, sounds, [what each is])"""
    b, moves, hinges, sounds, told, places = shapebox.Builder(None, None, seed), {}, {}, None, [], []
    if len(parts) > 60:
        raise ValueError("60 parts are the most for one thing. repeat, around and mirror make many of one")
    number = 0
    for n, part in enumerate(parts, 1):
        part = {"what": part} if isinstance(part, str) else {k: v for k, v in dict(part).items() if v not in (None, "")}
        ready = part.pop("thing", None)  # already understood
        if strange := set(part) - set(PARTS):
            raise ValueError(f"Part {n}: {', '.join(sorted(strange))}? A part has {', '.join(PARTS)}")
        free = next((k for k in ("from", "to", "outline", "profile") if k in part), None)
        try:
            text = str(part.get("what", ""))
            if free:
                text = re.sub(r"\b(bars?|beams?|boards?|planks?|timbers?|rods?|blocks?|plates?|square|outline|profile|shape)\b", " ", text.lower())
                wish = Wish("", part.get("material") or next((p for _, _, p in paintbox.materials_in(words(text))), ""), part.get("trim", ""), "", (), "",
                            tuple(paintbox.patterns_in(words(part["pattern"]))) if part.get("pattern") else (), 1.0, None, None, None, "")
            else:
                wish = ready or understood(text, part.get("material", ""), part.get("pattern", ""), part.get("trim", ""), str(part.get("says", "")))
        except ValueError as err:
            raise ValueError(f"Part {n}: {err}") from None
        shape = recipes.SHAPES.get(wish.shape)
        size = wish.size
        if "size" in part and shape:
            given = numbers(part["size"], 3, "size: [wide, deep, high]")
            size = given if len(given) == 3 else sized(shape, whole=given[0])
        at = numbers(part.get("at", (0, 0, 0)), 3, "at: [x, y, z]")
        x, y, z = (*at, 0.0, 0.0)[:3]
        turn = numbers(part.get("turn", 0), 3, "turn")
        turn = (0.0, 0.0, turn[0]) if len(turn) == 1 else (*turn, 0.0)[:3]
        if on := part.get("on"):
            under = places[-1] if on is True or str(on).lower() in ("top", "previous", "last") else next((p for p in places if str(on).lower() in (p[0], str(p[1]))), None)
            if under is None:
                raise ValueError(f"Part {n} is on {on!r}, but there is no such part before it. Use its number (1 is the first) or its name")
            a = math.radians(under[5])
            x, y, z = under[2] + x * math.cos(a) - y * math.sin(a), under[3] + x * math.sin(a) + y * math.cos(a), under[4] + z
            turn = turn[0], turn[1], turn[2] + under[5]
        copies, around = max(1, int(part.get("repeat", 1))), int(part.get("around", 0))
        if copies * max(1, around) > 100:
            raise ValueError(f"Part {n}: 100 of one part are the most")
        step = (*numbers(part.get("step", (0, 0, 0)), 3, "step: [x, y, z]"), 0.0, 0.0)[:3]
        spots = [((x + step[0] * k, y + step[1] * k, z + step[2] * k), turn) for k in range(copies)]
        if around:
            far = float(part.get("radius") or 1.0)
            spots = [((p[0] + far * math.sin(a), p[1] - far * math.cos(a), p[2]), (t[0], t[1], t[2] + math.degrees(a))) for p, t in spots for a in (2 * math.pi * k / around for k in range(around))]
        if mirror := str(part.get("mirror", "")).lower():
            if mirror not in ("x", "y"):
                raise ValueError(f"Part {n}: mirror is \"x\" (left and right) or \"y\" (front and back)")
            spots = [s for p, t in spots for s in ((p, t, ""), ((-p[0], p[1], p[2]) if mirror == "x" else (p[0], -p[1], p[2]), (t[0], -t[1], -t[2]) if mirror == "x" else (-t[0], t[1], -t[2]), mirror))]
        for spot, way, *flip in spots:
            number += 1
            first = len(b.faces)
            if shape:
                put_in(b, wish, shape, size, spot, way, number, *flip)
            else:
                with b.put(spot, way, *flip):
                    odd(b, part, wish, number)
            if part.get("name"):  # so that movements find it
                b.faces[first:] = [(str(part["name"]) if name == b.prefix + "body" else name, *rest) for name, *rest in b.faces[first:]]
            if part.get("name") == LOOSE and shape:  # whoever steals it leaves an empty pedestal behind: at a wink it is down inside of the stone
                moves.setdefault("switch", {"seconds": 0.1}).setdefault("slide", {})[LOOSE] = [0, 0, round(-size[2] - 0.05, 3)]
            if shape and shape.moves:
                for word, spec in shape.moves(*size).items():
                    whole = moves.setdefault(word, {"seconds": spec["seconds"]})
                    for what, rows in spec.items():
                        if isinstance(rows, dict):
                            whole.setdefault(what, {}).update({b.prefix + k: v for k, v in rows.items()})
                sounds = sounds or shape.sounds
            if shape and shape.hinges and not any(way[:2]):
                for name, where in shape.hinges(*size).items():
                    if isinstance(where, (list, tuple)):
                        a, (hx, hy, hz) = math.radians(way[2]), where
                        where = [spot[0] + hx * math.cos(a) - hy * math.sin(a), spot[1] + hx * math.sin(a) + hy * math.cos(a), spot[2] + hz]
                    hinges[b.prefix + name] = where
        tall = max((p[2] for _, _, rows in b.faces[first:] for p, _, _ in rows), default=0.0)
        places.append((str(part.get("name", n)).lower(), n, x, y, z + size[2] * shape.top if shape and shape.top is not None else tall, turn[2]))
        told.append((wish, shape, size, len(spots)))
    return b, moves, hinges, sounds, told


def spread(text):
    """"a table with two candles and a book on it" or "a candle on a table" -> parts; else None"""
    text = words(text)
    if m := re.fullmatch(r"(.+?) (?:with|and) (.+?) (?:standing |lying |placed |sitting )?on (?:it|top|top of it)\W*", text):
        under, above = m[1], m[2]
    elif m := re.fullmatch(r"(.+?) (?:standing |lying |placed |sitting )?on (?:top of )?(?:an?|the) (.+)", text):
        under, above = m[2], m[1]
    else:
        return None
    try:
        ground = understood(under)
        things = []
        for bit in re.split(r"\s*(?:,|\band\b)\s*", above):
            if bit:
                count = re.match(rf"(?:.*\b)?({'|'.join(sorted(MANY, key=len, reverse=True))}|\d+) ", bit + " ")
                things += [understood(bit)] * (min(12, int(count[1]) if count[1].isdigit() else MANY[count[1]]) if count else 1)
    except ValueError:
        return None
    shape = recipes.SHAPES[ground.shape]
    if shape.top is None or not things or not under:
        return None
    if ground.shape == "wall" and any(one.shape in HANGS for one in things):  # "swords on a wall" hang there. One stood on top of it
        return None
    room, wide = ground.size[0] * 0.8, sum(t.size[0] for t in things)
    fit = min(1.0, room / wide, ground.size[1] * 0.8 / max(t.size[1] for t in things))
    gap, x, out = (room - wide * fit) / (len(things) + 1), -room / 2, [{"what": under}]
    for n, thing in enumerate(things):
        x += gap + thing.size[0] * fit / 2
        out.append({"thing": thing._replace(size=tuple(v * fit for v in thing.size)), "at": [round(x, 3), round(ground.size[1] * 0.08 * (-1) ** n, 3)], "on": 1, "turn": (0, 14, -9, 21)[n % 4]} | ({"name": LOOSE} if len(things) == 1 and ground.shape == "pedestal" else {}))
        x += thing.size[0] * fit / 2
    return out


def told_of(wish, shape, size):
    """A sentence about what a thing is"""
    main = wish.main or shape.material
    patterns = [p for p in wish.patterns if p != "text"] or ([p for p in paintbox.patterns_in(shape.pattern) if not wish.says or p not in ("runes", "flutes")]
                                                             if paintbox.stuff(main).kind == paintbox.stuff(shape.material).kind and not paintbox.stuff(main).busy else [])
    return (f"{shape.name}, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} m, of {main}" + (f", pattern {' and '.join(patterns)}" if patterns else "")
            + (f", with {wish.trim}" if wish.trim else "") + (f", in {wish.light}" if wish.light else "") + (f", {' and '.join(wish.goods.split())} {'on its boards' if shape.group != 'vessels' else 'in it'}" if wish.goods else "") + (f", it says {wish.says!r}" if wish.says else "") + (f" (I did not use these words: {wish.unused})" if wish.unused else "")
            + (f". Nobody said whom it shows, so it is a {wish.shape.removesuffix(' statue')}. There are also: {', '.join(name.removesuffix(' statue') for name in statues.HAS if name.endswith(' statue') and name != wish.shape)}" if wish.shape in statues.HAS and wish.called in ("statue", "sculpture") else ""))


def title_of(wish):
    """A name for it: Black Metal Box"""
    noun, how = wish.called or wish.shape, ""
    noun = "maypole" if wish.shape == "maypole" else noun  # as everybody calls it, see openair.CENTRAL: what belongs around it looks for that word
    if wish.shape in ("playing cards", "coin stacks", "dice", *recipes.hovering.WORDS, *recipes.ceiling.GOODS):  # one thing that is several
        noun = wish.shape
    if hit := re.match(r"(torn|broken) (.+)", noun):
        how, noun = hit.groups()  # a torn red curtain, and no red torn one
    main = re.sub(r"\s*\bwax$", "", wish.main) if wish.shape != "candle" else wish.main  # a white wedding cake, and not a white wax one
    main = "" if main and " " in main and noun.startswith(f"{main.split()[0]} ") else main  # a black pearl, and no Black Marble Black Pearl
    both = noun if noun.startswith(f"{main} ") else main if main.endswith(f" {noun}") else f"{main} {noun}"  # "a stone cross" of stone, "an old rock" of old rock
    return " ".join(w if n and w in ("of", "a", "an", "the", "on") else w.capitalize() for n, w in enumerate(f"{how} {both}".split()))


def title_upon(what, first):
    """The name of what stands on a pedestal: people speak of the pearl, and of a "Pearl on a Pedestal" both words are found. first: what the main part of it is"""
    those = [row["thing"] for row in spread(what) or () if "thing" in row] if first.shape == "pedestal" else []
    return f"{title_of(those[0])} on a {title_of(first)}" if len(those) == 1 else title_of(first)


def first_of(what, parts=None, size=None, material="", pattern="", trim=""):
    """What the main part of it is: the thing gets its name from that"""
    rows = parts or (None if material or pattern or trim or size else spread(what)) or [{"what": what, "material": material, "trim": trim}]
    for part in rows:
        part = {"what": part} if isinstance(part, str) else part
        if part.get("thing"):
            return part["thing"]
        try:
            return understood(str(part.get("what", "")), part.get("material") or "", "", part.get("trim") or "")
        except ValueError:
            if not parts:
                raise
    return Wish("thing", material, trim, "", (), "", (), 1.0, None, None, None, "")


HOLLOW = ("barrel", "crate", "chest", "vase", "urn", "bucket", "pot", "jug", "basket", "keg", "cauldron", "amphora", "wardrobe")  # one looks into it when it is broken


def made(what, parts=None, size=None, material="", pattern="", trim="", code="thing", seed=None, says=""):
    """-> ([glb.Part], movements or None, sounds, [(Wish, Shape, size, how many)], solid)"""
    seed = sum(ord(c) * (n + 1) for n, c in enumerate(code)) % 97 if seed is None else seed
    if parts and what and not re.search(r"\w", what):
        what = ""
    hung, (state, what) = recipes.ceiling.is_hung(what or ""), ruined.parsed(recipes.ceiling.bare(what or ""))
    if not parts:
        parts = spread(what) if not (material or pattern or trim or size or says) else None
    if not parts:
        one = {"what": what, "material": material, "pattern": pattern, "trim": trim, "says": says}
        parts = [{**one, "size": size} if size else one]
    b, moves, hinges, sounds, told = composed(parts, seed)
    if state:  # a broken chest opens no more
        moves = None
        ruined.broken(b, seed, hollow=any(wish.shape in HOLLOW for wish, *_ in told)) if state == "broken" else ruined.overturned(b, seed)
    fields = list(dict.fromkeys(field for _, field, _ in b.faces))
    large = sum((f.wide + 0.05) * (f.high + 0.05) for f in fields) > 24  # m² of its own: a picture twice as large
    movements = {**moves, **({"hinges": hinges} if hinges else {})} if moves else None
    solid = next((w.solid for w, *_ in told if w.solid is not None), any(s is None or s.solid for _, s, _, _ in told))
    up = recipes.ceiling.hang(b) if not moves and (hung or recipes.ceiling.is_hung("", told)) else 0.0
    done = shapebox.finished(b, code, most=2048 if large else 1024)
    return [part.moved(lambda p: (p[0], p[1], p[2] + up)) for part in done] if up else done, movements, sounds, told, solid and not up


def written(path, made_parts):
    path.parent.mkdir(parents=True, exist_ok=True)
    glb.write(path, made_parts)
    return path
