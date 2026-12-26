"""From a plain sentence to a step that chisel.py does: "add a lattice on top of the lid, black iron, 4 cm high" -> {"do": "add", "shape": "lattice", "rel": "top", "to": "lid", ...}.
FORMS are the shapes and DOES the verbs. One more is one more entry there, and its other half in chisel.py."""
import difflib
import re
from typing import NamedTuple

import paintbox
from naming import singular

MANY = {word: n for n, word in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)} | {"sixteen": 16, "twenty": 20, "a pair of": 2, "some": 3, "several": 4, "a few": 3}
UNITS = {"mm": 0.001, "millimeters": 0.001, "cm": 0.01, "centimeter": 0.01, "centimeters": 0.01, "centimetres": 0.01, "m": 1.0, "meter": 1.0, "meters": 1.0, "metre": 1.0, "metres": 1.0, "ft": 0.3048,
         "feet": 0.3048, "foot": 0.3048, "inch": 0.0254, "inches": 0.0254}
UNIT = rf"({'|'.join(sorted(UNITS, key=len, reverse=True))})\b"
NUMBER = r"(-?\d+(?:\.\d+)?|-?\.\d+)"
SIDES = {"top": "top", "upper side": "top", "lid side": "top", "bottom": "under", "underside": "under", "foot": "under", "base": "under", "front": "front", "back": "back", "rear": "back", "left": "left",
         "right": "right", "up": "top", "upwards": "top", "upward": "top", "down": "under", "downwards": "under", "downward": "under", "forward": "front", "forwards": "front", "backward": "back",
         "backwards": "back", "outwards": "front", "sideways": "right"}
SIDE = rf"({'|'.join(sorted(SIDES, key=len, reverse=True))})\b"
WAYS = {"left": (-1, 0, 0), "right": (1, 0, 0), "front": (0, -1, 0), "back": (0, 1, 0), "top": (0, 0, 1), "under": (0, 0, -1)}


class Form(NamedTuple):
    """A shape as people call it"""
    words: str
    shape: str          # its name in chisel.SHAPES
    size: tuple         # wide, deep, high in meters, if nobody says it
    flat: bool = False  # it lies against a side with its foot: on a wall its height is how far it stands out
    fits: bool = False  # without a size it takes that of the side where it lies
    options: dict = {}


FORMS = (  # those above count first
    Form(r"door ?ways?|arch(?:ed)?[- ]shaped (?:holes?|openings?|cuts?)|arched (?:holes?|openings?|doors?|windows?|cuts?)|gateways?", "doorway", (0.6, 0.3, 1.0), True), Form(r"arch(?:es|way|ways)?", "arch", (1.2, 0.3, 1.6)),
    Form(r"half[- ](?:balls?|spheres?)|hemispheres?|domes?|cupolas?", "dome", (0.6, 0.6, 0.3), True), Form(r"balls?|spheres?|globes?|orbs?|knobs?|beads?", "ball", (0.3, 0.3, 0.3), True),
    Form(r"bowls?|basins?|dish(?:es)?", "bowl", (0.6, 0.6, 0.3), True), Form(r"eggs?", "egg", (0.4, 0.4, 0.55), True), Form(r"drops?|teardrops?|onion domes?", "drop", (0.4, 0.4, 0.6), True),
    Form(r"vases?|urns?|jugs?|amphoras?", "vase", (0.4, 0.4, 0.6)), Form(r"(?:x|diagonal|crossed|criss[- ]?cross)[- ]?(?:lattices?|grids?|grates?|bars|pattern)|lattices?|trellis(?:es)?|criss[- ]?cross", "lattice", (0.8, 0.8, 0.04), True, True),
    Form(r"(?:x|cross)[- ]shaped (?:holes?|openings?|cuts?|slots?|grooves?|lines?)|(?:big |large |single )?(?:x|cross(?:ed bars)?)(?= |$)(?! ?(?:x|by|\d))", "lattice", (0.8, 0.8, 0.04), True, True, {"many": 1, "frame": False}),
    Form(r"grids?|grates?|gratings?|grilles?|mesh", "grid", (0.8, 0.8, 0.04), True, True), Form(r"(?:iron |upright |prison )?bars(?= |,|$)", "bars", (0.8, 0.8, 0.03), True, True),
    Form(r"frames?|borders?|rims?", "lattice", (0.8, 0.8, 0.04), True, True, {"many": 1, "straight": True, "one_way": True}),
    Form(r"rings?|hoops?|bands?|torus|donuts?|straps? around", "ring", (0.4, 0.4, 0.05), True, True), Form(r"tubes?|pipes?|chimneys?|barrels? of a cannon", "tube", (0.3, 0.3, 0.8), True),
    Form(r"pyramids?|(?:square |four[- ]sided )?(?:spikes?|studs?)", "pyramid", (0.08, 0.08, 0.12), True), Form(r"thorns?|cones?|round spikes?|points?", "cone", (0.2, 0.2, 0.4), True),
    Form(r"candles?", "candle", (0.12, 0.12, 0.34)), Form(r"crowns?|tiaras?|diadems?", "crown", (0.26, 0.26, 0.15)), Form(r"flames?|fires?(?= |,|$)", "flame", (0.3, 0.3, 0.5)), Form(r"cushions?|pillows?", "cushion", (0.5, 0.4, 0.14)), Form(r"(?:standing|upright|latin) cross(?:es)?|crucifix(?:es)?", "crucifix", (0.32, 0.06, 0.5)),
    Form(r"horns?|tusks?|claws?|fangs?|talons?|tentacles?", "horn", (0.16, 0.3, 0.6)), Form(r"canop(?:y|ies)", "canopy", (2.0, 1.8, 2.6)), Form(r"buckets?|pails?", "bucket", (0.5, 0.5, 0.6)), Form(r"roofs?|gables?|tents?", "roof", (1.2, 1.0, 0.6)), Form(r"wedges?|ramps?", "wedge", (0.6, 0.8, 0.4)),
    Form(r"stairs?|steps?|staircases?", "stairs", (1.0, 1.2, 0.8)), Form(r"stars?", "star", (0.4, 0.4, 0.05), True), Form(r"hearts?", "heart", (0.4, 0.4, 0.06), True),
    Form(r"crescents?|half[- ]moons?|moons?|sickles?", "crescent", (0.4, 0.4, 0.05), True), Form(r"gems?|jewels?|diamonds?|ruby|rubies|emeralds?|sapphires?", "gem", (0.12, 0.12, 0.08), True),
    Form(r"crystals?|shards?", "crystal", (0.2, 0.2, 0.7), True), Form(r"spirals?|coils?|springs?|helix|corkscrews?", "spiral", (0.4, 0.4, 0.8)), Form(r"wheels?", "wheel", (0.8, 0.8, 0.1), True),
    Form(r"rocks?|boulders?|stones(?= |$)|lumps?|heaps?|mounds?", "rock", (0.8, 0.8, 0.6)), Form(r"cylinders?|columns?|pillars?|rods?|poles?|posts?|round (?:rods?|bars?|legs?|holes?)|logs?|shafts?|sticks?|handles?", "cylinder", (0.2, 0.2, 1.0), True),
    Form(r"discs?|disks?|coins?|round (?:plates?|tops?|slabs?|lids?|bases?|foot|feet)|(?:round |circular )?(?:holes?|openings?)|(?:rivets?|nails?|buttons?)", "cylinder", (0.4, 0.4, 0.05), True),
    Form(r"plates?|panels?|sheets?|tiles?|shutters?", "box", (0.6, 0.6, 0.03), True, True), Form(r"(?:square |rectangular )?(?:slots?|slits?|windows?|notch(?:es)?|grooves?|recess(?:es)?|niches?)|square (?:holes?|openings?)|rectangular (?:holes?|openings?)", "box", (0.3, 0.3, 0.3), True),
    Form(r"lids?", "box", (0.5, 0.5, 0.12), False, True),
    Form(r"box(?:es)?|cubes?|(?:rectangular )?(?:prisms?|cuboids?)|blocks?|bricks?|slabs?|boards?|planks?|beams?|legs?|feet|foot|bases?|walls?|floors?|tops?|bodies|body|seats?|shel(?:f|ves)|blades?|doors?|hinges?|locks?", "box", (0.5, 0.5, 0.5)),
)
THINGS = []  # [function(noun) -> (its code, (wide, deep, high)) or None]: begun.py puts in what the game has. "A sword on the front of the rack" is one of the game's own swords
TALL = {"cylinder", "cone", "horn", "tube", "crystal", "spiral", "drop", "vase", "pyramid"}  # "0.5 m long" is their height
SOME = r"(?:(?:some|an?|the|one|two|three|four|five|six|\d|many|few|several|deep|fine|small|large|big|long|thin|visible|subtle|light|heavy|more|green|old|and) )*"
WORN = r"(?:scratch(?:es)?|dents?|chips?|nicks?|scars?|damages?|wear|weathering|erosion)"
GROWN = {"moss": "mossy", "rust": "rusty", "blood": "bloody", "snow": "snowy", "dirt": "dirty", "mud": "dirty", "soot": "dirty", "grime": "dirty"}  # what lies on a thing changes how it looks, and is no piece
PUT = r"(?:add|put|make|cut|carve|draw|create|place|spread|give (?:the |it |its )?(?:[a-z0-9]+ )?)"
DOES = (  # (what a step begins with, the verb)
    (r"(?:add|put) (?:\w+ )?fittings (?:in|at|on|to) (?:the |all )?corners\b", "fittings"), (r"take off the weapons\b", "bare"), (r"break a hole into\b", "break"), (r"(?:put|fit|add) .{0,30}\bplates on both sides\b", "plated"), (r"put .{0,30}\bbands around everything$", "bands"), (r"(?:take off|lose) (?:the |a )?(?:(?:left|right|front|back) )?wheel\b", "lose"), (r"change the number of\b", "count"),
    (rf"{PUT} ?{SOME}cracks?\b(?! open)|crack\b|make .{{1,40}}\bcracked$", "crack"), (r"make .{1,40}\b(?:round|circular|cylindrical)(?: (?:from above|all around|like a (?:drum|barrel|tower)))?$", "circle"),
    (rf"{PUT} ?{SOME}{WORN}\b", "rough"), (r"make .{1,40}\b(?:chipped|damaged|eroded|scratched)(?: by .*)?$", "rough"), (rf"{PUT} ?{SOME}(?:{'|'.join(GROWN)})\b(?! ?(?:covered|colou?red))|make .{{1,40}}\b(?:{'|'.join(GROWN.values())})$", "grow"),
    (r"(?:cut|carve|bend|curve|turn|shape|form)\b.*\b(?:spiral|helix|helical|corkscrew)\b", "twist"),
    (r"undo\b", "undo"), (r"make (?:the )?(?:top|bottom|upper|lower)\b.*\b(?:narrower|thinner|smaller|slimmer|wider|broader|larger)\b", "taper"), (r"make .{1,40}\b(?:rough\w*|uneven|battered|dented|bumpy)(?: by .*)?$", "rough"),
    (r"make .{1,40}\b(?:round|rounder|rounded)(?: by .*)?$", "round"), (r"make .{1,40}\b(?:smooth\w*)(?: by .*)?$", "smooth"),
    (r"(?:cut|saw|slice|chop|take|trim) off\b|trim\b", "trim"), (r"(?:cut|carve|drill|punch|make|bore)\b.*?\b(?:holes?|openings?|doorways?|windows?|slots?|slits?|notch\w*|grooves?|niches?)\b|cut\b|carve\b|drill\b|punch\b|subtract\b", "cut"),
    (r"hollow\b|(?:make|let) .{1,40}\bhollow\b", "hollow"), (r"(?:bend|curve|arch|bow)\b(?! (?:called|of|over|with|on|at|made))", "bend"), (r"(?:twist|wring)\b", "twist"),
    (r"(?:taper|narrow|widen|sharpen|flare)\b|make .{1,40}\b(?:narrower|thinner|wider|pointed) (?:at|towards|to) the\b", "taper"), (r"(?:swell|bulge|belly|pinch|fatten)\b", "swell"),
    (r"(?:round|bevel|soften|chamfer)\b(?= (?:off |out |the |all |every|its |edges|corners|it))|take the edges off", "round"), (r"smooth(?:en)?\b", "smooth"),
    (r"(?:rough(?:en)?|weather|dent|batter|crumple|wrinkle|deform|erode)\b", "rough"), (r"(?:repeat|copy|duplicate|multiply|array)\b", "repeat"), (r"mirror\b", "mirror"),
    (r"(?:hinge|open)\b|(?:the |its )?.{1,30}\b(?:opens?|swings?|is hinged|folds?)\b", "hinge"), (r"(?:the |its )?.{1,30}\b(?:turns|spins|rotates)\b", "spin"),
    (r"(?:rename|call)\b", "rename"), (r"(?:split|separate|divide)\b|make the (?:top|bottom|front|back|left|right|upper|lower)\b.*\b(?:a|its own|an own) (?:own )?piece", "split"),
    (r"(?:move|shift|lift|raise|lower|slide|push|pull)\b", "move"), (r"(?:turn|rotate|tilt|lean|lay|flip|spin)\b", "turn"),
    (r"(?:scale|resize|enlarge|shrink|stretch|size|grow|flatten)\b|make .{1,60}\b(?:larger|smaller|bigger|higher|taller|longer|shorter|lower|deeper|thicker|thinner|wider|narrower|as large|the size|times|wide|deep|high|tall|long|thick)\b", "size"),
    (r"(?:paint|colou?r|cover|texture|gild)\b|(?:make|let) .{1,60}", "paint"), (r"(?:remove|delete|drop|erase|take away|get rid of)\b", "remove"), (r"(?:simplify|reduce|decimate)\b|fewer (?:faces|triangles)", "simpler"),
    (r"(?:add|put|place|attach|set|create|build|give|make|glue|mount|stand|hang|fix|join|draw|with|and|then|also|now|an?|the|another|one|two|three|four|five|six|eight)\b|\d+ ", "add"),
)
FILL = r"\b(?:the|an?|of|with|and|it|its|is|be|to|in|on|at|by|for|that|as|so|piece|pieces|shape|shaped|made|make|out|from|new|please|then|also|now|all|every|each|whole|model|side|sides|edge|edges|" \
       r"corner|corners|face|surface|wall|walls|end|has|have|thing|part|parts|looks?|like|some|will|should|must|if|you|can|we|i|up|down|over|across|along|goes|go|which|size|sized|about|only|just|" \
       r"simple|spiral|helical|helix|grooves?|corkscrew|into|hanging|vertical|horizontal|axis|create|creating|form|forming|pattern|slightly|diameter|high|rectangular|proper|visible|itself|long|flat|round|square|small|large|big|thin|thick|hole|holes|laid|lying|standing|centered|centred|center|centre|middle|exactly|completely|entirely|evenly|spaced|spread|row|degrees?|left|right|front|back|top|bottom|upwards?|downwards?|arched|hollow|undo|rough|smooth|narrower|wider|smaller|larger|rounder|rounded|own|between|them|their|color|colou?red|texture|material)\b"


CODE = r"\b(?:[a-z]{1,2}\d|plc|tm|nw|c|it)_\w+"  # a blueprint keeps its name


def words_of(text):
    text = str(text).lower().replace("’", "'").replace("×", " x ").replace("°", " degrees ").replace("%", " percent ")
    text = re.sub(r"[\"“”']", " ", re.sub(r"(\d),(\d{3})\b", r"\1\2", text))
    return re.sub(r"\s+", " ", re.sub(r"(?<=[a-z])[-/_](?=[a-z])", " ", re.sub(CODE, lambda m: m[0].replace("_", "\0"), text))).replace("\0", "_").strip(" .;")


def meters(number, unit):
    return float(number) * UNITS[unit or "m"]


class Text:
    """A sentence from which each reader takes its words away. What is left was not understood"""
    def __init__(self, text, names):
        self.whole = self.text = words_of(text)
        self.names = names

    def take(self, pattern, again=False):
        """The first place that fits, or None"""
        found = re.search(pattern, self.text)
        if found:
            self.text = re.sub(r"[ ,]*,[ ,]*", " , ", f"{self.text[:found.start()]} , {self.text[found.end():]}")
        return found

    def piece(self, pattern="", needed=True):
        """The name of a piece behind some words, and takes it"""
        them = "|".join(sorted((re.escape(n) + ("s?" if not n.endswith("s") else "") for n in self.names), key=len, reverse=True))
        if them and (found := self.take(rf"{pattern}(?:the |its |my |this |that |both |all )*(?:({them})\b)(?: piece\b)?")):
            said = found.group(found.lastindex)
            return next((n for n in self.names if n == said or f"{n}s" == said), said)
        if found := self.take(rf"{pattern}\b(?:it(?:self)?|them|everything|all(?: of it| pieces)?|the whole(?: thing| model)?|the (?:model|sculpture|thing|rest|whole))\b"):
            return "all"
        if needed and pattern and (found := self.take(rf"{pattern}(?:the |its |an? )*([a-z]+[0-9]*)\b")):
            return found.group(found.lastindex)
        return None


def number_before(text, noun):
    """How many of them: "four legs" """
    found = re.search(rf"\b({'|'.join(sorted(MANY, key=len, reverse=True))}|\d{{1,2}})(?: [a-z]+){{0,4}}? (?:{noun})", text)
    return (int(found[1]) if found[1].isdigit() else MANY[found[1]]) if found else 1


def look_in(text):
    """The material with its patterns, and takes them. A color alone gets the material of what it stands on"""
    out, spans = [], paintbox.materials_in(text.text)
    marks = [(a, b, name) for a, b, name in paintbox.marks_in(text.text) if not any(a < d and c < b for c, d, _ in spans)] if re.search(r"\b(?:with|pattern|carved|engraved|decorated)\b", text.text) else []
    if spans:
        out.append(spans[-1][2])
    elif color := paintbox.only_color(text.text):
        out.append(color)
        spans = [(m.start(), m.end(), color) for m in re.finditer(re.escape(color), text.text)][:1]
    for a, b, _ in sorted([*spans, *marks], reverse=True):
        text.text = f"{text.text[:a]} , {text.text[b:]}"
    return " with ".join(filter(None, [" ".join(out), ", ".join(dict.fromkeys(name for *_, name in marks))]))


def moved_in(text):
    out = [0.0, 0.0, 0.0]
    while found := text.take(rf"(?:moved |shifted |raised |lifted |and )?(?:by )?{NUMBER} ?{UNIT}(?: further| more)? (?:to(?:wards)? )?(?:the )?(up|down|left|right|front|back|forwards?|backwards?|higher|lower|above|below|upwards?|downwards?)\b(?! of)(?! edge)"):
        way = WAYS[{"higher": "top", "above": "top", "lower": "under", "below": "under"}.get(found[3]) or SIDES[found[3]]]
        out = [a + b * meters(found[1], found[2]) for a, b in zip(out, way)]
    return out if any(out) else None


def turn_in(text, verb=False):
    """Degrees around x, y, z"""
    if found := text.take(rf"\b(?:turned|tilted|leaning|rotated|leans?|tilts?)?(?: by)? ?{NUMBER} degrees?(?: (?:to(?:wards)? |around |about )?(?:the )?(left|right|front|back|forwards?|backwards?|x|y|z|sideways|clockwise|counterclockwise|up|down)\b(?: axis)?)?"):
        much, way = float(found[1]), found[2] or "z"
        lean = re.search(r"\b(?:lean\w*|tilt\w*|lay)\b", found[0]) or verb and re.search(r"\b(?:lean|tilt|lay|flip)\b", text.whole)
        if way in ("left", "right", "sideways") and not lean:
            way = "z" if way != "left" else "clockwise"
        x, y, z = {"left": (0, -1, 0), "right": (0, 1, 0), "sideways": (0, 1, 0), "x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1), "clockwise": (0, 0, -1), "counterclockwise": (0, 0, 1), "up": (0, 0, 1),
                   "down": (0, 0, 1)}.get(way) or ((1, 0, 0) if SIDES[way] == "front" else (-1, 0, 0))
        return [much * x, much * y, much * z]
    if text.take(r"\bupside down\b"):
        return [180, 0, 0]
    if found := text.take(r"\b(?:lying|laid|on its side)(?: (?:along|from|to) (?:the )?(left|right|front|back|x|y)(?: to (?:the )?(?:left|right|front|back))?)?\b(?! (?:flat|on|in|under))"):
        return [90, 0, 0] if found[1] in ("front", "back", "y") else [0, 90, 0]
    return None


def size_in(text, form):
    """[wide, deep, high], None for what nobody said"""
    size, tall, flat = [None] * 3, form.shape in TALL, form.flat and form.fits
    if m := text.take(rf"{NUMBER} ?(?:{UNIT})? ?(?:x|by) ?{NUMBER} ?(?:{UNIT})?(?: ?(?:x|by) ?{NUMBER} ?(?:{UNIT})?)?(?: in size)?(?: \(?(?:wide|w)\b[^,]{{0,30}}(?:high|tall|h)\b\)?)?"):
        unit = m[6] or m[4] or m[2]
        size = [meters(v, u or unit) if v else None for v, u in ((m[1], m[2]), (m[3], m[4]), (m[5], m[6]))]
        if not m[5] and tall:
            size = [size[0], size[0], size[1]]
    axes = {"wide": (0,), "width": (0,), "broad": (0,), "deep": (1,), "depth": (1,), "high": (2,), "tall": (2,), "height": (2,), "across": (0, 1), "diameter": (0, 1), "in diameter": (0, 1),
            "long": (2,) if tall else (0,), "length": (2,) if tall else (0,), "thick": (2,) if flat or form.shape in ("cylinder",) and not form.size[2] > 0.5 else (0, 1) if tall else (1,),
            "thickness": (2,) if flat else (0, 1) if tall else (1,)}
    said = "|".join(sorted(axes, key=len, reverse=True))
    for pattern, swap in ((rf"{NUMBER} ?{UNIT} (?:in )?({said})\b", False), (rf"\b({said}) (?:of |is |= ?)?{NUMBER} ?{UNIT}", True)):
        while m := text.take(pattern):
            way, number, unit = (m[1], m[2], m[3]) if swap else (m[3], m[1], m[2])
            for axis in axes[way]:
                size[axis] = meters(number, unit)
    if m := text.take(rf"\bradius (?:of |is |= ?)?{NUMBER} ?(?:{UNIT})?|{NUMBER} ?{UNIT} (?:in )?radius\b"):
        size[0] = size[1] = 2 * (meters(m[1], m[2]) if m[1] else meters(m[3], m[4]))
    if size == [None] * 3 and (m := text.take(rf"\b(?:size (?:of )?)?{NUMBER} ?{UNIT}(?! apart)")):
        size = [meters(m[1], m[2])] * 3 if not form.flat or form.shape in ("ball",) else [meters(m[1], m[2])] * 2 + [None]
    return size


def place_in(text):
    """Where it is put: {"rel": ..., "to": ..., ...}"""
    out = {}
    if m := text.take(rf"\b(?:at|to|position(?:ed)?(?: at)?|centered at) ?\(?\[?(?:x ?=? ?)?{NUMBER} ?(?:m)?,? ?(?:y ?=? ?)?{NUMBER} ?(?:m)?,? ?(?:z ?=? ?)?{NUMBER}(?: ?m\b)?\]?\)?"):
        return {"at": [float(m[1]), float(m[2]), float(m[3])]}
    text.text = re.sub(r"\b(?:upper|lower|top|bottom)(?: (?:part|half|center|centre|middle))?(?: of the| at the| in the)? (front|back|left|right)\b", r"\1", text.text)  # "at the bottom front" is in front, and an opening begins at the ground anyway
    if found := text.take(r"\b(?:one )?(on|at|in|under|below|beneath|on top of|above)? ?(?:each of )?(?:the |all |each |every |its )*(?:four |4 )?(top |upper |bottom |lower )?corners?\b(?: of)?"):
        where = "top" if found[1] == "on top of" or (found[2] or "").strip() in ("top", "upper") else "under" if found[1] in ("under", "below", "beneath") or (found[2] or "").strip() in ("bottom", "lower") else None
        return {"rel": "corners", "where": where, "to": text.piece() or "all"}
    if text.take(r"\bon (?:each|both|the|its) (?:of the )?(?:arm ?rests?|arms)\b"):
        return {"rel": "ledges", "to": "all"}
    if text.take(r"\bon the (?:rim|edge|brim)\b(?: of)?"):
        return {"rel": "rim", "to": text.piece() or "all"}
    if text.take(r"\bover the middle of\b"):
        return {"rel": "over", "to": text.piece() or "all"}
    if limbs := "|".join(re.escape(n) for n in text.names if re.match(r"(?:left|right) \w+", n)):  # "in the right hand" is a piece, and no side
        if m := text.take(rf"\b(in|into|on|onto|at|to|from) (?:the |its |his |her )?({limbs})\b"):
            return {"rel": "top" if m[1] in ("on", "onto") and "hand" not in m[2] else "inside", "to": m[2]}
    if (m := re.search(r"\b(hanging |hangs |hung )?(from|under|at|on|to|below) (?:the )?(?:very )?(?:end|tip|bend|curve|hook|arm)(?: of)? ", text.text)) and (to := text.piece(re.escape(m[0]), False)):
        return {"rel": "tip", "to": to, "hangs": bool(m[1]) or m[2] in ("from", "under", "below")}
    if text.names and (m := text.take(r"\b(from|under|at|on|below) (?:the )?(?:top|end|tip) of (?:the |its )?(?:bend|curve|arch|hook|arm)\b")):
        return {"rel": "tip", "to": text.names[-1], "hangs": m[1] in ("from", "under", "below")}
    sides = (rf"\b(?:on|onto|at|in|into|to|through|against|over|along|across|around|from)? ?(?:the |its )?{SIDE}(?: side| face| wall| end| edge| part)?(?: of)? ", None)
    for pattern, more in ((r"\b(?:on top of|ontop of|onto|upon|above|on to) ", {"rel": "top"}), (r"\b(?:under|below|beneath|underneath) ", {"rel": "under"}),
                          (r"\b(?:to )?(?:the )?(left|right) of ", "beside"), (r"\bin front of ", {"rel": "front", "low": True}), (r"\bbehind ", {"rel": "back", "low": True}),
                          (r"\b(?:beside|next to) ", {"rel": "right", "low": True}), (r"\baround ", {"rel": "around"}), sides,
                          (r"\b(?:on|over|across) ", {"rel": "top"}), (r"\b(?:inside|in the middle of|within|in|into|through|to|against|at|out of|from) ", {"rel": "inside"})):
        at = text.text
        if more is None:
            found = next((m for m in re.finditer(pattern, at) if m[1]), None)
            if not found:
                continue
            side = SIDES[found[1]]
            to = text.piece(pattern.replace(SIDE, f"{found[1]}\\b"), False)
            if not to:  # "on the front": of all that is there
                again = text.take(pattern.replace(SIDE, f"{found[1]}\\b").rstrip() + r"(?=[ ,.]|$)")
                to = "all" if again else None
            if to:
                return {"rel": side, "to": to}
            continue
        if not re.search(pattern, at):
            continue
        said = re.search(pattern, at)
        if to := text.piece(pattern, False):
            return {**({"rel": said[1], "low": True} if more == "beside" else more), "to": to}
    return out


def row_in(text):
    """How several of them stand: in a circle, in a row, or spread over a piece"""
    row = {}
    if m := text.take(rf"\b(?:{NUMBER} ?{UNIT}) apart\b|\bevery {NUMBER} ?{UNIT}|\bgap of {NUMBER} ?{UNIT}"):
        number, unit = next((m[i], m[i + 1]) for i in (1, 3, 5) if m[i])
        row["gap"] = meters(number, unit)
    if text.take(r"\b(?:in|as|to) (?:a )?(?:full )?(?:circle|ring)\b(?: of)?"):
        row["circle"] = True
    if over := text.piece(r"\b(?:spread |spaced )?(?:evenly )?(?:along|across) ", False):
        row["over"] = over
    if m := text.take(rf"\b(?:in (?:a )?rows? )?(?:from|to) (?:the )?(left|right|front|back|top|bottom)(?: to (?:the )?(left|right|front|back|top|bottom))?\b"):
        row["side"] = SIDES[m[2] or m[1]]
    elif m := text.take(r"\b(?:in (?:a )?rows? )?(upwards?|downwards?|backwards?|forwards?)\b"):
        row["side"] = SIDES[m[1]]
    text.take(r"\bin (?:a )?rows?\b")
    return row


def form_in(text):
    """(the Form, how the sentence calls it), of the first that its words name"""
    said = re.sub(r"\bon the (?:rim|edge|brim) of\b", "on", text.text)  # that is a place, and no frame
    head = re.split(r" (?:on|under|at|around|in|inside|behind|beside|next to|left of|right of|above|below|through|into|out of|made of|hanging|hangs|from) ", said)[0]
    below = "|".join(["on top", *(re.escape(n.lower()) for n in sorted(text.names, key=len, reverse=True))])
    for some in (head, re.sub(rf"(?<![a-z])(?:{below})(?![a-z])", "_", said)):  # what it stands on isn't what is added
        hits = [(m.start(), -(m.end() - m.start()), form, m[0]) for form in FORMS for m in re.finditer(rf"(?<![a-z])(?:{form.words})(?![a-z])", some)]
        hits = [h for h in hits if not (generic(h[2], h[3]) and re.search(r"\b(?:to|on|onto|into|across|over|around|at|from) (?:the |its )$", some[:h[0]]))]  # "cracks to the body" are no body
        spans = [(a, b) for a, b, _ in paintbox.materials_in(some)]
        if real := [h for h in hits if not any(a <= h[0] and h[0] - h[1] <= b for a, b in spans)] or hits:
            _, _, form, said = min(real, key=lambda h: (generic(h[2], h[3]), h[0], h[1]))
            return form, said.strip()
    return None, ""


def generic(form, said):
    """What only names a part ("a lid") tells less than a shape ("a round plate as lid")"""
    return form in FORMS[-2:] and not re.fullmatch(r"box(?:es)?|cubes?|blocks?|bricks?|slabs?|boards?|planks?|beams?", said)


def spots_in(text):
    """[(a, b)] or [(a, b, c)] of a list of spots: "0,0 1,0 0.5,1" """
    return [tuple(float(v) for v in re.split(r"[ ,]+", m[0].strip(" ()[]"))) for m in re.finditer(r"[(\[]? ?-?\d*\.?\d+ ?, ?-?\d*\.?\d+(?: ?, ?-?\d*\.?\d+)? ?[)\]]?", text)]


def drawn(text):
    """A shape that somebody draws themselves: an outline, a profile or a bar along spots -> (shape, options, size) or None"""
    if m := re.search(r"\b(outline|profile|path|along|through|bar from|rod from|beam from|from)\b(?: of| the| spots| points|:)* ((?:[(\[]? ?-?\d*\.?\d+ ?, ?-?\d*\.?\d+(?: ?, ?-?\d*\.?\d+)? ?[)\]]?(?: ?(?:to|then|and|;|,|->) ?| )?)+)", text.text):
        spots, kind = spots_in(m[2]), m[1]
        kind = kind if kind in ("outline", "profile") else "path"
        if len({len(s) for s in spots}) != 1 or len(spots) < (3 if kind == "outline" else 2) or len(spots[0]) != (3 if kind == "path" else 2):
            raise ValueError({"outline": "an outline needs three or more spots x,z seen from the front, such as: outline 0,0 1,0 0.5,0.8", "path": "a bar needs two or more spots x,y,z, such as: a rod from 0,0,0 to 0,0.2,0.5",
                              "profile": "a profile needs two or more spots radius,height from below, such as: profile 0.3,0 0.1,0.2 0.4,0.6"}[kind])
        text.text = f"{text.text[:m.start()]} , {text.text[m.end():]}"
        return kind, spots
    return None


def named_in(text):
    """The name that somebody gives, and takes it"""
    found = text.take(r"\b(?:called|named|name it|call it|as) (?:the |an? )?([a-z][a-z0-9 ]{0,22}?)(?=\s*(?:$|[,.;:]|\b(?:of|on|at|over|under|in|with|made|around|that|from|and|\d)\b))")
    return found[1].strip() if found else ""


def thing_in(text):
    """What of the game is to be added, for what no shape is named -> (Form with its code, how the sentence calls it) or (None, "")"""
    head = re.split(r" (?:on|onto|under|at|around|in|inside|into|behind|beside|next to|left of|right of|above|below|against|across|along|to|of|from|hanging|leaning|standing|lying) | , ", f" {text.text} ")[0]
    nouns = re.sub(rf"^ *(?:add|put|place|attach|set|hang|mount|stand|lay|lean|make|create|give it)?\b *(?:(?:{'|'.join(sorted(MANY, key=len, reverse=True))}|an?|the|\d+|small|large|big|little|tiny|old) +)*", "", head).split()
    for n in range(len(nouns)):  # "iron candle holder", then "candle holder"
        said = " ".join(nouns[n:])
        for find in THINGS if len(said) > 2 else ():
            if found := find(singular(said)):
                return Form(re.escape(said), "thing", found[1], False, False, {"thing": found[0]}), said
    return None, ""


def shaped(text, for_cut=False):
    """What add and cut need"""
    name, (form, said), own = named_in(text), form_in(text), drawn(text)
    if not form and not own and not for_cut:
        form, said = thing_in(text)
    if own:
        form = Form("", own[0], (0.1, 0.1, 0.1))
    if not form:
        if re.search(r"\b(?:lines?|diagonal\w*|pattern|strips?|bands?|cross\w*)\b", text.text):
            raise ValueError(f"no shape is named in it. Lines that cross are a lattice: \"add an x lattice on top of the {text.names[0] if text.names else 'body'}, rusty iron, 3 cm high\"")
        near = [w for t in text.text.split() for w in difflib.get_close_matches(t, NAMES, 2, 0.8)]
        raise ValueError(f"no shape is named in it.{' Do you mean ' + ' or '.join(dict.fromkeys(near)) + '?' if near else ''} Shapes are: {', '.join(NAMES)}; or your own: outline 0,0 1,0 0.5,0.8")
    many, options = number_before(text.text, form.words) if said and form.words else 1, dict(form.options)
    text.take(rf"\b(?:{'|'.join(sorted(MANY, key=len, reverse=True))}|\d{{1,2}})(?= (?:[a-z]+ ){{0,4}}{re.escape(said)})") if many > 1 else None
    if m := text.take(r"\b(\d+|three|four|five|six|eight|ten|twelve)[ -](?:sided|pointed|spoked|armed)\b"):
        count = int(m[1]) if m[1].isdigit() else MANY[m[1]]
        options.update({"many": count} if form.shape in ("star", "wheel") else {"sides": count} if form.shape == "pyramid" else {"sides_": count})
    if m := text.take(r"\b(?:with |of )?(\d+|two|three|four|five|six|seven|eight|nine|ten|twelve) (bars|spokes|turns|steps|cells|fields|points|windings)\b"):
        options["many"] = int(m[1]) if m[1].isdigit() else MANY[m[1]]
    if m := text.take(rf"\b(?:bars?|walls?|wire|sides) (?:of |are |is )?{NUMBER} ?{UNIT}(?: thick| wide)?|{NUMBER} ?{UNIT}(?: thick)? (?:bars|walls?|wire|sides)\b"):
        wide = meters(m[1] or m[3], m[2] or m[4])
        options["wall" if form.shape in ("tube", "arch") else "thick"] = wide
    if said:
        text.text = re.sub(rf"\b{re.escape(said)}\b", " , ", text.text, count=1)
    step = {"shape": form.shape, "options": options}
    if own:
        kind, spots = own
        if kind == "path":
            thick = text.take(rf"{NUMBER} ?{UNIT}(?: thick| wide| in diameter)?")
            tip = text.take(rf"\bto {NUMBER} ?{UNIT} at (?:the|its) (?:end|tip)|\b(?:to a point|pointed)\b")
            options.update(spots=spots, thick=meters(thick[1], thick[2]) if thick else 0.05, **({"tip": meters(tip[1], tip[2]) if tip[1] else 0.0} if tip else {}))
        else:
            deep = text.take(rf"{NUMBER} ?{UNIT}(?: (?:thick|deep))?") if kind == "outline" else None
            options["spots"], step["size"] = spots, [0.1, meters(deep[1], deep[2]) if deep else 0.1, 0.1]
        step.setdefault("size", [0.1] * 3)
    return step, form, said, name, many


def added(text):
    step, form, said, name, many = shaped(text)
    own = "size" in step
    row, far = {}, text.take(rf"\b{NUMBER} ?{UNIT}(?= (?:away )?(?:to the )?(left of|right of|in front of|behind|above|below|under|over)\b)")
    if re.search(r"\b(?:in (?:a )?(?:full )?(?:circle|ring|row)|apart|spread|every \d|spaced)\b", text.text):
        around = re.search(r"\baround\b", text.text)
        row = row_in(text)
        if row.get("circle") and around:
            row["to"] = text.piece(r"\baround ") or "all"
    moved, turn = moved_in(text), turn_in(text)
    if far:
        way = WAYS[{"left of": "left", "right of": "right", "in front of": "front", "behind": "back", "above": "top", "over": "top"}.get(far[3], "under")]
        moved = [a + b * meters(far[1], far[2]) for a, b in zip(moved or (0, 0, 0), way)]
    place = place_in(text)
    if own and step["shape"] == "path":
        place = {}
    if not own:
        size, usual = size_in(text, form), form.size
        fits = form.fits and place.get("rel") in (*WAYS, "around") and not place.get("low")
        if place and not fits and (free := [i for i, v in enumerate(size) if v is None]) and (len(free) == 3 or form.shape == "box"):
            step["free"] = free  # nobody said them, so they are made to fit what it is put on. A ball of which one side is known is known
        if fits and re.fullmatch(r"lids?", said):
            step["cover"] = 1.02
        if any(v is not None for v in size) and not fits:
            if size[0] is None and size[1] is not None and abs(usual[0] - usual[1]) < 1e-6:
                size[0] = size[1]
            much = next(v / u for v, u in zip(size, usual) if v is not None)
            if size[1] is None and size[0] is not None and abs(usual[0] - usual[1]) < 1e-6:
                size[1] = size[0]
            size = [v if v is not None else u * (much if form.shape != "box" else 1) for v, u in zip(size, usual)]
        elif not fits:
            size = [*usual]
        elif form.shape == "ring" and place["rel"] == "around":
            step["cover"] = 1.0
        if fits and form.shape in ("ring",) and place["rel"] != "around":
            step["square"] = True
        if any(v is not None and not 0.002 <= v <= 40 for v in size):
            raise ValueError("a side has 0.002 to 40 m. People are about 1.9 m high")
        step.update(size=size, usual=usual)
    step.update(name=name or singular_name(said, form), flat=form.flat, **place)
    if step["shape"] == "canopy":  # it stands on its posts over what is there
        step.update(rel="above", to=place.get("to") or "all")
        step.pop("free", None)
    if step["shape"] == "thing":
        wide, deep, high = form.size
        long_ = deep > 2 * max(wide, high) and "statue" not in said and not step["options"]["thing"].startswith("c_")  # a lion with its tail is long, too, and lay on its side
        if long_ and (place.get("rel") not in ("top", None) or text.take(r"\b(?:standing|upright|vertical(?:ly)?)\b")):  # a sword lies in the game's files, and at a wall or in a hand it stands
            step["options"]["upright"] = True
            step["size"], step["usual"] = [step["size"][n] for n in (0, 2, 1)], (wide, high, deep)
        hand = re.search(r"\b(?:(left|right) )?hands?\b", text.whole)
        if hand:
            step["options"]["grip"] = hand[1] or "right"
            text.take(r"\bhands?\b")
            step.update(rel="inside", to=place.get("to") if "hand" in str(place.get("to")) else "all")
            step.pop("free", None)
        if place.get("rel") == "top" and long_ and not step["options"].get("upright"):  # a sword lies on its flat side
            step["options"]["lies"] = True
        if "shield" in said:
            step["options"]["faces"] = (hand and hand[1]) or "left"
    if step.get("rel") == "corners":
        many = 1
    if many > 1:
        if "over" not in row and "circle" not in row and "gap" not in row and place.get("to"):
            row["over"] = place["to"]
        if row.get("circle") and place.get("to"):
            row.setdefault("to", place["to"])
        elif row.get("circle") and row.get("to"):  # they stand around it, on its ground
            step.update(rel="front", to=row["to"], low=True)
        if place.get("rel") in ("left", "right"):
            row.setdefault("side", "back")
        step.update(many=min(many, 40), row=row)
    if moved:
        step["moved"] = moved
    if turn:
        step["turn"] = turn
    step["look"] = look_in(text)
    return step


def singular_name(said, form):
    words = re.sub(r"\b(?:round|square|x|diagonal|crossed|big|large|single|half|iron|upright)\b", " ", said).split()
    return singular(words[-1]) if words else form.shape


def cut_out(text):
    text.take(r"^(?:cut|carve|drill|punch|make|bore|subtract)(?: out)?\b")
    if (tool := text.piece(r"^ ?,? ?", False)) and re.search(r"\b(?:from|out of|into|off)\b", text.text):
        return {"with": tool, "to": text.piece(r"\b(?:from|out of|into|off) ")}
    step, form, said, _, many = shaped(text, True)
    through = bool(text.take(r"\b(?:right |all the way |straight |completely |goes |going )*through\b")) or form.shape == "doorway" and bool(re.search(r"door|gate|window", said))  # an oven has its opening only in front
    text.text = re.sub(r" , (?=(?:the |its )?(?:front|back|left|right|top|bottom|\w+))", " in ", text.text, count=1) if through and not re.search(r"\b(?:in|into|on|out of|from)\b", text.text) else text.text
    row, moved, turn = row_in(text) if many > 1 else {}, moved_in(text), turn_in(text)
    deep = text.take(rf"{NUMBER} ?{UNIT} deep\b(?! x)|\b(?:to )?(?:a )?depth (?:of )?{NUMBER} ?{UNIT}")
    size, place = step.get("size") or size_in(text, form), place_in(text)
    if "size" not in step:
        if not any(size):
            step["fits"] = True
        wide = size[0] or size[1] or size[2] or form.size[0]
        round_ = form.shape in ("cylinder", "star", "ball", "heart", "crescent", "dome", "pyramid", "cone")
        size = [wide, size[1] if size[1] is not None and form.shape != "doorway" else size[2] if size[2] is not None else wide if round_ else form.size[2] if form.shape == "doorway" else wide, 0]
    step.update(size=size, through=through, **place)
    if step.get("rel") in ("inside", "around", None):
        step["rel"] = "front" if form.shape == "doorway" else "top"
    if form.shape == "doorway" or text.take(r"\b(?:at|on|from) the (?:ground|floor)\b"):
        step["low"] = True
    if deep:
        step["deep"] = meters(deep[1] or deep[3], deep[2] or deep[4])
    if many > 1:
        step.update(many=min(many, 24), row={"over": step.get("to"), "side": "right", **row} if not row.get("gap") else row)
    if moved:
        step["moved"] = moved
    if turn:
        step["turn"] = turn
    if look := look_in(text):
        step["look"] = look
    return step


def share_in(text):
    """1.5 of "1.5 times", "150 percent", "half", "twice" """
    if m := text.take(rf"\b(?:to |by )?{NUMBER} ?(percent|times)\b(?: as)?(?: (?:larger|smaller|bigger|of its (?:width|size|height)))?"):
        much = float(m[1]) / (100 if m[2] == "percent" else 1)
        return 1 / much if "smaller" in m[0] and much > 1 else 1 + much if m[2] == "percent" and re.search(r"larger|bigger", m[0]) else 1 - much if m[2] == "percent" and "smaller" in m[0] else much
    for word, much in (("twice", 2.0), ("double", 2.0), ("half", 0.5), ("a third", 0.333), ("a quarter", 0.25), ("to a point", 0.02), ("pointed", 0.02), ("a point", 0.02)):
        if text.take(rf"\b(?:to |by )?{word}\b(?: as large| its (?:width|size))?"):
            return much
    return None


def meters_in(text):
    found = text.take(rf"\b(?:by |with |about )?{NUMBER} ?{UNIT}(?: (?:deep|thick|wide|high))?")
    return meters(found[1], found[2]) if found else None


def side_in(text):
    found = text.take(rf"\b(?:to(?:wards)?|at|on|from|in)? ?(?:the |its )?{SIDE}(?: edge| side| end| half| part)?")
    return SIDES[found[1]] if found else None


def plain(do):
    """For verbs that take a piece, a side, a measure and a share"""
    def read(text):
        wider = re.search(r"\b(?:wider|broader|larger|widen|flare)\b", text.text)
        text.take(r"^(?:[a-z]+)(?: off| out)?\b")
        turn = text.take(rf"{NUMBER} degrees?")
        step = {"side": side_in(text), "share": share_in(text), "much": meters_in(text), "degrees": float(turn[1]) if turn else None}
        step["piece"] = text.piece() or "all"
        if do == "rough" and (worn := text.take(rf"\b(?:{WORN}|chipped|damaged|eroded|scratched)\b(?: and {WORN})?") or re.match(r"dent\b", text.whole)):
            step["worn"] = worn[0]
            look_in(text)  # "cracks, stone": it is of stone already
            text.take(r"\b(?:deep|fine|visible|subtle|light|heavy)\b")
        if do == "taper" and wider:
            step["share"] = step["share"] or 1.5
        return {key: value for key, value in step.items() if value is not None}
    return read


def trimmed(text):
    """"cut off the top 0.4 m of it", and "cut off the head" for a piece of that name, which then is gone"""
    step = plain("trim")(text)
    if "side" in step:
        return step
    if step["piece"] != "all" and "much" not in step and "share" not in step:
        return {"do": "remove", "piece": step["piece"]}
    raise ValueError(f"say from which side and how much: \"cut off the top 0.4 m of everything\". The pieces are: {', '.join(text.names) or 'none yet'}. A whole piece goes with \"remove the NAME\"")


def bent(text):
    """With "the top of" only that part, as at a lamp post"""
    part = text.take(r"\b(?:the |its )?(?:top|upper)(?: half| part| end| third| section)?(?: of|(?= of|$))")
    into = text.take(r"\binto (?:an? |the )?(?:[a-z]+ )?(?:arch|hook|curve|bow|shape|crook)\b(?: shape)?")
    step = plain("bend")(text)
    if part:
        step["upper"] = True
        step.setdefault("side", "front")
    if part or into:
        step.setdefault("degrees", 120.0)
    return step


def hollowed(text):
    wall = text.take(rf"\bwalls? (?:of |are |is )?{NUMBER} ?{UNIT}(?: thick)?|{NUMBER} ?{UNIT}(?: thick)? walls?\b|{NUMBER} ?{UNIT} thick\b")
    closed = text.take(r"\b(?:closed|not open)\b(?: on all sides| everywhere)?")
    side = text.take(rf"\bopen (?:at|on|to|towards)? ?(?:the )?{SIDE}")
    look = look_in(text) if re.search(r"\b(?:inside|lined|within)\b", text.text) else ""
    step = {"piece": text.piece() or "all", "open": None if closed else SIDES[side[1]] if side else "top"}
    if wall:
        numbers = [v for v in wall.groups() if v]
        step["wall"] = meters(numbers[0], numbers[1])
    return {**step, **({"look": look} if look else {})}


def repeated(text):
    text.take(r"^[a-z]+\b")
    count = text.take(rf"\b({'|'.join(sorted(MANY, key=len, reverse=True))}|\d{{1,2}})(?: times| copies)?\b(?! ?{UNIT})(?!\.)")
    around, row = re.search(r"\baround\b", text.text), row_in(text)
    if around:
        row["circle"], row["to"] = True, text.piece(r"\baround ") or None
    many = (int(count[1]) if count[1].isdigit() else MANY[count[1]]) if count else 4 if row.get("circle") else 2
    radius = text.take(rf"\bradius (?:of )?{NUMBER} ?{UNIT}")
    return {"piece": text.piece() or "all", "many": max(2, min(many, 60)), **{k: v for k, v in row.items() if v}, **({"radius": meters(radius[1], radius[2])} if radius else {})}


def moved_step(text):
    text.take(r"^[a-z]+\b")
    piece, moved = text.piece(r"^ ?,? ?", False) or "all", moved_in(text)
    if not moved and (much := re.search(rf"{NUMBER} ?{UNIT}", text.text)) and (way := {"lift": "top", "raise": "top", "lower": "under"}.get(text.whole.split()[0])):
        text.take(rf"{NUMBER} ?{UNIT}")
        moved = [v * meters(much[1], much[2]) for v in WAYS[way]]
    place = place_in(text)
    if not moved and not place:
        raise ValueError("say where to: move the lid 0.1 m up, or: move the lid on top of the body")
    return {"piece": piece, **place, **({"moved": moved} if moved else {})}


def turned_step(text):
    if not re.search(r"\d", text.text):  # "tilt it slightly to the right" was refused
        text.text = re.sub(r"\b(?:slightly|a (?:little|bit)|gently)\b", "8 degrees", text.text)
    turn = turn_in(text, True)
    if not turn:
        raise ValueError("say how far: turn the lid 20 degrees, or: tilt the lid 20 degrees to the back")
    edge = text.take(rf"\b(?:at|around|on) (?:the |its )?{SIDE} edge")
    return {"turn": turn, **({"edge": SIDES[edge[1]]} if edge else {}), "piece": (text.take(r"^[a-z]+\b"), text.piece())[1] or "all"}


def sized_step(text):
    share = share_in(text)
    piece = text.piece() or "all"
    size = size_in(text, Form("", "box", (1, 1, 1)))
    word = next((w for w in ("larger", "bigger", "smaller", "higher", "taller", "wider", "longer", "shorter", "thinner", "thicker", "deeper", "narrower", "lower") if re.search(rf"\b{w}\b", text.text)), "")
    if not share and size == [None] * 3:
        share = {"larger": 1.25, "bigger": 1.25, "smaller": 0.8}.get(word) or {"enlarge": 1.25, "shrink": 0.8, "grow": 1.25}.get(text.whole.split()[0])
        if not share:
            axis, much = {"higher": (2, 1.3), "taller": (2, 1.3), "wider": (0, 1.3), "longer": (0, 1.3), "shorter": (2, 0.75), "lower": (2, 0.75), "thinner": (1, 0.7), "thicker": (1, 1.4), "deeper": (1, 1.3), "narrower": (0, 0.75)}.get(word, (None, None))
            if axis is None:
                raise ValueError("say how large: make the lid 0.8 m wide, or: make the lid 1.5 times larger")
            return {"piece": piece, "axis": axis, "axis_share": much}
    text.take(rf"\b{word}\b") if word else None
    return {"piece": piece, **({"share": share} if share else {"size": size, "alone": True if text.take(r"\bonly\b") or word or len([v for v in size if v]) > 1 or re.search(r"stretch|flatten|thick", text.whole) else None})}


def painted(text):
    text.take(r"^(?:paint|colou?r|cover|texture|make|let)\b")
    piece = text.piece(r"^ ?,? ?", False)
    look = look_in(text)
    if not look:
        raise ValueError("no material is known in it. For example: paint the lid dark oak, or: paint the body rusty iron")
    return {"piece": piece or text.piece() or "all", "look": look}


def cracked(text):
    """Grooves: how many of them, and on which side"""
    many = 1 if re.search(r"\b(?:an?|one) (?:\w+ )?crack\b", text.text) else number_before(text.text, "cracks?")
    text.take(r"\b(?:cracks|crack|cracked)\b")
    text.take(rf"^{PUT} ?{SOME}|^(?:make|crack)\b")
    deep = text.take(r"\b(?:deep|wide|large|big|long)\b")
    look_in(text)
    text.take(r"\b(?:fine|small|visible|subtle|light|heavy|jagged|several|some|many|few|area|across|through|running)\b")
    step = {"side": side_in(text), "piece": text.piece() or "all", "many": min(6, many) if many > 1 else 1 if many == 1 and re.search(r"\bcrack\b(?! the)", text.whole) and not text.whole.startswith("crack") else 3, "deep": bool(deep)}
    return {key: value for key, value in step.items() if value}


def grown(text):
    """Moss, rust, snow: they lie on what is there"""
    said = text.take(rf"\b({'|'.join([*GROWN, *GROWN.values()])})\b")
    text.take(r"^[a-z]+\b")
    return {"do": "paint", "piece": text.piece() or "all", "look": look_in(text), "over": GROWN.get(said[1], said[1])}


def hinged(text):
    turn, side = text.take(rf"{NUMBER} degrees?"), None
    if m := text.take(rf"\b(?:hinged? )?(?:at|on|to|along) (?:the |its )?{SIDE}"):
        side = SIDES[m[1]]
    return {"piece": text.piece(), "side": side or "back", "degrees": float(turn[1]) if turn else 100}


def spun(text):
    seconds = text.take(rf"{NUMBER} seconds?")
    around = text.take(r"\b(?:around|about) (?:the |its )?(x|y|z)\b")
    text.take(r"\b(?:turns|spins|rotates|always|all the time|slowly|quickly|fast)\b")
    return {"piece": text.piece(), "axis": around[1] if around else "", "seconds": float(seconds[1]) if seconds else 8.0}


def renamed(text):
    m = text.take(r"^(?:rename|call)\b")
    name = named_in(text) if m else ""
    piece = text.piece()
    left = re.sub(r"\b(?:to|the|into)\b|,", " ", text.text).split()
    text.text = ""
    if not (name or left) or not piece:
        raise ValueError("say it so: rename the box to body")
    return {"piece": piece, "name": name or " ".join(left)}


def split_step(text):
    name = named_in(text)
    much, share, side = meters_in(text), share_in(text), side_in(text)
    return {"piece": text.piece() or "all", "side": side or "top", "name": name or "part", **({"much": much} if much else {}), **({"share": share} if share else {})}


def removed(text):
    text.take(r"^(?:remove|delete|drop|erase|take away|get rid of)\b")
    piece = text.piece(r"^ ?,? ?")
    if not piece or piece == "all":
        raise ValueError("say which piece. To begin anew: sculpt with begin")
    return {"piece": piece}


def fewer(text):
    count = text.take(r"\b(\d{2,6}) (?:faces|triangles)")
    return {"piece": text.piece() or "all", **({"faces": int(count[1])} if count else {"share": share_in(text) or 0.5})}


def back(text):
    found = text.take(r"\b(\d+|two|three|four|five)\b")
    return {"many": (int(found[1]) if found[1].isdigit() else MANY[found[1]]) if found else 1}


def fitted_out(text):
    text.take(r"^(?:add|put) (?:\w+ )?fittings (?:in|at|on|to) (?:the |all )?corners\b(?: of)?")
    return {"name": "corners", "look": look_in(text), "piece": text.piece() or "all"}


def bared(text):
    text.text = ""
    return {"what": "weapon"}


def broken(text):
    text.take(r"^break a hole into\b")
    return {"piece": text.piece() or "all"}


def plated(text):
    text.take(r"^(?:put|fit|add)\b")
    text.take(r"\bplates on both sides\b(?: of)?")
    piece = text.piece()
    return {"name": "plates", "look": look_in(text), "piece": piece if piece and piece != "all" else "body"}


def banded(text):
    text.take(r"^put\b")
    text.take(r"\bbands around everything$")
    return {"name": "bands", "look": look_in(text), "piece": "all"}


def lost(text):
    side = text.take(r"\b(left|right)\b")
    text.text = ""
    return {"what": "wheel", "side": side[1] if side else "left"}


def counted(text):
    many = text.take(r"\bto (\d+)\b")
    text.take(r"^change the number of\b")
    piece = text.piece()
    if not many or not piece or piece == "all":
        raise ValueError("say it so: change the number of the candles to 8")
    return {"piece": piece, "many": min(40, int(many[1]))}


READS = {"fittings": fitted_out, "bare": bared, "break": broken, "plated": plated, "bands": banded, "lose": lost, "count": counted, "add": added, "grow": grown, "crack": cracked, "circle": plain("circle"), "cut": cut_out, "hollow": hollowed, "trim": trimmed, "bend": bent, "twist": plain("twist"), "taper": plain("taper"), "swell": plain("swell"), "round": plain("round"),
         "smooth": plain("smooth"), "rough": plain("rough"), "repeat": repeated, "mirror": plain("mirror"), "move": moved_step, "turn": turned_step, "size": sized_step, "paint": painted, "hinge": hinged,
         "spin": spun, "rename": renamed, "split": split_step, "remove": removed, "simpler": fewer, "undo": back}
NAMES = ["box", "cylinder", "cone", "ball", "dome", "bowl", "egg", "drop", "vase", "ring", "tube", "lattice", "grid", "bars", "frame", "plate", "disc", "pyramid", "roof", "wedge", "arch", "stairs", "star",
         "heart", "crescent", "gem", "crystal", "horn", "spiral", "rock", "wheel"]


def lines_of(steps):
    """What was given as one text or as a list, one step in each"""
    lines = [steps] if isinstance(steps, str) else [*(steps or ())]
    out = [re.sub(r"^\s*(?:[-*•]|\d+[.):])\s+", "", one).strip() for line in lines for one in re.split(r"[\n;]+|(?<=[a-z])\. +(?=[A-Z])", str(line))]
    return [one for one in out if one]


def understood(line, names):
    """-> (the step, [words that nobody understood]). names: the pieces that are there. ValueError in plain words"""
    text = Text(line, names)
    if m := re.match(r"(?:please |now |then |next |and |also |finally )+", text.text):
        text.text = text.whole = text.text[m.end():]
    do = next((verb for pattern, verb in DOES if re.match(pattern, text.text)), "add")
    put = re.match(rf"(?:put|place|set) (?:the |its )?({'|'.join(map(re.escape, sorted(names, key=len, reverse=True))) or '(?!)'})\b(?= (?:on|under|in|to|at|behind|inside|beside|next|onto|left|right|above|below))", text.text)
    if do == "add" and put:  # it is there already
        do = "move"
    if do == "hinge" and not text.names:
        do = "add"
    if do in ("hinge", "spin") and re.match(r"(?:add|put|place|attach|set|create|build|give|an?|cut)\b", text.text):
        do = "cut" if text.text.startswith("cut") else "add"
    if do == "paint" and re.match(r"(?:make|let)\b", text.text) and not text.names:
        do = "add"
    if do == "paint" and re.match(r"make (?:an?|two|three|four|\d) ", text.text):
        do = "add"
    if do == "size" and re.match(r"make (?:an?|two|three|four|\d) ", text.text):
        do = "add"
    step = {"do": do, **READS[do](text)}
    rest = re.sub(FILL, " ", re.sub(rf"^(?:{'|'.join(['add', 'put', 'place', 'attach', 'set', 'create', 'build', 'give', 'glue', 'mount', 'stand', 'hang', 'fix', 'join', 'draw', 'make', 'bend', 'open', 'opens'])})\b", " ", text.text))
    unused = [w for w in re.findall(r"[a-z][a-z']+|\d+(?:\.\d+)?", rest) if w not in names and w not in str(step.get("name", "")).split()]
    return step, unused if do not in ("hinge", "spin", "split", "rename", "size") else []


def named_after(step, names):
    """The pieces that are there after a step"""
    names = [*names]
    if step["do"] in ("add", "split", "fittings", "plated", "bands"):
        name = step["name"]
        n = 2
        while step["do"] == "add" and name in names:
            name, n = f"{step['name']}{n}", n + 1
        step["name"] = name
        names.append(name)
    elif step["do"] == "remove" and step["piece"] in names:
        names.remove(step["piece"])
    elif step["do"] == "rename" and step["piece"] in names:
        names[names.index(step["piece"])] = step["name"]
    return names
