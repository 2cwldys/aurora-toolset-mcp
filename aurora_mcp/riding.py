"""Somebody on a horse, as the game itself has it: a rider has a body of their own in phenotype.2da, with legs apart, and the horse hangs on it as a tail. So nothing is made, and every player has it.
The game has horses in four colors and a nightmare, each bare, with a saddle, with packs or with barding, and eleven with the cloths of a tournament."""
import re
import zlib
from typing import NamedTuple

ON_FOOT = {3: 0, 5: 2, 6: 0, 8: 2}  # the body that a rider has on foot, for which the heads and the clothes are made
ROOM = 1.45  # meters that a rider needs around the middle, or the horse behind has its head in the tail of the one before
NORMAL, LARGE = "3", "5"  # the rows of phenotype.2da for a rider, slim or heavy
HORSE = r"(?:war ?horses?|horses?|steeds?|stallions?|mares?|geldings?|destriers?|chargers?|coursers?|palfreys?|pon(?:y|ies)|nightmares?)"
NOT_A_LOOK = r"(?!(?:and|or|of|with|in|on|at|by|to|for|from|near|beside|behind|before|who|that|which|is|are|the|an?|his|her|their|its|guard|duty|foot)\b)"
GEAR = r"(?:barding|armou?r|saddles?|packs?|bags|saddle ?bags|cloths?|caparisons?|blankets?|trappings?)"
ITS = rf"(?P<first>(?:an?|his|her|their|its|the|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+)?(?P<look>(?:{NOT_A_LOOK}[\w'’-]+,?\s+){{0,4}}?)(?P<horse>{HORSE})(?P<gear>\s+(?:with|in)\s+(?:(?!(?:who|and then)\b)[\w-]+\s+){{0,5}}?{GEAR}(?:\s+and\s+(?:[\w-]+\s+){{0,2}}?{GEAR})?)?(?![\w-])"
WAY = r"(?:through|along|around|round|across|down|up|past|over|to|towards?|into|from|between|about|back and forth|by the)"
RIDES = re.compile(rf"(?P<before>,?\s*\b(?:(?:who|that|and)\s+)?(?:(?:is|are|comes?|come)\s+)?)(?P<verb>rid(?:es?|ing))\b(?:\s+(?:(?:on|upon)\s+)?{ITS})?(?P<on>\s+(?={WAY}\b))?", re.I)
ELSE = re.compile(r"\s+(?:(?:on|in|upon)\s+)?(?:an?|the|his|her|their|its|two|three|four|some)\s+", re.I)  # "rides a wolf", "rides in a cart": no horse
ON_ONE = re.compile(rf"\s*,?\s*(?:\bwho\s+)?(?:\b(?:is|are|sits?|sitting|sat|seated|mounted|all)\s+)*\b(?:on|upon|atop|astride)\s+(?:the\s+backs?\s+of\s+)?(?:horse ?back\b|{ITS})", re.I)
MOUNTED = re.compile(r"\bmounted\s+(?=[\w-])(?!on\b|upon\b)", re.I)
RIDERS = re.compile(r"(?<![\w-])(?<!dragon )(?<!wolf )(?<!griffon )(?<!griffin )(?<!boar )(?<!worg )(?<!camel )(?:horsem[ae]n|horsewom[ae]n|horse ?riders?|outriders?|riders?|cavalry(?:m[ae]n)?|cavaliers?)(?![\w-])", re.I)
COLORS = (("Nightmare", r"nightmares?|demonic|hellish|infernal|fiery|flaming|burning|undead|ghostly"), ("Black", r"black|dark|jet|raven"), ("Gunpowder", r"gr[ae]y|gunpowder|silver|ash|smoky|smoke|dun|white|pale|snow[- ]?white"),
          ("Spotted", r"spotted|dappled|pied|piebald|pinto|painted|patched"), ("Walnut", r"brown|walnut|chestnut|bay|red|roan|golden|tan|sorrel"))
BARDING = (("scale mail barding", r"scales?"), ("chain barding", r"chain ?(?:mail)?|mail|steel|iron|plate"), ("purple barding", r"purple|violet"), ("red barding", r"red|crimson|scarlet"), ("leather barding", r"leather|"))
CLOTHS = ("Blue and gold", "Black and white", "Red and yellow", "Red and black Striped", "Blue and pink", "Red and gold brick", "Cyan and white", "Purple", "Green", "Black", "White")  # those of two colors first


# What nobody does on a horse: riders who sit around a fire or dance in a tavern left theirs outside
OFF_IT = re.compile(r"\b(?:sit(?:s|ting)?|sat|seated|sle(?:eps?|eping)|asleep|l(?:ie|ies|ying)|kneel(?:s|ing)?|pray(?:s|ing)?|dan(?:ce|ces|cing)|eat(?:s|ing)?|din(?:e|es|ing)|drink(?:s|ing)?|drunk|play(?:s|ing)?"
                    r"|dead|wounded|inn|tavern|tables?|bar|counter|beds?|benche?s?|chairs?|campfire|fireside)\b", re.I)


class Ride(NamedTuple):
    look: str = ""  # what was said of the horse
    gear: str = ""  # and of what it wears


def plain(text):
    """ "A hunter rides a black horse through the forest" as "a hunter on a black horse walks through the forest": what they do is one thing, and what they sit on another"""
    def said(hit):
        horse = f"{(hit['first'] or ('' if hit['horse'][-1:] in 'sS' else 'a ')).strip()} {hit['look'] or ''}{hit['horse']}{hit['gear'] or ''}".strip() if hit["horse"] else ""
        rest = hit.string[hit.end():]
        if not horse:
            if ELSE.match(rest) or re.match(r"\s*-|\s+(?:lessons?|boots?|crops?|gloves?|clothes|masters?|hoods?)\b", rest, re.I) or hit["before"][-1:].isalnum():
                return hit[0]
            horse = "horses" if hit["verb"].lower() == "ride" else "a horse"
        walks = "walk" if hit["verb"].lower() == "ride" else "walks"
        return f" on {horse}" + (f" {walks} " if hit["on"] else "")
    return RIDES.sub(said, str(text))


def taken(text):
    """-> (the text without the horse, Ride or None)"""
    text = plain(text)
    if hit := ON_ONE.search(text):
        ride = Ride((hit["look"] or "").strip() + (" nightmare" if (hit["horse"] or "").lower().startswith("nightmare") else ""), (hit["gear"] or "").strip())
        return MOUNTED.sub("", f"{text[:hit.start()]}{text[hit.end():]}"), ride
    if hit := MOUNTED.search(text):
        return text[:hit.start()] + text[hit.end():], Ride()
    return text, Ride() if RIDERS.search(re.split(r"\b(?:with|who|that|beside|near|behind|before)\b", text)[0]) and not OFF_IT.search(text) and not GETS_DOWN.search(text) else None


def apart(line):
    """-> (what somebody does, without the horse, the horse as it was said or ""): "a guard on a gray horse stands at the gate" -> ("a guard stands at the gate", "on a gray horse")"""
    text = plain(line)
    hit = ON_ONE.search(text)
    return (f"{text[:hit.start()]}{text[hit.end():]}", "on " + re.sub(r"^.*?\b(?:on|upon|atop|astride)\s+", "", hit[0].strip(), count=1, flags=re.I)) if hit else (text, "")


WANTS = re.compile(r"\b(?:to|can|can't|cannot|could|may|might|must|will|would|never|not|players?)\s*$", re.I)  # "a girl who wants to ride a horse" has none


OF_STONE = re.compile(r"\b(?:statues?|paintings?|pictures?|portraits?|tapestr(?:y|ies)|carvings?|mosaics?|murals?|banners?|figures?|figurines?|reliefs?|toys?|signs?)\s+(?:of|with|shows?|showing)\b[^.,;!?\n]*$", re.I)
NO_RIDER = re.compile(r"\b(?:stor(?:y|ies)|tales?|songs?|legends?|tells?|says?|asks?|dreams?)\b"
                      r"[^.;!?\n]*$", re.I)  # a knight of stone on his horse is one thing, and a rider in a song nobody who stands there
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<![\w])'(?:[^'\n]|(?<=\w)'(?=\w))*'(?!\w)")


def hidden(wish):
    """-> (the wish with spaces where somebody's horse was, every other word at its place, [(start, end, the horse as make_person takes it)]). A hunter who rides through the forest walks there for everybody else
    who reads the wish: "a horse" was a second somebody, and "through the forest" nobody's"""
    wish, found = str(wish), []
    quoted = [hit.span() for hit in QUOTED.finditer(wish)]
    for pattern in (RIDES, ON_ONE):
        for hit in [*pattern.finditer(wish)]:
            rides = pattern is RIDES
            start, end = hit.start("verb") if rides else hit.start(), hit.end()
            if WANTS.search(wish[:start]) or NO_RIDER.search(wish[:start]) or any(a <= start < b for a, b in quoted) or rides and (plain(wish[hit.start():]) == wish[hit.start():] or not hit["horse"] and not hit["on"] and not re.match(r"\s*(?:$|[.,;!?\n]|and\b)", wish[end:])):
                continue
            said = wish[start:end].rstrip()
            if OF_STONE.search(wish[:start]):
                if not rides:  # "a statue of a knight on a horse": the horse is of stone, too, and no second somebody
                    found.append((start + len(said) - len(said.lstrip()), start + len(said), said.strip()))
                    wish = wish[:start] + " " * (end - start) + wish[end:]
                continue
            _, horse_ = apart(f"somebody {said} {'along' if rides and hit['on'] else ''}")
            does = {"ride": "walk", "rides": "walks", "riding": "walking" if hit["horse"] else "pacing"}[hit["verb"].lower()] if rides and hit["on"] else ""
            if rides and hit["horse"] and not does and hit["verb"].lower() != "riding" and re.match(r"\s*(?:[.,;:!?\n]|$)", wish[end:]) and end - start >= len(around := f"walk{'s' * (hit['verb'].lower() == 'rides')} around"):
                does = around  # "children ride ponies" had them stand there among the others, each on a horse
            begin = start if does or not rides else hit.start()  # "a knight who rides a horse": without the "who", too
            lead = re.match(r"[\s,]*", wish[begin:])[0] if not does else ""
            found.append((begin + len(lead), start + len(said), horse_))
            wish = wish[:begin] + f"{does:{end - begin}}"[:end - begin] + wish[end:]
    return wish, sorted(found)


GETS_DOWN = re.compile(r"\s*,?\s*(?:\b(?:who\s+)?(?:is|are|now|again)\s+)*(?:\bon foot\b|\bdismount(?:s|ed)?\b|\bgets? (?:down |off )(?:from )?(?:his|her|their|the) horses?\b|\bwithout (?:an?|the|his|her|their) horses?\b)", re.I)


def horse(ride, seed="", nth=0):
    """-> (the name of the horse in tailmodel.2da, what has to be said about it). Who says nothing of its color gets one of four, and several riders get different ones"""
    told = ""
    color = next((name for name, words in COLORS if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", ride.look, re.I)), "")
    if re.search(r"(?<![\w-])(?:white|pale|snow[- ]?white)(?![\w-])", ride.look, re.I):
        told = "the game has no white horse, so it is its palest one"
    color = color or ("Walnut", "Black", "Spotted", "Gunpowder")[(zlib.crc32(seed.encode()) + nth) % 4]
    said, gear = f"{ride.look} {ride.gear}", ride.gear
    packs = bool(re.search(r"\b(?:packs?|packed|laden|loaded|bags|saddle ?bags)\b", said, re.I))
    if color == "Nightmare":
        return ("Nightmare, barding" if re.search(r"barding|armou?r", said, re.I) else "Nightmare, saddle" if re.search(r"saddle", said, re.I) else "Nightmare"), told
    if re.search(r"\b(?:joust\w*|tournament|tourney|caparison\w*|cloths?|blankets?|trappings?)\b", said, re.I):
        words = set(re.findall(r"[a-z]+", gear.lower() or ride.look.lower()))
        best = max(CLOTHS, key=lambda name: (len(words & set(name.lower().split()) - {"and"}) - 0.4 * len(set(name.lower().split()) - words - {"and", "striped", "brick"}), -CLOTHS.index(name)))
        return f"Horse, Jousting, {best} cloth", "the horses of a tournament have one color in the game, and their cloth counts" if ride.look and re.search("|".join(words_ for _, words_ in COLORS), ride.look, re.I) else told
    if re.search(r"\b(?:barding|armou?r(?:ed)?|barded)\b", said, re.I):
        kind = next(name for name, words in BARDING if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", gear, re.I) or not words.strip("leather|"))
        return f"Horse, {color}, {kind}{', packs' if packs else ''}", told
    if re.search(r"\b(?:bare(?:back)?|unsaddled|wild)\b|\bwithout (?:a )?saddle", said, re.I):
        return f"Horse, {color}", told
    return f"Horse, {color}, saddle{', packs' if packs else ''}", told


def left_outside(line):
    """Whether these are riders by name who do what nobody does on a horse"""
    return bool(RIDERS.search(line) and OFF_IT.search(line) and not ON_ONE.search(plain(line)))


def asked(words):
    """Ride for the words of a demand about somebody, "rides a black horse", "on horses", "ride". None if they are about something else"""
    words = str(words).strip()
    if not (horse_ := apart(f"somebody {words} along" if re.match(r"(?:(?:who|that)\s+)?rid(?:es?|ing)$", words, re.I) else f"somebody {words}")[1]):
        return None
    return taken(f"somebody {horse_}")[1]


def unlike(ride, fields, label):
    """What is wrong with the horse of somebody, "" if it is as it was said. label: of their tail in tailmodel.2da"""
    if not rides(fields):
        return "on foot"
    color = next((name for name, words in COLORS if re.search(rf"(?<![\w-])(?:{words})(?![\w-])", ride.look, re.I)), "")
    return f"rides {told(label)}" if color and "Jousting" not in label and not re.search(rf"\b{color}\b", label) else ""


def told(label):
    """ "Horse, Black, leather barding" as "a black horse with leather barding" """
    kind, *rest = [part.strip() for part in str(label).split(",")]
    if kind == "Nightmare":
        return " with a ".join(["a nightmare", *(rest[:1])]).replace("a barding", "barding")
    if rest[:1] == ["Jousting"]:
        return f"a horse with a {' '.join(rest[1:]).lower()} of a tournament"
    color = {"Walnut": "brown", "Gunpowder": "gray"}.get(rest[0], rest[0].lower()) if rest else ""
    wears = [{"saddle": "a saddle"}.get(part, part) for part in rest[1:]]
    return f"a {color} horse".replace("  ", " ") + (f" with {' and '.join(wears)}" if wears else "")


def rides(fields):
    """Whether this creature sits on a horse: a field of its blueprint says so"""
    return int(fields.get("Phenotype", 0) or 0) in (3, 5, 6, 8) and int(fields.get("Tail_New", 0) or 0) > 14
